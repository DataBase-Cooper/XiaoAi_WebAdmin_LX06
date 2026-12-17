// LX06_TEST_FIXTURE_ONLY. stdin is a private local test handoff, never a route.
const fs = require('node:fs');
const path = require('node:path');
const view = require(path.resolve(__dirname,
  '../../../../../docs/plan/parallel-evidence/a/settings-draft/review-bundle-view.js'));
(async () => {
  const output = [];
  for (const sample of JSON.parse(fs.readFileSync(0, 'utf8'))) {
    const c = view.createController({fixtureOnly:true, readCurrent:async () => '合成当前状态'});
    const ticket = c.begin();
    if (sample.lost) c.lost(ticket);
    else c.complete(ticket, sample.result);
    await c.read();
    output.push(c.snapshot()); c.dispose();
  }
  process.stdout.write(JSON.stringify(output));
})().catch(() => { process.stderr.write('fixture_driver_failed\n'); process.exitCode = 1; });
