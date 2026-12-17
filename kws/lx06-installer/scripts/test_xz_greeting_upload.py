"""Use the packaged ARM Web88 and settings parser in a networkless chroot."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from prepare_xz_greeting import FIELD, LEGACY_MUSIC_FIELD, PREVIEW, REFRESH
from sanitize_script_payloads import decode, payload_groups


package, upload, client = map(Path, sys.argv[1:])
with tempfile.TemporaryDirectory(prefix="xz-greeting-rc66-test-",dir="/var/tmp") as tmp:
    work=Path(tmp)
    root=work/"root"
    raw=work/"rootfs"
    with package.open("rb") as f:
        header=f.read(4096).decode("ascii").strip("\0\n ").splitlines()[1:]
        fields=dict(line.split("=",1) for line in header if "=" in line)
        f.seek(4096+int(fields["kernel_size"]))
        raw.write_bytes(f.read(int(fields["rootfs_size"])))
    subprocess.run(["unsquashfs","-quiet","-no-progress","-processors","2","-d",root,raw,
                    "lib","bin","usr/lib","usr/sbin/lx06webd"],check=True)
    shutil.copyfile(shutil.which("qemu-arm-static"),root/"qemu-arm-static")
    (root/"qemu-arm-static").chmod(0o755)
    (root/"tmp").mkdir(exist_ok=True)
    saved=root/"data/lx06/apps"
    saved.mkdir(parents=True,exist_ok=True)
    device_script="/data/lx06/apps/xz_watch.sh"
    shutil.copyfile(upload,root/device_script[1:])
    (root/device_script[1:]).chmod(0o600)
    shutil.copyfile(client,root/"tmp/xz_client")
    (root/"tmp/xz_client").chmod(0o755)

    def arm(program,*args,body=None):
        env=dict(os.environ,XZ_HOME="/tmp",XZ_WS_URL="ws://127.0.0.1/",
                 XZ_DEVICE_ID="02:00:00:00:00:01",XZ_CLIENT_ID="greeting-test",XZ_TALK_LOG="0")
        proc=subprocess.run(["unshare","--net","chroot",root,"/qemu-arm-static",program,*args],
                            input=body,text=True,encoding="utf-8",capture_output=True,timeout=25,env=env)
        assert proc.returncode==0,(args,proc.stdout,proc.stderr)
        return proc.stdout

    def settings(*args,body=None):
        return arm("/usr/lib/lx06/script-settings",*args,body=body)

    parsed=json.loads(arm("/usr/sbin/lx06webd","--check-extension",device_script))
    assert parsed["ok"] is True,parsed
    assert decode(payload_groups(upload.read_bytes())[b"$WORK/xz_client.gz"])==client.read_bytes()
    declaration=json.loads(re.search(rb"^# LX06-EXTENSION-BEGIN\n# (.+)$",upload.read_bytes(),re.M)[1])
    assert {REFRESH,PREVIEW}<={a["id"] for a in declaration["actions"]}
    store=root/"data/lx06/script-settings"
    store.mkdir(mode=0o700)
    record=store/"xz_watch.sh.json"
    record.write_text(json.dumps({LEGACY_MUSIC_FIELD:"1"}))
    record.chmod(0o600)
    initial=json.loads(settings("show",device_script))
    assert "未声明" not in initial["message"]
    original=initial["values"]
    assert original[FIELD]==next(f["default"] for f in declaration["fields"] if f["name"]==FIELD)
    marker=rb"(?ms)^# LX06-XZ-GREETING-DEFAULT-BEGIN\n(.+?)^# LX06-XZ-GREETING-DEFAULT-END\n"
    shell_default=re.search(marker,upload.read_bytes())[1]
    print_value=b'\nprintf %s "$XZ_WAKE_GREETINGS"\n'
    assert subprocess.check_output(["sh"],input=shell_default+print_value,env={}).decode()==original[FIELD]
    assert subprocess.check_output(["sh"],input=shell_default+print_value,env={FIELD:"[]"})==b"[]"
    rows=[{"id":"row_1","fields":{"text":"我在"}},{"id":"row_2","fields":{"text":"你说"}}]
    edit=json.dumps(rows,ensure_ascii=False,separators=(",",":"))
    keys=next(a["fields"] for a in declaration["actions"] if a["id"]=="save")
    assert all(LEGACY_MUSIC_FIELD not in item["fields"]
               for item in declaration["actions"]+declaration["flow"]["steps"])
    values={key:original.get(key,"") for key in keys}
    values[FIELD]=edit
    saved=json.loads(settings("save",device_script,body=json.dumps({"action":"save","values":values},ensure_ascii=False)))
    assert "已保存" in saved["message"] and "未声明" not in saved["message"]
    assert json.loads(record.read_text())[LEGACY_MUSIC_FIELD]=="1"
    current=json.loads(settings("show",device_script))["values"]
    assert json.loads(current[FIELD])==rows,current.get(FIELD)
    exported=settings("run",device_script,"/qemu-arm-static","/bin/busybox","sh","-c",
                      'test -z "${XZ_ONLINE_MUSIC+x}" && printf "%s" "$XZ_WAKE_GREETINGS"')
    assert json.loads(exported)==rows
    status=settings("run",device_script,"/qemu-arm-static","/tmp/xz_client","--greeting-status")
    assert "0/2" in status,status
    existing=json.loads(record.read_text())
    existing["unrecognized"]="keep"
    record.write_text(json.dumps(existing))
    assert "未声明" in json.loads(settings("show",device_script))["message"]
    restored=json.loads(settings("save",device_script,body=json.dumps({"action":"save","values":values},ensure_ascii=False)))
    assert "未声明" in restored["message"] and json.loads(record.read_text())["unrecognized"]=="keep"
    print("PASS ARM Web88 parser, greeting save/show/export, legacy and unknown settings retention")
