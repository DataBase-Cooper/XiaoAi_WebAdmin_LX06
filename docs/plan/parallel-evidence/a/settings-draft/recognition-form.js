/* LX06_TEST_FIXTURE_ONLY. Recognition settings view; owner validates/saves. */
(function (scope) {
  'use strict';
  const copy = structuredClone;
  const globals = ['fixed_enabled', 'regex_enabled', 'model_enabled'];
  const scopes = ['official', 'local'];
  const fields = ['mode', 'connection_id', 'prompt_override'];
  const modes = ['off', 'regex', 'model'];
  const units = [...globals, ...scopes];
  const unitOf = key => key.split('.')[0];
  const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const object = o => o !== null && typeof o === 'object' && !Array.isArray(o);
  function validField(key, value) {
    if (globals.includes(key)) return typeof value === 'boolean';
    const [channel, field, extra] = key.split('.');
    return !extra && scopes.includes(channel) && fields.includes(field) &&
      (field === 'mode' ? modes.includes(value) : typeof value === 'string');
  }
  function effective(e) {
    if (!object(e) || !modes.includes(e.local) || !modes.includes(e.official) ||
        !['direct', 'listen'].includes(e.dispatch) ||
        (e.local === 'off') !== (e.dispatch === 'direct')) throw Error('effective');
    return {local:e.local, official:e.official, dispatch:e.dispatch};
  }
  function view(raw) {
    if (!object(raw) || raw.fixture_only !== true || raw.runtime_authorized !== false ||
        typeof raw.revision !== 'string' || !/^[a-f0-9]{64}$/.test(raw.revision) ||
        !object(raw.settings)) throw Error('view');
    const settings = {};
    for (const key of globals) {
      if (!validField(key, raw.settings[key])) throw Error('view');
      settings[key] = raw.settings[key];
    }
    for (const channel of scopes) {
      if (!object(raw.settings[channel])) throw Error('view');
      settings[channel] = {};
      for (const field of fields) {
        const value = raw.settings[channel][field];
        if (!validField(channel+'.'+field, value)) throw Error('view');
        settings[channel][field] = value;
      }
    }
    // Copy only editable projections. Never retain connection definitions,
    // raw records, binding IDs, credentials or an owner-provided error string.
    return {fixture_only:true, runtime_authorized:false, revision:raw.revision,
      settings, effective:effective(raw.effective)};
  }
  function review(raw, revision) {
    if (!object(raw) || raw.fixture_only !== true || raw.runtime_authorized !== false ||
        raw.revision !== revision || typeof raw.saveable !== 'boolean') throw Error('review');
    return {fixture_only:true, runtime_authorized:false, revision,
      saveable:raw.saveable, effective:raw.saveable ? effective(raw.effective) : null};
  }
  function jointReadback(raw) {
    if (!object(raw) || raw.fixture_only !== true || raw.runtime_authorized !== false ||
        !object(raw.observation)) throw Error('readback');
    const next = view(raw.view), o = raw.observation;
    if (![0,1,2,3].includes(o.binding) || ![0,1,2].includes(o.official_mode) ||
        ![0,1].includes(o.official_kws_enabled) || ![0,1].includes(o.unbind_required) ||
        [o.binding,o.official_mode,o.official_kws_enabled,o.unbind_required].some(v => !Number.isInteger(v)) ||
        modes[o.official_mode] !== next.effective.official ||
        o.unbind_required !== Number(o.binding === 2 && o.official_mode === 0)) throw Error('observation');
    return {view:next, observation:{binding:o.binding, official_mode:o.official_mode,
      official_kws_enabled:o.official_kws_enabled, unbind_required:o.unbind_required}};
  }
  function createController({fixtureOnly, service, jointObservation = false, explicitReadback = false, hasCompanionChanges = () => false, changed = () => {}} = {}) {
    if (fixtureOnly !== true) throw Error('fixture_only');
    if (typeof jointObservation !== 'boolean') throw Error('joint_option');
    if (typeof explicitReadback !== 'boolean') throw Error('readback_option');
    const stagedReadback = jointObservation || explicitReadback;
    let current = null, edits = {}, restore = [], report = null, busy = false, uncertain = false;
    let readback = null, observation = null;
    let closed = false, generation = 0, operation = 0, outcome = null;
    let readbackRequired = false;
    let message = '尚未读取识别设置。';
    function snapshot() {
      return copy({view:current, edits, restore, report, busy, uncertain, readbackRequired, outcome, message, readback, observation, generation,
        dirty:Object.keys(edits).length > 0 || restore.length > 0 || hasCompanionChanges()});
    }
    const notify = () => changed(snapshot());
    function editable() {if (closed || busy || uncertain || readbackRequired || !current) throw Error('unavailable');}
    function setField(key, value) {
      editable(); if (!validField(key, value)) throw Error('field');
      if (restore.includes(unitOf(key))) throw Error('restore_conflict');
      const [channel, field] = key.split('.');
      const old = field ? current.settings[channel][field] : current.settings[key];
      if (value === old) delete edits[key]; else edits[key] = value;
      generation++; report = null; message = '有未保存修改；检查与保存由原设置入口审核。'; notify();
    }
    function setRestore(unit, selected) {
      editable();
      if (!units.includes(unit) || typeof selected !== 'boolean') throw Error('restore_unit');
      if (selected && Object.keys(edits).some(key => unitOf(key) === unit)) throw Error('restore_conflict');
      restore = units.filter(key => key === unit ? selected : restore.includes(key));
      generation++; report = null;
      message = restore.length ? '已选择恢复项；保存后生效，未选择项保留。' : '已取消恢复选择；原输入已保留。';
      notify();
    }
    function request() {
      return {revision:current.revision, changes:copy(edits), ...(restore.length ? {restore:copy(restore)} : {})};
    }
    function install(next) {
      current = next; edits = {}; restore = []; report = null; uncertain = false;
      readback = observation = null;
      readbackRequired = false;
    }
    async function load() {
      if (closed || busy) return false;
      if (stagedReadback && current) return readCurrent();
      const ticket = ++operation; generation++; busy = true; notify();
      try {
        if (closed || ticket !== operation) return false;
        const loader = service.load;
        if (closed || ticket !== operation) return false;
        const next = view(copy(await loader.call(service)));
        if (closed || ticket !== operation) return false;
        install(next); message = '已读取；本页不启动脚本或模型请求。'; return true;
      } catch (_) {
        if (!closed && ticket === operation) message = '读取失败，原输入已保留。';
        return false;
      } finally {if (!closed && ticket === operation) {busy = false; notify();}}
    }
    async function readCurrent() {
      if (!stagedReadback || closed || busy || !current) return false;
      const ticket = ++operation; generation++; busy = true; uncertain = true;
      report = readback = observation = null; notify();
      try {
        if (closed || ticket !== operation) return false;
        const reader = service.readback;
        if (closed || ticket !== operation) return false;
        const raw = copy(await reader.call(service));
        const next = jointObservation ? jointReadback(raw) : {view:view(raw?.view)};
        if (raw?.fixture_only !== true || raw?.runtime_authorized !== false) throw Error('readback');
        if (closed || ticket !== operation) return false;
        readback = next;
        message = '已读取当前可见状态；原输入保留。采用此次读取会放弃原输入，但不会重新保存或解除绑定。';
        return true;
      } catch (_) {
        if (!closed && ticket === operation) message = '联合读取未完成；原输入保留，请再次显式读取。';
        return false;
      } finally {if (!closed && ticket === operation) {busy = false; notify();}}
    }
    async function adoptReadback() {
      if (!stagedReadback || closed || busy || !readback) return false;
      const ticket = ++operation, candidate = copy(readback); busy = true; notify();
      try {
        if (closed || ticket !== operation) return false;
        const adopter = service.adoptReadback;
        if (closed || ticket !== operation) return false;
        const ack = copy(await adopter.call(service, {revision:candidate.view.revision}));
        if (closed || ticket !== operation) return false;
        if (!object(ack) || ack.fixture_only !== true || ack.runtime_authorized !== false ||
            ack.revision !== candidate.view.revision) throw Error('adopt');
        install(candidate.view); observation = candidate.observation || null; generation++;
        message = '已采用此次读取，原输入已放弃；没有保存或解除绑定。后续修改保存时会重新审核。';
        return true;
      } catch (_) {
        if (!closed && ticket === operation) {
          readback = null; uncertain = true;
          message = '采用结果未确认；原输入保留，请再次显式读取。';
        }
        return false;
      } finally {if (!closed && ticket === operation) {busy = false; notify();}}
    }
    async function preview() {
      if (closed || busy || uncertain || readbackRequired || !current) return false;
      const ticket = ++operation, edit = generation, body = request(); report = null;
      try {
        const reviewer = service.review;
        if (closed || ticket !== operation || edit !== generation) return false;
        const checked = review(copy(await reviewer.call(service, copy(body))), body.revision);
        if (closed || ticket !== operation || edit !== generation) return false;
        report = checked;
        message = report.saveable ? '离线预览已审核；保存时仍会重新核验。' : '当前配置未通过审核，不能保存。';
        notify(); return report.saveable;
      } catch (_) {
        if (!closed && ticket === operation && edit === generation) {
          message = '预览未通过，原输入已保留。'; report = null; notify();
        }
        return false;
      }
    }
    async function save() {
      if (closed || busy || uncertain || readbackRequired || !current || (!Object.keys(edits).length && !restore.length && !hasCompanionChanges())) return false;
      const ticket = ++operation, body = request(); busy = true; report = observation = null;
      let writing = false; notify();
      try {
        if (closed || ticket !== operation) return false;
        const reviewer = service.review;
        if (closed || ticket !== operation) return false;
        const checked = review(copy(await reviewer.call(service, copy(body))), body.revision);
        if (closed || ticket !== operation) return false;
        report = checked;
        if (!report.saveable) {message = '配置审核拒绝；原输入已保留。'; return false;}
        const writer = service.writeObserved;
        if (closed || ticket !== operation) return false;
        if (typeof writer !== 'function') throw Error('writer');
        // The native owner MUST re-read/validate under its original lock.
        // This report grants no permission and is never a commit receipt.
        writing = true;
        const receipt = copy(await writer.call(service, copy(body)));
        if (closed || ticket !== operation) return false;
        if (!object(receipt) || receipt.fixture_only !== true ||
            !Number.isInteger(receipt.rc) || !(jointObservation ? [-4,-3,-2,-1,0,1,2] : [-4,-3,-2,-1,0,1]).includes(receipt.rc)) throw Error('receipt');
        if (explicitReadback && (receipt.needs_readback !== true || receipt.runtime_authorized !== false)) throw Error('receipt');
        if (receipt.rc !== 0) {
          uncertain = true; outcome = receipt.rc === 2 ? 'unbind_failed' : receipt.rc === 1 ? 'sync_uncertain' : 'refused';
          message = receipt.rc === 2 ? '设置已保存，解除绑定未完成；请读取当前状态核对，请勿自动重试。' :
            receipt.rc === 1 ? '记录提交后的同步或释放未确认；请重新读取核对。' : '提交被拒绝；请重新读取核对。';
          return false;
        }
        const next = view(receipt.view);
        if (closed || ticket !== operation) return false;
        install(next); outcome = 'saved';
        readbackRequired = explicitReadback;
        message = explicitReadback ? '设置提交已确认；继续编辑前请读取并采用当前状态。' : '设置已保存；将在下次获准唤醒时使用。'; return true;
      } catch (_) {
        if (!closed && ticket === operation) {
          if (writing) {uncertain = true; outcome = 'unknown';}
          message = writing ? '保存结果未知；请重新读取核对，请勿自动重试。' : '设置未通过审核，未发送保存。';
        }
        return false;
      } finally {if (!closed && ticket === operation) {busy = false; notify();}}
    }
    function dispose() {closed = true; generation++; operation++;}
    function companionChanged(edited = true) {
      if (closed) return;
      if (edited) {generation++; report=null;}
      notify();
    }
    return {snapshot, load, readCurrent, adoptReadback, setField, setRestore, preview, save, dispose, companionChanged};
  }
  function mount({root, document:doc, service, fixtureOnly, jointObservation = false, explicitReadback = false,
    hasCompanionChanges = () => false, changed = () => {}} = {}) {
    if (fixtureOnly !== true) throw Error('fixture_only');
    const element = (tag, text) => {
      const node = doc.createElement(tag); if (text !== undefined) node.textContent = text; return node;
    };
    const panel = element('section'), body = element('div'), status = element('p');
    const preview = element('p'), previous = element('p'), observed = element('p'), toolbar = element('div');
    const controls = new Map(), restoreControls = new Map(); let controller;
    status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite');
    const button = (text, run) => {
      const b = element('button', text); b.type = 'button'; b.addEventListener('click', () => {void run();});
      toolbar.append(b); return b;
    };
    const save = button('保存修改', () => controller.save());
    const check = button('预览下次唤醒', () => controller.preview());
    const reload = button(jointObservation || explicitReadback ? '读取当前状态' : '重新读取', () => controller.load());
    const adopt = jointObservation || explicitReadback ? button('采用此次读取并放弃原输入', () => controller.adoptReadback()) : null;
    panel.append(element('h1', '唤醒后指令与识别设置 · 离线草稿'),
      element('p', '本地唤醒词负责选脚本。启动指令是可选的第二句；会话控制词在原控制听窗中独立使用。'),
      element('p', '词表继续由现有通道编辑器维护；本页只编辑识别方式、连接引用及提示词覆盖。'),
      body, preview, status, previous, observed, toolbar); root.replaceChildren(panel);
    function field(parent, key, label, choices) {
      const holder = element('label'); holder.append(element('span', label));
      const input = element(choices ? 'select' : key.endsWith('prompt_override') ? 'textarea' : 'input');
      if (globals.includes(key)) input.type = 'checkbox';
      else if (choices) for (const mode of choices) {
        const option = element('option', {off:'停用 / 留空', regex:'固定 / 正则词表', model:'模型'}[mode]);
        option.value = mode; input.append(option);
      }
      input.setAttribute('aria-label', label);
      input.addEventListener(choices || globals.includes(key) ? 'change' : 'input', () => {
        controller.setField(key, globals.includes(key) ? input.checked : input.value);
        void controller.preview();
      });
      controls.set(key, input); holder.append(input); parent.append(holder);
    }
    function build() {
      const global = element('fieldset'); global.append(element('legend', '共用识别方式'));
      for (const [i, label] of ['固定词', '正则模板', '模型理解'].entries()) {
        field(global, globals[i], label); restoreField(global, globals[i], label);
      }
      body.append(global);
      for (const channel of scopes) {
        const group = element('fieldset'); group.append(element('legend', channel === 'local' ? '本地唤醒后的启动指令' : '小爱通道指令'));
        field(group, channel+'.mode', '识别方式', modes);
        field(group, channel+'.connection_id', '模型连接引用（与另一入口独立）');
        field(group, channel+'.prompt_override', '提示词覆盖（留空继承连接默认）');
        restoreField(group, channel, channel === 'local' ? '本地启动指令识别设置' : '小爱通道识别设置');
        group.append(element('p', channel === 'local' ?
          '停用或有效内容留空：下次本地唤醒将直接进入脚本，不再等待第二句。CTL 保持独立。' :
          '停用或有效内容留空：不能经小爱启动此脚本；已有绑定须由原保存入口同步解除。'));
        body.append(group);
      }
    }
    function restoreField(parent, unit, label) {
      const holder = element('label'), input = element('input'); input.type = 'checkbox';
      input.setAttribute('aria-label', '恢复'+label+'默认');
      input.addEventListener('change', () => {
        controller.setRestore(unit, input.checked); void controller.preview();
      });
      holder.append(input, element('span', '恢复'+label+'默认（保存后生效）'));
      parent.append(holder); restoreControls.set(unit, input);
    }
    const effects = e => e ?
      `${e.dispatch === 'direct' ? '下次本地唤醒将直接进入脚本，不再等待第二句。' : '下次本地唤醒等待该脚本的启动指令。'} ${e.official === 'off' ? '小爱入口关闭；原保存事务须同步解除绑定。' : '小爱入口启用；绑定和权限仍须原入口审核。'}` :
      '当前修改尚未获得有效预览；不会据输入猜测可运行状态。';
    function update(s) {
      if (s.view && !controls.size) build();
      for (const [key, input] of controls) {
        const [channel, name] = key.split('.');
        const value = own(s.edits, key) ? s.edits[key] : name ? s.view.settings[channel][name] : s.view.settings[key];
        if (globals.includes(key)) input.checked = value; else if (input.value !== value) input.value = value;
        input.disabled = s.busy || s.uncertain || s.readbackRequired || s.restore.includes(unitOf(key));
      }
      for (const [unit, input] of restoreControls) {
        input.checked = s.restore.includes(unit);
        input.disabled = s.busy || s.uncertain || s.readbackRequired || Object.keys(s.edits).some(key => unitOf(key) === unit);
      }
      preview.textContent = effects(s.uncertain ? null : s.report?.saveable ? s.report.effective : !s.dirty ? s.view?.effective : null);
      status.textContent = s.message;
      previous.textContent = ({saved:'上次提交已确认；运行与真音频仍须另验。', refused:'上次提交被拒绝；重新读取不重放保存。',
        unbind_failed:'上次设置已保存，解除绑定未完成；读回不会自动补写。',
        sync_uncertain:'上次提交后的同步或释放未确认；读回仅说明当前可见值。', unknown:'上次保存结果未知；读回不证明上次提交成功。'})[s.outcome] || '';
      const o = s.readback?.observation || s.observation;
      observed.textContent = o ? '此次读取：'+['绑定文件缺失。','当前未绑定。','绑定仍指向本脚本。','绑定指向其它脚本。'][o.binding]+
        (o.official_kws_enabled ? '官方唤醒开关已开。' : '官方唤醒开关已关。')+
        (o.official_mode === 0 ? '本脚本小爱入口关闭。' : '本脚本小爱入口启用；运行仍须审核。')+
        (o.unbind_required ? '存在待核对的残留绑定。' : '')+
        '读取仅说明当前可见状态，不证明上次请求成功或掉电持久性。' : '';
      save.disabled = s.busy || s.uncertain || s.readbackRequired || !s.view || !s.dirty;
      check.disabled = s.busy || s.uncertain || s.readbackRequired || !s.view; reload.disabled = s.busy;
      if (adopt) adopt.disabled = s.busy || !s.readback;
    }
    controller = createController({fixtureOnly, service, jointObservation, explicitReadback, hasCompanionChanges,
      changed:s=>{update(s);changed(s);}}); update(controller.snapshot());
    return {controller, load:() => controller.load(), dispose:() => {controller.dispose();root.replaceChildren();}};
  }
  const exported = {createController, mount};
  if (typeof module === 'object' && module.exports) module.exports = exported;
  else scope.LX06RecognitionFormDraft = exported;
})(globalThis);
