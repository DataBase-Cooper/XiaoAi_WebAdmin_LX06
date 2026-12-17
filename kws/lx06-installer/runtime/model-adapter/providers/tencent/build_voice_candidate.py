"""Build one isolated Hunyuan voice candidate from proven public wire fields.

The existing research uploads and codec are never overwritten. Caller must
choose the frozen voice tail explicitly; only a session TMP export and its
single-file cleanup are added. No audio scheduling is changed here.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shlex
import subprocess

HERE=Path(__file__).resolve().parent
ADAPTER=HERE.parents[1]
spec=importlib.util.spec_from_file_location('gemini_voice_builder',HERE.parent/'gemini/build_gemini.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)


def schema():
    defaults,extension=shared.schema()
    # Empty dynamic selects have no value, rather than an invalid empty-string
    # environment override. Saved provider values are overlaid by SETTINGS.
    defaults.pop('MODEL_ID',None)
    extension.update(title='混元 · 语音候选（未真机验收）',
                     description='官网短信会话和流式语音候选；尚未完成真实账户与音箱验收。')
    fields=[f for f in extension['fields'] if f['name']!='auth_code']
    fields[:0]=[dict(name='account',label='中国大陆手机号',type='password',maxBytes=11),
                dict(name='sms_code',label='官网获取的短信验证码',type='password',maxBytes=6)]
    for f in fields:
        if f['name']=='model':
            f.update(options=[]);f.pop('default',None)
        elif f['name']=='official_wake':f['default']='召唤混元'
        elif f['name']=='MODEL_GOODBYE':f['default']='结束对话,拜拜了哦,混元再见'
    defaults['MODEL_GOODBYE']='结束对话,拜拜了哦,混元再见'
    extension['fields']=fields
    config=[f['name'] for f in fields if f['name'] not in ('account','sms_code','question')]
    extension['actions']=[a for a in extension['actions'] if a['id']!='complete-login']
    extension['actions']+=[dict(id='website',label='打开官网',fields=[]),
                           dict(id='sms-login',label='验证并登录',fields=['account','sms_code'])]
    extension['flow']=dict(initial='login',steps=[
        dict(id='login',title='登录账户',fields=[],actions=['login'],
             description='官网正常获取短信，音箱验证自己的账户会话；当前语音候选未真机验收。'),
        dict(id='authorize',title='短信验证',fields=['account','sms_code'],actions=['website','sms-login'],
             description='官网获取短信后先不要提交；将同一手机号和验证码填到这里。',back='login'),
        dict(id='configure',title='对话设置',fields=config+['question'],
             actions=['save','models','regenerate-greeting','status','test','logout'],
             description='模型只取平台实际返回条目。暂无已验证的额度查询接口。')])
    return defaults,extension


def build(destination,codec,voice_source):
    defaults,extension=schema()
    text='#!/bin/sh\n# LX06-RUN: root\n# LX06-RESIDENT: on\n# LX06-LOCALWAKEUP: on\n# LX06-SESSION-MANAGED: on\n# LX06-SETTINGS: official_wake\n# 小爱通道唤醒词=召唤混元\n'
    text+='# LX06-EXTENSION-BEGIN\n# '+json.dumps(extension,ensure_ascii=False,separators=(',',':'))+'\n# LX06-EXTENSION-END\n'
    text+='if [ "${1:-}" != --configured ]; then\nunset MODEL_ID\n'
    text+=''.join('export '+k+'='+shlex.quote(v)+'\n' for k,v in defaults.items())
    # The existing generic pool cannot commit Cookie jar rotation. Until a
    # verified cookie-aware pool exists, do not start an unused broker process.
    text+='fi\nXA=/usr/lib/lx06/xiaoai\nSETTINGS=/usr/lib/lx06/script-settings\nVOICE=/usr/bin/lx06-model-voice\nAUDIO=/usr/bin/lx06-model-audio\nHTTP=\n'
    text+='if [ "${1:-}" = --configured ]; then shift; else\n  if [ "${1:-}" = --session-worker ]; then exec "$SETTINGS" run "$0" sh "$0" --configured "$@"; fi\nfi\n'
    text+=(ADAPTER/'account-common.sh').read_text('utf8')+'\n'
    constants=dict(PROVIDER='hunyuan',SITE='https://aistudio.tencent.com',API_HOST='api.hunyuan.tencent.com',
                   API_BASE='https://api.hunyuan.tencent.com',LOGIN_PATH='/api/new-portal/login/phonelogin',
                   IDENTITY_PATH='/api/new-portal/getuserinfo',AGENT_ID='HunyuanDefault',
                   GENERATE_PATH='/api/new-portal/generate/id',CHAT_PATH='/api/new-portal/chat',
                   STOP_PATH='/api/new-portal/stop/chat',MODEL_LIST_KEY='modelList')
    text+=''.join(k+'='+shlex.quote(v)+'\n' for k,v in constants.items())
    text+=shared.codec_runtime(codec)+'\n'
    login=(HERE/'session-login.sh').read_text('utf8')
    marker='case "${1:-}" in\n    --web-action)'
    if login.count(marker)!=1:raise ValueError('session source entry marker changed')
    login=login.split(marker)[0]
    login=login.replace('当前仅测试登录，尚不支持语音对话。','当前为语音候选，尚未通过真实账户和音箱验收。')
    login=login.replace('当前是登录实验，尚未接入模型对话；不保证会话长期有效。','当前为未验收的语音候选；不保证会话长期有效。')
    text+=login+'\n'+(HERE/'hunyuan-voice.sh').read_text('utf8')+'\n'
    voice=Path(voice_source).read_text('utf8')
    marker='# Included independently in each upload.'
    if marker not in voice:raise ValueError('explicit stable voice marker missing')
    voice=voice[voice.index(marker):]
    original=voice
    old='    SESSION=$(mktemp -d /tmp/lx06-account-mic.XXXXXX)\n'
    new=old+'    export LX06_TENCENT_CHAT_STATE="$SESSION/tencent-chat"\n'
    cleanup_old='        rm -f "$SESSION/mic" "$SESSION/ready" "$SESSION/http.sock"\n'
    cleanup_new='        rm -f "$SESSION/tencent-chat"\n'+cleanup_old
    if voice.count(old)!=1 or voice.count(cleanup_old)!=1:raise ValueError('stable voice session anchors changed')
    voice=voice.replace(old,new).replace(cleanup_old,cleanup_new)
    text+='# LX06-VOICE-SOURCE-SHA256: '+hashlib.sha256(original.encode()).hexdigest()+'\n'+voice
    destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(text,'utf8',newline='\n')
    subprocess.run(['sh','-n',str(destination)],check=True)
    return destination


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination',type=Path);p.add_argument('--codec',required=True,type=Path)
    p.add_argument('--voice-source',required=True,type=Path)
    a=p.parse_args();print(build(a.destination,a.codec,a.voice_source))
