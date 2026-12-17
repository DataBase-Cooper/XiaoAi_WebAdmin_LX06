// LX06_TEST_FIXTURE_ONLY. Form -> borrowed service -> selected native owner.
const assert = require('node:assert/strict');
const path = require('node:path');
const readline = require('node:readline');
const {createController} = require(path.resolve(__dirname, '../../../../../docs/plan/parallel-evidence/a/settings-draft/recognition-form.js'));
const input = readline.createInterface({input:process.stdin}), queue=[];
input.on('line', line => {const next=queue.shift();if(next)next(JSON.parse(line));});
function rpc(page,kind,payload) {
  return new Promise((resolve,reject)=>{
    queue.push(reply=>reply.ok?resolve(reply.result):reject(Error('fixture_refused')));
    process.stdout.write(JSON.stringify({page,kind,payload})+'\n');
  });
}
function controller(page) {
  return createController({fixtureOnly:true,service:{load:()=>rpc(page,'load'),
    review:p=>rpc(page,'review',p),writeObserved:p=>rpc(page,'write',p)}});
}
(async()=>{
  const a=controller(0),b=controller(1);
  assert.equal(await a.load(),true);assert.equal(await b.load(),true);
  assert.equal(a.snapshot().view.effective.dispatch,'direct');
  a.setRestore('local',true);assert.equal(await a.preview(),true);
  assert.equal(a.snapshot().report.effective.dispatch,'listen');
  assert.equal(a.snapshot().view.settings.local.mode,'off');
  assert.equal(await a.save(),true);assert.deepEqual(a.snapshot().restore,[]);
  b.setRestore('local',true);assert.equal(await b.preview(),false);assert.equal(await b.save(),false);
  assert.deepEqual(b.snapshot().restore,['local']);assert.equal(await b.load(),true);
  assert.equal(b.snapshot().view.effective.dispatch,'listen');
  b.setField('official.mode','off');await rpc(1,'sync-fault');
  assert.equal(await b.save(),false);assert.equal(b.snapshot().outcome,'sync_uncertain');
  assert.equal(await b.save(),false);assert.throws(()=>b.setRestore('local',true),/unavailable/);
  await rpc(1,'clear-fault');assert.equal(await b.load(),true);
  assert.equal(b.snapshot().view.effective.official,'off');assert.equal(b.snapshot().outcome,'sync_uncertain');
  assert.equal(await b.save(),false);
  b.setRestore('official',true);await rpc(1,'drop-next');
  assert.equal(await b.save(),false);assert.equal(b.snapshot().outcome,'unknown');
  assert.deepEqual(b.snapshot().restore,['official']);assert.equal(await b.save(),false);
  assert.equal(await b.load(),true);assert.equal(b.snapshot().view.effective.official,'regex');
  assert.equal(b.snapshot().outcome,'unknown');assert.deepEqual(b.snapshot().restore,[]);
  assert.equal(await b.save(),false);a.dispose();b.dispose();
  process.stdout.write(JSON.stringify({done:true,selected_restore:'passed',runtime_authorized:false})+'\n');input.close();
})().catch(error=>{process.stderr.write(String(error.stack)+'\n');input.close();process.exitCode=1;});
