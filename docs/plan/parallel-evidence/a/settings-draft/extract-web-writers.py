"""Extract reviewed webd managed writers into private TMP, never edit webd.

Only paths and explicit pre-mutation guards are substituted. Function bodies,
metadata parser/order and original failure/durability behavior stay in webd.
"""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("writer_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

FUNCTIONS = ["write_all", "app_name_safe", "app_trusted_dir", "app_regular", "app_open_file",
             "app_atomic", "app_copy_from_tmp", "appmeta_read_all", "appmeta_write",
             "appmeta_append", "appmeta_remove", "deploy_lock_active", "deploy_lock_take",
             "deploy_lock_release", "app_remove_at", "app_upload_crstrip"]


def extract(source, destination, uploads, persistent, metadata, *, uninstall_paths=False, upload_marker=False,
            upload_report=False, uninstall_report=False):
    if uninstall_paths and upload_marker:
        raise ValueError("choose one synchronous marker consumer")
    if upload_report and not upload_marker:
        raise ValueError("upload reporting requires original marker ownership")
    if uninstall_report and (not uninstall_paths or upload_report):
        raise ValueError("uninstall reporting requires exclusive original path guards")
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd source drift before extraction")
    if destination.resolve() == source.resolve() or destination.exists():
        raise ValueError("private output must be new")
    paths = [Path(p).resolve() for p in (uploads, persistent, metadata)]
    # Literal C strings; host fixture is deliberately restricted to TMP paths.
    if any(not str(p).startswith("/tmp/") or re.search(r'["\\\n\r]', str(p)) for p in paths):
        raise ValueError("private TMP paths required")
    text = raw.decode("utf-8")
    bodies, pins = [], {}
    for name in FUNCTIONS:
        # Same column-zero function boundary as the pinned writer inventory.
        start = re.search(r"(?m)^static (?:int|void|long|unsigned char \*)\s*" + name + r"\(", text)
        if start is None:
            raise ValueError("missing function: " + name)
        end = re.search(r"(?m)^}\s*$", text[start.start():])
        if end is None:
            raise ValueError("missing function end: " + name)
        body = text[start.start():start.start() + end.end()]
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        body = body.replace('"/data/lx06"', 'WEB_META_DIR')
        if uninstall_paths and name in ("deploy_lock_take", "deploy_lock_release"):
            # The original marker is captured at O_EXCL creation, BEFORE its
            # first write/fsync. Never adopt a replacement seen after take.
            body = body.replace('openat(d, ".deploy.lock",', 'uninstall_paths_marker_create(d, ".deploy.lock",')
            body = body.replace('unlinkat(d, ".deploy.lock", 0)', 'uninstall_paths_marker_remove(d, ".deploy.lock", 0)')
        if upload_marker and name in ("deploy_lock_take", "deploy_lock_release"):
            body = body.replace('openat(d, ".deploy.lock",', 'upload_marker_create(d, ".deploy.lock",')
            body = body.replace('unlinkat(d, ".deploy.lock", 0)', 'upload_marker_marker_remove(d, ".deploy.lock", 0)')
        if name in ("app_atomic", "app_copy_from_tmp"):
            marker = "renameat(dir, tmp, dir, name)"
            if body.count(marker) != 1:
                raise ValueError("review rename boundary: " + name)
            body = body.replace(marker, "web_guarded_renameat(dir, tmp, dir, name)")
        if name == "app_remove_at":
            marker = "unlinkat(d, name, 0)"
            if body.count(marker) != 1:
                raise ValueError("review unlink boundary")
            body = body.replace(marker, "web_guarded_unlinkat(d, name, 0)")
        if upload_report and name in ("app_atomic", "app_copy_from_tmp", "app_remove_at",
                                      "deploy_lock_take", "deploy_lock_release"):
            # Observe exact syscall returns; do not add I/O, change the
            # original failure branches, or infer a commit from later stat.
            body = body.replace("fsync(fd)", "upload_report_sync(fd,0)")
            body = body.replace("fsync(dir)", "upload_report_sync(dir,1)")
            body = body.replace("fsync(d)", "upload_report_sync(d,1)")
            body = body.replace("web_guarded_renameat(dir, tmp, dir, name)",
                                "upload_report_rename(dir, tmp, dir, name)")
            body = body.replace("unlinkat(dir, tmp, 0)", "upload_report_unlink(dir, tmp, 0,0,1)")
            body = body.replace("web_guarded_unlinkat(d, name, 0)", "upload_report_unlink(d, name, 0,1,0)")
            # Marker remove is guarded in the separately generated single
            # shared implementation. It records its actual unlink there.
            signature, call, phase = {
                "app_atomic": ("int dir,const char *name,const char *data,size_t len,mode_t mode",
                               "dir,name,data,len,mode", '(!strcmp(name,".appmeta")?UR_META:UR_TMP)'),
                "app_copy_from_tmp": ("int dir,const char *name,size_t expect", "dir,name,expect", "UR_PERSIST"),
                "app_remove_at": ("const char *dir,mode_t mode,const char *name", "dir,mode,name", "UR_REMOVE"),
                "deploy_lock_take": ("const char *name", "name", "UR_TAKE"),
                "deploy_lock_release": ("const char *name", "name", "UR_RELEASE"),
            }[name]
            body = body.replace(name + "(", "report_original_" + name + "(", 1)
            void = name == "deploy_lock_release"
            body += (f'\nstatic {"void" if void else "int"} {name}({signature}) {{\n'
                     f'    upload_report_enter({phase});\n')
            if void:
                body += f'    report_original_{name}({call});(void)upload_report_leave(0);\n}}'
            else:
                body += f'    return upload_report_leave(report_original_{name}({call}));\n}}'
        if uninstall_report and name in ("app_atomic", "app_remove_at", "deploy_lock_take", "deploy_lock_release"):
            body = body.replace("fsync(fd)", "uninstall_report_sync(fd,0)")
            body = body.replace("fsync(dir)", "uninstall_report_sync(dir,1)")
            body = body.replace("fsync(d)", "uninstall_report_sync(d,1)")
            body = body.replace("web_guarded_renameat(dir, tmp, dir, name)",
                                "uninstall_report_renamed(web_guarded_renameat(dir, tmp, dir, name))")
            body = body.replace("unlinkat(dir, tmp, 0)", "uninstall_report_unlinked(unlinkat(dir, tmp, 0),1)")
            body = body.replace("web_guarded_unlinkat(d, name, 0)",
                                "uninstall_report_unlinked(web_guarded_unlinkat(d, name, 0),0)")
            signature, call, phase = {
                "app_atomic": ("int dir,const char *name,const char *data,size_t len,mode_t mode",
                               "dir,name,data,len,mode", "DR_META"),
                "app_remove_at": ("const char *dir,mode_t mode,const char *name", "dir,mode,name",
                                  '(!strcmp(dir,APPPERSIST)?DR_PERSIST:(!strcmp(name,uninstall_report_name)?DR_TMP:DR_STATUS))'),
                "deploy_lock_take": ("const char *name", "name", "DR_TAKE"),
                "deploy_lock_release": ("const char *name", "name", "DR_RELEASE"),
            }[name]
            body = body.replace(name + "(", "uninstall_observed_" + name + "(", 1)
            void = name == "deploy_lock_release"
            body += (f'\nstatic {"void" if void else "int"} {name}({signature}) {{\n'
                     f'    int previous=uninstall_report_enter({phase});\n')
            if void:
                body += f'    uninstall_observed_{name}({call});(void)uninstall_report_leave(previous,0);\n}}'
            else:
                body += f'    return uninstall_report_leave(previous,uninstall_observed_{name}({call}));\n}}'
        bodies.append(body)
    header = ('/* Generated only in private TMP from pinned production webd. */\n'
              '#ifndef LX06_SETTINGS_DRAFT_FIXTURE\n#error "web writers are fixture-only"\n#endif\n'
              '#include <time.h>\n#define LX06_STATBUF struct stat\n#define LX06_STAT stat\n'
              '#define LX06_FSTAT fstat\n#define LX06_STATAT fstatat\n'
              f'#define APPDIR "{paths[0]}"\n#define APPPERSIST "{paths[1]}"\n'
              f'#define WEB_META_DIR "{paths[2]}"\n#define LOCKFILE WEB_META_DIR "/.deploy.lock"\n'
              'static int web_guarded_renameat(int,const char *,int,const char *);\n'
              'static int web_guarded_unlinkat(int,const char *,int);\n')
    if uninstall_paths:
        header += ('#ifndef LX06_UNINSTALL_PATHS_FIXTURE\n#error "path guards required"\n#endif\n'
                   'static int uninstall_paths_marker_create(int,const char *,int,mode_t);\n'
                   'static int uninstall_paths_marker_remove(int,const char *,int);\n')
    if upload_marker:
        header += ('#ifndef LX06_UPLOAD_MARKER_FIXTURE\n#error "upload marker guards required"\n#endif\n'
                   'static int upload_marker_create(int,const char *,int,mode_t);\n'
                   'static int upload_marker_marker_remove(int,const char *,int);\n')
    if upload_report:
        header += ('#ifndef LX06_UPLOAD_REPORT_FIXTURE\n#error "upload report guards required"\n#endif\n'
                   '#include "ctl-web-upload-report.inc"\n')
    if uninstall_report:
        header += ('#include "ctl-web-uninstall-report.inc"\n'
                   'static const char *uninstall_report_name;\n')
    destination.write_text(header + "\n\n".join(bodies) + "\n", encoding="utf-8")
    return pins
