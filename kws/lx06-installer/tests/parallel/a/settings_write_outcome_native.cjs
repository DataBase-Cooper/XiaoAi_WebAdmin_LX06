// LX06_TEST_FIXTURE_ONLY. Live injected owner process, no network/listener.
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
  let mode=0;
  const c=api.createController({fixtureOnly:true,codec:{encodeRow:async()=>{throw Error('untouched');}},
    service:{load:()=>call({kind:'load'}),review:async()=>({saveable:true,issues:[]}),
      writeObserved:request=>call({kind:'write',mode,request}),write:()=>{throw Error('second writer');}}});
  await c.load();c.setField('demo','timeout','end');assert.equal(await c.save(),true);
  assert.equal(c.snapshot().writeOutcome.state,'saved');assert.equal(c.snapshot().apps[0].timeout,'end');
  mode=1;c.setField('demo','timeout','resume');assert.equal(await c.save(),false);
  assert.equal(c.snapshot().writeOutcome.state,'refused');assert.equal(await c.save(),false);
  await c.load();assert.equal(c.snapshot().apps[0].timeout,'end');
  mode=2;c.setField('demo','timeout','resume');assert.equal(await c.save(),false);
  assert.equal(c.snapshot().writeOutcome.state,'sync_uncertain');assert.equal(await c.save(),false);
  await c.load();assert.equal(c.snapshot().apps[0].timeout,'resume');
  assert.equal(c.snapshot().writeOutcome.state,'sync_uncertain');
  // Restore also consumes the existing native transaction and its rc=1.
  assert.equal(await c.restore('demo'),false);assert.equal(c.snapshot().writeOutcome.action,'ctl-restore');
  await c.load();assert.equal(c.snapshot().writeOutcome.state,'sync_uncertain');
  assert.equal(c.snapshot().view.overridden.length,0);
  mode=0;c.setField('demo','timeout','end');assert.equal(await c.save(),true);
  assert.equal(await call({kind:'count'}),5);
  assert.doesNotMatch(JSON.stringify(c.snapshot()),/fixture_opaque/);
  c.dispose();child.stdin.end();
  await new Promise((resolve,reject)=>child.once('close',code=>code===0?resolve():reject(Error(errors))));
  process.stdout.write(JSON.stringify({live_native_outcomes:'passed',writes:5}));
})().catch(error=>{child.kill();console.error(error);process.exitCode=1;});
