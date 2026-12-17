// LX06_TEST_FIXTURE_ONLY. Read-only DOM and ticket checks; no network.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const d=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const api=require(path.join(d,'uninstall-report-view.js'));
const upload=require(path.join(d,'upload-report-view.js'));
const report=(patch={})=>({fixture_only:true,operation:'uninstall',complete:true,changed:true,
  sync_uncertain:false,cleanup_warning:false,needs_reread:false,cleanup_attempted:true,cleanup_result:0,...patch});
const response=(raw,status=200,format='legacy')=>({status,body:JSON.stringify(raw),format});
const deferred=()=>{ let resolve; const promise=new Promise(r=>{resolve=r;}); return {promise,resolve}; };
class E {
  constructor(tag) { this.tag=tag; this.children=[]; this.events={}; this.attributes={}; this.text=''; }
  set innerHTML(_) { throw Error('unsafe_html'); }
  set textContent(text) { this.text=String(text); this.children=[]; }
  get textContent() { return this.text+this.children.map(c=>c.textContent).join(''); }
  append(...n) { this.children.push(...n); }
  replaceChildren(...n) { this.text=''; this.children=n; }
  setAttribute(k,v) { this.attributes[k]=v; }
  addEventListener(k,f) { this.events[k]=f; }
  all() { return [this,...this.children.flatMap(c=>c.all())]; }
  click() { return this.disabled ? false : this.events.click?.(); }
}
function dom(readCurrent) {
  const root=new E('main');
  const c=api.mount({fixtureOnly:true,root,document:{createElement:t=>new E(t)},readCurrent});
  return {root,c,button:root.all().find(n=>n.tag==='button')};
}

test('uninstall fixture has only read-only lifecycle entry points and rejects unguarded hosts',()=>{
  assert.throws(()=>api.createController(),/fixture_only/); assert.throws(()=>api.mount(),/fixture_only/);
  const c=api.createController({fixtureOnly:true});
  assert.deepEqual(Object.keys(c).sort(),['begin','complete','dispose','lost','read','receive','snapshot']);
  assert.deepEqual(Object.keys(api).sort(),['createController','describe','mount']);
});
test('shared lifecycle preserves operation-specific text in every state and DOM',async()=>{
  for(const [which,word] of [[api,'卸载'],[upload,'上传']]) {
    const c=which.createController({fixtureOnly:true,readCurrent:async()=>'当前状态'});
    assert.match(c.snapshot().message,new RegExp(word));
    const t=c.begin(); assert.match(c.snapshot().message,new RegExp(word));
    c.lost(t); assert.match(c.snapshot().message,new RegExp(word));
    await c.read(); assert.match(c.snapshot().readMessage,new RegExp(word));
  }
  const h=dom(); assert.match(h.root.textContent,/卸载结果/);
  assert.doesNotMatch(h.root.textContent,/上传|补运行/);
});
test('completion, actual file changes, synchronization and cleanup stay separate',()=>{
  const v=api.describe(report({sync_uncertain:true,cleanup_warning:true,needs_reread:true}));
  assert.equal(v.rows[0][1],'原卸载步骤已完成');
  assert.match(v.report.message,/清理结果待核对/); assert.match(v.rows[2][1],/同步结果不确定/);
  assert.equal(v.rows[3][1],'清理结果待核对');
});
test('partial deletion never becomes completion or automatic recovery advice',()=>{
  const v=api.describe(report({complete:false,needs_reread:true}));
  assert.match(v.report.message,/卸载未完成；已发生文件变更/);
  assert.doesNotMatch(JSON.stringify(v),/重试|重启|回滚/);
});
test('zero flags assert only observations and do not promise absence or durability',()=>{
  const v=api.describe(report({changed:false,cleanup_attempted:false}));
  assert.match(v.rows[1][1],/尚未观察.*外部操作情况另核对/);
  assert.match(v.rows[2][1],/未验证掉电持久性/); assert.equal(v.rows[4][1],'尚未观察到调用');
});
test('declared cleanup not attempted, absent, synthetic success and failure are distinct',()=>{
  const rows=[api.describe(report({cleanup_attempted:false})),...[-1,0,1,2].map(cleanup_result=>
    api.describe(report({cleanup_result,cleanup_warning:cleanup_result<0,needs_reread:cleanup_result<0})))];
  assert.equal(new Set(rows.map(v=>v.rows[4][1])).size,5);
  assert.match(rows[3].rows[4][1],/合成清理.*设备状态未验/);
});
test('private or arbitrary report text is dropped and static diagnosis is rebuilt',()=>{
  const c=api.createController({fixtureOnly:true});
  const raw=report({message:'synthetic_private',error:'synthetic_private',name:'synthetic_private'});
  c.complete(c.begin(),raw); raw.changed=false; const snap=c.snapshot(); snap.observation.report.complete=false;
  assert.equal(c.snapshot().observation.report.complete,true);
  assert.equal(c.snapshot().observation.report.changed,true);
  assert.doesNotMatch(JSON.stringify(c.snapshot()),/synthetic_private/);
});
test('malformed summaries and inconsistent required reread flags become unknown',()=>{
  for(const patch of [{fixture_only:false},{operation:'upload'},{complete:1},{changed:null},
    {sync_uncertain:true},{cleanup_warning:true},{complete:false},{cleanup_result:1.1},
    {cleanup_result:2**31},{cleanup_result:-(2**31)-1},{cleanup_attempted:false,cleanup_result:1}]) {
    const c=api.createController({fixtureOnly:true});
    assert.equal(c.complete(c.begin(),report(patch)),false); assert.equal(c.snapshot().phase,'unknown');
  }
});
test('upload and uninstall cannot accept each other private report types',()=>{
  const u=upload.createController({fixtureOnly:true}); assert.equal(u.complete(u.begin(),report()),false);
  const c=api.createController({fixtureOnly:true});
  assert.equal(c.complete(c.begin(),{fixture_only:true,run_executed:false,fixture_saved:true}),false);
});
test('ticket identity and single consumption reject stale, cloned and duplicate outcomes',()=>{
  const c=api.createController({fixtureOnly:true}),t=c.begin(); assert.equal(c.begin(),null);
  assert.equal(c.complete({...t},report()),false); assert.equal(c.lost({}),false);
  assert.equal(c.complete(t,report()),true); const before=c.snapshot();
  assert.equal(c.complete(t,report({complete:false})),false); assert.equal(c.lost(t),false);
  assert.deepEqual(c.snapshot(),before);
});
test('direct report getters cannot overwrite retired, new or closed operations',()=>{
  for(const which of [api,upload]) for(const action of ['lost','new','close']) {
    const c=which.createController({fixtureOnly:true}),t=c.begin();
    const raw=which===api ? report() : {fixture_saved:true,managed_changed:true,sync_uncertain:false,
      cleanup_needs_check:false,needs_reread:false,run_executed:false,run_state:0,run_status:0,
      run_refused:0,synthetic_pid_observed:0,resident_attempted:0,resident_result:0,message:'保存已完成'};
    Object.defineProperty(raw,'fixture_only',{get(){
      if(action==='close') c.dispose(); else {c.lost(t);if(action==='new')c.begin();} return true;
    }});
    assert.equal(c.complete(t,raw),false);
    assert.equal(c.snapshot().phase,action==='close'?'closed':action==='new'?'pending':'unknown');
    assert.equal(c.snapshot().observation,null);
  }
});
test('only public static projection of legacy success and pending is shown',()=>{
  for(const [body,kind] of [[{ok:true,running:0,cleanup:1,note:'synthetic_private'},'legacy'],
    [{ok:true,pending:true,note:'synthetic_private'},'pending']]) {
    const c=api.createController({fixtureOnly:true}); assert.equal(c.receive(c.begin(),response(body)),true);
    assert.equal(c.snapshot().http.kind,kind); assert.equal(c.snapshot().phase,'unknown');
    assert.equal(c.snapshot().observation,null); assert.doesNotMatch(JSON.stringify(c.snapshot()),/synthetic_private/);
  }
});
test('original error and errno never become private diagnostics or retry suggestions',()=>{
  for(const status of [400,401,403,409,500,503,507,599]) {
    const c=api.createController({fixtureOnly:true});
    assert.equal(c.receive(c.begin(),response({ok:false,error:'synthetic_private 重启',errno:5},status)),true);
    assert.equal(c.snapshot().http.kind,'error'); assert.equal(c.snapshot().phase,'unknown');
    assert.doesNotMatch(JSON.stringify(c.snapshot()),/synthetic_private|重启|重试/);
  }
});
test('bad envelopes, wrong statuses and cross-operation report bodies are refused',()=>{
  for(const r of [response({ok:true,running:1,cleanup:0}),response({ok:true,running:0,cleanup:2}),
    response({ok:true,pending:false}),response(report(),503,'report'),response(report(),200,'guess'),
    {status:200,body:'{',format:'report'},response([],200),{status:200,body:'x'.repeat(16385),format:'legacy'},
    response({...report(),operation:'upload'},200,'report')]) {
    const c=api.createController({fixtureOnly:true}); assert.equal(c.receive(c.begin(),r),false);
    assert.equal(c.snapshot().phase,'unknown'); assert.equal(c.snapshot().http,null);
  }
});
test('private fixture envelope preserves summary and shares the completion ticket',()=>{
  const c=api.createController({fixtureOnly:true}),t=c.begin();
  assert.equal(c.receive(t,response(report(),200,'report')),true);
  assert.equal(c.snapshot().phase,'reported'); assert.equal(c.complete(t,report()),false);
  assert.equal(c.receive(t,response({ok:true,pending:true})),false);
});
test('host response getters retiring the operation cannot publish stale results',()=>{
  const c=api.createController({fixtureOnly:true}),t=c.begin();
  const r={body:'{"ok":true,"pending":true}',format:'legacy',get status(){c.lost(t);c.begin();return 200;}};
  assert.equal(c.receive(t,r),false); assert.equal(c.snapshot().phase,'pending'); assert.equal(c.snapshot().http,null);
});
test('lost response stays unknown after explicit read without calling an uninstall owner',async()=>{
  let calls=0; const c=api.createController({fixtureOnly:true,readCurrent:async()=>{calls++;return '当前不存在';}});
  const t=c.begin(); c.lost(t); const before=c.snapshot(); assert.equal(await c.read(),true);
  assert.equal(c.snapshot().phase,'unknown'); assert.equal(c.snapshot().observation,null);
  assert.equal(c.snapshot().message,before.message); assert.equal(calls,1);
});
test('readback cannot erase uncertainty, warnings or original pending response',async()=>{
  for(const raw of [response(report({sync_uncertain:true,cleanup_warning:true,needs_reread:true}),200,'report'),
    response({ok:true,pending:true})]) {
    const c=api.createController({fixtureOnly:true,readCurrent:async()=>'当前状态'});
    c.receive(c.begin(),raw); const before=c.snapshot(); await c.read();
    assert.deepEqual(c.snapshot().observation,before.observation); assert.deepEqual(c.snapshot().http,before.http);
  }
});
test('old reads retain one slot until settled and cannot overwrite a newer operation',async()=>{
  const d=deferred(); let calls=0;
  const c=api.createController({fixtureOnly:true,readCurrent:()=>{calls++;return d.promise;}});
  c.complete(c.begin(),report()); const reading=c.read(); const next=c.begin(); c.lost(next);
  assert.equal(await c.read(),false); d.resolve('旧读回'); assert.equal(await reading,false);
  assert.equal(c.snapshot().current,null); assert.equal(c.snapshot().reading,false); assert.equal(calls,1);
});
test('read notification that closes or supersedes its operation cannot call the owner',async()=>{
  for(const action of ['close','new']) {
    let c,calls=0;
    c=api.createController({fixtureOnly:true,readCurrent:()=>{calls++;return '不应读取';},changed:view=>{
      if(view.reading&&view.phase==='idle') { if(action==='close') c.dispose(); else c.begin(); }
    }});
    assert.equal(await c.read(),false); assert.equal(calls,0); assert.equal(c.snapshot().reading,false);
  }
});
test('read failure and non-public values stay bounded without leaking exceptions',async()=>{
  for(const value of [{private:'synthetic_private'},null,'x'.repeat(4097)]) {
    const c=api.createController({fixtureOnly:true,readCurrent:async()=>value});
    c.complete(c.begin(),report()); assert.equal(await c.read(),false); assert.equal(c.snapshot().current,null);
    assert.equal(c.snapshot().observation.report.complete,true);
  }
  const c=api.createController({fixtureOnly:true,readCurrent:()=>{throw Error('synthetic_private');}});
  assert.equal(await c.read(),false); assert.doesNotMatch(JSON.stringify(c.snapshot()),/synthetic_private/);
});
test('dispose retires pending responses and reads without cancellation or rollback',async()=>{
  const d=deferred(),c=api.createController({fixtureOnly:true,readCurrent:()=>d.promise});
  const p=c.read(); c.dispose(); d.resolve('迟到'); assert.equal(await p,false);
  assert.equal(c.begin(),null); assert.equal(c.complete({},report()),false);
  assert.equal(c.receive({},response(report(),200,'report')),false); assert.equal(c.snapshot().phase,'closed');
});
test('DOM has one stable read button, safe text, separate flags and no destructive action',async()=>{
  const h=dom(async()=>'<img src=x onerror=fixture()>'),button=h.button;
  h.c.complete(h.c.begin(),report({sync_uncertain:true,cleanup_warning:true,needs_reread:true}));
  assert.match(h.root.textContent,/卸载.*原卸载步骤已完成.*同步结果不确定.*清理结果待核对/);
  await button.click(); assert.match(h.root.textContent,/<img src=x onerror=fixture\(\)>/);
  assert.equal(h.root.all().filter(n=>n.tag==='button').length,1);
  assert.equal(h.root.all().some(n=>['img','script'].includes(n.tag)),false);
  const next=h.c.begin(); assert.equal(button.disabled,true); h.c.lost(next);
  assert.equal(h.root.all().find(n=>n.tag==='button'),button);
  assert.equal(h.root.all().filter(n=>n.attributes.role==='status').length,1);
  h.c.dispose(); assert.equal(h.root.children.length,0);
});
test('missing reader is disabled and browser files do not auto-mount or import services',async()=>{
  const h=dom(); assert.equal(h.button.disabled,true); assert.equal(await h.c.read(),false);
  const html=fs.readFileSync(path.join(d,'uninstall-report-view.html'),'utf8');
  assert.deepEqual([...html.matchAll(/<script src="([^"]+)"/g)].map(m=>m[1]),
    ['current-settings-view.js','current-keeper-view.js','current-readback-sources.js',
      'result-view-core.js','uninstall-report-view.js']);
  assert.match(html,/width=device-width/); assert.match(html,/overflow-wrap:anywhere/);
  assert.doesNotMatch(html,/https?:|onload=|onclick=|\.mount\(/);
  for(const name of ['result-view-core.js','uninstall-report-view.js'])
    assert.doesNotMatch(fs.readFileSync(path.join(d,name),'utf8'),/\b(fetch|XMLHttpRequest|WebSocket|localStorage|setInterval|setTimeout)\b/);
});
test('browser globals consume the same C report shape without CommonJS',()=>{
  const context=vm.createContext({structuredClone});
  for(const name of ['result-view-core.js','uninstall-report-view.js']) vm.runInContext(fs.readFileSync(path.join(d,name),'utf8'),context);
  const c=context.LX06UninstallReportDraft.createController({fixtureOnly:true});
  assert.equal(c.complete(c.begin(),report()),true); assert.equal(c.snapshot().observation.report.complete,true);
  assert.equal(context.fetch,undefined); assert.equal(context.module,undefined);
});
