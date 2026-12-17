// LX06_TEST_FIXTURE_ONLY. Existing C wire response via stdin; no service.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const path = require('node:path');
const {createController} = require(path.resolve(__dirname,
  '../../../../../docs/plan/parallel-evidence/a/settings-draft/upload-report-view.js'));
(async () => {
  const out=[];
  for (const sample of JSON.parse(fs.readFileSync(0,'utf8'))) {
    const c=createController({fixtureOnly:true,readCurrent:async () => '合成当前状态'}), t=c.begin();
    if (sample.lost) assert.equal(c.lost(t),true);
    else assert.equal(c.receive(t,sample.response),!sample.invalid);
    const before=c.snapshot(); assert.equal(c.receive(t,sample.response),false);
    assert.equal(await c.read(),true);
    const after=c.snapshot();
    assert.equal(after.phase,before.phase); assert.deepEqual(after.http,before.http);
    assert.deepEqual(after.observation,before.observation); out.push(after); c.dispose();
  }
  process.stdout.write(JSON.stringify(out));
})().catch(() => { process.stderr.write('native upload response consumer failed\n'); process.exitCode=1; });
