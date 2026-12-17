// LX06_TEST_FIXTURE_ONLY. Each explicit form action enters the real C chain.
'use strict';
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const readline=require('node:readline');
const path=require('node:path');
const api=require(path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/ctl-form.js'));
const child=spawn(process.argv[2],process.argv.slice(3),{stdio:['pipe','pipe','pipe'],windowsHide:true});
const lines=readline.createInterface({input:child.stdout});
let pending=null,errors='';child.stderr.on('data',chunk=>errors+=chunk);
lines.on('line',line=>{const waiter=pending;pending=null;if(!waiter)throw Error('unexpected reply');
  try {const answer=JSON.parse(line);if(!answer.ok)throw Error('owner refused');waiter.resolve(answer.result);}
  catch(error){waiter.reject(error);}});
child.on('error',error=>{pending?.reject(error);pending=null;});
child.on('exit',()=>{pending?.reject(Error('owner exited'));pending=null;});
function call(value) {assert.equal(pending,null);return new Promise((resolve,reject)=>{
  pending={resolve,reject};child.stdin.write(JSON.stringify(value)+'\n');});}
(async()=>{
  let mode=0,at=0,fault=0;
  const c=api.createController({fixtureOnly:true,codec:{encodeRow:async()=>{throw Error('untouched');}},
    service:{load:()=>call({kind:'load'}),review:async()=>({saveable:true,issues:[]}),
      writeObserved:request=>call({kind:'write',mode,at,fault,request}),
      write:()=>{throw Error('second writer');}}});
  assert.equal(await c.load(),true);c.setField('demo','timeout','end');assert.equal(await c.save(),true);
  assert.equal(c.snapshot().writeOutcome.state,'saved');
  // UI review accepts, but original authentication revoked before native entry.
  mode=1;at=1;c.setField('demo','timeout','resume');assert.equal(await c.save(),false);
  assert.equal(c.snapshot().writeOutcome.state,'refused');assert.equal(c.snapshot().edits['LX06-DEMO-CTL-TIMEOUT'],'resume');
  assert.equal(await c.save(),false);assert.equal(await c.restore('demo'),false);
  assert.equal(await call({kind:'count'}),2);
  await c.load();assert.equal(c.snapshot().apps[0].timeout,'end');
  assert.equal(c.snapshot().writeOutcome.state,'refused');
  // Same original session revoked inside the LOCKED native candidate audit.
  at=101;c.setField('demo','timeout','resume');assert.equal(await c.save(),false);
  assert.equal(c.snapshot().writeOutcome.state,'refused');await c.load();
  assert.equal(c.snapshot().apps[0].timeout,'end');
  // Cancel during directory fsync cannot disguise the rename or its warning.
  mode=2;at=203;fault=2;c.setField('demo','timeout','resume');assert.equal(await c.save(),false);
  assert.equal(c.snapshot().writeOutcome.state,'sync_uncertain');await c.load();
  assert.equal(c.snapshot().apps[0].timeout,'resume');assert.equal(c.snapshot().writeOutcome.state,'sync_uncertain');
  // Restore has the same commit and request boundary, no automatic replay.
  mode=1;at=202;assert.equal(await c.restore('demo'),false);
  assert.equal(c.snapshot().writeOutcome.action,'ctl-restore');await c.load();
  assert.equal(c.snapshot().view.overridden.length,0);assert.equal(c.snapshot().writeOutcome.state,'sync_uncertain');
  // Revocation after rename does not turn a completed save into a refusal.
  fault=0;c.setField('demo','timeout','end');assert.equal(await c.save(),true);
  assert.equal(c.snapshot().writeOutcome.state,'saved');assert.equal(await call({kind:'count'}),6);
  assert.doesNotMatch(JSON.stringify(c.snapshot()),/fixture_opaque/);
  c.dispose();child.stdin.end();
  await new Promise((resolve,reject)=>child.once('close',code=>code===0?resolve():reject(Error(errors))));
  process.stdout.write(JSON.stringify({live_guarded_settings:'passed',writes:6}));
})().catch(error=>{child.kill();console.error(error);process.exitCode=1;});
