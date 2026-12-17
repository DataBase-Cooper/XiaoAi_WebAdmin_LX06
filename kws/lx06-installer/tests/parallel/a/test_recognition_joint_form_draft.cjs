// LX06_TEST_FIXTURE_ONLY: opt-in joint readback consumer, no network/storage.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const {spawnSync} = require('node:child_process');
const draft = path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const {createController, mount} = require(path.join(draft,'recognition-form.js'));
function fixture(revision='a',official='regex') {
  return {fixture_only:true,runtime_authorized:false,revision:revision.repeat(64),
    settings:{fixed_enabled:true,regex_enabled:true,model_enabled:false,
      official:{mode:official,connection_id:'',prompt_override:''},local:{mode:'regex',connection_id:'',prompt_override:''}},
    effective:{local:'regex',official,dispatch:'listen'}};
}
function observed(binding=2, official_mode=0) {
  return {fixture_only:true,runtime_authorized:false,view:fixture('b',['off','regex','model'][official_mode]),
    observation:{binding,official_mode,official_kws_enabled:1,unbind_required:Number(binding===2&&official_mode===0)}};
}
function harness(rc=2) {
  const calls=[];const state={readback:observed(),rc};
  const service={load:async()=>{calls.push('load');return fixture();},
    review:async r=>{calls.push('review');return {fixture_only:true,runtime_authorized:false,
      revision:r.revision,saveable:true,effective:fixture().effective};},
    writeObserved:async()=>{calls.push('write');return {fixture_only:true,rc:state.rc,view:fixture('c','off')};},
    readback:async()=>{calls.push('readback');return structuredClone(state.readback);},
    adoptReadback:async r=>{calls.push('adopt');return {fixture_only:true,runtime_authorized:false,revision:r.revision};}};
  return {calls,state,service,c:createController({fixtureOnly:true,jointObservation:true,service})};
}
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b;});return {resolve,reject,promise};};

test('joint mode requires explicit boolean and still requires fixture authorization',()=>{
  assert.throws(()=>createController({fixtureOnly:true,jointObservation:1}),/joint_option/);
  assert.throws(()=>createController({jointObservation:true}),/fixture_only/);
});
test('partial unbind receipt freezes old edits without claiming no change or retrying',async()=>{
  const h=harness();await h.c.load();h.c.setField('official.mode','off');h.c.setRestore('local',true);
  assert.equal(await h.c.save(),false);const s=h.c.snapshot();
  assert.equal(s.outcome,'unbind_failed');assert.match(s.message,/设置已保存/);assert.equal(s.uncertain,true);
  assert.equal(await h.c.save(),false);assert.equal(h.calls.filter(k=>k==='write').length,1);
  assert.deepEqual(s.edits,{'official.mode':'off'});assert.deepEqual(s.restore,['local']);
});
test('readback stages a detached observation and leaves edits, restore, and historical outcome intact',async()=>{
  const h=harness();await h.c.load();h.c.setField('official.mode','off');h.c.setRestore('local',true);await h.c.save();
  assert.equal(await h.c.load(),true);const s=h.c.snapshot();
  assert.equal(s.view.revision,'a'.repeat(64));assert.equal(s.readback.view.revision,'b'.repeat(64));
  assert.equal(s.uncertain,true);assert.equal(s.outcome,'unbind_failed');assert.deepEqual(s.restore,['local']);
  assert.deepEqual(s.edits,{'official.mode':'off'});assert.equal(await h.c.save(),false);
  s.readback.view.settings.official.mode='regex';s.readback.observation.binding=1;
  assert.equal(h.c.snapshot().readback.observation.binding,2);assert.equal(h.calls.filter(k=>k==='load').length,1);
  assert.equal(h.calls.filter(k=>k==='write').length,1);assert.equal(h.calls.includes('adopt'),false);
});
test('explicit adopt discards edits without saving or upgrading earlier partial outcome',async()=>{
  const h=harness();await h.c.load();h.c.setField('official.mode','off');await h.c.save();await h.c.load();
  assert.equal(await h.c.adoptReadback(),true);const s=h.c.snapshot();
  assert.equal(s.uncertain,false);assert.equal(s.dirty,false);assert.deepEqual(s.restore,[]);
  assert.equal(s.view.revision,'b'.repeat(64));assert.equal(s.view.effective.official,'off');
  assert.equal(s.observation.unbind_required,1);assert.equal(s.outcome,'unbind_failed');
  assert.equal(await h.c.save(),false);assert.equal(await h.c.adoptReadback(),false);
  assert.equal(h.calls.filter(k=>k==='write').length,1);
});
test('sync uncertainty and response loss stay distinct from a fresh empty binding observation',async()=>{
  for(const rc of [1,'lost']) {
    const h=harness(rc);await h.c.load();h.c.setField('official.mode','off');
    if(rc==='lost')h.service.writeObserved=async()=>{h.calls.push('write');throw Error('private');};
    await h.c.save();h.state.readback=observed(1);await h.c.load();await h.c.adoptReadback();
    assert.equal(h.c.snapshot().outcome,rc===1?'sync_uncertain':'unknown');
    assert.equal(h.c.snapshot().observation.binding,1);assert.equal(h.calls.filter(k=>k==='write').length,1);
  }
});
test('all four binding states and independent KWS switch validate without exposing extra fields',async()=>{
  for(let binding=0;binding<4;binding++)for(const official_mode of [0,1,2]) {
    const h=harness();await h.c.load();h.state.readback=observed(binding,official_mode);
    h.state.readback.observation.official_kws_enabled=0;h.state.readback.observation.private_id='PRIVATE';
    assert.equal(await h.c.load(),true);assert.equal(h.c.snapshot().readback.observation.binding,binding);
    assert.doesNotMatch(JSON.stringify(h.c.snapshot()),/PRIVATE/);
  }
});
test('inconsistent types or semantics refuse the entire observation, without partial install',async()=>{
  const mutations=[r=>r.observation.binding=true,r=>r.observation.binding=4,r=>r.observation.official_mode='0',
    r=>r.observation.official_kws_enabled=false,r=>r.observation.unbind_required=0,
    r=>r.observation.official_mode=1,r=>r.view.runtime_authorized=true,r=>r.runtime_authorized=true,
    r=>r.view.revision='bad',r=>r.observation=null];
  for(const mutate of mutations) {
    const h=harness();await h.c.load();h.c.setField('official.mode','off');mutate(h.state.readback);
    assert.equal(await h.c.load(),false);const s=h.c.snapshot();
    assert.equal(s.readback,null);assert.equal(s.view.revision,'a'.repeat(64));assert.equal(s.uncertain,true);
    assert.deepEqual(s.edits,{'official.mode':'off'});assert.equal(h.calls.includes('write'),false);
  }
});
test('new read invalidates a pending preview and blocks save/edits while observing',async()=>{
  const h=harness(),p=deferred(),r=deferred();await h.c.load();h.c.setField('official.mode','off');
  h.service.review=()=>p.promise;const preview=h.c.preview();h.service.readback=()=>r.promise;const reading=h.c.load();
  assert.equal(await h.c.save(),false);assert.equal(await h.c.load(),false);assert.equal(await h.c.adoptReadback(),false);
  assert.throws(()=>h.c.setRestore('local',true),/unavailable/);
  p.resolve({fixture_only:true,runtime_authorized:false,revision:'a'.repeat(64),saveable:true,effective:fixture().effective});
  assert.equal(await preview,false);r.resolve(observed());assert.equal(await reading,true);assert.equal(h.c.snapshot().report,null);
});
test('failed replacement read never leaves an old candidate available to adopt',async()=>{
  const h=harness();await h.c.load();await h.c.load();h.service.readback=async()=>{throw Error('PRIVATE');};
  assert.equal(await h.c.load(),false);assert.equal(await h.c.adoptReadback(),false);assert.equal(h.c.snapshot().readback,null);
  assert.doesNotMatch(JSON.stringify(h.c.snapshot()),/PRIVATE/);assert.equal(h.calls.includes('adopt'),false);
});
test('malformed or lost adoption acknowledgment retains old input and requires another read',async()=>{
  for(const result of [null,{fixture_only:true,runtime_authorized:false,revision:'c'.repeat(64)},'lost']) {
    const h=harness();await h.c.load();h.c.setField('official.mode','off');await h.c.load();
    h.service.adoptReadback=async()=>{if(result==='lost')throw Error('PRIVATE');return result;};
    assert.equal(await h.c.adoptReadback(),false);const s=h.c.snapshot();
    assert.equal(s.readback,null);assert.equal(s.uncertain,true);assert.equal(s.view.revision,'a'.repeat(64));
    assert.deepEqual(s.edits,{'official.mode':'off'});assert.equal(await h.c.save(),false);
  }
});
test('dispose during readback or adoption ignores late results and never saves',async()=>{
  for(const method of ['readback','adoptReadback']) {
    const h=harness(),d=deferred();await h.c.load();if(method==='adoptReadback')await h.c.load();
    h.service[method]=()=>d.promise;const pending=method==='readback'?h.c.load():h.c.adoptReadback();h.c.dispose();
    d.resolve(method==='readback'?observed():{fixture_only:true,runtime_authorized:false,revision:'b'.repeat(64)});
    assert.equal(await pending,false);assert.equal(h.c.snapshot().view.revision,'a'.repeat(64));assert.equal(h.calls.includes('write'),false);
  }
});
test('service getters and returned getters cannot publish or call after disposal',async()=>{
  for(const method of ['readback','adoptReadback'])for(const getter of [false,true]) {
    const h=harness();await h.c.load();if(method==='adoptReadback')await h.c.load();let calls=0;
    const raw=method==='readback'?observed():{fixture_only:true,runtime_authorized:false,revision:'b'.repeat(64)};
    if(getter) {
      Object.defineProperty(raw,'fixture_only',{enumerable:true,get(){h.c.dispose();return true;}});
      h.service[method]=async()=>raw;
    } else Object.defineProperty(h.service,method,{get(){h.c.dispose();return async()=>{calls++;return raw;};}});
    assert.equal(await h.c[method==='readback'?'load':'adoptReadback'](),false);
    assert.equal(calls,0);assert.equal(h.c.snapshot().view.revision,'a'.repeat(64));
  }
});
test('missing joint callbacks never fall back to old load or write',async()=>{
  const h=harness();await h.c.load();delete h.service.readback;
  assert.equal(await h.c.load(),false);assert.equal(h.calls.filter(k=>k==='load').length,1);
  h.service.readback=async()=>observed();await h.c.load();delete h.service.adoptReadback;
  assert.equal(await h.c.adoptReadback(),false);assert.equal(h.calls.includes('write'),false);
});
test('new explicit edit after adoption saves once and retires stale observation',async()=>{
  const h=harness(0);await h.c.load();await h.c.load();await h.c.adoptReadback();h.c.setField('local.mode','off');
  assert.equal(await h.c.save(),true);assert.equal(h.c.snapshot().observation,null);
  assert.equal(h.c.snapshot().outcome,'saved');assert.equal(h.calls.filter(k=>k==='write').length,1);
});
test('headless Edge real buttons stage, display, adopt, and preserve unsaved inputs safely',()=>{
  const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';assert.ok(fs.existsSync(edge));
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'lane-a-joint-form-browser-'));
  try {
    const html=fs.readFileSync(path.join(draft,'recognition-form.html'),'utf8');
    const source=fs.readFileSync(path.join(draft,'recognition-form.js'),'utf8');
    const script=`(async()=>{
      const fixture=(${fixture.toString()}),observed=(${observed.toString()});let writes=0,reads=0,adopts=0;
      const service={load:async()=>fixture(),review:async r=>({fixture_only:true,runtime_authorized:false,
        revision:r.revision,saveable:true,effective:fixture().effective}),writeObserved:async()=>{writes++;return {fixture_only:true,rc:2};},
        readback:async()=>{reads++;const r=observed();r.observation.private_id='<img src=x onerror=alert(1)>';return r;},
        adoptReadback:async r=>{adopts++;return {fixture_only:true,runtime_authorized:false,revision:r.revision};}};
      const root=document.getElementById('recognition-form');const ui=LX06RecognitionFormDraft.mount({root,document,service,
        fixtureOnly:true,jointObservation:true});await ui.load();
      const button=text=>[...root.querySelectorAll('button')].find(b=>b.textContent===text);
      const settle=async()=>{for(let i=0;i<8;i++)await Promise.resolve();};
      const official=root.querySelectorAll('fieldset')[1].querySelector('select');official.value='off';official.dispatchEvent(new Event('change'));
      const local=root.querySelectorAll('fieldset')[2].querySelector('textarea');local.value='未保存输入';local.dispatchEvent(new Event('input'));
      await settle();button('保存修改').click();await settle();
      if(writes!==1||!ui.controller.snapshot().uncertain||!root.textContent.includes('设置已保存，解除绑定未完成'))throw Error('partial');
      button('读取当前状态').click();await settle();
      const adopt=button('采用此次读取并放弃原输入');
      if(reads!==1||adopt.disabled||!official.disabled||official.value!=='off'||local.value!=='未保存输入'||!root.textContent.includes('绑定仍指向本脚本'))throw Error('stage');
      if(!root.textContent.includes('存在待核对的残留绑定')||root.querySelector('img'))throw Error('safe_text');
      adopt.click();await settle();
      if(adopts!==1||official.disabled||local.value!==''||ui.controller.snapshot().dirty||writes!==1||!root.textContent.includes('上次设置已保存'))throw Error('adopt');
      if(!button('保存修改').disabled||!adopt.disabled||!root.textContent.includes('不证明上次请求成功或掉电持久性'))throw Error('truth');
      document.documentElement.dataset.fixtureResult='passed';
    })().catch(()=>{document.documentElement.dataset.fixtureResult='failed';});`;
    const file=path.join(dir,'smoke.html');
    fs.writeFileSync(file,html.replace('<script src="recognition-form.js"></script>',`<script>${source}</script><script>${script}</script>`));
    const result=spawnSync(edge,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
      '--no-default-browser-check',`--user-data-dir=${path.join(dir,'profile')}`,'--virtual-time-budget=2000',
      '--dump-dom',require('node:url').pathToFileURL(file).href],{encoding:'utf8',timeout:25000,windowsHide:true,maxBuffer:4*1024*1024});
    assert.equal(result.status,0,result.error?.message);assert.match(result.stdout,/data-fixture-result="passed"/);
  } finally {
    const target=path.resolve(dir);assert.ok(target.startsWith(path.resolve(os.tmpdir())+path.sep+'lane-a-joint-form-browser-'));
    try{fs.rmSync(target,{recursive:true,force:true});}catch(_){/* private Edge profile may still be held */}
  }
});
