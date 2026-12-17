"""Build one replaceable Claude account/voice RESEARCH upload.

Only this new upload receives the Claude codec and private account namespace.
No frozen firmware, stable upload, shared codec, account or device is modified.
The caller must explicitly nominate the reviewed stable voice implementation.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shlex
import subprocess

HERE = Path(__file__).resolve().parent
ADAPTER = HERE.parents[1]
spec = importlib.util.spec_from_file_location('claude_payload_builder', HERE.parent/'gemini/build_gemini.py')
payload_builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(payload_builder)


def schema():
    defaults = dict(MODEL_ID='', MODEL_BARGE_ANY='0',
                    MODEL_INTERRUPT='等一下,等等,停一下,你说的不对,你说得不对',
                    MODEL_GOODBYE='结束对话,拜拜了哦,克劳德再见',
                    MODEL_GREETING='我在呢，请说。', MODEL_IDLE_SECONDS='120',
                    MODEL_MAX_SECONDS='900', MODEL_TTS_YIELD='0', MODEL_TRACE_ASR='0',
                    MODEL_SPEECH_FLOW='连贯优先')
    fields = [dict(name='auth_code', label='官网显示的完整授权码（含 # 后的状态）', type='password', maxBytes=2048),
              dict(name='model', env='MODEL_ID', label='对话模型', type='select', dynamic=True, options=[], maxBytes=128),
              dict(name='official_wake', label='小爱通道词（留空关闭）', type='text', format='aliases', default='召唤克劳德'),
              dict(name='question', label='测试问题', type='textarea', default='请用一句中文介绍你自己。'),
              dict(name='MODEL_BARGE_ANY', label='打断方式', type='select', options=['0','1'], widget='segments', optionLabels=['打断词','人声']),
              dict(name='MODEL_INTERRUPT', label='打断词', type='text', format='words'),
              dict(name='MODEL_GOODBYE', label='结束词', type='text', format='words'),
              dict(name='MODEL_GREETING', label='唤醒后问候语', type='text', maxBytes=240),
              dict(name='MODEL_IDLE_SECONDS', label='无交互退出时间（秒）', type='number', format='integer', min=1, max=3600),
              dict(name='MODEL_MAX_SECONDS', label='最长会话时间（秒）', type='number', format='integer', min=1, max=86400)]
    for field in fields:
        if field['name'] in defaults:
            field.update(env=field['name'], default=defaults[field['name']])
    config = [f['name'] for f in fields if f['name'] not in ('auth_code','question')]
    actions = [dict(id='login',label='登录账户',fields=[]),
               dict(id='complete-login',label='完成登录',fields=['auth_code']),
               dict(id='website',label='打开官网',fields=[]),
               dict(id='models',label='更新模型列表',fields=[]),
               dict(id='status',label='账户状态',fields=[]),
               dict(id='test',label='文字测试',fields=['model','question']),
               dict(id='regenerate-greeting',label='重新生成问候',fields=[]),
               dict(id='save',label='保存配置',fields=config),
               dict(id='logout',label='退出本地账户',fields=[]),
               dict(id='load',label='读取当前配置',fields=[])]
    flow = dict(initial='login',steps=[
        dict(id='login',title='登录账户',fields=[],actions=['login','website'],
             description='使用公开 Claude Code 手动授权流程，官网会显示 Claude Code。此独立候选尚未真实账号验收。'),
        dict(id='authorize',title='完成官网授权',fields=['auth_code'],actions=['complete-login','login'],back='login',
             description='电脑或手机只协助官方网页授权，将页面显示的完整授权码填回音箱。'),
        dict(id='configure',title='对话设置',fields=config+['question'],actions=['save','models','regenerate-greeting','status','test','website','logout'],
             description='模型目录和权限以官方实际返回为准；登录成功不等于此独立客户端获准推理。')])
    return defaults, dict(version=1,title='Claude · 账户与语音候选',load='load',
                          description='公开手动 PKCE 协议研究；无 API Key、无电脑推理桥接；尚未真实账号与语音验收。',
                          fields=fields,actions=actions,flow=flow)


def build(destination, codec_binary, voice_source):
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError('never overwrite an earlier candidate')
    defaults, extension = schema()
    text = '#!/bin/sh\n# LX06-COPY-CODES: on\n# LX06-RUN: root\n# LX06-RESIDENT: on\n# LX06-LOCALWAKEUP: on\n# LX06-SESSION-MANAGED: on\n# LX06-SETTINGS: official_wake\n# 小爱通道唤醒词=召唤克劳德\n'
    text += '# LX06-EXTENSION-BEGIN\n# '+json.dumps(extension,ensure_ascii=False,separators=(',',':'))+'\n# LX06-EXTENSION-END\n'
    text += 'if [ "${1:-}" != --configured ]; then\n'
    text += ''.join('export '+key+'='+shlex.quote(value)+'\n' for key,value in defaults.items())
    text += 'fi\nXA=/usr/lib/lx06/xiaoai\nSETTINGS=/usr/lib/lx06/script-settings\nVOICE=/usr/bin/lx06-model-voice\nAUDIO=/usr/bin/lx06-model-audio\nHTTP=/usr/bin/lx06-model-http\nCODEC=${LX06_PROVIDER_CODEC:-}\n'
    text += 'if [ "${1:-}" = --configured ]; then shift; else\n  if [ "${1:-}" = --session-worker ]; then exec "$SETTINGS" run "$0" sh "$0" --configured "$@"; fi\nfi\n'
    common = (ADAPTER/'account-common.sh').read_text('utf8')
    if common.count('prepare() {') != 1:
        raise ValueError('common prepare contract changed')
    # A named wrapper adds Claude-owned filesystem preflight without changing
    # the common source or any other account's behavior.
    text += common.replace('prepare() {','account_common_prepare() {',1)+'\n'
    text += payload_builder.codec_runtime(codec_binary)+'\n'+(HERE/'claude-account.sh').read_text('utf8')+'\n'
    voice = Path(voice_source).read_text('utf8')
    marker = '# Included independently in each upload.'
    if voice.count(marker) != 1:
        raise ValueError('explicit reviewed stable voice source required')
    voice = voice[voice.index(marker):]
    if voice.count('grok|chatgpt)') != 1:
        raise ValueError('stable voice uninstall contract changed')
    text += '# LX06-VOICE-SOURCE-SHA256: '+hashlib.sha256(voice.encode()).hexdigest()+'\n'
    text += voice.replace('grok|chatgpt)','grok|chatgpt|claude)',1)
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(text,'utf8',newline='\n')
    return destination


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--codec',required=True,type=Path)
    parser.add_argument('--voice-source',required=True,type=Path)
    args=parser.parse_args()
    result=build(args.destination,args.codec,args.voice_source)
    subprocess.run(['sh','-n',str(result)],check=True)
    print(result)
