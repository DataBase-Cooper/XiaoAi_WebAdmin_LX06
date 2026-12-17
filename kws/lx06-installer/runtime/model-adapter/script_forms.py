"""Attach per-script Web88 layout declarations without changing runtime bodies.

Run on a staged directory after building the scripts, before signing/packaging.
The schema owns labels, fields, action permissions and step visibility.
The optional form selects button order, emphasis and repeat-row captions.
"""
import argparse
import base64
import json
from pathlib import Path

BEGIN = b'# LX06-EXTENSION-BEGIN\n# '
END = b'\n# LX06-EXTENSION-END'
HEADER = b'# LX06-PANELS: '
# Indent metadata: legacy uploaders treat column-one LX06 headers with
# braces as spoken templates. Web88 reads indented comment headers.
NORMALIZE = b'# LX06-NORMALIZE: '


def normalization(schema):
    """A script with {} intentionally keeps all free text verbatim."""
    comma = [['，', ','], 'trimEndComma']
    simple_list = [*comma, 'collapseCommas']
    rules = {}
    for field in schema['fields']:
        key = field['name']
        if field.get('format') in ('words', 'aliases') or key in (
                'official_command', 'XZ_LISTEN_END_WORD', 'video_channel_words'):
            rules[key] = simple_list
        elif key in ('next_words', 'previous_words', 'stop_words', 'single_words',
                     'cancel_single_words', 'mcp_channel_words'):
            # Avoid collapsing separators or spaces within regular expressions.
            rules[key] = comma
        elif key == 'manual_devices':
            rules['manual_devices.name'] = simple_list
    return NORMALIZE + json.dumps(rules,ensure_ascii=False,separators=(',', ':')).encode()
# A preview/test action belongs to its repeating row, not to the footer.
INLINE = {'xz-greeting-preview': 'xz_greeting', 'lx-source-test': 'lx_source'}


def declare(data):
    head, rest = data.split(BEGIN, 1)
    raw, body = rest.split(END, 1)
    schema = json.loads(raw)
    lines = [line for line in head.splitlines() if line.lstrip(b' \t').startswith(NORMALIZE)]
    if len(lines) > 1:
        raise ValueError('Duplicate normalization header')
    if lines:
        head = head.replace(lines[0]+b'\n', b'  '+lines[0].lstrip(b' \t')+b'\n', 1)
    else:
        head += b'  '+normalization(schema)+b'\n'
    existing = [v[len(HEADER):] for v in head.splitlines() if v.startswith(HEADER)]
    if len(existing) > 1:
        raise ValueError('Duplicate panel header')
    layout = json.loads(base64.b64decode(existing[0], validate=True)) if existing else {}
    if layout.get('form'):
        return head+BEGIN+raw+END+body
    if existing:
        raise ValueError('Migrate the existing panel layout explicitly')
    actions = schema['actions']
    # Legacy Web88 added this action implicitly. Make it part of the script,
    # including its step, so native validation and the UI share one list.
    greeting = next((f for f in schema['fields'] if f.get('env') in ('DB_GREETING','XZ_WAKE_TEXT')),None)
    if greeting and not any(a['id']=='regenerate-greeting' for a in actions):
        actions.append(dict(id='regenerate-greeting',label='重新生成问候',fields=[]))
        for step in schema.get('flow',{}).get('steps',[]):
            if greeting['name'] in step['fields']:
                step['actions'].append('regenerate-greeting')
        raw = json.dumps(schema, ensure_ascii=False, separators=(',', ':')).encode()
    automatic = {f.get('onChange') for f in schema['fields']}
    rows = {r['row_type'] for r in schema.get('repeat_inputs',[])}
    footer = [a['id'] for a in actions if a['id'] not in automatic and INLINE.get(a['id']) not in rows]
    form = {'footer':footer}
    if 'save' in footer:
        form['primary']='save'
    if len(footer)<=2:
        form['weights']=[1]*len(footer)
    if rows or any(f.get('env')=='MODEL_GREETING' for f in schema['fields']):
        form['labels']={'add':'＋ 添加','restore':'预览默认','up':'上移','remove':'移除',
                        'previous':'上一页','next':'下一页','preview':'试听'}
    layout = {'version':1,'form':form}
    hint = base64.b64encode(json.dumps(layout, ensure_ascii=False, separators=(',', ':')).encode())
    if len(hint)>6144 or len(raw)>=16384:
        raise ValueError('Declaration too large')
    result=head+HEADER+hint+b'\n'+BEGIN+raw+END+body
    if result.index(END)+len(END)>=32768:
        raise ValueError('Extension outside Web88 scan range')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    for path in sorted(args.directory.glob('*.sh')):
        data=path.read_bytes()
        if BEGIN not in data:
            continue
        result=declare(data)
        if declare(result)!=result:
            raise ValueError('Non-idempotent declaration')
        if result!=data:
            path.write_bytes(result)
        print(path.name,len(result))
