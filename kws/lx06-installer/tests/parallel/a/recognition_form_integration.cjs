// LX06_TEST_FIXTURE_ONLY. Parent Python owns original native record/store.
const assert=require('node:assert/strict');
const path=require('node:path');
const readline=require('node:readline');
const {createController}=require(path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/recognition-form.js'));
const input=readline.createInterface({input:process.stdin});
const queue=[];input.on('line',line=>{const next=queue.shift();if(next)next(JSON.parse(line));});
function rpc(kind, payload) {
  return new Promise((resolve,reject)=>{
    queue.push(result=>result.ok?resolve(result.result):reject(Error('fixture_refused')));
    process.stdout.write(JSON.stringify({kind,payload})+'\n');
  });
}
(async()=>{
  const service={load:()=>rpc('load'),review:p=>rpc('review',p),writeObserved:p=>rpc('write',p)};
  const c=createController({fixtureOnly:true,service});assert.equal(await c.load(),true);
  c.setField('local.mode','off');assert.equal(await c.preview(),true);
  assert.equal(c.snapshot().report.effective.dispatch,'direct');assert.equal(await c.save(),true);
  assert.equal(c.snapshot().view.effective.dispatch,'direct');
  c.setField('official.mode','model');c.setField('official.connection_id','example');
  c.setField('official.prompt_override','Official $(example) `example`');c.setField('model_enabled',true);
  assert.equal(await c.save(),true);assert.equal(c.snapshot().view.effective.official,'model');
  assert.equal(c.snapshot().view.effective.dispatch,'direct');
  c.setField('local.mode','model');c.setField('local.connection_id','example');c.setField('local.prompt_override','');
  assert.equal(await c.save(),true);assert.equal(c.snapshot().view.effective.dispatch,'listen');
  c.setField('local.connection_id','');c.setField('local.prompt_override','Half configured');
  assert.equal(await c.save(),false);assert.equal(c.snapshot().dirty,true);assert.equal(c.snapshot().uncertain,false);
  assert.equal(await c.load(),true);assert.equal(c.snapshot().view.settings.local.connection_id,'example');
  c.dispose();process.stdout.write(JSON.stringify({done:true,controller_native_store:'passed',runtime_authorized:false})+'\n');
  input.close();
})().catch(()=>{process.stderr.write('fixture integration failed\n');input.close();process.exitCode=1;});
