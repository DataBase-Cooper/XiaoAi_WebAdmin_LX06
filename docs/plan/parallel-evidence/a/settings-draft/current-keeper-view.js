/* LX06_TEST_FIXTURE_ONLY. Numeric projection of the ORIGINAL keeper reader.
 * Explicit read-time observation; no RPC, process control, polling or storage. */
(function (scope) {
  'use strict';
  function summarize(raw) {
    if (typeof raw !== 'string' || !raw.length || raw.length > 2048) throw Error('keeper_view');
    const v = JSON.parse(raw);
    if (!v || v.fixture_only !== true || typeof v.available !== 'boolean') throw Error('keeper_view');
    const note = '读取时的 keeper 快照；与原操作分别核对，设备就绪状态仍待验证。';
    // Failure hides ALL cached numeric fields and arbitrary daemon diagnostics.
    if (!v.available) return note + '\nkeeper 当前不可读；任务、安全模式和资源状态未知。';
    if (typeof v.safe !== 'boolean' || typeof v.target_present !== 'boolean' ||
        !Number.isInteger(v.jobs) || v.jobs < 0 || v.jobs > 8 ||
        !Number.isInteger(v.members) || v.members < 0 || v.members > 0xffffffff ||
        !Number.isSafeInteger(v.rss_kb) || v.rss_kb < 0 ||
        !Number.isSafeInteger(v.budget_kb) || v.budget_kb < 0 ||
        (v.target_present && v.jobs === 0) || (!v.target_present && v.members !== 0)) throw Error('keeper_view');
    return [note, `安全模式：${v.safe ? '已开启' : '未开启'}；保留任务：${v.jobs}。`,
      `受管任务 RSS：${v.rss_kb} KiB；keeper 报告预算：${v.budget_kb} KiB。`,
      v.target_present ? `本次目标仍有受管任务记录；观察到成员 ${v.members}，可能处于运行或停止过程中。` :
        '本次目标未出现在任务快照中；不据此确认所有资源已释放。',
      '常驻登记、绑定、音频及同步结果另行核对。'].join('\n');
  }
  function createReader({fixtureOnly, load} = {}) {
    if (fixtureOnly !== true) throw Error('fixture_only');
    if (typeof load !== 'function') throw Error('read_callback');
    return async () => summarize(await load());
  }
  const api = {summarize, createReader};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else scope.LX06CurrentKeeperDraft = api;
})(globalThis);
