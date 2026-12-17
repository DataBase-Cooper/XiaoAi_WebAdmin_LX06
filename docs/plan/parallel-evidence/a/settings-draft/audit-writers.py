"""Read-only A writer inventory for T21/T24, pinned to reviewed production input.

Outputs only source metadata and reviewed call sites. Does not open DATA,
execute handlers/scripts, acquire locks or inspect another checkout.
This finite source audit is not proof against arbitrary third-party writers.
"""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[5]
PREFIX = "kws/lx06-installer/"
PINS = {
    "hooks/webd/webd.c": "be37851e14a786aad9fec28bf68b33b421c751a49f8cd0d269bd468a5b5b8a0c",
    "runtime/model-adapter/script-settings.c": "c07094f3f477f4a820c5f9a0dd0d22e049e349091819276b4d6642f83d7932d4",
    "runtime/common/script-settings-store.h": "62e042047fccd978bd8c5c35f13567c553712174f5ad0cfce77ba1b21fb07d9d",
    "hooks/webd/app-extension-api.h": "7093ac29a2db79c30713da3555c21ccda00d3e3032347420f0f88bd7cc6187d8",
    "hooks/webd/app-extension-runner.h": "98ffa8abb24075c1195090d1c83b82801cec48313e99616d3fe169ca8fd79865",
}
ENTRIES = [
    ("hooks/webd/webd.c", "h_apps_upload", "deploy-only",
     ["deploy_lock_take(name)", "app_atomic(d, name", "app_copy_from_tmp(m, name", "appmeta_append(name)", "app_remove_at(APPDIR"],
     "Hold original settings lock across fresh conflict audit, upload/persist/meta/tmp removal; release before optional run/extension work."),
    ("hooks/webd/webd.c", "h_apps_uninstall", "deploy-only",
     ["deploy_lock_take(name)", "app_remove_at(APPDIR", "app_remove_at(APPPERSIST", "appmeta_remove(name)"],
     "After original keeper/uninstall preparation, recheck under common lock before managed script/meta deletion. Do not hold across arbitrary user cleanup/helper calls."),
    ("hooks/webd/webd.c", "appmeta_write", "caller-scope-only",
     ['app_atomic(d, ".appmeta"'],
     "Upload/uninstall scope must cover the whole read-modify-write, not only atomic metadata rename."),
    ("hooks/webd/webd.c", "appmeta_append", "caller-scope-only",
     ["appmeta_read_all(", "appmeta_write("], "Caller must hold shared scope across read and append."),
    ("hooks/webd/webd.c", "appmeta_remove", "caller-scope-only",
     ["appmeta_read_all(", "appmeta_write("], "Caller must hold shared scope across read and remove."),
    ("runtime/model-adapter/script-settings.c", "main", "original-settings-lock",
     ['openat(dir,".lock"', "flock(lock,LOCK_EX|LOCK_NB)", "unlinkat(dir,file,0)", "save(dir,name)"],
     "save/forget already contend on same pathname; guarded root/lock identity and new record preservation still require the gated helper adapter. forget currently ignores directory fsync failure."),
    ("runtime/model-adapter/script-settings.c", "save", "caller-held-original-settings-lock",
     ["ext_request(&schema", "ext_rows_edit(&schema", "commit_record(dir,name)"],
     "Validate the original request and all row fields, then use the same locked whole-record commit. No second roster store."),
    ("runtime/model-adapter/script-settings.c", "commit_record", "caller-held-original-settings-lock",
     ["fsync(f)", "renameat(dir,temp,dir,file)", "fsync(dir)"],
     "Use existing guarded _locked transaction in draft; preserve unknown/password/CTL fields and original durability outcome."),
    ("runtime/common/script-settings-store.h", "settings_dir", "bootstrap-only",
     ["mkdir(LX06_SETTINGS_DIR,0700)", "O_NOFOLLOW"],
     "New writer participant never creates store/parents. Production first-store bootstrap needs one explicit owner decision before integration."),
]


def function(text, name):
    start = re.search(r"(?m)^(?:static )?(?:int|void|long) " + re.escape(name) + r"\([^;{}]*\)\s*\{", text)
    if start is None:
        raise ValueError("reviewed function missing: " + name)
    # Functions start at column zero; nested static declarations are indented.
    end = re.search(r"(?m)^}\s*$", text[start.start():])
    if end is None:
        raise ValueError("reviewed function end missing: " + name)
    return text[start.start():start.start() + end.end()]


def audit():
    texts = {}
    for path, expected in PINS.items():
        raw = (ROOT / PREFIX / path).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("review source drift before updating inventory: " + path)
        texts[path] = raw.decode("utf-8")
    entries = []
    for path, name, state, markers, request in ENTRIES:
        body = function(texts[path], name)
        if any(marker not in body for marker in markers):
            raise ValueError("reviewed mutation path changed: " + name)
        entries.append(dict(path=PREFIX + path, function=name, current_lock=state,
                            lf_sha256=hashlib.sha256(body.encode()).hexdigest(), markers=markers,
                            integration_request=request, status="production-not-changed"))
    return dict(owner="A", tasks=["T21", "T24"], base="bf7c21b73ef66fb4a013c3d60ab091900d1f280d",
                scope="active managed script candidates/appmeta/settings; excludes frozen release copies, arbitrary user scripts and unrelated wake/OTA stores",
                source_pins_lf={PREFIX + path: sha for path, sha in PINS.items()}, writers=entries,
                excluded_checked=["app_path_ensure reads deployed script; no promotion mutation",
                                  "ext_forget/extension runner writes temporary action state, not managed candidates/appmeta/settings; actions may invoke helper independently",
                                  "official-router settings reader is read-only; real wake/session/caps lease remains separate owner work"],
                state="offline-inventory-and-participant-only; production-common-lock-integration-pending-T14")


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
