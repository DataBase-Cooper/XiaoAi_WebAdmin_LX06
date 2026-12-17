"""Generate five private upload files without copying device credentials."""

import argparse
import base64
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

from prepare_rc27_user_scripts import (BASE, NAMES, build_accounts, build_deepseek,
                                       decode, guarded_cloud_wake, integrate, opt_in,
                                       payload_groups)
from replace_script_payload import replace_payload
from voice_settings import WORDS


def set_exports(text, exports):
    for key, value in exports.items():
        assignment = "export " + key + "=" + shlex.quote(value)
        text, count = re.subn(r"(?m)^export " + key + r"=[^\n]*$", lambda _: assignment, text, count=1)
        if not count:
            text = text.replace("#!/bin/sh\n", "#!/bin/sh\n" + assignment + "\n", 1)
    return text


def update_schema(text, removed, greeting=None, hide_saved_key=False):
    pattern = r"(?m)^# LX06-EXTENSION-BEGIN\n# (.*)\n# LX06-EXTENSION-END$"
    match = re.search(pattern, text)
    if match is None:
        raise ValueError("missing extension declaration")
    schema = json.loads(match[1])
    schema["fields"] = [field for field in schema["fields"] if field["name"] not in removed]
    if greeting is not None:
        field, = [field for field in schema["fields"] if field.get("env") == "MODEL_GREETING"]
        field["default"] = greeting
    for item in [*schema.get("actions", []), *schema.get("flow", {}).get("steps", [])]:
        if "fields" in item:
            item["fields"] = [field for field in item["fields"] if field not in removed]
    if hide_saved_key:
        configure, = [step for step in schema["flow"]["steps"] if step["id"] == "configure"]
        configure["fields"].remove("DB_API_KEY")
        configure["back"] = "connect"
    return text[:match.start(1)] + json.dumps(schema, ensure_ascii=False, separators=(",", ":")) + text[match.end(1):]


def keyword_account(source, greeting):
    text = source.decode()
    text = set_exports(text, {"MODEL_BARGE_ANY": "0", "MODEL_GREETING": greeting})
    text = update_schema(text, {"MODEL_BARGE_ANY"}, greeting)
    return opt_in(text.encode(), b"account-text")


def doubao_upload(source, client):
    text = set_exports(source.decode(), {"DB_API_KEY": "", "DB_BARGE_ANY": "0", "DB_INTERRUPT": WORDS,
                                         "DB_CONTROL_ASR": "xiaomi", "DB_GREETING": "你好，我是豆包。"})
    text = integrate(text, "doubao")
    text = update_schema(text, set(), hide_saved_key=True)
    launch = '  GLIBC_TUNABLES=glibc.pthread.rseq=0 "$SETTINGS" run "$0" "$BIN" &'
    configured_launch = '''  GLIBC_TUNABLES=glibc.pthread.rseq=0 "$SETTINGS" run "$0" /bin/sh -c '
    if [ "$DB_BARGE_ANY" = 1 ]; then export DB_INTERRUPT=""; fi
    exec "$1"
  ' doubao "$BIN" &'''
    if configured_launch not in text:
        if text.count(launch) != 1:
            raise ValueError("unexpected Doubao client entry")
        text = text.replace(launch, configured_launch, 1)
    if text.count('    verify-key|save) doubao_setup_save "$2"; exit $?;;') != 1:
        raise ValueError("missing Doubao verification entry")
    data = text.encode()
    target = b"$WORK/client.gz"
    if decode(payload_groups(data)[target]) != client:
        data = replace_payload(data, target, client)
    if b'"$1/session-run" run-local doubao_watch.sh' not in data:
        data = guarded_cloud_wake(data, NAMES[0])
    if b"# LX06-OFFICIALWAKEUP:" not in data:
        data = opt_in(data, b"cloud-e2e")
    return data


def xiaozhi_ota_auth(data):
    text = data.decode()
    helper = Path(__file__).resolve().parents[1] / "runtime/model-adapter/xiaozhi-ota-auth.sh"
    marker = '[ -x "$XA/session-run" ] && [ -x "$XA/processed-mic-read" ]'
    launch = '"$SETTINGS" run "$0" "$BIN" </dev/null'
    if text.count(marker) != 1 or text.count(launch) != 1:
        raise ValueError("unexpected Xiaozhi session entry")
    text = text.replace(launch, '"$SETTINGS" run "$0" /bin/sh "$0" --launch-client </dev/null')
    text = text.replace(marker, helper.read_text() + "\n" + marker)
    return text.encode()

def xiaozhi_fast_script_config(text):
    legacy = '''  _open=$(script_cfg "开启对话")
  _bye=$(script_cfg "结束对话")
  _bar=$(script_cfg "打断词")
'''
    if text.count(legacy) != 1:
        raise ValueError("unexpected Xiaozhi header configuration")
    text = text.replace(legacy, r'''  local _cfg_n=0 _cfg_line _cfg_key _cfg_seen=' '
  local _cfg_cr
  _cfg_cr=$(printf '\r')
  _open=; _bye=; _bar=
  while [ "$_cfg_n" -lt 40 ] && IFS= read -r _cfg_line; do
    _cfg_n=$((_cfg_n + 1))
    case "$_cfg_line" in \#*=*) ;; *) continue;; esac
    _cfg_line=${_cfg_line#\#}
    while [ "${_cfg_line# }" != "$_cfg_line" ]; do _cfg_line=${_cfg_line# }; done
    _cfg_key=${_cfg_line%%=*}
    case "$_cfg_seen" in *" $_cfg_key "*) continue;; esac
    _cfg_line=${_cfg_line#*=}
    _cfg_line=${_cfg_line%"$_cfg_cr"}
    case "$_cfg_key" in
      开启对话) _open=$_cfg_line;;
      结束对话) _bye=$_cfg_line;;
      打断词) _bar=$_cfg_line;;
      *) continue;;
    esac
    _cfg_seen="$_cfg_seen$_cfg_key "
  done < "$0"
''', 1)
    # The wake entry hands off to a fresh worker, which reads the header before
    # opening audio. The resident entry still publishes the aliases on startup.
    apply = "\napply_script_cfg\n"
    if text.count(apply) != 1:
        raise ValueError("unexpected Xiaozhi configuration entry")
    return text.replace(apply, '''
case "${1:-}" in
  --wakeup) ;;
  *) apply_script_cfg;;
esac
''', 1)


def xiaozhi_upload(source, client):
    text = xiaozhi_fast_script_config(integrate(source.decode(), "xiaozhi"))
    if len(re.findall(r'(?m)^  export XZ_WAKE_TEXT=.+$', text)) != 1:
        raise ValueError("missing Xiaozhi worker greeting setting")
    data = replace_payload(text.encode(), b"$WORK/xz_client.gz", client)
    return xiaozhi_ota_auth(opt_in(guarded_cloud_wake(data, NAMES[1]), b"cloud-e2e"))


def build(output, doubao, xiaozhi_client, doubao_client, streamer, greetings):
    expected = {name.removesuffix("_account.sh") for name in NAMES[2:]}
    if set(greetings) != expected or any(
        not isinstance(text, str) or len(text.encode()) > 240 or any(ord(ch) < 32 for ch in text)
        for text in greetings.values()
    ):
        raise ValueError("invalid or incomplete saved greetings")
    output.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        build_accounts(work)
        original = (BASE / NAMES[4]).read_bytes()
        sealer = work / "auth-seal"
        sealer.write_bytes(decode(payload_groups(original)[b"$WORK/auth-seal.gz"]))
        key = re.search(rb"printf '((?:\\[0-3][0-7]{2})+)' > \"\$WORK/auth-public.der\"", original)
        if not key:
            raise ValueError("DeepSeek public verification key was not found")
        der = bytes(int(value, 8) for value in re.findall(rb"\\([0-3][0-7]{2})", key[1]))
        build_deepseek(work, sealer=sealer, public_key=base64.b64encode(der).decode(),
                       voice=True, streamer=streamer)
        for name in NAMES[2:]:
            provider = name.removesuffix("_account.sh")
            (output / name).write_bytes(keyword_account((work / name).read_bytes(), greetings[provider]))
    source = doubao.read_bytes()
    if not re.search(rb"(?m)^export DB_API_KEY=''\s*$", source):
        raise ValueError("Doubao input must be a sanitized template")
    (output / NAMES[0]).write_bytes(doubao_upload(source, doubao_client.read_bytes()))
    (output / NAMES[1]).write_bytes(xiaozhi_upload((BASE / NAMES[1]).read_bytes(), xiaozhi_client.read_bytes()))
    for name in NAMES:
        subprocess.run(["sh", "-n", output / name], check=True, capture_output=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("output", "doubao", "xiaozhi-client", "doubao-client", "streamer"):
        parser.add_argument("--" + field, required=True, type=Path)
    inputs = parser.parse_args()
    build(inputs.output, inputs.doubao, inputs.xiaozhi_client, inputs.doubao_client,
          inputs.streamer, json.load(sys.stdin))
