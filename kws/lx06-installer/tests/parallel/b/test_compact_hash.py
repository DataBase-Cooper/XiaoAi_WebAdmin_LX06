"""Actual retained-FD ec_hash: native, sanitized and pinned OEM/QEMU consumers.

The vendor algorithm is unchanged. Hash allocation probes cover direct C calls;
the separately preserved EVP comparison uses CRYPTO_set_mem_functions to include
OpenSSL 3's dynamic library/provider allocations. No speaker or script runs.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer'
DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'


class CompactHash(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='lx06-compact-hash-',dir='/var/tmp')
        cls.addClassCleanup(cls.temp.cleanup);cls.work=Path(cls.temp.name)
        cls.evidence=Path(os.environ.get('LX06_HASH_EVIDENCE',cls.work/'evidence'));cls.evidence.mkdir(parents=True,exist_ok=True)
        cls.binaries=[];cls.units=[];cls.builds=[]
        cls.sources=[Path(__file__).parent/'shared'/getattr(cls,'fixture','compact_hash_fixture.c'),DRAFT/'schedule-hash.c',
                     VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c']
        for mode,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            objects=cls.compile(mode,'gcc',extra)
            binary=cls.work/mode
            cls.run_build(mode+'-link',['gcc',*extra,*map(str,objects),*cls.wraps(),'-Wl,--gc-sections','-o',str(binary)])
            shutil.copyfile(binary,cls.evidence/mode);cls.binaries.append((mode,[str(binary)]))
            symbols=subprocess.check_output(['nm','-u',str(binary)],text=True)
            (cls.evidence/(mode+'-undefined-symbols.txt')).write_text(symbols)
            if any(x in symbols for x in ('EVP_','SHA256_','OPENSSL_','CRYPTO_')):raise AssertionError('hash still depends on OpenSSL')
        cls.build_oem()
        (cls.evidence/'translation-units.json').write_text(json.dumps(cls.units,indent=2)+'\n')
        (cls.evidence/'builds.json').write_text(json.dumps(cls.builds,indent=2)+'\n')

    @staticmethod
    def wraps():
        return ['-Wl,--wrap=malloc,--wrap=calloc,--wrap=realloc,--wrap=free,--wrap=pread',
                '-Wl,--wrap=sha256_init,--wrap=sha256_process,--wrap=sha256_done']

    @classmethod
    def run_build(cls,label,command):
        run=subprocess.run(command,capture_output=True,text=True,cwd=cls.work,timeout=120)
        (cls.evidence/(label+'.log')).write_text(run.stdout+run.stderr)
        entry={'label':label,'command':command,'exit_code':run.returncode}
        cls.builds.append(entry)
        (cls.evidence/'build-progress.json').write_text(json.dumps(cls.builds,indent=2)+'\n')
        if run.returncode:raise AssertionError(run.stderr)
        output=Path(command[command.index('-o')+1]);entry['sha256']=hashlib.sha256(output.read_bytes()).hexdigest()

    @classmethod
    def compile(cls,mode,cc,extra):
        objects=[]
        for i,source in enumerate(cls.sources):
            obj=cls.work/(mode+'-'+str(i)+'.o');dep=obj.with_suffix('.d')
            flags=['-std=c11','-Wall','-Wextra','-Werror','-fstack-usage','-ffunction-sections','-fdata-sections',
                '-DARGTYPE=4','-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers'),'-I'+str(DRAFT)]
            if i==0:
                # Unchanged full EO fixture flags, with no deprecated-warning exemption.
                flags+=['-Wno-unused-function','-Wno-misleading-indentation','-DLX06_EXTENSION_OBJECTS_FIXTURE',
                    '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-I'+str(INSTALLER/'hooks/webd')]
            cmd=[cc,*flags,*extra,'-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
            label=mode+'-tu-'+str(i);cls.run_build(label,cmd);objects.append(obj)
            entries=[]
            for name in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                p=Path(name).resolve();data=p.read_bytes();digest=hashlib.sha256(data).hexdigest()
                saved=cls.evidence/'inputs'/digest;saved.parent.mkdir(exist_ok=True)
                if not saved.exists():saved.write_bytes(data)
                entries.append({'path':str(p),'sha256':digest,'bytes':len(data)})
            cls.units.append({'source':str(source),'command':cmd,'exit_code':0,'dependencies':entries})
            for p in (obj,dep,obj.with_suffix('.su')):
                if p.exists():shutil.copyfile(p,cls.evidence/p.name)
        return objects

    @classmethod
    def build_oem(cls):
        selected=os.environ.get('LX06_HASH_OEM_SYSROOT')
        if not selected:raise AssertionError('explicit accepted OEM sysroot is required')
        sysroot=Path(selected).resolve();cc='arm-linux-gnueabihf-gcc'
        flags=['-O2','-fPIE','-DEC_HASH_OEM','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-nostdinc',
            '-isystem',str(sysroot.parent/'include'),'-isystem',str(sysroot.parent/'gcc-include')]
        objects=cls.compile('oem',cc,flags)
        for name in ('shim225.c','stat225_shim.c'):
            obj=cls.work/('oem-'+name+'.o');dep=obj.with_suffix('.d');source=INSTALLER/'hooks/robust'/name
            cmd=[cc,'-std=c11','-Wall','-Wextra','-Werror',*flags,'-D_POSIX_C_SOURCE=200809L',
                 '-ffunction-sections','-fdata-sections','-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
            cls.run_build('oem-'+name,cmd);objects.append(obj)
            entries=[]
            for n in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                p=Path(n).resolve();data=p.read_bytes();digest=hashlib.sha256(data).hexdigest();dest=cls.evidence/'inputs'/digest
                if not dest.exists():dest.write_bytes(data)
                entries.append({'path':str(p),'sha256':digest,'bytes':len(data)})
            cls.units.append({'source':str(source),'command':cmd,'exit_code':0,'dependencies':entries})
            shutil.copyfile(obj,cls.evidence/obj.name);shutil.copyfile(dep,cls.evidence/dep.name)
        crt=Path('/usr/arm-linux-gnueabihf/lib')
        gcc=Path(subprocess.check_output([cc,'-print-file-name=crtbeginS.o'],text=True).strip()).parent
        support=Path(subprocess.check_output([cc,'-print-libgcc-file-name'],text=True).strip())
        binary=cls.work/'oem';start=[crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o'];end=[gcc/'crtendS.o',crt/'crtn.o']
        libraries=[sysroot/'libc.so.6',sysroot/'libgcc_s.so.1']
        cmd=[cc,'-nostdlib','-pie','-Wl,-z,now,-z,relro,-z,defs','-Wl,--gc-sections',*cls.wraps(),
            '-Wl,--dynamic-linker=/lib/ld-linux-armhf.so.3','-Xlinker','-rpath-link','-Xlinker',str(sysroot),
            *map(str,start),*map(str,objects),*map(str,libraries),str(support),*map(str,end),'-o',str(binary)]
        cls.run_build('oem-link',cmd);shutil.copyfile(binary,cls.evidence/'oem')
        symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
        dynamic=subprocess.check_output(['arm-linux-gnueabihf-readelf','-d','-W',str(binary)],text=True)
        (cls.evidence/'oem-symbols.txt').write_text(symbols);(cls.evidence/'oem-dynamic.txt').write_text(dynamic)
        if re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols):raise AssertionError('post-2.25 import')
        if any(n in symbols+dynamic for n in ('EVP_','OPENSSL_','CRYPTO_','SHA256_','libcrypto')):raise AssertionError('OEM crypto ABI dependency')
        inputs=[]
        for p in [*start,*end,*libraries,support,sysroot/'ld-linux-armhf.so.3']:
            digest=hashlib.sha256(p.read_bytes()).hexdigest();dest=cls.evidence/'inputs'/digest
            if not dest.exists():dest.write_bytes(p.read_bytes())
            inputs.append({'path':str(p),'sha256':digest,'bytes':p.stat().st_size})
        (cls.evidence/'oem-link-inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')
        cls.binaries.append(('oem',['qemu-arm','-L',str(sysroot.parent),'-E','LD_LIBRARY_PATH='+str(sysroot),str(binary)]))

    def case(self,mode,index=0,size=None,fail_allocation=0):
        if size is None:size=1024*1024 if index==0 else 65536
        results=[]
        for kind,prefix in self.binaries:
            with self.subTest(build=kind,mode=mode,index=index),tempfile.TemporaryDirectory(prefix='ec-hash-',dir='/var/tmp') as tmp:
                source=Path(tmp)/('source.sh'+('.json' if index else ''))
                data=(bytes(range(251))*(size//251+1))[:size];source.write_bytes(data);source.chmod(0o600)
                command=[*prefix,str(source),str(index),str(mode),str(fail_allocation)]
                run=subprocess.run(command,capture_output=True,text=True,timeout=20,
                    env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                with (self.evidence/'consumers.jsonl').open('a') as f:
                    f.write(json.dumps({'test':self.id(),'build':kind,'command':command,'exit_code':run.returncode,
                        'input_sha256':hashlib.sha256(data).hexdigest(),'stdout':run.stdout,'stderr':run.stderr})+'\n')
                self.assertEqual(run.returncode,0,run.stderr);result=json.loads(run.stdout);results.append(result)
                for p in result['observations']:
                    self.assertEqual((p['malloc_calls'],p['crypto_calls'],p['peak'],result['remaining']),(0,0,0,0))
                    self.assertLessEqual(p['largest_read'],4096)
                    if p['ok']:self.assertEqual(p['digest'],hashlib.sha256(data).hexdigest())
        return results

    def test_exact_1mib_and_64k_retained_fd_first_and_steady_without_heap(self):
        for index in (0,2):
            for r in self.case(0,index):
                self.assertEqual(r['hash_ok'],1);self.assertEqual(len(r['observations']),2)
                self.assertEqual(r['work_bytes'],8192);self.assertLessEqual(r['hash_context_bytes'],256)

    def test_short_read_and_eintr_retry_same_fd_and_keep_offset(self):
        for mode in (1,2):
            for r in self.case(mode,2):self.assertEqual(r['hash_ok'],1)

    def test_eio_eof_same_size_write_and_named_replacement_refuse(self):
        for mode in (3,4,5,6):
            for r in self.case(mode,2):self.assertEqual(r['hash_ok'],0)

    def test_role_limits_refuse_before_read_or_allocation(self):
        for index,size in ((0,1024*1024+1),(2,65537)):
            for r in self.case(0,index,size):
                self.assertEqual(r['hash_ok'],0);self.assertEqual(r['observations'][0]['read_calls'],0)

    def test_vendor_error_returns_refuse_and_no_heap_dependency(self):
        for mode in (7,8,9):
            for r in self.case(mode,2):self.assertEqual(r['hash_ok'],0)
        for r in self.case(0,2,fail_allocation=1):self.assertEqual(r['hash_ok'],1)


if __name__=='__main__':unittest.main()
