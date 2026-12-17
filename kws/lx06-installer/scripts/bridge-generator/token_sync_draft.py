"""A22 isolated saved-record -> caps-only profile loan. No runtime authority.

Uses original native extension/settings writer and original authenticated HTTP
adapter. B supplies caps_request(profile, request_id, current); submitted OPEN
is pending until B has the current validated BR_DISC_CAPS event. Never dial
on read/adopt/review/reupload or on ambiguous/refused/lost save response.
"""
import ctypes as C
import json
import secrets

from recognition_target_http_service_draft import TargetRecognitionHttpService
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
Gate = C.CFUNCTYPE(C.c_int, C.c_void_p)


class Profile(C.Structure):
    _fields_ = [('host',C.c_char*129),('ca_file',C.c_char*2049),('token',C.c_char*129),
                ('spki',C.c_char*65),('port',C.c_uint),
                ('phone_allowlist',C.c_char*2049),('speaker_allowlist',C.c_char*2049)]


class NativeTokenSession:
    def __init__(self,library,scripts,settings,name,*,fields):
        self.lib=C.CDLL(str(library))
        self.lib.ts_open.argtypes=[C.c_int,C.c_int,C.c_char_p,C.POINTER(C.c_char_p)]
        self.lib.ts_open.restype=C.c_void_p
        self.lib.ts_close.argtypes=[C.c_void_p]
        self.lib.ts_save.argtypes=[C.c_void_p,C.c_char_p,Gate,C.c_void_p,C.POINTER(Profile),C.POINTER(C.c_int)]
        self.lib.ts_available.argtypes=[C.c_void_p]
        self.scripts,self.settings,self.name=scripts,settings,name.encode('ascii')
        if type(fields) is not tuple or len(fields)!=7:raise Invalid('token_source_field_projection')
        self.fields=(C.c_char_p*7)(*(f.encode('ascii') for f in fields))

    def snapshot(self):
        result=self.lib.ts_open(self.scripts,self.settings,self.name,self.fields)
        if not result:raise Invalid('token_source_unavailable')
        return result


class TokenSyncFormService:
    def __init__(self,session,profile,*,fixture_only=False,gate=None):
        if fixture_only is not True or not callable(gate) or not callable(getattr(profile,'caps_request',None)):
            raise Invalid('token_fixture_owner')
        self.session,self.profile,self.gate=session,profile,gate
        self._handle=None;self._revision=self._staged=self._approval=self._body=None
        self._busy=self._closed=False;self._initialized=False
        self._generation=0

    def _available(self):
        if self._busy or self._closed:raise Invalid('token_request_unavailable')
        if self.gate() is not True:
            self._generation+=1;self._approval=self._revision=self._staged=None
            if self._body is not None:self._body[:]=b'\0'*len(self._body)
            self._body=None;self._close_handle()
            raise Invalid('token_request_unavailable')

    def _close_handle(self):
        if self._handle:self.session.lib.ts_close(self._handle);self._handle=None

    def load(self):
        self._available()
        if self._initialized:raise Invalid('token_explicit_readback_required')
        result=self.readback();self.adopt_readback({'revision':result['view']['revision']})
        return result['view']

    def readback(self):
        self._available();self._generation+=1
        if self._body is not None:self._body[:]=b'\0'*len(self._body)
        self._revision=self._approval=self._body=self._staged=None
        self._close_handle();self._handle=self.session.snapshot()
        if self.gate() is not True:self._close_handle();raise Invalid('token_cancelled')
        self._staged=secrets.token_hex(32)
        return {'fixture_only':True,'runtime_authorized':False,
                'view':{'revision':self._staged,'saved':None,'sync':'not_requested'}}

    def adopt_readback(self,request):
        self._available()
        if type(request) is not dict or set(request)!={'revision'} or not self._staged or request['revision']!=self._staged:
            raise Invalid('token_readback_revision')
        self._revision=self._staged;self._staged=None;self._initialized=True
        return {'adopted':True,'runtime_authorized':False}

    def review(self,request):
        self._available()
        if (type(request) is not dict or set(request)!={'revision','values'} or not self._revision or
                request['revision']!=self._revision or type(request['values']) is not dict):
            raise Invalid('token_save_revision')
        # Wire transport decoding is original; native ext_request remains the
        # only settings validator. Keep actual secrets solely until one save.
        raw=json.dumps({'action':'save','values':request['values']},ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
        if len(raw)>8192 or b'\0' in raw:raise Invalid('token_request_capacity')
        if self._body is not None:self._body[:]=b'\0'*len(self._body)
        self._body=bytearray(raw);self._approval=secrets.token_hex(32)
        return {'approval':self._approval,'runtime_authorized':False,'sync':'not_requested'}

    def write_observed(self,request):
        self._available()
        if (type(request) is not dict or set(request)!={'approval'} or not self._approval or
                request['approval']!=self._approval):raise Invalid('token_save_approval')
        self._approval=self._revision=None;self._generation+=1
        generation=self._generation;self._busy=True
        config=Profile();ready=C.c_int();body=self._body;self._body=None
        @Gate
        def gate(_):
            try:return int(not self._closed and self._generation==generation and self.gate() is True)
            except BaseException:return 0
        try:
            rc=self.session.lib.ts_save(self._handle,bytes(body),gate,None,C.byref(config),C.byref(ready))
            result={'saved':'committed' if rc==0 else 'uncertain' if rc==1 else 'refused',
                    'sync':'not_requested','runtime_authorized':False}
            if rc==0 and ready.value==1 and gate(None)==1:
                # A supplies the entire SAME saved connection/whitelist tuple.
                # B must close old profile and choose fresh run+epoch. No other
                # operation is exposed here, and there is no retry/poll loop.
                request_id=secrets.token_hex(32)
                try:
                    event=self.profile.caps_request(config,request_id,lambda:gate(None)==1)
                    if gate(None)!=1 or type(event) is not dict or event.get('request_id')!=request_id:
                        result['sync']='unconfirmed'
                    elif event.get('code')==4001 or event.get('error')=='token_invalid':result['sync']='token_invalid'
                    elif event.get('status')=='caps_ready':result['sync']='caps_ready'
                    elif event.get('status')=='submitted':result['sync']='pending'
                    else:result['sync']='failed'
                except BaseException:result['sync']='unconfirmed'
            return result
        finally:
            if body is not None:body[:]=b'\0'*len(body)
            C.memset(C.byref(config),0,C.sizeof(config))
            self._close_handle();self._busy=False

    def dispose(self):
        if self._busy:raise Invalid('token_request_busy')
        self._closed=True;self._generation+=1;self._close_handle()
        if self._body is not None:self._body[:]=b'\0'*len(self._body)
        self._body=self._approval=self._revision=self._staged=None


class TokenSyncHttpService(TargetRecognitionHttpService):
    _form_service=TokenSyncFormService
