// LX06_TEST_FIXTURE_ONLY. JSONL to Python's retained native TMP adapter.
const assert = require('node:assert/strict');
const path = require('node:path');
const {createController} = require(path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/recognition-form.js'));
const lines = require('node:readline').createInterface({input:process.stdin});
let waiting;
lines.on('line', line => {const r=JSON.parse(line);const w=waiting;waiting=null;r.ok?w.resolve(r.result):w.reject(Error('refused'));});
function rpc(kind,payload) {return new Promise((resolve,reject)=>{
  assert.equal(waiting == null,true); // one serialized request
  waiting={resolve,reject};process.stdout.write(JSON.stringify({kind,payload})+'\n');
});}
(async()=>{
  const service={load:()=>rpc('load'),review:r=>rpc('review',r),writeObserved:r=>rpc('write',r),
    readback:()=>rpc('readback'),adoptReadback:r=>rpc('adopt',r)};
  const c=createController({fixtureOnly:true,jointObservation:true,service});
  assert.equal(await c.load(),true);c.setField('official.mode','off');c.setRestore('local',true);
  await rpc('fault',1);assert.equal(await c.save(),false);assert.equal(c.snapshot().outcome,'unbind_failed');
  assert.equal(await c.save(),false);await rpc('fault',0);
  assert.equal(await c.load(),true);let s=c.snapshot();assert.equal(s.uncertain,true);
  assert.deepEqual(s.restore,['local']);assert.deepEqual(s.edits,{'official.mode':'off'});
  assert.equal(s.view.effective.official,'regex');assert.equal(s.readback.observation.unbind_required,1);
  assert.equal(await c.adoptReadback(),true);s=c.snapshot();assert.equal(s.uncertain,false);
  assert.equal(s.view.effective.official,'off');assert.equal(s.outcome,'unbind_failed');
  assert.equal(s.observation.binding,2);assert.equal(await c.save(),false);
  c.setField('local.mode','off');assert.equal(await c.save(),true);
  assert.equal(await c.load(),true);assert.equal(c.snapshot().readback.observation.binding,1);
  assert.equal(await c.adoptReadback(),true);c.dispose();
  process.stdout.write(JSON.stringify({done:true,joint_native:'passed',runtime_authorized:false})+'\n');lines.close();
})().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;lines.close();});
