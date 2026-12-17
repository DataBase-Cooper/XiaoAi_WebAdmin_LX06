// HOST FIXTURE ONLY. Retained-target mode of the original CTL page.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const os=require('node:os');
const {spawnSync}=require('node:child_process');
const source=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/ctl-form.js');
const {createController}=require(source);
function fixture() {return {version:1,status:'offline_unverified',runtime_authorized:false,
  channel:{local:'示例入口',official:'示例官方'},overridden:['LX06-DEMO-CTL-TIMEOUT'],
  caps:{source:'none',captured_at:null},apps:[{app:'demo',rows:['示例 => stop  '],
    decoded:[{raw:'示例 => stop  ',phrases:['示例'],op:'stop',params:[]}],ops:[],
    start_ms:5000,max_ms:10000,bargein:'',timeout:'resume',exit:'退出',hangup:''}]};}
function harness() {
  const state={view:fixture(),rc:0,revision:'a'.repeat(64)},calls=[];
  const service={load:async()=>{calls.push('load');return structuredClone(state.view);},
    review:async()=>{calls.push('review');return {saveable:true};},
    writeObserved:async()=>{calls.push('write');return {fixture_only:true,runtime_authorized:false,
      needs_readback:true,rc:state.rc,view:structuredClone(state.view)};},
    readback:async()=>{calls.push('readback');return {fixture_only:true,runtime_authorized:false,
      revision:state.revision,view:structuredClone(state.view)};},
    adoptReadback:async r=>{calls.push('adopt');return {fixture_only:true,runtime_authorized:false,revision:r.revision};}};
  const codec={encodeRow:async()=>{throw Error('untouched rows must not be encoded');}};
  return {state,calls,service,codec,c:createController({fixtureOnly:true,explicitReadback:true,service,codec})};
}
test('retained CTL mode is opt in and requires a typed option',()=>{
  for(const explicitReadback of [null,1,'true']) assert.throws(()=>createController({fixtureOnly:true,explicitReadback}));
});
test('confirmed save requires both read and adopt before any edit, preview, restore or save',async()=>{
  const h=harness();await h.c.load();h.c.setField('demo','timeout','end');assert.equal(await h.c.save(),true);
  assert.equal(h.c.snapshot().uncertain,false);assert.equal(h.c.snapshot().readbackRequired,true);
  assert.throws(()=>h.c.setField(null,'local',''),/unavailable/);
  assert.throws(()=>h.c.editRow('demo',0,{}),/unavailable/);
  assert.equal(await h.c.preview(),false);assert.equal(await h.c.restore('demo'),false);assert.equal(await h.c.save(),false);
  assert.equal(await h.c.load(),true);assert.equal(h.c.snapshot().uncertain,true);
  assert.equal(await h.c.save(),false);assert.equal(await h.c.adoptReadback(),true);
  assert.equal(h.c.snapshot().readbackRequired,false);assert.equal(h.c.snapshot().writeOutcome.state,'saved');
  assert.deepEqual(h.calls,['load','review','write','readback','adopt']);
});
test('refused, uncertain and lost write preserve dirty rows until explicit adoption, without replay',async()=>{
  for(const rc of [-4,-1,1,'lost']) {
    const h=harness();h.state.rc=rc;await h.c.load();h.c.moveRow('demo',0,1);h.c.addRow('demo');
    h.c.removeRow('demo',1);h.c.setField('demo','timeout','end');
    if(rc==='lost') h.service.writeObserved=async()=>{h.calls.push('write');throw Error('private_details');};
    // rowsDirty retains untouched original raw bytes, no codec invocation.
    assert.equal(await h.c.save(),false);
    assert.equal(h.c.snapshot().writeOutcome.state,rc==='lost'?'unknown':rc===1?'sync_uncertain':'refused');
    assert.equal(h.c.snapshot().edits['LX06-DEMO-CTL-TIMEOUT'],'end');
    assert.equal(await h.c.load(),true);assert.equal(h.c.snapshot().dirty,true);
    assert.equal(await h.c.save(),false);assert.equal(await h.c.adoptReadback(),true);
    assert.equal(h.c.snapshot().dirty,false);assert.equal(h.calls.filter(k=>k==='write').length,1);
    assert.doesNotMatch(h.c.snapshot().message,/private_details/);
  }
});
test('missing observed writer never falls back to a legacy writer',async()=>{
  const h=harness();await h.c.load();h.c.setField('demo','timeout','end');delete h.service.writeObserved;
  h.service.write=async()=>{h.calls.push('legacy-write');return fixture();};
  assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().uncertain,false);
  assert.deepEqual(h.calls,['load','review']);assert.equal(h.c.snapshot().dirty,true);
});
test('invalid success receipt is unknown and cannot unlock the spent editor',async()=>{
  const h=harness();await h.c.load();h.c.setField('demo','timeout','end');
  h.service.writeObserved=async()=>({fixture_only:true,rc:0,view:fixture()});
  assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().writeOutcome.state,'unknown');
  assert.equal(await h.c.save(),false);assert.throws(()=>h.c.addRow('demo'),/unavailable/);
});
test('invalid reads and lost adoption never discard input or repeat initial load',async()=>{
  const h=harness();await h.c.load();h.c.setField('demo','timeout','end');
  h.service.readback=async()=>({fixture_only:true,runtime_authorized:true,revision:h.state.revision,view:fixture()});
  assert.equal(await h.c.load(),false);assert.equal(h.c.snapshot().edits['LX06-DEMO-CTL-TIMEOUT'],'end');
  assert.equal(await h.c.adoptReadback(),false);
  h.service.readback=async()=>({fixture_only:true,runtime_authorized:false,revision:h.state.revision,view:fixture()});
  assert.equal(await h.c.load(),true);
  h.service.adoptReadback=async()=>{throw Error('lost');};assert.equal(await h.c.adoptReadback(),false);
  assert.equal(h.c.snapshot().readback,null);assert.equal(h.c.snapshot().dirty,true);
  assert.equal(h.calls.filter(k=>k==='load').length,1);assert.equal(await h.c.adoptReadback(),false);
});
test('late read or adopt after disposal cannot install a new candidate',async()=>{
  for(const phase of ['read','adopt']) {
    const h=harness();await h.c.load();h.c.setField('demo','timeout','end');
    let release;const pending=new Promise(resolve=>{release=resolve;});let operation;
    if(phase==='read') {h.service.readback=()=>pending;operation=h.c.load();}
    else {await h.c.load();h.service.adoptReadback=()=>pending;operation=h.c.adoptReadback();}
    h.c.dispose();release(phase==='read'?{fixture_only:true,runtime_authorized:false,revision:h.state.revision,view:fixture()}:
      {fixture_only:true,runtime_authorized:false,revision:h.state.revision});
    assert.equal(await operation,false);assert.equal(h.c.snapshot().dirty,true);
  }
});
test('headless Edge mounts original CTL controls and keeps edits until adoption',()=>{
  const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';assert.ok(fs.existsSync(edge));
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'lane-a-target-ctl-browser-'));
  try {
    const script=`(async()=>{
      const v=(${fixture.toString()})();let writes=0,reads=0,adopts=0;
      const service={load:async()=>structuredClone(v),review:async()=>({saveable:true}),
        writeObserved:async()=>{writes++;return {fixture_only:true,runtime_authorized:false,needs_readback:true,rc:0,view:structuredClone(v)};},
        readback:async()=>{reads++;return {fixture_only:true,runtime_authorized:false,revision:'a'.repeat(64),view:structuredClone(v)};},
        adoptReadback:async r=>{adopts++;return {fixture_only:true,runtime_authorized:false,revision:r.revision};}};
      const root=document.getElementById('root'),ui=LX06CtlFormDraft.mount({root,document,service,
        codec:{encodeRow:async()=>{throw Error('untouched');}},fixtureOnly:true,explicitReadback:true});
      await ui.load();const b=t=>[...root.querySelectorAll('button')].find(n=>n.textContent===t);
      const channel=[...root.querySelectorAll('input')].find(n=>n.getAttribute('aria-label').startsWith('本地通道'));
      channel.value='待保存示例';channel.dispatchEvent(new Event('input'));
      if(!await ui.controller.load())throw Error('read');
      if(channel.value!=='待保存示例'||!b('保存修改').disabled||b('采用此次读取并放弃原输入').disabled)throw Error('retain');
      await ui.controller.adoptReadback();ui.render();if(root.textContent.includes('待保存示例'))throw Error('adopt');
      ui.controller.setField('demo','timeout','end');if(!await ui.controller.save())throw Error('save');ui.render();
      if(!b('保存修改').disabled||!b('检查当前输入').disabled||
        [...root.querySelectorAll('input,select,textarea')].some(c=>!c.disabled))throw Error('blocked');
      await ui.load();if(!b('检查当前输入').disabled)throw Error('staged');
      await ui.controller.adoptReadback();ui.render();
      if(b('检查当前输入').disabled||writes!==1||reads!==2||adopts!==2)throw Error('counts');
      if(ui.controller.snapshot().writeOutcome.state!=='saved'||!root.textContent.includes('未核验'))throw Error('truth');
      ui.dispose();document.documentElement.dataset.fixtureResult='passed';
    })().catch(e=>{document.documentElement.dataset.fixtureResult='failed';document.body.append(String(e));});`;
    const file=path.join(dir,'smoke.html');fs.writeFileSync(file,`<!doctype html><div id="root"></div><script>${fs.readFileSync(source,'utf8')}</script><script>${script}</script>`);
    const result=spawnSync(edge,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
      '--no-default-browser-check',`--user-data-dir=${path.join(dir,'profile')}`,'--virtual-time-budget=3000',
      '--dump-dom',require('node:url').pathToFileURL(file).href],{encoding:'utf8',timeout:25000,windowsHide:true,maxBuffer:4*1024*1024});
    assert.equal(result.status,0,result.error?.message);assert.match(result.stdout,/data-fixture-result="passed"/);
  } finally {
    const target=path.resolve(dir);assert.ok(target.startsWith(path.resolve(os.tmpdir())+path.sep+'lane-a-target-ctl-browser-'));
    try {fs.rmSync(target,{recursive:true,force:true});} catch (_) {/* Browser may retain profile briefly. */}
  }
});
