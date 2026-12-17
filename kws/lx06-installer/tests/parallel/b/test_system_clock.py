"""Linux synchronization source consumed by the original calendar/OPEN runner."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from shared.t268_objects_build import build, BRIDGE, CONTRACT, ROOT


class SystemClock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name!='posix':raise AssertionError('real Linux required')
        cls.temp=tempfile.TemporaryDirectory(prefix='lx06-system-clock-consumer-',dir='/var/tmp')
        cls.addClassCleanup(cls.temp.cleanup);cls.work=Path(cls.temp.name)
        cls.evidence=Path(os.environ.get('LX06_SYSTEM_CLOCK_EVIDENCE',cls.work/'evidence'))
        cls.evidence.mkdir(parents=True,exist_ok=True)
        fs=subprocess.check_output(['stat','-f','-c','%T',str(cls.work)],text=True).strip()
        if fs not in ('tmpfs','ext2/ext3','ext4'):raise AssertionError('real Linux filesystem required')
        cls.source=ROOT/'kws/lx06-installer/runtime/common/system-clock.c'
        sources=[CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]+[BRIDGE/n for n in (
            'wire.c','discovery.c','operation.c','schedule_calendar.c','schedule.c','schedule_policy.c',
            'schedule_run.c','inbox_store.c','result_inbox.c','result_delivery.c','object_flow.c','object_schedule.c')]
        sources.append(cls.source);cls.runners=[]
        for name,flags in (('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            work=cls.work/name;work.mkdir();evidence=cls.evidence/name;evidence.mkdir()
            old=os.environ.get('LX06_T268_DETAIL_DIR');os.environ['LX06_T268_DETAIL_DIR']=str(evidence)
            try:binary=build(work,Path(__file__).parent/'shared/system_clock_fixture.c',sources,
                extra=['-Wl,--wrap=fsync','-Wl,--wrap=adjtimex','-Wl,--wrap=clock_gettime','-lcrypto',*flags],native=True)
            finally:
                if old is None:os.environ.pop('LX06_T268_DETAIL_DIR',None)
                else:os.environ['LX06_T268_DETAIL_DIR']=old
            cls.runners.append((name,binary))
            build_record=json.loads((evidence/'system_clock_fixture-native.json').read_text())
            command=build_record['command'];at=command.index('-o');command=command[:at]+['-M','-MT','system-clock']
            run=subprocess.run(command,capture_output=True,text=True,timeout=60)
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            paths=set()
            for line in run.stdout.replace('\\\n',' ').splitlines():
                if line.strip():paths.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
            closure=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)]
            (evidence/'compiled-dependencies.json').write_text(json.dumps(closure,indent=2)+'\n')
            print('system-clock compiled='+json.dumps({'kind':name,'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
                'source_sha256':hashlib.sha256(cls.source.read_bytes()).hexdigest(),'evidence':str(evidence)}),flush=True)
        cls.env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}

    def cases(self,modes,sends=0):
        for mode in modes:
            for kind,runner in self.runners:
                with self.subTest(mode=mode,kind=kind),tempfile.TemporaryDirectory(dir=self.work) as state:
                    command=[str(runner),state,str(mode)]
                    run=subprocess.run(command,capture_output=True,text=True,timeout=30,env=self.env)
                    evidence={'command':command,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}
                    (self.evidence/kind/f'case-{mode:02}.json').write_text(json.dumps(evidence,indent=2)+'\n')
                    print('system-clock consumer='+json.dumps({'kind':kind,'mode':mode,**evidence}),flush=True)
                    self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                    actual=json.loads(run.stdout);self.assertEqual(actual['sends'],sends)
                    self.assertEqual(actual['calls'],5)

    def test_synchronized_linux_source_reaches_original_open_k6_release(self):self.cases([0],1)
    def test_each_system_call_failure_revokes_original_candidate(self):self.cases(range(1,6))
    def test_timespec_sign_fraction_and_overflow_refuse_before_send(self):self.cases(range(6,10))
    def test_unsynchronized_error_leap_and_pps_statuses_refuse(self):self.cases(range(10,18))
    def test_kernel_frequency_error_bounds_and_status_change_refuse(self):self.cases(range(18,23))
    def test_monotonic_nonadvance_rollback_and_slow_sample_refuse(self):self.cases(range(23,26))
    def test_wall_steps_and_excess_frequency_change_refuse(self):self.cases(range(26,29))
    def test_both_kernel_bounded_slew_directions_reach_original_open(self):self.cases([29,30],1)
    def test_real_time_does_not_grant_idle_owner(self):self.cases([31])
    def test_recovery_keeps_consumed_calendar_and_grace_without_replay(self):self.cases([32,33],1)
    def test_resynchronization_requires_two_new_samples_before_dispatch(self):self.cases([34],1)

    def test_production_object_has_real_linux_calls_and_no_setter(self):
        target=self.work/'production-clock.o'
        command=['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-c',str(self.source),'-o',str(target)]
        run=subprocess.run(command,capture_output=True,text=True,timeout=60)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        undefined=subprocess.check_output(['nm','-u',str(target)],text=True)
        self.assertIn(' adjtimex',undefined);self.assertIn(' clock_gettime',undefined)
        self.assertNotIn('clock_settime',undefined);self.assertNotIn('settimeofday',undefined)
        (self.evidence/'production-symbols.json').write_text(json.dumps({'command':command,
            'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'undefined':undefined},indent=2)+'\n')

    def test_production_source_executes_real_read_only_host_syscalls(self):
        caller=self.work/'live.c';binary=self.work/'live'
        caller.write_text('#include "system-clock.h"\n#include <stdio.h>\n'
            'int main(void){struct lx06_system_clock s={0};int64_t w;uint64_t m;'
            'int a=lx06_system_clock_read(&s,&w,&m);int b=lx06_system_clock_read(&s,&w,&m);'
            'printf("{\\"first\\":%d,\\"second\\":%d,\\"wall_ms\\":%lld,\\"mono_ms\\":%llu}\\n",'
            'a,b,(long long)w,(unsigned long long)m);return 0;}\n')
        command=['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-I'+str(self.source.parent),
                 str(caller),str(self.source),'-o',str(binary)]
        build_run=subprocess.run(command,capture_output=True,text=True,timeout=60)
        self.assertEqual(build_run.returncode,0,build_run.stdout+build_run.stderr)
        run=subprocess.run([str(binary)],capture_output=True,text=True,timeout=10)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        record=json.loads(run.stdout);self.assertEqual(record['first'],0)
        self.assertIn(record['second'],(0,1))
        (self.evidence/'live-host-read.json').write_text(json.dumps({'command':command,
            'exit_code':run.returncode,'result':record,'scope':'Host read-only syscall execution, not speaker synchronization proof.'},indent=2)+'\n')


if __name__=='__main__':unittest.main()
