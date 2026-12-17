// LX06_TEST_FIXTURE_ONLY. Private test-process IPC; no HTTP/server/network.
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const readline=require('node:readline');
const path=require('node:path');
const {createController}=require(path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/ctl-form.js'));
async function main() {
  const [program,...args]=process.argv.slice(2), child=spawn(program,args,{stdio:['pipe','pipe','pipe'],windowsHide:true});
  let pending=null, errors='';child.stderr.on('data',d=>{errors+=d.toString();});
  const lines=readline.createInterface({input:child.stdout});
  lines.on('line',line=>{const p=pending;pending=null;const out=JSON.parse(line);if(out.ok)p.resolve(out.result);else p.reject(Error(out.error));});
  child.on('error',e=>{pending?.reject(e);pending=null;});
  child.on('exit',code=>{if(pending){pending.reject(Error(`fixture exit ${code}: ${errors}`));pending=null;}});
  const call=(kind,payload)=>new Promise((resolve,reject)=>{assert.equal(pending,null);pending={resolve,reject};child.stdin.write(JSON.stringify({kind,payload})+'\n');});
  const controller=createController({fixtureOnly:true,codec:{encodeRow:r=>call('encode',r)},
    service:{load:()=>call('load'),review:r=>call('review',r),write:r=>call('write',r)}});
  try {
    assert.equal(await controller.load(),true);assert.equal(controller.snapshot().view.caps.source,'none');
    controller.moveRow('demo',1,-1);assert.equal(await controller.save(),true);
    assert.deepEqual(controller.snapshot().apps[0].rows,['默认前行 => start','默认后行 => stop  ']);
    await call('reupload');await controller.load();assert.equal(controller.snapshot().apps[0].rows[1],'默认后行 => stop  ');
    controller.editRow('demo',0,{phrases:['去{query}'],op:'go',params:[{key:'dest',value:'{query}'}]});
    controller.setField('other','max_ms','0');assert.equal(await controller.save(),true);
    assert.equal(controller.snapshot().apps[1].max_ms,10000);
    // Existing matcher rejects cross-App duplicate before any helper write.
    controller.setField('other','bargein','退出');assert.equal(await controller.save(),false);
    assert.equal(controller.snapshot().dirty,true);await controller.load();
    assert.equal(controller.snapshot().apps[1].bargein,'');
    controller.removeRow('demo',1);controller.removeRow('demo',0);assert.equal(await controller.save(),true);
    assert.deepEqual(controller.snapshot().apps[0].rows,[]);
    assert.equal(await controller.restore('demo'),true);
    assert.equal(controller.snapshot().apps[0].rows[0],'重传默认 => stop  ');
    assert.equal(await controller.restore('other'),true);
    assert.deepEqual(controller.snapshot().view.overridden,[]);
    console.log(JSON.stringify({controller_helper_integration:'passed',runtime_authorized:false}));
  } finally {controller.dispose();child.stdin.end();lines.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
