"""Generate isolated uploads and real adapter/request fixtures for Grok low.

Only exact grok-4.7/4.6/4.5 get the documented Responses reasoning field.
No account/device/provider access, deployment, firmware build or old edits.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
ADAPTER=ROOT/'runtime/model-adapter'
BASE=ROOT/'build/rc24-native-tts-offline'
sys.path.insert(0,str(ADAPTER))
import build_accounts

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main(args):
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',args.output_name)
    out=BASE/args.output_name;assert not out.exists(),'preserve existing candidates'
    names=['grok-account.sh','chatgpt-account.sh','account-common.sh','account-voice.sh','build_accounts.py',
           'account_runtime.py','extension_flow.py','model-tool.c','test_accounts.py','test_account_http.py','test_account_preconnect.py']
    inputs=[ADAPTER/name for name in names]+[Path(__file__),ROOT/'tools/test_native_account_voice_experiment.py']
    before={p.relative_to(ROOT).as_posix():sha(p) for p in inputs}
    out.mkdir();build_accounts.build(out/'scripts',candidate=False,speed_runtime=False)
    for p in (out/'scripts').glob('*.sh'):subprocess.run(['sh','-n',str(p)],check=True)
    tests=['test_accounts','test_account_http','test_account_preconnect',
           'test_native_account_voice_experiment.GeneratorTest.test_default_outputs_still_match_frozen_attempt1',
           'test_native_account_voice_experiment.GeneratorTest.test_explicit_http_precedes_warm_and_is_inherited_by_requests',
           'test_native_account_voice_experiment.GeneratorTest.test_only_two_uploads_preserve_extension_and_account_prefix']
    env=dict(os.environ,PYTHONPATH=str(ROOT/'tools')+os.pathsep+str(ADAPTER))
    result=subprocess.run(['unshare','--net','sh','-c','ip link set lo up && exec "$@"','fixture',sys.executable,
                           '-m','unittest','-v',*tests],cwd=ADAPTER,env=env,capture_output=True,text=True,timeout=180)
    (out/'host-fixtures.log').write_text(result.stdout+result.stderr)
    assert result.returncode==0,'real generated-adapter fixtures failed; evidence preserved'
    match=re.search(r'Ran ([0-9]+) tests? in ',result.stderr);assert match
    assert before=={p.relative_to(ROOT).as_posix():sha(p) for p in inputs},'input changed'
    report=dict(kind='isolated_grok_documented_low_reasoning',passed=True,tests=int(match[1]),inputs=before,
                scripts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted((out/'scripts').glob('*.sh'))},
                exact_model_ids=['grok-4.7','grok-4.6','grok-4.5'],reasoning={'effort':'low'},
                text_and_model_request_executed=True,private_http_pool_request_files_exercised=True,
                custom_and_similar_ids_unchanged=True,other_provider_options_preserved=True,
                model_selection_changed=False,extension_schema_changed=False,production_c_changed=False,
                official_source='https://docs.x.ai/developers/model-capabilities/text/reasoning',
                official_evidence_date='2026-11-01',official_default_reasoning_effort='high',
                none_sent=False,old_candidates_changed=False,device_accessed=False,accounts_accessed=False,
                cloud_inference_requests=0,network='isolated namespace with loopback only; synthetic peers',
                limitations=['Account proxy acceptance and speed improvement still require root speaker A/B.',
                             'Only three exact documented model IDs receive this option; no alias capability inference.',
                             'Low can trade reasoning depth for lower latency; it does not guarantee a fixed response time.'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-name',required=True);main(p.parse_args())
