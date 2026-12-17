/* LX06_TEST_FIXTURE_ONLY. T24 isolated view/controller; no production routes. */
(function (scope) {
  'use strict';
  const copy = value => structuredClone(value);
  const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
  const appKey = (app, field) => {
    const name = app.toUpperCase();
    const suffixes = {rows:'CTL', bargein:'BARGEIN', start_ms:'CTL-WINDOW-START-MS',
      max_ms:'CTL-WINDOW-MAX-MS', timeout:'CTL-TIMEOUT'};
    const suffix = own(suffixes,field) ? suffixes[field] : null;
    if (suffix) return `LX06-${name}-${suffix}`;
    if (field === 'exit' || field === 'hangup') return `LX06-${field.toUpperCase()}-${name}`;
    throw Error('field');
  };
  const channelKeys = {local:'LX06-LOCAL-CHANNEL', official:'小爱通道唤醒词'};
  const labels = {bargein:'打断词（| 分隔，空值沿用现有配置）', start_ms:'等开口（毫秒，1000–15000）',
    max_ms:'开口后上限（毫秒，3000–15000，VAD 可提前结束）', timeout:'超时行为',
    exit:'退出说法（| 分隔）', hangup:'挂断说法（| 分隔）'};

  function createController({fixtureOnly, service, codec, explicitReadback = false, managed = false, changed = () => {}}) {
    if (fixtureOnly !== true) throw Error('fixture_only');
    if (typeof explicitReadback !== 'boolean') throw Error('readback_option');
    if (typeof managed !== 'boolean') throw Error('managed_option');
    let managedBlocked = managed;
    let generation = 0, view = null, apps = [], edits = {}, busy = false, closed = false;
    let uncertain = false, message = '尚未读取脚本设置。', report = null, writeOutcome = null;
    let readback = null, readbackRequired = false, restoreGroups = [];
    const notify = () => changed(snapshot());
    function snapshot() {
      return {view:copy(view), apps:copy(apps), edits:copy(edits), busy, uncertain, message,
        readback:copy(readback), readbackRequired, managedBlocked, generation,
        restoreGroups:copy(restoreGroups),
        restoreAvailable:view ? [null,...apps.map(a=>a.app)].filter(app=>restoreKeys(app).length) : [],
        report:copy(report), writeOutcome:copy(writeOutcome), dirty:hasEdits() || restoreGroups.length > 0};
    }
    function prepare(next) {
      next=copy(next);
      if (!next || next.version !== 1 || next.status !== 'offline_unverified' || next.runtime_authorized !== false ||
          !Array.isArray(next.apps) || !next.caps || !['none','snapshot','online'].includes(next.caps.source)) throw Error('view');
      if (!next.channel || typeof next.channel.local !== 'string' || typeof next.channel.official !== 'string' ||
          !Array.isArray(next.overridden)) throw Error('view');
      const nextApps = next.apps.map(a => ({...copy(a), rowsDirty:false,
        editing:a.decoded.map(r => ({...copy(r), touched:false}))}));
      return {view:next, apps:nextApps};
    }
    function install(next) {
      view=next.view; apps=next.apps;
      edits = {}; restoreGroups = []; report = null; uncertain = false;
      readback = null; readbackRequired = false;
    }
    function editable() { if (closed || busy || managedBlocked || uncertain || readbackRequired || !view) throw Error('unavailable'); }
    function hasEdits() {return Object.keys(edits).length > 0 || apps.some(a=>a.rowsDirty);}
    function editableValues() {editable();if (restoreGroups.length) throw Error('restore_conflict');}
    function appFor(app) { const a=apps.find(a => a.app === app); if (!a) throw Error('app'); return a; }
    function touch() { generation++; report=null; message='有未保存修改；保存前将检查模板、重名和读音。'; notify(); }
    async function load() {
      if (managed) return false;
      if (closed || busy) return false;
      if (explicitReadback && view) return readCurrent();
      const ticket=++generation; busy=true; notify();
      try {
        if (closed || ticket !== generation) return false;
        const next=await service.load();
        if (closed || ticket !== generation) return false;
        const prepared=prepare(next);
        if (closed || ticket !== generation) return false;
        install(prepared); message='已读取。所有能力仍需运行时重新核验。'; return true;
      } catch (_) { if (!closed && ticket === generation) message='读取失败，请重试。'; return false; }
      finally { if (!closed && ticket === generation) {busy=false; notify();} }
    }
    async function readCurrent() {
      if (managed) return false;
      if (!explicitReadback || closed || busy || !view) return false;
      const ticket=++generation; busy=true; uncertain=true; report=readback=null; notify();
      try {
        if (closed || ticket !== generation) return false;
        const result=copy(await service.readback());
        if (closed || ticket !== generation) return false;
        if (!result || result.fixture_only !== true || result.runtime_authorized !== false ||
            typeof result.revision !== 'string' || !/^[a-f0-9]{64}$/.test(result.revision)) throw Error('readback');
        readback={revision:result.revision, prepared:prepare(result.view)};
        message='已读取当前可见值；原输入保留。采用此次读取会放弃原输入，不会重新保存。';
        return true;
      } catch (_) {
        if (!closed && ticket === generation) message='读取未完成；原输入保留，请再次显式读取。';
        return false;
      } finally { if (!closed && ticket === generation) {busy=false; notify();} }
    }
    async function adoptReadback() {
      if (managed) return false;
      if (!explicitReadback || closed || busy || !readback) return false;
      const ticket=++generation, candidate=copy(readback); busy=true; notify();
      try {
        if (closed || ticket !== generation) return false;
        const ack=copy(await service.adoptReadback({revision:candidate.revision}));
        if (closed || ticket !== generation) return false;
        if (!ack || ack.fixture_only !== true || ack.runtime_authorized !== false ||
            ack.revision !== candidate.revision) throw Error('adopt');
        install(candidate.prepared); message='已采用此次读取；没有重新保存，后续保存仍须审核。';
        return true;
      } catch (_) {
        if (!closed && ticket === generation) {readback=null; uncertain=true; message='采用结果未确认；请再次显式读取。';}
        return false;
      } finally { if (!closed && ticket === generation) {busy=false; notify();} }
    }
    function setField(app, field, value) {
      editableValues();
      if (typeof value !== 'string') throw Error('field');
      let key;
      if (app === null) {if (!own(channelKeys,field)) throw Error('field'); key=channelKeys[field];}
      else { const a=appFor(app); key=appKey(app,field); if (field === 'rows') throw Error('field'); a[field]=value; }
      edits[key]=value; touch();
    }
    function editRow(app, index, row) {
      editableValues(); const a=appFor(app); if (!a.editing[index]) throw Error('row');
      a.editing[index]={...copy(row), touched:true}; a.rowsDirty=true; touch();
    }
    function addRow(app) {
      editableValues(); const a=appFor(app);
      a.editing.push({phrases:[''], op:'', params:[], touched:true}); a.rowsDirty=true; touch();
    }
    function removeRow(app,index) {
      editableValues(); const a=appFor(app); if (!a.editing[index]) throw Error('row');
      a.editing.splice(index,1); a.rowsDirty=true; touch();
    }
    function moveRow(app,index,delta) {
      editableValues(); const a=appFor(app), target=index+delta;
      if (!a.editing[index] || !a.editing[target] || ![-1,1].includes(delta)) return;
      [a.editing[index],a.editing[target]]=[a.editing[target],a.editing[index]]; a.rowsDirty=true; touch();
    }
    async function request() {
      const values=copy(edits);
      // Snapshot before any asynchronous codec call. A later edit must not
      // produce a request assembled from two different editing generations.
      for (const a of copy(apps)) if (a.rowsDirty) {
        const rows=[];
        for (const row of a.editing) rows.push(row.touched ? await codec.encodeRow(copy(rowData(row))) : row.raw);
        values[appKey(a.app,'rows')]=rows.join('\n');
      }
      return {version:1, values};
    }
    function rowData(row) {return {phrases:row.phrases,op:row.op,params:row.params};}
    async function preview() {
      if (managed) return false;
      if (closed || busy || !view || uncertain || readbackRequired) return false;
      const ticket=generation;
      try {
        const body=await request();
        if (ticket !== generation || closed) return false;
        const result=copy(await service.review({action:'ctl-save',body:copy(body)}));
        if (ticket !== generation || closed) return false;
        report=result; message=result.saveable ? '离线检查已返回，请查看预警；运行时仍须重新核验。' : '当前检查未通过，不能保存。';
        notify(); return result.saveable === true;
      } catch (_) {if (ticket === generation && !closed) {message='行格式、变量或检查未通过，请检查当前输入。';report=null;notify();} return false;}
    }
    async function mutate(action, keys) {
      if (managed) return false;
      if (closed || busy || uncertain || readbackRequired || !view) return false;
      const ticket=++generation; busy=true; report=null; let writing=false; notify();
      try {
        if (closed || ticket !== generation) return false;
        const body=action === 'ctl-save' ? await request() : {version:1,keys};
        if (closed || ticket !== generation) return false;
        if (action === 'ctl-save' && !Object.keys(body.values).length) {message='没有需要保存的修改。'; return false;}
        const result=copy(await service.review({action,body:copy(body)}));
        if (closed || ticket !== generation) return false;
        report=result;
        if (result.saveable !== true) {message='有冲突，未保存；原输入已保留。'; return false;}
        // Opt-in private observation of the SAME native transaction. Never
        // fall back to a second write if it rejects, fails or loses a result.
        const observed=service.writeObserved;
        if (explicitReadback && typeof observed !== 'function') throw Error('writer');
        const writer=observed === undefined ? service.write : observed;
        if (typeof writer !== 'function') throw Error('writer');
        if (closed || ticket !== generation) return false;
        writing=true;
        const next=await writer.call(service,{action,body:copy(body)});
        if (closed || ticket !== generation) return false;
        let prepared, finalReport=result;
        if (observed !== undefined) {
          const receipt=copy(next);
          if (closed || ticket !== generation) return false;
          if (!receipt || receipt.fixture_only !== true || !Number.isInteger(receipt.rc) ||
              ![-4,-3,-2,-1,0,1].includes(receipt.rc)) throw Error('receipt');
          if (explicitReadback && (receipt.runtime_authorized !== false || receipt.needs_readback !== true)) throw Error('receipt');
          if (receipt.review !== undefined) {finalReport=copy(receipt.review);report=finalReport;}
          if (receipt.rc !== 0) {
            uncertain=true;
            writeOutcome={state:receipt.rc === 1 ? 'sync_uncertain' : 'refused', action};
            message=receipt.rc === 1 ? '设置记录已提交，但目录同步未确认。请重新读取核对；请勿自动重试。' :
              '设置提交被拒绝；输入已保留，请重新读取核对。';
            return false;
          }
          prepared=prepare(receipt.view);
        } else prepared=prepare(next);
        if (closed || ticket !== generation) return false;
        install(prepared); report=finalReport; writeOutcome={state:'saved',action};
        readbackRequired=explicitReadback;
        message=action === 'ctl-save' ? '已保存本机覆盖；未编辑字段保持原值。' : '已恢复所选脚本默认；下次重传继续保留其它用户值。';
        if (explicitReadback) message='设置提交已确认；继续编辑前请读取并采用当前状态。';
        return true;
      } catch (_) {
        if (!closed && ticket === generation) {
          uncertain=writing;
          if (writing) writeOutcome={state:'unknown',action};
          message=writing ? '保存结果未确认，请重新读取核对；请勿自动重试。' : '行格式、变量或检查未通过，未发送保存。';
        }
        return false;
      } finally { if (!closed && ticket === generation) {busy=false; notify();} }
    }
    function restoreKeys(app) {
      const allowed=new Set();
      if (app === null) Object.values(channelKeys).forEach(k=>allowed.add(k));
      else {
        appFor(app);
        ['rows',...Object.keys(labels)].forEach(f=>allowed.add(appKey(app,f)));
        allowed.add(`LX06-${app.toUpperCase()}-CTL-WINDOW-MS`);
      }
      return view.overridden.filter(k=>allowed.has(k));
    }
    async function restore(app) {
      if (managed) return false;
      if (closed || busy || uncertain || readbackRequired || !view) return false;
      const keys=restoreKeys(app);
      // Avoid silently discarding unsaved input from another App/group.
      if (snapshot().dirty) {message='请先保存或重新读取未保存修改，再恢复默认。'; notify(); return false;}
      if (!keys.length) {message='所选分组已经使用脚本默认。';notify();return false;}
      return mutate('ctl-restore',keys);
    }
    function setRestore(app, selected) {
      if (!managed) throw Error('unavailable');
      editable();
      if (typeof selected !== 'boolean') throw Error('restore_unit');
      const keys=restoreKeys(app); // validates the group against this retained view
      // The original owner accepts one CTL action per transaction. Do not
      // discard another group's edits or synthesize defaults into overrides.
      if (selected && hasEdits()) throw Error('restore_conflict');
      if (selected && !keys.length) {
        message='所选分组已经使用脚本默认。';notify();return false;
      }
      restoreGroups=[null,...apps.map(a=>a.app)].filter(unit=>unit === app ? selected : restoreGroups.includes(unit));
      generation++;report=null;
      message=restoreGroups.length ? '已选择恢复分组；共同预览和保存后生效。CTL 编辑与恢复须分次保存；识别设置可同次保存。' :
        '已取消恢复选择；当前设置和原输入保留。';
      notify();return true;
    }
    function dispose() {closed=true;generation++;}
    function installManaged(next) {
      if (!managed || closed || busy) throw Error('unavailable');
      install(prepare(next)); generation++; notify();
    }
    function checkManagedView(next) {
      if (!managed || closed) throw Error('unavailable');
      prepare(next);return true;
    }
    function setManagedBlocked(value) {
      if (!managed || closed || typeof value !== 'boolean') throw Error('unavailable');
      if (managedBlocked !== value) {managedBlocked=value;notify();}
    }
    function setManagedReport(value) {
      if (!managed || closed) throw Error('unavailable');
      report=copy(value);notify();
    }
    async function draftRequest() {
      if (!managed || closed || !view) throw Error('unavailable');
      if (restoreGroups.length) return {action:'ctl-restore',body:{version:1,
        keys:[...new Set(restoreGroups.flatMap(app=>restoreKeys(app)))]}};
      const ticket=generation, body=await request();
      if (closed || ticket !== generation) throw Error('stale_draft');
      return {action:'ctl-save',body};
    }
    return {load,readCurrent,adoptReadback,snapshot,setField,editRow,addRow,removeRow,moveRow,preview,
      save:()=>mutate('ctl-save'),restore,setRestore,dispose,installManaged,checkManagedView,setManagedBlocked,setManagedReport,draftRequest};
  }

  function mount({root, document:doc, service, codec, fixtureOnly, explicitReadback = false, managed = false, changed = () => {}}) {
    if (fixtureOnly !== true) throw Error('fixture_only');
    const element=(tag,text) => {const node=doc.createElement(tag); if (text !== undefined) node.textContent=text; return node;};
    const panel=element('section'), title=element('h1','脚本会话控制 · 离线草稿');
    const notice=element('p','修改只保存在小爱端；重新上传脚本保留用户覆盖。空 CTL 不启用控制听窗。');
    if (managed) notice.textContent+=' 恢复分组先选择，再共同预览和保存；CTL 编辑与恢复须分次保存，取消选择不会写入。';
    const capability=element('p'), status=element('p'), outcome=element('p'), issues=element('ul'), body=element('div'), toolbar=element('div');
    capability.setAttribute('role','status'); status.setAttribute('role','status'); status.setAttribute('aria-live','polite');
    let controller, rendering=false;
    const button=(text,run,parent=toolbar) => {const b=element('button',text);b.type='button';b.addEventListener('click',()=>{void run();});parent.append(b);return b;};
    const save=button('保存修改',async()=>{if(await controller.save()) render();}), reload=button('重新读取',async()=>{if(await controller.load()) render();});
    const check=button('检查当前输入',()=>controller.preview());
    const adopt=explicitReadback ? button('采用此次读取并放弃原输入',async()=>{if(await controller.adoptReadback()) render();}) : null;
    panel.append(title,notice,capability,status,outcome,issues,body,toolbar);root.replaceChildren(panel);
    toolbar.hidden=managed;
    function update(s) {
      status.textContent=s.message;
      const outcomes={saved:'上次设置提交已返回成功；运行和音频就绪仍须另验。',
        sync_uncertain:'上次设置记录已提交，目录同步未确认；重新读取只说明当前可见值。',
        refused:'上次设置提交被拒绝；重新读取不会重放该操作。',
        unknown:'上次设置保存结果未知；重新读取不会确认上次提交或授权重试。'};
      outcome.textContent=s.writeOutcome ? outcomes[s.writeOutcome.state] : '';
      const blocked=s.busy || s.managedBlocked || s.uncertain || s.readbackRequired;
      for (const control of body.querySelectorAll('input,select,textarea,button')) {
        if (managed && control.hasAttribute('data-ctl-restore')) {
          const app=control.getAttribute('data-ctl-restore') || null;
          control.checked=s.restoreGroups.includes(app);
          control.disabled=blocked || Object.keys(s.edits).length > 0 || s.apps.some(a=>a.rowsDirty) || !s.restoreAvailable.includes(app);
        } else control.disabled=blocked || s.restoreGroups.length > 0;
      }
      save.disabled=s.busy || s.uncertain || s.readbackRequired || !s.view || !s.dirty;
      check.disabled=s.busy || s.uncertain || s.readbackRequired || !s.view;
      reload.disabled=s.busy;
      if (adopt) adopt.disabled=s.busy || !s.readback;
      const caps=s.view?.caps;
      capability.textContent=!caps || caps.source === 'none' ? '无 caps 快照：全部操作未核验，允许保存配置。' :
        `${caps.source === 'snapshot' ? '未在线核验 · caps 快照时间' : '保存时能力来源时间'}：${caps.captured_at}；运行时重新获取 caps。`;
      issues.replaceChildren();
      if (s.report?.review_status === 'unavailable') issues.append(element('li','审核明细未取得；空列表不表示没有预警。'));
      else if (s.report?.complete === false) issues.append(element('li','部分检查尚未完成；以下提示不能证明没有其它冲突或读音风险。'));
      for (const issue of s.report?.issues || []) {
        const names={pronunciation_near:'读音过近',template_overlap:'模板相交（同脚本按行序）',
          duplicate_phrase:'说法重名',protected_name:'与唤醒词重名',dynamic_pronunciation_unchecked:'变量读音尚未核验',
          pronunciation_unchecked:'读音尚未核验',intersection_unchecked:'模板交集尚未核验',
          cross_script_duplicate:'跨脚本说法重名（运行时拒绝）',cross_script_template_overlap:'跨脚本模板相交（运行时拒绝）',
          exact_precedence:'精确说法优先',protected_wake_overlap:'模板可能覆盖唤醒词',pair_analysis_unchecked:'部分说法配对尚未检查',
          expression_analysis_unchecked:'表达式部分检查待完成',expression_overlap:'表达式相交（同脚本按行序）',
          cross_script_expression_overlap:'跨脚本表达式相交（运行时拒绝）',expression_exact_precedence:'精确说法优先',
          expression_pair_budget_unchecked:'部分表达式配对尚未检查',expression_witness_budget_unchecked:'部分表达式交集尚未检查',
          expression_pronunciation_near:'表达式条件读音过近',expression_pronunciation_unchecked:'表达式条件读音尚未核验',
          expression_dynamic_pronunciation_unchecked:'表达式变量读音尚未核验',expression_pronunciation_unsupported:'表达式读音尚未支持',
          expression_pronunciation_pairs_unchecked:'部分表达式读音配对尚未检查',expression_pronunciation_budget_unchecked:'部分表达式读音尚未检查',
          expression_protected_unsupported:'表达式与唤醒词的关系尚未支持检查',
          expression_protected_match_unchecked:'表达式与唤醒词的关系尚未检查',expression_protected_budget_unchecked:'部分唤醒词关系尚未检查'};
        const where=(issue.locations || []).map(l=>{
          const script=l.script === undefined ? '' : `脚本 ${Number(l.script)+1} / `;
          const field=l.field === 'ctl_rows' ? `第${l.row+1}行` :
            ({bargein:'打断词',exit:'退出',hangup:'挂断',local:'本地通道',official:'官方通道',play:'启动指令'}[l.field] || '配置');
          const branch=l.branch === undefined ? '' : ` / 备选 ${l.branch+1}`;
          const condition=l.condition === undefined ? '' : ` / 条件 ${l.condition+1}`;
          return `${script}${l.app === 'channel' ? '入口' : `App ${Number(l.app)+1}`} / ${field}${branch}${condition}`;
        }).join(' ↔ ');
        const li=element('li',`${names[issue.kind] || '配置检查提示'} · ${issue.severity === 'error' ? '错误' : issue.severity === 'warning' ? '预警' : '提示'}${where ? ` · ${where}` : ''}`);
        issues.append(li);
      }
      if (s.view && !rendering && !body.childNodes.length) render();
    }
    const field=(parent,label,value,change,{type='text',choices=null}={}) => {
      const wrap=element('label'), caption=element('span',label), input=element(choices?'select':'input');
      if (choices) for (const choice of choices) {
        const o=element('option',choice.label);o.value=choice.value;input.append(o);
      } else input.type=type;
      input.value=String(value ?? ''); input.setAttribute('aria-label',label);
      input.addEventListener(choices?'change':'input',()=>change(input.value));
      wrap.append(caption,input);parent.append(wrap); return input;
    };
    function restoreChoice(parent, app, label) {
      const holder=element('label'), input=element('input');input.type='checkbox';
      input.setAttribute('data-ctl-restore',app ?? '');input.setAttribute('aria-label',label);
      input.addEventListener('change',()=>controller.setRestore(app,input.checked));
      holder.append(input,element('span',label));parent.append(holder);
    }
    function render() {
      rendering=true; body.replaceChildren(); const s=controller.snapshot();
      if (!s.view) {rendering=false;return;}
      const channels=element('fieldset');channels.append(element('legend','入口通道'));
      field(channels,'本地通道（| 分隔；留空为唤醒直通）',own(s.edits,channelKeys.local)?s.edits[channelKeys.local]:s.view.channel.local,v=>controller.setField(null,'local',v));
      field(channels,'官方通道（逗号分隔；留空为关闭官方入口）',own(s.edits,channelKeys.official)?s.edits[channelKeys.official]:s.view.channel.official,v=>controller.setField(null,'official',v));
      if (managed) restoreChoice(channels,null,'恢复入口脚本默认（选择后共同保存）');
      else button('恢复入口脚本默认',async()=>{if(await controller.restore(null)) render();},channels);
      body.append(channels);
      for (const app of s.apps) {
        const group=element('fieldset'); group.append(element('legend',app.app));
        for (const [name,label] of Object.entries(labels)) field(group,label,app[name],v=>controller.setField(app.app,name,v),
          name === 'timeout' ? {choices:[{value:'resume',label:'恢复打断前状态'},{value:'end',label:'结束会话'}]} : {});
        group.append(element('p','两段时长互相独立，不继承入口通道时长；0 使用默认值。未编辑时保留旧键优先级。'));
        const table=element('table'), head=element('tr');
        for (const label of ['说法','操作 / session','参数','行序']) head.append(element('th',label));
        table.append(head);
        app.editing.forEach((row,index)=> {
          const tr=element('tr'), phrases=element('td'), operation=element('td'), params=element('td'), order=element('td');
          let current=copy(row);
          const commit=()=>{controller.editRow(app.app,index,current);void controller.preview();};
          const renderPhrases=()=> {
            phrases.replaceChildren();
            current.phrases.forEach((phrase,p)=> {
              const line=element('div');field(line,`第${index+1}行说法${p+1}`,phrase,v=>{current.phrases[p]=v;commit();});
              button('删除说法',()=>{current.phrases.splice(p,1);commit();renderPhrases();},line);phrases.append(line);
            });
            button('添加说法',()=>{current.phrases.push('');commit();renderPhrases();},phrases);
          };
          const renderParams=()=> {
            params.replaceChildren();
            const declaration=app.ops.find(o=>o.name === current.op);
            const entries=new Map(current.params.map(p=>[p.key,p.value]));
            const keys=[...new Set([...Object.keys(declaration?.params || {}),...entries.keys()])];
            if (!declaration) params.append(element('p','操作未核验；参数键和值保留，保存由公共校验入口检查。'));
            for (const key of keys) {
              const d=declaration?.params[key], holder=element('div');
              const assign=value=>{const i=current.params.findIndex(p=>p.key===key);if(i<0)current.params.push({key,value});else current.params[i].value=value;commit();};
              const modes=[{value:'literal',label:'字面值'},{value:'reference',label:'变量引用'}];
              const ref=entries.get(key)?.startsWith('{') && entries.get(key)?.endsWith('}');
              // This switch is only a renderer choice; the owner parser checks
              // variable syntax and the phrase/parameter bijection.
              const mode=field(holder,`${key} 输入方式`,ref?'reference':'literal',()=>renderValue(),{choices:modes});
              const valueArea=element('div');
              function renderValue() {
                valueArea.replaceChildren(); const value=current.params.find(p=>p.key===key)?.value ?? '';
                const choices=mode.value === 'literal' && (d?.type === 'enum' || d?.type === 'bool') ?
                  [{value:'',label:'选择值'},...(d.type === 'bool'?[true,false]:d.values).map(v=>({value:String(v),label:String(v)}))] : null;
                field(valueArea,`${key}${d?.optional?'（可选）':''} · ${d?.type || '未核验'}${d?.max?` ≤${d.max}`:''}`,value,assign,{choices});
              }
              renderValue();holder.append(valueArea);
              button(`移除参数 ${key}`,()=>{current.params=current.params.filter(p=>p.key!==key);commit();renderParams();},holder);params.append(holder);
            }
            // Missing caps / unrecognized params can still be edited offline.
            const add=element('div');let newKey='',newValue='';
            field(add,'参数键','',v=>{newKey=v;});field(add,'参数值或 {变量}','',v=>{newValue=v;});
            button('添加参数',()=>{current.params.push({key:newKey,value:newValue});commit();renderParams();},add);params.append(add);
          };
          renderPhrases();
          const choices=[{value:'',label:'选择操作'},...app.ops.map(o=>({value:o.name,label:`${o.name} · ${o.session}`}))];
          if (current.op && !app.ops.some(o=>o.name === current.op)) choices.push({value:current.op,label:`${current.op} · 未核验`});
          field(operation,'操作',current.op,v=>{current.op=v;commit();renderParams();},{choices:choices.length>1?choices:null});
          if (!app.ops.length) field(operation,'未核验操作名',current.op,v=>{current.op=v;commit();renderParams();});
          renderParams();
          button('上移',()=>{controller.moveRow(app.app,index,-1);render();},order);
          button('下移',()=>{controller.moveRow(app.app,index,1);render();},order);
          button('删除行',()=>{controller.removeRow(app.app,index);render();},order);
          tr.append(phrases,operation,params,order);table.append(tr);
        });
        group.append(table);
        button('添加映射行',()=>{controller.addRow(app.app);render();},group);
        if (managed) restoreChoice(group,app.app,'恢复此 App 脚本默认（选择后共同保存）');
        else button('恢复此 App 脚本默认',async()=>{if(await controller.restore(app.app)) render();},group);
        body.append(group);
      }
      rendering=false;update(controller.snapshot());
    }
    controller=createController({fixtureOnly,service,codec,explicitReadback,managed,changed:s=>{update(s);changed(s);}});
    return {controller,load:async()=>{const ok=await controller.load();if(ok)render();return ok;},
      dispose:()=>{controller.dispose();root.replaceChildren();},render};
  }
  const exported={createController,mount,appKey};
  if (typeof module === 'object' && module.exports) module.exports=exported;
  else scope.LX06CtlFormDraft=exported;
})(globalThis);
