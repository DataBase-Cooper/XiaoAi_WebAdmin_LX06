// LX06_TEST_FIXTURE_ONLY. Controller -> private host -> original native store.
'use strict';
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const readline=require('node:readline');
const path=require('node:path');
const api=require(path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/ctl-form.js'));
const child=spawn(process.argv[2],process.argv.slice(3),{stdio:['pipe','pipe','pipe'],windowsHide:true});
const lines=readline.createInterface({input:child.stdout});
let pending=null,errors='';child.stderr.on('data',chunk=>errors+=chunk);
lines.on('line',line=>{const waiter=pending;pending=null;if(!waiter)throw Error('unexpected owner reply');
  try {const answer=JSON.parse(line);if(!answer.ok)throw Error('owner refused');waiter.resolve(answer.result);}
  catch(error){waiter.reject(error);}});
child.on('error',error=>{pending?.reject(error);pending=null;});
child.on('exit',()=>{pending?.reject(Error('owner exited'));pending=null;});
function call(value) {assert.equal(pending,null);return new Promise((resolve,reject)=>{
  pending={resolve,reject};child.stdin.write(JSON.stringify(value)+'\n');});}
(async()=>{
  const c=api.createController({fixtureOnly:true,codec:{encodeRow:async()=>{throw Error('untouched');}},
    service:{load:()=>call({kind:'load'}),review:async()=>({saveable:true,issues:[]}),
      writeObserved:request=>call({kind:'write',request}),write:()=>{throw Error('legacy downgrade');}}});
  assert.equal(await c.load(),true);
  c.setField('demo','timeout','resume');
  await call({kind:'other',value:'end'});
  assert.equal(await c.save(),false);
  assert.equal(c.snapshot().writeOutcome.state,'refused');
  assert.equal(c.snapshot().edits['LX06-DEMO-CTL-TIMEOUT'],'resume');
  assert.equal(await c.save(),false);assert.equal(await call({kind:'count'}),1);
  assert.equal(await c.load(),true);assert.equal(c.snapshot().apps[0].timeout,'end');
  // A stale restore must not erase a value another page just saved.
  await call({kind:'other',value:'resume'});
  assert.equal(await c.restore('demo'),false);
  assert.equal(c.snapshot().writeOutcome.action,'ctl-restore');
  assert.equal(await c.restore('demo'),false);assert.equal(await call({kind:'count'}),2);
  assert.equal(await c.load(),true);assert.equal(c.snapshot().apps[0].timeout,'resume');
  c.setField('demo','timeout','end');assert.equal(await c.save(),true);
  // Success advanced the SAME native revision; no hidden load is needed.
  c.setField('demo','timeout','resume');assert.equal(await c.save(),true);
  assert.equal(await c.restore('demo'),true);
  assert.equal(await call({kind:'count'}),5);
  assert.doesNotMatch(JSON.stringify(c.snapshot()),/fixture_opaque|record_ready|record_present/);
  c.dispose();child.stdin.end();
  await new Promise((resolve,reject)=>child.once('close',code=>code===0?resolve():reject(Error(errors))));
  process.stdout.write(JSON.stringify({loaded_record_form:'passed',writes:5}));
})().catch(error=>{child.kill();console.error(error);process.exitCode=1;});
