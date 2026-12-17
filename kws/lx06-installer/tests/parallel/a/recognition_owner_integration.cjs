// LX06_TEST_FIXTURE_ONLY. Real controller -> original loaded native owner.
const assert = require('node:assert/strict');
const path = require('node:path');
const readline = require('node:readline');
const {createController} = require(path.resolve(__dirname, '../../../../../docs/plan/parallel-evidence/a/settings-draft/recognition-form.js'));
const input = readline.createInterface({input:process.stdin});
const queue = [];
input.on('line', line => {const next=queue.shift();if(next)next(JSON.parse(line));});
function rpc(page, kind, payload) {
  return new Promise((resolve,reject) => {
    queue.push(reply => reply.ok ? resolve(reply.result) : reject(Error('fixture_refused')));
    process.stdout.write(JSON.stringify({page,kind,payload})+'\n');
  });
}
function controller(page) {
  return createController({fixtureOnly:true, service:{load:()=>rpc(page,'load'),
    review:p=>rpc(page,'review',p),writeObserved:p=>rpc(page,'write',p)}});
}
(async () => {
  const a=controller(0), b=controller(1);
  assert.equal(await a.load(),true);assert.equal(await b.load(),true);
  a.setField('local.mode','off');assert.equal(await a.preview(),true);assert.equal(await a.save(),true);
  b.setField('official.mode','off');assert.equal(await b.preview(),false);
  assert.equal(b.snapshot().report.saveable,false);assert.equal(await b.save(),false);
  assert.equal(b.snapshot().edits['official.mode'],'off');
  assert.equal(await b.load(),true);assert.equal(b.snapshot().view.effective.dispatch,'direct');
  b.setField('official.mode','off');assert.equal(await b.save(),true);
  a.setField('local.mode','regex');assert.equal(await a.save(),false);assert.equal(a.snapshot().dirty,true);
  assert.equal(await a.load(),true);assert.equal(a.snapshot().view.effective.official,'off');
  a.setField('local.mode','regex');assert.equal(await a.save(),true);
  a.dispose();b.dispose();
  process.stdout.write(JSON.stringify({done:true,loaded_owner:'passed',runtime_authorized:false})+'\n');input.close();
})().catch(error => {process.stderr.write(String(error.stack)+'\n');input.close();process.exitCode=1;});
