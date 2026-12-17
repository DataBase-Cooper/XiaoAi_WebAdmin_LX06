import os,hashlib,json,pathlib,shutil,subprocess,tempfile
u=pathlib.Path('/mnt/c/Users/developer')
w=u/'workspaces'
t=w/'lx06-speaker-state-parent/t283-A08-runtime-schema/kws/lx06-installer'
guard_inputs=u/'lx06-wake-samples/xiaozhi-false-wake-20261212'
out=pathlib.Path.cwd()/os.environ.get('LX06_MODEL_STAGE','build/model-market')
out.mkdir(exist_ok=True,parents=True)
from export_pair import export
manifest=w/'lx06-rc66-nihao-checkpoint/LX06_XiaoAI_WebAdmin/restore/V20261202.1-rc66/manifest.json'
recipe=w/'lx06-rc105-publish/LX06_XiaoAI_WebAdmin/kws/lx06-installer/scripts/archived-release-recipes/rc110/build_rc110_arm_binaries.py'
src=recipe.read_text()
start=src.index('    oww_defines = ')
stop=src.index('        # 3B.')
body=src[start:stop]
body=body.replace('out_det = STAGE / "openwakeword-detect-rc110.arm"', 'out_det = STAGE / "openwakeword-detect"')
needle='        assert "OWW_JOINT_HIDDEN=96"'
pos=body.index(needle)
body=body[:pos]+'''        for destination in (stage_core, stage_core / "openwakeword"):
            shutil.copy2(guard_inputs / "nihao-aligned-examples.inc", destination)
        for file in ['openwakeword-detect.c','openwakeword-paired.inc','openwakeword-history.inc']:
            shutil.copy2(recipe.parents[3]/'hooks/wakeword'/file,stage_core/file)
        shutil.copy2(recipe.parents[3]/'hooks/xiaoai/wake-log.h',stage_core.parent/'xiaoai/wake-log.h')
        inc=stage_core/'openwakeword-paired.inc'
        content=inc.read_text()
        content=content.replace('static int oww_memory_available', (guard_inputs/'negative.inc').read_text()+'\\nstatic int oww_memory_available')
        content=content.replace('if (joint<OWW_MODELS || joint_dispatched)', 'if(joint<OWW_MODELS && !joint_dispatched && similar_negative(aligned_history,aligned_count)) continue;\\n        if (joint<OWW_MODELS || joint_dispatched)')
        content=content.replace('if (ages && !oww_alignment_accept(aligned_history,aligned_count,','if (similar_negative(aligned_history,aligned_count)) continue;\\n        if (ages && !oww_alignment_accept(aligned_history,aligned_count,')
        assert content.count('similar_negative')==3
        inc.write_text(content)
        for name in ['routes.h','openwakeword.h','model-store.h','openwakeword.c']:
            shutil.copy2(recipe.parents[3]/'hooks/wakeword/openwakeword'/name,stage_core/'openwakeword'/name)
        export(stage_core,STAGE,recipe.parents[3]/'build/rc138-release/root.squashfs')
        oww_defines.append('LX06_DATA_MODELS')
'''+body[pos:]
body=body.replace('"-l:libc.so.6"','"-L"+str(root/"usr/lib"),"-l:libcrypto.so.1.0.0","-l:libc.so.6"')
stage={'export':export,'pathlib':pathlib,'shutil':shutil,'subprocess':subprocess,'tempfile':tempfile,'json':json,
're':__import__('re'),'recipe':recipe,'guard_inputs':guard_inputs,'T283':t,'STAGE':out,'BEST_V51':t/'build/rc110-wake-v5-1-dual/best_v5_1_dual_checkpoint','manifest':manifest,
'sha256':lambda p:hashlib.sha256(p.read_bytes()).hexdigest()}
exec('def build():\n'+body,stage)
stage['build']()
