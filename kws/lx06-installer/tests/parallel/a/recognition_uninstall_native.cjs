// Test-only: consume exactly the bytes actually received from the native socket.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const api=require(path.resolve(__dirname,'../../../../../docs/plan/parallel-evidence/a/settings-draft/recognition-uninstall-view.js'));
(async()=>{
  const wire=Buffer.from(JSON.parse(fs.readFileSync(0,'utf8'))),c=api.createController({fixtureOnly:true,readCurrent:async()=>'合成当前状态'});
  const ticket=c.begin(),end=wire.indexOf('\r\n\r\n');
  if(end<0)c.lost(ticket);
  else {
    const head=wire.subarray(0,end).toString(),body=wire.subarray(end+4);
    const length=/\r\nContent-Length: (\d+)/i.exec('\r\n'+head),status=/^HTTP\/1\.1 (\d+)/.exec(head);
    if(!length||!status||Number(length[1])!==body.length)c.lost(ticket);
    else c.receive(ticket,{status:Number(status[1]),body:body.toString('utf8'),format:'joint'});
  }
  const before=c.snapshot();assert.equal(c.lost(ticket),false);assert.equal(c.begin()!==null,true);
  // A separate unknown operation cannot adopt the previous observation.
  const second=c.snapshot();assert.equal(second.observation,null);c.dispose();
  const read=api.createController({fixtureOnly:true,readCurrent:async()=>'合成当前状态'});
  if(before.observation)read.complete(read.begin(),before.observation.report);else read.lost(read.begin());
  assert.equal(await read.read(),true);assert.deepEqual(read.snapshot().observation,before.observation);
  assert.equal(read.snapshot().phase,before.phase);process.stdout.write(JSON.stringify(read.snapshot()));
})().catch(()=>{process.stderr.write('joint uninstall consumer failed\n');process.exitCode=1;});
