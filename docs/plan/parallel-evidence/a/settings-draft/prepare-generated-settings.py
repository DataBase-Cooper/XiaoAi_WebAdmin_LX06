"""Compose the original generator verifier with an already parsed native cfg."""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'test-extension-helper-forget.c': '078086f80a3a7fd368b97a717912fa09d4e617472a4a1ea69c6232539556bd92',
    'ctl-helper.inc': '02baff6f1b9981bfaffd040765164dd432869af878ea04b3869a9832b391cda8',
    'generator-declaration.c': '7322e2a40fa3905d86276c762762c8610a33ede046c8d20b40198f4fc8ab5d62',
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review original generator verifier seam')
    return text.replace(old, new, 1)


def prepare(destination):
    destination = Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()):
        raise ValueError('existing direct private TMP directory required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('generated settings dependency drift: '+name)
    text = (DRAFT/'generator-declaration.c').read_text()
    text = once(text, 'int gen_verify_fd(int fd, const char *app,',
        'static int gs_verify_cfg(const struct cfg *c, const char *app,')
    text = once(text, 'if(!out || !app || !fields', 'if(!c || !out || !app || !fields')
    text = once(text, '    struct cfg *c=malloc(sizeof(*c));\n', '')
    text = once(text, '    if(!c || !t) { free(c); free(t); return CFG_CAPACITY; }\n'
        '    int rc=decl_read_fd(fd,c);\n    if(rc) goto done;\n    rc=CFG_INVALID;',
        '    if(!t) return CFG_CAPACITY;\n    int rc=CFG_INVALID;')
    text = once(text, '    free(t); free(c); return rc;', '    free(t); return rc;')
    helper = (DRAFT/'ctl-helper.inc').read_text()
    start = 'static int ctl_edit_record('
    end = 'static int ctl_request_bytes('
    if helper.count(start)!=1 or helper.count(end)!=1:
        raise ValueError('review original CTL edit seam')
    edit = helper[helper.index(start):helper.index(end)]
    edit = once(edit, start, 'static int gs_ctl_edit_record(')
    edit = once(edit, 'ctl_public(effective,merged,edit->public_json)', 'gs_validate_cfg(effective)')
    text += '\n'+edit
    driver = (DRAFT/'test-extension-helper-forget.c').read_text()
    start, end = 'static void sample(', '#ifdef RHF_TEST_IO_FAULTS\nstatic int unlink_calls'
    if driver.count(start)!=1 or driver.count(end)!=1:
        raise ValueError('review original pending fixture seam')
    text += '\n'+once(driver[driver.index(start):driver.index(end)],start,'static void gs_sample(')
    text = '#ifndef LX06_GENERATED_SETTINGS_FIXTURE\n#error "host fixture only"\n#endif\n'+text
    output = destination/'generated-settings-verifier.generated.h'
    if output.exists():
        raise ValueError('refuse existing generated settings output')
    output.write_text(text)
    return dict(dependencies=PINS,
        generated_sha256={output.name:hashlib.sha256(output.read_bytes()).hexdigest()},
        flags=['-DLX06_GENERATED_SETTINGS_FIXTURE'])
