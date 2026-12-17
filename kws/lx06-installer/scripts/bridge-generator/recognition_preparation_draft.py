"""Build the original retained CTL preparation caller from repository source.

Host-only composition. No product registration, report-script input, cached
build, new parser, replacement matcher, or alternate permission decision.
"""
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess


def original_function(text, name):
    start = re.search(r'(?m)^static (?:int|void) ' + re.escape(name) + r'\(', text)
    if start is None:
        raise AssertionError('original function missing: ' + name)
    end = re.search(r'(?m)^}', text[start.start():])
    if end is None:
        raise AssertionError('original function boundary missing: ' + name)
    return text[start.start():start.start() + end.end()] + '\n'


def stage(cls, root):
    root, work = Path(root), Path(cls.work)
    draft = root / 'docs/plan/parallel-evidence/a/settings-draft'
    wt1 = draft.parent / 'wt1-draft'
    source_hashes = {}
    def copy(source, name=None):
        raw = source.read_bytes()
        source_hashes[str(source.relative_to(root))] = hashlib.sha256(raw).hexdigest()
        (work / (name or source.name)).write_bytes(raw.replace(b'\r\n', b'\n'))
    # These original matcher/WINDOW pins are unchanged and mandatory.
    for name, expected in json.loads((wt1 / 'inputs.json').read_text())['source_refs'].items():
        raw = (root / name).read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest() != expected:
            raise AssertionError('review original matcher/WINDOW source drift: ' + name)
        copy(root / name)
    for source in sorted(draft.iterdir()):
        if source.suffix in ('.h', '.inc'):
            copy(source)
    for name in ('ctl-config.c', 'ctl-store.c', 'declaration-reader.c', 'bridge-view.c', 'test-t283-preparation-chain.c'):
        copy(draft / name)
    for name in ('bound-channel.h', 'bound-channel.c', 'dispatch-draft.h', 'dispatch-draft.c'):
        copy(wt1 / name)
    copy(root / 'kws/lx06-installer/hooks/xiaoai/channel-route.h')
    copy(root / 'kws/lx06-installer/runtime/model-adapter/script-settings.c')
    patches = [wt1 / 'matcher-listen.patch'] + [draft / n for n in (
        'rev11-matcher-capacity.patch', 'rev11-declaration-capacity.patch',
        'rev12-expression.patch', 'rev12-runtime.patch', 'rev12-declaration.patch',
        'rev13-typed-script.patch', 'rev12-window.patch', 'rev12-guard.patch',
        'rev12-recognition-window.patch', 'rev13-typed-window.patch',
        'rev13-preparation.patch', 'rev13-preparation-reply.patch','rev13-startup-list.patch','rev13-startup-source.patch')]
    for source in patches:
        copy(source)
        patch = work / source.name
        for line in patch.read_text().splitlines():
            if line.startswith('+++ b/'):
                target = (work / line[6:].split('\t')[0]).resolve()
                if not target.is_relative_to(work.resolve()):
                    raise AssertionError('patch escaped build directory')
        result = subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(patch)],
                                cwd=work, capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
    # The retained-source owner uses the original file-open and blob functions.
    # Extract complete unchanged bodies; retain hashes for direct review.
    web = root / 'kws/lx06-installer/hooks/webd/webd.c'
    catalog = draft / 'ctl-web-declaration-catalog.inc'
    bodies = ['#define LX06_STATBUF struct stat\n#define LX06_FSTAT(fd, st) fstat((fd), (st))\n']
    text = web.read_text()
    source_hashes[str(web.relative_to(root))] = hashlib.sha256(web.read_bytes()).hexdigest()
    for name in ('app_regular', 'app_open_file'):
        body = original_function(text, name)
        source_hashes[str(web.relative_to(root)) + '::' + name] = hashlib.sha256(body.encode()).hexdigest()
        bodies.append(body)
    text = catalog.read_text()
    declaration = re.search(r'(?m)^struct wc_blob .*;', text)
    if declaration is None:
        raise AssertionError('original retained blob declaration missing')
    bodies.append(declaration.group(0) + '\n')
    for name in ('wc_blob_release', 'wc_blob_capture', 'wc_blob_current'):
        body = original_function(text, name)
        source_hashes[str(catalog.relative_to(root)) + '::' + name] = hashlib.sha256(body.encode()).hexdigest()
        bodies.append(body)
    (work / 'preparation-original-records.inc').write_text(''.join(bodies))
    fixture = root / 'kws/lx06-installer/tests/parallel/a/shared/t283_preparation_chain_fixture.c'
    copy(fixture)
    cls.wrapper = work / 'a07-original-caller.c'
    cls.wrapper.write_text('''#define main a07_original_settings_cli
#include "script-settings.c"
#undef main
#include "ctl-helper.inc"
#define LX06_CTL_JSON_ALREADY_INCLUDED 1
#include "ctl-store.c"
#include "ctl-owner.inc"
#include "ctl-writer.inc"
#include "preparation-original-records.inc"
#include "ctl-bound-source.inc"
#include "expression-source.inc"
#include "recognition-policy.inc"
#include "recognition-record.inc"
#include "recognition-source.inc"
#include "t283_preparation_chain_fixture.c"
#include "test-t283-preparation-chain.c"
''')
    macros = ('LX06_SETTINGS_DRAFT_FIXTURE', 'LX06_REV11_DECLARATION_FIXTURE', 'LX06_REV11_UPLOAD_FIXTURE',
              'LX06_REV11_TEMPLATE_FIXTURE', 'LX06_REV12_EXPRESSION_FIXTURE',
              'LX06_REV12_RUNTIME_FIXTURE', 'LX06_REV12_DECLARATION_FIXTURE',
              'LX06_REV12_WINDOW_FIXTURE', 'LX06_REV12_GUARD_FIXTURE',
              'LX06_EXPRESSION_SOURCE_FIXTURE', 'LX06_BOUND_CHANNEL_FIXTURE',
              'LX06_BOUND_SOURCE_FIXTURE', 'LX06_REV12_RECOGNITION_FIXTURE',
              'LX06_RECOGNITION_RECORD_FIXTURE', 'LX06_RECOGNITION_WINDOW_FIXTURE',
              'LX06_RECOGNITION_SOURCE_FIXTURE', 'LX06_RECOGNITION_MODEL_FIXTURE',
              'LX06_PARAMETER_PREPARATION_FIXTURE', 'LX06_ROSTER_SELECTION_FIXTURE',
              'LX06_RECOGNITION_EFFECTIVE_FIXTURE', 'LX06_TYPED_CTL_WINDOW_FIXTURE',
              'LX06_PARAMETER_COMPLETION_FIXTURE', 'LX06_PARAMETER_REPLY_FIXTURE',
              'LX06_PARAMETER_PROJECTION_FIXTURE', 'LX06_PARAMETER_REPLY_SOURCE_FIXTURE',
              'LX06_STARTUP_LIST_FIXTURE','LX06_TEST_FIXTURE_ONLY')
    installer = root / 'kws/lx06-installer'
    bridge = installer / 'runtime/common/bridge-contract'
    cls.command = ['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                   '-Wno-unused-function', '-Wno-misleading-indentation', '-Wno-sign-compare',
                   *['-D' + name for name in macros],
                   '-DLX06_SETTINGS_DIR="' + str(work / 'settings') + '"',
                   '-DAPPPERSIST="' + str(work / 'scripts') + '"',
                   '-iquote', str(installer / 'runtime/model-adapter'),
                   *['-I' + str(p) for p in (work, draft, wt1, bridge,
                      installer / 'hooks/webd', installer / 'runtime/common', installer / 'runtime/doubao/src')],
                   str(cls.wrapper), *[str(work / n) for n in ('ctl-config.c', 'declaration-reader.c',
                       'bound-channel.c', 'dispatch-draft.c', 'listen-window.c', 'bridge-view.c')],
                   *[str(bridge / n) for n in ('caps.c', 'caps_json.c', 'describe.c')],
                   str(installer / 'runtime/common/system-clock.c'), '-lm']
    dependencies = subprocess.run([*cls.command, '-M', '-MT', 'a07-input'],
                                  capture_output=True, text=True, timeout=60)
    if dependencies.returncode:
        raise AssertionError(dependencies.stdout + dependencies.stderr)
    paths = set()
    for line in dependencies.stdout.replace('\\\n', ' ').splitlines():
        if line.strip():
            paths.update(Path(name).resolve() for name in shlex.split(line.partition(':')[2]))
    closure = []
    used_sources = set()
    for source in sorted(paths):
        if source.is_relative_to(root):
            origin = str(source.relative_to(root))
            used_sources.add(origin)
        elif source.is_relative_to(work):
            origin = 'generated/' + str(source.relative_to(work))
            used_sources.update(name for name in source_hashes if '::' not in name and Path(name).name == source.name)
        else:
            origin = 'toolchain/' + str(source)
        closure.append({'path': str(source), 'origin': origin,
                        'sha256': hashlib.sha256(source.read_bytes()).hexdigest()})
    # Patch sources and extracted function bodies are inputs even though the
    # compiler sees their derived bytes. Keep both source and built identities.
    used_sources.update(name for name in source_hashes if name.endswith('.patch') or '::' in name)
    evidence = {'source_inputs': {name: source_hashes[name] for name in sorted(used_sources) if name in source_hashes},
                'compiler_dependencies': closure}
    print('A07 source-evidence=' + json.dumps(evidence, sort_keys=True), flush=True)
    (work / 'a07-source-inputs.json').write_text(json.dumps(source_hashes, indent=2) + '\n')
