#!/usr/bin/env python3
"""Offline counterexample: real resident fixture + extracted keeper/web status logic.

Run the same private mount/network namespace as test_account_core_exit_status.py.
Keeper persistence and web keeper RPC are stubbed, not a running daemon or HTTP UI.
Never reads a personal provider script; the underlying test uses the shared wrapper.
"""
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]


def function(source, signature):
    start = source.index(signature)
    end = source.index('\n}', start) + 2
    return source[start:end]


def main():
    keeper = (ROOT / 'hooks/robust/keeper.c').read_text(encoding='utf-8')
    web = (ROOT / 'hooks/webd/webd.c').read_text(encoding='utf-8')
    exit_benign = function(keeper, 'static int exit_benign(int status) {')
    result_files = function(keeper, 'static void result_files(struct job *j,int rc) {')
    app_status = function(web, 'static int app_status(const char *name) {')
    c = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
struct job {const char *name;};
struct entry {char name[64];};
struct reply {unsigned jobs; struct entry job[1];} keeper_cached;
static int recorded=-99, metadata_count, safe_count, active;
static int metadata(const char *name,const char *suffix,const char *value) {(void)name;(void)suffix;(void)value; metadata_count++;return 0;}
static void runrc(const char *name,int rc) {(void)name;recorded=rc;}
static void latch_safe(const char *x) {(void)x;safe_count++;}
static int app_name_safe(const char *name) {return name && *name;}
static int keeper_status_read(int force) {(void)force;return 1;}
static int app_meta_dir(const char *name,int create) {(void)name;(void)create;return dup(0);}
static int app_read_number(int d,const char *key,long *value) {(void)d;(void)key;*value=recorded;return 0;}
static int app_open_file(int d,const char *name,int flags) {(void)d;(void)name;(void)flags;return dup(0);}
EXIT_BENIGN
RESULT_FILES
APP_STATUS
int main(int argc,char **argv) {
 if(argc!=2) return 10;
 int rc=atoi(argv[1]); struct job j={"fixture"};
 active=1; keeper_cached.jobs=1;strcpy(keeper_cached.job[0].name,"fixture");
 if(app_status("fixture")!=1) return 11;
 active=0;keeper_cached.jobs=0;
 result_files(&j,rc);
 int ui=app_status("fixture");
 if(recorded!=rc || metadata_count!=3 || safe_count || ui!=(rc==0?0:2)) return 12;
 if(exit_benign(rc<<8)!=(rc==0)) return 13;
 printf("keeper leader_rc=%d benign=%d recorded_runrc=%d web_active=1 web_after=%d\n",rc,exit_benign(rc<<8),recorded,ui);
 return 0;
}
'''.replace('EXIT_BENIGN', exit_benign).replace('RESULT_FILES', result_files).replace('APP_STATUS', app_status)
    with tempfile.TemporaryDirectory(prefix='status-trace-', dir='/tmp') as d:
        d = pathlib.Path(d)
        (d / 'trace.c').write_text(c)
        subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', str(d / 'trace.c'), '-o', str(d / 'trace')], check=True)
        for rc in (0, 2, 75, 125):
            subprocess.run([str(d / 'trace'), str(rc)], check=True)
        original = (ROOT / 'tests/test_account_core_exit_status.py').read_text(encoding='utf-8')
        needle = "            print(f'resident wake: core {code} consumed, listener continues; TERM exits cleanly', flush=True)"
        assert original.count(needle) == 1
        injection = "            subprocess.run([TRACE, str(p.returncode)], check=True)\n" + needle
        original = original.replace(needle, injection)
        legacy_codes = 'for code in (0, 2, 42, 75):'
        assert original.count(legacy_codes) == 1
        original = original.replace(legacy_codes, 'for code in (0, 2, 42, 75, 125):')
        original = original.replace('generic legacy script 0/2/42/75 preserved', 'generic legacy script 0/2/42/75/125 preserved')
        namespace = {'__name__': '__main__', '__file__': str(ROOT / 'tests/test_account_core_exit_status.py'), 'TRACE': str(d / 'trace')}
        exec(compile(original, namespace['__file__'], 'exec'), namespace)


if __name__ == '__main__':
    main()
