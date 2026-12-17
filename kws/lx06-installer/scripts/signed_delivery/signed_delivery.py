"""Offline TEST_ONLY Ed25519 delivery candidate; never installs or loads private-key files.
The signer accepts a caller-owned in-memory Ed25519 key. Trust is supplied by the
verifier, never by the manifest. Official HDR1 extraction is a separate boundary.
"""
from pathlib import Path
import hashlib
import json
import re
import os
import stat
import struct
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from hdr1_fixture_reference import _inspect_bytes

DOMAIN = b'LX06-CUSTOM-HDR1-DELIVERY-MANIFEST-v1\x00'
SCHEMA = 'lx06-custom-hdr1-delivery-v1'
SCOPE = 'TEST_ONLY_OFFLINE_CANDIDATE'

class Rejected(ValueError):
    pass

def names(version):
    if not isinstance(version, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,62}', version):
        raise Rejected('invalid version token')
    stem = 'LX06-'+version+'.signing-v1'
    return stem+'.manifest.json', stem+'.ed25519.sig', '在线升级包/LX06-'+version+'.TEST_ONLY.hdr1'

def canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode('utf-8')

def make_manifest(package, version, key_id):
    data = read_regular(package, MAX_PACKAGE)
    inspect_hdr1(data, version)
    raw = canonical(dict(schema=SCHEMA, algorithm='Ed25519', key_id=key_id, scope=SCOPE,
                          model='LX06', version=version, package=dict(path=names(version)[2],
                          format='HDR1', bytes=len(data), sha256=hashlib.sha256(data).hexdigest())))
    parse_manifest(raw)
    return raw

MAX_PACKAGE = 192*1024*1024+4096  # host resource ceiling, NOT flash capacity
MAX_MANIFEST = 4096

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result: raise Rejected('duplicate JSON field')
        result[key] = value
    return result

def parse_manifest(raw):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_MANIFEST:
        raise Rejected('manifest size/type')
    try:
        obj = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object,
                         parse_constant=lambda _: (_ for _ in ()).throw(Rejected('nonfinite JSON')))
        if not isinstance(obj, dict) or set(obj) != {'schema','algorithm','key_id','scope','model','version','package'}:
            raise Rejected('manifest fields')
        if (obj['schema'], obj['algorithm'], obj['scope'], obj['model']) != (SCHEMA, 'Ed25519', SCOPE, 'LX06'):
            raise Rejected('schema/algorithm/scope/model')
        pn = names(obj['version'])[2]
        if not isinstance(obj['key_id'], str) or not re.fullmatch(r'TEST_ONLY-[A-Za-z0-9._-]{1,80}', obj['key_id']):
            raise Rejected('TEST_ONLY key id required')
        pkg = obj['package']
        if not isinstance(pkg, dict) or set(pkg) != {'path','format','bytes','sha256'}:
            raise Rejected('package fields')
        if pkg['path'] != pn or pkg['format'] != 'HDR1': raise Rejected('fixed package path/format')
        if type(pkg['bytes']) is not int or not 72 <= pkg['bytes'] <= MAX_PACKAGE: raise Rejected('package length')
        if not isinstance(pkg['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', pkg['sha256']):
            raise Rejected('package digest')
        if canonical(obj) != raw: raise Rejected('noncanonical manifest')
        return obj
    except (ValueError, TypeError, RecursionError, UnicodeError) as exc:
        raise Rejected('invalid manifest: '+str(exc)) from exc

def checked_path(path):
    path = Path(path).absolute()
    for node in (path, *path.parents):
        st = node.lstat()
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400:
            raise Rejected('link/reparse point forbidden')
    return path

def read_regular(path, maximum):
    try:
        path = checked_path(path)
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > maximum:
            raise Rejected('regular single-link bounded file required')
        flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
        with os.fdopen(os.open(path, flags), 'rb') as stream:
            opened = os.fstat(stream.fileno())
            data = stream.read(maximum+1)
            after = os.fstat(stream.fileno())
        identity = lambda s: (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
        if identity(before) != identity(opened) or identity(opened) != identity(after) or len(data) != before.st_size:
            raise Rejected('input changed while reading')
        if len(data) > maximum: raise Rejected('resource limit')
        return data
    except OSError as exc:
        raise Rejected('input unavailable or unsafe') from exc

def inspect_hdr1(data, expected_version):
    # Reuse the byte-identical previously tested HDR1 structural subset parser.
    try:
        info = _inspect_bytes(data)
        versions = []
        for offset in struct.unpack_from('<10I', data, 16):
            if not offset: continue
            fields = struct.unpack_from('<HHIIHH32s', data, offset)
            if fields[-1].split(b'\0')[0] == b'mico_version':
                payload = data[offset+48:offset+48+fields[3]]
                if len(payload) > 4096: raise Rejected('mico_version resource limit')
                versions.append(payload.decode('ascii'))
        if len(versions) != 1: raise Rejected('exactly one mico_version required')
        # Deliberately narrow static subset, never execute/source UCI or shell.
        observed = {}
        for line in versions[0].splitlines():
            if re.match(r'\s*option\s+(ROM|HARDWARE)\b', line):
                match = re.fullmatch(r"\s*option\s+(ROM|HARDWARE)\s+'([A-Za-z0-9._-]+)'\s*", line)
                if not match or match[1] in observed: raise Rejected('ambiguous inner identity')
                observed[match[1]] = match[2]
        if observed != {'ROM':expected_version, 'HARDWARE':'LX06'}:
            raise Rejected('inner HDR1 model/version mismatch')
        return info
    except (ValueError, UnicodeError, struct.error) as exc:
        raise Rejected('HDR1 rejected: '+str(exc)) from exc

def load_trust(path, pinned_sha256, layout):
    # The pin is an independent caller input, not read from delivery metadata.
    try:
        path = checked_path(path)
        if path.resolve().is_relative_to(Path(layout).resolve()):
            raise Rejected('bundled trust cannot authorize itself')
        if not isinstance(pinned_sha256, str) or not re.fullmatch('[0-9a-f]{64}', pinned_sha256):
            raise Rejected('explicit external trust pin required')
        raw = read_regular(path, MAX_MANIFEST)
        if hashlib.sha256(raw).hexdigest() != pinned_sha256: raise Rejected('external trust pin mismatch')
        obj = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object)
        if not isinstance(obj, dict) or set(obj) != {'schema','keys'} or obj['schema'] != 'lx06-test-only-trust-v1':
            raise Rejected('trust schema')
        keys = obj['keys']
        if not isinstance(keys, dict) or not 1 <= len(keys) <= 16: raise Rejected('trust key count')
        result = {}
        for key_id, value in keys.items():
            if not re.fullmatch(r'TEST_ONLY-[A-Za-z0-9._-]{1,80}', key_id) or not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
                raise Rejected('trust key syntax')
            result[key_id] = bytes.fromhex(value)
        if canonical(obj) != raw: raise Rejected('noncanonical trust store')
        return result
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        raise Rejected('external trust rejected: '+str(exc)) from exc

def sign_manifest(raw, private_key):
    parse_manifest(raw)
    return private_key.sign(DOMAIN+raw)

def verify_layout(layout, trusted_keys, *, expected_model, expected_version):
    layout = Path(layout)
    mn, sn, pn = names(expected_version)
    if expected_model != 'LX06': raise Rejected('expected model mismatch')
    try:
        raw = read_regular(layout/mn, MAX_MANIFEST)
        manifest = parse_manifest(raw)
        if manifest['model'] != expected_model or manifest['version'] != expected_version:
            raise Rejected('expected identity mismatch')
        if not isinstance(trusted_keys, dict): raise Rejected('explicit trusted public-key map required')
        pub = trusted_keys[manifest['key_id']]
        if not isinstance(pub, bytes) or len(pub) != 32: raise Rejected('trusted public key length/type')
        signature = read_regular(layout/sn, 64)
        if len(signature) != 64: raise Rejected('detached signature length')
        Ed25519PublicKey.from_public_bytes(pub).verify(signature, DOMAIN+raw)
        data = read_regular(layout/pn, manifest['package']['bytes'])
        if len(data) != manifest['package']['bytes'] or hashlib.sha256(data).hexdigest() != manifest['package']['sha256']:
            raise Rejected('package identity mismatch')
        inspect_hdr1(data, expected_version)
    except (OSError, KeyError, ValueError, TypeError, InvalidSignature) as exc:
        raise Rejected('delivery rejected: '+str(exc)) from exc
    return dict(scope=SCOPE, custom_signature_verified=True, vendor_signature_verified=False,
                install_ready=False, package_sha256=manifest['package']['sha256'],
                package_bytes=len(data), model=manifest['model'], version=manifest['version'])

LAB_ROOT = Path(__file__).resolve().parent

def materialize(layout, package, manifest, signature, trusted_keys, expected_version):
    """Add only three authenticated artifacts under this scratch, never package an EXE.
    Existing unrelated files are not enumerated/read/copied. Static local workspace
    only; this is not a concurrent hostile-filesystem transaction or release builder.
    """
    import tempfile
    layout = Path(layout).absolute()
    if not layout.resolve().is_relative_to(LAB_ROOT) or layout.resolve() == LAB_ROOT:
        raise Rejected('layout writes restricted to candidate scratch children')
    try:
        checked_path(layout if layout.exists() else layout.parent)
        mn, sn, pn = names(expected_version)
        for name in (mn, sn, pn):
            if os.path.lexists(layout/name): raise Rejected('preserve existing delivery artifacts')
        folder = layout/'在线升级包'
        if folder.exists(): checked_path(folder)
        data = read_regular(package, MAX_PACKAGE)
        with tempfile.TemporaryDirectory(prefix='TEST_ONLY-stage-', dir=LAB_ROOT) as temporary:
            staging = Path(temporary); (staging/'在线升级包').mkdir()
            for name, content in ((pn,data),(mn,manifest),(sn,signature)):
                (staging/name).write_bytes(content)
            verify_layout(staging, trusted_keys, expected_model='LX06', expected_version=expected_version)
            layout.mkdir(exist_ok=True)
            folder.mkdir(exist_ok=True)
            # Signature last; any interrupted partial addition fails verification.
            for name, content in ((pn,data),(mn,manifest),(sn,signature)):
                with (layout/name).open('xb') as stream:
                    stream.write(content); stream.flush(); os.fsync(stream.fileno())
        return verify_layout(layout, trusted_keys, expected_model='LX06', expected_version=expected_version)
    except (OSError, ValueError, TypeError) as exc:
        raise Rejected('layout construction rejected: '+str(exc)) from exc

def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['verify'])
    parser.add_argument('--layout', type=Path, required=True)
    parser.add_argument('--trust', type=Path, required=True, help='independent external public-key set, never bundle trust')
    parser.add_argument('--trust-sha256', required=True, help='independently pinned trust-set SHA256')
    parser.add_argument('--model', required=True)
    parser.add_argument('--version', required=True)
    args = parser.parse_args(argv)
    try:
        trust = load_trust(args.trust, args.trust_sha256, args.layout)
        result = verify_layout(args.layout, trust, expected_model=args.model, expected_version=args.version)
    except Rejected as exc:
        print(json.dumps(dict(scope=SCOPE, custom_signature_verified=False, vendor_signature_verified=False,
                              install_ready=False, error=str(exc)), ensure_ascii=True))
        return 1
    print(json.dumps(result, ensure_ascii=True))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
