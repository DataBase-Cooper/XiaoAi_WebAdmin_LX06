"""Private receipt -> real Web dispatcher. This fixture does not decide acoustic identity."""
import fcntl
import os
import subprocess
import time

from test_ww_synthetic_full_route import RouteFixture, WORDS

class PairedDispatch(RouteFixture):
    def test_current_two_stream_receipt_and_session_fences(self):
        epoch = subprocess.check_output([self.exe, 'snapshot'], text=True).strip()
        event = self.root/'lx06-ww-event.paired'
        request = self.root/'lx06-native-request'
        marker = self.root/'home/paired-capture-v1'
        source = '12'*16
        stock = '34'*16
        def issue(mod=None, trailer=None):
            stamp = time.monotonic_ns()//1_000_000
            fields = [WORDS[0], '.10', stock, '320', '16320', source, epoch, '123', '16123', str(stamp)]
            for i, v in (mod or {}).items(): fields[i] = str(v)
            if trailer is not None: fields.append(trailer)
            with open(event, 'w') as out:
                os.fchmod(out.fileno(), 0o600)
                out.write(' '.join(fields)+'\n')
            self.poll()
            return stamp
        issue()
        self.assertFalse(request.exists())
        event.unlink()
        marker.touch()
        for mod in ({2:source},{2:'0'*32},{3:'-1'},{3:321},{4:16000},
                    {7:200},{8:123},{9:1},{9:2**64},{6:'56'*16},{0:'无关词'},{1:'.20'}):
            issue(mod)
            self.assertFalse(request.exists(),mod)
        with open(self.root/'session','rb') as owner:
            fcntl.flock(owner,fcntl.LOCK_EX)
            issue()
            self.assertFalse(request.exists())
        stamp=issue()
        self.assertEqual(request.read_text(),f'wake3 {epoch} {source} 123 16123 {stamp+3000}\n')
        request.unlink()
        issue({1:'.20'},'cloud')
        self.assertFalse(request.exists(), 'cloud switch is off')
        stamp=issue({1:'.20'},'local-near')
        self.assertEqual(request.read_text(),f'wake3 {epoch} {source} 123 16123 {stamp+3000}\n')
        request.unlink()
        issue({1:'.208'},'local-near')
        self.assertFalse(request.exists(), 'local score outside the near band')
        (self.root/'data/cloud-verify').write_text('on\n')
        issue({1:'.20'},'local-near')
        self.assertFalse(request.exists(), 'cloud is enabled at consumption')
        for score,trailer in (('.208','cloud'),('.20','cloud extra'),('.20',''),('.20',None)):
            issue({1:score},trailer)
            self.assertFalse(request.exists(), (score,trailer))
        stamp=issue({1:'.20'},'cloud')
        self.assertEqual(request.read_text(),f'wake3 {epoch} {source} 123 16123 {stamp+3000}\n')
        request.unlink()
        config=self.root/'data/wakeword.conf'
        original=config.read_text()
        config.write_text(original.replace('threshold=0.18','threshold=0.26'))
        stamp=issue({1:'.289'},'cloud')
        self.assertEqual(request.read_text(),f'wake3 {epoch} {source} 123 16123 {stamp+3000}\n')
        request.unlink()
        issue({1:'.296'},'cloud')
        self.assertFalse(request.exists(), 'a matching cloud receipt must still respect the absolute ceiling')
        config.write_text(original.replace('threshold=0.18','threshold=0.23'))
        (self.root/'data/cloud-verify').write_text('off\n')
        issue({1:'.251'},'local-near')
        self.assertFalse(request.exists(), 'local score exceeds the absolute ceiling')
        for score, rival in (('.256','0.280'),('.266','0.310'),('.251','nan'),('.251','0.29 extra')):
            issue({1:score}, 'local-near-separated '+rival)
            self.assertFalse(request.exists(), (score,rival))
        stamp=issue({1:'.257'},'local-near-separated 0.290')
        self.assertEqual(request.read_text(),f'wake3 {epoch} {source} 123 16123 {stamp+3000}\n')
        request.unlink()
        config_text=config.read_text()
        config.write_text(config_text.replace('threshold=0.23','threshold=0.211471'))
        for score,rival in (('.256','0.291'),('.259','0.310')):
            issue({1:score},'local-near-separated '+rival)
            self.assertFalse(request.exists(), (score,rival))
        stamp=issue({1:'.256'},'local-near-separated 0.301')
        self.assertEqual(request.read_text(),f'wake3 {epoch} {source} 123 16123 {stamp+3000}\n')
        request.unlink()
        other=self.root/'lx06-ww-event.epoch'
        other.write_text(f'{WORDS[0]} 0.1 {source} {epoch} 0 16000 {stamp}\n')
        other.chmod(0o600)
        self.poll()
        self.assertFalse(request.exists())
