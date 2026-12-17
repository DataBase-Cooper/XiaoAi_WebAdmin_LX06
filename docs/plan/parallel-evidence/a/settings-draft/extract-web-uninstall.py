"""Extract the pinned uninstall owner and bounded private-tree walk in TMP.

External keeper/extension/user cleanup/bind/resident calls remain owner hooks.
No script is executed by this extractor or the host fixture.
"""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("uninstall_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
forget_spec = importlib.util.spec_from_file_location("uninstall_forget", DRAFT / "extract-helper-forget.py")
forget = importlib.util.module_from_spec(forget_spec)
forget_spec.loader.exec_module(forget)


def extract(source, destination, logs, oldlogs, backup, *, uninstall_paths=False, uninstall_report=False,
            recognition=False, recognition_binding=False):
    if recognition_binding and not recognition:
        raise ValueError("coordinated binding requires recognition uninstall")
    if uninstall_report and not uninstall_paths:
        raise ValueError("uninstall reporting requires original path guards")
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before uninstall extraction")
    paths = [destination.resolve(), *[Path(p).resolve() for p in (logs, oldlogs, backup)]]
    if any(not str(p).startswith("/tmp/") or re.search(r'["\\\n\r]', str(p)) for p in paths):
        raise ValueError("private TMP paths required")
    if destination.exists() or destination.resolve() == source.resolve():
        raise ValueError("private output must be new")
    text, bodies, pins = raw.decode(), [], {}
    for name in ("app_remove_at", "app_remove_tree", "h_apps_uninstall"):
        start = re.search(r"(?m)^static (?:int|void) " + name + r"\(", text)
        if start is None:
            raise ValueError("missing function: " + name)
        end = re.search(r"(?m)^}\s*$", text[start.start():])
        if end is None:
            raise ValueError("missing end: " + name)
        body = text[start.start():start.start() + end.end()]
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        if name == "app_remove_at":
            body = body.replace("app_remove_at(", "uninstall_external_remove_at(")
            body = body.replace("unlinkat(", "uninstall_tree_unlinkat(")
        elif name == "app_remove_tree":
            body = body.replace("unlinkat(", "uninstall_tree_unlinkat(")
        else:
            if recognition_binding:
                marker = ('  {\n    char bound[65];\n'
                    '    if (lx06_official_bind_read(bound, sizeof(bound)) == 1 && !strcmp(bound, name))\n'
                    '      lx06_official_bind_clear_at(LX06_OFFICIAL_BIND_PATH);\n  }')
                if body.count(marker) != 1:
                    raise ValueError("review original late binding cleanup boundary")
                body = body.replace(marker,
                    '  /* Binding coordinated inside the final settings -> wake scope. */')
            # Retain the original owner order, pending/partial states and notes.
            # Only managed candidates/meta join the existing settings lock.
            body = body.replace("app_remove_at(", "uninstall_remove_at(")
            body = body.replace("appmeta_remove(name)", "uninstall_finalize(name)")
            body = body.replace("cleanup = app_declared_uninstall(script);", "cleanup = uninstall_declared_cleanup(script);")
            # Each invocation is fresh. It cannot adopt a marker installed by
            # a reentrant external hook, even when that marker has this name.
            if body.count("if (strcmp(holder, name))") != 1:
                raise ValueError("review original deploy adoption boundary")
            body = body.replace("if (strcmp(holder, name))", "if (1) /* fresh owner: no marker adoption */")
            for marker in ("  if (ext_forget(name)", "  legacy = app_legacy(name);",
                           "  if (deploy_lock_active(holder, sizeof(holder)))",
                           "  memset(&q, 0, sizeof(q));", "  app_runlog_path(name,",
                           "  if (uninstall_remove_at(APPDIR, 0700, name)",
                           "  ww_repair_missing_links();", "  app_remove_linklog(linkp);",
                           "  d = app_trusted_dir(BKDIR"):
                if marker in body:
                    if body.count(marker) != 1:
                        raise ValueError("review checkpoint: " + marker)
                    body = body.replace(marker, "  if (uninstall_checkpoint()) goto fail;\n" + marker)
        if uninstall_paths:
            body = body.replace("app_trusted_dir(", "uninstall_paths_dir(")
            if name == "app_remove_tree":
                # Recursive calls go through the same bounded ancestry stack.
                body = body.replace("app_remove_tree(", "uninstall_paths_tree(")
                body = body.replace("static int uninstall_paths_tree(", "static int uninstall_original_tree(", 1)
            elif name == "h_apps_uninstall":
                body = body.replace("app_remove_tree(", "uninstall_paths_tree(")
                body = body.replace("deploy_lock_release(", "uninstall_paths_deploy_release(")
        if uninstall_report:
            body = body.replace("fsync(d)", "uninstall_report_sync(d,1)")
            if name == "app_remove_at":
                body = body.replace("uninstall_external_remove_at(", "uninstall_observed_external_remove_at(", 1)
                body += ('\nstatic int uninstall_external_remove_at(const char *dir,mode_t mode,const char *name) {\n'
                         '    int previous=uninstall_report_enter(!strcmp(dir,APPLOGDIR)?DR_LOG:DR_OLDLOG);\n'
                         '    return uninstall_report_leave(previous,uninstall_observed_external_remove_at(dir,mode,name));\n}')
            elif name == "h_apps_uninstall":
                # Last successful response only, after the original release.
                marker = '    send_json(fd, js);'
                if body.count(marker) != 1:
                    raise ValueError("review uninstall completion boundary")
                body = body.replace(marker,
                    '    if(uninstall_report_active) uninstall_report_active->trace.owner_complete=1;\n' + marker)
                # Keep phase around original root fsync as well as recursion.
                marker = '    int result = uninstall_paths_tree(d, name, 0, &count), e = errno;'
                if body.count(marker) != 1:
                    raise ValueError("review uninstall tree boundary")
                body = body.replace(marker, '    int previous=uninstall_report_enter(DR_TREE);\n' + marker)
                body = body.replace('    close(d); errno = e;\n    if (result) goto fail;',
                    '    close(d); errno = e;\n    (void)uninstall_report_leave(previous,result);\n    if (result) goto fail;')
        bodies.append(body)
    header = ('/* Generated only in private TMP from pinned production webd. */\n'
              '#ifndef LX06_SETTINGS_DRAFT_FIXTURE\n#error "uninstall is fixture-only"\n#endif\n'
              f'#define APPLOGDIR "{paths[1]}"\n#define LOGDIR "{paths[2]}"\n'
              f'#define BKDIR "{paths[3]}"\n')
    # Consume the existing helper's forget operation without requiring the
    # already-deleted script/schema or reacquiring its own settings lock.
    helper = source.parents[2] / "runtime/model-adapter/script-settings.c"
    block, pins["helper_forget_block"] = forget.forget_body(helper,
        name="uninstall_original_forget", sync="uninstall_settings_fsync",
        unlink="rec_uninstall_forget_unlink" if recognition else "unlinkat")
    if uninstall_report:
        marker = ('rec_uninstall_forget_unlink' if recognition else 'unlinkat') + '(dir,file,0)'
        if block.count(marker) != 1:
            raise ValueError("review original forget unlink boundary")
        block = block.replace(marker, f'uninstall_report_unlinked({marker},0)')
    bodies.insert(0, block)
    destination.write_text(header + "\n\n".join(bodies) + "\n")
    return pins
