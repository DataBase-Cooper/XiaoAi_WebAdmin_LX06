"""Pinned original official writers, private TMP paths and inert device hooks.

Handler bodies and binding cleanup decisions remain exact source blocks.
No production edits, listener, scripts, device actions or replacement parser.
"""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('wake_writer_readers', DRAFT/'extract-wake-review.py')
readers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(readers)


def extract(webd, official, destination, wake, locks, route):
    raw = Path(webd).read_bytes().replace(b'\r\n', b'\n')
    other = Path(official).read_bytes().replace(b'\r\n', b'\n')
    if (hashlib.sha256(raw).hexdigest() != readers.audit.PINS['hooks/webd/webd.c'] or
            hashlib.sha256(other).hexdigest() != readers.OFFICIAL_PIN):
        raise ValueError('review original wake writer drift')
    destination = Path(destination)
    paths = [Path(p).resolve() for p in (destination, wake, locks, route)]
    if any(not str(p).startswith('/tmp/') or re.search(r'["\\\n\r]', str(p)) for p in paths):
        raise ValueError('private TMP paths required')
    if destination.exists() or len(set(paths)) != len(paths):
        raise ValueError('distinct new private output required')
    text = raw.decode('utf-8')
    blocks = {}
    for name in ('app_file_marker_flags', 'ww_official_apply', 'h_ww_official', 'h_ww_official_bind', 'ww_modify'):
        # app_file_marker_flags returns unsigned; the shared audit accepts int/void.
        start = re.search(r'(?m)^static (?:int|void|unsigned) '+name+r'\(', text)
        if start is None:
            raise ValueError('original writer missing')
        end = re.search(r'(?m)^}\s*$', text[start.start():])
        if end is None:
            raise ValueError('original writer boundary missing')
        blocks[name] = text[start.start():start.start()+end.end()]
    official_text = other.decode('utf-8')
    for name in ('lx06_official_bind_write_at', 'lx06_official_bind_clear_at', 'lx06_script_has_line',
                 'lx06_official_marker', 'lx06_official_bind_decide_at'):
        start = re.search(r'(?m)^static inline int '+name+r'\(', official_text)
        if start is None:
            raise ValueError('original binding writer missing')
        end = re.search(r'(?m)^}\s*$', official_text[start.start():])
        blocks[name] = official_text[start.start():start.start()+end.end()]
    uninstall = readers.audit.function(text, 'h_apps_uninstall')
    first = uninstall.index('  {\n    char bound[65];')
    last = uninstall.index('\n  deploy_lock_release(name);', first)
    blocks['uninstall_binding_cleanup'] = uninstall[first:last]
    binding = '\n'.join(blocks[n] for n in blocks if n.startswith('lx06_'))
    web = '\n'.join(blocks[n] for n in ('app_file_marker_flags', 'ww_official_apply',
                                      'h_ww_official', 'h_ww_official_bind', 'ww_modify'))
    output = ('/* Exact original blocks; path macros and inert host hooks only. */\n'
              '#ifndef LX06_WAKE_WRITER_FIXTURE\n#error "wake writer is fixture-only"\n#endif\n'
              '#include "channel-route.h"\n'
              f'#define WWBASE "{paths[1]}"\n'
              '#define LX06_OFFICIAL_BIND_PATH WWBASE "/official_bind"\n'
              f'#define WM_LOCK_DIRECTORY "{paths[2]}"\n'
              f'#define WM_LOCK_PATH "{paths[2]}/lx06-ww-mutate.lock"\n'
              f'#define WM_ROUTE_PATH "{paths[3]}"\n'
              'static int wm_gate_calls,wm_log_calls,wm_recording,wm_allowed=1;\n'
              'static int ww_mutation_fd=-1;\n'
              'static void ww_kws_gate(int on) { if(on!=1) abort();wm_gate_calls++; }\n'
              'static void ww_log(const char *fmt,...) { (void)fmt;wm_log_calls++; }\n'
              'static int ww_recording_active(void) { return wm_recording; }\n'
              'static int lx06_scripts_allowed(void) { return wm_allowed; }\n'
              'static int lx06_official_bind_read(char *out,size_t n) {\n'
              '  return lx06_official_bind_read_at(LX06_OFFICIAL_BIND_PATH,out,n);\n}\n'
              'static int wm_original_open(const char *path,int flags,...) {\n'
              '  mode_t mode=0; if(flags&O_CREAT) { va_list ap;va_start(ap,flags);mode=va_arg(ap,int);va_end(ap); }\n'
              '  if(!strcmp(path,"/tmp/xiaoai-agent/route.default")) path=WM_ROUTE_PATH;\n'
              '  if(!strcmp(path,"/tmp/lx06-ww-mutate.lock")) path=WM_LOCK_PATH;\n'
              '  return open(path,flags,mode);\n}\n'
              '#define open wm_original_open\n#define rename wm_guarded_rename\n' + binding + '\n' + web +
              '\nstatic void wm_original_uninstall_cleanup(const char *name) {\n' +
              blocks['uninstall_binding_cleanup'] + '\n}\n#undef open\n#undef rename\n')
    destination.write_text(output, encoding='utf-8')
    return {n: hashlib.sha256(b.encode()).hexdigest() for n, b in blocks.items()}
