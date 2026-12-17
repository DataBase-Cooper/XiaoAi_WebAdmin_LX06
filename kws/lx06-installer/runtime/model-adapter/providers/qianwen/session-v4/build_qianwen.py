"""Build the independent domestic Qianwen v4 session research candidate.

This is not a voice adapter. It does not overwrite the frozen v3/test3 upload,
and it deliberately keeps platform login behavior outside the firmware.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("qianwen_v3_builder", HERE.parent / "build_qianwen.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def schema():
    return dict(
        version=1,
        title="国内千问 · APP 会话试验 v4",
        description="仅验证音箱自身的国内账户会话，尚未接入语音对话。",
        load="load",
        fields=[],
        actions=[dict(id=a, label=b, fields=[]) for a, b in [
            ("load", "读取状态"), ("login", "准备本次官方请求"),
            ("status", "检查确认状态"), ("cancel", "取消本次请求"),
            ("website", "打开国内千问官网"), ("logout", "退出本地会话"),
        ]],
        flow=dict(initial="login", steps=[
            dict(id="login", title="国内 APP 登录试验", fields=[], actions=["login", "website"],
                 description="先在官方千问 APP 登录国内手机号账户；本候选不支持语音对话。"),
            dict(id="authorize", title="在千问 APP 确认", fields=[], actions=["status", "cancel", "website"],
                 description="确认的是音箱本次请求。普通手机浏览器是否可用尚未验证。",
                 watch="status", interval=3),
            dict(id="configure", title="会话试验结果", fields=[], actions=["status", "logout", "website"],
                 description="身份核验不代表推理、续期或语音已通过。"),
        ]),
    )


def build(destination, codec):
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError("Candidate output is immutable; choose a new destination")
    text = "#!/bin/sh\n# LX06-RUN: root\n# 国内千问 v4 独立会话试验：不提供常驻/本地唤醒/语音入口。\n"
    text += "# LX06-EXTENSION-BEGIN\n# " + json.dumps(schema(), ensure_ascii=False, separators=(",", ":")) + "\n# LX06-EXTENSION-END\n"
    text += "CODEC=${LX06_PROVIDER_CODEC:-}\n" + base.payload.codec_runtime(codec) + "\n"
    text += (HERE / "qianwen-session.sh").read_text("utf8")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, "utf8", newline="\n")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--codec", type=Path, required=True)
    args = parser.parse_args()
    path = build(args.destination, args.codec)
    subprocess.run(["sh", "-n", str(path)], check=True)
    print(path)
