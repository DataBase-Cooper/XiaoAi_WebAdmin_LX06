// LX06_TEST_FIXTURE_ONLY. Controller and synthetic DOM; no browser/network.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const os=require('node:os');
const {spawnSync}=require('node:child_process');
const {createController,mount}=require(path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/ctl-form.js'));
const copy=structuredClone;
function fixture() {
  return {version:1,status:'offline_unverified',runtime_authorized:false,channel:{local:'本地',official:'官方',start_ms:5000,max_ms:10000},
    overridden:['LX06-DEMO-CTL','LX06-DEMO-CTL-WINDOW-MS','LX06-OTHER-CTL','LX06-RETIRED-CTL'],
    caps:{source:'snapshot',captured_at:'2026-11-11T05:20:00Z'},apps:[
      {app:'demo',rows:['后行 => stop  ','前行 => start'],start_ms:5000,max_ms:12000,bargein:'',timeout:'resume',exit:'退出',hangup:'',
        decoded:[{raw:'后行 => stop  ',phrases:['后行'],op:'stop',params:[]},{raw:'前行 => start',phrases:['前行'],op:'start',params:[]}],
        ops:[{name:'stop',session:'end',params:{}},{name:'start',session:'keep',params:{mode:{type:'enum',values:[0,1,2],optional:true},query:{type:'string',max:64,optional:true},enabled:{type:'bool',optional:true}}}]},
      {app:'other',rows:[],decoded:[],ops:[],start_ms:5000,max_ms:10000,bargein:'',timeout:'resume',exit:'退出其它',hangup:''}]};
}
function harness(options={}) {
  const calls=[], encoded=[], state={view:fixture(),saveable:true,...options};
  const service={load:async()=>copy(state.view),review:async req=>{calls.push(['review',copy(req)]);return {saveable:state.saveable,issues:[],runtime_authorized:false};},
    write:async req=>{calls.push(['write',copy(req)]);return copy(state.view);}};
  const codec={encodeRow:async row=>{encoded.push(copy(row));if(!row.op)throw Error('private details');return `${row.phrases.join('|')} => ${row.op}${row.params.map(p=>` ${p.key}=${p.value}`).join('')}`;}};
  return {state,calls,encoded,service,codec,c:createController({fixtureOnly:true,service,codec})};
}
const deferred=()=>{let resolve;const promise=new Promise(r=>{resolve=r;});return {promise,resolve};};

test('fixture guard rejects accidental production mounting',()=>{
  assert.throws(()=>createController({}),/fixture_only/);assert.throws(()=>mount({}),/fixture_only/);
});
test('load is read-only and unchanged save never writes effective defaults',async()=>{
  const h=harness();await h.c.load();assert.equal(await h.c.save(),false);assert.deepEqual(h.calls,[]);
  assert.equal(h.c.snapshot().dirty,false);assert.equal(h.encoded.length,0);
});
test('reorder preserves untouched raw bytes, aliases and trailing spaces',async()=>{
  const h=harness();await h.c.load();h.c.moveRow('demo',1,-1);await h.c.save();
  assert.deepEqual(h.calls.map(c=>c[0]),['review','write']);
  assert.deepEqual(h.calls[1][1],{action:'ctl-save',body:{version:1,values:{'LX06-DEMO-CTL':'前行 => start\n后行 => stop  '}}});
  assert.equal(h.encoded.length,0);
});
test('only changed fields and touched rows go through owners',async()=>{
  const h=harness();await h.c.load();h.c.editRow('demo',0,{phrases:['改后','别名'],op:'start',params:[{key:'mode',value:'2'}]});
  h.c.setField('other','start_ms','0');h.c.setField(null,'local','');h.c.setField(null,'official','');await h.c.save();
  const values=h.calls.at(-1)[1].body.values;
  assert.deepEqual(Object.keys(values).sort(),['LX06-DEMO-CTL','LX06-LOCAL-CHANNEL','LX06-OTHER-CTL-WINDOW-START-MS','小爱通道唤醒词'].sort());
  assert.equal(values['LX06-DEMO-CTL'],'改后|别名 => start mode=2\n前行 => start');assert.equal(h.encoded.length,1);
  assert.equal(values['LX06-OTHER-CTL-WINDOW-START-MS'],'0');assert.equal(values['LX06-LOCAL-CHANNEL'],'');
});
test('deleting final row writes explicit empty CTL without inventing defaults',async()=>{
  const h=harness();await h.c.load();h.c.removeRow('demo',1);h.c.removeRow('demo',0);await h.c.save();
  assert.deepEqual(h.calls.at(-1)[1].body.values,{'LX06-DEMO-CTL':''});
});
test('failed encoding and conflicts preserve inputs and never call write',async()=>{
  const h=harness();await h.c.load();h.c.addRow('demo');assert.equal(await h.c.save(),false);assert.equal(h.calls.length,0);
  assert.equal(h.c.snapshot().apps[0].editing.length,3);assert.doesNotMatch(h.c.snapshot().message,/private details/);
  h.c.removeRow('demo',2);h.state.saveable=false;h.c.setField('demo','bargein','退出');
  assert.equal(await h.c.save(),false);assert.equal(h.calls.length,1);assert.equal(h.calls[0][0],'review');assert.equal(h.c.snapshot().dirty,true);
});
test('App restore deletes only its stored overrides including the legacy key',async()=>{
  const h=harness();await h.c.load();await h.c.restore('demo');
  assert.deepEqual(h.calls.at(-1)[1],{action:'ctl-restore',body:{version:1,keys:['LX06-DEMO-CTL','LX06-DEMO-CTL-WINDOW-MS']}});
  assert.equal(h.calls[0][0],'review');
});
test('restore refuses to silently discard another App unsaved edit',async()=>{
  const h=harness();await h.c.load();h.c.setField('other','timeout','end');assert.equal(await h.c.restore('demo'),false);
  assert.deepEqual(h.calls,[]);assert.equal(h.c.snapshot().edits['LX06-OTHER-CTL-TIMEOUT'],'end');
});
test('rapid save is serialized before validation and never writes twice',async()=>{
  const h=harness(),d=deferred();await h.c.load();h.c.setField('demo','bargein','打断');
  h.service.review=async()=>d.promise;const first=h.c.save();assert.equal(h.c.snapshot().busy,true);
  assert.equal(await h.c.save(),false);assert.throws(()=>h.c.setField('demo','timeout','end'),/unavailable/);
  d.resolve({saveable:true,issues:[]});assert.equal(await first,true);assert.equal(h.calls.filter(c=>c[0]==='write').length,1);
});
test('dispose during review suppresses late write and notifications',async()=>{
  const h=harness(),d=deferred();await h.c.load();h.c.setField('demo','bargein','打断');h.service.review=async()=>d.promise;
  const first=h.c.save();h.c.dispose();d.resolve({saveable:true});assert.equal(await first,false);assert.equal(h.calls.length,0);
});
test('stale live preview cannot overwrite a newer edit',async()=>{
  const h=harness(),d=deferred();await h.c.load();h.c.setField('demo','bargein','旧');h.service.review=async()=>d.promise;
  const preview=h.c.preview();await Promise.resolve();h.c.setField('demo','bargein','新');d.resolve({saveable:false,issues:[]});
  assert.equal(await preview,false);assert.equal(h.c.snapshot().report,null);assert.equal(h.c.snapshot().edits['LX06-DEMO-BARGEIN'],'新');
});
test('ambiguous write requires reload, with no retry or repeated request',async()=>{
  const h=harness();await h.c.load();h.c.setField('demo','timeout','end');h.service.write=async()=>{throw Error('fixture_opaque');};
  assert.equal(await h.c.save(),false);assert.equal(h.c.snapshot().uncertain,true);assert.doesNotMatch(h.c.snapshot().message,/fixture_opaque/);
  assert.equal(await h.c.save(),false);assert.equal(h.calls.length,1);await h.c.load();assert.equal(h.c.snapshot().uncertain,false);
});
test('reload after reupload shows returned user rows and does not persist defaults',async()=>{
  const h=harness();await h.c.load();h.state.view.apps[0].decoded[0].raw='用户覆盖 => stop';await h.c.load();
  assert.equal(h.c.snapshot().apps[0].editing[0].raw,'用户覆盖 => stop');assert.equal(h.c.snapshot().dirty,false);assert.equal(h.calls.length,0);
});
test('controller returns detached snapshots',async()=>{
  const h=harness();await h.c.load();h.c.snapshot().apps[0].editing.length=0;assert.equal(h.c.snapshot().apps[0].editing.length,2);
  assert.throws(()=>h.c.setField('demo','toString',''),/field/);
  assert.throws(()=>h.c.setField(null,'constructor',''),/field/);
});

class Element {
  constructor(tag){this.tagName=tag.toLowerCase();this.childNodes=[];this.attributes={};this.events={};this.value='';this._text='';}
  set innerHTML(_){throw Error('unsafe HTML');}
  set textContent(text){this._text=String(text);this.childNodes=[];}
  get textContent(){return this._text+this.childNodes.map(c=>c.textContent).join('');}
  append(...nodes){this.childNodes.push(...nodes);}
  replaceChildren(...nodes){this.childNodes=[...nodes];this._text='';}
  setAttribute(key,value){this.attributes[key]=value;}
  addEventListener(key,fn){this.events[key]=fn;}
  querySelectorAll(query){const tags=query.split(',');return this.childNodes.flatMap(c=>[...(tags.includes(c.tagName)?[c]:[]),...c.querySelectorAll(query)]);}
  all(){return [this,...this.childNodes.flatMap(c=>c.all())];}
  emit(event){return this.events[event]?.();}
}
const tick=()=>new Promise(r=>setImmediate(r));
async function rendered(options={}) {
  const h=harness(),root=new Element('main');Object.assign(h.state.view,options);
  const ui=mount({fixtureOnly:true,root,document:{createElement:tag=>new Element(tag)},service:h.service,codec:h.codec});
  await ui.load();return {...h,ui,root};
}
test('DOM shows snapshot timestamp, session annotations and distinct empty channel semantics',async()=>{
  const h=await rendered();const text=h.root.textContent;
  assert.match(text,/未在线核验.*2026-11-11T05:20:00Z/);assert.match(text,/stop · end/);assert.match(text,/start · keep/);
  assert.match(text,/留空为唤醒直通/);assert.match(text,/留空为关闭官方入口/);assert.match(text,/不继承入口通道时长/);
  assert.equal(h.root.all().filter(n=>n.attributes['aria-live']==='polite').length,1);
});
test('DOM consumes caps enum/bool types and supports optional parameter references',async()=>{
  const h=await rendered();const mode=h.root.all().find(n=>n.attributes['aria-label']==='mode（可选） · enum');
  assert.deepEqual(mode.childNodes.map(o=>o.value),['','0','1','2']);
  const enabled=h.root.all().find(n=>n.attributes['aria-label']==='enabled（可选） · bool');
  assert.deepEqual(enabled.childNodes.map(o=>o.value),['','true','false']);
  const choice=h.root.all().find(n=>n.attributes['aria-label']==='query 输入方式');choice.value='reference';choice.emit('change');
  const value=h.root.all().find(n=>n.attributes['aria-label']==='query（可选） · string ≤64');
  value.value='{query}';value.emit('input');await tick();assert.equal(h.ui.controller.snapshot().apps[0].editing[1].params[0].value,'{query}');
});
test('DOM add/delete/reorder and live template validation use controller callbacks',async()=>{
  const h=await rendered();const find=text=>h.root.all().find(n=>n.tagName==='button'&&n.textContent===text);
  find('添加映射行').emit('click');assert.equal(h.ui.controller.snapshot().apps[0].editing.length,3);
  const phrase=h.root.all().find(n=>n.attributes['aria-label']==='第1行说法1');phrase.value='听{query}';phrase.emit('input');await tick();
  assert.equal(h.encoded[0].phrases[0],'听{query}');find('下移').emit('click');
  assert.equal(h.ui.controller.snapshot().apps[0].editing[1].phrases[0],'听{query}');find('删除行').emit('click');
  assert.equal(h.ui.controller.snapshot().apps[0].editing.length,2);
});
test('DOM no-caps banner allows explicit unverified editing and no fabricated operations',async()=>{
  const view=fixture();view.caps={source:'none',captured_at:null};view.apps[0].ops=[];
  const h=await rendered(view);assert.match(h.root.textContent,/无 caps 快照.*未核验.*允许保存/);
  assert.doesNotMatch(h.root.textContent,/stop · end/);
  assert.ok(h.root.all().some(n=>n.attributes['aria-label']==='未核验操作名'));
});
test('DOM renders hostile labels/values as text and exposes no storage/network side effects',async()=>{
  const h=harness(),root=new Element('main');h.state.view.apps[0].app='<img src=x onerror=alert(1)>';
  h.state.view.caps.captured_at='<script>bad</script>';
  const ui=mount({fixtureOnly:true,root,document:{createElement:tag=>new Element(tag)},service:h.service,codec:h.codec});await ui.load();
  assert.equal(root.all().filter(n=>['img','script'].includes(n.tagName)).length,0);assert.match(root.textContent,/<script>bad<\/script>/);
  const source=fs.readFileSync(path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/ctl-form.js'),'utf8');
  assert.doesNotMatch(source,/\b(fetch|XMLHttpRequest|localStorage|sessionStorage|console)\b/);ui.dispose();assert.equal(root.childNodes.length,0);
});

test('real Edge DOM mounts, edits, reorders and displays owner-only snapshot data', {timeout:30000}, t=>{
  const edge='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
  if (process.platform !== 'win32' || !fs.existsSync(edge)) {t.skip('Windows Edge unavailable; synthetic DOM coverage is separate');return;}
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'lane-a-form-browser-'));
  const evidence=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
  const html=fs.readFileSync(path.join(evidence,'ctl-form.html'),'utf8');
  const source=fs.readFileSync(path.join(evidence,'ctl-form.js'),'utf8');
  const script=`
    const view=${JSON.stringify(fixture())};
    const ui=LX06CtlFormDraft.mount({fixtureOnly:true,root:document.getElementById('ctl-form'),document,
      codec:{encodeRow:async()=>{throw Error('browser fixture has no parser');}},
      service:{load:async()=>view,review:async()=>({saveable:true,issues:[]}),write:async()=>view}});
    ui.load().then(()=>{
      const q=label=>document.querySelector('[aria-label="'+label+'"]');
      if(!q('mode（可选） · enum') || q('mode（可选） · enum').options[3].value !== '2') throw Error('enum');
      const input=q('第1行说法1');input.value='浏览器编辑';input.dispatchEvent(new Event('input'));
      [...document.querySelectorAll('button')].find(b=>b.textContent==='下移').click();
      if(ui.controller.snapshot().apps[0].editing[1].phrases[0] !== '浏览器编辑') throw Error('order');
      document.documentElement.dataset.fixtureResult='passed';
    }).catch(()=>{document.documentElement.dataset.fixtureResult='failed';});`;
  const file=path.join(dir,'smoke.html');
  fs.writeFileSync(file,html.replace('<script src="ctl-form.js"></script>',`<script>${source}</script><script>${script}</script>`));
  const result=spawnSync(edge,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
    '--no-default-browser-check',`--user-data-dir=${path.join(dir,'profile')}`,'--virtual-time-budget=1500',
    '--dump-dom',require('node:url').pathToFileURL(file).href],{encoding:'utf8',timeout:20000,windowsHide:true,maxBuffer:4*1024*1024});
  try {
    assert.equal(result.status,0,result.error?.message || 'Edge headless failed');
    assert.match(result.stdout,/data-fixture-result="passed"/);
    assert.doesNotMatch(result.stdout,/data-fixture-result="failed"/);
    assert.match(result.stdout,/未在线核验 · caps 快照时间/);
  } finally {
    // Verify the resolved, freshly-created target stays inside the named TMP
    // workspace before recursive removal. Never remove a caller-supplied path.
    const target=path.resolve(dir), temp=path.resolve(os.tmpdir())+path.sep;
    assert.ok(target.startsWith(temp+'lane-a-form-browser-'));
    try {fs.rmSync(target,{recursive:true,force:true});} catch (_) { /* Edge profile may close later in private TMP. */ }
  }
});
