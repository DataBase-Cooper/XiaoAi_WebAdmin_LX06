"""Run the exact packed ARM Web88 installation logic against file-backed MTD."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import runpy
import shutil
import socket
import subprocess as sp
import sys
import tempfile
import time

stage=Path(os.environ["LX06_TEST_STAGE"]).resolve()
(stage/'checks').mkdir(exist_ok=True)
base=Path(os.environ['LX06_TEST_BASE']).resolve()
def package(v):return next((base/'build/releases').glob(f'*-rc{v}/*/*.lx06ota'))
project = base
shared = runpy.run_path(str(project / "build/verify-rc45-rc49-ota.py"))
prepare, replace, request = (shared[k] for k in ("prepare", "replace", "request"))
headers_only = shared["install_headers_only"]
version = "V20261205.1-rc77"
old_version = "V20261201.1-rc54"
installed_ota = package(105)
ota = package(123)
target_version = ota.stem
old_ota = project / f"build/releases/{old_version}/{old_version}.lx06ota"
bridge = stage / "windows/rc54-bridge-webd"
test_only = stage / "webd.fixture"
fixture = base / "build/rc77-release-build/checks/active-boot.fixture"
with ota.open("rb") as file:
    file.seek(4096)
    kernel = file.read(0x600000)
    rootfs = file.read()
fixture_bytes = fixture.read_bytes()
assert fixture_bytes != kernel
assert os.geteuid() == 0 and os.readlink("/proc/self/ns/net") != os.readlink("/proc/1/ns/net")
sp.run(["ip", "link", "set", "lo", "up"], check=True)

def exercise(work, name, scenario="pass", board=10, boot1=0x640000,
             source=0, binary="prod", wipe=0, protocol=2, variant=""):
    sandbox = work / name
    image = installed_ota if binary not in ("bridge", "fixture-old") else old_ota
    image=ota if binary=="rc123" else installed_ota
    with image.open("rb") as package:
        package.seek(4096 + 0x600000)
        data = package.read()
    path = work / "source.sqfs"
    path.write_bytes(data)
    sp.run(["unsquashfs", "-processors", "4", "-no-progress", "-quiet", "-d", sandbox, path], check=True)
    web = sandbox / "usr/sbin/lx06webd"
    if binary in ("bridge", "fixture", "fixture-old"):
        shutil.copyfile(bridge if binary == "bridge" else test_only, web)
    if binary=="prod":shutil.copyfile(stage/"webd.arm",web)
    password = prepare(sandbox)
    if board == 1:
        replace(sandbox / "proc/meminfo", "MemTotal: 247588 kB\nMemAvailable: 160000 kB\n")
    data_marker = sandbox / "data/existing-settings"
    data_marker.write_bytes(b"account, settings and application witness")
    source_boot = sandbox / f"dev/mtdblock{2 + source}"
    if board == 1:
        if scenario == "bad_boot":
            source_boot.write_bytes(kernel)
        elif scenario == "short_boot":
            source_boot.write_bytes(fixture_bytes[:-65536])
        else:
            source_boot.write_bytes(fixture_bytes)
    tree_id = sandbox / "proc/device-tree/amlogic-dt-id"
    tree_id.parent.mkdir()
    tree_id.write_bytes(b"xiaomi_lx06_v02\0" if scenario == "wrong_dt" else b"xiaomi_lx06_v01\0")
    replace(sandbox / "proc/mtd", f'''dev:    size   erasesize  name
mtd0: 00400000 00020000 "bootloader"
mtd1: 00c00000 00020000 "reserved"
mtd2: 00600000 00020000 "boot0"
mtd3: {boot1:08x} 00020000 "boot1"
mtd4: 02840000 00020000 "system0"
mtd5: 02800000 00020000 "system1"
mtd6: 013c0000 00020000 "data"
''')
    table=sandbox/"proc/mtd"
    text=table.read_text()
    if variant in ("alt","overlap","badsize","missing_sys"):
        text=text.replace("013c0000","01380000")
    if variant=="badsize":text=text.replace("01380000","01340000")
    if variant=="erase":text=text.replace("013c0000 00020000","013c0000 00040000")
    if variant=="name":text=text.replace('"system1"','"systemx"')
    if variant=="duplicate":text=text.replace("mtd6:", "mtd5:")
    if variant=="sys40":text=text.replace("02840000","02800000").replace("013c0000","01400000")
    table.write_text(text)
    offset=0
    if variant!="missing_sys":
        for row in text.splitlines()[1:]:
            dev,size,erase,label=row.split()
            p=sandbox/"sys/class/mtd"/dev[:-1]
            for key,val in dict(offset=offset-(131072 if variant=="overlap" and dev=="mtd5:" else 0),size=int(size,16),erasesize=int(erase,16),name=label.strip('"'),bad_blocks=0).items():
                replace(p/key,str(val)+chr(10))
            offset+=int(size,16)
    target = 1 - source
    replace(sandbox / "proc/mounts", f"/dev/mtdblock{4 + source} / squashfs ro 0 0\n")
    replace(sandbox / "usr/bin/fw_env", f'''#!/bin/sh
case "$1:$2:$3" in
  -g:board_id:) echo {board};;
  -g:boot_part:) if [ -f /tmp/committed ]; then cat /tmp/committed; else echo boot{source}; fi;;
  -s:boot_part:boot{target}) echo boot{target} >/tmp/committed;;
  *) exit 1;;
esac
''', executable=True)
    # Validate the actual RC105 BusyBox applets and mock boot image in isolation.
    shutil.copyfile(stage/"windows/inspect.sh",sandbox/"tmp/inspection")
    probe=(sandbox/'tmp/inspection').read_text()
    probe=probe.replace('d9512cf190eea1935c41a0cda0d5d46e718a0936ff1f4132d10041272b09a38e',hashlib.sha256(fixture_bytes[:2048*2582]).hexdigest())
    probe=probe.replace(hashlib.sha256((stage/"webd.arm").read_bytes()).hexdigest(),hashlib.sha256(web.read_bytes()).hexdigest())
    (sandbox/'tmp/inspection').write_text(probe)
    cmd=['chroot',sandbox,'/qemu-arm-static','/bin/sh','/tmp/inspection']
    result=sp.run(cmd,capture_output=True,text=True,timeout=20)
    print('check',result.returncode,result.stdout,result.stderr,flush=True)
    assert result.returncode==0 and 'active_boot=verified' in result.stdout
    (stage/'sample-geometry.txt').write_text(result.stdout)
    read_boot = "cat /tmp/kernel" if scenario != "bad_readback" else "printf 'corrupt'"
    replace(sandbox / "sbin/mtd", f'''#!/bin/sh
case "$1:$2:$3:$4:$5" in
  write:-:/dev/mtd{2+target}::) cat >/tmp/kernel;;
  write:-:/dev/mtd{4+target}::) cat >/tmp/rootfs;;
  -q:-l:*:dump:boot{target}) {read_boot};;
  -q:-l:*:dump:system{target}) cat /tmp/rootfs;;
  *) touch /tmp/unexpected-mtd; exit 1;;
esac
''', executable=True)
    with (work / f"{name}.log").open("wb") as log, sp.Popen(
        ["chroot", sandbox, "/qemu-arm-static", "/usr/sbin/lx06webd"], stdout=log, stderr=log
    ) as server:
        try:
            for _ in range(55):
                conn = http.client.HTTPConnection("127.0.0.1", 88, timeout=4)
                try:
                    conn.request("POST", "/api/login", json.dumps({"password": password}),
                                 {"Content-Type": "application/json"})
                    reply = conn.getresponse()
                    cookie = reply.getheader("Set-Cookie")
                    assert reply.status == 200 and json.loads(reply.read())["ok"] and cookie
                    break
                except OSError:
                    time.sleep(.2)
                finally:
                    conn.close()
            else:
                raise RuntimeError("Web88 login timed out")
            sp.run([stage/'client.test','-test.run=^TestARM$','-test.v'],env=dict(os.environ,LX06_FIXTURE_PASSWORD=password,LX06_FIXTURE_OTA=str(ota)),check=True,timeout=120)
            for _ in range(80):
                if (sandbox/'tmp/rebooted').exists():break
                time.sleep(.15)
            state=dict(state='succeeded',wipe=0,version=target_version)
            assert not (sandbox / "tmp/unexpected-mtd").exists()
            assert data_marker.read_bytes() == b"account, settings and application witness"
            assert not (sandbox / "data/.lx06-deepwipe").exists()
            if scenario == "pass":
                assert state["state"] == "succeeded" and state["wipe"] == 0 and state["version"] == target_version
                assert (sandbox / "tmp/committed").read_text().strip() == f"boot{target}"
                assert (sandbox / "tmp/rebooted").exists()
                written_boot = (sandbox / "tmp/kernel").read_bytes()
                assert written_boot == (fixture_bytes if board == 1 else kernel)
                assert (sandbox / "tmp/rootfs").read_bytes() == rootfs
                code_name = "success"
            else:
                assert not (sandbox / "tmp/committed").exists()
                assert not (sandbox / "tmp/rebooted").exists()
                if scenario != "bad_readback":
                    assert not (sandbox / "tmp/kernel").exists()
                    assert not (sandbox / "tmp/rootfs").exists()
                if scenario in errors:
                    assert state["state"] == "failed" and state["error"] == errors[scenario], state
                code_name = {**preflight, **errors}[scenario]
            if board == 1 and scenario not in ("bad_boot", "short_boot"):
                assert source_boot.read_bytes() == fixture_bytes
            return dict(name=name, binary=binary, source_slot=source, board=board, protocol=protocol,
                        code=code_name, data_preserved=True, slot_committed=scenario=="pass")
        except Exception:
            shutil.copyfile(work / f"{name}.log", stage / "checks" / "last-fixture-failure.log")
            if (sandbox / "tmp/lx06-webd.log").exists():
                shutil.copyfile(sandbox / "tmp/lx06-webd.log", stage / "checks" / "last-fixture-webd.log")
            raise
        finally:
            server.terminate()
            server.wait(timeout=6)

with tempfile.TemporaryDirectory(dir="/var/tmp") as work:
    print(exercise(Path(work),'pc-integration',board=1,binary="fixture",variant="alt"))
