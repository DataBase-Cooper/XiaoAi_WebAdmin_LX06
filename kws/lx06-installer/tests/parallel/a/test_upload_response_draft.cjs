// LX06_TEST_FIXTURE_ONLY. Public response adaptation, no RPC or executor.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const vm = require('node:vm');
const draft = path.resolve(__dirname, '../../../../../docs/plan/parallel-evidence/a/settings-draft');
const {project} = require(path.join(draft, 'upload-response.js'));
const {createController, mount} = require(path.join(draft, 'upload-report-view.js'));
const legacy = (patch = {}) => ({ok:true, name:'sample.sh', size:33, running:1, pid:4321,
  data_free_kb:16384, root:0, note:'synthetic_private_note', ...patch});
const report = (patch = {}) => ({fixture_only:true, fixture_saved:true, managed_changed:true,
  sync_uncertain:false, cleanup_needs_check:false, needs_reread:false, run_state:5, run_status:0,
  run_refused:0, synthetic_pid_observed:4321, resident_attempted:0, resident_result:0,
  run_executed:false, message:'synthetic_private_message', ...patch});
const response = (raw, status = 200, format = 'legacy') => ({status, body:JSON.stringify(raw), format});
test('legacy success retains only public interface result and observed PID', () => {
  const v = project(response(legacy()));
  assert.equal(v.kind, 'legacy'); assert.match(v.rows[2][1], /4321.*就绪未确认/);
  assert.doesNotMatch(JSON.stringify(v), /sample.sh|private_note|16384|root|report/);
});
test('legacy no-run is not interpreted as failed save or runtime readiness', () => {
  const c = createController({fixtureOnly:true}), t = c.begin();
  assert.equal(c.receive(t, response(legacy({running:0, pid:0}))), true);
  assert.equal(c.snapshot().phase, 'unknown'); assert.equal(c.snapshot().observation, null);
  assert.match(c.snapshot().message, /未取得分层同步和清理报告/);
  assert.equal(c.snapshot().http.rows[2][1], '原接口未报告运行 PID');
});
test('all original error classes use static public messages without retry suggestions', () => {
  for (const status of [400,401,403,404,409,413,431,500,503,507,599]) {
    const v = project(response({ok:false, error:'synthetic_private_error 请重试上传或重启清理',
      errno:5, note:'synthetic_private_note', token:'synthetic_field'}, status));
    assert.equal(v.kind, 'error'); assert.match(v.message, /仍需核对/);
    assert.doesNotMatch(JSON.stringify(v), /synthetic_|重启|重试|errno|token/);
  }
});
test('status, JSON and success shape must match the selected response family', () => {
  for (const r of [response(legacy(),503), response({ok:false,error:'x'}), response(legacy(),200,'report'),
    response(report()), response(legacy(),200,'auto'), response([]), response(null),
    {status:200,body:'<html>synthetic_private</html>',format:'legacy'},
    {status:200,body:' '.repeat(16385),format:'legacy'}, response(legacy(),199), response(legacy(),'200')]) {
    assert.throws(() => project(r));
  }
});
test('legacy PID and scalar inconsistencies cannot manufacture a recognized response', () => {
  for (const patch of [{running:true},{pid:'4321'},{running:0},{pid:0},{pid:-1},{pid:1.2},
    {root:true},{root:2},{name:'../sample.sh'},{size:0},{size:Number.MAX_SAFE_INTEGER+1},
    {data_free_kb:-1},{data_free_kb:null}]) assert.throws(() => project(response(legacy(patch))));
});
test('report responses retain independent warnings and strip raw server text and fields', () => {
  assert.doesNotMatch(JSON.stringify(project(response(report({token:'synthetic_private'}),200,'report'))),
    /synthetic_private/);
  const c = createController({fixtureOnly:true}), t = c.begin();
  assert.equal(c.receive(t, response(report({cleanup_needs_check:true, needs_reread:true,
    token:'synthetic_private'}),200,'report')), true);
  const v = c.snapshot(); assert.equal(v.phase,'reported');
  assert.equal(v.observation.report.cleanup_needs_check,true);
  assert.equal(v.observation.report.synthetic_pid_observed,4321);
  assert.doesNotMatch(JSON.stringify(v), /synthetic_private/);
  assert.match(v.message,/清理结果待核对/);
});
test('partial report remains reported failure with changed files and sync uncertainty', () => {
  const c = createController({fixtureOnly:true});
  assert.equal(c.receive(c.begin(), response(report({fixture_saved:false, sync_uncertain:true,
    needs_reread:true}),503,'report')),true);
  const v = c.snapshot(); assert.equal(v.phase,'reported');
  assert.equal(v.observation.report.fixture_saved,false); assert.match(v.message,/已发生文件变更/);
});
test('malformed report and mismatched HTTP status fail closed without outputting raw text', () => {
  for (const r of [response(report({fixture_saved:false}),200,'report'),
    response(report({run_state:99}),200,'report'), response(report({run_executed:true}),200,'report'),
    response(report({sync_uncertain:'false'}),200,'report')]) {
    const c = createController({fixtureOnly:true}); assert.equal(c.receive(c.begin(),r),false);
    assert.equal(c.snapshot().phase,'unknown'); assert.equal(c.snapshot().http,null);
    assert.doesNotMatch(JSON.stringify(c.snapshot()),/private_message/);
  }
});
test('error bodies never become fixture saved=false reports', () => {
  const c = createController({fixtureOnly:true});
  c.receive(c.begin(),response({ok:false,error:'请先登录'},401,'report'));
  assert.equal(c.snapshot().observation,null); assert.equal(c.snapshot().phase,'unknown');
  assert.match(c.snapshot().message,/登录/);
});
test('stale copied repeated and closed tickets do not even read response objects', () => {
  const c = createController({fixtureOnly:true}), t = c.begin(); let read = 0;
  const poison = {get status() { read++; throw Error('synthetic_private'); }};
  assert.equal(c.receive({...t},poison),false); c.lost(t);
  assert.equal(c.receive(t,poison),false); const next = c.begin();
  assert.equal(c.receive(t,poison),false); c.dispose();
  assert.equal(c.receive(next,poison),false); assert.equal(read,0);
});
test('response completion and direct report completion share a single ticket', () => {
  const c = createController({fixtureOnly:true}), t = c.begin();
  c.receive(t,response(legacy())); const before = c.snapshot();
  assert.equal(c.complete(t,report()),false); assert.equal(c.lost(t),false);
  assert.equal(c.receive(t,response({ok:false,error:'x'},401)),false);
  assert.deepEqual(c.snapshot(),before);
  const next = c.begin(); assert.equal(c.snapshot().http,null);
  assert.equal(c.complete(next,report()),true);
});
test('host getters retiring the ticket cannot publish over unknown, new operation or closed state', () => {
  for (const action of ['lost','new','close']) {
    const c=createController({fixtureOnly:true}), t=c.begin(); let next;
    const input={body:JSON.stringify(legacy()),format:'legacy',get status() {
      if (action==='close') c.dispose();
      else { c.lost(t); if (action==='new') next=c.begin(); }
      return 200;
    }};
    assert.equal(c.receive(t,input),false);
    assert.equal(c.snapshot().phase,action==='close'?'closed':action==='new'?'pending':'unknown');
    assert.equal(c.snapshot().http,null);
    if (next) assert.equal(c.receive(next,response(legacy())),true);
  }
});
test('explicit current read preserves legacy/error uncertainty and all original warnings', async () => {
  for (const r of [response(legacy()),response({ok:false,error:'x'},503),
    response(report({sync_uncertain:true}),200,'report')]) {
    const c = createController({fixtureOnly:true,readCurrent:async () => '合成当前状态'});
    c.receive(c.begin(),r); const before=c.snapshot(); await c.read();
    assert.equal(c.snapshot().phase,before.phase); assert.deepEqual(c.snapshot().http,before.http);
    assert.deepEqual(c.snapshot().observation,before.observation);
  }
});
test('retired read and old response cannot overwrite a newer HTTP outcome', async () => {
  let finish; const c=createController({fixtureOnly:true,readCurrent:() => new Promise(r => {finish=r;})});
  const old=c.begin(); c.receive(old,response(legacy())); const reading=c.read();
  const next=c.begin(); c.receive(next,response({ok:false,error:'x'},409));
  assert.equal(await c.read(),false); finish('旧合成状态'); assert.equal(await reading,false);
  assert.equal(c.receive(old,response(legacy())),false); assert.equal(c.snapshot().current,null);
  assert.equal(c.snapshot().http.rows[0][1],'409');
});
test('DOM renders static HTTP diagnosis and retains only the explicit read action', () => {
  class E {
    constructor(tag) { this.tag=tag; this.children=[]; this.events={}; }
    set innerHTML(_) { throw Error('unsafe_html'); }
    set textContent(t) { this.text=t; this.children=[]; }
    get textContent() { return (this.text||'')+this.children.map(c=>c.textContent).join(''); }
    append(...n) { this.children.push(...n); } replaceChildren(...n) { this.children=n; }
    setAttribute() {} addEventListener(k,f) { this.events[k]=f; }
    all() { return [this,...this.children.flatMap(c=>c.all())]; }
  }
  const root=new E('main'), c=mount({fixtureOnly:true,root,document:{createElement:t=>new E(t)}});
  c.receive(c.begin(),response({ok:false,error:'<img src=x onerror=synthetic_private>'},503));
  assert.match(root.textContent,/HTTP 状态503/); assert.doesNotMatch(root.textContent,/synthetic_private|<img/);
  assert.equal(root.all().filter(n=>n.tag==='button').length,1);
  const snap=c.snapshot(); snap.http.rows[0][1]='forged'; assert.equal(c.snapshot().http.rows[0][1],'503');
  c.dispose(); assert.equal(root.children.length,0);
});
test('browser dependency order is explicit; adapter creates no transport or storage', () => {
  const html=fs.readFileSync(path.join(draft,'upload-report-view.html'),'utf8');
  assert.ok(html.indexOf('src="upload-response.js"')<html.indexOf('src="upload-report-view.js"'));
  const source=fs.readFileSync(path.join(draft,'upload-response.js'),'utf8');
  assert.doesNotMatch(source,/\b(fetch|XMLHttpRequest|WebSocket|localStorage|setInterval|eval)\s*\(/);
});
test('browser globals consume the same response projection with no CommonJS or network', () => {
  const context=vm.createContext({structuredClone});
  for (const name of ['upload-response.js','result-view-core.js','upload-report-view.js'])
    vm.runInContext(fs.readFileSync(path.join(draft,name),'utf8'),context,{filename:name});
  const c=context.LX06UploadReportDraft.createController({fixtureOnly:true});
  assert.equal(c.receive(c.begin(),response(legacy())),true);
  assert.equal(c.snapshot().http.kind,'legacy'); assert.equal(c.snapshot().phase,'unknown');
  assert.equal(context.fetch,undefined); assert.equal(context.module,undefined);
});
