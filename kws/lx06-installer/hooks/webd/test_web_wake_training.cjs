const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
test('periodic list refresh preserves training polling and saved-recording progress',async()=>{
  const button={};let callback,starts=0,cancels=0,status='training',count=3;
  const ctx={wwData:null,wwLoadingPromise:null,wwPollTimer:null,wwRecordingRequest:false,
    wwList:{querySelectorAll:()=>[button]},wwServiceState:{},wwServiceBtn:{},wwCloudChk:{},
    wwWordDialog:{open:false},owwPanel:{},wwPaintOfficial(){},wwPaintBinding(){},wwFeedback(){},
    adminPage:{hidden:false},document:{hidden:false},wwRender(){},wwRenderDetail(){},wwLog(){},$(){return {};},
    wwSchedule(){},
    poller:{every(fn){callback=fn;starts++;return 'poll';},cancel(){cancels++;},after(){return 'schedule';}},
    async api(path){return path.endsWith('/state')?{status,word:'小智出来'}:{ok:true,words:[{name:'小智出来',reccount:count}],linked_apps:[],state:{status,word:'小智出来'},service:true};}};
  vm.createContext(ctx);
  function section(a,b){return html.slice(html.indexOf(a),html.indexOf(b,html.indexOf(a)));}
  vm.runInContext(section('  const wwBusy =','  const wwQualified =')+section('  const wwRefreshControls =','  const wwRecord =')+
    section('  const wwLoad = async','  const wwAdvancedVisible =')+'\nglobalThis.load=wwLoad;',ctx);
  await ctx.load();assert.equal(starts,1);assert.equal(ctx.wwServiceState.textContent,'正在训练…');
  assert.equal(button.disabled,true);assert.equal(ctx.wwData.state.status,'training');
  await ctx.load();assert.equal(starts,1,'20s refresh must not cancel training polling');
  assert.equal(ctx.wwData.words[0].reccount,3);
  status='done';await callback();await new Promise(setImmediate);
  assert.equal(ctx.wwData.state.status,'done');assert.equal(button.disabled,false);assert.equal(ctx.wwPollTimer,null);
  assert.equal(ctx.wwServiceState.textContent,'监听中');assert.ok(cancels>0);
});
