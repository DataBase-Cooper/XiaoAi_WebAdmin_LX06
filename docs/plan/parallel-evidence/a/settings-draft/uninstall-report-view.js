/* LX06_TEST_FIXTURE_ONLY. Original uninstall observations -> read-only view.
 * No uninstall caller, polling, persistence, retry, cleanup or runtime grant. */
(function (scope) {
  'use strict';
  const core = typeof module === 'object' && module.exports ?
    require('./result-view-core.js') : scope.LX06ResultViewCoreDraft;
  const flags = ['complete', 'changed', 'sync_uncertain', 'cleanup_warning', 'needs_reread', 'cleanup_attempted'];
  function describe(raw) {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw Error('fixture_report');
    // Snapshot primitives once; no arbitrary object/string serialization.
    const report = {};
    for (const key of ['fixture_only', 'operation', ...flags, 'cleanup_result']) report[key] = raw[key];
    if (report.fixture_only !== true || report.operation !== 'uninstall' ||
        flags.some(key => typeof report[key] !== 'boolean') ||
        !Number.isInteger(report.cleanup_result) || report.cleanup_result < -2147483648 ||
        report.cleanup_result > 2147483647 ||
        (!report.cleanup_attempted && report.cleanup_result !== 0) ||
        ((!report.complete || report.sync_uncertain || report.cleanup_warning) && !report.needs_reread)) {
      throw Error('fixture_report');
    }
    report.message = !report.complete ? (report.changed ?
      '卸载未完成；已发生文件变更，请核对当前状态。' : '卸载完成情况未确认，请核对当前状态。') :
      report.cleanup_warning ? '原卸载步骤已完成；清理结果待核对。' :
      report.sync_uncertain ? '原卸载步骤已完成；同步结果待核对。' : '原卸载步骤已完成。';
    const cleanup = !report.cleanup_attempted ? '尚未观察到调用' :
      report.cleanup_result === 0 ? '原回调返回未声明清理' :
      report.cleanup_result === 1 ? '合成清理回调返回成功；设备状态未验' :
      report.cleanup_result < 0 ? '原清理回调报告失败；需核对' : '原清理回调返回未知结果；需核对';
    return {report, rows:[
      ['卸载', report.complete ? '原卸载步骤已完成' : '卸载完成情况未确认'],
      ['文件变更', report.changed ? '已观察到受管文件变更' : '尚未观察到受管文件变更；外部操作情况另核对'],
      ['同步', report.sync_uncertain ? '同步结果不确定，请核对当前状态' : '报告未标记同步不确定；未验证掉电持久性'],
      ['清理', report.cleanup_warning ? '清理结果待核对' : '报告未标记清理告警'],
      ['声明清理', cleanup],
      ['状态核对', report.needs_reread ? '需要核对当前状态' : '报告未要求核对；设备验收仍待完成']
    ]};
  }
  function project({status, body, format} = {}) {
    if (!['legacy', 'report'].includes(format) || !Number.isInteger(status) ||
        status < 200 || status > 599 || typeof body !== 'string' || body.length > 16384) throw Error('response');
    const raw = JSON.parse(body);
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw Error('response');
    if (format === 'report') {
      if (status !== (raw.complete === true ? 200 : 503)) throw Error('response');
      return {kind:'report', report:raw, rows:[['HTTP 状态', String(status)]]};
    }
    // Only static public text. Server error/note/name/errno and unknown fields
    // never become diagnostics, retry advice or a cleanup instruction.
    let kind, message;
    if (status >= 400 && raw.ok === false && typeof raw.error === 'string') {
      kind = 'error';
      message = status === 401 ? '登录状态需要重新确认；本次卸载情况仍需核对。' :
        '原接口报告错误；本次文件变更和外部操作情况仍需核对。';
    } else if (status === 200 && raw.ok === true && raw.pending === true) {
      kind = 'pending'; message = '原接口报告仍在处理；卸载完成情况未确认，请核对当前状态。';
    } else if (status === 200 && raw.ok === true && raw.pending === undefined &&
               raw.running === 0 && [0, 1].includes(raw.cleanup)) {
      kind = 'legacy'; message = '原接口报告卸载完成；未取得分层同步和清理报告，请核对当前状态。';
    } else throw Error('response');
    return {kind, message, rows:[['HTTP 状态', String(status)], ['接口结果', message]]};
  }
  const api = core.createPresentation({describe, project, copy:{
    idle:'尚未收到卸载结果。', pending:'正在等待本次卸载结果。',
    staleRead:'前次读取尚未结束，其结果不会用于本次卸载。',
    lost:'卸载结果未确认；可能已有文件变更或外部操作，请核对当前状态。',
    readDone:'当前状态已读取；本次卸载记录保持原结论。',
    readFailed:'当前状态读取失败；卸载记录保持原结论。',
    title:'卸载结果 · 离线草稿',
    note:'读取只核对当前状态，不重试卸载、不补清理。关闭页面不撤销已发生的操作。'
  }});
  if (typeof module === 'object' && module.exports) module.exports = api;
  else scope.LX06UninstallReportDraft = api;
})(globalThis);
