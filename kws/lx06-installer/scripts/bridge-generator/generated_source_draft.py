"""Saved original native declaration -> existing verified inert emitter.

The native owner retains the existing script/settings lock until generation
finishes. Python only copies the original native field/candidate projections.
"""
import ctypes as C
import hashlib
from generate_rev11_draft import Declaration, Invalid, _Field, _Candidate, render_declaration, NativeDeclarationOwner


class _SavedArtifactOwner(NativeDeclarationOwner):
    supports_extension = True
    verification_symbol = 'gs_native_verify'

    def __init__(self, source):
        self.lib = source.owner.lib
        function = getattr(self.lib,self.verification_symbol)
        function.argtypes = [C.c_void_p, *source.owner.verify.argtypes]
        function.restype = C.c_int
        # Per-source native binding; no shared owner mutation or global proof.
        self.verify = lambda *args: function(source.pointer, *args)


class _CompleteTemplateOwner(_SavedArtifactOwner):
    verification_symbol = 'gs_native_verify_template'

    def __init__(self,source):
        super().__init__(source)
        self.source=source

    def consume_artifact(self,declaration,artifact,*,app):
        # Every executable byte, unknown header/lifecycle marker and shebang
        # comes from the retained native source. No caller-supplied shell DSL.
        if artifact!=self.source._template_bytes():raise Invalid('template_source_mismatch')
        raw=artifact.encode('utf-8')
        result=self._consume(declaration,raw,app)
        result.update(status='native-checked-complete-source-template',
            artifact_utf8_bytes=len(raw),artifact_sha256=hashlib.sha256(raw).hexdigest(),
            declaration_sha256=hashlib.sha256(declaration.header().encode('utf-8')).hexdigest(),
            template_origin='retained-script',runtime_authorized=False,caps_status='unverified')
        return result


class NativeSavedDeclaration:
    def __init__(self, owner, *, script="demo.sh", app="demo", startup_lists=False):
        self.owner=owner
        lib=owner.lib
        lib.gs_native_open.argtypes=[];lib.gs_native_open.restype=C.c_void_p
        lib.gs_native_close.argtypes=[C.c_void_p]
        lib.gs_native_current.argtypes=[C.c_void_p];lib.gs_native_current.restype=C.c_int
        lib.gs_native_counts.argtypes=[C.c_void_p,C.POINTER(C.c_size_t),C.POINTER(C.c_size_t)]
        lib.gs_native_field.argtypes=[C.c_void_p,C.c_size_t,C.POINTER(_Field)]
        lib.gs_native_candidate.argtypes=[C.c_void_p,C.c_size_t,C.POINTER(_Candidate)]
        lib.gs_native_extension.argtypes=[C.c_void_p];lib.gs_native_extension.restype=C.c_char_p
        lib.gs_native_digest.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p]
        lib.gs_native_open_for.argtypes=[C.c_char_p,C.c_char_p];lib.gs_native_open_for.restype=C.c_void_p
        open_source=lib.gs_native_open_startup_for if startup_lists else lib.gs_native_open_for
        open_source.argtypes=[C.c_char_p,C.c_char_p];open_source.restype=C.c_void_p
        self.pointer=open_source(script.encode("utf-8"),app.encode("utf-8"))
        if not self.pointer:raise Invalid('saved_source_refused')
        self.artifact_owner=_SavedArtifactOwner(self)

    def close(self):
        if self.pointer:self.owner.lib.gs_native_close(self.pointer);self.pointer=None

    def __enter__(self):return self
    def __exit__(self,*args):self.close()

    def current(self):
        if not self.pointer or self.owner.lib.gs_native_current(self.pointer):raise Invalid('saved_source_changed')

    def declaration(self):
        self.current();lib=self.owner.lib;fields=C.c_size_t();candidates=C.c_size_t()
        if lib.gs_native_counts(self.pointer,C.byref(fields),C.byref(candidates)):raise Invalid('saved_source_projection')
        items=[];patterns=[]
        for i in range(fields.value):
            value=_Field()
            if lib.gs_native_field(self.pointer,i,C.byref(value)):raise Invalid('saved_source_projection')
            items.append((value.key.decode('utf-8'),value.value.decode('utf-8')))
        for i in range(candidates.value):
            value=_Candidate()
            if lib.gs_native_candidate(self.pointer,i,C.byref(value)):raise Invalid('saved_source_projection')
            patterns.append((value.scope,value.line,value.phrase.decode('utf-8'),None if value.ctl_row is None else value.ctl_row.decode('utf-8')))
        extension=lib.gs_native_extension(self.pointer)
        self.current()
        return Declaration(tuple(items),tuple(patterns),None if extension is None else extension.decode('utf-8').removesuffix('\n'))

    def digests(self):
        self.current();source=C.create_string_buffer(65);record=C.create_string_buffer(65)
        if self.owner.lib.gs_native_digest(self.pointer,source,record):raise Invalid('saved_source_changed')
        return {'source_sha256':source.value.decode('ascii'),'record_sha256':record.value.decode('ascii')}

    def render(self, *, app, report_only=False):
        declaration=self.declaration();before=self.digests()
        result=render_declaration(self.artifact_owner,declaration,app=app,report_only=report_only)
        self.current()
        if before!=self.digests():raise Invalid('saved_source_changed')
        if report_only:result.update(before)
        return result

    def _template_bytes(self):
        self.current();function=self.owner.lib.gs_native_template_bytes
        function.argtypes=[C.c_void_p,C.POINTER(C.c_void_p),C.POINTER(C.c_size_t)]
        function.restype=C.c_int
        raw=C.c_void_p();size=C.c_size_t()
        if function(self.pointer,C.byref(raw),C.byref(size)):raise Invalid('source_template_refused')
        value=C.string_at(raw,size.value).decode('utf-8')
        self.current();return value

    def render_template(self,*,app,report_only=False):
        """Export a complete original source template with original native checks.

        This preserves the original script entry and unknown lifecycle metadata.
        It does not register/install that entry or authorize its runtime caps.
        The existing inert render API and native verifier are unchanged.
        """
        declaration=self.declaration();before=self.digests();artifact=self._template_bytes()
        report=_CompleteTemplateOwner(self).consume_artifact(declaration,artifact,app=app)
        self.current()
        if before!=self.digests():raise Invalid('saved_source_changed')
        report.update(before)
        return report if report_only else artifact
