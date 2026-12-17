"""Prepare an isolated lifecycle candidate; never rewrite production inputs."""
import hashlib
import difflib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('reap_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
PINS = {
    'keeper.c': 'eba363a15ec8b400de7593791c7cf37ff97651959894a469f6576f795029024c',
    'app-extension-api.h': '5c201003290be474561ca4cce6864c9e72a6a9fe4c3ac4872dae18e529ea69c0',
    'webd.c': 'be37851e14a786aad9fec28bf68b33b421c751a49f8cd0d269bd468a5b5b8a0c',
}
NAME_HELPER = '''static int idle_extension_name(const char *name) {
    return strnlen(name,LK_NAME_LEN)==36&&!strncmp(name,"ext-",4)&&
        strspn(name+4,"0123456789abcdef")==32;
}
'''
BUSY_OLD = '''        stop_job(&jobs[i],lk_now_ms()); return EBUSY;'''
BUSY_NEW = '''        /* A stale Web idle snapshot must not stop a newly started extension.
         * Explicit uninstall uses LK_STOP after this busy response instead.
         * Keep legacy non-extension FORGET behavior unchanged. */
        if (!idle_extension_name(name)) stop_job(&jobs[i],lk_now_ms());
        return EBUSY;'''
UNINSTALL_OLD = '''    if(lk_call(&q,&r,500)&&errno!=ENOENT)return -1;'''
UNINSTALL_NEW = '''    if(lk_call(&q,&r,500)&&errno!=ENOENT) {
        if(errno!=EBUSY)return -1;
        /* Explicit uninstall only: one bounded STOP, then return pending.
         * STOP success/ENOENT is not cleanup confirmation. A later explicit
         * request must obtain FORGET success before deleting cached results. */
        q.action=LK_STOP;
        if(lk_call(&q,&r,500)&&errno!=ENOENT)return -1;
        errno=EBUSY;return -1;
    }'''
REGULAR_OLD = '''      } else {
        goto fail;
      }
'''
REGULAR_NEW = '''      } else {
        /* Explicit uninstall must still stop an application whose name has
         * the extension-job shape. This is not the background idle sweep.
         * A successful STOP is pending, never a FORGET/cleanup receipt. */
        q.action=LK_STOP;
        if(lk_call(&q,&r,500)&&errno!=ENOENT)goto fail;
        errno=EBUSY;goto fail;
      }
'''


def uninstall_rpc(text):
    function = audit.function(text, 'h_apps_uninstall')
    return function[function.index('  {\n    if (lk_call(&q, &r, 500)'):
                    function.index('  /* 先解析脚本声明的日志链接')]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(keeper, api, destination):
    destination = Path(destination)
    resolved = destination.resolve()
    if resolved.parent == Path('/tmp') or not str(resolved).startswith('/tmp/') or destination.exists():
        raise ValueError('new nested private TMP output required')
    texts = {}
    for path in (Path(keeper), Path(api), Path(api).with_name('webd.c')):
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        if path.name not in PINS or digest(raw) != PINS[path.name]:
            raise ValueError('review original reap source drift: '+path.name)
        texts[path.name] = raw.decode('utf-8')
    original_forget = audit.function(texts['keeper.c'], 'forget')
    original_uninstall = audit.function(texts['app-extension-api.h'], 'ext_forget')
    if original_forget.count(BUSY_OLD) != 1 or original_uninstall.count(UNINSTALL_OLD) != 1:
        raise ValueError('review busy/explicit uninstall boundary')
    candidate_forget = original_forget.replace(BUSY_OLD, BUSY_NEW)
    candidate_uninstall = original_uninstall.replace(UNINSTALL_OLD, UNINSTALL_NEW)
    original_rpc = uninstall_rpc(texts['webd.c'])
    if original_rpc.count(REGULAR_OLD) != 1:
        raise ValueError('review ordinary uninstall busy boundary')
    candidate_rpc = original_rpc.replace(REGULAR_OLD, REGULAR_NEW)
    old_comment = '''  /* One bounded RPC per HTTP request. Waiting/sleeping here blocks the entire
     Web loop and can trigger portwatch. Browser retries pending work using the
     shared scheduler; keeper must confirm cleanup before success is reported. */'''
    new_comment = '''  /* One bounded FORGET, plus at most one explicit STOP on busy. No waiting
     or loop here: the browser schedules a later request. STOP never confirms
     cleanup; keeper FORGET must succeed before files are removed. */'''
    if texts['webd.c'].count(old_comment) != 1:
        raise ValueError('review ordinary uninstall RPC comment')
    candidates = {
        'keeper.c': texts['keeper.c'].replace(original_forget, NAME_HELPER+candidate_forget, 1),
        'app-extension-api.h': texts['app-extension-api.h'].replace(original_uninstall, candidate_uninstall, 1),
        'webd.c': texts['webd.c'].replace(original_rpc, candidate_rpc, 1).replace(old_comment, new_comment, 1),
    }
    # All unrelated bytes and the original action/admission/runner sequence stay
    # intact. In particular, this does not install START or relax ext_running.
    anchors = {}
    for source, names in {
        'keeper.c': ('valid_name', 'validate', 'request', 'begin_start', 'stop_job', 'remove_tree'),
        'app-extension-api.h': ('ext_reap_idle', 'ext_running', 'h_extension_action', 'ext_job'),
        'webd.c': ('h_apps_upload', 'run_app_profile', 'kill_app'),
    }.items():
        for name in names:
            before = audit.function(texts[source], name)
            if before != audit.function(candidates[source], name):
                raise ValueError('unrelated lifecycle anchor changed: '+name)
            anchors[name] = digest(before.encode())
    destination.mkdir(mode=0o700)
    for name, text in candidates.items():
        (destination/name).write_text(text, encoding='utf-8')
    # The native harness executes exact extracted functions with synthetic
    # daemon dependencies. It never starts a daemon or opens its real socket.
    sweep = audit.function(texts['app-extension-api.h'], 'ext_reap_idle')
    if sweep.count('"/data/lx06/keeper"') != 1:
        raise ValueError('review private slots path seam')
    sweep = sweep.replace('"/data/lx06/keeper"', 'REAP_PRIVATE_DIR')
    regular_prefix = '''static int fixture_regular_uninstall(const char *name) {
    struct lk_request q={0};struct lk_reply r;
    q.magic=LK_MAGIC;q.action=LK_FORGET;strcpy(q.name,name);
'''
    header = ('#ifndef LX06_EXTENSION_REAP_FIXTURE\n#error "reap is fixture-only"\n#endif\n'+
              '#ifdef REAP_ORIGINAL\n'+original_forget+'\n#else\n'+NAME_HELPER+candidate_forget+
              '\n#endif\n'+sweep+'\n#ifdef REAP_ORIGINAL\n'+original_uninstall+
              '\n#else\n'+candidate_uninstall+'\n#endif\n'+regular_prefix+
              '#ifdef REAP_ORIGINAL\n'+original_rpc+'#else\n'+candidate_rpc+'#endif\n'+
              '    return 0;\nfail:return -1;\n}\n')
    (destination/'reap.generated.h').write_text(header, encoding='utf-8')
    patch = ''
    for name, candidate in candidates.items():
        parent = 'hooks/robust/' if name=='keeper.c' else 'hooks/webd/'
        path = 'kws/lx06-installer/'+parent+name
        patch += ''.join(difflib.unified_diff(texts[name].splitlines(True),candidate.splitlines(True),
                                            fromfile='a/'+path,tofile='b/'+path))
    (destination/'extension-reap.patch').write_text(patch, encoding='utf-8')
    return dict(source_lf_sha256=PINS, unchanged_anchors_lf_sha256=anchors,
                candidate_lf_sha256={n:digest(t.encode()) for n,t in candidates.items()},
                extracted_lf_sha256=digest(header.encode()),
                patch_lf_sha256=digest(patch.encode()),
                integrated=False, actual_rpc=False, actual_daemon=False)
