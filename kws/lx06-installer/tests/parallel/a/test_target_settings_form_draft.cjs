// HOST ONLY. Composition contracts; native validation is tested separately.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const draft=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const {createController}=require(path.join(draft,'target-settings-form.js'));
function fixture(n=1) {
  return {fixture_only:true,runtime_authorized:false,revision:n.toString(16).padStart(64,'0'),
    settings:{fixed_enabled:true,regex_enabled:true,model_enabled:false,
      local:{mode:'regex',connection_id:'',prompt_override:''},official:{mode:'regex',connection_id:'',prompt_override:''}},
    effective:{local:'regex',official:'regex',dispatch:'listen'},
    ctl:{version:1,status:'offline_unverified',runtime_authorized:false,channel:{local:'示例',official:'示例官方'},
      caps:{source:'none',captured_at:null},overridden:[],apps:[{app:'demo',rows:['示例 => pause  ','另一示例 => resume'],
        decoded:[{raw:'示例 => pause  ',phrases:['示例'],op:'pause',params:[]},
          {raw:'另一示例 => resume',phrases:['另一示例'],op:'resume',params:[]}],ops:[],
        start_ms:5000,max_ms:10000,timeout:'resume',bargein:'',exit:'',hangup:''}]}};
}
function report(request) {
  return {fixture_only:true,runtime_authorized:false,revision:request.revision,saveable:true,
    effective:{local:request.changes['local.mode']||'regex',official:'regex',
      dispatch:request.changes['local.mode']==='off'?'direct':'listen'},
    review_status:'observed',complete:false,issues:[{kind:'pronunciation_unchecked',severity:'pending',locations:[]}]};
}
function harness(options={}) {
  const calls=[],state={disk:fixture(),rc:0};let n=1;
  const service={load:async()=>{calls.push(['load']);return structuredClone(state.disk);},
    review:async r=>{calls.push(['review',structuredClone(r)]);return report(r);},
    writeObserved:async r=>{
      calls.push(['write',structuredClone(r)]);
      if(state.lost)throw Error('response lost');
      if(state.rc===0) {
        const next=structuredClone(state.disk);next.revision=(++n).toString(16).padStart(64,'0');
        if(r.changes['local.mode'])next.settings.local.mode=r.changes['local.mode'];
        next.effective=report(r).effective;
        if(r.ctl?.body.values?.['LX06-DEMO-CTL-TIMEOUT'])next.ctl.apps[0].timeout=r.ctl.body.values['LX06-DEMO-CTL-TIMEOUT'];
        if(r.ctl?.action==='ctl-restore')next.ctl.overridden=next.ctl.overridden.filter(k=>!r.ctl.body.keys.includes(k));
        state.disk=next;
      }
      return {fixture_only:true,runtime_authorized:false,rc:state.rc,needs_readback:true,
        view:structuredClone(state.disk),review:report(r)};
    },
    readback:async()=>{calls.push(['readback']);const view=structuredClone(state.disk);
      view.revision=(++n).toString(16).padStart(64,'0');return {fixture_only:true,runtime_authorized:false,view};},
    adoptReadback:async r=>{calls.push(['adopt',r]);return {fixture_only:true,runtime_authorized:false,revision:r.revision};}};
  const codec={encodeRow:async()=>{throw Error('untouched raw must be retained');}};
  return {state,calls,service,codec,c:createController({fixtureOnly:true,service,codec,...options})};
}

test('joint composition retains partial result and both inputs until explicitly adopting observed state',async()=>{
  const h=harness({jointObservation:true}),reader=h.service.readback;
  h.service.readback=async()=>({...await reader(),observation:{binding:2,official_mode:0,official_kws_enabled:1,unbind_required:1}});
  await h.c.load();h.c.recognition.setField('official.mode','off');h.c.ctl.setField('demo','timeout','end');
  h.state.rc=2;assert.equal(await h.c.save(),false);
  assert.equal(h.c.snapshot().recognition.outcome,'unbind_failed');
  assert.match(h.c.snapshot().recognition.message,/设置已保存，解除绑定未完成/);
  assert.equal(h.c.snapshot().ctl.edits['LX06-DEMO-CTL-TIMEOUT'],'end');
  assert.equal(await h.c.save(),false);
  h.state.disk.settings.official.mode='off';h.state.disk.effective.official='off';
  h.state.disk.ctl.apps[0].timeout='end';
  assert.equal(await h.c.readCurrent(),true);
  assert.equal(h.c.snapshot().recognition.readback.observation.unbind_required,1);
  assert.equal(await h.c.adoptReadback(),true);
  assert.equal(h.c.snapshot().recognition.outcome,'unbind_failed');
  assert.equal(h.c.snapshot().recognition.observation.binding,2);
  assert.equal(h.c.snapshot().ctl.dirty,false);
  assert.equal(h.calls.filter(c=>c[0]==='write').length,1);
});

test('joint successful receipt still freezes both editors until readback adoption',async()=>{
  const h=harness({jointObservation:true}),reader=h.service.readback;
  h.service.readback=async()=>({...await reader(),observation:{binding:1,official_mode:1,official_kws_enabled:0,unbind_required:0}});
  await h.c.load();h.c.ctl.setField('demo','timeout','end');assert.equal(await h.c.save(),true);
  assert.equal(h.c.snapshot().recognition.readbackRequired,true);
  assert.equal(await h.c.save(),false);assert.throws(()=>h.c.ctl.setField('demo','timeout','resume'),/unavailable/);
  assert.equal(await h.c.readCurrent(),true);assert.equal(await h.c.adoptReadback(),true);
  assert.equal(h.c.snapshot().recognition.observation.official_kws_enabled,0);
  h.c.ctl.setField('demo','timeout','resume');
});

test('bad joint observation cannot adopt either complete editor or revive a save',async()=>{
  const h=harness({jointObservation:true}),reader=h.service.readback;
  h.service.readback=async()=>({...await reader(),observation:{binding:2,official_mode:0,official_kws_enabled:1,unbind_required:0}});
  await h.c.load();h.c.recognition.setField('local.mode','off');h.c.ctl.setField('demo','timeout','end');
  assert.equal(await h.c.readCurrent(),false);assert.equal(await h.c.adoptReadback(),false);
  assert.equal(h.c.snapshot().recognition.edits['local.mode'],'off');
  assert.equal(h.c.snapshot().ctl.edits['LX06-DEMO-CTL-TIMEOUT'],'end');
  assert.equal(await h.c.save(),false);assert.equal(h.calls.filter(c=>c[0]==='adopt'||c[0]==='write').length,0);
});
test('two editor patches share one review/write body and one explicit read/adopt',async()=>{
  const h=harness();assert.equal(await h.c.load(),true);
  h.c.recognition.setField('local.mode','off');h.c.ctl.setField('demo','timeout','end');
  assert.equal(await h.c.save(),true);
  const checked=h.calls.find(c=>c[0]==='review')[1],written=h.calls.find(c=>c[0]==='write')[1];
  assert.deepEqual(checked,written);assert.deepEqual(checked.changes,{'local.mode':'off'});
  assert.deepEqual(checked.ctl,{action:'ctl-save',body:{version:1,values:{'LX06-DEMO-CTL-TIMEOUT':'end'}}});
  assert.throws(()=>h.c.ctl.setField('demo','timeout','resume'),/unavailable/);
  assert.throws(()=>h.c.recognition.setField('local.mode','regex'),/unavailable/);
  assert.equal(await h.c.save(),false);assert.equal(await h.c.readCurrent(),true);
  assert.equal(await h.c.adoptReadback(),true);
  assert.equal(h.c.snapshot().recognition.view.settings.local.mode,'off');
  assert.equal(h.c.snapshot().ctl.apps[0].timeout,'end');
  assert.deepEqual(h.calls.map(c=>c[0]),['load','review','write','readback','adopt']);
});
test('CTL-only dirty enables shared save and managed child cannot issue independent operations',async()=>{
  const h=harness();await h.c.load();h.c.ctl.setField('demo','timeout','end');
  assert.equal(h.c.snapshot().recognition.dirty,true);
  for(const name of ['load','readCurrent','adoptReadback','preview','save'])assert.equal(await h.c.ctl[name](),false);
  assert.equal(await h.c.ctl.restore('demo'),false);assert.equal(await h.c.save(),true);
  assert.deepEqual(h.calls.map(c=>c[0]),['load','review','write']);
  assert.deepEqual(h.calls[1][1].changes,{});
});
test('recognition-only save omits CTL patch and row reorder preserves exact raw bytes',async()=>{
  const h=harness();await h.c.load();h.c.recognition.setField('local.mode','off');
  assert.equal(await h.c.save(),true);assert.equal('ctl' in h.calls[1][1],false);
  await h.c.readCurrent();await h.c.adoptReadback();h.c.ctl.moveRow('demo',0,1);
  assert.equal(await h.c.preview(),true);
  assert.equal(h.calls.at(-1)[1].ctl.body.values['LX06-DEMO-CTL'],'另一示例 => resume\n示例 => pause  ');
});
test('refused uncertain or lost writes retain both inputs and histories without replay',async()=>{
  for(const rc of [-4,1,'lost']) {
    const h=harness();await h.c.load();h.c.recognition.setField('local.mode','off');
    h.c.ctl.setField('demo','timeout','end');h.state.rc=rc==='lost'?0:rc;h.state.lost=rc==='lost';
    assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().recognition.uncertain,true);
    assert.equal(h.c.snapshot().ctl.edits['LX06-DEMO-CTL-TIMEOUT'],'end');
    assert.equal(h.c.snapshot().recognition.edits['local.mode'],'off');
    assert.equal(await h.c.save(),false);assert.equal(await h.c.preview(),false);
    const outcome=h.c.snapshot().recognition.outcome;
    assert.equal(await h.c.readCurrent(),true);
    assert.equal(h.c.snapshot().ctl.edits['LX06-DEMO-CTL-TIMEOUT'],'end');
    assert.equal(await h.c.adoptReadback(),true);assert.equal(h.c.snapshot().recognition.outcome,outcome);
    assert.equal(h.c.snapshot().ctl.dirty,false);assert.equal(h.calls.filter(c=>c[0]==='write').length,1);
  }
});
test('both forms freeze before async codec and edits during preview discard entire stale request',async()=>{
  for(const saving of [false,true]) {
    const h=harness();await h.c.load();h.c.ctl.editRow('demo',0,{phrases:['示例修改'],op:'pause',params:[]});
    let release;h.codec.encodeRow=()=>new Promise(resolve=>{release=resolve;});
    const pending=saving?h.c.save():h.c.preview();await Promise.resolve();
    if(saving) {
      assert.throws(()=>h.c.ctl.setField('demo','timeout','end'),/unavailable/);
      assert.throws(()=>h.c.recognition.setField('local.mode','off'),/unavailable/);
    } else h.c.ctl.setField('demo','timeout','end');
    release('示例修改 => pause');assert.equal(await pending,saving);
    if(!saving)assert.deepEqual(h.calls.map(c=>c[0]),['load']);
  }
});
test('dispose while encoding prevents later HTTP review or write',async()=>{
  const h=harness();await h.c.load();h.c.ctl.editRow('demo',0,{phrases:['示例'],op:'pause',params:[]});
  let release;h.codec.encodeRow=()=>new Promise(resolve=>{release=resolve;});
  const pending=h.c.save();await Promise.resolve();h.c.dispose();release('示例 => pause');
  assert.equal(await pending,false);assert.deepEqual(h.calls.map(c=>c[0]),['load']);
});
test('late combined preview cannot publish diagnostics over either newer editor',async()=>{
  const h=harness();await h.c.load();let release;
  h.service.review=r=>new Promise(resolve=>{release=()=>resolve(report(r));});
  const pending=h.c.preview();while(!release)await Promise.resolve();
  h.c.recognition.setField('local.mode','off');release();assert.equal(await pending,false);
  assert.equal(h.c.snapshot().ctl.report,null);assert.equal(h.c.snapshot().recognition.report,null);
});
test('failed adoption preserves both editing generations and never writes',async()=>{
  const h=harness();await h.c.load();h.c.recognition.setField('local.mode','off');h.c.ctl.setField('demo','timeout','end');
  await h.c.readCurrent();h.service.adoptReadback=async()=>{throw Error('lost adoption');};
  assert.equal(await h.c.adoptReadback(),false);
  assert.equal(h.c.snapshot().ctl.edits['LX06-DEMO-CTL-TIMEOUT'],'end');
  assert.equal(h.c.snapshot().recognition.edits['local.mode'],'off');
  assert.throws(()=>h.c.ctl.setField('demo','timeout','resume'),/unavailable/);
  assert.equal(h.calls.filter(c=>c[0]==='write').length,0);
});
test('malformed companion readback cannot partially adopt or discard either editor',async()=>{
  const h=harness();await h.c.load();h.c.recognition.setField('local.mode','off');h.c.ctl.setField('demo','timeout','end');
  h.service.readback=async()=>{const view=fixture(9);view.ctl.apps[0].decoded=null;
    return {fixture_only:true,runtime_authorized:false,view};};
  assert.equal(await h.c.readCurrent(),false);assert.equal(await h.c.adoptReadback(),false);
  assert.equal(h.c.snapshot().recognition.view.revision,fixture().revision);
  assert.equal(h.c.snapshot().ctl.edits['LX06-DEMO-CTL-TIMEOUT'],'end');
  assert.equal(h.c.snapshot().recognition.edits['local.mode'],'off');
  assert.equal(h.calls.filter(c=>c[0]==='adopt').length,0);
});

function restorable() {
  const h=harness();h.state.disk.ctl.apps.push({...structuredClone(h.state.disk.ctl.apps[0]),app:'other'});
  h.state.disk.ctl.overridden=['LX06-DEMO-CTL-TIMEOUT','LX06-LOCAL-CHANNEL',
    'LX06-DEMO-CTL-WINDOW-MS','LX06-OTHER-CTL-TIMEOUT','unrelated'];return h;
}
test('restore selections share original action with recognition edits and omit unselected overrides',async()=>{
  const h=restorable();await h.c.load();
  assert.equal(h.c.ctl.setRestore('demo',true),true);assert.equal(h.c.snapshot().recognition.dirty,true);
  h.c.recognition.setField('local.mode','off');assert.equal(await h.c.preview(),true);
  assert.deepEqual(h.calls.at(-1)[1].ctl,{action:'ctl-restore',body:{version:1,
    keys:['LX06-DEMO-CTL-TIMEOUT','LX06-DEMO-CTL-WINDOW-MS']}});
  assert.deepEqual(h.calls.map(c=>c[0]),['load','review']); // selecting/preview never writes
  assert.equal(await h.c.save(),true);
  assert.deepEqual(h.calls.at(-1)[1],h.calls.at(-2)[1]);
  assert.throws(()=>h.c.ctl.setRestore('demo',false),/unavailable/);
  assert.equal(await h.c.readCurrent(),true);assert.equal(await h.c.adoptReadback(),true);
  assert.deepEqual(h.c.snapshot().ctl.view.overridden,['LX06-LOCAL-CHANNEL','LX06-OTHER-CTL-TIMEOUT','unrelated']);
  assert.deepEqual(h.c.snapshot().ctl.restoreGroups,[]);
});
test('multiple restore groups use retained order; cancel all emits no CTL action',async()=>{
  const h=restorable();await h.c.load();
  h.c.ctl.setRestore('other',true);h.c.ctl.setRestore(null,true);h.c.ctl.setRestore('demo',true);
  const snap=h.c.snapshot().ctl;assert.deepEqual(snap.restoreGroups,[null,'demo','other']);
  snap.restoreGroups.length=0;assert.equal(h.c.snapshot().ctl.restoreGroups.length,3);
  await h.c.preview();assert.deepEqual(h.calls.at(-1)[1].ctl.body.keys,
    ['LX06-LOCAL-CHANNEL','LX06-DEMO-CTL-TIMEOUT','LX06-DEMO-CTL-WINDOW-MS','LX06-OTHER-CTL-TIMEOUT']);
  for(const group of [null,'demo','other'])h.c.ctl.setRestore(group,false);
  assert.equal(h.c.snapshot().recognition.dirty,false);assert.equal(await h.c.save(),false);
  await h.c.preview();assert.equal('ctl' in h.calls.at(-1)[1],false);
});
test('restoring and CTL edits never discard each other or synthesize default values',async()=>{
  const h=restorable();await h.c.load();h.c.ctl.setField('other','timeout','end');
  assert.throws(()=>h.c.ctl.setRestore('demo',true),/restore_conflict/);
  assert.equal(h.c.snapshot().ctl.edits['LX06-OTHER-CTL-TIMEOUT'],'end');
  const other=restorable();await other.c.load();other.c.ctl.setRestore('demo',true);
  for(const mutate of [()=>other.c.ctl.setField(null,'local','changed'),
    ()=>other.c.ctl.setField('other','timeout','end'),()=>other.c.ctl.addRow('other'),
    ()=>other.c.ctl.editRow('other',0,{}),()=>other.c.ctl.removeRow('other',0),
    ()=>other.c.ctl.moveRow('other',0,1)])assert.throws(mutate,/restore_conflict/);
  assert.deepEqual(other.c.snapshot().ctl.restoreGroups,['demo']);
  other.c.ctl.setRestore('demo',false);other.c.ctl.setField('other','timeout','end');
  assert.equal(await other.c.save(),true);assert.equal(other.calls.at(-1)[1].ctl.action,'ctl-save');
});
test('dirty raw rows block restore and absent overrides never create a write',async()=>{
  const h=restorable();await h.c.load();h.c.ctl.moveRow('other',0,1);
  assert.throws(()=>h.c.ctl.setRestore('demo',true),/restore_conflict/);
  assert.equal(h.c.snapshot().ctl.apps[1].editing[1].raw,'示例 => pause  ');
  const clean=harness();await clean.c.load();assert.equal(clean.c.ctl.setRestore('demo',true),false);
  assert.equal(clean.c.snapshot().recognition.dirty,false);assert.equal(await clean.c.save(),false);
  assert.throws(()=>clean.c.ctl.setRestore('missing',true),/app/);
  assert.throws(()=>clean.c.ctl.setRestore('demo','true'),/restore_unit/);
  assert.deepEqual(clean.calls.map(c=>c[0]),['load']);
});
test('restore changes invalidate late shared preview; saving locks selection before HTTP',async()=>{
  const h=restorable();await h.c.load();h.c.ctl.setRestore('demo',true);let release;
  h.service.review=r=>new Promise(resolve=>{release=()=>resolve(report(r));});
  const pending=h.c.preview();while(!release)await Promise.resolve();
  h.c.ctl.setRestore('demo',false);release();assert.equal(await pending,false);
  assert.equal(h.c.snapshot().ctl.report,null);assert.equal(h.c.snapshot().recognition.report,null);
  h.c.ctl.setRestore('demo',true);release=null;const save=h.c.save();while(!release)await Promise.resolve();
  assert.throws(()=>h.c.ctl.setRestore(null,true),/unavailable/);release();assert.equal(await save,true);
});
test('refused uncertain lost or unreviewable restore retains choices and never replays',async()=>{
  for(const fault of ['review',-4,1,'lost']) {
    const h=restorable();await h.c.load();h.c.ctl.setRestore('demo',true);
    if(fault==='review')h.service.review=async r=>({...report(r),saveable:false});
    else if(fault==='lost')h.state.lost=true;else h.state.rc=fault;
    assert.equal(await h.c.save(),false);assert.deepEqual(h.c.snapshot().ctl.restoreGroups,['demo']);
    if(fault==='review') {assert.equal(h.calls.filter(c=>c[0]==='write').length,0);continue;}
    assert.equal(await h.c.save(),false);assert.equal(await h.c.preview(),false);
    assert.equal(h.calls.filter(c=>c[0]==='write').length,1);
    assert.equal(await h.c.readCurrent(),true);assert.deepEqual(h.c.snapshot().ctl.restoreGroups,['demo']);
    assert.equal(await h.c.adoptReadback(),true);assert.deepEqual(h.c.snapshot().ctl.restoreGroups,[]);
  }
});
test('real Edge shares save, stages restore checkboxes and freezes both editors until adoption',()=>{
  const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';assert.ok(fs.existsSync(edge));
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'lane-a-target-settings-browser-'));
  try {
    const script=`(async()=>{
      const fixture=${fixture.toString()},report=${report.toString()};let disk=fixture(),writes=0,reads=0,adopts=0,last;
      const service={load:async()=>structuredClone(disk),review:async r=>report(r),
        writeObserved:async r=>{writes++;last=r;disk=fixture(writes+1);disk.settings.local.mode='off';disk.effective=report(r).effective;
          disk.ctl.apps[0].timeout=r.ctl.action==='ctl-restore'?'resume':'end';
          disk.ctl.overridden=r.ctl.action==='ctl-restore'?[]:['LX06-DEMO-CTL-TIMEOUT'];
          return {fixture_only:true,runtime_authorized:false,rc:0,needs_readback:true,view:disk,review:report(r)};},
        readback:async()=>{reads++;disk.revision=fixture(reads+10).revision;
          return {fixture_only:true,runtime_authorized:false,view:disk};},
        adoptReadback:async r=>{adopts++;return {fixture_only:true,runtime_authorized:false,revision:r.revision};}};
      const root=document.getElementById('root'),ui=LX06TargetSettingsFormDraft.mount({root,document,fixtureOnly:true,service,codec:{}});
      if(!await ui.load())throw Error('load');
      const visible=()=>Array.from(root.querySelectorAll('button')).filter(b=>!b.closest('[hidden]'));
      if(visible().filter(b=>b.textContent==='保存修改').length!==1)throw Error('multiple saves');
      const ctlInput=Array.from(root.querySelectorAll('input')).find(n=>n.closest('label')?.textContent.includes('本地通道'));
      const mode=root.querySelector('select[aria-label="识别方式"]');
      ui.controller.recognition.setField('local.mode','off');ui.controller.ctl.setField('demo','timeout','end');
      if(!await ui.controller.save()||writes!==1||!last.ctl||!last.changes['local.mode'])throw Error('combined write');
      if(!ctlInput.disabled||!mode.disabled||Array.from(root.querySelectorAll('input,select,textarea')).some(n=>!n.disabled))throw Error('not frozen');
      if(!await ui.controller.readCurrent()||!await ui.controller.adoptReadback()||reads!==1||adopts!==1)throw Error('read/adopt');
      if(root.querySelector('select[aria-label="识别方式"]').disabled)throw Error('not unlocked');
      if(ui.controller.snapshot().ctl.apps[0].timeout!=='end')throw Error('stale child');
      const restore=()=>root.querySelector('[data-ctl-restore="demo"]');
      const channel=()=>root.querySelector('[aria-label^="本地通道"]');
      if(!root.querySelector('[data-ctl-restore=""]').disabled||restore().disabled)throw Error('override availability');
      restore().click();if(writes!==1||!channel().disabled||restore().disabled)throw Error('restore wrote or froze selection');
      if(!ui.controller.snapshot().recognition.dirty||!root.textContent.includes('共同预览和保存'))throw Error('shared restore dirty');
      restore().click();if(writes!==1||channel().disabled||ui.controller.snapshot().recognition.dirty)throw Error('cancel restore');
      const timeout=root.querySelector('[aria-label="超时行为"]');timeout.value='resume';timeout.dispatchEvent(new Event('change'));
      if(!restore().disabled)throw Error('restore discarded unsaved CTL edit');
      if(!await ui.controller.readCurrent()||!await ui.controller.adoptReadback()||writes!==1)throw Error('discard edit wrote');
      restore().click();if(!await ui.controller.preview()||writes!==1)throw Error('restore preview wrote');
      const sharedSave=visible().find(b=>b.textContent==='保存修改');if(sharedSave.disabled)throw Error('restore save disabled');
      sharedSave.click();for(let n=0;n<50&&!ui.controller.snapshot().recognition.readbackRequired;n++)await Promise.resolve();
      if(writes!==2||last.ctl.action!=='ctl-restore'||last.ctl.body.keys.join()!=='LX06-DEMO-CTL-TIMEOUT')throw Error('restore body '+JSON.stringify({writes,last,message:ui.controller.snapshot().recognition.message}));
      if(!restore().disabled||!channel().disabled)throw Error('restore receipt did not freeze');
      if(!await ui.controller.readCurrent()||!await ui.controller.adoptReadback())throw Error('restore read/adopt');
      if(restore().checked||!restore().disabled||channel().disabled||ui.controller.snapshot().ctl.apps[0].timeout!=='resume')throw Error('restore adoption');
      ui.dispose();document.documentElement.dataset.fixtureResult='passed';
    })().catch(e=>{document.documentElement.dataset.fixtureResult='failed';document.body.append(String(e.stack));});`;
    const file=path.join(dir,'smoke.html');fs.writeFileSync(file,'<!doctype html><div id="root"></div>'+['recognition-form.js','ctl-form.js','target-settings-form.js'].map(n=>'<script>'+fs.readFileSync(path.join(draft,n),'utf8')+'</script>').join('')+'<script>'+script+'</script>');
    const result=spawnSync(edge,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
      '--no-default-browser-check',`--user-data-dir=${path.join(dir,'profile')}`,'--virtual-time-budget=3000',
      '--dump-dom',require('node:url').pathToFileURL(file).href],{encoding:'utf8',timeout:25000,windowsHide:true,maxBuffer:4*1024*1024});
    assert.equal(result.status,0,result.error?.message);assert.match(result.stdout,/data-fixture-result="passed"/);
  } finally {
    const target=path.resolve(dir);assert.ok(target.startsWith(path.resolve(os.tmpdir())+path.sep+'lane-a-target-settings-browser-'));
    try {fs.rmSync(target,{recursive:true,force:true});}catch(_){}
  }
});
