"""Real webd event-loop consumer of the synchronized-clock provider.

Linux host only; synthetic kernel discipline and wall clock, real monotonic
clock and local sockets. Does not start a daemon or grant schedule authority.
"""
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class WebdSystemClockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory(prefix='lx06-webd-clock-test-')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.work=Path(cls.temporary.name)
        cls.evidence=Path(os.environ.get('LX06_WEBD_CLOCK_EVIDENCE',cls.work/'evidence'))
        cls.evidence.mkdir(parents=True,exist_ok=True)
        vendor=ROOT/'hooks/unified/dropbear-2017.75'
        common=['gcc','-std=c11','-O1','-g','-MD','-ffunction-sections','-fdata-sections',
                '-Wl,--gc-sections','-Wl,--wrap=clock_gettime,--wrap=adjtimex,--wrap=select',
                '-DARGTYPE=4','-DOTA_VERIFY_LIBRARY',
                '-I'+str(ROOT/'hooks/robust'),'-I'+str(vendor),
                '-I'+str(vendor/'libtomcrypt/src/headers')]
        sources=[ROOT/'tests/webd_system_clock_harness.c',ROOT/'hooks/upgrade/ota-verify.c',
                 vendor/'libtomcrypt/src/hashes/sha2/sha256.c']
        cls.binaries=[]
        for name,flags in [('native',[]),('sanitized',['-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            binary=cls.work/name
            command=common+flags+[str(p) for p in sources]+['-o',str(binary)]
            result=subprocess.run(command,capture_output=True,text=True)
            (cls.evidence/(name+'-build.log')).write_text(result.stdout+result.stderr)
            (cls.evidence/(name+'-command.json')).write_text(json.dumps(command,indent=2)+'\n')
            if result.returncode:raise AssertionError(result.stderr)
            cls.binaries.append((name,binary))
        # Compile the production webd translation unit too: no fixture macro,
        # syscall wrap, or substitute clock source in the resulting object.
        command=['gcc','-std=c11','-O2','-MD','-I'+str(ROOT/'hooks/robust'),'-DLX06_WEBD_STANDALONE',
                 '-c',str(ROOT/'hooks/webd/webd.c'),'-o',str(cls.work/'webd.o')]
        result=subprocess.run(command,capture_output=True,text=True)
        (cls.evidence/'production-build.log').write_text(result.stdout+result.stderr)
        if result.returncode:raise AssertionError(result.stderr)
        nm=subprocess.run(['nm',str(cls.work/'webd.o')],capture_output=True,text=True,check=True).stdout
        (cls.evidence/'production-symbols.log').write_text(nm)
        if ' T lx06_system_clock_read\n' not in nm:raise AssertionError('clock implementation absent')
        if ' U adjtimex\n' not in nm or ' U clock_gettime\n' not in nm:raise AssertionError('real syscalls absent')
        if any(' U '+setter+'\n' in nm for setter in ('clock_settime','settimeofday','stime')):
            raise AssertionError('clock setter linked')
        (cls.evidence/'production-object.json').write_text(json.dumps({
            'command':command,'sha256':hashlib.sha256((cls.work/'webd.o').read_bytes()).hexdigest(),
            'runtime_authorized':False,'production_schedule_registration':False},indent=2)+'\n')
        # Link the actual standalone entry and full webd object. Never execute
        # this ELF: it would start the real daemon and use device paths.
        production=cls.work/'lx06webd-host'
        command=['gcc','-std=c11','-O2','-MD','-DARGTYPE=4','-DOTA_VERIFY_LIBRARY',
                 '-I'+str(vendor),'-I'+str(vendor/'libtomcrypt/src/headers'),
                 str(ROOT/'hooks/webd/webd_standalone.c'),str(cls.work/'webd.o'),
                 str(sources[1]),str(sources[2]),'-o',str(production)]
        result=subprocess.run(command,capture_output=True,text=True)
        (cls.evidence/'production-link.log').write_text(result.stdout+result.stderr)
        if result.returncode:raise AssertionError(result.stderr)
        symbols=subprocess.run(['nm',str(production)],capture_output=True,text=True,check=True).stdout
        (cls.evidence/'production-elf-symbols.log').write_text(symbols)
        if ' T lx06_system_clock_read\n' not in symbols:raise AssertionError('ELF omits provider')
        for setter in ('clock_settime','settimeofday','stime'):
            if any(' U '+setter+'@' in line for line in symbols.splitlines()):
                raise AssertionError('ELF contains a clock setter')
        shutil.copyfile(production,cls.evidence/'lx06webd-host')
        (cls.evidence/'production-elf.json').write_text(json.dumps({
            'command':command,'sha256':hashlib.sha256(production.read_bytes()).hexdigest(),
            'executed':False,'host_only':True,'runtime_authorized':False},indent=2)+'\n')
        # Exact compiler-observed input readback for both consumers and actual
        # production TU/link builds, including unchanged prerequisites.
        dependencies=[]
        for dep in sorted(cls.work.glob('*.d')):
            shutil.copyfile(dep,cls.evidence/dep.name)
            names=shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1])
            entries=[]
            for value in names:
                path=Path(value).resolve();data=path.read_bytes()
                digest=hashlib.sha256(data).hexdigest()
                frozen=cls.evidence/'inputs'/digest
                frozen.parent.mkdir(parents=True,exist_ok=True)
                if not frozen.exists():frozen.write_bytes(data)
                entries.append({'path':str(path),'sha256':digest,'bytes':len(data)})
            dependencies.append({'depfile':dep.name,'inputs':entries})
        if not dependencies:raise AssertionError('compiler dependency observations absent')
        (cls.evidence/'dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')

    def exercise(self,scenario):
        for name,binary in self.binaries:
            with self.subTest(build=name):
                result=subprocess.run([str(binary),scenario],capture_output=True,text=True,timeout=10,
                                      env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                (self.evidence/(name+'-'+scenario+'.log')).write_text(result.stdout+result.stderr)
                self.assertEqual(result.returncode,0,result.stderr)
                print(name,scenario,result.stdout.strip(),flush=True)

    def test_continuously_ready_http_keeps_clock_and_audio_progress(self):self.exercise('ready')
    def test_clock_and_select_errors_keep_original_loop_live(self):self.exercise('errors')
    def test_wall_discontinuity_in_loop_revokes_previous_trust(self):self.exercise('jump')
    def test_consumer_resamples_instead_of_borrowing_cached_trust(self):self.exercise('point-of-use')
    def test_process_restart_requires_fresh_two_sample_synchronization(self):self.exercise('restart')


if __name__=='__main__':unittest.main()
