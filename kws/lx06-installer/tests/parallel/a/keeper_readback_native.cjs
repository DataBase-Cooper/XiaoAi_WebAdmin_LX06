// Actual numeric projection from original native keeper RPC; no HTTP or device.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const d=path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft');
const current=require(path.join(d,'current-keeper-view.js'));
const sources=require(path.join(d,'current-readback-sources.js'));
const snapshots=JSON.parse(fs.readFileSync(0,'utf8'));
(async()=>{
  for(const filename of ['upload-report-view.js','uninstall-report-view.js']) {
    for(const raw of snapshots) {
      const api=require(path.join(d,filename));let calls=0;
      const reader=current.createReader({fixtureOnly:true,load:async()=>{calls++;return JSON.stringify(raw);}});
      const c=api.createController({fixtureOnly:true,readCurrent:reader});
      c.lost(c.begin());const before=c.snapshot();assert.equal(calls,0);
      assert.equal(await c.read(),true);assert.equal(calls,1);const after=c.snapshot();
      for(const k of ['phase','observation','http','message']) assert.deepEqual(after[k],before[k]);
      assert.match(after.current.text,/读取时的 keeper 快照/);
      if(!raw.available) assert.match(after.current.text,/当前不可读.*状态未知/);
      else if(raw.target_present) assert.match(after.current.text,/成员 0.*运行或停止过程中/);
      else assert.match(after.current.text,/未出现在.*不据此确认/);
      assert.doesNotMatch(JSON.stringify(after),/synthetic_private|已就绪|已停净|已启动/);
      c.dispose();assert.equal(await c.read(),false);assert.equal(calls,1);
      let chosenCalls=0,otherCalls=0;
      const choice=api.createController({fixtureOnly:true,readSources:sources.createSources({fixtureOnly:true,
        loadSettings:()=>{otherCalls++;throw Error('synthetic_private');},
        loadKeeper:()=>{chosenCalls++;return JSON.stringify(raw);}})});
      choice.lost(choice.begin());const original=choice.snapshot();
      assert.equal(choice.selectReadSource('keeper'),true);assert.equal(chosenCalls,0);assert.equal(otherCalls,0);
      assert.equal(await choice.read(),true);assert.equal(chosenCalls,1);assert.equal(otherCalls,0);
      assert.equal(choice.snapshot().current.source.id,'keeper');
      assert.equal(choice.snapshot().current.text,current.summarize(JSON.stringify(raw)));
      choice.selectReadSource('settings');assert.equal(choice.snapshot().current,null);
      assert.equal(await choice.read(),false);assert.equal(otherCalls,1);assert.equal(chosenCalls,1);
      choice.selectReadSource('keeper');assert.equal(await choice.read(),true);assert.equal(chosenCalls,2);
      for(const key of ['phase','observation','http','message']) assert.deepEqual(choice.snapshot()[key],original[key]);
      assert.doesNotMatch(JSON.stringify(choice.snapshot()),/synthetic_private|已就绪|已停净|已启动/);
      choice.dispose();assert.equal(await choice.read(),false);
    }
  }
  console.log('native keeper snapshots consumed by both views; original unknown outcomes retained');
})().catch(error=>{console.error(error);process.exitCode=1;});
