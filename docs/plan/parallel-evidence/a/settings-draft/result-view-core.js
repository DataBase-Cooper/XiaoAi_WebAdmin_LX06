/* LX06_TEST_FIXTURE_ONLY. Shared read-only ticket/reader/DOM lifecycle.
 * Fixed presenters supply text and projections, never mutation callbacks. */
(function (scope) {
  'use strict';
  const clone = value => structuredClone(value);
  function sources(readSources, readCurrent) {
    if (readSources === undefined) return null;
    if (readCurrent !== undefined || !Array.isArray(readSources) || !readSources.length || readSources.length > 8)
      throw Error('read_sources');
    const seen = new Set();
    return readSources.map(source => {
      const {id, label, readCurrent:read} = source || {};
      if (typeof id !== 'string' || !/^[a-z][a-z0-9_]{0,31}$/.test(id) || seen.has(id) ||
          typeof label !== 'string' || !label.length || label.length > 80 || typeof read !== 'function')
        throw Error('read_sources');
      seen.add(id);
      return Object.freeze({id, label, readCurrent:read});
    });
  }
  function createPresentation({describe, project, copy}) {
  function createController({fixtureOnly, readCurrent, readSources, changed = () => {}} = {}) {
    if (fixtureOnly !== true) throw Error('fixture_only');
    if (readCurrent !== undefined && typeof readCurrent !== 'function') throw Error('read_callback');
    const choices = sources(readSources, readCurrent);
    let selected = choices?.[0], sourceRevision = 0;
    const sourceView = () => ({id:selected.id, label:selected.label});
    const selectionState = () => choices ? {readSource:sourceView()} : {};
    let closed = false, active = null, readTicket = null, revision = 0;
    let state = {phase:'idle', revision, reading:false, observation:null, current:null, http:null,
      readMessage:'', message:copy.idle, ...selectionState()};
    const snapshot = () => clone(state);
    const notify = () => changed(snapshot());
    function begin() {
      if (closed || active) return null;
      // The host starts its OWN operation. This view never starts or retries it.
      active = Object.freeze({}); revision++;
      state = {phase:'pending', revision, reading:readTicket !== null, observation:null, current:null, http:null,
        readMessage:readTicket ? copy.staleRead : '', message:copy.pending, ...selectionState()};
      const ticket = active; notify(); return ticket;
    }
    function lost(ticket) {
      if (closed || !active || ticket !== active) return false;
      active = null;
      state.phase = 'unknown'; state.observation = null; state.http = null;
      state.message = copy.lost;
      notify(); return true;
    }
    function receive(ticket, response) {
      if (closed || !active || ticket !== active) return false;
      let projected, observation = null;
      try {
        projected = project(response);
        if (projected.kind === 'report') observation = describe(projected.report);
      } catch (_) { lost(ticket); return false; }
      if (closed || !active || ticket !== active) return false;
      active = null;
      state.phase = observation ? 'reported' : 'unknown';
      state.observation = observation;
      state.http = {kind:projected.kind, rows:projected.rows};
      state.message = observation ? observation.report.message : projected.message;
      notify(); return true;
    }
    function complete(ticket, raw, runError = '') {
      if (closed || !active || ticket !== active) return false;
      let next;
      try { next = describe(raw, runError); }
      catch (_) { lost(ticket); return false; }
      if (closed || !active || ticket !== active) return false;
      active = null; state.phase = 'reported'; state.observation = next;
      state.message = next.report.message;
      notify(); return true;
    }
    function selectReadSource(id) {
      if (closed || active || !choices) return false;
      const next = choices.find(source => source.id === id);
      if (!next) return false;
      if (next === selected) return true;
      selected = next; sourceRevision++;
      state.readSource = sourceView(); state.current = null;
      state.readMessage = '读取来源已切换；请显式读取当前状态。';
      // A retired read keeps the sole slot until its owner actually settles.
      // Selection never starts/cancels an owner read or changes operation facts.
      notify(); return true;
    }
    async function read() {
      const load = selected ? selected.readCurrent : readCurrent;
      if (closed || active || readTicket || !load) return false;
      const ticket = Object.freeze({revision, sourceRevision}); readTicket = ticket;
      const source = choices ? sourceView() : null;
      const currentRead = () => !closed && ticket === readTicket &&
        ticket.revision === revision && ticket.sourceRevision === sourceRevision;
      state.reading = true; state.current = null;
      state.readMessage = source ? `正在读取${source.label}。` : '正在读取当前状态。'; notify();
      try {
        if (!currentRead()) return false;
        const text = await load();
        if (!currentRead()) return false;
        // The owner supplies a public, credential-free description. Never
        // stringify arbitrary owner objects or surface exception bodies.
        if (typeof text !== 'string' || text.length > 4096) throw Error('current_view');
        state.current = {revision:state.revision, text, ...(source ? {source} : {})};
        state.readMessage = copy.readDone;
        return true;
      } catch (_) {
        if (currentRead()) {
          state.current = null; state.readMessage = copy.readFailed;
        }
        return false;
      } finally {
        if (!closed && ticket === readTicket) {
          readTicket = null; state.reading = false;
          if (ticket.revision !== revision) state.readMessage = '';
          notify();
        }
      }
    }
    function dispose() {
      closed = true; active = null; readTicket = null;
      state = {phase:'closed', revision, reading:false, observation:null, current:null, http:null,
        readMessage:'', message:'结果视图已关闭。', ...selectionState()};
    }
    return {snapshot, begin, complete, receive, lost, read, dispose, ...(choices ? {selectReadSource} : {})};
  }
  function mount({fixtureOnly, root, document, readCurrent, readSources} = {}) {
    if (fixtureOnly !== true) throw Error('fixture_only');
    const choices = sources(readSources, readCurrent);
    let controller, disposed = false;
    const element = (tag, text) => { const node = document.createElement(tag); if (text !== undefined) node.textContent = text; return node; };
    const title = element('h2', copy.title);
    const message = element('p'); message.setAttribute('role', 'status'); message.setAttribute('aria-live', 'polite');
    const results = element('dl');
    let sourceLabel, sourceSelect;
    if (choices) {
      sourceLabel = element('label'); sourceSelect = element('select');
      sourceLabel.append(element('span', '读取来源'), sourceSelect);
      for (const source of choices) {
        const option = element('option', source.label); option.value = source.id;
        sourceSelect.append(option);
      }
      sourceSelect.addEventListener('change', () => {
        controller.selectReadSource(sourceSelect.value); render(controller.snapshot());
      });
    }
    const readButton = element('button', '读取当前状态'); readButton.type = 'button';
    const readMessage = element('p'); readMessage.setAttribute('aria-live', 'polite');
    const current = element('pre');
    const note = element('p', copy.note);
    const body = element('section'); body.append(title, message, results,
      ...(sourceLabel ? [sourceLabel] : []), readButton, readMessage, current, note);
    function render(view) {
      if (disposed) return;
      message.textContent = view.message;
      results.replaceChildren();
      for (const [label, value] of view.http?.rows || []) results.append(element('dt', label), element('dd', value));
      for (const [label, value] of view.observation?.rows || []) results.append(element('dt', label), element('dd', value));
      readButton.disabled = (!readCurrent && !choices) || view.phase === 'pending' || view.reading;
      if (sourceSelect) {
        sourceSelect.value = view.readSource.id;
        sourceSelect.disabled = view.phase === 'pending' || view.phase === 'closed';
      }
      readMessage.textContent = view.readMessage;
      current.textContent = view.current?.text || '';
    }
    controller = createController({fixtureOnly, readCurrent, readSources:choices || undefined, changed:render});
    readButton.addEventListener('click', () => controller.read());
    root.replaceChildren(body); render(controller.snapshot());
    return {...controller, dispose:() => { disposed = true; controller.dispose(); root.replaceChildren(); }};
  }

    return {describe, createController, mount};
  }
  const api = {createPresentation};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else scope.LX06ResultViewCoreDraft = api;
})(globalThis);
