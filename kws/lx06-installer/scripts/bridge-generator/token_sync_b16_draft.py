"""A22 host-only caps_request adapter to the ORIGINAL B16 native profile.

Sole serial worker owner injects admit_saved(immutable complete projection) and
claim_identity() -> (fresh run, fresh epoch, complete caps OPEN bytes). Admission
must come from the retained source/whitelist owner; this adapter cannot attest
the phone's whitelist or rotation. No production route, session, TLS provider,
caps parser, retry, thread or background task is introduced.
"""
import ctypes as C
import fcntl
import os
import stat
import time
from types import MappingProxyType

from token_sync_draft import Profile
from settings_draft import Invalid


class B16CapsProfile:
    def __init__(self,library,*,fixture_only=False,admit_saved,claim_identity):
        if fixture_only is not True or not callable(admit_saved) or not callable(claim_identity):
            raise Invalid('token_profile_owner')
        self.lib=C.CDLL(str(library))
        self.lib.ts_b16_new.restype=C.c_void_p
        self.lib.ts_b16_free.argtypes=[C.c_void_p]
        self.lib.ts_b16_dial.argtypes=[C.c_void_p,C.POINTER(Profile),C.c_char_p,C.c_uint64,C.c_uint64,C.c_void_p,C.c_size_t]
        self.lib.ts_b16_pump.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64]
        self.lib.ts_b16_close.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64]
        self.lib.ts_b16_error.argtypes=[C.c_void_p];self.lib.ts_b16_error.restype=C.c_char_p
        self._handle=self.lib.ts_b16_new()
        if not self._handle:raise Invalid('token_profile_unavailable')
        self._admit,self._claim=admit_saved,claim_identity
        self._busy=False;self._last=(0,0)

    @staticmethod
    def _trust_snapshot(path):
        # A single bounded trust snapshot remains sealed until close, including
        # all pumps. Replacing/changing the pathname cannot alter this run's CA.
        # No certificate/key content is saved in the repository or feedback.
        source=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
        target=None
        try:
            before=os.fstat(source)
            def fingerprint(s):
                return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
            if (not os.path.isabs(path) or not stat.S_ISREG(before.st_mode) or
                    before.st_uid!=os.getuid() or before.st_mode&0o022 or before.st_nlink!=1 or
                    not 0<before.st_size<=65536):raise Invalid('token_trust_source')
            raw=os.read(source,65537)
            if (len(raw)!=before.st_size or fingerprint(os.fstat(source))!=fingerprint(before) or
                    fingerprint(os.stat(path,follow_symlinks=False))!=fingerprint(before)):
                raise Invalid('token_trust_changed')
            target=os.memfd_create('lx06-caps-ca',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
            if os.write(target,raw)!=len(raw):raise Invalid('token_trust_snapshot')
            fcntl.fcntl(target,fcntl.F_ADD_SEALS,fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL)
            return target
        except BaseException:
            if target is not None:os.close(target)
            raise
        finally:os.close(source)

    def caps_request(self,saved,request_id,current):
        if not self._handle or self._busy or not callable(current):raise Invalid('token_profile_busy')
        config=Profile.from_buffer_copy(saved)
        self._busy=True;trust=None;identity=None
        def event(status,**extra):return dict(request_id=request_id,status=status,**extra)
        def live():
            if current() is not True:raise Invalid('token_profile_cancelled')
        try:
            live()
            # Bytes are detached from the store's loan; callbacks cannot change
            # the actual dial projection or retain a mutable credential buffer.
            projection=MappingProxyType({n:getattr(config,n) for n,_ in config._fields_})
            if self._admit(projection) is not True:raise Invalid('token_profile_source')
            del projection
            run,epoch,opened=self._claim()
            if (type(run) is not int or type(epoch) is not int or
                not self._last[0]<run<2**64 or not self._last[1]<epoch<2**64 or
                type(opened) is not bytes or not 0<len(opened)<=8192):raise Invalid('token_profile_identity')
            self._last=(run,epoch);identity=(run,epoch)  # failures consume identity too
            trust=self._trust_snapshot(config.ca_file)
            live()
            rc=self.lib.ts_b16_dial(self._handle,C.byref(config),('/proc/self/fd/'+str(trust)).encode(),run,epoch,opened,len(opened))
            # Authenticated/submitted is pending, never caps_ready. Only the
            # original discovery's validated current CAPS event completes it.
            end=time.monotonic()+6
            while rc>=0:
                live()
                rc=self.lib.ts_b16_pump(self._handle,run,epoch)
                if rc==1:  # BR_DISC_CAPS; C adapter verifies current ready state
                    live();return event('caps_ready')
                if rc<0:break
                if time.monotonic()>=end:return event('failed')
                time.sleep(.002)
            error=self.lib.ts_b16_error(self._handle)
            return event('failed',**({'code':4001,'error':'token_invalid'} if rc==-2 and error==b'token_invalid' else {}))
        finally:
            if identity:self.lib.ts_b16_close(self._handle,*identity)
            if trust is not None:os.close(trust)
            C.memset(C.byref(config),0,C.sizeof(config));self._busy=False

    def dispose(self):
        if self._busy:raise Invalid('token_profile_busy')
        if self._handle:self.lib.ts_b16_free(self._handle);self._handle=None
