// LX06_TEST_FIXTURE_ONLY. Actual C observations arrive via stdin; no RPC.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {createController} = require(path.resolve(__dirname,
  '../../../../../docs/plan/parallel-evidence/a/settings-draft/uninstall-report-view.js'));
(async () => {
  const input=JSON.parse(fs.readFileSync(0,'utf8')), output=[];
  for (const sample of input) {
    let reads=0;
    const c=createController({fixtureOnly:true,readCurrent:async () => { reads++; return '合成当前状态'; }});
    const t=c.begin();
    const accepted=sample.lost ? c.lost(t) : sample.response ? c.receive(t,sample.response) : c.complete(t,sample.report);
    assert.equal(accepted,!sample.invalid);
    const before=c.snapshot();
    assert.equal(c.complete(t,sample.report),false);
    assert.equal(c.lost(t),false);
    assert.equal(await c.read(),true);
    const after=c.snapshot();
    assert.deepEqual(after.observation,before.observation);
    assert.deepEqual(after.http,before.http); assert.equal(after.phase,before.phase);
    assert.equal(reads,1); output.push(after); c.dispose();
  }
  process.stdout.write(JSON.stringify(output));
})().catch(() => { process.stderr.write('native uninstall consumer failed\n'); process.exitCode=1; });
