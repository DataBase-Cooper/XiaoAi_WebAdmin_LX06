// LX06_TEST_FIXTURE_ONLY. Original keeper projection -> shared read-only view.
'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const d=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const api=require(path.join(d,'current-keeper-view.js'));
const presenters=['upload-report-view.js','uninstall-report-view.js'].map(f=>require(path.join(d,f)));
const raw=(patch={})=>JSON.stringify({fixture_only:true,available:true,safe:false,jobs:1,
  target_present:true,members:0,rss_kb:1234,budget_kb:32768,...patch});
const deferred=()=>{let resolve;const promise=new Promise(r=>{resolve=r;});return {promise,resolve};};

test('reader is explicit and accepts only bounded serialized owner projection',()=>{
  assert.deepEqual(Object.keys(api).sort(),['createReader','summarize']);
  assert.throws(()=>api.createReader(),/fixture_only/);
  assert.throws(()=>api.createReader({fixtureOnly:true}),/read_callback/);
  for(const v of [null,{},1,'','{}','[]','null','x'.repeat(2049),raw({fixture_only:false})]) {
    assert.throws(()=>api.summarize(v));
  }
});
test('zero-member retained job is never called stopped or ready; private fields are excluded',()=>{
  const text=api.summarize(raw({name:'synthetic_private',reason:'synthetic_private',token:'synthetic_private',
    pid:123,uid:61000,ready:true,resident:true,run_authorized:true}));
  assert.match(text,/保留任务：1/);assert.match(text,/成员 0.*运行或停止过程中/);
  assert.match(text,/1234 KiB/);assert.match(text,/常驻登记、绑定、音频及同步结果另行核对/);
  assert.doesNotMatch(text,/synthetic_private|已停净|已启动|已就绪|61000|run_authorized/);
});
test('unavailable ignores ALL stale cache fields and arbitrary diagnostics',()=>{
  const text=api.summarize(raw({available:false,safe:true,jobs:8,target_present:true,members:999,
    rss_kb:4567,budget_kb:9999,reason:'synthetic_private'}));
  assert.match(text,/当前不可读.*状态未知/);assert.doesNotMatch(text,/8|999|4567|已开启|synthetic_private/);
});
test('absence from one snapshot is distinct from release and old operation result',()=>{
  const text=api.summarize(raw({jobs:0,target_present:false}));
  assert.match(text,/未出现在任务快照.*不据此确认所有资源已释放/);
  assert.match(api.summarize(raw({safe:true})),/安全模式：已开启/);
});
test('malformed active projection refuses instead of making runtime assertions',()=>{
  for(const patch of [{available:1},{safe:0},{target_present:1},{jobs:-1},{jobs:9},{jobs:1.1},
    {members:-1},{members:0x100000000},{rss_kb:-1},{rss_kb:Number.MAX_SAFE_INTEGER+1},
    {budget_kb:'32768'},{jobs:0},{target_present:false,members:1}]) {
    assert.throws(()=>api.summarize(raw(patch)));
  }
});
test('maximum numeric projection remains within shared display budget',()=>{
  const text=api.summarize(raw({safe:true,jobs:8,members:0xffffffff,
    rss_kb:Number.MAX_SAFE_INTEGER,budget_kb:Number.MAX_SAFE_INTEGER}));
  assert.ok(text.length<4096);
});
test('each explicit read calls the original owner once without caching or automatic reads',async()=>{
  let calls=0;const read=api.createReader({fixtureOnly:true,load:async()=>{
    calls++;return raw({members:calls});
  }});
  assert.equal(calls,0);assert.match(await read(),/成员 1/);assert.match(await read(),/成员 2/);
  assert.equal(calls,2);
});
test('shared upload and uninstall views keep their original lost result after runtime snapshot',async()=>{
  for(const presenter of presenters) {
    const c=presenter.createController({fixtureOnly:true,
      readCurrent:api.createReader({fixtureOnly:true,load:async()=>raw()})});
    c.lost(c.begin());const old=c.snapshot();assert.equal(await c.read(),true);const next=c.snapshot();
    for(const k of ['phase','observation','http','message']) assert.deepEqual(next[k],old[k]);
    assert.match(next.current.text,/keeper 快照/);assert.equal(next.phase,'unknown');
  }
});
test('keeper snapshot cannot clear existing partial-save or uninstall synchronization warnings',async()=>{
  const reports=[{fixture_only:true,fixture_saved:false,managed_changed:true,sync_uncertain:true,
    cleanup_needs_check:true,needs_reread:true,run_state:2,run_status:409,run_refused:5,
    synthetic_pid_observed:0,resident_attempted:0,resident_result:0,run_executed:false,message:'未完成'},
  {fixture_only:true,operation:'uninstall',complete:false,changed:true,sync_uncertain:true,
    cleanup_warning:true,needs_reread:true,cleanup_attempted:true,cleanup_result:-1}];
  for(let i=0;i<presenters.length;i++) {
    const c=presenters[i].createController({fixtureOnly:true,
      readCurrent:api.createReader({fixtureOnly:true,load:async()=>raw({jobs:0,target_present:false})})});
    assert.equal(c.complete(c.begin(),reports[i]),true);const old=c.snapshot();
    assert.equal(await c.read(),true);const next=c.snapshot();
    assert.deepEqual(next.observation,old.observation);assert.equal(next.observation.report.sync_uncertain,true);
    assert.match(next.current.text,/不据此确认所有资源已释放/);
  }
});
test('owner errors and malformed reads use shared static failure text without diagnostics',async()=>{
  for(const presenter of presenters) for(const load of [async()=>{throw Error('synthetic_private');},
    async()=>raw({jobs:9}),async()=>({token:'synthetic_private'})]) {
    const c=presenter.createController({fixtureOnly:true,readCurrent:api.createReader({fixtureOnly:true,load})});
    c.lost(c.begin());const old=c.snapshot();assert.equal(await c.read(),false);const next=c.snapshot();
    assert.equal(next.current,null);assert.match(next.readMessage,/读取失败/);
    assert.deepEqual(next.observation,old.observation);assert.doesNotMatch(JSON.stringify(next),/synthetic_private/);
  }
});
test('late reads after newer host operation or close cannot update shared views',async()=>{
  for(const presenter of presenters) for(const action of ['new','close']) {
    const pending=deferred();let calls=0;
    const c=presenter.createController({fixtureOnly:true,readCurrent:api.createReader({fixtureOnly:true,
      load:()=>{calls++;return pending.promise;}})});
    c.lost(c.begin());const done=c.read();assert.equal(await c.read(),false);
    if(action==='new') c.begin();else c.dispose();
    pending.resolve(raw());assert.equal(await done,false);assert.equal(calls,1);assert.equal(c.snapshot().current,null);
  }
});
test('browser global and CommonJS produce exactly the same static description',async()=>{
  const context=vm.createContext({raw:raw()});
  vm.runInContext(fs.readFileSync(path.join(d,'current-keeper-view.js'),'utf8'),context);
  assert.equal(vm.runInContext('LX06CurrentKeeperDraft.summarize(raw)',context),api.summarize(context.raw));
  assert.equal(await vm.runInContext('LX06CurrentKeeperDraft.createReader({fixtureOnly:true,load:async()=>raw})()',context),
    api.summarize(context.raw));
});
