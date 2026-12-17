"""Build Gemini's independent upload, without changing a firmware or shared file.

The protocol codec travels in the script as a verified gzip payload and expands
only into the current operation's root-private TMP. Provider URLs, login policy,
permissions, model mapping and extension steps remain upload-owned source.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

HERE = Path(__file__).resolve().parent
ADAPTER = HERE.parents[1]


def codec_runtime(binary):
    raw = Path(binary).read_bytes()
    if not raw or len(raw) > 1024 * 1024:
        raise ValueError('codec must be nonempty and at most 1 MiB')
    digest = hashlib.sha256(raw).hexdigest()
    compressed = gzip.compress(raw, compresslevel=9, mtime=0)
    payload = '\n'.join("        printf '" + ''.join('\\%03o' % b for b in compressed[i:i+128]) + "'"
                        for i in range(0, len(compressed), 128))
    return r'''
provider_codec_hash() {
    [ -f "$1" ] && [ -x "$1" ] && [ ! -L "$1" ] || return 1
    local sum
    sum=$(sha256sum "$1" 2>/dev/null) || return 1
    [ "${sum%% *}" = '@HASH@' ]
}
provider_codec_runtime() {
    # Every account operation already owns private 0700 WORK. Expansion there
    # is cheap, needs no global cache, and cleanup/uninstall leave no hash dirs.
    if [ -n "${CODEC:-}" ] && provider_codec_hash "$CODEC"; then return; fi
    [ -n "${WORK:-}" ] && [ -d "$WORK" ] && [ ! -L "$WORK" ] || return 1
    local stage
    stage=$(mktemp "$WORK/.codec.XXXXXX") || return 1
    if ! {
@PAYLOAD@
    } | gzip -dc > "$stage"; then rm -f "$stage"; return 1; fi
    chmod 700 "$stage" || { rm -f "$stage"; return 1; }
    provider_codec_hash "$stage" || { rm -f "$stage"; return 1; }
    mv -f "$stage" "$WORK/provider-codec" || { rm -f "$stage"; return 1; }
    CODEC=$WORK/provider-codec
}
'''.replace('@HASH@', digest).replace('@PAYLOAD@', payload)



def schema():
    defaults = dict(MODEL_ID='gemini-2.5-pro', MODEL_BARGE_ANY='0',
                    MODEL_INTERRUPT='等一下,等等,停一下,你说的不对,你说得不对',
                    MODEL_GOODBYE='结束对话,拜拜了哦,双子再见',
                    MODEL_GREETING='我在呢，请说。', MODEL_IDLE_SECONDS='120',
                    MODEL_MAX_SECONDS='900', MODEL_TTS_YIELD='0', MODEL_TRACE_ASR='0',
                    MODEL_SPEECH_FLOW='连贯优先')
    fields = [dict(name='auth_code', label='Google 官网显示的一次性授权码', type='password', maxBytes=2048),
              dict(name='model', env='MODEL_ID', label='对话模型', type='select', dynamic=True,
                   options=['gemini-2.5-pro'], default='gemini-2.5-pro', maxBytes=128),
              dict(name='official_wake', label='小爱通道词（留空关闭）', type='text', format='aliases', default='召唤双子'),
              dict(name='question', label='测试问题', type='textarea', default='请用一句中文介绍你自己。')]
    fields += [dict(name='MODEL_BARGE_ANY', label='打断方式', type='select', options=['0','1'],
                    widget='segments', optionLabels=['打断词','人声']),
               dict(name='MODEL_INTERRUPT', label='打断词', type='text', format='words'),
               dict(name='MODEL_GOODBYE', label='结束词', type='text', format='words'),
               dict(name='MODEL_GREETING', label='唤醒后问候语', type='text', maxBytes=240),
               dict(name='MODEL_IDLE_SECONDS', label='无交互退出时间（秒）', type='number', format='integer', min=1, max=3600),
               dict(name='MODEL_MAX_SECONDS', label='最长会话时间（秒）', type='number', format='integer', min=1, max=86400)]
    for f in fields:
        if f['name'] in defaults:
            f.update(env=f['name'], default=defaults[f['name']])
    config = [f['name'] for f in fields if f['name'] not in ('auth_code', 'question')]
    actions = [dict(id='login', label='登录账户', fields=[]),
               dict(id='complete-login', label='完成登录', fields=['auth_code']),
               dict(id='models', label='更新模型列表', fields=[]),
               dict(id='status', label='账户状态', fields=[]),
               dict(id='test', label='文字测试', fields=['model', 'question']),
               dict(id='regenerate-greeting', label='重新生成问候', fields=[]),
               dict(id='save', label='保存配置', fields=config),
               dict(id='logout', label='退出本地账户', fields=[]),
               dict(id='load', label='读取当前配置', fields=[])]
    flow = dict(initial='login', steps=[
        dict(id='login', title='登录账户', fields=[], actions=['login'],
             description='用 Google 账户授权 Gemini Code Assist。账户地区、年龄或组织限制由官方判断。'),
        dict(id='authorize', title='完成 Google 授权', fields=['auth_code'], actions=['complete-login','login'],
             description='在官网完成登录，将页面显示的一次性授权码填到这里。', back='login'),
        dict(id='configure', title='对话设置', fields=config+['question'],
             actions=['save','models','regenerate-greeting','status','test','logout'],
             description='模型列表来自账户额度接口，不代表所有 Gemini 网页模型。')])
    return defaults, dict(version=1, title='Gemini · 账户与语音',
                         description='Google 官方授权；音箱独立对话。初始模型为上游 CLI 默认值，账户实际可用项以更新结果为准。',
                         load='load', fields=fields, actions=actions, flow=flow)


def build(destination, codec_binary, voice_source):
    defaults, extension = schema()
    text = '#!/bin/sh\n# LX06-COPY-CODES: on\n# LX06-RUN: root\n# LX06-RESIDENT: on\n# LX06-LOCALWAKEUP: on\n# LX06-SESSION-MANAGED: on\n# LX06-SETTINGS: official_wake\n# 小爱通道唤醒词=召唤双子\n'
    text += '# LX06-EXTENSION-BEGIN\n# '+json.dumps(extension,ensure_ascii=False,separators=(',',':'))+'\n# LX06-EXTENSION-END\n'
    text += 'if [ "${1:-}" != --configured ]; then\n'
    text += ''.join('export '+k+'='+shlex.quote(v)+'\n' for k,v in defaults.items())
    text += 'fi\nXA=/usr/lib/lx06/xiaoai\nSETTINGS=/usr/lib/lx06/script-settings\nVOICE=/usr/bin/lx06-model-voice\nAUDIO=/usr/bin/lx06-model-audio\nHTTP=/usr/bin/lx06-model-http\nCODEC=${LX06_PROVIDER_CODEC:-}\n'
    text += 'if [ "${1:-}" = --configured ]; then shift; else\n  if [ "${1:-}" = --session-worker ]; then exec "$SETTINGS" run "$0" sh "$0" --configured "$@"; fi\nfi\n'
    text += (ADAPTER/'account-common.sh').read_text('utf8')+'\n'
    text += codec_runtime(codec_binary)+'\n'+(HERE/'gemini-account.sh').read_text('utf8')+'\n'
    # Only this newly generated upload's uninstall ownership changes; shared
    # source and frozen firmware remain byte-for-byte untouched.
    # The caller MUST select a reviewed stable voice tail; never silently take
    # today's experimental audio scheduler from the development directory.
    voice = Path(voice_source).read_text('utf8')
    marker = '# Included independently in each upload.'
    if marker not in voice:
        raise ValueError('voice source lacks the explicit account voice marker')
    voice = voice[voice.index(marker):]
    voice_hash = hashlib.sha256(voice.encode()).hexdigest()
    text += '# LX06-VOICE-SOURCE-SHA256: '+voice_hash+'\n'
    text += voice.replace('grok|chatgpt)', 'grok|chatgpt|gemini)')
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, 'utf8', newline='\n')
    return destination


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    parser.add_argument('--codec', required=True, type=Path)
    parser.add_argument('--voice-source', required=True, type=Path,
                        help='reviewed stable account-voice.sh tail or frozen full account script')
    args=parser.parse_args()
    path=build(args.destination,args.codec,args.voice_source)
    subprocess.run(['sh','-n',str(path)],check=True)
    print(path)
