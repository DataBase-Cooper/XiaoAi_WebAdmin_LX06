"""Build an explicitly labelled domestic Qianwen session-only research upload.

No voice/wake markers and no inference protocol are invented. The generated
candidate belongs in a research directory until real session validation.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('gemini_payload_builder',HERE.parent/'gemini'/'build_gemini.py')
payload=importlib.util.module_from_spec(spec);spec.loader.exec_module(payload)


def schema():
    return dict(version=1,title='国内千问 · APP 会话试验',
                description='仅验证音箱自身的国内账户会话，尚未接入语音对话。',load='load',
                fields=[],actions=[dict(id=a,label=b,fields=[]) for a,b in
                    [('load','读取状态'),('login','生成官方登录链接'),('status','检查确认状态'),
                     ('cancel','取消本次请求'),('website','打开国内千问官网'),('logout','退出本地会话')]],
                flow=dict(initial='login',steps=[
                    dict(id='login',title='国内 APP 登录试验',fields=[],actions=['login','website'],
                         description='使用已登录国内手机号账户的千问 APP。当前不支持语音对话。'),
                    dict(id='authorize',title='在官方 APP 确认',fields=[],actions=['status','cancel','website'],
                         description='仅打开官方确认链接；手机直接打开能否完成确认仍待验证。',watch='status',interval=3),
                    dict(id='configure',title='会话状态',fields=[],actions=['status','logout','website'],
                         description='身份检查通过仅表示音箱获得会话，不代表已支持语音对话。')]))


def build(destination,codec):
    text='#!/bin/sh\n# LX06-RUN: root\n# 国内千问 APP 会话协议试验：不提供常驻/本地唤醒/语音入口。\n'
    text+='# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema(),ensure_ascii=False,separators=(',',':'))+'\n# LX06-EXTENSION-END\n'
    text+='CODEC=${LX06_PROVIDER_CODEC:-}\n'+payload.codec_runtime(codec)+'\n'+(HERE/'qianwen-session.sh').read_text('utf8')
    destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(text,'utf8',newline='\n');return destination


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('destination',type=Path);parser.add_argument('--codec',type=Path,required=True)
    args=parser.parse_args();path=build(args.destination,args.codec)
    subprocess.run(['sh','-n',str(path)],check=True);print(path)
