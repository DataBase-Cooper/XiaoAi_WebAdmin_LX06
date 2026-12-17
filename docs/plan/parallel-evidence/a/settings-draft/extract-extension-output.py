"""Extract the existing Web state decoder; retain its public-event validator."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PIN = '5c201003290be474561ca4cce6864c9e72a6a9fe4c3ac4872dae18e529ea69c0'


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review output decoder seam: '+old)
    return text.replace(old, new)


def extract(api, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    raw = Path(api).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError('review original output decoder source drift')
    spec = importlib.util.spec_from_file_location('output_writer_audit', DRAFT/'audit-writers.py')
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    function = audit.function(raw.decode(), 'h_extension_state')
    start, end = function.index('    int valid=0;'), function.index('    if(!valid)snprintf(')
    block = function[start:end]
    # The original display decoder permits a missing/nonboolean running field.
    # Observations require a typed boolean; they still do not prove job exit.
    block = replace(block, 'if(ev>=0&&doc.tokens[ev].type==XZ_JSON_OBJECT&&',
        'int run=xz_json_object_get(&doc,0,"running");\n'
        '            if(run>=0&&doc.tokens[run].type==XZ_JSON_PRIMITIVE&&\n'
        '               (ext_raw_eq(&doc,run,"true")||ext_raw_eq(&doc,run,"false"))&&\n'
        '               ev>=0&&doc.tokens[ev].type==XZ_JSON_OBJECT&&')
    old_start = block.index('                        int finished=')
    old_end = block.index('valid=1;', old_start)+len('valid=1;')
    block = block[:old_start]+(
        '                        out->running=ext_raw_eq(&doc,run,"true");\n'
        '                        out->exitcode=ec;\n'
        '                        out->values_updated=ext_raw_eq(&doc,fresh,"true");\n'
        '                        out->length=z;memcpy(out->event,event,z+1);valid=1;')+block[old_end:]
    text = ('/* HOST ONLY. Existing h_extension_state decoding slice. */\n'
        'static int rxo_decode(char *buf,ssize_t n,struct ext_schema *schema,struct rxo_decoded *out) {\n'
        '    if(!buf||!out||n<=0||n>=EXT_EVENT_CAP+255||memchr(buf,0,(size_t)n)) return -1;\n'
        '    memset(out,0,sizeof(*out));\n'+block.replace('sizeof(buf)-1', '(EXT_EVENT_CAP+255)')+
        '    return valid?0:-1;\n}\n')
    destination.write_text(text, encoding='utf-8')
    return dict(api_lf_sha256=PIN, original_function_lf_sha256=hashlib.sha256(function.encode()).hexdigest(),
                decoder_lf_sha256=hashlib.sha256(text.encode()).hexdigest(),
                typed_running=True, original_public_schema=True)
