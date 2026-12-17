"""Apply the shared firmware voice schema to a complete LX06 account script set."""
import argparse,json,re,subprocess
from pathlib import Path
KEY='MODEL_TTS_VOICE'
HERE=Path(__file__).parent
VOICES=['小爱官方',*re.findall(r'!strcmp\(label,"(Edge [^"]+)"\)',(HERE/'voices.h').read_text(encoding='utf-8'))]
assert len(VOICES)==7
def add_listen_pause(script: str) -> str:
    """Add endpoint selection after assembling voice/MCP fields, including on RC135."""
    key = "MODEL_PAUSE_MS"
    header = script.split("# LX06-EXTENSION-BEGIN\n# ", 1)[1].splitlines()[0]
    schema = json.loads(header)
    if any(f["name"] == key for f in schema["fields"]):
        return script
    if any(f["name"] == "SX_MCP_SCRIPTS" for f in schema["fields"]):
        schema["description"] = "登录小米账号后可连续对话。"
    configure = next(step for step in schema["flow"]["steps"] if step["id"] == "configure")
    configure["description"] = "说话被截断时请调长换气时间。下次唤醒生效。"
    field = dict(name=key, env=key, label="预留换气时间", type="select", default="600",
                 options=["400", "600", "800", "1000", "1500", "1600", "2000", "3000", "4000", "5000", "8000"],
                 optionLabels=["0.4 秒", "0.6 秒（推荐）", "0.8 秒", "1 秒", "1.5 秒", "1.6 秒（原设置）",
                               "2 秒", "3 秒", "4 秒", "5 秒", "8 秒"])
    index = next(i for i, f in enumerate(schema["fields"]) if f["name"] == "MODEL_IDLE_SECONDS")
    schema["fields"].insert(index, field)
    save = next(action for action in schema["actions"] if action["id"] == "save")
    for obj in (save, configure):
        fields = obj["fields"]
        fields.insert(fields.index("MODEL_IDLE_SECONDS"), key)
    updated = json.dumps(schema, ensure_ascii=False, separators=(",", ":"))
    assert len(updated.encode()) < 7500, len(updated.encode())
    anchor = "voice_worker() {\n"
    assert script.count(anchor) == 1
    return script.replace("# " + header, "# " + updated, 1).replace(
        anchor, anchor + '    export MODEL_PAUSE_MS="${MODEL_PAUSE_MS:-600}"\n', 1)


def update(s):
    if 'export MODEL_TTS_VOICE=' in s:return add_listen_pause(s)
    schema=s.split('# LX06-EXTENSION-BEGIN\n# ')[1].splitlines()[0]
    j=json.loads(schema)
    cfg=next(v for v in j['fields'] if v['name']=='MODEL_GREETING')
    cfg.update(type='textarea',label='唤醒后问候语（每行一句，最多 5 句，随机播放）',placeholder='例如  我在呢，请说。')
    j['fields'].insert(j['fields'].index(cfg),dict(name=KEY,env=KEY,label='播报声音',type='select',options=VOICES,default=VOICES[0],maxBytes=96))
    for obj in j['actions']+j.get('flow',{}).get('steps',[]):
        fields=obj['fields']
        if 'MODEL_GREETING' in fields:fields.insert(fields.index('MODEL_GREETING'),KEY)
    new=json.dumps(j,ensure_ascii=False,separators=(',',':'))
    assert len(new.encode())<7500
    s=s.replace('# '+schema,'# '+new)
    s=s.replace('export MODEL_GREETING=', 'export MODEL_TTS_VOICE="$'+'{MODEL_TTS_VOICE-小爱官方}"\nexport MODEL_GREETING=')
    assert '    _gcache=' in s and s.count('        ubus -t 3 call mibrain text_to_speech')==1
    s=s[:s.index('    _gcache=')]+s[s.index('    "$SETTINGS" greeting-upload'):]
    s=s.replace('        ubus -t 3 call mibrain text_to_speech',"""        [ "$("$SETTINGS" run "$0" sh -c 'printf %s "$MODEL_TTS_VOICE"' 2>/dev/null)" = '小爱官方' ] || return 0
        ubus -t 3 call mibrain text_to_speech""")
    start='voice_worker() {'
    assert s.count(start)==1
    s=s.replace(start,start+"""
    if [ "${MODEL_TTS_VOICE:-小爱官方}" != '小爱官方' ]; then
        "${LX06_DIALOGUED:-/usr/bin/lx06-dialogued}" --edge-ready >/dev/null 2>&1 || {
            echo '[错误] 当前固件不支持所选声音，请先升级固件。'
            return 1
        }
    fi""")
    return add_listen_pause(s)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument("base",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    for n in ('super_xiaoai','deepseek','chatgpt','grok'):
        f=n+'_account.sh'
        path=args.out/f
        path.write_text(update((args.base/f).read_text()),newline='\n')
        subprocess.run(['sh','-n',path],check=True)
        print(path.name,path.stat().st_size)
