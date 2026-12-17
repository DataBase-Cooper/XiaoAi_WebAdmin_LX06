"""Fixture-only production-order catalog; no production handler registration.

The native adapter reuses webd's exact appmeta/name functions extracted from
a pinned source, plus the existing native cfg/settings readers and lock.
"""
import ctypes as C
import hashlib
import os

from owner_transaction_draft import NativeTransaction, NativeCatalog
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
WEBD_SHA = "be37851e14a786aad9fec28bf68b33b421c751a49f8cd0d269bd468a5b5b8a0c"


def write_appmeta_adapter(source, destination):
    """Build-time extraction; pin LF-normalized bytes across Windows/WSL."""
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != WEBD_SHA:
        raise Invalid("selection_source_changed")
    text = raw.decode("utf-8")
    name = text[text.index("static int app_name_safe("):text.index("static void log_path_for(")]
    count = text[text.index("static int appmeta_count("):text.index("static int appmeta_write(")]
    count = count.replace("appmeta_count(void)", "appmeta_count(const struct ctl_selection *selection)")
    count = count.replace("appmeta_get(int idx,", "appmeta_get(const struct ctl_selection *selection, int idx,")
    count = count.replace("appmeta_read_all(buf, sizeof(buf))", "ctl_selection_meta_read(selection, buf, sizeof(buf))")
    destination.write_text("/* Generated from pinned webd; fixture only. */\n" + name + count, encoding="utf-8")


class Root(C.Structure):
    _fields_ = [("dir", C.c_int), ("parent", C.c_int), ("entry", C.c_char_p)]


class SelectedTransaction(NativeTransaction):
    """Explicit persistent/upload/meta roots, with absolute ancestors pinned.

    Missing script directories are supported and pinned as absent. Metadata
    parent must exist. Recreate this session to select a changed target root;
    no automatic fallback/retry after a loaded edit.
    """
    def __init__(self, library, persistent, uploads, metadata, name):
        self.roots = (Root * 3)()
        self.root_paths = [os.path.abspath(p) for p in (persistent, uploads, metadata)]
        self.root_fds = []
        self.ancestors = (C.c_void_p * 3)()
        self._root_entries = []
        self.root_lib = C.CDLL(str(library))
        self.root_lib.ctl_path_root_open.argtypes = [C.c_char_p, C.c_int]
        self.root_lib.ctl_path_root_open.restype = C.c_void_p
        self.root_lib.ctl_path_root_release.argtypes = [C.c_void_p]
        self.root_lib.ctl_path_root_release.restype = None
        try:
            for index, path in enumerate(self.root_paths):
                parent, entry = os.path.split(path)
                if not entry or entry in (".", ".."):
                    raise Invalid("selection_root")
                encoded = os.fsencode(entry)
                if len(encoded) > 255:
                    raise Invalid("selection_root")
                self._root_entries.append(encoded)
                flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
                parent_fd = os.open(parent, flags)
                self.root_fds.append(parent_fd)
                try:
                    dir_fd = os.open(entry, flags, dir_fd=parent_fd)
                except FileNotFoundError:
                    if index == 2:
                        raise
                    dir_fd = -1
                if dir_fd >= 0:
                    self.root_fds.append(dir_fd)
                self.roots[index] = Root(dir_fd, parent_fd, encoded)
                # Native no-follow walk validates every existing component;
                # absence is separately pinned by the original selection API.
                self.ancestors[index] = self.root_lib.ctl_path_root_open(
                    os.fsencode(path if dir_fd >= 0 else parent), dir_fd if dir_fd >= 0 else parent_fd)
                if not self.ancestors[index]:
                    raise Invalid("selection_root")
            lib = C.CDLL(str(library))
            lib.ctl_selection_target.argtypes = [C.POINTER(Root), C.c_char_p]
            selected = lib.ctl_selection_target(self.roots, name.encode("ascii"))
            if selected not in (0, 1):
                raise Invalid("selection_target")
            super().__init__(library, self.root_paths[selected], name)
            self._script_root = self.ancestors[selected]
        except BaseException:
            self._close_roots()
            raise Invalid("selection_open_refused") from None

    def _close_roots(self):
        for index, root in enumerate(self.ancestors):
            self.root_lib.ctl_path_root_release(root)
            self.ancestors[index] = None
        for fd in reversed(self.root_fds):
            os.close(fd)
        self.root_fds = []

    def close(self):
        super().close()
        self._close_roots()

    def acquire_catalog(self):
        if not self.busy or self._scope is None:
            raise Invalid("catalog_scope_unavailable")
        return SelectedCatalog(self.lib, self._scope, self.roots, self.ancestors)


class SelectedCatalog(NativeCatalog):
    """Same public lease interface; native selected catalog owns all fds."""
    def __init__(self, library, scope, roots, ancestors):
        # Reuse NativeCatalog's exact public-view/JSON/lifetime adapter through
        # a per-instance facade; never mutate the library's legacy functions.
        class Facade:
            pass
        facade = Facade()
        for suffix in ("release", "current", "count", "name", "public"):
            setattr(facade, "ctl_catalog_" + suffix, getattr(library, "ctl_selection_" + suffix))
        library.ctl_selection_acquire_rooted.argtypes = [C.c_void_p, C.POINTER(Root), C.POINTER(C.c_void_p)]
        library.ctl_selection_acquire_rooted.restype = C.c_void_p
        # NativeCatalog calls acquire once and sets ctypes metadata on it.
        # A private callable wrapper accepts that metadata without altering ABI.
        def acquire(borrowed):
            return library.ctl_selection_acquire_rooted(borrowed, roots, ancestors)
        facade.ctl_catalog_acquire = acquire
        super().__init__(facade, scope)
