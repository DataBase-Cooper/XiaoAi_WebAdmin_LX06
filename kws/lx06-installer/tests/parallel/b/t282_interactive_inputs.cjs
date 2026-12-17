// HOST DOM executes the verbatim ORIGINAL extension modal over actual C HTTP.
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const lines=require('node:readline').createInterface({input:process.stdin});let waiting;
lines.on('line',line=>{const r=JSON.parse(line),w=waiting;waiting=null;w(r.ok?r.result:{ok:false,error:'unconfirmed'});});
function api(path,payload){return new Promise(resolve=>{assert.equal(waiting==null,true);waiting=resolve;
  process.stdout.write(JSON.stringify({path,payload})+'\n');});}
class Element {
  constructor(tag='div'){this.tagName=tag.toUpperCase();this.children=[];this.events={};this.dataset={};
    this.attrs={};this.value='';this.textContent='';this.hidden=false;this.disabled=false;this.type='';}
  append(...nodes){for(const node of nodes){this.children.push(node);if(typeof node==='object')node.parentNode=this;}}
  replaceChildren(...nodes){this.children=[];this.append(...nodes);}
  setAttribute(k,v){this.attrs[k]=String(v);} getAttribute(k){return this.attrs[k]??null;}
  hasAttribute(k){return Object.hasOwn(this.attrs,k);} get childNodes(){return this.children;}
  removeAttribute(k){delete this.attrs[k];} addEventListener(k,fn){(this.events[k]??=[]).push(fn);}
  querySelectorAll(selector){const found=[],tags=selector.split(',').map(s=>s.toUpperCase());
    for(const n of this.children)if(typeof n==='object'){if(tags.includes(n.tagName))found.push(n);found.push(...n.querySelectorAll(selector));}return found;}
  focus(){} reportValidity(){return true;} scrollIntoView(){} getClientRects(){return [1];}
}
(async()=>{
  const nodes=new Map(),$=name=>{if(!nodes.has(name))nodes.set(name,new Element());return nodes.get(name);};
  const context={$,document:{createElement:tag=>new Element(tag),addEventListener(){},activeElement:null},
    api,structuredClone,TextEncoder,URL,codeCopyButton:()=>new Element('button'),
    poller:{cancel(){},every(){throw Error('no background work or replay');}},
    LX06InteractiveFlowCandidate:{fixtureOnly:true}};
  vm.createContext(context);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),context);
  const e=context.originalEntry;await e.open('target.sh',new Element('button'));
  assert.equal(e.mounted,null);assert.equal(e.inputs.get('edit').extensionLabel.hidden,true);
  const field=key=>$('extensionFields').querySelectorAll('input,select').find(n=>n.name===key);
  for(const [key,value] of Object.entries({FIRST:'page first',SECOND:'page second',N:'2',FLAG:'true'})) {
    assert.ok(field(key),'actual declared control '+key);field(key).value=value;
  }
  assert.equal(field('OPTIONAL').value,'');
  await e.execute(e.schema.actions.find(a=>a.id==='flow_run'));
  const supplied=JSON.parse(e.inputs.get('edit').value).inputs;
  assert.deepEqual(supplied,{FIRST:'page first',SECOND:'page second',N:2,FLAG:true});
  await e.execute(e.schema.actions.find(a=>a.id==='flow_result'));
  assert.equal($('extensionMessage').textContent,'result:page second');
  assert.equal($('extensionPhase').dataset.state,'busy');
  e.close();await e.open('target.sh',new Element('button'));
  for(const key of ['FIRST','SECOND','N','FLAG','OPTIONAL'])assert.equal(field(key).value,'','no input restore');
  e.close();process.stdout.write(JSON.stringify({done:true,original_entry:true,result:'result:page second',zero_replay:true})+'\n');lines.close();
})().catch(error=>{process.stderr.write(error.stack+'\n');process.exitCode=1;lines.close();});
