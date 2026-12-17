// LX06_TEST_FIXTURE_ONLY. Existing public owner projection -> read-only views.
'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const d=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const api=require(path.join(d,'current-settings-view.js'));
const presenters=['upload-report-view.js','uninstall-report-view.js'].map(f=>require(path.join(d,f)));
const app=(patch={})=>({app:'demo',rows:['私有说法 => stop'],start_ms:5000,max_ms:10000,
  timeout:'resume',bargein:'私有打断',exit:'私有退出',hangup:'',...patch});
const view=(patch={})=>({version:1,status:'offline_unverified',
  channel:{local:'私有入口',official:'',start_ms:5000,max_ms:10000},
  apps:[app()],overridden:['私有字段'],...patch});
const raw=v=>JSON.stringify(v);
const deferred=()=>{let resolve;const promise=new Promise(r=>{resolve=r;});return {promise,resolve};};

test('adapter is explicit, read-only and accepts only serialized owner output',()=>{
  assert.deepEqual(Object.keys(api).sort(),['createReader','summarize']);
  assert.throws(()=>api.createReader(),/fixture_only/);
  assert.throws(()=>api.createReader({fixtureOnly:true}),/read_callback/);
  for(const v of [view(),null,1,'','{}','[]','null','x'.repeat(8193)]) assert.throws(()=>api.summarize(v));
});
test('summary shows only read-time configuration facts, never raw values or unknown fields',()=>{
  const result=api.summarize(raw(view({token:'synthetic_opaque',message:'synthetic_opaque',
    error:'synthetic_opaque',runtime_authorized:true,ready:true})));
  assert.match(result,/读取时.*快照/);assert.match(result,/运行、同步和设备就绪状态另行核对/);
  assert.match(result,/本地已配置，官方为空/);assert.match(result,/demo：控制行 1/);
  assert.doesNotMatch(result,/私有|synthetic_opaque|已就绪|同步完成|已保存|runtime_authorized/);
});
test('empty legacy channels, no app and disabled rows do not imply runtime state',()=>{
  const v=view({channel:{local:'',official:'',start_ms:1000,max_ms:3000},apps:[],overridden:[]});
  assert.match(api.summarize(raw(v)),/已声明 App：0/);
  v.apps=[app({rows:[],timeout:'end'})];assert.match(api.summarize(raw(v)),/控制行 0.*超时结束/);
});
test('display checks reject malformed public envelopes without interpreting scripts or caps',()=>{
  for(const patch of [{version:2},{status:'online'},{channel:null},{apps:{}},{apps:Array(17).fill(app())},
    {overridden:null},{overridden:Array(129).fill('key')},{overridden:[1]}]) {
    assert.throws(()=>api.summarize(raw(view(patch))));
  }
  for(const patch of [{app:'<img>'},{app:'A'},{app:'a'.repeat(33)},{rows:1},{rows:[null]},
    {start_ms:999},{start_ms:15001},{start_ms:1.1},{max_ms:2999},{max_ms:15001},
    {timeout:'retry'},{bargein:null},{exit:{}},{hangup:0}]) {
    assert.throws(()=>api.summarize(raw(view({apps:[app(patch)]}))));
  }
  assert.throws(()=>api.summarize(raw(view({apps:[app(),app()]}))));
});
test('maximum public app set remains bounded for the existing reader slot',()=>{
  const v=view({apps:Array.from({length:16},(_,i)=>app({app:'a'.repeat(30)+String(i).padStart(2,'0'),
    rows:[],exit:'',bargein:''}))});
  const text=api.summarize(raw(v));assert.ok(text.length<=4096);assert.match(text,/已声明 App：16/);
});
test('each explicit read asks the existing owner once and never uses cached data',async()=>{
  let calls=0;
  const read=api.createReader({fixtureOnly:true,load:async()=>{calls++;return raw(view({apps:[app({rows:Array(calls).fill('a')})]}));}});
  assert.equal(calls,0);assert.match(await read(),/控制行 1/);assert.match(await read(),/控制行 2/);
  assert.equal(calls,2);
});
test('owner refusal and invalid results stay static failures without changing the original outcome',async()=>{
  for(const presenter of presenters) for(const load of [async()=>{throw Error('synthetic_opaque');},
    async()=>({token:'synthetic_opaque'}),async()=>'synthetic_opaque']) {
    const c=presenter.createController({fixtureOnly:true,readCurrent:api.createReader({fixtureOnly:true,load})});
    c.lost(c.begin());const before=c.snapshot();assert.equal(await c.read(),false);
    const after=c.snapshot();assert.deepEqual(after.observation,before.observation);assert.equal(after.phase,before.phase);
    assert.equal(after.current,null);assert.match(after.readMessage,/读取失败/);
    assert.doesNotMatch(JSON.stringify(after),/synthetic_opaque/);
  }
});
test('new operations and disposed views reject late guarded readback without starting another read',async()=>{
  for(const presenter of presenters) for(const action of ['new','close']) {
    const pending=deferred();let calls=0;
    const read=api.createReader({fixtureOnly:true,load:()=>{calls++;return pending.promise;}});
    const c=presenter.createController({fixtureOnly:true,readCurrent:read});
    c.lost(c.begin());const done=c.read();assert.equal(await c.read(),false);
    if(action==='new') c.begin();else c.dispose();
    pending.resolve(raw(view()));assert.equal(await done,false);assert.equal(calls,1);
    assert.equal(c.snapshot().current,null);assert.equal(c.snapshot().reading,false);
  }
});
test('browser global consumes the same serialized public view and static projection',async()=>{
  const context=vm.createContext({});
  vm.runInContext(fs.readFileSync(path.join(d,'current-settings-view.js'),'utf8'),context);
  context.raw=raw(view());
  assert.equal(vm.runInContext('LX06CurrentSettingsDraft.summarize(raw)',context),api.summarize(context.raw));
  assert.equal(await vm.runInContext('LX06CurrentSettingsDraft.createReader({fixtureOnly:true,load:async()=>raw})()',context),
    api.summarize(context.raw));
});
