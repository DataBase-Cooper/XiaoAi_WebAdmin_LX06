"""Review rc24 delivery; explicitly --build only after all byte-bound gates pass.

Default mode only reviews/prepares a plan. --build additionally compiles the
Windows installer and constructs one complete PRIVATE local package. Both modes
require finished scripts and frozen source identity; construction also requires
complete indexed images and exact-ROM real-device acceptance. Missing inputs
fail before EXE/release creation. There is no force/skip switch and no upload,
device, flash, DATA deletion, account request or door operation in either mode.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile

from prepare_rc24_scripts import (ROOT,VERSION,BASE_VERSION,BASE,NAMES,INHERITED,PRODUCT_PATHS,
    require,sha,read_json,write_json,relative_file,verify_file,verify_baseline,verify_stage,
    private_values,scan_public,check_shell,github_handoff,payload_identity,secret_hits,generic_secret)

FLAVORS=('official','official-ssh','official-hooked')
VERSION_PATHS={'usr/sbin/lx06webd','lx06-firmware-version','usr/lib/lx06/wake-stack.json'}
REQUIRED_DEVICE_CHECKS={
    'grok_complete_first_question','chatgpt_complete_first_question',
    'grok_single_interrupt_followup','chatgpt_single_interrupt_followup',
    'grok_mixed_interrupt_followup','chatgpt_mixed_interrupt_followup',
    'repeated_goodbye','official_takeover','xiaozhi_regression',
    'web88_ssh89_safety','no_stale_children','fluent_latency'}
PROVIDER_TEST3_SHA='32b7fe1f674553fb28c11841032aef0b79924a5981f232afc73e68e63973114e'
PROVIDER_UPLOADS=(
    '用户脚本/语音候选/Gemini/gemini_account.sh',
    '用户脚本/语音候选/混元/hunyuan_account.sh',
    '用户脚本/语音候选/Claude/claude_account.sh',
    '用户脚本/仅登录研究_无法语音/国内千问/qianwen_account.sh',
    '用户脚本/仅登录研究_无法语音/元宝/yuanbao_login_test.sh')


def verify_provider_bundle(path,expected_sha):
    """Admit only frozen test3; scan nested archives and every decoded upload."""
    require(path is not None and expected_sha==PROVIDER_TEST3_SHA,'explicit frozen test3 bundle SHA required')
    require(path.is_file() and not path.is_symlink() and sha(path)==expected_sha,'provider bundle identity differs')
    require(path.stat().st_size<=2*1024*1024,'provider archive exceeds frozen bound')
    secrets=private_values(BASE)
    def inspect_zip(raw,depth=0):
        require(depth<=2,'unexpected nested provider archive')
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            infos=archive.infolist();names=[item.filename for item in infos]
            require(len(names)==len(set(names)) and len(names)<=128,'duplicate/excess provider archive member')
            require(archive.testzip() is None,'provider archive CRC differs')
            require(sum(item.file_size for item in infos)<=16*1024*1024,'provider archive expansion exceeds bound')
            members={}
            for item in infos:
                name=item.filename
                require(name and not name.startswith('/') and '\\' not in name and ':' not in name and
                    all(part not in ('','..','.') for part in name.split('/')),'unsafe provider archive path')
                require(not item.is_dir() and item.file_size<=8*1024*1024,'unexpected provider node/size')
                data=archive.read(name)
                require(not secret_hits(data,secrets) and not generic_secret(data),'private literal in provider archive: '+name)
                if name.endswith('.sh'):scan_public(data,secrets,'provider archive '+name)
                if name.endswith('.zip'):inspect_zip(data,depth+1)
                members[name]=data
            return members
    members=inspect_zip(path.read_bytes())
    index=json.loads(members['文件校验.json'])
    require(index.get('schema')=='lx06-five-provider-test3-v1' and index.get('voice_candidates')==3 and
        index.get('login_only')==2 and index.get('real_account_acceptance') is False,'provider classification differs')
    require(set(members)==set(index['files'])|{'文件校验.json'} and len(members)==80,'provider manifest membership differs')
    for name,item in index['files'].items():
        require(len(members[name])==item['bytes'] and hashlib.sha256(members[name]).hexdigest()==item['sha256'],'provider member identity differs: '+name)
    uploads={}
    for name in PROVIDER_UPLOADS:
        data=members[name];text=data.decode('utf8')
        start=text.index('provider_codec_runtime() {')
        end=text.index('} | gzip -dc > "$stage"',start)
        parts=re.findall(r"^[ \t]*printf '((?:\\[0-7]{3})+)'$",text[start:end],re.M)
        require(parts,'missing provider embedded codec')
        compressed=bytes(int(value,8) for part in parts for value in re.findall(r'\\([0-7]{3})',part))
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:codec=stream.read(1024*1024+1)
        component='构建组件/provider-codec-claude' if '/Claude/' in name else '构建组件/provider-codec-tencent'
        require(codec==members[component] and len(codec)<=1024*1024 and codec[:4]==b'\x7fELF' and codec[18:20]==b'\x28\x00','provider embedded ARM codec differs')
        require(not secret_hits(codec,secrets) and not generic_secret(codec),'private literal in decoded provider codec')
        uploads[name.removeprefix('用户脚本/')]=dict(**index['files'][name],codec_sha256=hashlib.sha256(codec).hexdigest())
    return dict(sha256=expected_sha,bytes=path.stat().st_size,members_verified=80,uploads=uploads,
        readme=index['files']['README.md'],private_literals_remaining=False,embedded_payloads_scanned=True,
        archive_path='docs/LX06账号脚本-20261101-test3.zip',voice_candidates=3,login_only=2,
        real_account_acceptance=False,acoustic_acceptance=False)


def materialize_provider_bundle(path,expected_sha,release,expected):
    """Five unchanged uploads plus README; the full original ZIP holds sources."""
    require(verify_provider_bundle(path,expected_sha)==expected,'provider bundle changed after delivery review')
    destination=release/'用户脚本/账号平台测试'
    require(not destination.exists(),'provider selection output already exists')
    destination.mkdir()
    with zipfile.ZipFile(path) as archive:
        for name in PROVIDER_UPLOADS:
            target=relative_file(destination,name.removeprefix('用户脚本/'))
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(name))
        (destination/'README.md').write_bytes(archive.read('README.md'))
    write_json(destination/'来源与校验.json',expected)
    shutil.copyfile(path,relative_file(release,expected['archive_path']))
    require(sha(relative_file(release,expected['archive_path']))==expected_sha,'copied provider archive differs')
    for name,item in expected['uploads'].items():verify_file(relative_file(destination,name),item,'packaged provider '+name)


def verify_scripts(folder,stage,stage_manifest,stage_sha):
    provenance=read_json(folder/'provenance.json')
    require(provenance.get('schema')=='lx06-rc24-script-preparation-v1','unsupported script provenance')
    require(provenance.get('version')==VERSION and provenance.get('base_version')==BASE_VERSION,'script version mismatch')
    require(provenance.get('stage_manifest_sha256')==stage_sha,'script/audio staging identity mismatch')
    require(provenance.get('script_count')==provenance.get('sanitized_template_count')==6,'six private/public scripts required')
    require(provenance.get('network_requests')==0 and provenance.get('deepseek_requested') is False,'offline-only script generation required')
    require(provenance.get('compressed_payloads_scanned') is True,'payload privacy audit missing')
    require(set(provenance.get('scripts',{}))==set(NAMES),'script provenance count differs')
    require({p.name for p in folder.glob('*.sh')}==set(NAMES),'private script files differ')
    public=folder/'public-templates'/VERSION
    require({p.name for p in public.glob('*.sh')}==set(NAMES),'six sanitized templates required')
    secrets=private_values(BASE)
    for name,item in provenance['scripts'].items():
        path=folder/name;verify_file(path,item,'private '+name);check_shell(path)
        require(payload_identity(path.read_bytes())==item['embedded_helpers'],'private helper identity mismatch: '+name)
        actual=scan_public((public/name).read_bytes(),secrets,name);check_shell(public/name)
        require(actual==item['public'],'public template identity/audit differs: '+name)
        if name in INHERITED:require(path.read_bytes()==(BASE/'用户脚本'/name).read_bytes(),'inherited private bytes differ: '+name)
        if name in NAMES[:2]:require(path.read_bytes()==(stage/'scripts'/name).read_bytes(),'staged account bytes differ: '+name)
    expected={role:dict(path=item['path'],sha256=item['sha256'],bytes=item['bytes']) for role,item in stage_manifest['products'].items()}
    require(provenance.get('rom_products')==expected,'prepared ROM identity map differs')
    require((folder/'GITHUB提交说明.md').read_text()==github_handoff(),'GitHub handoff differs/missing')
    return provenance


def verify_images(path,stage,stage_manifest,stage_sha,baseline,script_provenance):
    bundle=read_json(path);folder=path.parent
    require(bundle.get('schema')=='lx06-rc24-image-bundle-v1','complete image bundle index required')
    require(bundle.get('version')==VERSION and bundle.get('base_version')==BASE_VERSION,'image bundle version differs')
    require(bundle.get('native_staging_sha256')==stage_sha,'image/audio staging identity mismatch')
    actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file() and p!=path}
    require(actual==set(bundle.get('files',{})),'complete image index has missing/unindexed files')
    for name,item in bundle['files'].items():verify_file(relative_file(folder,name),item,'image bundle '+name)
    required={flavor+'/'+name for flavor in FLAVORS for name in ('root.squashfs','firmware.json','image-audit.json','version.txt','SHA256SUMS.txt','SOURCE.txt')}
    required|={'extension-verification.json','native-source-reference.json','component-source-build.json'}
    require(required<=actual,'three complete firmware flavors and packed evidence required')
    check=read_json(folder/'extension-verification.json')
    require(check.get('version')==VERSION and check.get('native_staging_sha256')==stage_sha,'packed extension identity mismatch')
    require(check.get('actual_packed_arm_binary') is True and check.get('untouched_runtime_and_wake_verified') is True and
        check.get('packed_wake_manifest_verified') is True,'actual packed verification missing')
    require(check.get('native_products')==stage_manifest['products'],'packed native product list differs')
    require(check.get('native_metadata_verified')==len(stage_manifest['intended_file_metadata']),'packed metadata count differs')
    require(bool(check.get('decimal_controls')) and bool(check.get('model_catalog')),'packed UI/control/catalog checks missing')
    reference=read_json(folder/'native-source-reference.json')
    require(reference.get('version')==VERSION and reference.get('manifest_sha256')==stage_sha and
        reference.get('products')==stage_manifest['products'],'packed source reference differs')
    component=read_json(folder/'component-source-build.json')
    require(component.get('version')==VERSION and component.get('native_staging_sha256')==stage_sha and
        bool(component.get('source_sha256')),'packed webd build-source reference differs/missing')
    images={};allowlist=set(stage_manifest['overlay_allowlist'])|VERSION_PATHS
    for flavor in FLAVORS:
        image=folder/flavor/'root.squashfs';meta=read_json(folder/flavor/'firmware.json');audit=read_json(folder/flavor/'image-audit.json')
        digest=sha(image);old=baseline['files'][flavor+'/root.squashfs']['sha256']
        require(meta.get('version')==audit.get('version')==VERSION and audit.get('base_version')==BASE_VERSION,'firmware/audit version mismatch')
        require(meta.get('sha256')==audit.get('sha256')==digest and audit.get('base_sha256')==old,'image digest mismatch')
        require(meta.get('native_staging_sha256')==audit.get('native_staging_sha256')==stage_sha,'image staging digest mismatch')
        require(audit.get('bytes')==image.stat().st_size<=41943040,'image size differs/over partition budget')
        require(audit.get('removed_files')==[] and audit.get('other_original_files_identical') is True,'unrelated baseline nodes changed')
        observed=set(audit.get('changed_files',{}))|set(audit.get('added_files',[]))
        require(set(audit.get('allowed_changes',[]))==allowlist and observed<=allowlist,'unreviewed image path change')
        if flavor!='official-ssh':
            require(digest==old and not observed,'official image must inherit exact rc23 bytes')
        else:
            require(VERSION_PATHS<=set(audit['changed_files']) and audit.get('file_modes_nodes_links_verified') is True,'enhanced version/packed node checks missing')
            require(meta.get('internal_web_version')==VERSION,'enhanced footer version differs')
            require(meta.get('calibration_identity')==check.get('calibration_identity'),'enhanced calibration identity differs')
        if flavor=='official-ssh':
            for name in ('xz_watch.sh','doubao_watch.sh'):
                item=meta.get('companion_scripts',{}).get(name,{})
                require(item.get('sha256')==script_provenance['scripts'][name]['sha256'],'image companion script differs: '+name)
                require(item.get('client_sha256') in script_provenance['scripts'][name]['embedded_helpers'].values(),'image companion helper differs: '+name)
            for name in NAMES[:3]:
                require(meta.get('account_scripts',{}).get(name,{}).get('sha256')==script_provenance['scripts'][name]['sha256'],'image account script differs: '+name)
        images[flavor]=dict(sha256=digest,bytes=image.stat().st_size)
    # Recheck actual packed nodes; booleans in JSON alone cannot authorize a pack.
    require(os.name!='nt' and shutil.which('unsquashfs') is not None,'WSL squashfs tools required for actual packed recheck')
    sys.path.insert(0,str(ROOT/'tools'));from build_rc20_images import inventory
    with tempfile.TemporaryDirectory(prefix='rc24-package-packed-check-') as temporary:
        temporary=Path(temporary);oldtree=temporary/'base';newtree=temporary/'packed'
        for image,target in [(BASE/'official-ssh/root.squashfs',oldtree),(folder/'official-ssh/root.squashfs',newtree)]:
            subprocess.run(['unsquashfs','-q','-d',str(target),str(image)],check=True,capture_output=True)
        before=inventory(oldtree);after=inventory(newtree)
        require(before.keys()<=after.keys(),'packed image removed original nodes')
        changed={name:after[name].get('sha256') for name in before if before[name]!=after[name]}
        added=sorted(after.keys()-before.keys())
        audit=read_json(folder/'official-ssh/image-audit.json')
        require(changed==audit['changed_files'] and added==audit['added_files'],'actual packed differences differ from audit')
        require(set(changed)|set(added)<=allowlist,'actual packed change outside allowlist')
        for name in before.keys()&after.keys():
            if name not in allowlist:require(before[name]==after[name],'actual unrelated node changed: '+name)
        for role,item in stage_manifest['products'].items():
            product=newtree/item['path'].lstrip('/');verify_file(product,item,'actual packed '+role)
            st=product.stat();require(stat.S_IMODE(st.st_mode)==int(item['mode'],8) and st.st_uid==st.st_gid==0 and st.st_nlink==1,'packed product metadata differs: '+role)
        for name,item in stage_manifest['intended_file_metadata'].items():
            require(isinstance(name,str) and name.startswith('/') and item.get('symlink') is False,'invalid intended node contract')
            product=relative_file(newtree,name[1:]);require(product.is_file() and not product.is_symlink(),'packed intended regular file missing: '+name)
            st=product.stat()
            require(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==int(item['mode'],8),'packed intended mode differs: '+name)
            require(st.st_uid==item['uid']==0 and st.st_gid==item['gid']==0 and st.st_nlink==item['nlink']==1,'packed intended ownership/links differ: '+name)
        for name in stage_manifest['overlay_allowlist']:
            original=stage/'rom'/name;product=newtree/name
            if original.is_symlink():require(product.is_symlink() and os.readlink(product)==os.readlink(original),'packed overlay symlink differs: '+name)
            else:require(not product.is_symlink() and sha(product)==sha(original),'packed overlay content differs: '+name)
        for name,digest in stage_manifest.get('preserved_stock_paths',{}).items():
            if name in VERSION_PATHS:continue
            require(sha(relative_file(newtree,name))==digest,'preserved original helper differs: '+name)
        require((newtree/'lx06-firmware-version').read_text().strip()==VERSION,'packed firmware marker differs')
        require(VERSION.encode() in (newtree/'usr/sbin/lx06webd').read_bytes(),'packed web version not embedded')
        require(sha(newtree/'usr/sbin/lx06webd')==component.get('webd_sha256'),'packed webd differs from recorded build source')
        wake=read_json(newtree/'usr/lib/lx06/wake-stack.json')
        require(wake.get('version')==VERSION and wake.get('calibration_identity')==check.get('calibration_identity'),'packed wake identity differs')
        for name,digest in wake['files'].items():require(sha(relative_file(newtree,name))==digest,'packed wake member differs: '+name)
        for path in (newtree/'data/lx06',newtree/'data/wakeword'):
            require(not path.exists(),'runtime DATA leaked into firmware')
    return images


def verify_acceptance(path,stage_sha,image_manifest_sha,script_provenance_sha,stage_manifest):
    data=read_json(path)
    require(data.get('schema')=='lx06-rc24-device-acceptance-v1','exact-ROM real-device acceptance manifest required')
    require(data.get('version')==VERSION and data.get('passed') is True and data.get('actual_device') is True,'real device acceptance incomplete')
    require(data.get('native_staging_sha256')==stage_sha and data.get('image_bundle_manifest_sha256')==image_manifest_sha and
        data.get('script_provenance_sha256')==script_provenance_sha,'acceptance binds different bytes')
    require(data.get('rom_product_sha256')=={role:item['sha256'] for role,item in stage_manifest['products'].items()},'accepted ROM products differ')
    require(data.get('deepseek_requested') is False and data.get('door_operated') is False,'restricted operations were included')
    checks=data.get('checks',{});require(REQUIRED_DEVICE_CHECKS<=set(checks),'required acoustic/health acceptance missing')
    for name in REQUIRED_DEVICE_CHECKS:
        entry=checks[name];require(entry.get('passed') is True and entry.get('actual_device') is True,'device check not accepted: '+name)
        evidence=relative_file(path.parent,entry.get('file',''));verify_file(evidence,entry,'device evidence '+name)
        record=read_json(evidence)
        require(record.get('passed') is True and record.get('native_staging_sha256')==stage_sha,'evidence does not prove this exact staging: '+name)
    return dict(sha256=sha(path),checks=sorted(REQUIRED_DEVICE_CHECKS),actual_device=True)


def verify_public_source(folder,expected_digest,rebuild_path,rebuild_digest,stage,upstream,stage_sha,prepared):
    """Admit only a scanned public derivative; retain exact compiled inputs."""
    from export_github import rc24_public_source_bytes,normalized_rc24_recipes,rc24_public_rebuild
    manifest_path=folder/'manifest.json'
    require(sha(manifest_path)==expected_digest,'derived public source manifest digest differs')
    public=read_json(manifest_path);descriptor=public.get('source_export',{})
    require(public.get('schema')=='lx06-rc24-production-audio-staging-v1' and public.get('passed') is True,'public source staging contract differs')
    require(descriptor.get('schema')=='lx06-rc24-public-source-export-v1' and descriptor.get('version')==VERSION,'public source export contract differs')
    require(descriptor.get('upstream_manifest_sha256')==stage_sha,'public source has a different parent stage')
    require(descriptor.get('preparation_sha256')==sha(prepared/'provenance.json'),'public source/script preparation identity differs')
    for key in ('products','symlinks','intended_file_metadata','baseline_image_sha256'):
        require(public.get(key)==upstream[key],'public source changed exact stage contract: '+key)
    require(not any(p.is_symlink() for p in folder.rglob('*')),'public source links must be metadata only')
    actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file() and p!=manifest_path}
    require(actual==set(public.get('files',{})),'public source closure has missing/extra files')
    expected_source={name for name in upstream['files'] if name.startswith(('src/','rom/'))}
    allowed_roots={'compile-commands.json','source-origins.json','upstream-staging-manifest.json',
                   'rebuild.py','README.md','build-dependencies.json'}
    require(actual==expected_source|allowed_roots,'public source omitted original source/ROM or included private evidence/scripts')
    values=private_values(BASE);transforms={}
    for name,item in public['files'].items():
        path=relative_file(folder,name);verify_file(path,item,'public source '+name)
        data=path.read_bytes()
        require(not secret_hits(data,values) and not generic_secret(data),'private literal in public source: '+name)
        if name.endswith('.sh'):scan_public(data,values,'public source '+name)
        if name in expected_source:
            original=relative_file(stage,name).read_bytes()
            expected=rc24_public_source_bytes(original,values,name) if name.startswith('src/') else original
            require(data==expected,'unreviewed public source transformation: '+name)
            if data!=original:
                require(path.suffix in ('.py','.sh'),'compiled source was transformed: '+name)
                transforms[name]=dict(original_sha256=hashlib.sha256(original).hexdigest(),public_sha256=sha(path))
    declared=descriptor.get('source_transformations',{})
    require(set(declared)==set(transforms),'source transformation index differs')
    origins=read_json(folder/'source-origins.json')
    require(public.get('source_origins')==origins,'public source origins record differs')
    for name,item in transforms.items():
        require(all(declared[name].get(key)==value for key,value in item.items()),'source transformation digest differs: '+name)
        require(origins[name.removeprefix('src/')].get('public_export')==declared[name],'source origin transformation missing: '+name)
    require((folder/'upstream-staging-manifest.json').read_bytes()==(stage/'manifest.json').read_bytes(),'exact upstream source manifest missing')
    require(read_json(folder/'compile-commands.json')==normalized_rc24_recipes(read_json(stage/'compile-commands.json')),'public compile recipes changed flags')
    require((folder/'rebuild.py').read_bytes()==rc24_public_rebuild(stage_sha).encode(),'public standalone rebuild wrapper differs')
    require(sha(rebuild_path)==rebuild_digest,'public source rebuild report digest differs')
    evidence=read_json(rebuild_path)
    require(evidence.get('schema')=='lx06-rc24-exported-rebuild-v1' and evidence.get('passed') is True,'public source did not rebuild successfully')
    require(evidence.get('staging_manifest_sha256')==expected_digest,'rebuild did not use this exact public manifest')
    require(all(evidence.get(key) is False for key in ('device','network','sdk_executed','release_package')),'public source rebuild must be offline and non-deploying')
    expected_products={role:dict(path=item['path'],sha256=item['sha256'],bytes=item['bytes']) for role,item in upstream['products'].items()}
    require(evidence.get('products')==expected_products,'public source rebuild products differ')
    for role,item in upstream['products'].items():
        verify_file(relative_file(rebuild_path.parent,'rom/'+item['path'].lstrip('/')),item,'actual public rebuild '+role)
    return dict(manifest_sha256=expected_digest,parent_stage_manifest_sha256=stage_sha,
        source_files=len(expected_source),indexed_files=len(actual),source_transformations=declared,
        rebuild_report_sha256=rebuild_digest,eleven_products_identical=True,private_literals_remaining=False,
        overlay_symlinks_metadata_only=True)


def verify_project_source(path,expected_digest,public_source_sha):
    """Verify the whole sanitized project, separately from the native closure."""
    from export_github import SOURCE_DIRS,allowed_source,sanitize_payloads
    require(sha(path)==expected_digest,'complete project source-manifest digest differs')
    folder=path.parent;manifest=read_json(path);prefix='kws/lx06-installer'
    require(manifest.get('schema')=='lx06-public-source-manifest-v2' and manifest.get('version')==VERSION,'complete project source schema/version differs')
    actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file() and p!=path}
    require(not any(p.is_symlink() for p in folder.rglob('*')),'complete project source contains physical symlink')
    require(actual==set(manifest.get('files',{})),'complete project source missing/unindexed member')
    values=private_values(BASE)
    for name,item in manifest['files'].items():
        member=relative_file(folder,name);verify_file(member,item,'project source '+name)
        require(not secret_hits(member.read_bytes(),values) and not generic_secret(member.read_bytes()),'private literal in complete project source: '+name)
        if name.endswith('.sh'):scan_public(member.read_bytes(),values,'project source '+name)
    # Derive the same documented allowlist from CURRENT development roots, then
    # independently compare every exported byte after the allowed redactions.
    originals={}
    def nominate(source,root,output_prefix):
        if allowed_source(source,root):originals[output_prefix+'/'+source.relative_to(root).as_posix()]=source
    for source in ROOT.iterdir():
        if source.is_file() and (source.suffix in {'.go','.mod','.sum','.bat','.syso'} or source.name in {'DATA说明.md','AGENTS.md'}):nominate(source,ROOT,prefix)
    for name in SOURCE_DIRS:
        for source in (ROOT/name).rglob('*'):nominate(source,ROOT,prefix)
    for source in (ROOT/'docs').glob('*.md'):
        if any(word in source.name for word in ('玻璃门','用户脚本','20261028','20261029-候选','rc12')):continue
        nominate(source,ROOT,prefix)
    for module,target in [('scratch/xz-client-rewrite','kws/scratch/xz-client-rewrite'),('lwake-c','kws/lwake-c')]:
        root=ROOT.parent/module
        for source in root.rglob('*'):nominate(source,root,target)
    for name in ('build_xz_deploy.py','build_webdeploy.py'):nominate(ROOT.parent/'webdeploy166'/name,ROOT.parent/'webdeploy166','kws/webdeploy166')
    missing=set(originals)-actual
    require(not missing,'complete project source omitted allowlisted development files: '+', '.join(sorted(missing)[:12]))
    for name,source in originals.items():
        data=source.read_bytes();item=manifest['files'][name]
        require(item.get('original_sha256')==sha(source),'development source changed after project export: '+name)
        if source.suffix=='.sh':data,_=sanitize_payloads(data,values)
        for value in secret_hits(data,values):
            require(value.startswith((b'ws://',b'wss://')),'unreviewed private source transformation: '+name)
            data=data.replace(value,b'wss://YOUR_XIAOZHI_HOST/xiaozhi/v1/')
        require(relative_file(folder,name).read_bytes()==data,'complete project export changed unexpected bytes: '+name)
    # Go embeds and vendored SDK files are build inputs even if their suffixes
    # differ from ordinary source. The exporter must explicitly allow them.
    for name,item in installer_sources().items():verify_file(relative_file(folder,prefix+'/'+name),item,'complete installer/embed source '+name)
    required={prefix+'/'+name for name in ('hooks/webd/webd_standalone.c','hooks/webd/app-extension.h',
        'hooks/webd/index.html','hooks/wakeword/wakeword_template.c','hooks/wakeword/wakeword_calibrate.c',
        'elevhelper/main.go','runtime/doubao/src/main.c','runtime/model-adapter/account-voice.sh',
        'runtime/model-adapter/providers/qianwen/build_qianwen.py','runtime/model-adapter/providers/gemini/build_gemini.py',
        'runtime/model-adapter/providers/claude/README.md','scripts/prepare_rc24_scripts.py','scripts/package_rc24.py',
        'scripts/export_github.py','tools/build_rc24_images.py','docs/rc24-release.md','docs/rc24-delivery-preparation.md')}
    require(required<=actual,'complete project source omitted required subsystem/build/handoff input')
    require(any(name.startswith('kws/scratch/xz-client-rewrite/') and name.endswith('.c') for name in actual),'adjacent Xiaozhi readable C sources missing')
    native=prefix+'/runtime/model-adapter/releases/'+VERSION+'/native-audio/'
    require(sha(relative_file(folder,native+'manifest.json'))==public_source_sha,'project native source collection differs from verified public bundle')
    native_manifest=read_json(relative_file(folder,native+'manifest.json'))
    generated={native+name for name in native_manifest['files']}|{native+'manifest.json'}
    templates=prefix+'/scripts/examples/user-scripts/'+VERSION+'/'
    generated|={templates+name for name in (*NAMES,'provenance.json')}
    require(actual==set(originals)|generated,'complete source snapshot contains an unexpected generated/private member')
    require(any(item.get('public_manifest_sha256')==public_source_sha for item in manifest.get('source_collections',[])),'project source collection does not bind reviewed native bundle')
    return dict(manifest_sha256=expected_digest,files=len(actual),current_development_members=len(originals),
        native_manifest_sha256=public_source_sha,installer_embed_inputs_verified=True,
        source_scope='complete allowlisted project plus adjacent Xiaozhi/MFCC sources and native compiled closure',
        private_literals_remaining=False)


def review(stage_path,prepared,expected_sha,image_path=None,acceptance_path=None,
           public_source=None,public_source_sha=None,public_source_rebuild=None,public_source_rebuild_sha=None,
           project_source_manifest=None,project_source_sha=None,provider_bundle=None,provider_bundle_sha=None):
    baseline=verify_baseline();stage,manifest=verify_stage(stage_path,expected_sha);stage_sha=sha(stage_path)
    script_provenance=verify_scripts(prepared,stage,manifest,stage_sha)
    require((provider_bundle is None)==(provider_bundle_sha is None),'provider bundle path and SHA must be supplied together')
    providers=verify_provider_bundle(provider_bundle,provider_bundle_sha) if provider_bundle is not None else None
    required={'LX06Installer.exe','elevhelper.exe','flash-tool/bin/update.exe',
        'flash-tool/drivers/WorldCup_Device.inf','flash-tool/drivers/dpinst64.exe','init-apps/README.txt'}
    require(required<=set(baseline['files']),'complete Win installer/driver/tool baseline missing')
    inherited={name:entry for name,entry in baseline['files'].items() if name.startswith(('flash-tool/','tools/')) or name=='elevhelper.exe'}
    blockers=[];images=None;acceptance=None;source=None;project=None
    if image_path is None or not image_path.is_file():blockers.append('complete image-bundle-manifest.json missing')
    else:images=verify_images(image_path,stage,manifest,stage_sha,baseline,script_provenance)
    if acceptance_path is None or not acceptance_path.is_file():blockers.append('exact-ROM real-device acceptance manifest missing')
    elif image_path is None or not image_path.is_file():blockers.append('acceptance cannot bind missing complete images')
    else:acceptance=verify_acceptance(acceptance_path,stage_sha,sha(image_path),sha(prepared/'provenance.json'),manifest)
    if public_source is None or public_source_sha is None or not (public_source/'manifest.json').is_file():
        blockers.append('scanned derived public-source bundle and explicit manifest SHA missing')
    elif public_source_rebuild is None or public_source_rebuild_sha is None or not public_source_rebuild.is_file():
        blockers.append('exact derived public-source offline rebuild report and explicit SHA missing')
    else:source=verify_public_source(public_source,public_source_sha,public_source_rebuild,
        public_source_rebuild_sha,stage,manifest,stage_sha,prepared)
    if project_source_manifest is None or project_source_sha is None or not project_source_manifest.is_file():
        blockers.append('complete sanitized project source-manifest and explicit SHA missing')
    elif source is None:blockers.append('complete project source cannot bind a missing verified native source collection')
    else:project=verify_project_source(project_source_manifest,project_source_sha,public_source_sha)
    return dict(schema='lx06-rc24-delivery-review-v1',version=VERSION,base_version=BASE_VERSION,
        status='blocked' if blockers else 'eligible_for_pack_review',blockers=blockers,
        stage_manifest_sha256=stage_sha,script_provenance_sha256=sha(prepared/'provenance.json'),
        images=images,acceptance=acceptance,public_source=source,project_source=project,provider_bundle=providers,inherited_windows_payload=inherited,
        private_script_count=6,sanitized_template_count=6,
        required_complete_members=sorted(baseline['files']),
        package_construction_implemented=True,release_created=False,github_authorized=False,
        research_platforms_independent=True,deepseek_requested=False,
        next_step='Explicit --build is permitted only after all byte-bound gates pass; never reuse an old release directory.')


def installer_sources():
    """Record Go/embed inputs before compilation; module files stay read-only."""
    paths=set(ROOT.glob('*.go'))|set(ROOT.glob('*.syso'))|{ROOT/'go.mod',ROOT/'go.sum',ROOT/'web/index.html'}
    vendor=ROOT/'third_party/go-webview2'
    require(vendor.is_dir(),'installer vendor source directory missing')
    # Include actual compiler/module/resource inputs, not editor temporary files
    # or unrelated vendor metadata. The three go:embed DLLs are explicit inputs.
    paths|={p for p in vendor.rglob('*') if p.is_file() and not p.is_symlink() and
            p.suffix in ('.go','.mod','.sum','.syso') and
            not any(part in ('.git','__pycache__') for part in p.relative_to(ROOT).parts)}
    paths|={vendor/'webviewloader/sdk'/arch/'WebView2Loader.dll' for arch in ('x64','x86','arm64')}
    require(paths and all(p.is_file() for p in paths),'installer sources incomplete')
    return {p.relative_to(ROOT).as_posix():dict(sha256=sha(p),bytes=p.stat().st_size)
            for p in sorted(paths)}


def go_environment():
    """Use the installed Windows Go tool offline, including when run via WSL."""
    go=Path('C:/Program Files/Go/bin/go.exe') if os.name=='nt' else Path('/mnt/c/Program Files/Go/bin/go.exe')
    require(go.is_file(),'installed Windows Go tool required')
    env={**os.environ,'GOPROXY':'off','GOSUMDB':'off','GOTOOLCHAIN':'local'}
    if os.name!='nt':
        names=[value for value in env.get('WSLENV','').split(':') if value]
        for name in ('GOPROXY','GOSUMDB','GOTOOLCHAIN'):
            if not any(value.split('/')[0]==name for value in names):names.append(name)
        env['WSLENV']=':'.join(names)
    target=subprocess.check_output([str(go),'env','GOOS','GOARCH'],cwd=ROOT,env=env,text=True).split()
    require(target==['windows','amd64'],'expected installed windows/amd64 Go target')
    return go,env


def go_path(path):
    return str(path) if os.name=='nt' else subprocess.check_output(['wslpath','-w',str(path.resolve())],text=True).strip()


def source_archive(stage,destination,secrets,archive_root='rc24-native-audio'):
    """Keep an audited source closure and its metadata in a checked tar."""
    for path in stage.rglob('*'):
        if path.is_file() and not path.is_symlink():
            data=path.read_bytes()
            require(not secret_hits(data,secrets) and not generic_secret(data),'private literal in frozen source export: '+path.relative_to(stage).as_posix())
    # gzip mtime and tar identities are normalized for reproducible handoff.
    with destination.open('xb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as compressed:
        with tarfile.open(fileobj=compressed,mode='w',format=tarfile.PAX_FORMAT) as archive:
            for path in [stage,*sorted(stage.rglob('*'))]:
                name=archive_root if path==stage else archive_root+'/'+path.relative_to(stage).as_posix()
                info=archive.gettarinfo(str(path),arcname=name)
                info.uid=info.gid=0;info.uname=info.gname='';info.mtime=0;info.pax_headers={}
                if info.isfile():
                    with path.open('rb') as stream:archive.addfile(info,stream)
                else:archive.addfile(info)
    expected={p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file() and not p.is_symlink()}
    with tarfile.open(destination,'r:gz') as archive:
        members=archive.getmembers();actual={item.name.removeprefix(archive_root+'/') for item in members if item.isfile()}
        require(actual==expected,'source archive missing/extra file')
        require(len({item.name for item in members})==len(members),'source archive duplicate member')
        for item in members:
            name=item.name.removeprefix(archive_root+'/')
            if item.isfile():
                with archive.extractfile(item) as stream:
                    require(hashlib.file_digest(stream,'sha256').hexdigest()==sha(stage/name),'source archive bytes differ: '+name)
            elif item.issym():require((stage/name).is_symlink() and os.readlink(stage/name)==item.linkname,'source archive symlink differs')
            else:require(item.isdir(),'unsupported source archive node')
    return dict(sha256=sha(destination),bytes=destination.stat().st_size,regular_files=len(expected),symlinks_preserved=True)


def package_handoff():
    return github_handoff()+f'''

## 完整私人包实际构建后补充

本目录是 `{VERSION}` 私人完整包，`用户脚本/` 含用户真实配置，禁止直接公开或上传本 ZIP。
`docs/rc24-native-audio-source.tar.gz` 保留经扫描的派生公开源码闭包、重编入口、来源/许可、ROM及原始 upstream manifest；仅非编译生成器的私人WS默认值替换为占位符并记录前后SHA，C/C++/头/11ELF原字节且派生源码已独立重编一致。原始stage证据、日志和生成脚本不进入源码包；六份脱敏模板另行提交。解压后运行 `rebuild.py`，不能只提交 ARM 二进制。
`docs/rc24-installer-source-manifest.json` 对应本次 Go/嵌入源码输入；源文件仍须由权威开发根完整归集。
`docs/rc24-complete-project-source.tar.gz` 是另一份完整项目源码快照，包含Web88、installer/驱动helper、构建工具、脚本/平台、文档、邻接小智/MFCC及六份脱敏模板；native子系统tar不等于这份全项目源码。包内完整source-manifest与逐文件SHA应一起提交交接。
真机验收摘要绑定这版产品、脚本与镜像；原始私人录音、日志和账号数据仍不进入公开包。清 DATA 刷机与不同用户远场/电视噪音验收不能由一轮对话实测代替。
公开前仍需新的 GitHub 授权、全源码清单、六份版本脱敏模板和公开产物审计。完整工具/驱动由 rc23 原字节继承，三个镜像目录由新 image-bundle 全量重建，不携带旧 `root.squashfs.new` 中间件。
'''


def construct(report,stage_path,prepared,expected_sha,image_path,acceptance_path,
              public_source=None,public_source_sha=None,public_source_rebuild=None,public_source_rebuild_sha=None,
              project_source_manifest=None,project_source_sha=None,provider_bundle=None,provider_bundle_sha=None):
    """Concrete local constructor. All safety/review gates precede every write."""
    require(not report['blockers'] and report['status']=='eligible_for_pack_review','delivery blockers must pass before construction')
    require(image_path is not None and acceptance_path is not None,'complete image and acceptance paths required')
    # Re-read every bound input immediately before any EXE or release is made.
    source_args=(public_source,public_source_sha,public_source_rebuild,public_source_rebuild_sha,project_source_manifest,project_source_sha,provider_bundle,provider_bundle_sha)
    current=review(stage_path,prepared,expected_sha,image_path,acceptance_path,*source_args)
    require(current==report,'delivery inputs changed after review')
    stage,manifest=verify_stage(stage_path,expected_sha);baseline=verify_baseline()
    release=ROOT/'build/releases'/('LX06Installer-'+VERSION)
    archive=release.parent/(release.name+'.zip')
    exe=ROOT/'build'/('LX06Installer-'+VERSION+'.exe')
    verification=ROOT/'build'/('package-'+VERSION+'-verification.json')
    require(not any(p.exists() for p in (release,archive,exe,verification)),'preserve prior package/exe/verification; never overwrite')
    require(all((ROOT/'docs'/name).is_file() for name in ('rc24-delivery-preparation.md','rc24-release.md')),'rc24 delivery and formal release documentation missing')
    sources=installer_sources();go,env=go_environment()
    subprocess.run([str(go),'build','-mod=readonly','-trimpath','-ldflags',
        '-H=windowsgui -X main.version='+VERSION+' -X main.buildDate=2026-11-01',
        '-o',go_path(exe),'.'],cwd=ROOT,env=env,check=True)
    require(exe.is_file() and subprocess.check_output([str(exe),'-version'],text=True).strip()==VERSION,'built installer reports wrong version')
    require(installer_sources()==sources,'installer source changed while compiling')
    require(review(stage_path,prepared,expected_sha,image_path,acceptance_path,*source_args)==report,'delivery input changed while compiling')
    release.mkdir()
    # Copy the complete Win payload/history, replacing managed directories as
    # whole sets. Do not carry rc23 transient image .new files into rc24.
    managed={'LX06Installer.exe','README.txt','GITHUB提交说明.md','installer-release.json',
             '人工验收.md','刷机软件更新说明.md'}
    for name in baseline['files']:
        if name in managed or name.split('/')[0] in {*FLAVORS,'用户脚本'}:continue
        destination=relative_file(release,name);destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(relative_file(BASE,name),destination)
    shutil.copy2(exe,release/'LX06Installer.exe')
    image_index=read_json(image_path);images=image_path.parent
    for name in image_index['files']:
        if name.split('/')[0] not in FLAVORS:continue
        destination=relative_file(release,name);destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(relative_file(images,name),destination)
    scripts=release/'用户脚本';scripts.mkdir()
    for name in NAMES:shutil.copy2(prepared/name,scripts/name)
    (scripts/'使用说明.md').write_text(
        f'# {VERSION} 配套脚本（私人配置）\n\n先更新本版增强固件，再上传所需脚本。'
        '扩展内按步骤登录、配对、选择模型和调整参数。小智默认关键词打断，豆包默认人声打断；原保存配置优先。'
        'ChatGPT/Grok由本人登录；DeepSeek仅离线更新，受限账号不发送请求。'
        '小智、豆包、door脚本保持rc23原字节；门脚本须自行确认私人配置后才上传/运行。'
        + ('五平台研究候选放在账号平台测试子目录，分类和未验收边界见其README；完整相关源码/许可/证据见docs内原test3 ZIP。'
         if provider_bundle is not None else '五平台研究包独立，不在这六份已用脚本中。')+
        '此目录含私人值，禁止公开；Git只保存本版脱敏模板。\n',encoding='utf8',newline='\n')
    docs=release/'docs';docs.mkdir(exist_ok=True)
    if provider_bundle is not None:materialize_provider_bundle(provider_bundle,provider_bundle_sha,release,report['provider_bundle'])
    for name in ('rc24-delivery-preparation.md','rc24-release.md'):shutil.copy2(ROOT/'docs'/name,docs/name)
    for name in ('extension-verification.json','native-source-reference.json','image-bundle-manifest.json','component-source-build.json'):
        shutil.copy2(images/name,docs/('rc24-'+name))
    shutil.copy2(prepared/'provenance.json',docs/'rc24-script-provenance.json')
    public=read_json(prepared/'provenance.json')
    write_json(docs/'rc24-sanitized-script-verification.json',dict(version=VERSION,
        files={name:item['public'] for name,item in public['scripts'].items()},private_values_remaining=False,
        embedded_payloads_scanned=True,uploaded=False))
    write_json(docs/'rc24-installer-source-manifest.json',dict(version=VERSION,files=sources,
        go_version=subprocess.check_output([str(go),'version'],env=env,text=True).strip(),
        module_network_disabled=True,build_date='2026-11-01'))
    # Only a non-sensitive acceptance summary enters the package. Raw acoustic
    # reports, recordings, provider bodies and device logs stay in private build.
    write_json(docs/'rc24-device-acceptance-summary.json',dict(version=VERSION,passed=True,
        **report['acceptance'],native_staging_sha256=expected_sha,image_bundle_manifest_sha256=sha(image_path),
        script_provenance_sha256=sha(prepared/'provenance.json'),raw_private_evidence_included=False,
        clean_data_flash_acceptance_complete=False))
    source_info=source_archive(public_source,docs/'rc24-native-audio-source.tar.gz',private_values(BASE))
    source_info.update(**report['public_source'],symlink_representation='metadata recreated by standalone rebuild.py')
    write_json(docs/'rc24-public-source-verification.json',report['public_source'])
    project_info=source_archive(project_source_manifest.parent,docs/'rc24-complete-project-source.tar.gz',
        private_values(BASE),archive_root='LX06-XiaoAI-WebAdmin-'+VERSION)
    project_info.update(**report['project_source'])
    write_json(docs/'rc24-complete-project-source-verification.json',project_info)
    readme=(f'LX06 {VERSION} 私人完整包\n\n完整解压后运行 LX06Installer.exe，保留驱动、工具和三种镜像目录。\n'
        '本版在冻结rc23多词MFCC/分步扩展/控件/模型目录基础上集成正式ROM账号音频链路。\n'
        'Grok/ChatGPT声音与健康验收绑定本次产品身份，详见docs中的摘要；结果不是所有家庭环境的时延或零误唤醒承诺。\n'
        '标准官方/隐藏官方镜像保持rc23原字节，增强版官方文件修改见镜像image-audit与native-source-reference。\n'
        '本构造器未刷机、未清DATA；清DATA整机、不同用户真人远场/电视噪音仍需人工验收。\n'
        'DeepSeek仅离线生成，五平台研究独立。私人用户脚本不可公开，无GitHub提交或发布动作。\n')
    (release/'README.txt').write_text(readme,encoding='utf8',newline='\n')
    (release/'GITHUB提交说明.md').write_text(package_handoff(),encoding='utf8',newline='\n')
    for name in ('人工验收.md','刷机软件更新说明.md'):
        (release/name).write_text('# '+VERSION+'\n\n'+readme+'\n详细准备/验收契约见 docs/rc24-delivery-preparation.md。\n',encoding='utf8',newline='\n')
    metadata=dict(installer_version=VERSION,firmware_version=VERSION,base_installer_version=BASE_VERSION,
        rc_sequence='continuous across dates; next rc25',images=report['images'],scripts=public['scripts'],
        native_staging_sha256=expected_sha,script_provenance_sha256=sha(prepared/'provenance.json'),
        image_bundle_manifest_sha256=sha(image_path),device_acceptance_manifest_sha256=sha(acceptance_path),
        default_barge_modes=dict(xiaozhi=0,doubao=1),acceptance_complete=True,
        clean_data_flash_acceptance_complete=False,builder_flashed=False,published=False,
        native_audio_source_archive=source_info,complete_project_source_archive=project_info,provider_bundle=report['provider_bundle'],
        inherited_windows_payload=report['inherited_windows_payload'])
    write_json(release/'installer-release.json',metadata)
    for name,item in report['inherited_windows_payload'].items():verify_file(relative_file(release,name),item,'inherited Win payload '+name)
    require({p.name for p in scripts.glob('*.sh')}==set(NAMES),'packaged private scripts differ')
    for name,item in public['scripts'].items():verify_file(scripts/name,item,'packaged private '+name)
    for flavor in FLAVORS:
        actual={p.relative_to(release).as_posix() for p in (release/flavor).rglob('*') if p.is_file()}
        expected={name for name in image_index['files'] if name.startswith(flavor+'/')}
        require(actual==expected,'packaged firmware file set differs: '+flavor)
        for name in actual:verify_file(relative_file(release,name),image_index['files'][name],'packaged image '+name)
    require(not (release/'data').exists(),'runtime DATA entered package')
    indexed={p.relative_to(release).as_posix():dict(sha256=sha(p),bytes=p.stat().st_size)
        for p in sorted(release.rglob('*')) if p.is_file()}
    require('文件校验.json' not in indexed,'stale package manifest inherited')
    write_json(release/'文件校验.json',dict(version=VERSION,firmware_version=VERSION,
        user_scripts_included=True,acceptance_complete=True,clean_data_flash_acceptance_complete=False,files=indexed))
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as output:
        for name in [*indexed,'文件校验.json']:output.write(relative_file(release,name),name)
    with zipfile.ZipFile(archive) as output:
        require(output.testzip() is None and len(output.namelist())==len(indexed)+1 and
            set(output.namelist())==set(indexed)|{'文件校验.json'},'complete ZIP file set/CRC differs')
        for name,item in indexed.items():
            require(output.getinfo(name).file_size==item['bytes'],'ZIP member size differs: '+name)
            with output.open(name) as stream:require(hashlib.file_digest(stream,'sha256').hexdigest()==item['sha256'],'ZIP member digest differs: '+name)
        require(output.read('文件校验.json')==(release/'文件校验.json').read_bytes(),'ZIP manifest differs')
    require(review(stage_path,prepared,expected_sha,image_path,acceptance_path,*source_args)==report,'input changed during complete packaging')
    result={**metadata,'release_created':True,'local_private_only':True,'release':str(release),
        'installer':dict(name=archive.name,sha256=sha(archive),bytes=archive.stat().st_size,members_verified=len(indexed)+1)}
    write_json(verification,result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage-manifest',required=True,type=Path)
    parser.add_argument('--stage-sha',required=True)
    parser.add_argument('--scripts',required=True,type=Path)
    parser.add_argument('--image-manifest',type=Path)
    parser.add_argument('--acceptance-manifest',type=Path)
    parser.add_argument('--public-source',type=Path,help='Audited derived public source bundle; raw private staging is refused')
    parser.add_argument('--public-source-sha',help='Explicit SHA256 of that bundle manifest.json')
    parser.add_argument('--public-source-rebuild',type=Path,help='Passing offline report from rebuilding the exact public bundle')
    parser.add_argument('--public-source-rebuild-sha',help='Explicit SHA256 of the public rebuild report')
    parser.add_argument('--project-source-manifest',type=Path,help='Complete sanitized source snapshot including the verified native source collection')
    parser.add_argument('--project-source-sha',help='Explicit SHA256 of complete source-manifest.json')
    parser.add_argument('--provider-bundle',type=Path,help='Optional exact frozen test3 ZIP; adds five classified research uploads and their full source ZIP')
    parser.add_argument('--provider-bundle-sha',help='Explicit SHA256 of the nominated frozen test3 ZIP')
    parser.add_argument('--plan-dir',type=Path,help='Optional new preparation folder; never a releases directory')
    parser.add_argument('--build',action='store_true',help='Construct the complete PRIVATE local package only after every image/acoustic gate passes')
    args=parser.parse_args()
    if args.plan_dir is not None:
        require(not args.plan_dir.exists(),'never overwrite an earlier plan')
        require(not args.plan_dir.resolve().is_relative_to((ROOT/'build/releases').resolve()),'plan cannot be placed in releases')
    source_args=(args.public_source,args.public_source_sha,args.public_source_rebuild,args.public_source_rebuild_sha,
                 args.project_source_manifest,args.project_source_sha,args.provider_bundle,args.provider_bundle_sha)
    report=review(args.stage_manifest,args.scripts,args.stage_sha,args.image_manifest,args.acceptance_manifest,*source_args)
    if args.plan_dir is not None:
        args.plan_dir.mkdir(parents=True)
        write_json(args.plan_dir/'delivery-review.json',report)
        (args.plan_dir/'GITHUB提交说明.md').write_text(github_handoff(),encoding='utf8',newline='\n')
    if args.build:
        require(not report['blockers'],'--build blocked before EXE/release creation: '+'; '.join(report['blockers']))
        report=construct(report,args.stage_manifest,args.scripts,args.stage_sha,args.image_manifest,args.acceptance_manifest,*source_args)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(2 if report.get('blockers') else 0)
