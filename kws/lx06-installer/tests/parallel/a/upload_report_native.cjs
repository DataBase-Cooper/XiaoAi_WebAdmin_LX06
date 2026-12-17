// LX06_TEST_FIXTURE_ONLY. Existing C reports enter via stdin, no RPC or server.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const path = require('node:path');
const {createController} = require(path.resolve(__dirname,
  '../../../../../docs/plan/parallel-evidence/a/settings-draft/upload-report-view.js'));
(async () => {
  const input = JSON.parse(fs.readFileSync(0, 'utf8')), output = [];
  for (const sample of input) {
    let reads = 0;
    const c = createController({fixtureOnly:true, readCurrent:async () => { reads++; return '合成当前状态'; }});
    const ticket = c.begin();
    if (sample.lost) assert.equal(c.lost(ticket), true);
    else assert.equal(c.complete(ticket, sample.report, sample.runError || ''), !sample.invalid);
    const before = c.snapshot();
    assert.equal(c.complete(ticket, sample.report), false);
    assert.equal(await c.read(), true);
    const after = c.snapshot();
    assert.deepEqual(after.observation, before.observation);
    assert.equal(after.phase, before.phase); assert.equal(reads, 1);
    output.push(after); c.dispose();
  }
  process.stdout.write(JSON.stringify(output));
})().catch(() => { process.stderr.write('native report consumer failed\n'); process.exitCode = 1; });
