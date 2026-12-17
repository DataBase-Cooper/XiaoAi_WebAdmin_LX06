"""Generate an isolated native-TTS voice/account A/B candidate; never deploy.

Production model-voice/account sources are read only. Every source edit has an
exact, counted anchor. Grok/ChatGPT uploads keep their login/config/extension
code and use explicitly nominated TMP helpers only in the voice worker.
Run on the Linux/WSL build host. No login script, account or device is accessed.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / "runtime/model-adapter"
SOURCE = ADAPTER / "model-voice.c"
TAIL = ADAPTER / "account-voice.sh"
IMAGE = ROOT / "build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs"
BASE = ROOT / "build/rc24-native-tts-offline"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise ValueError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def candidate_source(original):
    text = replace_once(original,
        "static int spawn(struct job*j,const char*input,const char*script,const char*audio,const char*player,int speaking){",
        "static int spawn(struct job*j,const char*input,const char*script,const char*audio,const char*player,int speaking,uint64_t active,int is_greeting){",
        "spawn signature")
    text = replace_once(text,
        '  if(!speaking){execl("/bin/sh","sh",script,"--model-request",(char*)NULL);_exit(127);}\n',
        '  if(!speaking){execl("/bin/sh","sh",script,"--model-request",(char*)NULL);_exit(127);}\n'
        '  /* EXPERIMENT: generation belongs to this reply, never the child PID.\n'
        '   * Greeting/cache stays on the caller-provided legacy helper. */\n'
        '  if(speaking!=3){\n'
        '   char generation[24];snprintf(generation,sizeof(generation),"%llu",(unsigned long long)active);\n'
        '   if(setenv("MODEL_NATIVE_TTS_GENERATION",generation,1))_exit(126);\n'
        '   const char*native=env("LX06_NATIVE_TTS_AUDIO","");\n'
        '   if(!is_greeting&&native[0]==\'/\')audio=native;\n'
        '  }\n', "child generation/audio selection")
    text = replace_once(text,
        ' int smooth=!strcmp(env("MODEL_SPEECH_FLOW","首声优先"),"连贯优先");\n',
        ' int smooth=!strcmp(env("MODEL_SPEECH_FLOW","首声优先"),"连贯优先");\n'
        ' /* EXPERIMENT only: do not yield ASR or add smooth batching to the\n'
        '  * independent URL path. No configured control/final policy changes. */\n'
        ' int native_tts=env("LX06_NATIVE_TTS_AUDIO","")[0]==\'/\';\n'
        ' if(native_tts){stream_tts=1;tts_yield=0;smooth=0;}\n', "native scheduling policy")
    text = replace_once(text, '  if(phase){\n',
        '  if(phase){\n'
        '   int phase_stream_tts=stream_tts&&(!native_tts||active!=greeting_generation);\n',
        "per-generation greeting policy")
    for before, after, label in [
        ('int flowing=smooth&&phase==1&&!(stream_tts&&!offset);',
         'int flowing=smooth&&phase==1&&!(phase_stream_tts&&!offset);', 'flow policy'),
        ('if(stream_tts&&!job.pid&&play_chunks==0){',
         'if(phase_stream_tts&&!job.pid&&play_chunks==0){', 'first stream'),
    ]:
        text = replace_once(text, before, after, label)
    calls = [
        ('spawn(&job,wav,argv[1],argv[2],argv[3],3)', 'spawn(&job,wav,argv[1],argv[2],argv[3],3,active,active==greeting_generation)'),
        ('spawn(&job,speech,argv[1],argv[2],argv[3],4)', 'spawn(&job,speech,argv[1],argv[2],argv[3],4,active,active==greeting_generation)'),
        ('spawn(&synth,speech,argv[1],argv[2],argv[3],stream_tts?5:2)', 'spawn(&synth,speech,argv[1],argv[2],argv[3],phase_stream_tts?5:2,active,active==greeting_generation)'),
        ('spawn(&net,input,argv[1],argv[2],argv[3],0)', 'spawn(&net,input,argv[1],argv[2],argv[3],0,active,active==greeting_generation)'),
    ]
    for before, after in calls:
        text = replace_once(text, before, after, "explicit spawn generation: " + before)
    return text


def device_path(value):
    if (not isinstance(value, str) or not value.startswith("/tmp/") or len(value) > 180 or
        not re.fullmatch(r"/tmp/[A-Za-z0-9_./-]+", value) or value.endswith("/") or
        any(part in (".", "..") for part in value.split("/"))):
        raise ValueError("experiment paths must be explicit simple absolute /tmp paths")
    return value


def paths_for(stage, broker=None, socket=None, wrapper=None, decoder=None, http=None):
    stage = device_path(stage)
    result = {name: device_path(value) for name, value in dict(
        voice=stage + "/model-voice-native", broker=broker or stage + "/native-tts-broker",
        socket=socket or stage + "/native-tts.sock", wrapper=wrapper or stage + "/native-tts-audio-wrapper",
        decoder=decoder or stage + "/native-url-audio").items()}
    if http is not None:
        result['http'] = device_path(http)
    return result


def candidate_tail(original, paths):
    text = replace_once(original, '    READER=; CORE=; HTTP_PID=\n',
                        '    READER=; CORE=; HTTP_PID=; NATIVE_WARM_PID=\n', "warm PID declaration")
    cleanup = '        [ -z "$HTTP_PID" ] || { kill -TERM "$HTTP_PID" 2>/dev/null || :; wait "$HTTP_PID" 2>/dev/null || :; }\n'
    text = replace_once(text, cleanup, cleanup +
        '        [ -z "$NATIVE_WARM_PID" ] || { kill -TERM "$NATIVE_WARM_PID" 2>/dev/null || :; wait "$NATIVE_WARM_PID" 2>/dev/null || :; }\n',
        "warm child cleanup")
    setup = (
        '    # EXPERIMENT: override after any embedded speed-runtime overlay.\n'
        '    # This starts ONLY a bounded --warm client; the broker server is\n'
        '    # separately owned and cannot inherit this session lease.\n'
        '    VOICE=' + shlex.quote(paths['voice']) + '\n' +
        ''.join('    export ' + key + '=' + shlex.quote(paths[name]) + '\n' for key, name in [
            ('LX06_NATIVE_TTS_AUDIO', 'wrapper'), ('LX06_NATIVE_TTS_BROKER', 'broker'),
            ('LX06_NATIVE_TTS_SOCKET', 'socket'), ('LX06_NATIVE_TTS_DECODER', 'decoder')]) +
        '    if [ -x "$LX06_NATIVE_TTS_BROKER" ]; then\n'
        '        "$LX06_NATIVE_TTS_BROKER" --warm --socket "$LX06_NATIVE_TTS_SOCKET" >/dev/null 2>&1 &\n'
        '        NATIVE_WARM_PID=$!\n'
        '    fi\n')
    text = replace_once(text, '    voice_http_start\n    mkfifo "$SESSION/mic"\n',
                        ('    HTTP=' + shlex.quote(paths['http']) + '\n' if 'http' in paths else '') +
                        '    voice_http_start\n' + setup + '    mkfifo "$SESSION/mic"\n', "async warm ordering")
    text = replace_once(text, '    while kill -0 "$CORE" 2>/dev/null; do\n',
        '    while kill -0 "$CORE" 2>/dev/null; do\n'
        '        if [ -n "$NATIVE_WARM_PID" ] && ! kill -0 "$NATIVE_WARM_PID" 2>/dev/null; then wait "$NATIVE_WARM_PID" 2>/dev/null || :; NATIVE_WARM_PID=; fi\n',
        "normal warm reap")
    return text


def generate_scripts(destination, paths):
    sys.path.insert(0, str(ADAPTER))
    from build_accounts import build
    build(destination, candidate=False, speed_runtime=False)
    original_tail = TAIL.read_text(encoding="utf-8")
    patched_tail = candidate_tail(original_tail, paths)
    reports = {}
    for provider in ("grok", "chatgpt"):
        path = destination / (provider + "_account.sh")
        original = path.read_text(encoding="utf-8")
        if not original.endswith(original_tail) or original.count(original_tail) != 1:
            raise ValueError("generated upload tail is no longer unique/exact")
        prefix = original[:-len(original_tail)]
        prefix = replace_once(prefix, "VOICE=/usr/bin/lx06-model-voice\n",
                              "VOICE=" + shlex.quote(paths["voice"]) + "\n", "upload VOICE declaration")
        if 'http' in paths:
            prefix = replace_once(prefix, "HTTP=/usr/bin/lx06-model-http\n",
                                  "HTTP=" + shlex.quote(paths['http']) + "\n", "explicit HTTP declaration")
        result = prefix + patched_tail
        assert "--serve" not in setup_region(result), "never spawn broker server from a session"
        path.write_text(result, encoding="utf-8", newline="\n")
        subprocess.run(["sh", "-n", str(path)], check=True)
        reports[provider] = dict(original_sha256=hashlib.sha256(original.encode()).hexdigest(),
                                 candidate_sha256=sha(path), bytes=path.stat().st_size)
    return reports


def setup_region(text):
    return text[text.index("voice_worker() {"):text.index("voice_warmup() {")]


def call(arguments, **options):
    return subprocess.run([str(value) for value in arguments], check=True, **options)


def main(args):
    output = BASE / args.output_name
    assert output.parent == BASE and not output.exists(), "preserve candidate/evidence bytes"
    assert os.geteuid() == 0, "stock chroot verification requires build-host root"
    assert sha(IMAGE) == json.loads((IMAGE.parent / "firmware.json").read_text())["sha256"]
    before = {path: sha(path) for path in [SOURCE, TAIL, ADAPTER / "build_accounts.py",
                                         ADAPTER / "grok-account.sh", ADAPTER / "chatgpt-account.sh"]}
    paths = paths_for(args.device_stage, args.broker, args.socket, args.wrapper, args.decoder, args.http)
    output.mkdir()
    source = output / "model-voice-native.c"
    source.write_text(candidate_source(SOURCE.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    scripts = generate_scripts(output / "scripts", paths)
    fixture = call(["python3", ROOT / "tools/test_native_account_voice_experiment.py"], capture_output=True, text=True, timeout=90)
    (output / "host-fixtures.log").write_text(fixture.stdout + fixture.stderr)
    assert "OK" in fixture.stderr
    with tempfile.TemporaryDirectory(prefix="lx06-native-account-voice-") as temporary:
        temp = Path(temporary);tree = temp / "root"
        call(["unsquashfs", "-q", "-d", tree, IMAGE], stdout=subprocess.DEVNULL)
        flags = ["-O2", "-fPIE", "-D_TIME_BITS=32", "-D_FILE_OFFSET_BITS=32"]
        dependencies = [source, ROOT / "runtime/common/control_asr.c", ROOT / "runtime/doubao/src/json.c",
                        ROOT / "runtime/doubao/src/text_match.c", ROOT / "hooks/webd/shim225.c"]
        objects = []
        for index, path in enumerate(dependencies):
            obj = temp / (str(index) + ".o");objects.append(obj)
            call(["arm-linux-gnueabihf-gcc", *flags, "-Werror=implicit-function-declaration",
                  "-iquote", ADAPTER, "-c", path, "-o", obj])
        crt = Path("/usr/arm-linux-gnueabihf/lib")
        gcc = Path(subprocess.check_output(["arm-linux-gnueabihf-gcc", "-print-file-name=crtbeginS.o"], text=True).strip()).parent
        binary = temp / "model-voice-native"
        call(["arm-linux-gnueabihf-gcc", "-nostdlib", "-pie", "-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3",
              "-Wl,-z,now,-z,relro", "-Wl,--unresolved-symbols=ignore-in-shared-libs", crt / "Scrt1.o", crt / "crti.o", gcc / "crtbeginS.o",
              *objects, tree / "usr/lib/libopus.so.0.6.1", tree / "lib/libm.so.6", tree / "lib/libc.so.6", tree / "lib/libgcc_s.so.1",
              "-lgcc", gcc / "crtendS.o", crt / "crtn.o", "-o", binary])
        symbols = subprocess.check_output(["arm-linux-gnueabihf-readelf", "--dyn-syms", "-W", str(binary)], text=True)
        assert not re.search(r"@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b", symbols)
        shutil.copyfile(shutil.which("qemu-arm-static"), tree / "qemu-arm-static");(tree / "qemu-arm-static").chmod(0o755)
        (tree / "tmp").mkdir(exist_ok=True);shutil.copyfile(binary, tree / "tmp/voice");(tree / "tmp/voice").chmod(0o755)
        trace = temp / "network.txt"
        run = subprocess.run(["unshare", "--net", "strace", "-f", "-qq", "-e", "trace=network", "-o", str(trace),
                              "chroot", str(tree), "/qemu-arm-static", "/tmp/voice"], capture_output=True, timeout=10,
                             env=dict(PATH="/usr/sbin:/usr/bin:/sbin:/bin", LANG="C"))
        assert run.returncode == 2 and not run.stdout and not run.stderr
        assert not re.search(r"^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(", trace.read_text(), re.M)
        (output / binary.name).write_bytes(binary.read_bytes())
        (output / "dynsyms.txt").write_text(symbols);(output / "arm-network.txt").write_text(trace.read_text())
        assert all(sha(path) == digest for path, digest in before.items()), "production source changed"
        report = dict(kind="isolated_native_account_voice", binary_sha256=sha(binary), binary_bytes=binary.stat().st_size,
                      original_source_sha256=before[SOURCE], generated_source_sha256=sha(source),
                      generator_sha256=sha(Path(__file__).resolve()), device_paths=paths, scripts=scripts,
                      unchanged_production={str(path.relative_to(ROOT)): digest for path, digest in before.items()},
                      image_sha256=sha(IMAGE), stock_glibc_225=True, arm_network_syscalls=0,
                      host_fixture_passed=True, actual_device=False, actual_sdk=False, platform_requests=0,
                      deployed=False, published=False,
                      limitations=["Fake ASR/process tests are not acoustic or real platform acceptance.",
                                   "A separately started root-owned broker service and all nominated TMP helpers are required.",
                                   "Greeting/cache remains legacy; native replies fail safely rather than silently replaying through legacy.",
                                   "No production or frozen package file was changed."])
        (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-name", default="account-voice-candidate-attempt1")
    parser.add_argument("--device-stage", required=True)
    for option in ("broker", "socket", "wrapper", "decoder", "http"):
        parser.add_argument("--" + option)
    main(parser.parse_args())
