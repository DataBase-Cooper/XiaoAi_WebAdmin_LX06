// Consume actual native public JSON from the Python/C fixture; no HTTP.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const d=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const current=require(path.join(d,'current-settings-view.js'));
const sources=require(path.join(d,'current-readback-sources.js'));
const raw=fs.readFileSync(0,'utf8');
(async()=>{
  for(const filename of ['upload-report-view.js','uninstall-report-view.js']) {
    const api=require(path.join(d,filename));let calls=0;
    const reader=current.createReader({fixtureOnly:true,load:async()=>{calls++;return raw;}});
    const c=api.createController({fixtureOnly:true,readCurrent:reader});
    c.lost(c.begin());const before=c.snapshot();
    assert.equal(calls,0);assert.equal(await c.read(),true);assert.equal(calls,1);
    const after=c.snapshot();
    for(const k of ['phase','observation','http','message']) assert.deepEqual(after[k],before[k]);
    assert.match(after.current.text,/读取时的有效配置快照/);
    assert.match(after.current.text,/demo：控制行 1/);assert.match(after.current.text,/超时结束/);
    assert.doesNotMatch(JSON.stringify(after),/不回显|fixture_opaque|TOKEN|runtime_authorized/);
    assert.equal(await c.read(),true);assert.equal(calls,2);
    c.dispose();assert.equal(await c.read(),false);assert.equal(calls,2);
    // The other owner deliberately fails: selecting it must never fall back
    // to this real native configuration observation or erase an old outcome.
    let chosenCalls=0,otherCalls=0;
    const choice=api.createController({fixtureOnly:true,readSources:sources.createSources({fixtureOnly:true,
      loadSettings:()=>{chosenCalls++;return raw;},loadKeeper:()=>{otherCalls++;throw Error('synthetic_private');}})});
    choice.lost(choice.begin());const original=choice.snapshot();
    assert.equal(await choice.read(),true);assert.equal(chosenCalls,1);assert.equal(otherCalls,0);
    assert.equal(choice.snapshot().current.source.id,'settings');
    assert.equal(choice.snapshot().current.text,current.summarize(raw));
    assert.equal(choice.selectReadSource('keeper'),true);assert.equal(choice.snapshot().current,null);
    assert.equal(chosenCalls,1);assert.equal(otherCalls,0);assert.equal(await choice.read(),false);
    assert.equal(chosenCalls,1);assert.equal(otherCalls,1);assert.equal(choice.snapshot().current,null);
    choice.selectReadSource('settings');assert.equal(await choice.read(),true);assert.equal(chosenCalls,2);
    for(const key of ['phase','observation','http','message']) assert.deepEqual(choice.snapshot()[key],original[key]);
    assert.doesNotMatch(JSON.stringify(choice.snapshot()),/synthetic_private|fixture_opaque|TOKEN/);
    choice.dispose();assert.equal(await choice.read(),false);
  }
  console.log('native readback consumed by both views; no automatic reads or mutations');
})().catch(error=>{console.error(error);process.exitCode=1;});
