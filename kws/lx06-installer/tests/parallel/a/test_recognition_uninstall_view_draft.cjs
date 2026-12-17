// HOST ONLY. Joint receipt presentation; no mutation callback or network.
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),os=require('node:os');
const {spawnSync}=require('node:child_process');
const d=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const api=require(path.join(d,'recognition-uninstall-view.js'));
const report=(patch={})=>({fixture_only:true,operation:'uninstall_binding',complete:true,changed:true,
  sync_uncertain:false,cleanup_warning:false,needs_reread:false,cleanup_attempted:true,cleanup_result:0,
  request_result:0,handler_returned:true,settings_removed:true,settings_sync_failed:false,
  binding_snapshots:6,binding_required:true,binding_attempted:true,binding_renamed:true,
  binding_result:0,binding_sync_result:0,binding_release_failed:false,...patch});
const response=(r,status=r.complete?200:503)=>({status,format:'joint',body:JSON.stringify(r)});
const deferred=()=>{let resolve;const promise=new Promise(r=>{resolve=r;});return {promise,resolve};};

test('partial settings removal and binding failure remain separate from request return zero',()=>{
  const raw=report({complete:false,needs_reread:true,binding_renamed:false,binding_result:-1,binding_sync_result:-1});
  const c=api.createController({fixtureOnly:true});assert.equal(c.receive(c.begin(),response(raw)),true);
  const view=c.snapshot();assert.equal(view.phase,'reported');assert.equal(view.observation.report.request_result,0);
  assert.match(dict(view)['设置'],/设置删除/);assert.match(dict(view)['官方绑定'],/未观察到替换提交/);
  assert.match(view.message,/未完成/);
});
function dict(view){return Object.fromEntries(view.observation.rows);}

test('settings fsync uncertainty never claims binding was attempted',()=>{
  const view=api.describe(report({complete:false,needs_reread:true,sync_uncertain:true,settings_sync_failed:true,
    binding_attempted:false,binding_renamed:false,binding_result:-1,binding_sync_result:-1}));
  assert.match(Object.fromEntries(view.rows)['设置'],/已删除.*不确定/);
  assert.match(Object.fromEntries(view.rows)['官方绑定'],/尚未开始/);
});

test('not reviewed and final non-target zero-write observations have distinct descriptions',()=>{
  const rows=[0,6].map(binding_snapshots=>api.describe(report({complete:false,needs_reread:true,binding_snapshots,
    binding_required:false,binding_attempted:false,binding_renamed:false,binding_result:-1,binding_sync_result:-1})));
  assert.match(Object.fromEntries(rows[0].rows)['官方绑定'],/尚未完成/);
  assert.match(Object.fromEntries(rows[1].rows)['官方绑定'],/未要求.*未写/);
});

test('contradictory or incomplete receipts become unknown and cannot reuse an old observation',()=>{
  const bad=[{operation:'uninstall'},{fixture_only:false},{request_result:3},{request_result:1},
    {handler_returned:false},{binding_snapshots:7},{binding_snapshots:5},{binding_snapshots:6.1},
    {binding_required:1},{binding_attempted:false},{binding_renamed:false},{binding_sync_result:2},
    {binding_result:1},{binding_release_failed:true},{settings_sync_failed:true},
    {complete:false},{changed:false},{binding_result:-1},{binding_sync_result:-1},
    {cleanup_result:2**31},{needs_reread:false,sync_uncertain:true}];
  for(const patch of bad){
    const c=api.createController({fixtureOnly:true});c.complete(c.begin(),report());
    assert.equal(c.receive(c.begin(),response(report(patch))),false,JSON.stringify(patch));
    assert.equal(c.snapshot().phase,'unknown');assert.equal(c.snapshot().observation,null);
  }
});

test('status mismatch, legacy, unavailable, malformed, lost and oversized bytes are unknown',()=>{
  for(const r of [{...response(report()),status:503},{...response(report()),format:'legacy'},
    {status:503,format:'joint',body:'{"fixture_result_unavailable":true}'},
    {status:200,format:'joint',body:'{'},{status:200,format:'joint',body:'x'.repeat(4097)}]){
    const c=api.createController({fixtureOnly:true});assert.equal(c.receive(c.begin(),r),false);
    assert.equal(c.snapshot().observation,null);assert.equal(c.snapshot().phase,'unknown');
  }
});

test('readback never rewrites partial/unknown outcome and runs only on explicit request',async()=>{
  for(const unknown of [false,true]){
    let reads=0;const c=api.createController({fixtureOnly:true,readCurrent:async()=>{reads++;return '合成当前状态';}});
    const t=c.begin();assert.equal(await c.read(),false);
    if(unknown)c.lost(t);else c.complete(t,report({complete:false,needs_reread:true}));
    const before=c.snapshot();assert.equal(reads,0);assert.equal(await c.read(),true);
    assert.equal(reads,1);assert.deepEqual(c.snapshot().observation,before.observation);
    assert.equal(c.snapshot().phase,before.phase);assert.equal(c.complete(t,report()),false);
  }
});

test('late read after a new operation or disposal cannot import stale state',async()=>{
  const load=deferred();const c=api.createController({fixtureOnly:true,readCurrent:()=>load.promise});
  c.lost(c.begin());const pending=c.read(),next=c.begin();c.complete(next,report());
  load.resolve('旧状态');assert.equal(await pending,false);assert.equal(c.snapshot().current,null);
  const late=c.begin();c.dispose();assert.equal(c.complete(late,report()),false);
});

test('unknown caller strings are discarded and retained facts are copied',()=>{
  const raw=report({message:'fixture_private',name:'fixture_private',binding:'fixture_private',error:'fixture_private'});
  const c=api.createController({fixtureOnly:true});c.complete(c.begin(),raw);raw.complete=false;
  const view=c.snapshot();view.observation.report.binding_renamed=false;
  assert.equal(c.snapshot().observation.report.complete,true);assert.equal(c.snapshot().observation.report.binding_renamed,true);
  assert.doesNotMatch(JSON.stringify(c.snapshot()),/fixture_private/);
});

test('browser globals use the same controller and require explicit fixture opt-in',()=>{
  const context=vm.createContext({structuredClone});
  for(const name of ['result-view-core.js','uninstall-report-view.js','recognition-uninstall-view.js'])
    vm.runInContext(fs.readFileSync(path.join(d,name),'utf8'),context);
  const a=context.LX06RecognitionUninstallDraft;assert.throws(()=>a.createController(),/fixture_only/);
  const c=a.createController({fixtureOnly:true});assert.equal(c.receive(c.begin(),response(report())),true);
  assert.equal(c.snapshot().observation.report.binding_renamed,true);
  assert.deepEqual(Object.keys(c).sort(),['begin','complete','dispose','lost','read','receive','snapshot']);
});

test('headless Edge renders safe partial facts and explicit read preserves the result',()=>{
  const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';assert.ok(fs.existsSync(edge));
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'lane-a-joint-uninstall-browser-'));
  try{
    for(const name of ['result-view-core.js','uninstall-report-view.js','recognition-uninstall-view.js'])fs.copyFileSync(path.join(d,name),path.join(dir,name));
    const raw=report({complete:false,needs_reread:true,binding_renamed:false,binding_result:-1,binding_sync_result:-1});
    fs.writeFileSync(path.join(dir,'index.html'),`<!doctype html><meta charset="utf-8"><main></main>
      <script src="result-view-core.js"></script><script src="uninstall-report-view.js"></script>
      <script src="recognition-uninstall-view.js"></script><script>
      (async()=>{let reads=0;const root=document.querySelector('main');
        const c=LX06RecognitionUninstallDraft.mount({fixtureOnly:true,root,document,
          readCurrent:async()=>{reads++;return '<img src=x onerror=window.unwanted=1>合成当前状态';}});
        c.receive(c.begin(),${JSON.stringify(response(raw))});const before=c.snapshot();
        root.querySelector('button').click();await Promise.resolve();await Promise.resolve();
        const after=c.snapshot();const ok=reads===1&&after.phase==='reported'&&!after.observation.report.complete&&
          after.observation.report.settings_removed&&!after.observation.report.binding_renamed&&
          JSON.stringify(before.observation)===JSON.stringify(after.observation)&&!root.querySelector('img')&&!window.unwanted;
        document.body.dataset.result=ok?'PASS':'FAIL';
      })();</script>`);
    const result=spawnSync(edge,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
      '--no-default-browser-check',`--user-data-dir=${path.join(dir,'profile')}`,'--virtual-time-budget=2000',
      '--dump-dom',new URL('file:///'+path.join(dir,'index.html').replaceAll('\\','/')).href],{encoding:'utf8',timeout:25000});
    assert.equal(result.status,0,result.stderr);assert.match(result.stdout,/data-result="PASS"/);
    assert.match(result.stdout,/卸载未完成/);assert.match(result.stdout,/未观察到替换提交/);
  }finally{
    const target=path.resolve(dir);assert.ok(target.startsWith(path.resolve(os.tmpdir())+path.sep+'lane-a-joint-uninstall-browser-'));
    try{fs.rmSync(target,{recursive:true,force:true});}catch(_){/* private Edge profile may still be held */}
  }
});
