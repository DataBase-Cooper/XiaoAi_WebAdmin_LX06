/* LX06_TEST_FIXTURE_ONLY. Host-only CLI importer. No writer, analyzer, network,
 * readback or generation. The original view owns ALL report projections. */
'use strict';
const view = require('../../../../docs/plan/parallel-evidence/a/settings-draft/review-bundle-view.js');
const MAX_INPUT_BYTES = 16 * 1024 * 1024;

function consume(raw) {
  const controller = view.createController({fixtureOnly:true});
  try {
    const ticket = controller.begin();
    if (!controller.complete(ticket, raw)) throw Error('review_report_import');
    const state = controller.snapshot();
    return {fixture_only:true, runtime_authorized:false,
      status:'imported-local-review-observation', source_verified:false,
      generated_candidate_checked:false, observation:state.observation};
  } finally { controller.dispose(); }
}

async function main() {
  try {
    const chunks = []; let size = 0;
    for await (const chunk of process.stdin) {
      size += chunk.length;
      if (size > MAX_INPUT_BYTES) throw Error('review_report_import');
      chunks.push(chunk);
    }
    const text = new TextDecoder('utf-8', {fatal:true}).decode(Buffer.concat(chunks, size));
    const result = consume(JSON.parse(text));
    // Publish once after complete projection, including all hidden issues.
    process.stdout.write(JSON.stringify(result) + '\n');
  } catch (_) {
    process.stderr.write('review report import refused\n'); process.exitCode = 2;
  }
}
module.exports = {consume};
if (require.main === module) void main();
