// LX06_TEST_FIXTURE_ONLY. Read-only local receipt consumer, no browser/network.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const vm = require('node:vm');
const draft = path.resolve(__dirname, '../../../../../docs/plan/parallel-evidence/a/settings-draft');
const view = require(path.join(draft, 'review-bundle-view.js'));
const loc = patch => ({script:'0', app:'0', field:'local', row:0, alias:0, ...patch});
const issue = patch => ({kind:'cross_script_duplicate', severity:'warning', locations:[loc(), loc({script:'1'})], ...patch});
const analysis = issues => ({status:'offline_unverified', runtime_authorized:false,
  saveable:!issues.some(x => x.severity === 'error'), complete:!issues.some(x => x.severity === 'pending'), issues});
const result = (receipt = {}, audit = analysis([])) => ({fixture_only:true, runtime_authorized:false,
  receipt:{audit_accepted:1, managed_result:0, release_failed:0, ...receipt}, analysis:audit});
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r; }); return {promise, resolve}; };
class Element {
  constructor(tag) { this.tagName = tag; this.children = []; this.attributes = {}; this.listeners = {}; this._text = ''; }
  set innerHTML(_) { throw Error('unsafe_html'); }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return this._text + this.children.map(c => c.textContent).join(''); }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this._text = ''; this.children = items; }
  setAttribute(k, v) { this.attributes[k] = v; }
  addEventListener(k, f) { this.listeners[k] = f; }
  all() { return [this, ...this.children.flatMap(c => c.all())]; }
  click() { return this.disabled ? false : this.listeners.click?.(); }
}

test('fixture boundary and local receipt are mandatory, network success is insufficient', () => {
  assert.throws(() => view.createController(), /fixture_only/);
  assert.throws(() => view.mount(), /fixture_only/);
  for (const raw of [null, {}, {...result(), fixture_only:false}, {...result(), runtime_authorized:true}])
    assert.throws(() => view.describe(raw), /fixture_review_result/);
  const c = view.createController({fixtureOnly:true});
  assert.equal(c.receive(c.begin(), {status:200, format:'report', body:JSON.stringify(result())}), false);
  assert.equal(c.snapshot().phase, 'unknown'); assert.equal(c.snapshot().observation, null);
});

test('analysis acceptance, actual save and release failure remain independent', () => {
  for (const accepted of [0, 1]) for (const managed of [-1, 0]) for (const release of [0, 1]) {
    const raw = result({audit_accepted:accepted, managed_result:managed, release_failed:release});
    if (!accepted && managed === 0) { assert.throws(() => view.describe(raw)); continue; }
    const v = view.describe(raw), rows = Object.fromEntries(v.rows);
    assert.equal(v.report.receipt.managed_result, managed);
    assert.match(rows['组合审核'], accepted ? /审核已接受/ : /审核未接受/);
    assert.match(rows['实际保存'], managed === 0 ? /保存已完成/ : /保存未完成/);
    assert.match(rows['依赖清理'], release ? /清理失败/ : /未标记/);
  }
});

test('saveable pending analysis is never labeled complete or runtime authorized', () => {
  const a = analysis([issue({kind:'pair_analysis_unchecked', severity:'pending', locations:[], examined_pairs:1, total_pairs:7})]);
  const v = view.describe(result({}, a));
  assert.equal(v.report.analysis.saveable, true); assert.equal(v.report.analysis.complete, false);
  assert.equal(v.report.runtime_authorized, false);
  assert.match(v.rows.flat().join(' '), /尚有待验项.*未授予.*预算已用完.*已比较 1 \/ 7/);
});

test('missing analysis stays unknown; analyzed errors cannot be accepted or saved', () => {
  const raw = result({audit_accepted:0, managed_result:-1}, null);
  assert.equal(view.describe(raw).report.analysis, null);
  assert.throws(() => view.describe(result({}, null)));
  const a = analysis([issue({kind:'protected_name', severity:'error', locations:[loc()]})]);
  assert.equal(view.describe(result({audit_accepted:0, managed_result:-1}, a)).report.analysis.saveable, false);
  assert.throws(() => view.describe(result({}, a)));
});

test('private enum integers and analyzer flags are not coerced', () => {
  for (const patch of [{audit_accepted:true}, {audit_accepted:2}, {managed_result:1}, {managed_result:-2},
    {managed_result:'0'}, {release_failed:0.1}, {release_failed:false}]) assert.throws(() => view.describe(result(patch)));
  for (const patch of [{status:'accepted'}, {runtime_authorized:true}, {saveable:1}, {complete:0},
    {saveable:false}, {complete:false}, {issues:null}]) assert.throws(() => view.describe(result({}, {...analysis([]), ...patch})));
});

test('all original analyzer issue kinds are fixed display labels, never raw extensions', () => {
  const kinds = ['protected_name','protected_wake_overlap','pronunciation_unchecked','pronunciation_near',
    'dynamic_pronunciation_unchecked','duplicate_phrase','cross_script_duplicate','exact_precedence',
    'intersection_unchecked','template_overlap','cross_script_template_overlap'];
  const issues = kinds.map(kind => issue({kind, private:'synthetic_private'}));
  const v = view.describe(result({}, analysis(issues)));
  assert.equal(v.report.analysis.total, kinds.length);
  assert.equal(JSON.stringify(v).includes('synthetic_private'), false);
});

test('unknown kinds, severities, fields and prototype names fail closed', () => {
  for (const raw of [issue({kind:'unknown'}), issue({kind:'toString'}), issue({kind:'__proto__'}),
    issue({severity:'constructor'}), issue({locations:[loc({field:'__proto__'})]}),
    issue({locations:[]}), issue({locations:[loc(),loc(),loc()]})]) {
    assert.throws(() => view.describe(result({}, analysis([raw]))), /fixture_review_result/);
  }
});

test('ordinal locations are bounded and never display names, paths or phrases', () => {
  const v = view.describe(result({}, analysis([issue({locations:[loc({script:'127',app:'127',field:'ctl_rows',row:65535,alias:1023})]})])));
  assert.match(v.rows.flat().join(' '), /脚本 128 \/ App 128.*行 65536 \/ 说法 1024/);
  for (const patch of [{script:'private.sh'}, {script:0}, {app:'128'}, {app:'00'}, {row:-1}, {row:65536},
    {alias:1024}, {field:'query'}, {app:'<script>'}])
    assert.throws(() => view.describe(result({}, analysis([issue({locations:[loc(patch)]})]))));
});

test('script-scoped channel locations never manufacture an App for a no-App peer', () => {
  for (const field of ['local', 'official']) {
    const v = view.describe(result({}, analysis([issue({locations:[loc({field})]})])));
    const text = v.rows.at(-1)[1];
    assert.match(text, /脚本 1/); assert.doesNotMatch(text, /App/);
  }
});

test('display budget reports omissions and includes hidden severity counts', () => {
  const issues = Array.from({length:201}, () => issue());
  issues.push(issue({kind:'pronunciation_unchecked', severity:'pending', locations:[loc()]}));
  const v = view.describe(result({}, analysis(issues)));
  assert.deepEqual(v.report.analysis, {saveable:true, complete:false, total:202, shown:200, omitted:2,
    counts:{error:0, warning:201, pending:1, info:0}});
  assert.equal(v.rows.length, 208); assert.match(v.rows[7][1], /显示 200 \/ 202 项；未显示 2 项/);
  issues[201] = issue({kind:'unrecognized'});
  assert.throws(() => view.describe(result({}, analysis(issues))));
});

test('input budget and incomplete pair counters reject malformed owner output', () => {
  assert.throws(() => view.describe(result({}, analysis(Array(65537).fill(issue())))));
  for (const patch of [{examined_pairs:1,total_pairs:1}, {examined_pairs:-1,total_pairs:4},
    {examined_pairs:1,total_pairs:'4'}, {examined_pairs:1,total_pairs:4,locations:[loc()]}]) {
    const a = analysis([issue({kind:'pair_analysis_unchecked', severity:'pending', locations:[], ...patch})]);
    assert.throws(() => view.describe(result({}, a)));
  }
});

test('one host ticket accepts one completion; public observations are immutable copies', () => {
  const c = view.createController({fixtureOnly:true}), raw = result();
  const ticket = c.begin(); assert.equal(c.begin(), null); assert.equal(c.complete({}, raw), false);
  assert.equal(c.complete(ticket, raw), true); assert.equal(c.complete(ticket, raw), false);
  raw.receipt.managed_result = -1;
  const snapshot = c.snapshot(); snapshot.observation.report.receipt.managed_result = -1;
  assert.equal(c.snapshot().observation.report.receipt.managed_result, 0);
  assert.deepEqual(Object.keys(c).sort(), ['begin','complete','dispose','lost','read','receive','snapshot']);
});

test('explicit current read does not erase release failure or complete pending analysis', async () => {
  let calls = 0;
  const c = view.createController({fixtureOnly:true, readCurrent:async () => {calls++; return '当前文件存在';}});
  const a = analysis([issue({kind:'pronunciation_unchecked',severity:'pending',locations:[loc()]})]);
  c.complete(c.begin(), result({release_failed:1}, a)); const before = c.snapshot().observation;
  await c.read(); assert.deepEqual(c.snapshot().observation, before); assert.equal(calls, 1);
  const t = c.begin(); c.lost(t); await c.read(); assert.equal(c.snapshot().phase, 'unknown');
  assert.equal(c.snapshot().observation, null); assert.equal(c.snapshot().current.text, '当前文件存在');
});

test('retired reads hold the sole reader slot, and cannot rewrite a new result', async () => {
  const d = deferred(); let reads = 0;
  const c = view.createController({fixtureOnly:true, readCurrent:() => { reads++; return d.promise; }});
  c.complete(c.begin(), result()); const reading = c.read();
  c.complete(c.begin(), result({release_failed:1})); assert.equal(await c.read(), false);
  d.resolve('旧读回'); assert.equal(await reading, false); assert.equal(reads, 1);
  assert.equal(c.snapshot().current, null); assert.match(c.snapshot().message, /清理结果待核对/);
});

test('late completions, malformed receipts and dispose never revive prior observations', async () => {
  const c = view.createController({fixtureOnly:true});
  const first = c.begin(); c.lost(first); const next = c.begin();
  assert.equal(c.complete(first, result()), false);
  assert.equal(c.complete(next, result({audit_accepted:1515870810})), false);
  assert.equal(c.snapshot().observation, null);
  const t = c.begin(); c.dispose(); assert.equal(c.complete(t, result()), false);
  assert.equal(c.begin(), null); assert.equal(await c.read(), false);
});

test('DOM safely consumes bounded analysis, explicit owner reads and fixed error labels', async () => {
  const root = new Element('main'), document = {createElement:t => new Element(t)};
  const ui = view.mount({fixtureOnly:true, root, document, readCurrent:async () => '<script>fixture()</script>'});
  const button = root.all().find(n => n.tagName === 'button');
  const a = analysis([issue({phrase:'<svg onload=fixture()>', message:'synthetic_private'})]);
  ui.complete(ui.begin(), result({release_failed:1}, a)); await button.click();
  assert.match(root.textContent, /保存已完成.*清理失败.*跨脚本存在重复通道说法/);
  assert.match(root.textContent, /<script>fixture\(\)<\/script>/);
  assert.doesNotMatch(root.textContent, /synthetic_private|<svg/);
  assert.equal(root.all().some(n => ['script','svg'].includes(n.tagName)), false);
  assert.equal(root.all().find(n => n.tagName === 'button'), button);
  ui.dispose(); assert.equal(root.children.length, 0);
});

test('two existing read owners remain independent; source switching does not clear audit warnings', async () => {
  let settings = 0, keeper = 0;
  const c = view.createController({fixtureOnly:true, readSources:[
    {id:'settings',label:'当前设置',readCurrent:async () => { settings++; return '设置摘要'; }},
    {id:'keeper',label:'运行状态',readCurrent:async () => { keeper++; return '运行摘要'; }}]});
  c.complete(c.begin(), result({release_failed:1})); await c.read();
  assert.equal(c.selectReadSource('keeper'), true); assert.equal(c.snapshot().current, null);
  assert.equal(keeper, 0); await c.read();
  assert.equal(settings, 1); assert.equal(keeper, 1);
  assert.equal(c.snapshot().observation.report.receipt.release_failed, 1);
});

test('browser entry uses the same core with no auto mount, transport, persistence or execution service', () => {
  const context = vm.createContext({structuredClone});
  vm.runInContext(fs.readFileSync(path.join(draft, 'result-view-core.js'), 'utf8'), context);
  const source = fs.readFileSync(path.join(draft, 'review-bundle-view.js'), 'utf8');
  vm.runInContext(source, context);
  const browser = context.LX06ReviewBundleViewDraft;
  assert.deepEqual(JSON.parse(JSON.stringify(browser.describe(result()))), view.describe(result()));
  assert.doesNotMatch(source, /\b(fetch|XMLHttpRequest|WebSocket|localStorage|sessionStorage|setTimeout|setInterval)\b/);
  const html = fs.readFileSync(path.join(draft, 'review-bundle-view.html'), 'utf8');
  assert.match(html, /width=device-width/); assert.match(html, /overflow-wrap:anywhere/);
  assert.doesNotMatch(html, /\.mount\(|onload=/);
  assert.deepEqual([...html.matchAll(/<script src="([^"]+)"/g)].map(x => x[1]),
    ['current-settings-view.js','current-keeper-view.js','current-readback-sources.js','result-view-core.js','review-bundle-view.js']);
});
