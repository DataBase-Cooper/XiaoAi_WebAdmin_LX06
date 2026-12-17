// LX06_TEST_FIXTURE_ONLY. Explicit public sources share one original read slot.
'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const d=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const api=require(path.join(d,'current-readback-sources.js'));
const presenters=['upload-report-view.js','uninstall-report-view.js'].map(f=>require(path.join(d,f)));
const settings=JSON.stringify({version:1,status:'offline_unverified',
  channel:{local:'synthetic_private',official:'',start_ms:5000,max_ms:10000},apps:[],overridden:[]});
const keeper=JSON.stringify({fixture_only:true,available:true,safe:false,jobs:1,
  target_present:true,members:0,rss_kb:1234,budget_kb:32768,reason:'synthetic_private'});
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b;});return {promise,resolve,reject};};
function options(patch={}) {
  return {fixtureOnly:true,loadSettings:async()=>settings,loadKeeper:async()=>keeper,...patch};
}
const original=c=>Object.fromEntries(['phase','revision','observation','http','message'].map(k=>[k,c.snapshot()[k]]));
function reported(c,i) {
  const report=i===0 ? {fixture_only:true,fixture_saved:false,managed_changed:true,sync_uncertain:true,
    cleanup_needs_check:true,needs_reread:true,run_executed:false,run_state:2,run_status:409,
    run_refused:5,synthetic_pid_observed:0,resident_attempted:0,resident_result:0,message:'未完成'} :
    {fixture_only:true,operation:'uninstall',complete:false,changed:true,sync_uncertain:true,
      cleanup_warning:true,needs_reread:true,cleanup_attempted:true,cleanup_result:-1};
  assert.equal(c.complete(c.begin(),report),true);
}

test('fixed sources require fixture and both owner callbacks; construction does no reads',()=>{
  assert.deepEqual(Object.keys(api),['createSources']);
  assert.throws(()=>api.createSources(),/fixture_only/);
  for(const patch of [{loadSettings:undefined},{loadKeeper:undefined},{loadKeeper:true}])
    assert.throws(()=>api.createSources(options(patch)),/read_callback/);
  let calls=0;const sources=api.createSources(options({loadSettings:()=>{calls++;},loadKeeper:()=>{calls++;}}));
  assert.equal(calls,0);assert.equal(Object.isFrozen(sources),true);
  assert.deepEqual(sources.map(s=>[s.id,s.label]),[['settings','有效配置'],['keeper','keeper 状态']]);
  assert.ok(sources.every(Object.isFrozen));
});

test('source configuration rejects ambiguous readers, duplicates and missing callbacks',()=>{
  for(const presenter of presenters) {
    const good=api.createSources(options());
    for(const readSources of [null,{},[],Array(9).fill(good[0]),[good[0],good[0]],
      [{id:'bad id',label:'x',readCurrent:()=>''}],[{id:'a',label:'',readCurrent:()=>''}],
      [{id:'a',label:'a',readCurrent:1}], [null]])
      assert.throws(()=>presenter.createController({fixtureOnly:true,readSources}),/read_sources/);
    assert.throws(()=>presenter.createController({fixtureOnly:true,readSources:good,readCurrent:()=>''}),/read_sources/);
    const legacy=presenter.createController({fixtureOnly:true,readCurrent:()=>''});
    assert.equal(legacy.selectReadSource,undefined);assert.equal(legacy.snapshot().readSource,undefined);
  }
});

test('one explicit click reads exactly the selected source and does not aggregate snapshots',async()=>{
  for(const presenter of presenters) {
    const calls=[];const c=presenter.createController({fixtureOnly:true,readSources:api.createSources(options({
      loadSettings:()=>{calls.push('settings');return settings;},loadKeeper:()=>{calls.push('keeper');return keeper;}}))});
    assert.deepEqual(c.snapshot().readSource,{id:'settings',label:'有效配置'});assert.deepEqual(calls,[]);
    assert.equal(await c.read(),true);assert.deepEqual(calls,['settings']);
    assert.equal(c.snapshot().current.source.id,'settings');assert.match(c.snapshot().current.text,/有效配置快照/);
    assert.equal(c.selectReadSource('keeper'),true);assert.equal(c.snapshot().current,null);assert.deepEqual(calls,['settings']);
    assert.equal(await c.read(),true);assert.deepEqual(calls,['settings','keeper']);
    assert.equal(c.snapshot().current.source.id,'keeper');assert.match(c.snapshot().current.text,/keeper 快照/);
    assert.doesNotMatch(c.snapshot().current.text,/入口说法|synthetic_private/);
    assert.equal(c.selectReadSource('settings'),true);assert.equal(c.snapshot().current,null);
    assert.equal(await c.read(),true);assert.deepEqual(calls,['settings','keeper','settings']);
  }
});

test('source switches and reads preserve partial-change warnings, lost and pending HTTP observations',async()=>{
  for(const [i,presenter] of presenters.entries()) for(const outcome of ['report','lost','pending','error']) {
    const c=presenter.createController({fixtureOnly:true,readSources:api.createSources(options())});
    if(outcome==='report') reported(c,i);
    else if(outcome==='lost') c.lost(c.begin());
    else c.receive(c.begin(),{format:'legacy',status:outcome==='error'?401:200,
      body:JSON.stringify(outcome==='error'?{error:'synthetic_private'}:{ok:true,pending:true})});
    const before=original(c);
    for(const id of ['keeper','settings','keeper']) {
      assert.equal(c.selectReadSource(id),true);assert.equal(await c.read(),true);
      assert.deepEqual(original(c),before);
    }
    assert.doesNotMatch(JSON.stringify(c.snapshot()),/synthetic_private/);
  }
});

test('switching back never revives an in-flight read; single slot remains held until settlement',async()=>{
  for(const presenter of presenters) for(const finish of ['resolve','reject']) {
    const p=deferred();let calls=0;
    const c=presenter.createController({fixtureOnly:true,readSources:api.createSources(options({
      loadSettings:()=>{calls++;return p.promise;}}))});
    const done=c.read();assert.equal(calls,1);
    assert.equal(c.selectReadSource('keeper'),true);assert.equal(c.snapshot().reading,true);
    assert.equal(await c.read(),false);assert.equal(c.selectReadSource('settings'),true);
    assert.equal(await c.read(),false);const message=c.snapshot().readMessage;
    if(finish==='resolve') p.resolve(settings);else p.reject(Error('synthetic_private'));
    assert.equal(await done,false);assert.equal(c.snapshot().reading,false);assert.equal(c.snapshot().current,null);
    assert.equal(c.snapshot().readMessage,message);assert.equal(calls,1);
    c.selectReadSource('keeper');assert.equal(await c.read(),true);
    assert.equal(c.snapshot().current.source.id,'keeper');assert.equal(calls,1);
  }
});

test('late reads are refused after newer operation, response completion or disposal',async()=>{
  for(const [i,presenter] of presenters.entries()) for(const action of ['lost','report','close']) {
    const p=deferred();const c=presenter.createController({fixtureOnly:true,
      readSources:api.createSources(options({loadSettings:()=>p.promise}))});
    const done=c.read();c.selectReadSource('keeper');
    if(action==='close') c.dispose();else if(action==='report') reported(c,i);else c.lost(c.begin());
    const before=original(c);p.resolve(settings);assert.equal(await done,false);
    assert.deepEqual(original(c),before);assert.equal(c.snapshot().current,null);assert.equal(c.snapshot().reading,false);
    if(action==='close') {assert.equal(c.selectReadSource('settings'),false);assert.equal(await c.read(),false);}
  }
});

test('selection during active mutation is refused; invalid and same-source selections are no-ops',async()=>{
  for(const presenter of presenters) {
    const c=presenter.createController({fixtureOnly:true,readSources:api.createSources(options())});
    await c.read();let before=c.snapshot();
    assert.equal(c.selectReadSource('settings'),true);assert.deepEqual(c.snapshot(),before);
    for(const id of ['missing','__proto__',{},null,undefined]) {
      assert.equal(c.selectReadSource(id),false);assert.deepEqual(c.snapshot(),before);
    }
    const ticket=c.begin();before=c.snapshot();assert.equal(c.selectReadSource('keeper'),false);
    assert.deepEqual(c.snapshot(),before);assert.equal(await c.read(),false);c.lost(ticket);
    assert.equal(c.selectReadSource('keeper'),true);assert.equal(await c.read(),true);
  }
});

test('a notification can switch sources before owner entry without causing an automatic read',async()=>{
  for(const presenter of presenters) {
    let c,calls=0,switched=false;
    c=presenter.createController({fixtureOnly:true,readSources:api.createSources(options({
      loadSettings:()=>{calls++;return settings;},loadKeeper:()=>{calls++;return keeper;}})),changed:view=>{
      if(view.reading&&!switched) {switched=true;c.selectReadSource('keeper');c.selectReadSource('settings');}
    }});
    assert.equal(await c.read(),false);assert.equal(calls,0);assert.equal(c.snapshot().reading,false);
    assert.equal(await c.read(),true);assert.equal(calls,1);
  }
});

test('source chosen at owner entry is fixed even if the owner changes the selection synchronously',async()=>{
  for(const presenter of presenters) {
    let c;const calls=[];
    c=presenter.createController({fixtureOnly:true,readSources:api.createSources(options({
      loadSettings:()=>{calls.push('settings');c.selectReadSource('keeper');return settings;},
      loadKeeper:()=>{calls.push('keeper');return keeper;}}))});
    assert.equal(await c.read(),false);assert.deepEqual(calls,['settings']);assert.equal(c.snapshot().current,null);
    assert.equal(await c.read(),true);assert.deepEqual(calls,['settings','keeper']);
    assert.equal(c.snapshot().current.source.id,'keeper');
  }
});

test('selected owner failure clears only its snapshot and cannot fall back or leak diagnostics',async()=>{
  for(const presenter of presenters) for(const fail of [()=>{throw Error('synthetic_private');},
    ()=>'{',()=>({reason:'synthetic_private'})]) {
    let settingsCalls=0;const c=presenter.createController({fixtureOnly:true,readSources:api.createSources(options({
      loadSettings:()=>{settingsCalls++;return settings;},loadKeeper:fail}))});
    c.lost(c.begin());const before=original(c);assert.equal(await c.read(),true);c.selectReadSource('keeper');
    assert.equal(await c.read(),false);assert.equal(c.snapshot().current,null);assert.equal(settingsCalls,1);
    assert.match(c.snapshot().readMessage,/读取失败/);assert.deepEqual(original(c),before);
    assert.doesNotMatch(JSON.stringify(c.snapshot()),/synthetic_private/);
  }
});

test('unavailable keeper reports unknown for selected source without falling back to configuration',async()=>{
  for(const presenter of presenters) {
    const c=presenter.createController({fixtureOnly:true,readSources:api.createSources(options({
      loadSettings:()=>{throw Error('must_not_read');},
      loadKeeper:()=>JSON.stringify({fixture_only:true,available:false,jobs:8,reason:'synthetic_private'})}))});
    c.selectReadSource('keeper');assert.equal(await c.read(),true);
    assert.match(c.snapshot().current.text,/当前不可读.*状态未知/);
    assert.doesNotMatch(c.snapshot().current.text,/8|synthetic_private|入口说法/);
  }
});

test('caller mutation of source list, snapshots or labels cannot change configured callbacks',async()=>{
  for(const presenter of presenters) {
    const readSources=api.createSources(options()).map(s=>({...s}));
    const c=presenter.createController({fixtureOnly:true,readSources});
    readSources[0].readCurrent=()=>{throw Error('synthetic_private');};readSources[0].label='synthetic_private';
    readSources.reverse();readSources.length=0;c.snapshot().readSource.id='keeper';
    assert.equal(await c.read(),true);const snap=c.snapshot();snap.current.source.id='keeper';
    assert.equal(c.snapshot().current.source.id,'settings');assert.equal(c.snapshot().readSource.label,'有效配置');
  }
});

class E {
  constructor(tag) {this.tag=tag;this.children=[];this.events={};this.attributes={};this.text='';}
  set innerHTML(_) {throw Error('unsafe_html');}
  set textContent(v) {this.text=String(v);this.children=[];}
  get textContent() {return this.text+this.children.map(c=>c.textContent).join('');}
  append(...n) {this.children.push(...n);}
  replaceChildren(...n) {this.text='';this.children=n;}
  setAttribute(k,v) {this.attributes[k]=v;}
  addEventListener(k,f) {this.events[k]=f;}
  all() {return [this,...this.children.flatMap(c=>c.all())];}
  click() {return this.disabled?false:this.events.click?.();}
  change(value) {this.value=value;return this.disabled?false:this.events.change?.();}
}
test('DOM keeps one accessible selector and stable read button; selection alone never reads',async()=>{
  for(const [i,presenter] of presenters.entries()) {
    let calls=0;const pending=deferred(),root=new E('main');
    const c=presenter.mount({fixtureOnly:true,root,document:{createElement:t=>new E(t)},
      readSources:api.createSources(options({loadSettings:()=>{calls++;return pending.promise;},
        loadKeeper:()=>{calls++;return keeper;}}))});
    const select=root.all().find(n=>n.tag==='select'),button=root.all().find(n=>n.tag==='button');
    assert.equal(root.all().filter(n=>n.tag==='select').length,1);
    assert.ok(root.all().find(n=>n.tag==='label').children.includes(select));
    assert.match(root.textContent,/读取来源有效配置keeper 状态/);assert.equal(calls,0);
    reported(c,i);const before=original(c);const done=button.click();assert.equal(calls,1);
    assert.equal(button.disabled,true);assert.equal(select.disabled,false);select.change('keeper');
    assert.equal(calls,1);assert.equal(button.disabled,true);pending.resolve(settings);assert.equal(await done,false);
    assert.equal(button.disabled,false);assert.equal(await button.click(),true);assert.equal(calls,2);
    assert.match(root.textContent,/keeper 快照.*仍有受管任务记录/s);assert.deepEqual(original(c),before);
    select.change('unknown');assert.equal(select.value,'keeper');assert.equal(calls,2);
    assert.equal(root.all().find(n=>n.tag==='button'),button);assert.equal(root.all().find(n=>n.tag==='select'),select);
    const ticket=c.begin();assert.equal(select.disabled,true);assert.equal(button.disabled,true);c.lost(ticket);
    c.dispose();assert.equal(root.children.length,0);select.change('settings');await button.click();assert.equal(calls,2);
  }
});

test('both browser pages load original adapters in dependency order without automatic network or mount',async()=>{
  for(const [filename,global] of [['upload-report-view.html','LX06UploadReportDraft'],
    ['uninstall-report-view.html','LX06UninstallReportDraft']]) {
    const html=fs.readFileSync(path.join(d,filename),'utf8');const context=vm.createContext({structuredClone,settings,keeper});
    for(const [,name] of html.matchAll(/<script src="([^"]+)"/g))
      vm.runInContext(fs.readFileSync(path.join(d,name),'utf8'),context);
    const c=vm.runInContext(`${global}.createController({fixtureOnly:true,readSources:
      LX06CurrentReadbackSourcesDraft.createSources({fixtureOnly:true,loadSettings:()=>settings,loadKeeper:()=>keeper})})`,context);
    assert.equal(await c.read(),true);assert.equal(c.snapshot().current.source.id,'settings');
    c.selectReadSource('keeper');assert.equal(await c.read(),true);assert.equal(c.snapshot().current.source.id,'keeper');
    assert.equal(context.fetch,undefined);assert.equal(context.module,undefined);
    assert.doesNotMatch(html,/https?:|onload=|onclick=|\.mount\(/);
  }
  for(const name of ['current-readback-sources.js','result-view-core.js'])
    assert.doesNotMatch(fs.readFileSync(path.join(d,name),'utf8'),/\b(fetch|XMLHttpRequest|WebSocket|localStorage|setInterval|setTimeout)\b/);
});
