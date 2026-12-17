"""Compose frozen native-tail/framed/VAD voice with reviewed native revocation.

No production/default/old candidate edits, device/account access or deployment.
The original framed ASR bytes, stable1600 and raw fallback remain unchanged.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess

import build_native_voice_revocation_experiment as revoke
import build_account_mic_frame_experiment as framed
import build_account_mic_frame_arm_experiment as arm

ROOT=revoke.ROOT
BASE=revoke.native.BASE
FROZEN=framed.BASE/'native-tail-framed-source-attempt2'
FROZEN_ARM=framed.BASE/'native-tail-framed-arm-attempt2/model-voice-v2'
FROZEN_ARM_SHA='695463322fe3464039bc3a692e3de642b6c396e85f72beb923d680e1968ffd02'
VOICE_NAME='src/runtime/model-adapter/model-voice.c'
ASR_NAME='src/runtime/common/control_asr.c'
EXPECTED_VOICE='e7398636465e5b6bc16912e979f9705692dd20a742ccb939132b9e89f0312e06'
EXPECTED_ASR='038f68e9cbabbf563ba87d088d399d24b222f77548b9627a503374f2691e60eb'
sha=revoke.sha

def control_interval(source):
    begin='  char text[2048];int result=lx06_control_asr_poll'
    end='  if(net.pid){\n'
    assert source.count(begin)==source.count(end)==1
    return source[source.index(begin):source.index(end)]

def verify_frozen():
    manifest=json.loads((FROZEN/'generation-report.json').read_text())
    assert manifest['passed'] and manifest['production_sources_unchanged']
    for name,digest in manifest['generated'].items():assert sha(FROZEN/name)==digest
    assert sha(FROZEN/VOICE_NAME)==EXPECTED_VOICE and sha(FROZEN/ASR_NAME)==EXPECTED_ASR
    assert sha(FROZEN_ARM)==FROZEN_ARM_SHA
    return manifest

def compose_source(original):
    assert revoke.native.hashlib.sha256(original.encode()).hexdigest()==EXPECTED_VOICE,'frozen input changed'
    result=revoke.compose_native_source(original)
    assert control_interval(result)==control_interval(original),'control/FINAL interval changed'
    for fragment in ('if(mic_framed){','}else\n  if(now>=next){','lxaf_stream_feed(&mic_stream,wire,',
                     'lx06_control_asr_feed_stamped(context->asr,1,aligned,'):
        assert fragment in result
    return result

def generate(out):
    manifest=verify_frozen();out.mkdir()
    for name in manifest['generated']:
        target=out/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(FROZEN/name,target)
    voice=out/VOICE_NAME;voice.write_text(compose_source(voice.read_text()))
    header=out/'src/runtime/model-adapter/experiments/native-voice-readiness.h'
    header.parent.mkdir();shutil.copyfile(revoke.HEADER,header)
    assert sha(out/ASR_NAME)==EXPECTED_ASR
    report=dict(scope='isolated frozen native-tail/framed/VAD plus readiness revocation',passed=True,
                production_sources_unchanged=True,actual_device=False,cloud_requests=0,
                source_candidate=FROZEN.name,source_arm_sha256=FROZEN_ARM_SHA,
                control_final_interval_unchanged=True,stable_ms=1600,raw_fallback=True,
                control_vad_allocation=False,readiness_header_sha256=sha(header),
                generated={p.relative_to(out).as_posix():sha(p) for p in sorted((out/'src').rglob('*')) if p.is_file()})
    (out/'generation-report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def main(args):
    assert os.geteuid()==0,'stock ARM/chroot checks require local build-host root'
    out=BASE/args.output_name
    assert out.parent==BASE and not out.exists(),'preserve previous evidence'
    inputs=[ROOT/name for name in framed.ORIGINALS]+[revoke.HEADER,Path(revoke.__file__),Path(__file__),
             ROOT/'tools/test_native_framed_voice_revocation_experiment.py',FROZEN/'generation-report.json',FROZEN_ARM]
    before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    generated=generate(out)
    tests=subprocess.run(['unshare','--net','python3',str(ROOT/'tools/test_native_framed_voice_revocation_experiment.py'),
                          '--candidate',str(out)],capture_output=True,text=True,timeout=300)
    (out/'host-fixtures.log').write_text(tests.stdout+tests.stderr)
    assert tests.returncode==0,'host fixtures failed; evidence preserved'
    host=json.loads(tests.stdout.splitlines()[-1]);assert host['passed']
    # Reuse the reviewed stock builder on the NEW source mirror. This also
    # repeats real-Opus shared-ASR and endpoint boundaries against stock ABI.
    arm_name=args.output_name+'-arm';assert not (framed.BASE/arm_name).exists()
    arm.main(out,arm_name)
    stock=framed.BASE/arm_name;stock_report=json.loads((stock/'report.json').read_text())
    binary=stock/'model-voice-v2';shutil.copyfile(binary,out/'model-voice-native-framed-revocation')
    assert before=={str(p.relative_to(ROOT)):sha(p) for p in inputs},'input changed'
    verify_frozen()
    report=dict(kind='isolated_native_framed_voice_revocation',passed=True,inputs=before,
                binary_sha256=sha(binary),binary_bytes=binary.stat().st_size,
                generated_voice_sha256=sha(out/VOICE_NAME),generated_asr_sha256=sha(out/ASR_NAME),
                generated=generated,host_fixtures=host,stock_arm_report=str((stock/'report.json').relative_to(ROOT)),
                stock_glibc_225=stock_report['stock_glibc_225'],stock_fixtures=stock_report['fixtures'],
                source_arm_sha256=FROZEN_ARM_SHA,stable_ms=1600,raw_fallback=True,
                control_final_interval_unchanged=True,check_interval_ms=25,existing_TERM_grace_ms=80,
                production_changed=False,device_accessed=False,accounts_accessed=False,cloud_requests=0,
                readiness_wait_blocks_asr=False,initial_missing_marker_selects_stock=True,
                initial_missing_marker_does_not_latch_revoked=True,active_revocation_latches_stock=True,
                limitations=['Host mock readiness is not SDK capability acceptance.',
                             'Initial missing READY chooses stock for that complete question without blocking ASR.',
                             'Later complete questions may pin native after async WARM publishes READY.',
                             'After active revocation the session stays stock even if READY returns.',
                             'Physical mute timing, device load and real WARM/publication timing need device acceptance.'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-name',required=True);main(p.parse_args())
