"""Serialize one effective extension object (including optional model intents) through the ORIGINAL C extension parser.

The caller supplies the compiled original script-settings helper. This module
owns no parser, record, authority, business dispatch or online capability.
"""
import json
import subprocess


def declaration(schema, helper):
    raw = json.dumps(schema, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
    result = subprocess.run([str(helper), 'check'], input=raw, capture_output=True, timeout=10)
    if result.returncode:
        raise ValueError('original extension parser rejected declaration')
    return raw


def script_header(schema, helper, compiler):
    raw = declaration(schema, helper)
    # The existing native expression compiler remains the only pattern parser.
    for binding in schema.get('default_bindings', []):
        selection = binding.get('selection', {})
        for item in selection.get('answer_patterns', []) + selection.get('all_patterns', []):
            compiler.compile(item['pattern'])
    return '# LX06-EXTENSION-BEGIN\n# ' + raw.decode('utf-8') + '\n# LX06-EXTENSION-END\n'
