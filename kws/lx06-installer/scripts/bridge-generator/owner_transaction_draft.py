"""LX06_TEST_FIXTURE_ONLY: synchronous T24 native-owner consumption.

No web endpoint, daemon, compiler, new persistence or caps/matcher service.
The caller supplies a privately built adapter and the existing owners' audit.
All script uploads/deletes must join the SAME native settings lock before
production integration. This host adapter is deliberately not registered.
"""
import ctypes as C
import json
import os
import secrets
import time
import uuid

from settings_draft import Invalid, effective

LX06_TEST_FIXTURE_ONLY = True
CAP = 8192
Audit = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_void_p)
ScopedAudit = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_void_p, C.c_void_p)
Gate = C.CFUNCTYPE(C.c_int, C.c_void_p)
Declarations = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)


def candidate_views(public, script_id, k4, modes):
    """Project the LOCKED native candidate through the existing K4 view.

    Never read an uploaded script/record again in Python. Mode is explicitly
    supplied by the session owner; no guessing from app names/audio/op names.
    """
    if public.get("version") != 1 or public.get("status") != "offline_unverified":
        raise Invalid("helper_view")
    views = []
    channel = dict(local_channel=public["channel"]["local"],
                   official_channel=public["channel"]["official"],
                   channel_start_ms=public["channel"]["start_ms"],
                   channel_max_ms=public["channel"]["max_ms"])
    if not public["apps"]:
        # A script's entry channels exist even without a PHONE App/session.
        # Empty internal app handle is NOT a new declared/online App name.
        # K4 already represents disabled control and both channel semantics.
        return [(script_id, "", k4.view_stub(script_id, channel, {}))]
    for app in public["apps"]:
        name = app["app"]
        defaults = dict(local_channel=public["channel"]["local"],
                        official_channel=public["channel"]["official"],
                        channel_start_ms=public["channel"]["start_ms"],
                        channel_max_ms=public["channel"]["max_ms"],
                        ctl_rows=app["rows"], ctl_start_ms=app["start_ms"],
                        ctl_max_ms=app["max_ms"], timeout=app["timeout"],
                        bargein=app["bargein"])
        # ctl_public already rejects explicit empty/malformed exits through
        # cfg_bridge_app_view. Its empty strings therefore mean ABSENT, not a
        # blank declaration. Keep that distinction for the effective consumer;
        # K4 still supplies empty public display values for absent fields.
        for key in ("exit", "hangup"):
            if app[key]:
                defaults[key] = app[key]
        if name not in modes:
            raise Invalid("session_owner_missing")
        view = effective(script_id, defaults, {}, modes[name], k4.view_stub)
        view["overridden"] = list(public["overridden"])
        views.append((script_id, name, view))
    return views


class NativeTransaction:
    """One synchronous form session, no threads or retained UI authorization.

    The native snapshot stays private; public results contain no revision
    bytes/credentials. Rejected or uncertain writes leave the revision intact
    for an explicit reload; there is never an automatic retry.
    """
    _caps_process_owner = None
    def __init__(self, library, scripts, name):
        self.lib = C.CDLL(str(library))
        self.lib.ctl_owner_load.argtypes = [C.c_int, C.c_char_p, C.POINTER(C.c_void_p), C.c_void_p]
        self.lib.ctl_owner_load_at.argtypes = [C.c_int, C.c_int, C.c_char_p,
                                             *self.lib.ctl_owner_load.argtypes[1:]]
        self.lib.ctl_owner_load_rooted.argtypes = [*self.lib.ctl_owner_load_at.argtypes[:-1],
                                                 C.c_void_p, C.c_void_p]
        self.lib.ctl_owner_load_guarded_at.argtypes = [*self.lib.ctl_owner_load_at.argtypes[:-1],
                                                      Gate, C.c_void_p, C.c_void_p]
        self.lib.ctl_owner_load_guarded_rooted.argtypes = [*self.lib.ctl_owner_load_rooted.argtypes[:-1],
                                                          Gate, C.c_void_p, C.c_void_p]
        self.lib.ctl_owner_apply.argtypes = [C.c_int, C.c_char_p, C.c_void_p,
                                           C.c_char_p, C.c_size_t, C.c_int,
                                           Audit, C.c_void_p, C.c_void_p]
        self.lib.ctl_owner_apply_guarded.argtypes = [*self.lib.ctl_owner_apply.argtypes[:-1],
                                                   Gate, C.c_void_p, C.c_void_p]
        self.lib.ctl_owner_apply_reviewed.argtypes = [*self.lib.ctl_owner_apply_guarded.argtypes[:-1],
                                                    Declarations, C.c_void_p, C.c_void_p]
        self.lib.ctl_owner_apply_scoped.argtypes = [*self.lib.ctl_owner_apply.argtypes[:6],
                                                  ScopedAudit, C.c_void_p, Gate, C.c_void_p,
                                                  Declarations, C.c_void_p, C.c_void_p]
        self.lib.ctl_owner_apply_anchored.argtypes = [C.c_int, C.c_int, C.c_char_p,
                                                     *self.lib.ctl_owner_apply_scoped.argtypes[1:]]
        self.lib.ctl_owner_release.argtypes = [C.c_void_p]
        self.lib.ctl_owner_release.restype = None
        self.name = name.encode("ascii")
        path = os.path.abspath(scripts)
        parent, entry = os.path.split(path)
        self.dir = self.parent = -1
        self.entry = os.fsencode(entry)
        if not self.entry or len(self.entry) > 255:
            raise Invalid("owner_directory")
        try:
            flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
            self.parent = os.open(parent, flags)
            self.dir = os.open(entry, flags, dir_fd=self.parent)
        except BaseException:
            if self.parent >= 0:
                os.close(self.parent)
            self.parent = -1
            raise Invalid("owner_directory") from None
        self.revision = C.c_void_p()
        self.busy = False
        self._scope = None
        # This retained session owns all of its synchronous caps probes. A new
        # session gets a fresh namespace; failed probes consume their sequence.
        # These are host-candidate identities, never a device/keeper identity.
        self._target_form = None
        self._caps_namespace = secrets.randbits(62) + 1
        self._caps_sequence = 0
        self._caps_active = None
        self._caps_profile = None

    def _available(self):
        if self.busy or self.dir < 0:
            raise Invalid("owner_session_unavailable")

    def close(self):
        if self.busy:
            raise Invalid("owner_session_unavailable")
        self._caps_active = None
        if self._caps_profile is not None:
            self._caps_profile.dispose()
            self._caps_profile = None
        if NativeTransaction._caps_process_owner is self:
            NativeTransaction._caps_process_owner = None
        self.lib.ctl_owner_release(self.revision)
        self.revision = C.c_void_p()
        if self.dir >= 0:
            os.close(self.dir)
            self.dir = -1
        if self.parent >= 0:
            os.close(self.parent)
            self.parent = -1

    def sync_saved_target(self, snapshot, form, current):
        """The complete form's same-call continuation, BEFORE snapshot release.

        No second save/read adoption, background worker or browser admission.
        Native owns field mapping/source currency. This session owns serial
        identity and OPEN; the existing B profile owns TLS/caps validation.
        """
        from token_sync_draft import Profile
        profile = Profile()
        borrow = self.lib.recognition_target_profile_borrow
        borrow.argtypes = [C.c_void_p, C.c_int, C.POINTER(Profile)]
        check = self.lib.recognition_target_profile_current
        check.argtypes = [C.c_void_p, C.c_int]
        release = self.lib.recognition_target_profile_release
        release.argtypes = [C.c_void_p]
        if self.busy or self.dir < 0 or self._target_form is not form or self._caps_active is not None:
            raise Invalid('target_caps_owner')
        ticket = object()
        self._caps_active = ticket
        self.busy = True
        def live():
            return (self._caps_active is ticket and self._target_form is form and
                    self.dir >= 0 and current() is True and bool(snapshot.handle) and
                    check(snapshot.handle, self.dir) == 0)
        try:
            rc = borrow(snapshot.handle, self.dir, C.byref(profile))
            if rc == 1:
                return 'not_configured'
            if rc:
                return 'unconfirmed'
            if self._caps_profile is None:
                if NativeTransaction._caps_process_owner not in (None, self):
                    return 'unconfirmed'
                from token_sync_b16_draft import B16CapsProfile
                self._caps_profile = B16CapsProfile(self.lib._name, fixture_only=True,
                    admit_saved=self._admit_target_caps, claim_identity=self._claim_target_caps)
                NativeTransaction._caps_process_owner = self
            # Only this live call can lend immutable profile bytes or claim an
            # identity. Old callbacks cannot regain a later form's loan.
            self._caps_loan = (ticket, live, {n:getattr(profile,n) for n,_ in Profile._fields_})
            event = self._caps_profile.caps_request(profile, ticket, live)
            if event.get('request_id') is not ticket or not live():
                return 'unconfirmed'
            if event.get('code') == 4001:
                return 'token_invalid'
            return 'caps_ready' if event.get('status') == 'caps_ready' else 'failed'
        except Exception:
            # Never surface provider/ctypes exceptions, credential buffers or
            # saved record values to public feedback. Save remains confirmed.
            return 'unconfirmed'
        finally:
            release(snapshot.handle)
            C.memset(C.byref(profile), 0, C.sizeof(profile))
            self._caps_loan = None
            self._caps_active = None
            self.busy = False

    def _admit_target_caps(self, projection):
        loan = getattr(self, '_caps_loan', None)
        return bool(loan and self._caps_active is loan[0] and loan[1]() and
                    dict(projection) == loan[2])

    def _claim_target_caps(self):
        loan = getattr(self, '_caps_loan', None)
        if not loan or self._caps_active is not loan[0] or not loan[1]():
            raise Invalid('target_caps_expired')
        # Claim once even when certificate/pin/peer subsequently fails.
        self._caps_loan = (loan[0], loan[1], loan[2])
        if getattr(self, '_caps_claimed', None) is loan[0]:
            raise Invalid('target_caps_spent')
        self._caps_claimed = loan[0]
        self._caps_sequence += 1
        identity = self._caps_namespace + self._caps_sequence
        if identity >= 2**64:
            raise Invalid('target_caps_exhausted')
        # UUIDv7 command identity for the ORIGINAL caps OPEN envelope.
        value = ((int(time.time()*1000) & ((1<<48)-1)) << 80) | (7 << 76)
        value |= secrets.randbits(12) << 64 | (2 << 62) | secrets.randbits(62)
        opened = json.dumps(dict(action='caps.request', epoch=identity,
            command_id=str(uuid.UUID(int=value)), script_id=self.name.decode('ascii'),
            wake_source='local'), separators=(',', ':')).encode()
        return identity, identity, opened

    def load(self, *, gate=None):
        self._available()
        if gate is not None and not callable(gate):
            raise Invalid("owner_read_gate")
        @Gate
        def check(_):
            try:
                return 0 if gate() is True else -1
            except BaseException:
                return -1
        out, revision = C.create_string_buffer(CAP + 1), C.c_void_p()
        self.busy = True
        try:
            root = getattr(self, "_script_root", None)
            if gate is not None and root:
                rc = self.lib.ctl_owner_load_guarded_rooted(self.dir, self.parent, self.entry, self.name,
                                                           C.byref(revision), root, check, None, out)
            elif gate is not None:
                rc = self.lib.ctl_owner_load_guarded_at(self.dir, self.parent, self.entry, self.name,
                                                       C.byref(revision), check, None, out)
            elif root:
                rc = self.lib.ctl_owner_load_rooted(self.dir, self.parent, self.entry, self.name,
                                                   C.byref(revision), root, out)
            else:
                rc = self.lib.ctl_owner_load_at(self.dir, self.parent, self.entry, self.name,
                                               C.byref(revision), out)
        finally:
            self.busy = False
        if rc:
            reason = {-2: "script_or_dependency_changed", -4: "owner_gate_refused"} if gate is not None else {}
            raise Invalid(reason.get(rc, "owner_load_refused"))
        self.lib.ctl_owner_release(self.revision)
        self.revision = revision
        return json.loads(out.value)

    def acquire_catalog(self):
        """Only the synchronous audit can borrow the CURRENT native lock."""
        if not self.busy or self._scope is None:
            raise Invalid("catalog_scope_unavailable")
        return NativeCatalog(self.lib, self._scope)

    def write(self, request, audit, *, gate=None, declarations=None, compare_loaded=False):
        result = self.write_observed(request, audit, gate=gate, declarations=declarations,
                                     compare_loaded=compare_loaded)
        rc = result["rc"]
        if rc:
            raise Invalid({1: "durability_uncertain", -2: "script_or_dependency_changed",
                           -3: "owner_audit_refused", -4: "owner_gate_refused"}.get(rc, "owner_write_refused"))
        return result["public"]

    def write_observed(self, request, audit, *, gate=None, declarations=None, compare_loaded=False):
        """Private native return observation, not an HTTP receipt/run grant.

        rc=1 has already renamed but did not sync the directory. The native
        output is deliberately untouched then; never parse it, reload here,
        retry, or substitute the audited candidate for a completed write.
        Keep the existing write() exception ABI for older consumers.
        compare_loaded=True selects the strict form entry: the entire private
        loaded record must still match, including presence. Never downgrade to
        the legacy merge entry if the supplied library lacks this capability.
        """
        self._available()
        if (not isinstance(request, dict) or set(request) != {"action", "body"}
                or request["action"] not in ("ctl-save", "ctl-restore") or not callable(audit)
                or (gate is not None and not callable(gate))
                or (declarations is not None and not callable(declarations))
                or type(compare_loaded) is not bool):
            raise Invalid("owner_request")
        raw = json.dumps(request["body"], ensure_ascii=False, allow_nan=False).encode()
        if len(raw) > CAP:
            raise Invalid("owner_request_capacity")
        apply = self.lib.ctl_owner_apply_anchored
        if compare_loaded:
            try:
                apply = self.lib.ctl_owner_apply_loaded_anchored
            except AttributeError:
                raise Invalid("owner_compare_unavailable") from None
            apply.argtypes = self.lib.ctl_owner_apply_anchored.argtypes

        @ScopedAudit
        def review(candidate, scope, _):
            try:
                # Only an explicit owner decision may authorize this candidate.
                # Exceptions and truthy non-booleans fail closed, without
                # forwarding private exception text or a raw candidate to logs.
                self._scope = C.c_void_p(scope)
                return 0 if audit(json.loads(candidate)) is True else -1
            except BaseException:
                return -1
            finally:
                self._scope = None

        @Gate
        def check(_):
            try:
                return 0 if gate() is True else -1
            except BaseException:
                return -1

        @Declarations
        def check_declarations(candidate, _):
            try:
                # Borrowed native config exists ONLY during this synchronous
                # call under the original lock. Never retain this pointer.
                return 0 if declarations(C.c_void_p(candidate)) is True else -1
            except BaseException:
                return -1

        out = C.create_string_buffer(CAP + 1)
        self.busy = True
        try:
            rc = apply(self.dir, self.parent, self.entry,
                                                self.name, self.revision,
                                                raw, len(raw), request["action"] == "ctl-restore",
                                                review, None, check if gate is not None else Gate(), None,
                                                check_declarations if declarations is not None else Declarations(),
                                                None, out)
        finally:
            self.busy = False
        return {"fixture_only": True, "rc": rc,
                "public": json.loads(out.value) if rc == 0 else None}


class NativeCatalog:
    """Private request lease; native code reuses the original safe readers.

    The duplicated original lock survives native return until release. Callers
    must release on all paths; there is no daemon, retry or persistent cache.
    Full script/record bytes never cross this interface, only public views.
    """
    def __init__(self, library, borrowed_scope):
        self.lib, self.handle = library, C.c_void_p()
        self.lib.ctl_catalog_acquire.argtypes = [C.c_void_p]
        self.lib.ctl_catalog_acquire.restype = C.c_void_p
        self.lib.ctl_catalog_release.argtypes = [C.c_void_p]
        self.lib.ctl_catalog_release.restype = None
        self.lib.ctl_catalog_current.argtypes = [C.c_void_p]
        self.lib.ctl_catalog_count.argtypes = [C.c_void_p]
        self.lib.ctl_catalog_count.restype = C.c_size_t
        self.lib.ctl_catalog_name.argtypes = [C.c_void_p, C.c_size_t]
        self.lib.ctl_catalog_name.restype = C.c_char_p
        self.lib.ctl_catalog_public.argtypes = [C.c_void_p, C.c_size_t, C.c_void_p]
        self.handle = C.c_void_p(self.lib.ctl_catalog_acquire(borrowed_scope))
        if not self.handle:
            raise Invalid("catalog_unavailable")

    def current(self):
        return bool(self.handle) and self.lib.ctl_catalog_current(self.handle) == 0

    def public_views(self):
        if not self.current():
            raise Invalid("catalog_changed")
        result = []
        for index in range(self.lib.ctl_catalog_count(self.handle)):
            name = self.lib.ctl_catalog_name(self.handle, index)
            if name is None:  # target is always supplied by the actual candidate
                continue
            out = C.create_string_buffer(CAP + 1)
            if self.lib.ctl_catalog_public(self.handle, index, out):
                raise Invalid("catalog_view_refused")
            result.append((name.decode("ascii"), json.loads(out.value)))
        return result

    def release(self):
        self.lib.ctl_catalog_release(self.handle)
        self.handle = C.c_void_p()
