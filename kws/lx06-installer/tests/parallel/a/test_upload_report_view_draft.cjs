// LX06_TEST_FIXTURE_ONLY. No browser/network or product handler.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const draft = path.resolve(__dirname, '../../../../../docs/plan/parallel-evidence/a/settings-draft');
const {describe, createController, mount} = require(path.join(draft, 'upload-report-view.js'));
function report(patch = {}) {
  return {fixture_only:true, fixture_saved:true, managed_changed:true, sync_uncertain:false,
    cleanup_needs_check:false, needs_reread:false, run_state:0, run_status:0, run_refused:0,
    synthetic_pid_observed:0, resident_attempted:0, resident_result:0, run_executed:false,
    message:'保存已完成', ...patch};
}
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
function dom(readCurrent) {
  const root = new Element('main');
  const ui = mount({fixtureOnly:true, root, document:{createElement:t => new Element(t)}, readCurrent});
  return {ui, root, button:root.all().find(n => n.tagName === 'button')};
}

test('fixture-only boundary rejects unguarded hosts and production-shaped results', () => {
  assert.throws(() => createController(), /fixture_only/);
  assert.throws(() => mount(), /fixture_only/);
  assert.throws(() => describe({...report(), fixture_only:false}), /fixture_report/);
  assert.throws(() => describe({...report(), run_executed:true}), /fixture_report/);
});
test('only the original host ticket accepts one completion; reports grant no operation', () => {
  const c = createController({fixtureOnly:true});
  const ticket = c.begin(); assert.equal(c.begin(), null);
  assert.equal(c.complete({}, report()), false); assert.equal(c.complete({...ticket}, report()), false);
  assert.equal(c.complete(ticket, report()), true); assert.equal(c.complete(ticket, report()), false);
  assert.equal(c.lost(ticket), false);
  assert.deepEqual(Object.keys(c).sort(), ['begin','complete','dispose','lost','read','receive','snapshot']);
});
test('partial publication remains separate from failure and synchronization uncertainty', () => {
  const v = describe(report({fixture_saved:false, sync_uncertain:true, needs_reread:true,
    message:'上传未完成；已发生文件变更，请核对当前状态'}));
  assert.equal(v.report.fixture_saved, false);
  assert.match(v.rows.flat().join(' '), /上传未完成.*已观察到受管文件变更.*同步结果不确定/);
});
test('cleanup warning never masks saved state or manufactures failure of optional run', () => {
  const v = describe(report({cleanup_needs_check:true, needs_reread:true, run_state:5,
    synthetic_pid_observed:4321, resident_attempted:1, resident_result:-1}));
  assert.equal(v.rows[0][1], '保存已完成'); assert.equal(v.rows[3][1], '清理结果待核对');
  assert.match(v.rows.flat().join(' '), /合成 PID.*4321.*回调结果 -1/);
});
test('six native run states retain separate labels and numeric error/refusal observations', () => {
  const labels = new Set();
  for (let run_state = 0; run_state < 6; run_state++) {
    const v = describe(report({run_state, run_status:503, run_refused:4}));
    labels.add(v.rows[4][1]); assert.equal(v.rows[5][1], '503 / 4');
    assert.equal(v.report.fixture_saved, true);
  }
  assert.equal(labels.size, 6);
});
test('absence of flags claims only observation, never durability/readiness/cleanup proof', () => {
  const v = describe(report({fixture_saved:false, managed_changed:false, needs_reread:true}));
  assert.equal(v.rows[1][1], '尚未观察到受管文件变更');
  assert.equal(v.rows[2][1], '报告未标记同步不确定');
  assert.equal(v.rows[3][1], '报告未标记清理告警');
});
test('unknown properties are projected out and caller mutations cannot rewrite history', () => {
  const c = createController({fixtureOnly:true}), raw = report({private_blob:{opaque:'fixture_opaque'}});
  c.complete(c.begin(), raw); raw.fixture_saved = false; raw.message = '改写';
  const before = c.snapshot(); before.observation.report.message = '再次改写'; before.observation.rows.length = 0;
  const current = c.snapshot(); assert.equal(current.observation.report.fixture_saved, true);
  assert.equal(current.message, '保存已完成'); assert.equal(current.observation.rows.length, 9);
  assert.equal(JSON.stringify(current).includes('fixture_opaque'), false);
});
test('malformed/missing fields become unknown without exposing parser or private exception data', () => {
  for (const patch of [{run_state:6}, {run_state:'0'}, {run_status:Infinity}, {run_refused:1.1},
    {synthetic_pid_observed:-1}, {synthetic_pid_observed:2**53}, {resident_attempted:2},
    {fixture_saved:1}, {message:{}}, {message:'x'.repeat(1025)}, {run_executed:undefined}]) {
    const c = createController({fixtureOnly:true});
    assert.equal(c.complete(c.begin(), report(patch)), false); assert.equal(c.snapshot().phase, 'unknown');
    assert.equal(c.snapshot().observation, null);
  }
  const c = createController({fixtureOnly:true});
  assert.equal(c.complete(c.begin(), report(), {opaque:'fixture_opaque'}), false);
  assert.equal(JSON.stringify(c.snapshot()).includes('fixture_opaque'), false);
});
test('lost response stays unknown after explicit current read and never creates a second upload', async () => {
  let reads = 0;
  const c = createController({fixtureOnly:true, readCurrent:async () => { reads++; return '当前文件存在'; }});
  const ticket = c.begin(); assert.equal(c.lost(ticket), true);
  assert.equal(c.complete(ticket, report()), false); assert.equal(await c.read(), true);
  assert.equal(c.snapshot().phase, 'unknown'); assert.equal(c.snapshot().observation, null);
  assert.equal(c.snapshot().current.text, '当前文件存在'); assert.equal(reads, 1);
});
test('reread does not clear sync/cleanup/run refusal or reinterpret an observed PID', async () => {
  const c = createController({fixtureOnly:true, readCurrent:async () => '当前状态已读取'});
  c.complete(c.begin(), report({sync_uncertain:true, cleanup_needs_check:true, needs_reread:true,
    run_state:5, synthetic_pid_observed:4321, run_refused:1, resident_attempted:1, resident_result:-1}));
  const before = c.snapshot().observation; await c.read();
  assert.deepEqual(c.snapshot().observation, before);
});
test('explicit reads serialize, are unavailable while pending and do not poll', async () => {
  let calls = 0; const d = deferred();
  const c = createController({fixtureOnly:true, readCurrent:() => { calls++; return d.promise; }});
  const ticket = c.begin(); assert.equal(await c.read(), false); c.complete(ticket, report());
  const first = c.read(); assert.equal(await c.read(), false); assert.equal(calls, 1);
  d.resolve('合成当前状态'); assert.equal(await first, true);
  await new Promise(r => setImmediate(r)); assert.equal(calls, 1);
});
test('a new host operation suppresses an old pending read and old upload completion', async () => {
  const d = deferred(); const c = createController({fixtureOnly:true, readCurrent:() => d.promise});
  const old = c.begin(); c.complete(old, report()); const reading = c.read();
  const next = c.begin(); assert.notEqual(next, old); assert.equal(c.snapshot().current, null);
  assert.equal(c.complete(old, report({message:'旧报告'})), false);
  c.complete(next, report({message:'新报告'})); d.resolve('旧读回');
  assert.equal(await reading, false); assert.equal(c.snapshot().current, null);
  assert.equal(c.snapshot().message, '新报告'); assert.equal(c.snapshot().reading, false);
});
test('failed read removes stale current observation and retains the upload result', async () => {
  let fail = false;
  const c = createController({fixtureOnly:true, readCurrent:async () => {
    if (fail) throw Error('fixture_opaque'); return '之前的读回';
  }});
  c.complete(c.begin(), report()); await c.read(); fail = true;
  assert.equal(await c.read(), false); assert.equal(c.snapshot().current, null);
  assert.equal(c.snapshot().observation.report.fixture_saved, true);
  assert.equal(JSON.stringify(c.snapshot()).includes('fixture_opaque'), false);
});
test('a retired read still holds the single reader slot until its callback actually finishes', async () => {
  const d = deferred(); let calls = 0;
  const c = createController({fixtureOnly:true, readCurrent:() => { calls++; return calls === 1 ? d.promise : '新的读回'; }});
  c.complete(c.begin(), report()); const oldRead = c.read();
  c.complete(c.begin(), report({message:'新报告'}));
  assert.equal(c.snapshot().reading, true); assert.equal(await c.read(), false); assert.equal(calls, 1);
  d.resolve('旧读回'); assert.equal(await oldRead, false);
  assert.equal(c.snapshot().readMessage, ''); assert.equal(c.snapshot().current, null);
  assert.equal(await c.read(), true); assert.equal(calls, 2);
  assert.equal(c.snapshot().current.text, '新的读回'); assert.equal(c.snapshot().message, '新报告');
});
test('arbitrary read objects and oversized diagnostics never become an accidental public dump', async () => {
  for (const text of [{opaque:'fixture_opaque'}, 'x'.repeat(4097), null]) {
    const c = createController({fixtureOnly:true, readCurrent:async () => text});
    assert.equal(await c.read(), false); assert.equal(c.snapshot().current, null);
    assert.equal(JSON.stringify(c.snapshot()).includes('fixture_opaque'), false);
  }
  assert.throws(() => describe(report(), 'x'.repeat(2049)), /fixture_report/);
});
test('dispose invalidates pending host completion/read without cancellation or rollback claims', async () => {
  let events = 0; const d = deferred();
  const c = createController({fixtureOnly:true, changed:() => events++, readCurrent:() => d.promise});
  const t = c.begin(); c.dispose(); const before = events;
  assert.equal(c.complete(t, report()), false); assert.equal(c.lost(t), false);
  assert.equal(c.begin(), null); assert.equal(await c.read(), false); assert.equal(events, before);
  const other = createController({fixtureOnly:true, changed:() => events++, readCurrent:() => d.promise});
  const read = other.read(); other.dispose(); const count = events; d.resolve('过时读回');
  assert.equal(await read, false); assert.equal(events, count); assert.equal(other.snapshot().phase, 'closed');
});
test('DOM consumes all result layers using text nodes including original diagnostics', async () => {
  const h = dom(async () => '<img src=x onerror=fixture()>');
  h.ui.complete(h.ui.begin(), report({cleanup_needs_check:true, needs_reread:true, run_state:4,
    run_status:503, message:'保存已完成 <script>fixture()</script>'}), '<svg onload=fixture()>原keeper话术');
  assert.match(h.root.textContent, /保存已完成 <script>fixture\(\)<\/script>/);
  assert.match(h.root.textContent, /清理结果待核对/); assert.match(h.root.textContent, /运行失败/);
  assert.match(h.root.textContent, /<svg onload=fixture\(\)>原keeper话术/);
  await h.button.click(); assert.match(h.root.textContent, /<img src=x onerror=fixture\(\)>/);
  assert.equal(h.root.all().some(n => ['img','script','svg'].includes(n.tagName)), false);
  assert.equal(h.root.all().filter(n => n.attributes.role === 'status').length, 1);
});
test('DOM has a stable explicit read button and closes cleanly during an in-flight read', async () => {
  const d = deferred(), h = dom(() => d.promise), button = h.button;
  assert.equal(h.root.all().filter(n => n.tagName === 'button').length, 1);
  const t = h.ui.begin(); assert.equal(button.disabled, true); h.ui.lost(t);
  const reading = button.click(); assert.equal(button.disabled, true);
  h.ui.dispose(); d.resolve('迟到'); assert.equal(await reading, false);
  assert.equal(h.root.children.length, 0); assert.equal(h.root.textContent, '');
});
test('new operations clear previous operation results/current state and reuse stable DOM nodes', async () => {
  const h = dom(async () => '当前读回'), button = h.button;
  h.ui.complete(h.ui.begin(), report({message:'前次报告'})); await h.ui.read();
  const t = h.ui.begin(); assert.equal(h.root.textContent.includes('前次报告'), false);
  assert.equal(h.root.textContent.includes('当前读回'), false);
  h.ui.complete(t, report({message:'本次报告', run_state:1}));
  assert.equal(h.root.all().find(n => n.tagName === 'button'), button);
  assert.match(h.root.textContent, /本次报告.*运行结果未取得/);
});
test('view without an owner reader has no active action; HTML never auto-mounts or imports services', async () => {
  const h = dom(); assert.equal(h.button.disabled, true); assert.equal(await h.ui.read(), false);
  const source = fs.readFileSync(path.join(draft, 'upload-report-view.js'), 'utf8');
  assert.doesNotMatch(source, /\b(fetch|XMLHttpRequest|WebSocket|localStorage|sessionStorage|setInterval|setTimeout)\b/);
  const html = fs.readFileSync(path.join(draft, 'upload-report-view.html'), 'utf8');
  assert.match(html, /width=device-width/); assert.match(html, /overflow-wrap:anywhere/);
  assert.deepEqual([...html.matchAll(/<script src="([^"]+)"/g)].map(m => m[1]),
    ['upload-response.js', 'current-settings-view.js', 'current-keeper-view.js',
      'current-readback-sources.js', 'result-view-core.js', 'upload-report-view.js']);
  assert.doesNotMatch(html, /https?:|onload=|onclick=|\.mount\(/);
});
