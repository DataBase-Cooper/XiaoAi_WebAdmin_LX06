// HOST FIXTURE ONLY. Original controller -> Python -> retained native owner.
const assert = require('node:assert/strict');
const path = require('node:path');
const {createController} = require(path.resolve(__dirname,
  '../../../../../docs/plan/parallel-evidence/a/settings-draft/recognition-form.js'));
const lines = require('node:readline').createInterface({input:process.stdin});
let waiting;
lines.on('line', line => {const r=JSON.parse(line), w=waiting;waiting=null;
  r.ok?w.resolve(r.result):w.reject(Error('refused'));});
function rpc(kind,payload) {return new Promise((resolve,reject)=>{
  assert.equal(waiting == null,true);waiting={resolve,reject};
  process.stdout.write(JSON.stringify({kind,payload})+'\n');
});}
(async()=>{
  let full;
  const service={load:async()=>{const v=await rpc('load');full=v.ctl;return v;},
    review:r=>rpc('review',r), writeObserved:r=>rpc('write',r),
    readback:()=>rpc('readback'), adoptReadback:r=>rpc('adopt',r)};
  const c=createController({fixtureOnly:true,explicitReadback:true,service});
  assert.equal(await c.load(),true);assert.equal(full.apps[0].rows.length,287);
  assert.ok(Buffer.byteLength(JSON.stringify(full))>8192);
  assert.equal(c.snapshot().view.ctl,undefined); // existing allowlist remains
  c.setField('local.mode','off');assert.equal(await c.preview(),true);
  assert.equal(await c.save(),true);assert.equal(c.snapshot().outcome,'saved');
  assert.equal(c.snapshot().uncertain,false);assert.equal(c.snapshot().readbackRequired,true);
  assert.throws(()=>c.setField('local.mode','regex'),/unavailable/);
  assert.equal(await c.save(),false);assert.equal(await c.preview(),false);
  assert.equal(await c.load(),true);assert.equal(c.snapshot().outcome,'saved');
  assert.equal(await c.save(),false);assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().readbackRequired,false);
  c.setRestore('local',true);assert.equal(await c.save(),true);
  assert.equal(c.snapshot().view.effective.dispatch,'listen');
  assert.equal(await c.load(),true);assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().outcome,'saved');assert.equal(c.snapshot().observation,null);
  c.dispose();process.stdout.write(JSON.stringify({done:true,complete_target:'passed',runtime_authorized:false})+'\n');
  lines.close();
})().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;lines.close();});
