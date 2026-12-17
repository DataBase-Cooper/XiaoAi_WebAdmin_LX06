"""Build clearly labelled Tencent account-login experiments, not voice adapters.

No provider operation occurs here. Official frontend phoneNumber/verificationCode
requests are reproduced only when a human explicitly presses the SMS login action.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import shlex
import subprocess

HERE=Path(__file__).resolve().parent
ADAPTER=HERE.parents[1]
spec=importlib.util.spec_from_file_location('gemini_builder', HERE.parent/'gemini/build_gemini.py')
builder=importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def build(destination, codec):
    destination=Path(destination)
    destination.mkdir(parents=True,exist_ok=True)
    # Studio's web origin differs from its production API host. Public module
    # 66964 exports zo -> j -> _() -> api.hunyuan.tencent.com on the external
    # production site. Never POST a consumed SMS code to the HTML frontend.
    for provider,label,site,api_host,prefix in [
        ('hunyuan','混元','https://aistudio.tencent.com','api.hunyuan.tencent.com','/api/new-portal'),
        ('yuanbao','元宝','https://yuanbao.tencent.com','yuanbao.tencent.com','/api')]:
        schema=dict(version=1,title=label+' · 登录实验（无语音）',
            description='通过官网获取短信，在音箱验证会话；当前未接入模型对话。',load='load',
            fields=[dict(name='account',label='中国大陆手机号',type='password',maxBytes=11),
                    dict(name='sms_code',label='官网获取的短信验证码',type='password',maxBytes=6)],
            actions=[dict(id='login',label='开始登录',fields=[]),dict(id='website',label='打开官网',fields=[]),
                     dict(id='sms-login',label='验证并登录',fields=['account','sms_code']),
                     dict(id='status',label='检查账户',fields=[]),dict(id='logout',label='退出本地账户',fields=[]),
                     dict(id='load',label='读取当前状态',fields=[])],
            flow=dict(initial='login',steps=[
                dict(id='login',title='开始登录',fields=[],actions=['login'],description='当前仅测试账户会话，尚不支持语音对话。'),
                dict(id='authorize',title='短信验证',fields=['account','sms_code'],actions=['website','sms-login'],
                     description='官网获取短信后，将同一手机号和验证码填到这里。',back='login'),
                dict(id='configure',title='账户检查',fields=[],actions=['status','logout'],
                     description='验证音箱会话是否仍有效。模型对话和自动续期尚未实现。')]))
        text='#!/bin/sh\n# LX06-RUN: root\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema,ensure_ascii=False,separators=(',',':'))+'\n# LX06-EXTENSION-END\n'
        text+='SETTINGS=/usr/lib/lx06/script-settings\n'
        text+=(ADAPTER/'account-common.sh').read_text('utf8')+'\n'
        for key,value in dict(PROVIDER=provider,SITE=site,API_HOST=api_host,API_BASE='https://'+api_host,LOGIN_PATH=prefix+'/login/phonelogin',
                              IDENTITY_PATH=prefix+'/getuserinfo').items():
            text+=key+'='+shlex.quote(value)+'\n'
        text+=builder.codec_runtime(codec)+'\n'+(HERE/'session-login.sh').read_text('utf8')
        path=destination/(provider+'_login_test.sh')
        path.write_text(text,'utf8',newline='\n')
        subprocess.run(['sh','-n',str(path)],check=True)
    return destination


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--codec',required=True,type=Path)
    args=parser.parse_args()
    print(build(args.destination,args.codec))
