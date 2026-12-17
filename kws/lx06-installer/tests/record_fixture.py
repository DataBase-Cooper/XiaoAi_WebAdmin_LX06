"""Run the complete enrollment shell with isolated audio processes and paths."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import tempfile
from wake_log_fixture import relocate_wake_log

SOURCE=Path(__file__).resolve().parents[1]/'hooks/wakeword/ww-record.sh'

@contextmanager
def recorder_fixture():
    with tempfile.TemporaryDirectory(dir=os.environ.get('LX06_TEST_SCRATCH')) as td:
        root=Path(td); runtime=root/'runtime'; runtime.mkdir()
        for name in ('ww-prompt.mp3','ww-test.mp3','ww-ready.wav'):
            (runtime/name).write_bytes(b'fixture')
        player=root/'player'
        player.write_text('''#!/usr/bin/env python3
import os,sys,time
from pathlib import Path
r=Path(os.environ['RECORD_FIXTURE']); cue=sys.argv[1]=='-q'
with (r/'events').open('a') as f:f.write(('cue' if cue else 'prompt')+'\\n')
if os.environ.get('FAIL_STAGE')==('cue' if cue else 'prompt'):sys.exit(7)
if cue:
    assert (r/'reader-ready').exists()
    assert not (r/'audio-delivered').exists()
    time.sleep(.05)
''')
        reader=root/'reader'
        reader.write_text('''#!/usr/bin/env python3
import os,sys,time
from pathlib import Path
r=Path(os.environ['RECORD_FIXTURE']); (r/'reader.pid').write_text(str(os.getpid()))
assert '--kws-epoch' not in sys.argv
if os.environ.get('FAIL_STAGE')=='reader':sys.exit(3)
ready=Path(sys.argv[sys.argv.index('--ready-file')+1]); gate=Path(sys.argv[sys.argv.index('--gate-file')+1])
(r/'reader-ready').touch();ready.touch()
while not gate.exists():time.sleep(.01)
(r/'audio-delivered').touch()
sys.stdout.buffer.write(b'captured-real-frame-fixture');sys.stdout.buffer.flush()
''')
        template=runtime/'wakeword_template'
        template.write_text('''#!/usr/bin/env python3
import os,sys
from pathlib import Path
r=Path(os.environ['RECORD_FIXTURE']);(r/'capture.pid').write_text(str(os.getpid()))
if sys.argv[1]=='quality': sys.exit(3 if os.environ.get('FAIL_STAGE')=='quality' else 0)
if sys.argv[1]=='score':
    name,model=sys.argv[3].split('=',1)
    assert Path(model)==r/'data/models'/f'{name}.lwt'
    assert Path(model).read_bytes()==b'stock model'
    assert Path(sys.argv[2]).read_bytes()==b'captured-real-frame-fixture'
    print('SCORE',name,'0.15')
    sys.exit(0)
assert sys.argv[1]=='capture'
pcm=sys.stdin.buffer.read()
if not pcm:sys.exit(3)
Path(sys.argv[2]).write_bytes(pcm)
''')
        for file in (player,reader,template):file.chmod(0o755)
        source=SOURCE.read_text().replace('base=/usr/lib/lx06/wakeword','base='+str(runtime))
        source=source.replace('reader=/usr/lib/lx06/xiaoai/processed-mic-read','reader='+str(reader))
        source=source.replace('data=/data/wakeword','data='+str(root/'data'))
        source=source.replace('/tmp/lx06-ww-record-state',str(root/'record-state'))
        source=relocate_wake_log(source,root/'wake.log')
        source=source.replace('/tmp/ww-',str(root/'ww-')).replace('/tmp/lx06-ww-mutate.lock',str(root/'mutate.lock'))
        source=source.replace('/tmp/lx06-wake-validation-samples',str(root/'transient-samples'))
        source=source.replace('/usr/bin/miplayer',str(player)).replace('/usr/bin/aplay',str(player))
        (root/'record.sh').write_text(source)
        def run(stage='', replace=None, mode=''):
            args=['sh',str(root/'record.sh'),'小智小智']
            if mode or replace is not None: args.append(mode)
            if replace is not None: args.append(str(replace))
            result=subprocess.run(args,env=dict(os.environ,RECORD_FIXTURE=str(root),FAIL_STAGE=stage),capture_output=True,text=True,timeout=8)
            path=root/'record-state'
            state=json.loads(path.read_text()) if path.exists() else None
            return result,state
        yield root,run

def assert_children_gone(test,root):
    for pidfile in root.glob('*.pid'):
        with test.assertRaises(ProcessLookupError,msg=str(pidfile)):
            os.kill(int(pidfile.read_text()),0)
    test.assertFalse((root/'ww-record-lock').exists())
    test.assertFalse(list(root.glob('ww-record-[0-9]*')))
