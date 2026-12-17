// Isolated browser tests: every API is mocked, no USB or driver installation.
const {chromium}=require('playwright');
const fs=require('fs'),path=require('path'),assert=require('assert');
const root=path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(root,'web/index.html'),'utf8');
const out=path.join(root,'build/installer-ui-tests');fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try{
  const page=await browser.newPage({viewport:{width:1100,height:820}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  let state={version:'V20261029.1-rc10-ui1',driver:{installed:true,busy:false,message:'驱动已安装'},flash:{active:false},initApps:[],packages:[
   {id:'official',present:true,size:38482739,sha256:'959c6f03787d97e7'+'a'.repeat(48)},
   {id:'official-ssh',present:true,size:39673856,sha256:'e67d555f11e7148f83076dd10e42fedc9e8e3a729b4e5953e3450da7950f1070'}]};
  let installMode='start',installs=0,recoveryRequests=0;
  await page.route('http://installer.test/**',async route=>{
   const u=new URL(route.request().url());let body;
   if(u.pathname==='/'){await route.fulfill({contentType:'text/html',body:html});return}
   if(u.pathname==='/api/status')body=state;
   else if(u.pathname==='/api/logs')body={lines:[]};
   else if(u.pathname==='/api/driver/status')body=state.driver;
   else if(u.pathname==='/api/driver/recovery'){
    assert.equal(route.request().method(),'POST');
    recoveryRequests++;
    body={ok:true};
   }
   else if(u.pathname==='/api/driver/install'){
    installs++;
    if(installMode==='missing'){
     state.driver={installed:false,busy:false,phase:'error',error:'驱动文件缺失，请完整解压刷机包。',message:'驱动文件缺失，请完整解压刷机包。'};
     body={ok:false,error:state.driver.error};
    }else{
     state.driver={installed:false,busy:true,phase:'authorizing',message:'正在请求管理员授权，请选择“是”。',elapsedSeconds:1};
     body={ok:true,started:true,message:state.driver.message};
    }
   }else throw new Error('Unexpected API: '+u.pathname);
   await route.fulfill({contentType:'application/json',body:JSON.stringify(body)});
  });
  await page.goto('http://installer.test/');
  await page.locator('#flashDriverNext').click();
  assert.equal(await page.locator('.firmware-meta[data-meta="official-ssh"] code').textContent(),state.packages[1].sha256);
  assert.equal(await page.locator('.firmware-meta[data-meta="official"] code').textContent(),state.packages[0].sha256);
  await page.screenshot({path:path.join(out,'full-sha.png'),fullPage:true});
  await page.setViewportSize({width:600,height:600});
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert(await page.locator('.firmware-meta code').evaluateAll(nodes=>nodes.every(node=>{
   const range=document.createRange();range.selectNodeContents(node);
   const bounds=node.closest('.firmware-card').getBoundingClientRect();
   return Array.from(range.getClientRects()).every(r=>r.left>=bounds.left&&r.right<=bounds.right);
  })));
  await page.locator('.firmware-card').first().screenshot({path:path.join(out,'narrow-sha.png')});
  state.flash={active:true,phase:'write',step:6,stepTotal:7,packageID:'official-ssh',progress:55,startedAt:'2026-10-29T00:00:01Z',message:'写入 system0 分区：50%'};
  await page.evaluate(s=>applyFlashStatus(s),state);
  assert.equal(await page.locator('#flashCancelBtn').count(),0);
  await page.locator('#flashBackToFirmware').click();
  assert(await page.locator('#flashProgressPanel').isVisible());
  assert((await page.locator('#toast').textContent()).includes('请完成后'));
  assert(await page.evaluate(()=>{const e=new Event('beforeunload',{cancelable:true});window.dispatchEvent(e);return e.defaultPrevented}));
  await page.waitForTimeout(800);
  assert.equal(await page.locator('#flashPercent').textContent(),'55%');
  state.flash={...state.flash,phase:'reboot',step:7,progress:94,message:'正在确认自动重启（已等待 10 秒），请保持连接…'};
  await page.evaluate(s=>applyFlashStatus(s),state);await page.waitForTimeout(800);
  assert.equal(await page.locator('#flashPercent').textContent(),'94%');
  assert((await page.locator('#flashFeedback').textContent()).includes('10 秒'));
  state.flash={...state.flash,active:false,done:true,phase:'done',progress:100,message:'已完成'};
  await page.evaluate(s=>applyFlashStatus(s),state);await page.waitForTimeout(800);
  await page.locator('#flashBackToFirmware').click();
  await page.locator('#flashFirmwarePanel').waitFor({state:'visible'});
  assert(await page.locator('#flashFirmwarePanel').isVisible());
  assert.equal(await page.locator('#flashPercent').textContent(),'100%');
  state.flash={active:false};state.driver={installed:false,busy:false};
  await page.reload();await page.locator('#flashDriverInstall').click();
  await page.waitForFunction(()=>document.querySelector('#flashDriverInstall').disabled);
  assert.equal(installs,1);
  state.driver={...state.driver,busy:false,phase:'error',error:'已取消管理员授权，请重新点击安装驱动。',message:'已取消管理员授权，请重新点击安装驱动。'};
  await page.evaluate(s=>applyFlashStatus(s),state);
  assert.equal(await page.locator('#flashDriverInstall').isEnabled(),true);
  assert((await page.locator('#flashFeedback').getAttribute('class')).includes('error'));
  await page.screenshot({path:path.join(out,'driver-consent-canceled.png'),fullPage:true});
  installMode='missing';await page.locator('#flashDriverInstall').click();
  await page.waitForTimeout(1100);
  assert((await page.locator('#flashFeedback').textContent()).includes('完整解压'));
  assert.equal(await page.locator('#flashDriverNext').isEnabled(),false);
  state.driver={installed:false,busy:false,phase:'signature',error:'Windows 无法验证驱动签名'};
  await page.evaluate(s=>applyFlashStatus(s),state);
  assert.equal(await page.locator('#flashDriverRecovery').evaluate(node=>node.open),true);
  assert((await page.locator('#flashDriverRecovery').textContent()).includes('F7'));
  assert.equal(recoveryRequests,0);
  const recovery=page.waitForResponse(r=>r.url().endsWith('/api/driver/recovery'));
  await page.locator('#flashDriverRecoveryOpen').click();
  assert((await recovery).ok());
  assert.equal(recoveryRequests,1);
  installMode='start';await page.locator('#flashDriverInstall').click();
  await page.waitForFunction(()=>document.querySelector('#flashDriverInstall').textContent.includes('等待 Windows'));
  state.driver={installed:true,busy:false,phase:'done',message:'驱动安装成功'};
  await page.evaluate(s=>applyFlashStatus(s),state);
  assert.equal(await page.locator('#flashDriverNext').isEnabled(),true);
  assert.equal(await page.locator('#flashDriverRecovery').isVisible(),false);
  assert.deepEqual(errors,[]);
  console.log('PASS: full SHA, narrow layout, navigation/unload guards, progress, driver request/error/retry/success; no device operations');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
