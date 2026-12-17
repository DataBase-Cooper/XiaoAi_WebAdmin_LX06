/* LX06_TEST_FIXTURE_ONLY. Local receipt + existing aggregate analysis -> view.
 * The host supplies a completed synchronous call, after lease release. This is
 * not an HTTP schema, caps check, analyzer, writer or runtime permission. */
(function (scope) {
  'use strict';
  const core = typeof module === 'object' && module.exports ?
    require('./result-view-core.js') : scope.LX06ResultViewCoreDraft;
  const kinds = Object.freeze({
    protected_name:'声明与受保护唤醒词相同',
    protected_wake_overlap:'变量模板可能覆盖受保护唤醒词',
    pronunciation_unchecked:'拼音比较尚未完成', pronunciation_near:'固定文字存在近音预警',
    dynamic_pronunciation_unchecked:'变量内容的拼音尚未验证',
    pair_analysis_unchecked:'比较预算已用完，其余组合尚未分析',
    duplicate_phrase:'同脚本存在重复说法', cross_script_duplicate:'跨脚本存在重复通道说法，原匹配器拒绝派发',
    exact_precedence:'精确说法优先于模板', intersection_unchecked:'模板交集尚未验证',
    template_overlap:'模板重叠，原匹配器按原行序选择',
    cross_script_template_overlap:'跨脚本模板重叠，原匹配器拒绝派发'
  });
  const levels = Object.freeze({error:'错误', warning:'预警', pending:'待验', info:'说明'});
  const fields = Object.freeze({official:'小爱通道', local:'本地通道', play:'播放模板',
    ctl_rows:'控制映射', exit:'退出词', hangup:'挂断词', bargein:'打断词'});
  const MAX_ISSUES = 65536, DISPLAY_ISSUES = 200;
  const fail = () => { throw Error('fixture_review_result'); };
  const object = x => x !== null && typeof x === 'object' && !Array.isArray(x);
  const own = (map, key) => typeof key === 'string' && Object.hasOwn(map, key);
  const integer = (x, min, max) => Number.isSafeInteger(x) && x >= min && x <= max;
  const ordinal = (x, max) => typeof x === 'string' && /^(0|[1-9][0-9]{0,2})$/.test(x) && Number(x) <= max;
  function location(raw) {
    if (!object(raw) || !ordinal(raw.script, 127) || !ordinal(raw.app, 127) ||
        !own(fields, raw.field) || !integer(raw.row, 0, 65535) || !integer(raw.alias, 0, 1023)) fail();
    // Channels are script-scoped, including scripts with no PHONE App. The
    // analyzer's placeholder ordinal must not invent an App in those rows.
    const app = ['official', 'local'].includes(raw.field) ? '' : ` / App ${Number(raw.app) + 1}`;
    return `脚本 ${Number(raw.script) + 1}${app} / ${fields[raw.field]} / 行 ${raw.row + 1} / 说法 ${raw.alias + 1}`;
  }
  function analysisView(raw) {
    if (raw === null) return null;
    if (!object(raw) || raw.status !== 'offline_unverified' || raw.runtime_authorized !== false ||
        typeof raw.saveable !== 'boolean' || typeof raw.complete !== 'boolean' ||
        !Array.isArray(raw.issues) || raw.issues.length > MAX_ISSUES) fail();
    const counts = {error:0, warning:0, pending:0, info:0}, rows = [];
    // Inspect every issue, including those beyond the display budget. The
    // budget limits presentation only, never changes the owner's conclusion.
    for (let index = 0; index < raw.issues.length; index++) {
      const issue = raw.issues[index];
      if (!object(issue) || !own(kinds, issue.kind) || !own(levels, issue.severity) ||
          !Array.isArray(issue.locations) || issue.locations.length > 2 ||
          issue.locations.length < (issue.kind === 'pair_analysis_unchecked' ? 0 : 1)) fail();
      const at = issue.locations.map(location);
      if (issue.kind === 'pair_analysis_unchecked') {
        if (at.length || !integer(issue.examined_pairs, 0, 1000000) ||
            !integer(issue.total_pairs, issue.examined_pairs + 1, Number.MAX_SAFE_INTEGER)) fail();
        at.push(`已比较 ${issue.examined_pairs} / ${issue.total_pairs} 组`);
      }
      counts[issue.severity]++;
      if (index < DISPLAY_ISSUES) rows.push([`${levels[issue.severity]} ${index + 1}`,
        `${kinds[issue.kind]}；${at.join('；')}`]);
    }
    if (raw.saveable !== (counts.error === 0) || raw.complete !== (counts.pending === 0)) fail();
    return {saveable:raw.saveable, complete:raw.complete, counts, total:raw.issues.length,
      shown:rows.length, omitted:raw.issues.length - rows.length, rows};
  }
  function describe(raw) {
    if (!object(raw) || raw.fixture_only !== true || raw.runtime_authorized !== false ||
        !object(raw.receipt)) fail();
    const r = raw.receipt;
    if (!integer(r.audit_accepted, 0, 1) || !integer(r.managed_result, -1, 0) ||
        !integer(r.release_failed, 0, 1) || (r.managed_result === 0 && r.audit_accepted !== 1)) fail();
    const analysis = analysisView(raw.analysis);
    if (r.audit_accepted && (!analysis || !analysis.saveable)) fail();
    const receipt = {audit_accepted:r.audit_accepted, managed_result:r.managed_result, release_failed:r.release_failed};
    const message = r.managed_result === 0 ? (r.release_failed ?
      '保存已完成；依赖清理结果待核对。' : '保存已完成；离线分析和运行许可分别核对。') :
      '保存未完成；可能已有部分变更，请核对当前状态。';
    const rows = [
      ['组合审核', r.audit_accepted ? '审核已接受；不授予运行权限' : '审核未接受'],
      ['实际保存', r.managed_result === 0 ? '保存已完成' : '保存未完成；可能已有部分变更'],
      ['依赖清理', r.release_failed ? '清理失败，需交原 owner 核对' : '报告未标记依赖清理失败'],
      ['完整分析', analysis ? (analysis.complete ? '原分析已完成' : '原分析尚有待验项') : '未取得完整分析报告'],
      ['分析结论', analysis ? (analysis.saveable ? '原分析未报告阻止保存的错误' : '原分析报告阻止保存的错误') : '未知'],
      ['运行许可', '未授予；运行时仍须通过原公共校验']
    ];
    if (analysis) {
      const c = analysis.counts;
      rows.push(['分析计数', `错误 ${c.error} / 预警 ${c.warning} / 待验 ${c.pending} / 说明 ${c.info}`],
        ['显示范围', `显示 ${analysis.shown} / ${analysis.total} 项；未显示 ${analysis.omitted} 项`], ...analysis.rows);
    }
    // Keep only bounded numeric/boolean observations and static text. Never
    // retain raw report extensions, phrases, names, captures or exception text.
    const summary = analysis ? {saveable:analysis.saveable, complete:analysis.complete,
      counts:analysis.counts, total:analysis.total, shown:analysis.shown, omitted:analysis.omitted} : null;
    return {report:{fixture_only:true, runtime_authorized:false, receipt, analysis:summary, message}, rows};
  }
  const api = core.createPresentation({describe,
    // Local native receipt is available only after return/release. An HTTP 200
    // or an arbitrary network object is never a substitute for that receipt.
    project:fail,
    copy:{idle:'尚未收到组合审核结果。', pending:'正在等待本次审核、保存和依赖释放结果。',
      staleRead:'前次读取尚未结束，其结果不会用于本次审核。',
      lost:'本次审核与保存结果未确认；可能已有部分变更，请核对当前状态。',
      readDone:'当前状态已读取；本次审核与保存记录保持原结论。',
      readFailed:'当前状态读取失败；审核与保存记录保持原结论。',
      title:'组合审核与保存结果 · 离线草稿',
      note:'分析待验项与保存结果分别展示。读取只核对当前状态，不重传、不补运行、不清理。'}});
  if (typeof module === 'object' && module.exports) module.exports = api;
  else scope.LX06ReviewBundleViewDraft = api;
})(globalThis);
