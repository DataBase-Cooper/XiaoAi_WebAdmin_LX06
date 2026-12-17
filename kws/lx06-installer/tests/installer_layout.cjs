// Mocked API only: no UAC, driver installation, USB writes or device access.
const {chromium}=require('playwright');
const fs=require('fs'),path=require('path'),assert=require('assert');
const root=path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(root,'web/index.html'),'utf8');
const out=path.join(root,'build/installer-layout-tests');fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try{
  for(const spec of [{width:600,height:600,scale:1},{width:775,height:700,scale:2},{width:1100,height:820,scale:1},{width:1600,height:987,scale:1.25}]){
   const context=await browser.newContext({viewport:{width:spec.width,height:spec.height},deviceScaleFactor:spec.scale});
   const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.addInitScript(()=>{window.zoomCalls=[];window.setNativePageZoom=async value=>{zoomCalls.push(value);return value}});
   let state={driver:{installed:true,busy:false},flash:{active:false},packages:[],initApps:[]};
   await page.route('http://installer.test/**',async route=>{
    const pathname=new URL(route.request().url()).pathname;
    if(pathname==='/'){await route.fulfill({contentType:'text/html',body:html});return}
    const body=pathname==='/api/logs'?{lines:[]}:state;
    await route.fulfill({contentType:'application/json',body:JSON.stringify(body)});
   });
   await page.goto('http://installer.test/');await page.locator('#flashDriverNext').waitFor({state:'visible'});
   assert.equal(await page.locator('#flashDriverInstall').isVisible(),true,'ready driver must retain repair action');
   assert((await page.locator('#flashDriverInstall').textContent()).includes('修复'));
   assert.deepEqual(await page.evaluate(()=>zoomCalls),[100],'zoom binding called once at startup');
   const update=async patch=>{
    Object.assign(state.flash,patch);
    await page.evaluate(s=>applyFlashStatus(s),state);
   };
   state.flash={active:true,packageID:'official-ssh',phase:'write',step:2,progress:5,wipeData:true,wipeDecided:true,wipeResult:'pending',startedAt:'2026-10-31T00:00:00Z'};
   await update({});
   assert.equal(await page.locator('.stage.active').textContent(),'烘焙 SSH 配置');
   await update({step:3,progress:37,message:'写入 system0 分区：30%'});
   assert.equal(await page.locator('.stage.active').textContent(),'写入系统');
   await page.evaluate(s=>{applyFlashStatus(s);renderLogBox(['开始刷机']);document.querySelector('.content').scrollTop=120},state);
   const measure=()=>page.evaluate(()=>{const rect=s=>{const r=document.querySelector(s).getBoundingClientRect();return {top:r.top,height:r.height}};return {panel:rect('#flashProgressPanel'),card:rect('#flashStatusCard'),footer:rect('.footer'),scroll:document.querySelector('.content').scrollTop}});
   const before=await measure();
   await update({step:7,progress:93,wipeResult:'running',message:'擦除 DATA'});
   assert.equal(await page.locator('#stageWipe.active').count(),1);
   await update({progress:94,wipeResult:'verifying',message:'回读 DATA'});
   assert.equal(await page.locator('#stageWipe.active').count(),1);
   assert.match(await page.locator('#wipeDone').textContent(),/抽检起始 1 MiB/);
   await update({phase:'reboot',step:8,progress:95,wipeResult:'unconfirmed',message:'正在重启'});
   assert.equal(await page.locator('#stageWipe.failed').count(),1);
   assert.equal(await page.locator('.stage.active').textContent(),'自动重启');
   await update({active:false,done:true,phase:'error',message:'系统写入及回读成功，DATA 清空未通过验证，旧数据可能保留。'});
   assert.equal(await page.evaluate(()=>progressTarget),95);
   assert.match(await page.locator('#flashTask').textContent(),/系统写入成功，DATA 清空未确认/);
   assert.equal(await page.locator('#flashFeedback').getAttribute('class'),'feedback error');
   assert.equal(await page.locator('#flashStatusCard.failed').count(),1);
   assert.deepEqual(await measure(),before,'DATA verification failure changed flash layout');
   await update({phase:'done',progress:100,message:'SSH 已烘焙进固件。'.repeat(80)+'DATA 分区擦除有步骤未确认成功。'});
   assert.equal(await page.evaluate(()=>progressTarget),99);
   assert.equal(await page.locator('#flashStatusCard.complete').count(),0);
   await page.evaluate(s=>{applyFlashStatus(s);renderLogBox(Array.from({length:2000},(_,i)=>'日志 '+i+' 完整安装输出'))},state);
   const after=await measure();
   assert.deepEqual(after,before,`layout jumped at ${spec.width}x${spec.height} scale ${spec.scale}`);
   assert((await page.locator('#wipeDone').textContent()).includes('验证未通过'));
   assert((await page.locator('#wipeDone').getAttribute('class')).includes('warning'));
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   await update({wipeResult:'succeeded',message:'SSH 已烘焙进固件。'.repeat(80),wipeNotice:'cache 附加清理未确认，不代表 DATA 擦除失败'});
   assert.equal(await page.evaluate(()=>progressTarget),100);
   assert.deepEqual(await measure(),before,'optional cache notice changed flash layout');
   assert((await page.locator('#wipeDone').textContent()).includes('空白抽检通过'));
   assert((await page.locator('#wipeDone').textContent()).includes('cache 附加清理未确认'));
   assert((await page.locator('#wipeDone').getAttribute('class')).includes('yes'));
   assert.equal(await page.locator('#flashFeedback').getAttribute('class'),'feedback success');
   await update({manualRestart:true});
   assert.match(await page.locator('#flashFeedback').textContent(),/仅接电源启动/);
   if(spec.scale===2)await page.screenshot({path:path.join(out,'completed-stable-200dpi.png')});
   state.driver={installed:true,busy:false,rebootRequired:true,phase:'reboot',message:'请重启电脑'};
   state.flash={active:false};await page.evaluate(s=>{applyFlashStatus(s);setFlashStep(1)},state);
   assert.equal(await page.locator('#flashDriverNext').isEnabled(),false);
   assert.equal(await page.locator('#flashDriverInstall').isEnabled(),false);
   assert.equal(await page.locator('#flashDriverState').textContent(),'需重启');
   assert.deepEqual(errors,[]);await context.close();
  }
  console.log('PASS: four viewport/DPI layouts retain panel/card/footer positions across long completion + 2000 logs; repair/reboot guards and single zoom call');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
