"""Pinned original marker and EXIT checks on the unique parser's full extent.

Private TMP only. Preserve legacy originals; remove only their 8192 clamp from
renamed copies. No multipart, declaration, matcher or caps implementation.
"""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('header_audit', DRAFT / 'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
EXIT_SHA = '9d854a8c5553a5d024c628ccbf69cef0b5ee4f7d412eac493e4407fd05108a39'


def extract(webd, destination):
    webd, destination = Path(webd), Path(destination)
    raw = webd.read_bytes().replace(b'\r\n', b'\n')
    phrase = webd.parent.parent / 'xiaoai/script-phrase-check.c'
    checks = phrase.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['hooks/webd/webd.c']:
        raise ValueError('review webd drift before header extraction')
    if hashlib.sha256(checks).hexdigest() != EXIT_SHA:
        raise ValueError('review original EXIT checker drift')
    target = str(destination.resolve())
    if not target.startswith('/tmp/') or re.search(r'["\\\n\r]', target) or destination.exists():
        raise ValueError('new private TMP output required')

    def function(text, name):
        start = re.search(r'(?m)^(?:static )?(?:int|unsigned) ' + name + r'\(', text)
        end = re.search(r'(?m)^}\s*$', text[start.start():]) if start else None
        if not end:
            raise ValueError('missing original function: ' + name)
        return text[start.start():start.start() + end.end()]

    marker = function(raw.decode(), 'app_marker_flags')
    text = checks.decode()
    exit_check = function(text, 'lx06_exit_phrases_ok')
    # Share the original helper bodies verbatim in a private symbol namespace.
    helpers = [function(text, name) for name in
               ('line_at', 'starts', 'bridge_header', 'value_nonempty', 'find_value', 'audio_mic_open')]
    pins = {name: hashlib.sha256(body.encode()).hexdigest() for name, body in
            [('app_marker_flags', marker), ('lx06_exit_phrases_ok', exit_check)]}
    for name, body in [('marker', marker), ('exit', exit_check)]:
        if body.count('if (n > 8192) n = 8192;') != 1:
            raise ValueError('review original ' + name + ' clamp')
    marker = marker.replace('if (n > 8192) n = 8192;', '')
    legacy_exit = exit_check.replace('int lx06_exit_phrases_ok(', 'static int upload_header_legacy_exit_ok(')
    exit_check = exit_check.replace('if (n > 8192) n = 8192;', '')
    names = ('line_at', 'starts', 'bridge_header', 'value_nonempty', 'find_value', 'audio_mic_open')
    output = '\n\n'.join([*helpers, marker, exit_check, legacy_exit])
    for name in names:
        output = re.sub(r'\b' + name + r'\b', 'upload_header_' + name, output)
    output = output.replace('app_marker_flags(', 'upload_header_marker_flags(')
    output = output.replace('int lx06_exit_phrases_ok(', 'static int upload_header_exit_ok(')
    destination.write_text('/* Pinned original checks; caller supplies validated complete extent. */\n'
        '#ifndef LX06_UPLOAD_HEADER_FIXTURE\n#error "header checks are fixture-only"\n#endif\n' +
        output + '\n', encoding='utf-8')
    return pins
