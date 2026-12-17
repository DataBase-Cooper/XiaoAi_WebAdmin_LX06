// HOST FIXTURE ONLY. Original CTL controller -> original HTTP -> target owner.
const assert=require('node:assert/strict');
const path=require('node:path');
const {createController}=require(path.resolve(__dirname,
  '../../../../../docs/plan/parallel-evidence/a/settings-draft/ctl-form.js'));
const lines=require('node:readline').createInterface({input:process.stdin});
let waiting;
lines.on('line',line=>{const r=JSON.parse(line),w=waiting;waiting=null;r.ok?w.resolve(r.result):w.reject(Error('refused'));});
function rpc(kind,payload) {return new Promise((resolve,reject)=>{
  assert.equal(waiting==null,true);waiting={resolve,reject};process.stdout.write(JSON.stringify({kind,payload})+'\n');
});}
(async()=>{
  const service={load:()=>rpc('load'),review:r=>rpc('review',r),writeObserved:r=>rpc('write',r),
    readback:()=>rpc('readback'),adoptReadback:r=>rpc('adopt',r)};
  const c=createController({fixtureOnly:true,explicitReadback:true,service,codec:{encodeRow:r=>rpc('encode',r)}});
  assert.equal(await c.load(),true);
  const original=c.snapshot().apps[0].editing;
  assert.equal(original.length,287);
  c.moveRow('qishui',0,1);
  c.setField('qishui','timeout','end');
  // A full expanded 287-row override cannot fit in the original 8192B record.
  assert.equal(await c.preview(),false);assert.equal(await c.save(),false);
  assert.equal(c.snapshot().dirty,true);assert.equal(c.snapshot().uncertain,false);
  assert.equal(await c.load(),true);assert.equal(c.snapshot().apps[0].editing[1].raw,original[0].raw);
  assert.equal(await c.adoptReadback(),true);
  // Explicitly replace the full table with one synthetic user override. The
  // original codec, not JS string assembly, encodes the touched mapping row.
  for(let i=286;i>=0;i--) c.removeRow('qishui',i);
  c.addRow('qishui');c.editRow('qishui',0,{phrases:['示例切换'],op:'control',params:[{key:'op',value:'pause'}]});
  c.addRow('qishui');c.editRow('qishui',1,{phrases:['示例切换'],op:'control',params:[{key:'op',value:'resume'}]});
  assert.equal(await c.preview(),false);assert.equal(c.snapshot().apps[0].editing.length,2);
  if(c.snapshot().report.review_status==='observed') {
    const duplicate=c.snapshot().report.issues.find(i=>i.kind==='duplicate_phrase');
    assert.deepEqual(duplicate.locations.map(l=>l.row),[0,1]);
  }
  c.removeRow('qishui',1);
  c.setField('qishui','timeout','end');assert.equal(await c.save(),true);
  assert.equal(c.snapshot().writeOutcome.state,'saved');assert.equal(c.snapshot().readbackRequired,true);
  assert.throws(()=>c.setField('qishui','timeout','resume'),/unavailable/);
  assert.equal(await c.save(),false);assert.equal(await c.preview(),false);
  assert.equal(await c.load(),true);assert.equal(await c.adoptReadback(),true);
  assert.equal(c.snapshot().apps[0].timeout,'end');
  assert.deepEqual(c.snapshot().apps[0].rows,['示例切换 => control op=pause']);
  assert.equal(await c.restore('qishui'),true);
  assert.equal(c.snapshot().readbackRequired,true);
  // Leave the second saved receipt blocked; the Python owner verifies readback.
  c.dispose();process.stdout.write(JSON.stringify({done:true,target_ctl:'passed',runtime_authorized:false})+'\n');lines.close();
})().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;lines.close();});
