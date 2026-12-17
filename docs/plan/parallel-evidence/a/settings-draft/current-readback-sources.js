/* LX06_TEST_FIXTURE_ONLY. Fixed display choices for EXISTING public readers.
 * Two independent snapshots; no aggregation, cache, owner or mutation entry. */
(function (scope) {
  'use strict';
  const settings = typeof module === 'object' && module.exports ?
    require('./current-settings-view.js') : scope.LX06CurrentSettingsDraft;
  const keeper = typeof module === 'object' && module.exports ?
    require('./current-keeper-view.js') : scope.LX06CurrentKeeperDraft;
  function createSources({fixtureOnly, loadSettings, loadKeeper} = {}) {
    if (fixtureOnly !== true) throw Error('fixture_only');
    // Both owner callbacks are explicitly supplied by the authenticated host.
    // Construction/selection does no I/O; each click reads exactly one source.
    return Object.freeze([
      Object.freeze({id:'settings', label:'有效配置',
        readCurrent:settings.createReader({fixtureOnly, load:loadSettings})}),
      Object.freeze({id:'keeper', label:'keeper 状态',
        readCurrent:keeper.createReader({fixtureOnly, load:loadKeeper})})
    ]);
  }
  const api = {createSources};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else scope.LX06CurrentReadbackSourcesDraft = api;
})(globalThis);
