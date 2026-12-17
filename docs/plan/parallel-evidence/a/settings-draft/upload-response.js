/* LX06_TEST_FIXTURE_ONLY. Public projection of existing upload responses.
 * The host supplies HTTP status/body; no transport, writer or execution grant. */
(function (scope) {
  'use strict';
  const messages = {
    400:'接口拒绝了请求内容。', 401:'登录状态需要重新确认。',
    403:'接口拒绝了访问。', 404:'接口未找到。', 409:'接口报告操作冲突。',
    413:'请求内容超过接口限制。', 431:'请求头超过接口限制。',
    500:'接口报告处理失败。', 503:'接口报告暂时无法完成。', 507:'接口报告存储空间不足。'
  };
  function project({status, body, format} = {}) {
    if (!['legacy', 'report'].includes(format) || !Number.isInteger(status) ||
        status < 200 || status > 599 || typeof body !== 'string' || body.length > 16384) throw Error('response');
    const raw = JSON.parse(body);
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw Error('response');
    if (status >= 400 && raw.ok === false && typeof raw.error === 'string') {
      // Never expose server error/note/name/path/unknown fields. Even the old
      // cleanup error contains a retry/reboot suggestion this view cannot grant.
      const message = (messages[status] || '接口报告错误。') + ' 本次文件变更和运行情况仍需核对。';
      return {kind:'error', message, rows:[['HTTP 状态', String(status)], ['接口结果', message]]};
    }
    if (format === 'report') {
      if (raw.fixture_only !== true || raw.run_executed !== false ||
          status !== (raw.fixture_saved === true ? 200 : 503)) throw Error('response');
      // Keep the existing private C report shape. Network text is never a
      // public diagnostic: reconstruct only its bounded static display message.
      const report = {};
      for (const key of ['fixture_only','run_executed','fixture_saved','managed_changed','sync_uncertain',
        'cleanup_needs_check','needs_reread','run_state','run_status','run_refused',
        'synthetic_pid_observed','resident_attempted','resident_result']) report[key] = raw[key];
      report.message = !raw.fixture_saved ? (raw.managed_changed ?
        '上传未完成；已发生文件变更，请核对当前状态' : '上传未完成；尚未观察到受管文件提交') :
        raw.cleanup_needs_check ? '保存已完成；清理结果待核对' : '保存已完成';
      return {kind:'report', report, rows:[['HTTP 状态', String(status)]]};
    }
    if (status !== 200 || raw.ok !== true || typeof raw.name !== 'string' ||
        !/^[A-Za-z0-9._-]{1,64}$/.test(raw.name) || !Number.isSafeInteger(raw.size) || raw.size <= 0 ||
        ![0, 1].includes(raw.running) || !Number.isSafeInteger(raw.pid) || raw.pid < 0 ||
        (raw.running === 1) !== (raw.pid > 0) || ![0, 1].includes(raw.root) ||
        !Number.isSafeInteger(raw.data_free_kb) || raw.data_free_kb < 0) throw Error('response');
    const message = '原接口报告部署完成；未取得分层同步和清理报告，请核对当前状态。';
    return {kind:'legacy', message, rows:[['HTTP 状态', '200'], ['接口结果', message],
      ['原接口运行', raw.pid > 0 ? `已观察到 PID ${raw.pid}；就绪未确认` : '原接口未报告运行 PID']]};
  }
  const api = {project};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else scope.LX06UploadResponseDraft = api;
})(globalThis);
