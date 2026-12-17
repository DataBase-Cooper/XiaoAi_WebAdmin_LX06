'use strict';
const assert=require('node:assert/strict');
const {TokenSyncForm}=require('../../../../../docs/plan/parallel-evidence/a/settings-draft/token-sync-form.js');
const lines=require('node:readline').createInterface({input:process.stdin});let waiting;
lines.on('line',line=>{const r=JSON.parse(line),w=waiting;waiting=null;r.ok?w.resolve(r.result):w.reject(Error('response_lost'));});
function rpc(payload) {return new Promise((resolve,reject)=>{
  assert.equal(waiting==null,true);waiting={resolve,reject};process.stdout.write(JSON.stringify(payload)+'\n');
});}
(async()=>{
  const form=new TokenSyncForm((op,payload)=>rpc({op,payload}));
  const ports=process.argv[3]?.split(',');
  const values=(token,i)=>({token:token.repeat(32),...(ports?{port:ports[i]}:{})});
  await form.readback();assert.equal((await form.save(values('B',0))).sync,process.argv[2]||'pending');
  await assert.rejects(form.save({}),/readback_required/);
  await form.readback();await rpc({fault:'lost'});
  await assert.rejects(form.save(values('C',1)),/response_lost/);
  await assert.rejects(form.save({}),/readback_required/);
  await rpc({fault:'none'});await form.readback();
  assert.equal(form.result.saved,'unconfirmed');
  process.stdout.write(JSON.stringify({done:true})+'\n');lines.close();
})().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;lines.close();});
