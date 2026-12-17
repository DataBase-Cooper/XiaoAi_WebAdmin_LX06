// Host DOM and RPC only. Modal functions are extracted from ORIGINAL index.
// RPC returns actual original authenticated C HTTP responses, never fake saves.
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const draft=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const lines=require('node:readline').createInterface({input:process.stdin});let waiting,entry,lookup,replacement;
lines.on('line',line=>{const r=JSON.parse(line),w=waiting;waiting=null;
  if(process.argv[3]==='late'&&w.action==='save') {
    // Actual original close, then the registry is reused by the host DOM
    // model before the old HTTP promise is delivered. The save itself already
    // traversed original HTTP/native store/real TLS, never synthetic dispatch.
    entry.close();replacement=new Element('input');replacement.type='password';replacement.value='D'.repeat(32);
    entry.inputs.set('token',replacement);lookup('extensionMessage').textContent='新窗口输入';
  }
  w.resolve(r.ok?r.result:{ok:false,error:'请求未确认，请读取当前状态'});});
function api(url,payload){return new Promise(resolve=>{
  assert.equal(waiting==null,true);waiting={resolve,action:payload?.action};process.stdout.write(JSON.stringify({path:url,payload})+'\n');
});}
class Element {
  constructor(tag='div'){this.tagName=tag.toUpperCase();this.children=[];this.events={};this.dataset={};
    this.attrs={};this.value='';this.textContent='';this.hidden=false;this.disabled=false;this.type='';}
  append(...nodes){for(const node of nodes){this.children.push(node);if(typeof node==='object')node.parentNode=this;}}
  replaceChildren(...nodes){this.children=[];this.append(...nodes);}
  setAttribute(k,v){this.attrs[k]=String(v);}
  getAttribute(k){return this.attrs[k]??null;}
  hasAttribute(k){return Object.hasOwn(this.attrs,k);}
  get childNodes(){return this.children;}
  removeAttribute(k){delete this.attrs[k];}
  addEventListener(name,fn){(this.events[name]??=[]).push(fn);}
  querySelectorAll(selector){const result=[];const tags=selector.split(',').map(s=>s.toUpperCase());
    for(const node of this.children)if(typeof node==='object'){
      if(tags.includes(node.tagName))result.push(node);result.push(...node.querySelectorAll(selector));}return result;}
  focus(){} reportValidity(){return true;} scrollIntoView(){} getClientRects(){return [1];}
  emit(type){for(const fn of this.events[type]||[])fn({target:this,preventDefault(){}});}
}
(async()=>{
  const nodes=new Map();const $=name=>{if(!nodes.has(name))nodes.set(name,new Element());return nodes.get(name);};
  const document={createElement:tag=>new Element(tag),addEventListener(){},activeElement:null};
  const context={document,$,api,structuredClone,TextEncoder,URL,codeCopyButton:()=>new Element('button'),
    poller:{cancel(){},every(){throw Error('no watcher may be created');}},
    LX06TokenEntryCandidate:{fixtureOnly:true},
    LX06TokenEntryDraft:require(path.join(draft,'token-entry.js'))};
  vm.createContext(context);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),context);
  const e=context.originalEntry,mode=process.argv[3];entry=e;lookup=$;
  if(mode==='production')delete context.LX06TokenEntryCandidate;
  await e.open('target.sh',new Element('button'));
  if(mode==='production') {
    assert.equal(e.mounted,null);e.close();
    process.stdout.write(JSON.stringify({done:true,mode,candidate_mounted:false,runtime_authorized:false})+'\n');
    lines.close();return;
  }
  const form=e.mounted.controller;assert.ok(form.snapshot().recognition.view,'complete form loaded');
  assert.equal(form.snapshot().ctl.apps[0].editing.length,287);
  const token=e.inputs.get('token');assert.equal(token.value,'');assert.match(token.placeholder,/留空/);
  assert.equal(form.snapshot().recognition.dirty,false);
  token.value='C'.repeat(32);token.emit('input');
  assert.equal(form.snapshot().recognition.dirty,true);
  form.recognition.setField('local.mode','off');form.ctl.setField('qishui','timeout','end');
  // Actual original extensionExecute on the action returned by original schema.
  await e.execute(e.schema.actions.find(a=>a.id==='save'));
  if(mode==='late') {
    assert.equal(replacement.value,'D'.repeat(32));assert.equal($('extensionMessage').textContent,'新窗口输入');
    assert.equal(e.mounted,null);
    process.stdout.write(JSON.stringify({done:true,mode,original_entry:'passed',node_version:process.version,runtime_authorized:false})+'\n');
    lines.close();return;
  }
  const state=form.snapshot().recognition;
  assert.equal(state.readbackRequired||state.uncertain,true);assert.equal(token.value,'');
  const message=$('extensionMessage').textContent;
  if(mode==='good')assert.match(message,/同步校验通过/);
  else {assert.equal($('extensionPhase').dataset.state,'error');assert.match(message,/未|失效/);}
  if(mode==='4001')assert.equal(message,'token 已失效，请在手机管理 App 复制新 token 后点『同步 token』');
  const before=message;
  assert.equal(await e.execute(e.schema.actions.find(a=>a.id==='save')),false);
  assert.equal($('extensionMessage').textContent,before);
  assert.equal(await form.readCurrent(),true);
  assert.equal(await form.adoptReadback(),true);
  assert.equal(form.snapshot().recognition.uncertain,false);
  assert.equal(form.snapshot().recognition.readbackRequired,false);
  assert.equal(form.snapshot().recognition.outcome,state.outcome);
  // Neither public projection nor status nodes contain credentials/old record.
  const publicText=JSON.stringify(form.snapshot())+Array.from(nodes.values()).map(n=>n.textContent).join('');
  for(const secret of ['C'.repeat(32),'B'.repeat(32),'synthetic_private'])assert.equal(publicText.includes(secret),false);
  const old=e.mounted;e.close();assert.equal(e.mounted,null);
  assert.equal(await old.execute({id:'save'},false),false);
  process.stdout.write(JSON.stringify({done:true,mode,original_entry:'passed',node_version:process.version,runtime_authorized:false})+'\n');lines.close();
})().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;lines.close();});
