/* LX06_TEST_FIXTURE_ONLY. Read-only consumer of the existing C upload summary.
 * No upload/executor, HTTP route, persistence, retry, cleanup or runtime grant. */
(function (scope) {
  'use strict';
  const responseProjection = typeof module === 'object' && module.exports ?
    require('./upload-response.js') : scope.LX06UploadResponseDraft;
  const core = typeof module === 'object' && module.exports ?
    require('./result-view-core.js') : scope.LX06ResultViewCoreDraft;
  const flags = ['fixture_saved', 'managed_changed', 'sync_uncertain', 'cleanup_needs_check', 'needs_reread'];
  const numbers = ['run_state', 'run_status', 'run_refused', 'synthetic_pid_observed', 'resident_attempted', 'resident_result'];
  // Ordinals belong to the existing PRIVATE C enum upload_report_run. These
  // are display labels, never Wire codes or execution decisions.
  const runs = ['未请求运行', '运行结果未取得', '运行请求被拒绝', '运行已跳过', '运行失败', '已观察到合成 PID；就绪未确认'];
  function describe(raw, runError = '') {
    if (!raw || raw.fixture_only !== true || raw.run_executed !== false ||
        flags.some(k => typeof raw[k] !== 'boolean') || numbers.some(k => !Number.isSafeInteger(raw[k])) ||
        raw.run_state < 0 || raw.run_state >= runs.length || raw.synthetic_pid_observed < 0 ||
        ![0, 1].includes(raw.resident_attempted) || typeof raw.message !== 'string' ||
        raw.message.length > 1024 || typeof runError !== 'string' || runError.length > 2048) throw Error('fixture_report');
    const report = {fixture_only:true, run_executed:false, message:raw.message};
    for (const key of [...flags, ...numbers]) report[key] = raw[key];
    const rows = [
      ['保存', report.fixture_saved ? '保存已完成' : '上传未完成'],
      ['文件变更', report.managed_changed ? '已观察到受管文件变更' : '尚未观察到受管文件变更'],
      ['同步', report.sync_uncertain ? '同步结果不确定，请核对当前状态' : '报告未标记同步不确定'],
      ['清理', report.cleanup_needs_check ? '清理结果待核对' : '报告未标记清理告警'],
      ['可选运行', runs[report.run_state]],
      ['运行状态 / 拒绝原因', `${report.run_status} / ${report.run_refused}`],
      ['合成 PID', report.synthetic_pid_observed > 0 ? String(report.synthetic_pid_observed) : '未观察到'],
      ['常驻登记', report.resident_attempted ? (report.resident_result === 0 ?
        '合成回调返回成功；设备状态未验' : `已尝试；回调结果 ${report.resident_result}`) : '未尝试'],
      ['保存核对', report.needs_reread ? '需要核对当前状态' : '报告未要求保存核对；运行结果另列']
    ];
    if (runError) rows.push(['运行诊断', runError]);
    return {report, rows};
  }
  const api = core.createPresentation({describe, project:responseProjection.project,
    copy:{
      idle:'尚未收到上传结果。',
      pending:'正在等待本次上传结果。',
      staleRead:'前次读取尚未结束，其结果不会用于本次上传。',
      lost:'上传结果未确认；可能已有文件变更或运行，请核对当前状态。',
      readDone:'当前状态已读取；本次上传记录保持原结论。',
      readFailed:'当前状态读取失败；上传记录保持原结论。',
      title:'上传结果 · 离线草稿',
      note:'读取只核对当前状态，不重传、不补运行、不清理。关闭页面不撤销已发生的操作。'
    }});
  if (typeof module === 'object' && module.exports) module.exports = api;
  else scope.LX06UploadReportDraft = api;
})(globalThis);
