// HOST ONLY: original two controllers and real authenticated socket transport.
const assert=require('node:assert/strict');
const path=require('node:path');
const {createController}=require(path.resolve(__dirname,
  '../../../../../docs/plan/parallel-evidence/a/settings-draft/target-settings-form.js'));
const lines=require('node:readline').createInterface({input:process.stdin});let waiting;
lines.on('line',line=>{const r=JSON.parse(line),w=waiting;waiting=null;r.ok?w.resolve(r.result):w.reject(Error('refused'));});
function rpc(kind,payload) {return new Promise((resolve,reject)=>{
  assert.equal(waiting==null,true);waiting={resolve,reject};process.stdout.write(JSON.stringify({kind,payload})+'\n');
});}
(async()=>{
  const service={load:()=>rpc('load'),review:r=>rpc('review',r),writeObserved:r=>rpc('write',r),
    readback:()=>rpc('readback'),adoptReadback:r=>rpc('adopt',r)};
  const c=createController({fixtureOnly:true,jointObservation:true,service,
    codec:{encodeRow:()=>{throw Error('untouched');}}});
  assert.equal(await c.load(),true);assert.equal(c.snapshot().ctl.apps[0].editing.length,287);
  c.recognition.setField('official.mode','off');c.ctl.setField('qishui','timeout','end');
  await rpc('fault','partial');assert.equal(await c.save(),false);
  assert.equal(c.snapshot().recognition.outcome,'unbind_failed');
  assert.equal(c.snapshot().recognition.edits['official.mode'],'off');
  assert.equal(c.snapshot().ctl.apps[0].timeout,'end');
  assert.equal(await c.save(),false);assert.equal(await c.ctl.save(),false);
  assert.throws(()=>c.ctl.setField('qishui','timeout','resume'),/unavailable/);
  await rpc('fault','none');assert.equal(await c.readCurrent(),true);
  assert.equal(c.snapshot().recognition.readback.observation.unbind_required,1);
  assert.equal(c.snapshot().recognition.outcome,'unbind_failed');
  assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().recognition.observation.binding,2);
  assert.equal(c.snapshot().recognition.outcome,'unbind_failed');
  // A separate explicit user edit, not read/adopt, may finish the original clear.
  c.ctl.setField('qishui','timeout','resume');assert.equal(await c.save(),true);
  assert.equal(c.snapshot().recognition.readbackRequired,true);assert.equal(await c.save(),false);
  assert.equal(await c.readCurrent(),true);assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().recognition.observation.binding,1);
  c.recognition.setRestore('official',true);c.ctl.setRestore('qishui',true);
  assert.equal(await c.save(),true);assert.equal(await c.readCurrent(),true);
  assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().recognition.view.effective.official,'regex');
  assert.equal(c.snapshot().ctl.view.overridden.includes('LX06-QISHUI-CTL-TIMEOUT'),false);
  await rpc('binding','target');assert.equal(await c.readCurrent(),true);assert.equal(await c.adoptReadback(),true);
  c.recognition.setField('official.mode','off');c.ctl.setField('qishui','timeout','end');
  await rpc('fault','lost');assert.equal(await c.save(),false);
  assert.equal(c.snapshot().recognition.outcome,'unknown');assert.equal(await c.save(),false);
  await rpc('fault','none');assert.equal(await c.readCurrent(),true);
  assert.equal(c.snapshot().recognition.readback.observation.binding,1);
  assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().recognition.outcome,'unknown');
  c.dispose();process.stdout.write(JSON.stringify({done:true,joint_settings:'passed',runtime_authorized:false})+'\n');lines.close();
})().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;lines.close();});
