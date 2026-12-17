/* LX06_TEST_FIXTURE_ONLY. Exercise the CLI boundary; original view owns decisions. */
'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const path = require('node:path');
const driver = path.resolve(__dirname, '../../../scripts/bridge-generator/review_report_draft.cjs');
const {consume} = require(driver);
const original = require('../../../../../docs/plan/parallel-evidence/a/settings-draft/review-bundle-view.js');
const sample = () => ({fixture_only:true, runtime_authorized:false,
  receipt:{audit_accepted:1, managed_result:0, release_failed:0},
  analysis:{status:'offline_unverified', runtime_authorized:false, saveable:true, complete:false,
    issues:[{kind:'pair_analysis_unchecked', severity:'pending', locations:[], examined_pairs:1, total_pairs:2}]}});
const cli = input => spawnSync(process.execPath, [driver], {input, maxBuffer:1024*1024});

test('CLI reuses the original entire observation and explicitly disclaims candidate/source checks', () => {
  const raw = sample(), c = original.createController({fixtureOnly:true});
  const t = c.begin(); assert.equal(c.complete(t, raw), true);
  const actual = consume(raw);
  assert.deepEqual(actual.observation, c.snapshot().observation); c.dispose();
  assert.equal(actual.runtime_authorized, false);
  assert.equal(actual.source_verified, false); assert.equal(actual.generated_candidate_checked, false);
  assert.equal(actual.observation.report.analysis.complete, false);
});
test('each import has its own ticket and cannot reuse the preceding valid observation', () => {
  const valid = consume(sample());
  assert.throws(() => consume({status:200})); assert.throws(() => consume(null));
  assert.deepEqual(consume(sample()), valid);
});
test('same strict receipt rejection and hidden issue validation apply in CLI', () => {
  for (const key of ['audit_accepted', 'managed_result', 'release_failed']) {
    const raw = sample(); raw.receipt[key] = '0'; assert.throws(() => consume(raw));
  }
  const raw = sample();
  raw.analysis.issues = Array.from({length:201}, () => sample().analysis.issues[0]);
  const result = consume(raw).observation.report.analysis;
  assert.equal(result.total, 201); assert.equal(result.shown, 200); assert.equal(result.omitted, 1);
  assert.equal(result.counts.pending, 201);
  raw.analysis.issues[200] = {kind:'synthetic_private', severity:'pending', locations:[]};
  assert.throws(() => consume(raw));
});
test('standalone output is LF JSON with private extensions removed, including ANSI escapes', () => {
  const raw = sample(); raw.private = '\u001b[31msynthetic_private';
  raw.analysis.issues[0].phrase = 'synthetic_private';
  const p = cli(Buffer.from(JSON.stringify(raw)));
  assert.equal(p.status, 0); assert.equal(p.stderr.length, 0);
  assert.deepEqual(JSON.parse(p.stdout), consume(raw));
  assert.equal(p.stdout.at(-1), 10); assert.equal(p.stdout.includes(13), false);
  assert.equal(p.stdout.includes('synthetic_private'), false); assert.equal(p.stdout.includes(27), false);
});
test('standalone malformed UTF-8 and JSON are atomic private refusals', () => {
  const badUtf8 = Buffer.concat([Buffer.from(JSON.stringify(sample()).slice(0,-1)+',"private":"'),
    Buffer.from([0xff]), Buffer.from('"}')]);
  for (const raw of [Buffer.alloc(0), Buffer.from('{synthetic_private'), badUtf8,
    Buffer.from('null'), Buffer.from('[]'), Buffer.from(JSON.stringify(sample())+'{}')]) {
    const p = cli(raw); assert.equal(p.status, 2); assert.equal(p.stdout.length, 0);
    assert.equal(p.stderr.toString(), 'review report import refused\n');
  }
});
test('host input byte budget refuses oversize without publishing partial JSON', () => {
  const valid = Buffer.from(JSON.stringify(sample()));
  const atLimit = Buffer.concat([valid, Buffer.alloc(16*1024*1024-valid.length, 32)]);
  const accepted = cli(atLimit); assert.equal(accepted.status, 0, accepted.stderr.toString());
  const refused = cli(Buffer.concat([atLimit, Buffer.from(' ')]));
  assert.equal(refused.status, 2); assert.equal(refused.stdout.length, 0);
  assert.equal(refused.stderr.toString(), 'review report import refused\n');
});
