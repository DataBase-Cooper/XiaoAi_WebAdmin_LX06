// HOST ONLY: both original controllers -> original HTTP -> original owner.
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
  const c=createController({fixtureOnly:true,service,codec:{encodeRow:()=>{throw Error('untouched');}}});
  assert.equal(await c.load(),true);
  assert.equal(c.snapshot().ctl.apps[0].editing.length,287);
  c.recognition.setField('local.mode','off');c.ctl.setField('qishui','timeout','end');
  assert.equal(await c.save(),true);assert.equal(c.snapshot().recognition.readbackRequired,true);
  assert.throws(()=>c.ctl.setField('qishui','timeout','resume'),/unavailable/);
  assert.equal(await c.ctl.save(),false);assert.equal(await c.save(),false);
  assert.equal(await c.readCurrent(),true);assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().recognition.view.settings.local.mode,'off');
  assert.equal(c.snapshot().ctl.apps[0].timeout,'end');
  // A CTL-only edit still enables the one shared save; recognition stays off.
  c.ctl.setField('qishui','timeout','resume');assert.equal(c.snapshot().recognition.dirty,true);
  assert.equal(await c.save(),true);
  assert.equal(await c.readCurrent(),true);assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().ctl.apps[0].timeout,'resume');
  // Restore in the same retained transaction as recognition, through the
  // original HTTP/native path. Selection and preview do not consume a write.
  assert.ok(c.snapshot().ctl.view.overridden.includes('LX06-QISHUI-CTL-TIMEOUT'));
  c.ctl.setRestore('qishui',true);c.recognition.setRestore('local',true);
  assert.equal(await c.preview(),true);assert.deepEqual(c.snapshot().ctl.restoreGroups,['qishui']);
  assert.equal(await c.save(),true);
  assert.throws(()=>c.ctl.setRestore('qishui',false),/unavailable/);
  assert.equal(await c.readCurrent(),true);assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().recognition.view.settings.local.mode,'regex');
  assert.equal(c.snapshot().ctl.view.overridden.includes('LX06-QISHUI-CTL-TIMEOUT'),false);
  assert.deepEqual(c.snapshot().ctl.restoreGroups,[]);
  c.dispose();process.stdout.write(JSON.stringify({done:true,target_settings:'passed',runtime_authorized:false})+'\n');lines.close();
})().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;lines.close();});
