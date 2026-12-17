// HOST FIXTURE ONLY: optional complete-target mode of the existing form.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const {spawnSync} = require('node:child_process');
const draft=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const {createController}=require(path.join(draft,'recognition-form.js'));
function fixture() {return {fixture_only:true,runtime_authorized:false,revision:'a'.repeat(64),
  settings:{fixed_enabled:true,regex_enabled:true,model_enabled:false,
    official:{mode:'regex',connection_id:'',prompt_override:''},
    local:{mode:'regex',connection_id:'',prompt_override:''}},
  effective:{local:'regex',official:'regex',dispatch:'listen'}};}
function harness() {
  const state={view:fixture(),rc:0}, calls=[];
  const service={load:async()=>{calls.push('load');return structuredClone(state.view);},
    review:async r=>{calls.push('review');return {fixture_only:true,runtime_authorized:false,
      revision:r.revision,saveable:true,effective:state.view.effective};},
    writeObserved:async()=>{calls.push('write');return {fixture_only:true,runtime_authorized:false,
      rc:state.rc,needs_readback:true,view:structuredClone(state.view)};},
    readback:async()=>{calls.push('readback');return {fixture_only:true,runtime_authorized:false,view:structuredClone(state.view)};},
    adoptReadback:async r=>{calls.push('adopt');return {fixture_only:true,runtime_authorized:false,revision:r.revision};}};
  return {state,calls,service,c:createController({fixtureOnly:true,explicitReadback:true,service})};
}
test('complete target validates explicit flags and joint observation may require readback too',()=>{
  for(const value of [null,1,'true']) assert.throws(()=>createController({fixtureOnly:true,explicitReadback:value}));
  assert.throws(()=>createController({fixtureOnly:true,explicitReadback:true,jointObservation:'true'}));
  const joint=createController({fixtureOnly:true,explicitReadback:true,jointObservation:true});
  assert.equal(joint.snapshot().observation,null);joint.dispose();
});
test('confirmed save blocks further edits until explicit read AND adopt, with outcome retained',async()=>{
  const h=harness();await h.c.load();h.c.setField('local.mode','off');
  assert.equal(await h.c.save(),true);
  let s=h.c.snapshot();assert.equal(s.outcome,'saved');assert.equal(s.uncertain,false);assert.equal(s.readbackRequired,true);
  assert.throws(()=>h.c.setField('local.mode','regex'));assert.throws(()=>h.c.setRestore('local',true));
  assert.equal(await h.c.save(),false);assert.equal(await h.c.preview(),false);
  assert.deepEqual(h.calls,['load','review','write']);
  assert.equal(await h.c.load(),true);assert.equal(await h.c.save(),false);
  assert.equal(h.c.snapshot().observation,null);
  assert.equal(await h.c.adoptReadback(),true);s=h.c.snapshot();
  assert.equal(s.readbackRequired,false);assert.equal(s.uncertain,false);assert.equal(s.outcome,'saved');
  assert.deepEqual(h.calls,['load','review','write','readback','adopt']);
  h.c.setField('local.mode','off');assert.equal(await h.c.save(),true);
});
test('refusal, uncertain commit and lost response preserve original inputs without replay',async()=>{
  for(const rc of [-1,1,'lost']) {
    const h=harness();h.state.rc=rc;await h.c.load();h.c.setField('local.prompt_override','edit kept');
    if(rc==='lost') h.service.writeObserved=async()=>{h.calls.push('write');throw Error('private');};
    assert.equal(await h.c.save(),false);assert.equal(await h.c.save(),false);
    const outcome=h.c.snapshot().outcome;
    assert.equal(outcome,rc===-1?'refused':rc===1?'sync_uncertain':'unknown');
    assert.equal(await h.c.load(),true);assert.deepEqual(h.c.snapshot().edits,{'local.prompt_override':'edit kept'});
    assert.equal(h.c.snapshot().outcome,outcome);assert.equal(await h.c.adoptReadback(),true);
    assert.deepEqual(h.c.snapshot().edits,{});assert.equal(h.c.snapshot().outcome,outcome);
    assert.equal(h.calls.filter(c=>c==='write').length,1);
  }
});
test('missing readback callbacks and invalid envelopes never fall back to legacy load or unlock',async()=>{
  const h=harness();await h.c.load();h.c.setField('local.mode','off');await h.c.save();
  delete h.service.readback;assert.equal(await h.c.load(),false);
  h.service.readback=async()=>({fixture_only:true,runtime_authorized:true,view:fixture()});
  assert.equal(await h.c.load(),false);assert.equal(await h.c.adoptReadback(),false);
  assert.equal(h.calls.filter(c=>c==='load').length,1);assert.equal(h.c.snapshot().readbackRequired,true);
});
test('old receipt shape requires readback and cannot be taken as a new usable editor',async()=>{
  const h=harness();await h.c.load();h.c.setField('local.mode','off');
  h.service.writeObserved=async()=>({fixture_only:true,rc:0,view:fixture()});
  assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().outcome,'unknown');
  assert.equal(h.c.snapshot().uncertain,true);assert.equal(await h.c.save(),false);
});
test('headless Edge mounts existing controls with staged complete-target readback',()=>{
  const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
  assert.ok(fs.existsSync(edge),'Edge required');
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'lane-a-target-form-browser-'));
  try {
    const source=fs.readFileSync(path.join(draft,'recognition-form.js'),'utf8');
    const script=`(async()=>{
      const v=(${fixture.toString()})();let writes=0,reads=0,adopts=0;
      const service={load:async()=>structuredClone(v),review:async r=>({fixture_only:true,runtime_authorized:false,
        revision:r.revision,saveable:true,effective:v.effective}),writeObserved:async()=>{
          writes++;return {fixture_only:true,runtime_authorized:false,rc:0,needs_readback:true,view:structuredClone(v)};},
        readback:async()=>{reads++;return {fixture_only:true,runtime_authorized:false,view:structuredClone(v)};},
        adoptReadback:async r=>{adopts++;return {fixture_only:true,runtime_authorized:false,revision:r.revision};}};
      const root=document.getElementById('root');
      const ui=LX06RecognitionFormDraft.mount({root,document,service,fixtureOnly:true,explicitReadback:true});
      await ui.load();ui.controller.setField('local.mode','off');if(!await ui.controller.save())throw Error('save');
      const button=t=>[...root.querySelectorAll('button')].find(b=>b.textContent===t);
      const save=button('保存修改'),check=button('预览下次唤醒'),adopt=button('采用此次读取并放弃原输入');
      if(!adopt||!adopt.disabled||!save.disabled||!check.disabled||
        [...root.querySelectorAll('input,select,textarea')].some(c=>!c.disabled))throw Error('blocked');
      if(ui.controller.snapshot().uncertain||!root.textContent.includes('设置提交已确认'))throw Error('truth');
      await ui.load();if(adopt.disabled||!check.disabled||writes!==1||reads!==1)throw Error('staged');
      await ui.controller.adoptReadback();if(check.disabled||!adopt.disabled||adopts!==1||writes!==1)throw Error('adopt');
      if(ui.controller.snapshot().outcome!=='saved'||ui.controller.snapshot().observation!==null)throw Error('history');
      document.documentElement.dataset.fixtureResult='passed';
    })().catch(e=>{document.documentElement.dataset.fixtureResult='failed';document.body.append(String(e));});`;
    const file=path.join(dir,'smoke.html');
    fs.writeFileSync(file,`<!doctype html><div id="root"></div><script>${source}</script><script>${script}</script>`);
    const result=spawnSync(edge,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
      '--no-default-browser-check',`--user-data-dir=${path.join(dir,'profile')}`,'--virtual-time-budget=2000',
      '--dump-dom',require('node:url').pathToFileURL(file).href],{encoding:'utf8',timeout:25000,windowsHide:true,maxBuffer:4*1024*1024});
    assert.equal(result.status,0,result.error?.message);assert.match(result.stdout,/data-fixture-result="passed"/);
  } finally {
    const target=path.resolve(dir);assert.ok(target.startsWith(path.resolve(os.tmpdir())+path.sep+'lane-a-target-form-browser-'));
    try{fs.rmSync(target,{recursive:true,force:true});}catch(_){/* Edge profile may still be held. */}
  }
});
