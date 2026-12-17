// LX06_TEST_FIXTURE_ONLY. Owner callbacks are injected, never network services.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const {spawnSync} = require('node:child_process');
const draft = path.resolve(__dirname, '../../../../../docs/plan/parallel-evidence/a/settings-draft');
const {createController, mount} = require(path.join(draft, 'recognition-form.js'));
const clone = structuredClone;
function fixture() {
  return {fixture_only:true, runtime_authorized:false, revision:'a'.repeat(64),
    settings:{fixed_enabled:true, regex_enabled:true, model_enabled:false,
      official:{mode:'regex', connection_id:'old-official', prompt_override:'Official prompt'},
      local:{mode:'regex', connection_id:'old-local', prompt_override:'Local prompt'}},
    effective:{local:'regex', official:'regex', dispatch:'listen'}};
}
function harness(options = {}) {
  const state = {view:fixture(), saveable:true, rc:0, ...options}, calls = [];
  const service = {
    load:async () => {calls.push(['load']); return clone(state.view);},
    review:async req => {calls.push(['review', clone(req)]); return {fixture_only:true,
      runtime_authorized:false, revision:req.revision, saveable:state.saveable, effective:clone(state.view.effective)};},
    writeObserved:async req => {calls.push(['write', clone(req)]); return {fixture_only:true, rc:state.rc, view:clone(state.view)};}
  };
  return {state, calls, service, c:createController({fixtureOnly:true, service})};
}
const deferred = () => {let resolve, reject;const promise = new Promise((a,b) => {resolve=a;reject=b;});return {promise,resolve,reject};};
const writableCalls = h => h.calls.filter(c => c[0] !== 'load');
test('fixture guards reject accidental production use', () => {
  assert.throws(() => createController(), /fixture_only/);assert.throws(() => mount(), /fixture_only/);
});
test('load and untouched save never write or normalize legacy data', async () => {
  const h=harness();assert.equal(await h.c.load(),true);assert.equal(await h.c.save(),false);
  assert.equal(h.c.snapshot().dirty,false);assert.deepEqual(writableCalls(h),[]);
});
test('only dirty controls are sent and reverting removes the patch', async () => {
  const h=harness();await h.c.load();h.c.setField('local.mode','off');h.c.setField('fixed_enabled',false);
  h.c.setField('fixed_enabled',true);await h.c.save();
  const expected={revision:'a'.repeat(64),changes:{'local.mode':'off'}};
  assert.deepEqual(writableCalls(h),[['review',expected],['write',expected]]);
});
test('official and local edits keep archived connection/prompt values independent', async () => {
  const h=harness();await h.c.load();h.c.setField('official.prompt_override','');h.c.setField('local.mode','off');
  const s=h.c.snapshot();assert.equal(s.view.settings.official.connection_id,'old-official');
  assert.equal(s.view.settings.local.prompt_override,'Local prompt');
  await h.c.save();assert.deepEqual(h.calls.at(-1)[1].changes,{'official.prompt_override':'','local.mode':'off'});
});
test('dispatch, hidden arrays and unknown keys cannot be edited', async () => {
  const h=harness();await h.c.load();
  for(const [key,value] of [['wake_dispatch','listen'],['local.wake_dispatch','direct'],['model_understanding',{}],
    ['local.mode.extra','off'],['__proto__',{}],['local.mode','direct'],['fixed_enabled',1],['local.connection_id',null]])
    assert.throws(() => h.c.setField(key,value),/field/);
  assert.equal(h.c.snapshot().dirty,false);
});
test('only allowlisted display fields survive load and snapshots are detached', async () => {
  const h=harness();const opaque='PRIVATE_FIXTURE';h.state.view.raw_record=opaque;h.state.view.settings.local.secret=opaque;
  h.state.view.effective.token=opaque;await h.c.load();
  const s=h.c.snapshot();assert.doesNotMatch(JSON.stringify(s),/PRIVATE_FIXTURE/);
  s.view.settings.local.mode='off';assert.equal(h.c.snapshot().view.settings.local.mode,'regex');
});
test('invalid or authorized views fail without discarding previous edits', async () => {
  const h=harness();await h.c.load();h.c.setField('local.mode','off');
  for(const edit of [v=>v.runtime_authorized=true,v=>v.fixture_only=false,v=>v.revision='bad',
    v=>v.settings.fixed_enabled=1,v=>v.effective.dispatch='direct',v=>delete v.settings.local]) {
    h.state.view=fixture();edit(h.state.view);assert.equal(await h.c.load(),false);
    assert.deepEqual(h.c.snapshot().edits,{'local.mode':'off'});
  }
});
test('preview never saves and only trusts owner effective output', async () => {
  const h=harness();await h.c.load();h.c.setField('local.mode','regex');h.c.setField('official.mode','off');
  h.state.view.effective={local:'off',official:'off',dispatch:'direct'};
  assert.equal(await h.c.preview(),true);assert.equal(h.c.snapshot().report.effective.dispatch,'direct');
  assert.deepEqual(writableCalls(h).map(c=>c[0]),['review']);
});
test('owner rejects invalid combinations and half model configuration without writes', async () => {
  const h=harness({saveable:false});await h.c.load();h.c.setField('local.mode','model');
  assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().dirty,true);
  assert.deepEqual(writableCalls(h).map(c=>c[0]),['review']);
});
test('reports must match source revision, strict bool and unprivileged marker', async () => {
  const h=harness();await h.c.load();h.c.setField('local.mode','off');
  for(const extra of [{revision:'b'.repeat(64)},{saveable:1},{runtime_authorized:true},{fixture_only:false},
    {effective:{local:'off',official:'off',dispatch:'listen'}}]) {
    h.service.review=async req=>({fixture_only:true,runtime_authorized:false,revision:req.revision,saveable:true,
      effective:clone(h.state.view.effective),...extra});
    assert.equal(await h.c.save(),false);
  }
  assert.equal(h.calls.filter(c=>c[0]==='write').length,0);
});
test('failed preview forgets the previous successful report and hides private errors', async () => {
  const h=harness();await h.c.load();assert.equal(await h.c.preview(),true);
  h.service.review=async()=>{throw Error('PRIVATE_FIXTURE');};assert.equal(await h.c.preview(),false);
  assert.equal(h.c.snapshot().report,null);assert.doesNotMatch(JSON.stringify(h.c.snapshot()),/PRIVATE_FIXTURE/);
});
test('out of order previews of the same edit retain only the newest report', async () => {
  const h=harness(),a=deferred(),b=deferred();await h.c.load();let n=0;
  h.service.review=()=>++n===1?a.promise:b.promise;const first=h.c.preview(),second=h.c.preview();
  const r={fixture_only:true,runtime_authorized:false,revision:'a'.repeat(64),saveable:true,effective:fixture().effective};
  b.resolve(r);assert.equal(await second,true);a.resolve({...r,saveable:false});assert.equal(await first,false);
  assert.equal(h.c.snapshot().report.saveable,true);
});
test('edit during preview discards stale report', async () => {
  const h=harness(),d=deferred();await h.c.load();h.service.review=()=>d.promise;
  const pending=h.c.preview();h.c.setField('local.mode','off');
  d.resolve({fixture_only:true,runtime_authorized:false,revision:'a'.repeat(64),saveable:true,effective:fixture().effective});
  assert.equal(await pending,false);assert.equal(h.c.snapshot().report,null);
});
test('load supersedes an in flight preview', async () => {
  const h=harness(),d=deferred();await h.c.load();h.service.review=()=>d.promise;const pending=h.c.preview();
  await h.c.load();d.reject(Error('PRIVATE_FIXTURE'));assert.equal(await pending,false);
  assert.equal(h.c.snapshot().report,null);assert.match(h.c.snapshot().message,/已读取/);
});
test('save checks afresh and serializes before calling owners', async () => {
  const h=harness(),d=deferred();await h.c.load();h.c.setField('local.mode','off');await h.c.preview();
  h.service.review=()=>d.promise;const first=h.c.save();assert.equal(h.c.snapshot().busy,true);
  assert.equal(await h.c.save(),false);assert.equal(await h.c.load(),false);
  assert.throws(()=>h.c.setField('local.mode','regex'),/unavailable/);
  d.resolve({fixture_only:true,runtime_authorized:false,revision:'a'.repeat(64),saveable:true,effective:fixture().effective});
  assert.equal(await first,true);assert.equal(h.calls.filter(c=>c[0]==='write').length,1);
});
test('owner cannot mutate the request later sent to writer', async () => {
  const h=harness();await h.c.load();h.c.setField('local.mode','off');
  h.service.review=async req=>{req.changes['local.mode']='model';return {fixture_only:true,runtime_authorized:false,
    revision:req.revision,saveable:true,effective:fixture().effective};};
  assert.equal(await h.c.save(),true);assert.equal(h.calls.at(-1)[1].changes['local.mode'],'off');
});
test('dispose during review prevents write and late notification', async () => {
  const h=harness(),d=deferred();await h.c.load();h.c.setField('local.mode','off');h.service.review=()=>d.promise;
  const pending=h.c.save();h.c.dispose();d.resolve({fixture_only:true,runtime_authorized:false,
    revision:'a'.repeat(64),saveable:true,effective:fixture().effective});
  assert.equal(await pending,false);assert.equal(h.calls.filter(c=>c[0]==='write').length,0);
});
test('dispose during load ignores the late view', async () => {
  const h=harness(),d=deferred();h.service.load=()=>d.promise;const pending=h.c.load();h.c.dispose();
  d.resolve(fixture());assert.equal(await pending,false);assert.equal(h.c.snapshot().view,null);
});
test('native refusals and sync uncertainty never retry and preserve input', async () => {
  for(const rc of [-4,-3,-2,-1,1]) {
    const h=harness({rc});await h.c.load();h.c.setField('local.mode','off');
    assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().outcome,rc===1?'sync_uncertain':'refused');
    assert.equal(h.c.snapshot().uncertain,true);assert.equal(await h.c.save(),false);
    assert.throws(()=>h.c.setField('local.mode','model'),/unavailable/);
    assert.deepEqual(h.c.snapshot().edits,{'local.mode':'off'});
    await h.c.load();assert.equal(h.c.snapshot().uncertain,false);
    assert.equal(h.c.snapshot().outcome,rc===1?'sync_uncertain':'refused');
    assert.equal(h.calls.filter(c=>c[0]==='write').length,1);
  }
});
test('lost or malformed commit receipt becomes unknown, including malformed saved view', async () => {
  for(const receipt of [null,{fixture_only:true,rc:true},{fixture_only:true,rc:9},
    {fixture_only:true,rc:0,view:{...fixture(),runtime_authorized:true}}]) {
    const h=harness();await h.c.load();h.c.setField('local.mode','off');h.service.writeObserved=async()=>receipt;
    assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().outcome,'unknown');
    assert.equal(h.c.snapshot().uncertain,true);assert.equal(await h.c.save(),false);
  }
});
test('write error is private and old writer is never a fallback', async () => {
  const h=harness();await h.c.load();h.c.setField('local.mode','off');let fallback=0;
  h.service.write=async()=>fallback++;h.service.writeObserved=async()=>{throw Error('PRIVATE_FIXTURE');};
  assert.equal(await h.c.save(),false);assert.equal(fallback,0);assert.equal(h.c.snapshot().outcome,'unknown');
  assert.doesNotMatch(JSON.stringify(h.c.snapshot()),/PRIVATE_FIXTURE/);
});
test('missing observed writer fails before a commit, with no fallback', async () => {
  const h=harness();await h.c.load();h.c.setField('local.mode','off');delete h.service.writeObserved;
  assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().uncertain,false);
});
test('late commit completion after dispose never installs a view or retries', async () => {
  const h=harness(),d=deferred();await h.c.load();h.c.setField('local.mode','off');let writes=0;
  h.service.writeObserved=()=>{writes++;return d.promise;};const pending=h.c.save();await Promise.resolve();
  h.c.dispose();d.resolve({fixture_only:true,rc:0,view:fixture()});assert.equal(await pending,false);assert.equal(writes,1);
  assert.equal(h.c.snapshot().outcome,null);assert.equal(h.c.snapshot().dirty,true);
});
test('load view getter disposal cannot install or publish a late view', async () => {
  const h=harness(),v=fixture();let notifications=0;
  const c=createController({fixtureOnly:true,service:h.service,changed:()=>notifications++});
  Object.defineProperty(v,'revision',{enumerable:true,get(){c.dispose();return 'a'.repeat(64);}});
  h.service.load=async()=>v;assert.equal(await c.load(),false);
  assert.equal(c.snapshot().view,null);assert.equal(notifications,1);
});
test('review getters disposing preview or save cannot publish or reach writer', async () => {
  for(const method of ['preview','save']) {
    const h=harness();await h.c.load();h.c.setField('local.mode','off');
    const r={fixture_only:true,runtime_authorized:false,revision:'a'.repeat(64),effective:fixture().effective};
    Object.defineProperty(r,'saveable',{enumerable:true,get(){h.c.dispose();return true;}});
    h.service.review=async()=>r;assert.equal(await h.c[method](),false);
    assert.equal(h.c.snapshot().report,null);assert.equal(h.calls.filter(c=>c[0]==='write').length,0);
  }
});
test('owner method getters cannot call a loader/reviewer/writer after disposal', async () => {
  for(const property of ['load','review','writeObserved']) {
    const h=harness();let calls=0;
    if(property!=='load'){await h.c.load();h.c.setField('local.mode','off');}
    Object.defineProperty(h.service,property,{get(){h.c.dispose();return async()=>{calls++;return fixture();};}});
    assert.equal(await h.c[property==='load'?'load':'save'](),false);assert.equal(calls,0);
  }
});
test('receipt getter disposal cannot install a saved view after write completes', async () => {
  const h=harness();await h.c.load();h.c.setField('local.mode','off');
  const receipt={fixture_only:true,rc:0};Object.defineProperty(receipt,'view',{
    enumerable:true,get(){h.c.dispose();return fixture();}});
  h.service.writeObserved=async()=>receipt;assert.equal(await h.c.save(),false);
  assert.equal(h.c.snapshot().outcome,null);assert.equal(h.c.snapshot().dirty,true);
});

test('restore-only request carries selected units and never copies loaded defaults', async () => {
  const h=harness();await h.c.load();h.c.setRestore('local',true);
  assert.equal(h.c.snapshot().dirty,true);assert.deepEqual(h.c.snapshot().edits,{});
  assert.equal(h.c.snapshot().report,null);assert.equal(await h.c.preview(),true);
  assert.equal(await h.c.save(),true);
  const body={revision:'a'.repeat(64),changes:{},restore:['local']};
  assert.deepEqual(writableCalls(h),[['review',body],['review',body],['write',body]]);
  assert.deepEqual(h.c.snapshot().restore,[]);assert.equal(h.c.snapshot().dirty,false);
});

test('restore units are explicit, canonical and separate from channel edits', async () => {
  const h=harness();await h.c.load();h.c.setRestore('local',true);h.c.setRestore('fixed_enabled',true);
  h.c.setRestore('local',true);h.c.setField('official.prompt_override','Other input');
  for(const [unit,value] of [['all',true],['local.mode',true],['__proto__',true],['local',1]])
    assert.throws(()=>h.c.setRestore(unit,value),/restore_unit/);
  const s=h.c.snapshot();s.restore.push('official');
  assert.deepEqual(h.c.snapshot().restore,['fixed_enabled','local']);await h.c.save();
  assert.deepEqual(h.calls.at(-1)[1],{revision:'a'.repeat(64),
    changes:{'official.prompt_override':'Other input'},restore:['fixed_enabled','local']});
});

test('restore and dirty edits of the same unit refuse without losing either input', async () => {
  const h=harness();await h.c.load();h.c.setField('local.prompt_override','Unsent input');
  assert.throws(()=>h.c.setRestore('local',true),/restore_conflict/);
  assert.deepEqual(h.c.snapshot().edits,{'local.prompt_override':'Unsent input'});
  assert.deepEqual(h.c.snapshot().restore,[]);
  h.c.setRestore('official',true);
  assert.throws(()=>h.c.setField('official.mode','off'),/restore_conflict/);
  assert.deepEqual(h.c.snapshot().restore,['official']);
  h.c.setRestore('official',false);h.c.setField('official.mode','off');
  assert.equal(h.c.snapshot().edits['official.mode'],'off');
});

test('cancelling restore retains the loaded fields and removes the restore-only write', async () => {
  const h=harness();await h.c.load();h.c.setRestore('local',true);h.c.setRestore('local',false);
  assert.equal(h.c.snapshot().dirty,false);assert.equal(await h.c.save(),false);
  assert.equal(h.c.snapshot().view.settings.local.connection_id,'old-local');
  assert.deepEqual(writableCalls(h),[]);
});

test('restoration uses only reviewed effective state and never assumes default mode', async () => {
  const h=harness();await h.c.load();h.c.setRestore('local',true);
  assert.equal(h.c.snapshot().report,null);
  h.state.view.effective={local:'off',official:'regex',dispatch:'direct'};
  assert.equal(await h.c.preview(),true);assert.equal(h.c.snapshot().report.effective.dispatch,'direct');
  assert.equal(h.c.snapshot().view.settings.local.mode,'regex');
});

test('restore selection or cancellation invalidates a pending preview', async () => {
  for(const selected of [true,false]) {
    const h=harness(),d=deferred();await h.c.load();h.c.setRestore('local',!selected);
    h.service.review=()=>d.promise;const pending=h.c.preview();h.c.setRestore('local',selected);
    d.resolve({fixture_only:true,runtime_authorized:false,revision:'a'.repeat(64),saveable:true,effective:fixture().effective});
    assert.equal(await pending,false);assert.equal(h.c.snapshot().report,null);
    assert.deepEqual(h.c.snapshot().restore,selected?['local']:[]);
  }
});

test('restore-only native refusal and uncertainty require readback without losing selection', async () => {
  for(const rc of [-4,-3,-2,-1,1]) {
    const h=harness({rc});await h.c.load();h.c.setRestore('local',true);
    assert.equal(await h.c.save(),false);assert.deepEqual(h.c.snapshot().restore,['local']);
    assert.throws(()=>h.c.setRestore('local',false),/unavailable/);
    assert.equal(await h.c.save(),false);assert.equal(h.calls.filter(c=>c[0]==='write').length,1);
    await h.c.load();assert.deepEqual(h.c.snapshot().restore,[]);
    assert.equal(h.c.snapshot().outcome,rc===1?'sync_uncertain':'refused');
  }
});

test('rejected restore preview keeps selection with zero writes', async () => {
  const h=harness({saveable:false});await h.c.load();h.c.setRestore('model_enabled',true);
  assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().uncertain,false);
  assert.deepEqual(h.c.snapshot().restore,['model_enabled']);
  assert.equal(h.calls.filter(c=>c[0]==='write').length,0);
});

test('review cannot mutate selected restore units later sent to writer', async () => {
  const h=harness();await h.c.load();h.c.setRestore('local',true);
  h.service.review=async req=>{req.restore.push('official');return {fixture_only:true,runtime_authorized:false,
    revision:req.revision,saveable:true,effective:fixture().effective};};
  assert.equal(await h.c.save(),true);assert.deepEqual(h.calls.at(-1)[1].restore,['local']);
});

test('restore edits cannot enter during save or after disposal', async () => {
  const h=harness(),d=deferred();await h.c.load();h.c.setRestore('local',true);
  h.service.review=()=>d.promise;const pending=h.c.save();
  assert.throws(()=>h.c.setRestore('official',true),/unavailable/);h.c.dispose();
  assert.throws(()=>h.c.setRestore('local',false),/unavailable/);
  d.resolve({fixture_only:true,runtime_authorized:false,revision:'a'.repeat(64),saveable:true,effective:fixture().effective});
  assert.equal(await pending,false);assert.equal(h.calls.filter(c=>c[0]==='write').length,0);
});
test('headless Edge uses real controls, owner-effect preview and safe text rendering', () => {
  const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
  assert.ok(fs.existsSync(edge),'Edge is required for real DOM verification');
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'lane-a-recognition-browser-'));
  try {
    const html=fs.readFileSync(path.join(draft,'recognition-form.html'),'utf8');
    const source=fs.readFileSync(path.join(draft,'recognition-form.js'),'utf8');
    const script=`(async()=>{
        const v=(${fixture.toString()})();let writes=0,reviews=0;
        v.settings.local.prompt_override='<img src=x onerror=alert(1)>';
        const service={load:async()=>structuredClone(v),review:async req=>{
          reviews++;return {fixture_only:true,runtime_authorized:false,revision:req.revision,saveable:true,
            effective:{local:'off',official:'regex',dispatch:'direct'}};},writeObserved:async()=>{writes++;throw Error('PRIVATE_FIXTURE');}};
        const root=document.getElementById('recognition-form');
        const ui=LX06RecognitionFormDraft.mount({root,document,service,fixtureOnly:true});await ui.load();
        const groups=[...root.querySelectorAll('fieldset')],local=groups[2],official=groups[1];
        if(local.querySelector('textarea').value!==v.settings.local.prompt_override||root.querySelector('img'))throw Error('text');
        const control=local.querySelector('select');control.value='off';control.dispatchEvent(new Event('change'));
        await Promise.resolve();await Promise.resolve();
        if(ui.controller.snapshot().edits['local.mode']!=='off'||official.querySelector('select').value!=='regex')throw Error('independent');
        if(!root.textContent.includes('下次本地唤醒将直接进入脚本，不再等待第二句'))throw Error('preview');
        if(root.querySelectorAll('select').length!==2||root.textContent.includes('wake_dispatch'))throw Error('derived');
        const before=local.querySelector('textarea');before.value='编辑保留';before.dispatchEvent(new Event('input'));
        await Promise.resolve();await ui.controller.save();
        if(writes!==1||!before.disabled||!ui.controller.snapshot().uncertain||root.textContent.includes('PRIVATE_FIXTURE'))throw Error('uncertain');
        await ui.load();if(before.disabled||!root.textContent.includes('上次保存结果未知'))throw Error('reload');
        if(reviews<3)throw Error('owner');
        const restore=local.querySelector('input[aria-label="恢复本地启动指令识别设置默认"]');
        if(!restore||root.querySelectorAll('input[aria-label^="恢复"]').length!==5)throw Error('restore_controls');
        before.value='未保存输入';before.dispatchEvent(new Event('input'));
        if(!restore.disabled)throw Error('restore_dirty_conflict');
        before.value=v.settings.local.prompt_override;before.dispatchEvent(new Event('input'));
        if(restore.disabled)throw Error('restore_revert');
        restore.checked=true;restore.dispatchEvent(new Event('change'));await Promise.resolve();await Promise.resolve();
        if(!before.disabled||!control.disabled||official.querySelector('select').disabled||!restore.checked)throw Error('restore_scope');
        if(ui.controller.snapshot().restore.join()!=='local'||writes!==1)throw Error('restore_stage');
        restore.checked=false;restore.dispatchEvent(new Event('change'));
        if(before.disabled||control.disabled||before.value!==v.settings.local.prompt_override)throw Error('restore_cancel');
        document.documentElement.dataset.fixtureResult='passed';
      })().catch(()=>{document.documentElement.dataset.fixtureResult='failed';});`;
    const file=path.join(dir,'smoke.html');
    fs.writeFileSync(file,html.replace('<script src="recognition-form.js"></script>',`<script>${source}</script><script>${script}</script>`));
    const result=spawnSync(edge,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
      '--no-default-browser-check',`--user-data-dir=${path.join(dir,'profile')}`,'--virtual-time-budget=2000',
      '--dump-dom',require('node:url').pathToFileURL(file).href],{encoding:'utf8',timeout:25000,windowsHide:true,maxBuffer:4*1024*1024});
    assert.equal(result.status,0,result.error?.message||'Edge failed');
    assert.match(result.stdout,/data-fixture-result="passed"/);assert.doesNotMatch(result.stdout,/data-fixture-result="failed"/);
  } finally {
    const target=path.resolve(dir),prefix=path.resolve(os.tmpdir())+path.sep+'lane-a-recognition-browser-';
    assert.ok(target.startsWith(prefix));try{fs.rmSync(target,{recursive:true,force:true});}catch(_){/* Edge may still release the private profile. */}
  }
});
