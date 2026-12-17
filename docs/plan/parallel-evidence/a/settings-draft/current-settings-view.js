/* LX06_TEST_FIXTURE_ONLY. Consume the EXISTING native public ctl view.
 * Text is a read-time configuration snapshot, never a runtime/readiness grant.
 * No parser for scripts, caps validation, HTTP, storage or mutation entry. */
(function (scope) {
  'use strict';
  function summarize(raw) {
    // Accept serialized owner output only; no host getters or exception text.
    if (typeof raw !== 'string' || !raw.length || raw.length > 8192) throw Error('public_view');
    const v = JSON.parse(raw);
    const text = x => typeof x === 'string' && x.length <= 8192;
    const timing = x => x && Number.isInteger(x.start_ms) && x.start_ms >= 1000 && x.start_ms <= 15000 &&
      Number.isInteger(x.max_ms) && x.max_ms >= 3000 && x.max_ms <= 15000;
    if (!v || v.version !== 1 || v.status !== 'offline_unverified' || !timing(v.channel) ||
        !text(v.channel.local) || !text(v.channel.official) || !Array.isArray(v.apps) || v.apps.length > 16 ||
        !Array.isArray(v.overridden) || v.overridden.length > 128 || !v.overridden.every(text)) throw Error('public_view');
    const lines = ['读取时的有效配置快照；运行、同步和设备就绪状态另行核对。',
      `入口说法：本地${v.channel.local ? '已配置' : '为空'}，官方${v.channel.official ? '已配置' : '为空'}。`,
      `入口听窗：等开口 ${v.channel.start_ms} ms，开口后上限 ${v.channel.max_ms} ms。`,
      `已声明 App：${v.apps.length}；保存的覆盖键：${v.overridden.length}。`];
    const seen = new Set();
    for (const app of v.apps) {
      if (!app || typeof app.app !== 'string' || !/^[a-z][a-z0-9_]{0,31}$/.test(app.app) || seen.has(app.app) ||
          !Array.isArray(app.rows) || app.rows.length > 128 || !app.rows.every(text) || !timing(app) ||
          !['resume', 'end'].includes(app.timeout) || !text(app.bargein) || !text(app.exit) || !text(app.hangup)) throw Error('public_view');
      seen.add(app.app);
      // Do not echo arbitrary row/phrase/key values or unknown owner fields.
      lines.push(`${app.app}：控制行 ${app.rows.length}；等开口 ${app.start_ms} ms；开口后上限 ${app.max_ms} ms；` +
        `超时${app.timeout === 'end' ? '结束' : '继续'}；退出${app.exit ? '已配置' : '未配置'}；挂断${app.hangup ? '已配置' : '未配置'}。`);
    }
    const result = lines.join('\n');
    if (result.length > 4096) throw Error('public_view');
    return result;
  }
  function createReader({fixtureOnly, load} = {}) {
    if (fixtureOnly !== true) throw Error('fixture_only');
    if (typeof load !== 'function') throw Error('read_callback');
    // The host provides a fresh authenticated/guarded owner read for EACH
    // explicit click. Never cache a snapshot or reuse a mutation's request.
    return async () => summarize(await load());
  }
  const api = {summarize, createReader};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else scope.LX06CurrentSettingsDraft = api;
})(globalThis);
