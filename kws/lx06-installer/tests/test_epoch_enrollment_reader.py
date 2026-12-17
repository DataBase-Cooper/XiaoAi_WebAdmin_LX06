"""Exercise ready, cue gate and same-interval pre-roll with real credentialled datagrams."""
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import wave

from test_wake_epoch_stream import BYTES, FIRST, IDLE, NEW_IDLE, SAMPLES, frame, waveform

HOOK = Path(__file__).resolve().parents[1]/'hooks/xiaoai'


class EpochEnrollmentReader(unittest.TestCase):
    def test_web_train_publishes_only_to_the_selected_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            wake=HOOK.parent/'wakeword'
            base=root/'runtime'
            data=root/'data'
            base.mkdir()
            profile=data/'profiles/raw-slot4-hp65-g8-kwe2-v2'
            word='小智小智'
            profile.mkdir(parents=True)
            recs=data/'recs'/word
            recs.mkdir(parents=True)
            (profile/'capture-domain').write_text('raw-slot4-hp65-g8-kwe2-v2\n')
            (base/'epoch-capture-v2').touch()
            old=b'preserved-settings\n'
            (profile/'wakeword.conf').write_bytes(old)
            (data/'wakeword.conf').write_text(f'word={word}|enabled=1|link=trial.sh\n')
            for idx in range(3):
                with wave.open(str(recs/f'{idx+1}.wav'),'wb') as w:
                    w.setparams((1,2,16000,0,'NONE',''))
                    w.writeframes(waveform(440+idx*.5))
            for name, flags in [('wakeword_template',['-DWW_MFCC=3']),('wakeword_calibrate',[]),
                                ('ww_store',['-DWW_STORE_TOOL'])]:
                subprocess.run(['gcc','-O3','-ffast-math',*flags,str(wake/f'{name}.c'),'-lm','-o',str(base/name)],
                               check=True,capture_output=True)
            script=(wake/'ww-train.sh').read_text().replace('/usr/lib/lx06/wakeword',str(base))
            script=script.replace('/data/wakeword',str(data)).replace('/tmp/lx06-',str(root)+'/lx06-')
            (base/'ww-train.sh').write_text(script)
            subprocess.run(['sh',str(base/'ww-train.sh'),word],check=True,capture_output=True)
            self.assertEqual((profile/'wakeword.conf').read_bytes(),old)
            self.assertFalse((profile/'models').exists())
            self.assertTrue((data/'models'/f'{word}.lwt').is_file())
            self.assertIn('link=trial.sh',(data/'wakeword.conf').read_text())
            self.assertTrue((root/'lx06-wake-joint').is_dir())

    def test_gate_discards_previous_epoch_and_keeps_complete_framed_preroll(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            reader=root/'reader'
            source=root/'reader.c'
            mic=root/'mic'
            mic.mkdir()
            source.write_text((HOOK/'processed-mic-read.c').read_text().replace('/tmp/lx06-mic', str(mic)))
            subprocess.run(['gcc','-O2','-I',str(HOOK),f'-DKWS_PRODUCER_EXE="{os.path.realpath(sys.executable)}"',
                            str(source),'-o',str(reader)], check=True)
            ready,gate=root/'ready',root/'gate'
            proc=subprocess.Popen([str(reader),'--name','enrollment','--kws-epoch','--dur','5',
                                   '--ready-file',str(ready),'--gate-file',str(gate),'--preroll-ms','40'],
                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            try:
                def wait(path):
                    end=time.monotonic()+3
                    while time.monotonic()<end and not path.exists() and proc.poll() is None:
                        time.sleep(.005)
                    self.assertTrue(path.exists())
                endpoint=mic/'enrollment.ke2'
                wait(endpoint)
                with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as sock:
                    def send(n,idle):
                        raw=frame(bytes([n])*BYTES,FIRST+n*SAMPLES,idle=idle)
                        sock.sendto(raw,str(endpoint))
                        return raw
                    send(0,IDLE)
                    wait(ready)
                    self.assertFalse(select.select([proc.stdout],[],[],.03)[0])
                    gate.touch()
                    first=send(1,NEW_IDLE)
                    following=send(2,NEW_IDLE)
                    self.assertTrue(select.select([proc.stdout],[],[],1)[0])
                    self.assertEqual(proc.stdout.read(len(first)+len(following)),first+following)
            finally:
                proc.terminate()
                proc.communicate(timeout=4)
