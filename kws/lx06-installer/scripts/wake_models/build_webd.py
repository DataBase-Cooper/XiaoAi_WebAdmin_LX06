#!/usr/bin/env python3
"""Build the model-market Web88 binary and matching UI against the RC125 ARMv7hf libraries."""
import hashlib, importlib.util, json, os, pathlib, re, shutil, subprocess, tempfile

CURRENT=pathlib.Path.cwd()
STAGE=CURRENT / os.environ.get("LX06_MODEL_STAGE", "build/model-market")
STAGE.mkdir(parents=True,exist_ok=True)
VERSION=os.environ.get("LX06_FW_VERSION","V20261214-rc142")

def sha256(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    with tempfile.TemporaryDirectory(prefix="lx06-rc111-webd-", dir="/var/tmp") as td:
        work = pathlib.Path(td)
        root = work / "root"
        subprocess.run(
            ["unsquashfs", "-no-progress", "-quiet", "-d", str(root),
             str(CURRENT / "build/rc125-release/root.squashfs"),
             "lib", "usr/lib/libssl.so.1.0.0", "usr/lib/libcrypto.so.1.0.0", "usr/lib/libz.so.1.2.11"],
            check=True,
        )

        proj = work / "proj"
        shutil.copytree(CURRENT / "hooks", proj / "hooks")
        (proj / "scripts").mkdir()
        shutil.copyfile(CURRENT / "scripts/build_webd_standalone.sh",proj/"scripts/build_webd_standalone.sh")
        (proj / "runtime").symlink_to(CURRENT / "runtime")

        webd_dir = proj / "hooks/webd"
        shutil.copyfile(STAGE/'model-layout.h',proj/'hooks/wakeword/openwakeword/model-layout.h')
        embedded=[]
        for name in ("market","training"):
            f=CURRENT/"hooks/wakeword"/("wake-"+name+".sh")
            subprocess.run(["sh","-n",str(f)],check=True)
            embedded.append("static const char ww_"+name+"_script[] = "+json.dumps(f.read_text("utf8").replace("\r\n","\n"),ensure_ascii=False).replace("?",r"\?")+";")
        (webd_dir/"wake-market-scripts.inc").write_text("\n".join(embedded)+"\n")
        wc=webd_dir/"webd.c"
        wc.write_text("#define LX06_DATA_MODELS 1\n#define LX06_MODEL_MARKET 1\n"+wc.read_text())
        shutil.copyfile(webd_dir/"index.html",STAGE/"index.html")
        tls = work / "tls"
        (tls / "include").mkdir(parents=True)
        openssl_hdr = pathlib.Path("/var/tmp/lx06-target-tls-20261116/prefix/include/openssl")
        (tls / "include/openssl").symlink_to(openssl_hdr)
        (tls / "lib").symlink_to(root / "usr/lib")

        out_webd = STAGE / "webd.arm"
        env = dict(
            os.environ, LX06_LIB=str(root / "lib"), LX06_TLS_PREFIX=str(tls), LX06_BUILD_TMPDIR=str(work),
            LX06_FW_VERSION=VERSION, LX06_OWW_ROM_ONLY="1", LX06_OWW_NIHAO="1",
            LX06_OWW_NEAR_SWITCH="1", LX06_OWW_EXTRA="1", LX06_OWW_EXTENDED="1",
            LX06_OWW_EXTRA_VERIFIERS="1", LX06_OWW_TWO_CHINESE="1",
        )
        subprocess.run(["bash", str(proj / "scripts/build_webd_standalone.sh"), str(out_webd)], env=env, check=True)
        tags_w = subprocess.check_output(["arm-linux-gnueabihf-readelf", "-h", "-V", str(out_webd)], text=True)
        w_glibcs = [tuple(map(int, v.split("."))) for v in re.findall(r"\bGLIBC_(\d+(?:\.\d+)+)", tags_w)]
        assert w_glibcs and max(w_glibcs) <= (2, 25), f"lx06webd GLIBC > 2.25: {max(w_glibcs)}"
        nm_u = subprocess.check_output(["arm-linux-gnueabihf-nm", "-D", "--undefined-only", str(out_webd)], text=True)
        assert not any(k in nm_u for k in ("TLS_client_method", "OPENSSL_sk_", "ASN1_STRING_get0_data", "SSL_get1_peer_certificate"))
        wb_bytes = out_webd.read_bytes()
        assert b"/api/wakeword/log/report" in wb_bytes
        assert b"owwTraining" not in wb_bytes and b"/api/wakeword/training-sample" not in wb_bytes
        assert VERSION.encode("ascii") in wb_bytes
        assert "并发运行脚本已达上限".encode("utf-8") in wb_bytes
        assert "音箱可用内存不足".encode("utf-8") in wb_bytes
        print(f"  Built & verified {out_webd.name}: {out_webd.stat().st_size:,} B, max_glibc={max(w_glibcs)}, sha={sha256(out_webd)}", flush=True)

        assert b'board1_partition_layout_mismatch' in wb_bytes
        for name in ("market","training"):
            assert (CURRENT/"hooks/wakeword"/("wake-"+name+".sh")).read_text().encode()+b"\0" in wb_bytes
        assert b"/api/wakeword/market/record" in wb_bytes and b"official_xiaoai" in wb_bytes
        for marker in (b"--market-enroll", b"--market-sign", b"market-device-v2.pem", b"X-LX06-Proof", b"matool_check_registration_status"):
            assert marker in wb_bytes, marker
        assert b"X-LX06-Submit-Password" not in wb_bytes
if __name__=="__main__":main()
