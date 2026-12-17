// LX06_TEST_FIXTURE_ONLY. Native settings outcome -> existing form controller.
'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const vm=require('node:vm');
const os=require('node:os');
const {spawnSync}=require('node:child_process');
const draft=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const api=require(path.join(draft,'ctl-form.js'));
function view() {
  return {version:1,status:'offline_unverified',runtime_authorized:false,
    channel:{local:'',official:'',start_ms:5000,max_ms:10000},overridden:['LX06-DEMO-CTL'],
    caps:{source:'none',captured_at:null},apps:[{app:'demo',rows:['旧行 => stop  '],
      decoded:[{raw:'旧行 => stop  ',phrases:['旧行'],op:'stop',params:[]}],ops:[],
      timeout:'resume',bargein:'',exit:'退出',hangup:'',start_ms:5000,max_ms:10000}]};
}
function harness(options={}) {
  const calls=[];
  const service={load:async()=>view(),review:async request=>{
    calls.push(['review',structuredClone(request)]);return {saveable:true,issues:[]};},
    write:async()=>{throw Error('must not fall back');},
    writeObserved:async request=>{calls.push(['write',structuredClone(request)]);
      return {fixture_only:true,rc:0,view:view()};},...options.service};
  const codec={encodeRow:async()=>{throw Error('untouched row must not encode');}};
  const c=api.createController({fixtureOnly:true,service,codec,changed:options.changed});
  return {c,service,codec,calls};
}
const edit=async h=>{assert.equal(await h.c.load(),true);h.c.setField('demo','timeout','end');};
const deferred=()=>{let resolve;const promise=new Promise(r=>{resolve=r;});return {promise,resolve};};

test('native success saves once, and restore has its own outcome',async()=>{
  const h=harness();await edit(h);assert.equal(await h.c.save(),true);
  assert.deepEqual(h.c.snapshot().writeOutcome,{state:'saved',action:'ctl-save'});
  assert.equal(h.c.snapshot().dirty,false);assert.equal(await h.c.restore('demo'),true);
  assert.deepEqual(h.c.snapshot().writeOutcome,{state:'saved',action:'ctl-restore'});
  assert.equal(h.calls.filter(([kind])=>kind==='write').length,2);
});
test('post-rename sync failure preserves exact input until explicit reload and retains warning',async()=>{
  const h=harness({service:{writeObserved:async()=>({fixture_only:true,rc:1,
    get view(){throw Error('untouched native output must not be consumed');}})}});
  // The host must omit unavailable view, rather than pass an accessor. That
  // malformed receipt is UNKNOWN; a valid native rc=1 carries no view at all.
  await edit(h);await h.c.save();assert.equal(h.c.snapshot().writeOutcome.state,'unknown');
  await h.c.load();h.c.setField('demo','timeout','end');
  h.service.writeObserved=async()=>({fixture_only:true,rc:1});
  assert.equal(await h.c.save(),false);const before=h.c.snapshot();
  assert.equal(before.writeOutcome.state,'sync_uncertain');assert.equal(before.uncertain,true);
  assert.equal(before.edits['LX06-DEMO-CTL-TIMEOUT'],'end');
  assert.match(before.message,/已提交.*同步未确认/);assert.equal(await h.c.save(),false);
  assert.equal(await h.c.restore('demo'),false);assert.throws(()=>h.c.setField('demo','timeout','resume'),/unavailable/);
  await h.c.load();assert.equal(h.c.snapshot().uncertain,false);
  assert.deepEqual(h.c.snapshot().writeOutcome,before.writeOutcome);
});
test('each native refusal requires readback and never invokes legacy writer',async()=>{
  for (const rc of [-4,-3,-2,-1]) {
    const h=harness({service:{writeObserved:async()=>({fixture_only:true,rc})}});await edit(h);
    assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().writeOutcome.state,'refused');
    assert.equal(h.c.snapshot().dirty,true);assert.equal(h.c.snapshot().uncertain,true);
    assert.equal(await h.c.save(),false);assert.equal(h.calls.length,1);
  }
});
test('malformed and lost observations stay unknown without a second mutation',async()=>{
  for (const receipt of [null,{},true,{fixture_only:true,rc:true},{fixture_only:true,rc:2},
      {fixture_only:false,rc:0,view:view()},{fixture_only:true,rc:0,view:{}}]) {
    let writes=0;const h=harness({service:{writeObserved:async()=>{writes++;return receipt;}}});await edit(h);
    assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().writeOutcome.state,'unknown');
    assert.equal(h.c.snapshot().edits['LX06-DEMO-CTL-TIMEOUT'],'end');
    assert.equal(await h.c.save(),false);assert.equal(writes,1);
  }
  const h=harness({service:{writeObserved:async()=>{throw Error('fixture_opaque');}}});await edit(h);
  await h.c.save();assert.equal(h.c.snapshot().writeOutcome.state,'unknown');
  assert.doesNotMatch(JSON.stringify(h.c.snapshot()),/fixture_opaque/);
});
test('invalid public view cannot partially replace the previous form state',async()=>{
  const h=harness();await edit(h);const before=h.c.snapshot();
  const broken=view();broken.apps[0].decoded=null;
  h.service.load=async()=>broken;assert.equal(await h.c.load(),false);
  const after=h.c.snapshot();for (const key of ['view','apps','edits','dirty']) assert.deepEqual(after[key],before[key]);
  h.service.writeObserved=async()=>({fixture_only:true,rc:0,view:broken});
  await h.c.save();const failed=h.c.snapshot();
  for (const key of ['view','apps','edits','dirty']) assert.deepEqual(failed[key],before[key]);
  assert.equal(failed.writeOutcome.state,'unknown');
});
test('review receives its own request copy and cannot rewrite what the user saves',async()=>{
  const h=harness();await edit(h);h.service.review=async request=>{
    request.action='ctl-restore';request.body.values['LX06-DEMO-CTL-TIMEOUT']='resume';
    return {saveable:true,issues:[]};};
  assert.equal(await h.c.save(),true);
  assert.deepEqual(h.calls[0][1],{action:'ctl-save',body:{version:1,values:{'LX06-DEMO-CTL-TIMEOUT':'end'}}});
});
test('close in initial notifications prevents any owner call',async()=>{
  for (const operation of ['load','save','restore']) {
    let close=false,owners=0,h;
    h=harness({changed:()=>{if(close)h.c.dispose();}});
    if(operation!=='load') await h.c.load();
    if(operation==='save') h.c.setField('demo','timeout','end');
    for(const key of ['load','review','writeObserved']) h.service[key]=async()=>{owners++;return view();};
    close=true;
    assert.equal(await (operation==='restore'?h.c.restore('demo'):h.c[operation]()),false);
    assert.equal(owners,0);
  }
});
test('late native outcome after close never installs or notifies',async()=>{
  const d=deferred();let changes=0;
  const h=harness({service:{writeObserved:()=>d.promise},changed:()=>changes++});await edit(h);
  const pending=h.c.save();await Promise.resolve();await Promise.resolve();
  h.c.dispose();const before=h.c.snapshot(),count=changes;
  d.resolve({fixture_only:true,rc:0,view:view()});assert.equal(await pending,false);
  assert.deepEqual(h.c.snapshot(),before);assert.equal(changes,count);
});
test('one outstanding observed write blocks save, restore and reload until actual completion',async()=>{
  const d=deferred();let writes=0;const h=harness({service:{writeObserved:()=>{writes++;return d.promise;}}});
  await edit(h);const pending=h.c.save();await Promise.resolve();await Promise.resolve();
  assert.equal(await h.c.save(),false);assert.equal(await h.c.restore('demo'),false);
  assert.equal(await h.c.load(),false);assert.equal(writes,1);
  d.resolve({fixture_only:true,rc:1});assert.equal(await pending,false);
  assert.equal(h.c.snapshot().writeOutcome.state,'sync_uncertain');
});
test('failed explicit reload keeps input blocked and preserves the prior observation',async()=>{
  const h=harness({service:{writeObserved:async()=>({fixture_only:true,rc:1})}});await edit(h);await h.c.save();
  const before=h.c.snapshot();h.service.load=async()=>{throw Error('fixture_opaque');};
  assert.equal(await h.c.load(),false);const after=h.c.snapshot();
  for(const key of ['edits','view','writeOutcome','uncertain']) assert.deepEqual(after[key],before[key]);
  assert.equal(await h.c.save(),false);assert.doesNotMatch(after.message,/fixture_opaque/);
});
test('lost restore result keeps previous defaults and exact selected keys',async()=>{
  let request;const h=harness({service:{writeObserved:async value=>{request=value;throw Error('fixture_opaque');}}});
  await h.c.load();const before=h.c.snapshot();assert.equal(await h.c.restore('demo'),false);
  assert.deepEqual(request,{action:'ctl-restore',body:{version:1,keys:['LX06-DEMO-CTL']}});
  assert.deepEqual(h.c.snapshot().view,before.view);
  assert.deepEqual(h.c.snapshot().writeOutcome,{state:'unknown',action:'ctl-restore'});
});
test('review getter closing preview or save cannot publish or reach a writer',async()=>{
  for(const operation of ['preview','save']) {
    const h=harness();await edit(h);h.service.review=async()=>({get saveable(){h.c.dispose();return true;},issues:[]});
    assert.equal(await h.c[operation](),false);assert.equal(h.c.snapshot().report,null);
    assert.equal(h.calls.length,0);assert.equal(h.c.snapshot().writeOutcome,null);
  }
});
test('getter reentry cannot install a receipt or view after closing',async()=>{
  for(const where of ['receipt','view','load','writer']) {
    const h=harness();await edit(h);const before=h.c.snapshot();
    if(where==='writer') Object.defineProperty(h.service,'writeObserved',{get(){h.c.dispose();return ()=>{throw Error('must not call');};}});
    else if(where==='load') h.service.load=async()=>({...view(),get channel(){h.c.dispose();return view().channel;}});
    else h.service.writeObserved=async()=>where==='receipt' ?
      {get fixture_only(){h.c.dispose();return true;},rc:0,view:view()} :
      {fixture_only:true,rc:0,view:{...view(),get channel(){h.c.dispose();return view().channel;}}};
    assert.equal(await (where==='load'?h.c.load():h.c.save()),false);
    const after=h.c.snapshot();for(const key of ['view','apps','edits','writeOutcome']) assert.deepEqual(after[key],before[key]);
  }
});
test('explicit malformed observed callback never falls back to the old writer',async()=>{
  for(const value of [null,false,{}]) {
    let legacy=0;const h=harness({service:{writeObserved:value,write:async()=>{legacy++;return view();}}});await edit(h);
    assert.equal(await h.c.save(),false);assert.equal(legacy,0);assert.equal(h.c.snapshot().uncertain,false);
  }
});
test('legacy view-returning service remains supported',async()=>{
  const h=harness({service:{writeObserved:undefined,write:async()=>view()}});await edit(h);
  assert.equal(await h.c.save(),true);assert.equal(h.c.snapshot().writeOutcome.state,'saved');
});

class Element {
  constructor(tag){this.tagName=tag;this.childNodes=[];this.attributes={};this.events={};this.value='';this._text='';}
  set innerHTML(_){throw Error('unsafe HTML');}
  set textContent(value){this._text=String(value);this.childNodes=[];}
  get textContent(){return this._text+this.childNodes.map(c=>c.textContent).join('');}
  append(...nodes){this.childNodes.push(...nodes);} replaceChildren(...nodes){this.childNodes=nodes;this._text='';}
  setAttribute(key,value){this.attributes[key]=value;} addEventListener(key,fn){this.events[key]=fn;}
  querySelectorAll(query){return this.childNodes.flatMap(c=>[...(query.split(',').includes(c.tagName)?[c]:[]),...c.querySelectorAll(query)]);}
}
test('stable DOM warning survives reread without rendering native error or unknown text',async()=>{
  const h=harness({service:{writeObserved:async()=>({fixture_only:true,rc:1,error:'fixture_opaque',view:null})}});
  const root=new Element('main');const ui=api.mount({fixtureOnly:true,root,document:{createElement:tag=>new Element(tag)},service:h.service,codec:h.codec});
  await ui.load();ui.controller.setField('demo','timeout','end');await ui.controller.save();
  const panel=root.childNodes[0],warning=panel.childNodes[4];
  assert.match(root.textContent,/已提交.*目录同步未确认/);assert.doesNotMatch(root.textContent,/fixture_opaque/);
  await ui.load();assert.equal(panel.childNodes[4],warning);assert.match(warning.textContent,/读取只说明当前可见值/);
  ui.dispose();assert.equal(root.childNodes.length,0);
});
test('browser global loads observed outcome support without new script dependencies',async()=>{
  const context={structuredClone};vm.createContext(context);
  vm.runInContext(fs.readFileSync(path.join(draft,'ctl-form.js'),'utf8'),context);
  const c=context.LX06CtlFormDraft.createController({fixtureOnly:true,codec:{},service:{load:async()=>view(),
    review:async()=>({saveable:true,issues:[]}),writeObserved:async()=>({fixture_only:true,rc:1})}});
  await c.load();c.setField('demo','timeout','end');assert.equal(await c.save(),false);
  assert.equal(c.snapshot().writeOutcome.state,'sync_uncertain');
});
test('real Edge retains sync warning across an explicit read and blocks repeat save', {timeout:30000}, t=>{
  const edge='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
  if(process.platform!=='win32'||!fs.existsSync(edge)){t.skip('Windows Edge unavailable');return;}
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'lane-a-outcome-browser-'));
  const script=`
    let writes=0;
    const ui=LX06CtlFormDraft.mount({fixtureOnly:true,root:document.getElementById('ctl-form'),document,codec:{},
      service:{load:async()=>(${JSON.stringify(view())}),review:async()=>({saveable:true,issues:[]}),
        writeObserved:async()=>{writes++;return {fixture_only:true,rc:1,error:'fixture_opaque'};}}});
    (async()=>{
      await ui.load();const input=document.querySelector('[aria-label="超时行为"]');
      input.value='end';input.dispatchEvent(new Event('change'));
      if(await ui.controller.save())throw Error('sync failure accepted');
      if(![...document.querySelectorAll('button')].find(b=>b.textContent==='保存修改').disabled)throw Error('repeat enabled');
      if(await ui.controller.save()||writes!==1)throw Error('second write');
      await ui.load();
      if(!document.body.textContent.includes('目录同步未确认；重新读取只说明当前可见值'))throw Error('warning lost');
      if(document.getElementById('ctl-form').textContent.includes('fixture_opaque'))throw Error('private text');
      document.documentElement.dataset.fixtureResult='passed';
    })().catch(()=>{document.documentElement.dataset.fixtureResult='failed';});`;
  const source=fs.readFileSync(path.join(draft,'ctl-form.js'),'utf8');
  const html=fs.readFileSync(path.join(draft,'ctl-form.html'),'utf8');
  const file=path.join(dir,'outcome.html');
  fs.writeFileSync(file,html.replace('<script src="ctl-form.js"></script>',`<script>${source}</script><script>${script}</script>`));
  const result=spawnSync(edge,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
    '--no-default-browser-check',`--user-data-dir=${path.join(dir,'profile')}`,'--virtual-time-budget=1500',
    '--dump-dom',require('node:url').pathToFileURL(file).href],{encoding:'utf8',timeout:20000,windowsHide:true,maxBuffer:4*1024*1024});
  try{assert.equal(result.status,0,result.stderr);assert.match(result.stdout,/data-fixture-result="passed"/);}
  finally{fs.rmSync(dir,{recursive:true,force:true,maxRetries:10,retryDelay:100});}
});
