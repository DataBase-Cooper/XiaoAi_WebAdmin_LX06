// HOST FIXTURE ONLY. Original controller and real Edge DOM; no network listener.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const source=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/ctl-form.js');
const {createController}=require(source);
function fixture() {
  return {version:1,status:'offline_unverified',runtime_authorized:false,channel:{local:'示例',official:''},
    caps:{source:'none',captured_at:null},overridden:[],apps:[{app:'demo',rows:['示例 => pause'],
      decoded:[{raw:'示例 => pause',phrases:['示例'],op:'pause',params:[]}],ops:[],
      start_ms:5000,max_ms:10000,timeout:'resume',bargein:'',exit:'',hangup:''}]};
}
function report(kind='pronunciation_near',severity='warning') {
  return {fixture_only:true,runtime_authorized:false,saveable:severity!=='error',review_status:'observed',
    complete:severity!=='pending',issues:[{kind,severity,locations:[
      {script:'1',app:'0',field:'ctl_rows',row:2,alias:0,branch:1,condition:0}]}]};
}
function harness() {
  const calls=[],state={preview:report(),saved:report('expression_pronunciation_near')};
  const service={load:async()=>fixture(),review:async()=>{calls.push('review');return state.preview;},
    writeObserved:async()=>{calls.push('write');return {fixture_only:true,runtime_authorized:false,
      rc:state.rc??0,needs_readback:true,view:fixture(),review:state.saved};}};
  return {calls,state,service,c:createController({fixtureOnly:true,explicitReadback:true,service,
    codec:{encodeRow:async()=>{throw Error('untouched');}}})};
}
test('pending preview keeps exact editing rows and returns detached diagnostic snapshots',async()=>{
  const h=harness();await h.c.load();h.c.setField('demo','timeout','end');
  h.state.preview=report('pair_analysis_unchecked','pending');
  const before=h.c.snapshot().apps;
  assert.equal(await h.c.preview(),true);assert.equal(h.c.snapshot().report.complete,false);
  assert.deepEqual(h.c.snapshot().apps,before);assert.equal(h.c.snapshot().dirty,true);
  h.c.snapshot().report.issues.length=0;assert.equal(h.c.snapshot().report.issues.length,1);
  assert.deepEqual(h.calls,['review']);
});
test('fresh save diagnostics replace preview diagnostics on confirmed and refused receipts',async()=>{
  for(const rc of [0,-4]) {
    const h=harness();await h.c.load();h.c.setField('demo','timeout','end');h.state.rc=rc;
    h.state.saved=report(rc===0?'expression_pronunciation_near':'protected_name',rc===0?'warning':'error');
    assert.equal(await h.c.save(),rc===0);
    assert.deepEqual(h.c.snapshot().report,h.state.saved);
    assert.equal(h.c.snapshot().writeOutcome.state,rc===0?'saved':'refused');
    assert.equal(await h.c.save(),false);assert.deepEqual(h.calls,['review','write']);
  }
});
test('conflict details survive refusal and edits clear obsolete locations',async()=>{
  const h=harness();await h.c.load();h.c.setField('demo','timeout','end');
  h.state.preview=report('duplicate_phrase','error');
  assert.equal(await h.c.save(),false);assert.deepEqual(h.calls,['review']);
  assert.equal(h.c.snapshot().report.issues[0].kind,'duplicate_phrase');assert.equal(h.c.snapshot().dirty,true);
  h.c.setField('demo','timeout','resume');assert.equal(h.c.snapshot().report,null);
});
test('a late diagnostic preview cannot overwrite a newer edit',async()=>{
  const h=harness();await h.c.load();let release;
  h.service.review=()=>new Promise(resolve=>{release=resolve;});
  const operation=h.c.preview();await Promise.resolve();h.c.setField('demo','timeout','end');
  release(report('duplicate_phrase','error'));assert.equal(await operation,false);
  assert.equal(h.c.snapshot().report,null);assert.equal(h.c.snapshot().edits['LX06-DEMO-CTL-TIMEOUT'],'end');
});
test('real Edge renders scope, branch, pending and unavailable truth without replacing input',()=>{
  const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';assert.ok(fs.existsSync(edge));
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'lane-a-ctl-review-browser-'));
  try {
    const script=`(async()=>{
      const fixture=${fixture.toString()},report=${report.toString()};let current=report('expression_pronunciation_near');
      const root=document.getElementById('root'),service={load:async()=>fixture(),review:async()=>current};
      const ui=LX06CtlFormDraft.mount({root,document,service,codec:{},fixtureOnly:true,explicitReadback:true});
      await ui.load();const input=root.querySelector('input');input.value='保留当前输入';input.dispatchEvent(new Event('input'));
      if(!await ui.controller.preview())throw Error('preview');
      if(!root.textContent.includes('表达式条件读音过近')||!root.textContent.includes('脚本 2 / App 1 / 第3行 / 备选 2 / 条件 1'))throw Error('location');
      if(root.querySelector('input')!==input||input.value!=='保留当前输入')throw Error('overwritten');
      current=report('expression_pronunciation_budget_unchecked','pending');await ui.controller.preview();
      if(!root.textContent.includes('部分检查尚未完成'))throw Error('pending');
      current={saveable:false,complete:false,review_status:'unavailable',issues:[]};await ui.controller.preview();
      if(!root.textContent.includes('空列表不表示没有预警'))throw Error('unavailable');
      current=report('<img src=x onerror=alert(1)>');await ui.controller.preview();
      if(root.querySelector('img')||root.textContent.includes('onerror'))throw Error('injection');
      if(input.value!=='保留当前输入')throw Error('lost');
      ui.dispose();document.documentElement.dataset.fixtureResult='passed';
    })().catch(e=>{document.documentElement.dataset.fixtureResult='failed';document.body.append(String(e));});`;
    const file=path.join(dir,'smoke.html');fs.writeFileSync(file,`<!doctype html><div id="root"></div><script>${fs.readFileSync(source,'utf8')}</script><script>${script}</script>`);
    const result=spawnSync(edge,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
      '--no-default-browser-check',`--user-data-dir=${path.join(dir,'profile')}`,'--virtual-time-budget=3000',
      '--dump-dom',require('node:url').pathToFileURL(file).href],{encoding:'utf8',timeout:25000,windowsHide:true,maxBuffer:4*1024*1024});
    assert.equal(result.status,0,result.error?.message);assert.match(result.stdout,/data-fixture-result="passed"/);
  } finally {
    const target=path.resolve(dir);assert.ok(target.startsWith(path.resolve(os.tmpdir())+path.sep+'lane-a-ctl-review-browser-'));
    try {fs.rmSync(target,{recursive:true,force:true});} catch (_) {/* Edge can retain the profile briefly. */}
  }
});
