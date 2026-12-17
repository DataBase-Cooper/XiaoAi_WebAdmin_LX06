// HOST DOM only: executes the verbatim ORIGINAL modal over actual C HTTP RPC.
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
  const context={$,
    document:{createElement:tag=>new Element(tag),addEventListener(){},activeElement:null},
    api,structuredClone,TextEncoder,URL,codeCopyButton:()=>new Element('button'),
    poller:{cancel(){},every(){throw Error('no background lifecycle replay/poll');}},
    LX06InteractiveFlowCandidate:{fixtureOnly:true}};
  vm.createContext(context);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),context);
  const e=context.originalEntry;await e.open('target.sh',new Element('button'));
  assert.equal(e.mounted,null);e.inputs.get('edit').value=JSON.stringify({flow:'sample'});
  await e.execute(e.schema.actions.find(a=>a.id==='flow_result'));
  assert.equal($('extensionMessage').textContent,'complete');
  assert.equal($('extensionPhase').textContent,'仍有保留义务');
  assert.equal($('extensionPhase').dataset.state,'busy');
  const publicText=Array.from(nodes.values()).map(n=>n.textContent).join('');
  for(const value of ['B'.repeat(32),'synthetic_private'])assert.equal(publicText.includes(value),false);
  e.close();process.stdout.write(JSON.stringify({done:true,original_entry:true,message:'complete'})+'\n');lines.close();
})().catch(error=>{process.stderr.write(error.stack+'\n');process.exitCode=1;lines.close();});
