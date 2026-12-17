"""Generated shell/C lifecycle checks in an offline fake-official transport.

No endpoint is contacted. The inherited v3 checks remain unchanged; the added
cases exercise retries, no duplicate login generation, and truthful cancellation.
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import unittest

HERE = Path(__file__).resolve().parent


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = load_module("qianwen_v3_tests", HERE.parent / "test_qianwen.py")
builder = load_module("qianwen_v4_builder", HERE / "build_qianwen.py")

FAKE_CURL = r'''#!/usr/bin/env python3
import json,os,sys,re
from pathlib import Path
a=sys.argv[1:];root=Path(os.environ['FIXTURE']);url=a[-1]
def arg(k):return a[a.index(k)+1] if k in a else ''
fixture=json.loads((root/'fixture.json').read_text())
body=Path(arg('--data-binary')[1:]).read_text();jar=Path(arg('--cookie-jar'))
config=Path(arg('--config')).read_text();device=re.search(r'qw-utdid: ([^"\n]+)',config)
with (root/'calls').open('a') as f:f.write(json.dumps({'url':url,'body':body,'deviceid':device[1] if device else None})+'\n')
routes={'/qrcode/generate':'generate','/qrcode/status':'status','/qrcode/cancel':'cancel','/growth/user/benefit/user/member/info':'identity'}
kind=next((v for k,v in routes.items() if url.endswith(k)),None)
if kind is None:raise SystemExit('unexpected fixture URL; real transport is unavailable')
counter=root/('count-'+kind);n=int(counter.read_text()) if counter.exists() else 0;counter.write_text(str(n+1))
replies=fixture.get('responses',{}).get(kind,[]);reply=replies[n] if n<len(replies) else {}
status=reply.get('status',200);curl_error=reply.get('curl',0)
if reply.get('risk'):
 result={'rgv587_flag':True,'url':'https://verification.invalid/private-challenge'}
elif curl_error or not 200<=status<300:result={}
elif kind=='generate':
 jar.write_text('# Netscape HTTP Cookie File\n.qianwen.com\tTRUE\t/\tTRUE\t2147483647\tprelogin\tfixture-pending-cookie\n')
 result={'success':True,'failed':False,'data':{'requestId':fixture.get('requestid','fixture-request-id'),'expiresAt':2000000000000}}
 if fixture.get('risk'):result={'rgv587_flag':True,'url':'https://verification.invalid/private-challenge'}
elif kind=='status':
 states=fixture.get('states',['SUCCESS']);s=states[min(n,len(states)-1)]
 result={'data':{'status':s}}
 if s.upper()=='SUCCESS' and not fixture.get('no_cookie'):
  if fixture.get('comment_cookie'):jar.write_text('# Netscape HTTP Cookie File\n# fixture-auth-cookie\n')
  else:jar.write_text('# Netscape HTTP Cookie File\n'+fixture.get('cookie_domain','.qianwen.com')+'\t'+fixture.get('cookie_subdomains','TRUE')+'\t/\tTRUE\t'+str(fixture.get('cookie_expiry',2147483647))+'\tlogin\tfixture-auth-cookie\n')
elif kind=='cancel':result={'success':True,'failed':False}
elif kind=='identity':
 if 'fixture-auth-cookie' in jar.read_text() and not fixture.get('identity_rejected'):
  result={'success':True,'failed':False,'data':{'userId':fixture.get('subject','fixture-subject')}}
 else:result={'success':False,'failed':True,'errorCode':'LOGIN_EXPIRED'}
if reply.get('expire_pending'):(root/'pending'/'created').write_text('0')
Path(arg('--output')).write_text(json.dumps(result));sys.stdout.write(str(status))
raise SystemExit(curl_error)
'''


class QianwenV4Test(base.QianwenTest):
    def setUp(self):
        # Reuse the unchanged original shell/C fixtures against the newly
        # generated candidate; never patch or overwrite the v3 source/upload.
        original = base.builder
        try:
            base.builder = builder
            super().setUp()
        finally:
            base.builder = original
        (self.p / 'bin' / 'curl').write_text(FAKE_CURL)

    def script_responses(self, responses):
        self.fixture['responses'] = responses
        self.write_fixture()
        for counter in self.p.glob('count-*'):
            counter.unlink()

    def calls(self):
        return [json.loads(line) for line in (self.p / 'calls').read_text().splitlines()]

    def test_repeated_login_reuses_the_same_request_without_network(self):
        first = self.event('login')
        created = (self.pending / 'created').read_bytes()
        second = self.event('login')
        self.assertEqual(first['link'], second['link'])
        self.assertEqual(second['step'], 'authorize')
        self.assertEqual((self.pending / 'created').read_bytes(), created)
        self.assertEqual(len(self.calls()), 1)

    def test_network_timeout_keeps_pending_until_next_status(self):
        self.fixture['states'] = ['INIT', 'SUCCESS']
        self.script_responses({'status': [{'curl': 28, 'status': 0}]})
        self.event('login')
        before = {p.name: p.read_bytes() for p in self.pending.iterdir()}
        self.assertEqual(self.event('status')['step'], 'authorize')
        self.assertEqual({p.name: p.read_bytes() for p in self.pending.iterdir()}, before)
        self.assertFalse((self.root / 'session.json').exists())
        self.assertEqual(self.event('status')['step'], 'configure')
        self.assertEqual(sum(x['url'].endswith('/generate') for x in self.calls()), 1)

    def test_http_503_keeps_pending_without_replacing_existing_session(self):
        self.logged_in()
        old = (self.root / 'session.json').read_bytes()
        self.script_responses({'status': [{'status': 503}]})
        self.event('login')
        self.assertEqual(self.event('status')['step'], 'authorize')
        self.assertTrue(self.pending.exists())
        self.assertEqual((self.root / 'session.json').read_bytes(), old)
        self.assertEqual(self.event('status')['step'], 'configure')

    def test_approval_with_transient_identity_failure_is_not_saved(self):
        self.script_responses({'identity': [{'status': 503}]})
        self.event('login')
        first = self.event('status')
        self.assertEqual(first['step'], 'authorize')
        self.assertIn('未保存', first['message'])
        self.assertTrue(self.pending.exists())
        self.assertFalse((self.root / 'session.json').exists())
        self.assertEqual(self.event('status')['step'], 'configure')

    def test_retryable_http_status_with_risk_body_is_terminal(self):
        self.logged_in()
        old = (self.root / 'session.json').read_bytes()
        self.script_responses({'status': [{'status': 429, 'risk': True}]})
        self.event('login')
        result = self.call('status')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)['step'], 'login')
        self.assertFalse(self.pending.exists())
        self.assertEqual((self.root / 'session.json').read_bytes(), old)

    def test_hard_transport_or_http_rejection_does_not_retry(self):
        for response in ({'status': 403}, {'curl': 60, 'status': 0}, {'curl': 63, 'status': 200}):
            with self.subTest(response=response):
                self.script_responses({'status': [response]})
                self.event('login')
                self.assertNotEqual(self.call('status').returncode, 0)
                self.assertFalse(self.pending.exists())
                self.assertFalse((self.root / 'session.json').exists())

    def test_website_preserves_step_and_never_requests_another_login(self):
        self.assertEqual(self.event('website')['step'], 'login')
        self.assertFalse((self.p / 'calls').exists())
        self.event('login')
        before = len(self.calls())
        event = self.event('website')
        self.assertEqual(event['step'], 'authorize')
        self.assertEqual(event['link'], 'https://www.qianwen.com/')
        self.assertEqual(event['linkLabel'], '打开国内千问官网')
        self.assertEqual(len(self.calls()), before)
        self.assertEqual(self.event('status')['step'], 'configure')
        before = len(self.calls())
        self.assertEqual(self.event('website')['step'], 'configure')
        self.assertEqual(len(self.calls()), before)

    def test_transient_cancel_does_not_claim_revocation_or_drop_request(self):
        self.logged_in()
        old = (self.root / 'session.json').read_bytes()
        self.script_responses({'cancel': [{'status': 503}]})
        self.event('login')
        requestid = (self.pending / 'requestid').read_bytes()
        first = self.event('cancel')
        self.assertEqual(first['step'], 'authorize')
        self.assertIn('暂未收到官方取消确认', first['message'])
        self.assertEqual((self.pending / 'requestid').read_bytes(), requestid)
        self.assertEqual((self.root / 'session.json').read_bytes(), old)
        self.assertEqual(self.event('cancel')['step'], 'login')
        self.assertFalse(self.pending.exists())
        self.assertEqual((self.root / 'session.json').read_bytes(), old)

    def test_denied_cancel_clears_local_wait_without_claiming_server_cancel(self):
        self.script_responses({'cancel': [{'status': 403}]})
        self.event('login')
        event = self.event('cancel')
        self.assertEqual(event['step'], 'login')
        self.assertIn('官方未确认取消', event['message'])
        self.assertIn('仍可能', event['message'])
        self.assertFalse(self.pending.exists())

    def test_expiry_after_transient_is_bounded_without_further_http(self):
        self.script_responses({'status': [{'status': 429}]})
        self.event('login')
        self.assertEqual(self.event('status')['step'], 'authorize')
        before = len(self.calls())
        (self.pending / 'created').write_text('0')
        self.assertEqual(self.event('status')['step'], 'login')
        self.assertEqual(len(self.calls()), before)
        self.assertFalse(self.pending.exists())

    def test_late_identity_cannot_revive_expired_pending(self):
        self.script_responses({'identity': [{'expire_pending': True}]})
        self.event('login')
        event = self.event('status')
        self.assertEqual(event['step'], 'login')
        self.assertIn('已过期', event['message'])
        self.assertFalse(self.pending.exists())
        self.assertFalse((self.root / 'session.json').exists())

    def test_saved_session_network_failure_keeps_state_without_false_success(self):
        self.logged_in()
        old = (self.root / 'session.json').read_bytes()
        self.script_responses({'identity': [{'status': 503}]})
        event = self.event('status')
        self.assertEqual(event['step'], 'configure')
        self.assertIn('本次检查尚未通过', event['message'])
        self.assertEqual((self.root / 'session.json').read_bytes(), old)
        self.assertFalse(self.pending.exists())
        self.assertEqual(self.event('status')['step'], 'configure')

    def test_generated_output_refuses_to_overwrite_previous_candidate(self):
        old = self.script.read_bytes()
        with self.assertRaises(FileExistsError):
            builder.build(self.script, self.codec)
        self.assertEqual(self.script.read_bytes(), old)


if __name__ == '__main__':
    unittest.main()
