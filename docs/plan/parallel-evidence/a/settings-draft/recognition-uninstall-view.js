/* LX06_TEST_FIXTURE_ONLY. Joint receipt -> existing read-only result lifecycle.
 * No operation caller, automatic read/retry, persistence or runtime grant. */
(function (scope) {
  'use strict';
  const node = typeof module === 'object' && module.exports;
  const core = node ? require('./result-view-core.js') : scope.LX06ResultViewCoreDraft;
  const original = node ? require('./uninstall-report-view.js') : scope.LX06UninstallReportDraft;
  const bools = ['handler_returned', 'settings_removed', 'settings_sync_failed',
    'binding_required', 'binding_attempted', 'binding_renamed', 'binding_release_failed'];
  const ints = ['request_result', 'binding_snapshots', 'binding_result', 'binding_sync_result'];
  function describe(raw) {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw Error('fixture_report');
    const r = {};
    for (const k of ['fixture_only', 'operation', 'complete', 'changed', 'sync_uncertain',
      'cleanup_warning', 'needs_reread', 'cleanup_attempted', 'cleanup_result', ...bools, ...ints]) r[k] = raw[k];
    if (r.operation !== 'uninstall_binding' || bools.some(k => typeof r[k] !== 'boolean') ||
        ints.some(k => !Number.isInteger(r[k])) || ![-1, 0, 1, 2, 5].includes(r.request_result) ||
        r.handler_returned !== (r.request_result === 0) || r.binding_snapshots < 0 || r.binding_snapshots > 6 ||
        ![-1, 0].includes(r.binding_result) || ![-1, 0, 1].includes(r.binding_sync_result) ||
        ((r.settings_removed || r.settings_sync_failed) && !r.handler_returned) ||
        (r.settings_sync_failed && !r.settings_removed) ||
        (r.binding_required && r.binding_snapshots !== 6) ||
        (r.binding_attempted && (!r.binding_required || r.settings_sync_failed)) ||
        (r.binding_renamed && !r.binding_attempted) ||
        (!r.binding_attempted && (r.binding_result !== -1 || r.binding_sync_result !== -1)) ||
        (r.binding_sync_result !== -1 && (!r.binding_renamed || r.binding_result !== 0)) ||
        (r.binding_result === 0 && !r.binding_renamed) ||
        (r.binding_renamed && !r.changed) ||
        ((r.settings_sync_failed || (r.binding_renamed && (r.binding_result !== 0 || r.binding_sync_result !== 0))) && !r.sync_uncertain) ||
        (r.binding_release_failed && !r.cleanup_warning) ||
        (r.complete && (!r.handler_returned || r.binding_snapshots !== 6 || r.settings_sync_failed ||
          r.binding_release_failed || (r.binding_required && (!r.binding_renamed || r.binding_result !== 0 || r.binding_sync_result !== 0)))))
      throw Error('fixture_report');
    const base = original.describe({...r, operation:'uninstall'});
    let binding = r.binding_snapshots !== 6 ? '尚未完成最终绑定审核' :
      !r.binding_required ? '最终审核未要求清除此目标的绑定；未写绑定' :
      !r.binding_attempted ? '需要解绑；尚未开始写入' :
      !r.binding_renamed ? '需要解绑；未观察到替换提交' :
      r.binding_result !== 0 || r.binding_sync_result !== 0 ? '已替换绑定；同步或写入结果待核对' :
      '已观察到解绑替换及目录同步；未验证掉电持久性';
    const settings = !r.handler_returned ? '原处理器未返回设置观察值' :
      r.settings_sync_failed ? '设置已删除；目录同步结果不确定' :
      r.settings_removed ? '已观察到设置删除；未验证掉电持久性' :
      '未观察到设置删除；外部操作情况另核对';
    return {report:{...r, message:base.report.message}, rows:[...base.rows,
      ['设置', settings], ['官方绑定', binding],
      ['绑定锁释放', r.binding_release_failed ? '释放报告失败；需核对' : '报告未标记释放失败']]};
  }
  function project({status, body, format} = {}) {
    if (format !== 'joint' || !Number.isInteger(status) || typeof body !== 'string' || body.length > 4096)
      throw Error('response');
    const raw = JSON.parse(body);
    // A withheld/legacy/error body has no usable receipt. It must not acquire
    // the previous operation's observation or become success after a read.
    const view = describe(raw);
    if (status !== (view.report.complete ? 200 : 503)) throw Error('response');
    return {kind:'report', report:view.report, rows:[['HTTP 状态', String(status)]]};
  }
  const api = core.createPresentation({describe, project, copy:{
    idle:'尚未收到联合卸载结果。', pending:'正在等待本次联合卸载结果。',
    staleRead:'前次读取尚未结束，其结果不会用于本次卸载。',
    lost:'联合卸载结果未确认；可能已有部分变更，请显式核对当前状态。',
    readDone:'当前状态已读取；本次卸载记录保持原结论。',
    readFailed:'当前状态读取失败；卸载记录保持原结论。',
    title:'联合卸载结果 · 离线草稿',
    note:'读取只核对当前状态。关闭页面不撤销已发生的操作。'
  }});
  if (node) module.exports = api; else scope.LX06RecognitionUninstallDraft = api;
})(globalThis);
