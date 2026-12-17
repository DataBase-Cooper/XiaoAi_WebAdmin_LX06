'use strict';
// Original product API and modal. The DOM and fetch boundary carry real C
// responses over this local test RPC; no candidate capability is installed.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const lines=require('node:readline').createInterface({input:process.stdin});let pending;
lines.on('line',line=>{const response=JSON.parse(line),p=pending;pending=null;p.resolve({ok:response.status>=200&&response.status<300,status:response.status,json:async()=>response.result});});
const fetch=(url,options)=>new Promise(resolve=>{assert.equal(pending==null,true);pending={resolve};process.stdout.write(JSON.stringify({path:url,payload:options.body?JSON.parse(options.body):null,headers:options.headers})+'\n');});
class Element {
 constructor(tag='div'){this.tagName=tag.toUpperCase();this.children=[];this.events={};this.dataset={};this.attrs={};this.value='';this.textContent='';this.hidden=false;this.disabled=false;this.type='';}
 append(...nodes){for(const n of nodes){this.children.push(n);if(typeof n==='object')n.parentNode=this;}}
 replaceChildren(...nodes){this.children=[];this.append(...nodes);}setAttribute(k,v){this.attrs[k]=String(v);}getAttribute(k){return this.attrs[k]??null;}hasAttribute(k){return Object.hasOwn(this.attrs,k);}removeAttribute(k){delete this.attrs[k];}
 addEventListener(k,fn){(this.events[k]??=[]).push(fn);}querySelectorAll(selector){const result=[],tags=selector.split(',').map(x=>x.toUpperCase());for(const n of this.children)if(typeof n==='object'){if(tags.includes(n.tagName))result.push(n);result.push(...n.querySelectorAll(selector));}return result;}
 focus(){}reportValidity(){return true;}scrollIntoView(){}getClientRects(){return [1];}emit(type){return Promise.all((this.events[type]||[]).map(fn=>fn({target:this,preventDefault(){}})));}
}
(async()=>{
 const html=fs.readFileSync(process.argv[2],'utf8'),api=html.slice(html.indexOf('  const api ='),html.indexOf('  /* ---------- 空间',html.indexOf('  const api ='))),modal=html.slice(html.indexOf('  let tokenEntry ='),html.indexOf('  /* ---------- End script extension modal'));
 assert.ok(api.includes('fetch(path'));assert.ok(modal.includes('const openExtension'));
 const nodes=new Map(),$=name=>{if(!nodes.has(name))nodes.set(name,new Element());return nodes.get(name);};
 const document={createElement:tag=>new Element(tag),addEventListener(){},activeElement:null};
 const context={document,$,fetch,structuredClone,TextEncoder,URL,AbortController,setTimeout,clearTimeout,codeCopyButton:()=>new Element('button'),poller:{cancel(){},every(){throw Error('normal token entry must not create a polling watcher');}}};
 vm.createContext(context);vm.runInContext('const reads=new Map();let readGeneration=0;const showLoginPage=()=>{};\n'+api+'\n'+modal+'\nglobalThis.originalEntry={open:openExtension,execute:extensionExecute,close:closeExtension,get inputs(){return extensionInputs;},get schema(){return extensionSchema;},get native(){return nativeToken;}};',context);
 const e=context.originalEntry,mode=process.argv[3];assert.equal(context.LX06TokenEntryCandidate,undefined);await e.open('target.sh',new Element('button'));assert.ok(e.native);assert.equal(e.inputs.get('host').value,'127.0.0.1');assert.equal(e.inputs.get('token').value,'');assert.equal($('extensionActions').children.filter(x=>!x.hidden)[0].textContent,'同步 token');
 e.inputs.get('token').value='local_test_token_'+'x'.repeat(32);await e.execute(e.schema.actions.find(x=>x.id===e.native.action));assert.equal(e.inputs.get('token').value,'');assert.equal(e.native.spent,true);assert.equal($('extensionRetry').hidden,false);
 if(mode==='4001'){assert.match($('extensionMessage').textContent,/4001/);assert.equal($('extensionPhase').dataset.state,'error');}else {assert.match($('extensionMessage').textContent,/能力确认成功/);assert.equal($('extensionPhase').dataset.state,'ready');}
 const before=$('extensionMessage').textContent;await e.execute(e.schema.actions.find(x=>x.id===e.native.action));assert.equal($('extensionMessage').textContent,before);
 await $('extensionRetry').emit('click');assert.equal(e.native.spent,false);assert.equal(e.inputs.get('token').value,'');
 e.close();assert.equal(e.native,null);process.stdout.write(JSON.stringify({done:true,mode,normal_modal:true,original_api:true,replay_no_request:true,readback_no_save:true,node:process.version})+'\n');lines.close();
})().catch(error=>{process.stderr.write(error.stack+'\n');process.exitCode=1;lines.close();});

