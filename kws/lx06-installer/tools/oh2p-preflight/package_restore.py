"""Assemble the local Windows OH2P stock recovery engineering package."""
import argparse
import hashlib
import shutil
import zipfile
from pathlib import Path


OTA_NAME = "mico_all_616cd9d93_1.62.2.bin"
OTA_SHA = "08c6c0c5e7dfd3de59a7e37b4709ad90ab84e8025c799a642730e97ef53c0eba"
UPDATE_SHA = "2ee4a5c87acbf8a2a2c96b4ca25a40fba105ade4752ef112682f63ecb1947277"
USB_FILES = (
    "update.exe", "AmlLibusb.dll", "AmlUsbScanX3.dll", "UsbRomDrv.dll",
    "libusb0.dll", "Amldbglog.dll", "msvcp100.dll", "msvcr100.dll",
)


def sha(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


def write_cmd(path, command):
    path.write_bytes(("@echo off\r\nchcp 65001 >nul\r\n" + command
                      + "\r\nset RESULT=%ERRORLEVEL%\r\npause\r\nexit /b %RESULT%\r\n").encode("ascii"))


def build(executable, ota, flash_tool, output):
    archive = output.with_name(output.name + ".zip")
    if output.exists() or archive.exists():
        raise FileExistsError(output)
    if sha(ota) != OTA_SHA or sha(flash_tool / "bin/update.exe") != UPDATE_SHA:
        raise ValueError("unexpected original OTA or USB tool identity")
    (output / "firmware").mkdir(parents=True)
    (output / "flash-tool/bin").mkdir(parents=True)
    shutil.copyfile(ota, output / "firmware" / OTA_NAME)
    shutil.copyfile(executable, output / "OH2POfficialRestore.exe")
    for name in USB_FILES:
        shutil.copyfile(flash_tool / "bin" / name, output / "flash-tool/bin" / name)
    shutil.copytree(flash_tool / "drivers", output / "flash-tool/drivers")
    write_cmd(output / "一键恢复官方.cmd", '"%~dp0OH2POfficialRestore.exe" --restore')
    write_cmd(output / "只读检查.cmd", '"%~dp0OH2POfficialRestore.exe" --check-usb')
    write_cmd(output / "安装驱动.cmd", r'pnputil.exe /add-driver "%~dp0flash-tool\drivers\WorldCup_Device.inf" /install')
    (output / "使用说明.md").write_text("""# OH2P 官方 1.62.2 恢复工程版

适用范围为 Xiaomi 智能音箱 Pro（OH2P），仅将同版本官方系统恢复到 system0。保留 DATA、两个 Boot、设备树、system1 和启动环境。包内包含未修改的小米原厂 OTA。

1. 完整解压到 Windows 本地目录。驱动未安装时，右键以管理员身份运行「安装驱动」。若 Windows 拒绝驱动安装，恢复流程无法继续。
2. 只连接目标音箱。用数据线连接底部 Type-C 调试口，按官方电源方式供电。首次建议先运行「只读检查」，按窗口提示重新给音箱上电。
3. 只读检查通过后，运行「一键恢复官方」，输入 `RESTORE`，按提示再次进入 USB 刷机模式。工具重新读取并核验启动槽和各项指纹后才写入。写入及读回期间保持供电与 USB 连接。
4. 窗口提示「写入和读回校验通过」后，拔掉 USB 数据线，再给音箱重新上电。

本包要求读到明确的 boot0，boot0、boot1 和设备树与 OH2P 1.62.2 原厂文件相符，system1 的系统镜像也须与原厂基线一致。设备无法读回这些信息、不同固件版本、有混合启动链或没有原厂回退槽时，工具会停止。它适合系统分区被替换后的同版本恢复，不能通过本包修复启动链损坏。

验证范围覆盖真实原厂 OTA 的身份、Windows 构建、误机型拦截、模拟分区写入及写后读回分支。OH2P 真机 USB 写入、驱动安装和刷后启动仍待验收。
""", encoding="utf-8", newline="\n")
    manifest = {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob("*")) if p.is_file()}
    sums = output / "SHA256SUMS.txt"
    sums.write_text("".join(f"{digest}  {name}\n" for name, digest in manifest.items()), encoding="utf-8")
    with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as bundle:
        for name in (*manifest, sums.name):
            bundle.write(output / name, name)
    with zipfile.ZipFile(archive) as bundle:
        if set(bundle.namelist()) != set(manifest) | {sums.name}:
            raise RuntimeError("unexpected archive members")
        for name, digest in manifest.items():
            with bundle.open(name) as data:
                if hashlib.file_digest(data, "sha256").hexdigest() != digest:
                    raise RuntimeError(f"archive member changed: {name}")
    print(f"{sha(archive)}  {archive.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("executable", "ota", "flash_tool", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    build(args.executable, args.ota, args.flash_tool, args.output)
