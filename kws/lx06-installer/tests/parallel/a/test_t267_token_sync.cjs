'use strict';
const assert=require('node:assert/strict');
const {TokenSyncForm}=require('../../../../../docs/plan/parallel-evidence/a/settings-draft/token-sync-form.js');
(async()=>{
  let calls=[],lost=false;
  const form=new TokenSyncForm(async(op,payload)=>{
    calls.push([op,payload]);
    if(op===3)return {view:{revision:'current'}};
    if(op===4)return {adopted:true};
    if(op===1)return {approval:'once'};
    if(lost)throw Error('response_lost');
    return {saved:'committed',sync:'pending'};
  });
  await assert.rejects(form.save({token:'sample'}),/readback/);
  await form.readback();assert.deepEqual(calls.map(x=>x[0]),[3,4]);
  assert.deepEqual(await form.save({token:'sample'}),{saved:'committed',sync:'pending'});
  assert.deepEqual(calls.map(x=>x[0]),[3,4,1,2]);
  assert.equal(form.revision,null);await assert.rejects(form.save({}),/readback/);
  await form.readback();lost=true;await assert.rejects(form.save({token:'sample'}),/response_lost/);
  const length=calls.length;await assert.rejects(form.save({}),/readback/);assert.equal(calls.length,length);
  await form.readback();assert.equal(calls.length,length+2);
  console.log('token controller: 5 cases; explicit save, pending, response loss, readback, zero replay');
})().catch(e=>{console.error(e);process.exitCode=1;});
