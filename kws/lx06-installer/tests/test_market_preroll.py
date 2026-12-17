"""Exercise the enrollment shell and actual PCM reader with an isolated synthetic tap."""
import concurrent.futures, os, socket, struct, subprocess as sp, tempfile, time, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'hooks/xiaoai'
SCRIPT = (ROOT / 'hooks/wakeword/wake-training.sh').read_text()

class Preroll(unittest.TestCase):
    def test_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            source = (HERE / 'processed-mic-read.c').read_text()
            # Each case has its own working directory and datagram socket.
            (d/'read.c').write_text(source.replace('/tmp/lx06-mic','./mic'))
            sp.run(['cc','-O2','-I',HERE,d/'read.c','-o',d/'reader'],check=True)
            (d/'ctl').write_text('''#!/bin/sh
echo "$*" >>events
[ "$1" = kws ] || exit 1
if [ "$2" = off ]; then
    [ ! -e fail ] || exit 1
    touch blocked
else
    rm -f blocked
fi
''')
            (d/'ctl').chmod(0o700)
            (d/'synth').write_text("""#!/bin/sh
[ "$1" = --synthesize ] || exit 2
cat >prompt
printf sound
""")
            (d/'synth').chmod(0o700)
            (d/'aplay').write_text('''#!/bin/sh
[ -f blocked ] && [ "$(cat lx06-training-job/state)" = recording ] || exit 1
case "$4" in *beep*) touch cue; sleep .918;; esac
''')
            (d/'aplay').chmod(0o700)
            default = b''.join(struct.pack('<h',i%15000+1000) for i in range(16000))
            word = Path(os.environ['TEST_WORD_PCM']).read_bytes() if 'TEST_WORD_PCM' in os.environ else default

            def exercise(case):
                folder = d/case
                folder.mkdir()
                (folder/'lx06-openwakeword').mkdir()
                (folder/'lx06-openwakeword/capture-status').write_text('listening\n')
                (folder/'lx06-training-job').mkdir()
                s=SCRIPT.replace('/tmp/','./').replace('/usr/bin/flock','flock')
                s=s.replace('/usr/lib/lx06/xiaoai/xiaoai-ctl','../ctl')
                s=s.replace('/usr/bin/timeout -t 8 /usr/bin/lx06-model-audio','../synth')
                title='你好小智' if case=='normal' else '豆包豆包'
                s=s.replace('/usr/bin/aplay','../aplay').replace('/usr/lib/lx06/xiaoai/processed-mic-read','../reader')
                if case=='old':
                    s=s.replace('--preroll-ms 700','--preroll-ms 0')
                (folder/'capture.sh').write_text(s)
                result=folder/'raw'
                if case=='fail':
                    (folder/'fail').touch()
                    self.assertEqual(sp.run(['sh','capture.sh','raw','4',title],cwd=folder).returncode,20)
                    self.assertFalse(result.exists())
                    self.assertEqual((folder/'events').read_text().splitlines(),['kws off','kws on'])
                    return
                with sp.Popen(['sh','capture.sh','raw','4',title],cwd=folder) as proc, socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as tap:
                    try:
                        path=folder/'mic/enrollment.sock'
                        until=time.monotonic()+3
                        while not path.exists():
                            self.assertIsNone(proc.poll())
                            self.assertLess(time.monotonic(),until)
                            time.sleep(.005)
                        self.assertEqual((folder/'prompt').read_text(),f'请在提示音后，说“{title}”。')
                        tap.connect(str(path))
                        self.assertTrue((folder/'blocked').exists())
                        start=time.monotonic()
                        cue=None
                        onset=None
                        for seq in range(500):
                            if proc.poll() is not None:break
                            if cue is None and (folder/'cue').exists():
                                cue=seq
                                onset=cue+{'fast':45,'old':45,'normal':80,'late':165}.get(case,55)
                            if cue is not None and seq==cue+18 and case in ('cancel','mute'):
                                marker=folder/('mipns/mute' if case=='mute' else 'lx06-training-job/cancel')
                                marker.parent.mkdir(exist_ok=True)
                                marker.touch()
                            audio=bytes(320)
                            if onset is not None and seq>=onset:
                                pos=(seq-onset)*320
                                audio=word[pos:pos+320].ljust(320,b'\0')
                            if case!='gap' or seq!=90:
                                try:tap.send(struct.pack('<IIII',0x3141584c,seq,16000,len(audio))+audio)
                                except (ConnectionRefusedError,BrokenPipeError):break
                            time.sleep(max(0,start+(seq+1)*.01-time.monotonic()))
                        self.assertEqual(proc.wait(timeout=2),{'mute':23,'cancel':22,'gap':21}.get(case,0),case)
                    finally:
                        if proc.poll() is None:proc.kill()
                self.assertEqual((folder/'events').read_text().splitlines(),['kws off','kws on'])
                self.assertFalse((folder/'blocked').exists())
                raw=result.read_bytes()
                if case in ('cancel','mute','gap'):return
                self.assertLessEqual(len(raw),128000)
                if case=='old':
                    # The old gate opened about 550 ms into the 1 s word.
                    # Require the retained tail even with polling jitter.
                    self.assertFalse(word in raw)
                    self.assertTrue(word[-6400:] in raw)
                else:
                    self.assertGreater(raw.find(word),0,case)
                print(case,'start_ms',raw.find(word)//32,'duration_ms',len(raw)//32)
            with concurrent.futures.ThreadPoolExecutor(7) as pool:
                list(pool.map(exercise,['fast','normal','late','old','cancel','mute','gap','fail']))

if __name__=='__main__':
    unittest.main()
