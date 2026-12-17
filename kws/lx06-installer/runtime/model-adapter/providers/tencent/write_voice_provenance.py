"""Record isolated Hunyuan candidate inputs, stable-tail diff and checks.

This does not rebuild or run uploads. Refuse overwriting earlier evidence and
verify the four previously delivered uploads plus their codec are unchanged.
"""
import datetime
import difflib
import hashlib
import json
from pathlib import Path
import shlex

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def record(name):
    data=(ROOT/name).read_bytes()
    return dict(path=name,bytes=len(data),sha256=sha(data))


def main():
    output=ROOT/'build/new-providers/hunyuan-voice-provenance.json'
    if output.exists():
        raise FileExistsError('Preserve existing provenance')
    immutable={
        'build/new-providers/provider-codec':'064d8876a7c94ba45a195994366c8db4b083499563caab142ca30a523856c181',
        'build/new-providers/scripts/gemini_account.sh':'deac933e9fc12a472fc7387c92a0eb2cdfde50da06941a0742977647174354c9',
        'build/new-providers/research/qianwen_account.sh':'dba4ca9d5488d77028b07ace7bac71839cefd60e8fa38aef2ff7b671d5b8c325',
        'build/new-providers/research/hunyuan_login_test.sh':'7127e948129e368d9e279b93f6ac2ef013d1228d7f9699a6fcc488d88ab7f08f',
        'build/new-providers/research/yuanbao_login_test.sh':'8233ba977cba51baac060b020707979bd6ad712da6c5cbc65c87e73acd2fa2ec',
    }
    for name,expected in immutable.items():
        if record(name)['sha256']!=expected:
            raise ValueError('Previously delivered bytes changed: '+name)
    voice_path='build/rc23-scripts/grok_account.sh'
    candidate_path='build/new-providers/voice-candidates/hunyuan_account.sh'
    marker=b'# Included independently in each upload.'
    frozen=(ROOT/voice_path).read_bytes().split(marker,1)[1]
    original=marker+frozen
    candidate=marker+(ROOT/candidate_path).read_bytes().split(marker,1)[1]
    additions=[b'    export LX06_TENCENT_CHAT_STATE="$SESSION/tencent-chat"\n',
               b'        rm -f "$SESSION/tencent-chat"\n']
    reverted=candidate
    for line in additions:
        if reverted.count(line)!=1:
            raise ValueError('Authorized tail addition missing or ambiguous')
        reverted=reverted.replace(line,b'')
    if reverted!=original or sha(original)!='a631988eb959c57844ad75362c2b6e3b70c6059e6432bfb57ebe8c85d1d3f09a':
        raise ValueError('Frozen audio scheduling changed')
    source_names=[
        'runtime/model-adapter/providers/provider-codec.c',
        'runtime/model-adapter/providers/build-codec.sh',
        'hooks/webd/shim225.c',
        'runtime/model-adapter/providers/tencent/build_voice_candidate.py',
        'runtime/model-adapter/providers/tencent/hunyuan-voice.sh',
        'runtime/model-adapter/providers/tencent/session-login.sh',
        'runtime/model-adapter/providers/gemini/build_gemini.py',
        'runtime/model-adapter/account-common.sh',
        'runtime/model-adapter/providers/test_provider_codec.py',
        'runtime/model-adapter/providers/tencent/test_hunyuan_voice.py',
        'runtime/model-adapter/providers/tencent/test_tencent.py',
        'runtime/model-adapter/providers/verify_arm_codec.py',
        'runtime/model-adapter/providers/verify_uploads_arm.py',
        'runtime/model-adapter/providers/tencent/write_voice_provenance.py',
        'runtime/model-adapter/providers/tencent/VOICE_CANDIDATE.md',
    ]
    checks_path='build/new-providers/hunyuan-voice-test-results.json'
    checks=json.loads((ROOT/checks_path).read_text())
    if any(c['exit_code']!=0 for c in checks['commands']):
        raise ValueError('A recorded check failed')
    packed_path='build/new-providers/hunyuan-voice-packed-arm-final.json'
    packed=json.loads((ROOT/packed_path).read_text())
    if packed['scripts'][0]['sha256']!=record(candidate_path)['sha256']:
        raise ValueError('Packed verification is for another candidate')
    document=dict(
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        status='isolated_unaccepted_voice_candidate',
        build_working_directory='/mnt/c/Users/developer/lx04-reverse/kws/lx06-installer',
        build_commands=[
            'bash runtime/model-adapter/providers/build-codec.sh /mnt/c/Users/developer/lx04-reverse/kws/lx06-installer/build/new-providers/provider-codec-tencent',
            'python3 runtime/model-adapter/providers/tencent/build_voice_candidate.py build/new-providers/voice-candidates/hunyuan_account.sh --codec build/new-providers/provider-codec-tencent --voice-source build/rc23-scripts/grok_account.sh',
        ],
        source_inputs=[record(name) for name in source_names],
        helper=record('build/new-providers/provider-codec-tencent'),
        candidate=record(candidate_path),
        preserved_artifacts=[record(name) for name in immutable],
        voice_tail=dict(source=record(voice_path),original_tail_sha256=sha(original),
                        candidate_tail_sha256=sha(candidate),
                        exact_authorized_additions=[line.decode() for line in additions],
                        unified_diff=''.join(difflib.unified_diff(original.decode().splitlines(True),candidate.decode().splitlines(True),
                                                                 fromfile='rc23-stable-tail',tofile='hunyuan-candidate-tail')),
                        all_other_tail_bytes_identical=True),
        static_protocol_evidence=[record('build/provider-research/'+name) for name in
                                  ['studio-9.public.js','studio-hyweb-full.public.js','yuanbao-12.public.js','yuanbao-13.public.js']],
        tests=dict(report=record(checks_path),commands=[dict(command=shlex.join(c['command']),exit_code=c['exit_code'],
                    elapsed_seconds=c['elapsed_seconds']) for c in checks['commands']],
                   host_ubsan_codec_cases=10,actual_arm_codec_cases=10,hunyuan_shell_cases=9,tencent_login_shell_cases=14,
                   packed_arm_report=record(packed_path)),
        constraints=dict(provider_requests=False,real_account_login=False,sms_requests=False,speaker_access=False,
                         deployed=False,rc23_modified=False,audio_scheduling_modified=False,real_voice_acceptance=False,
                         cross_turn_tls_reuse=False,server_conversation_id_storage='per-voice-session private TMP only'),
        limitations=[
            'Real official SMS/login acceptance and long-term cookies remain unverified.',
            'No real inference, TTS, interruption timing or speaker audio acceptance was performed.',
            'Cookie-aware curl SSE is incremental but does not reuse TLS across spoken turns.',
            'Post-stream identity verification adds a request before emitting done.',
            'The packed-settings test injects an explicitly fake catalogue only into a disconnected disposable chroot.',
            'Yuanbao chat needs the official Qimei/Uskey SDK state; no Yuanbao voice candidate was made.',
        ])
    output.write_text(json.dumps(document,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps(dict(output=str(output),helper_sha256=document['helper']['sha256'],
                          candidate_sha256=document['candidate']['sha256'],preserved_artifacts_verified=len(immutable))))


if __name__=='__main__':
    main()
