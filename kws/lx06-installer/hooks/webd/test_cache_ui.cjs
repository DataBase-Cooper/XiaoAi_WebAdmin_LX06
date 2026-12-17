// Run with playwright-core and Chrome. Only uses a local fixture, never a speaker.
const {chromium}=require("playwright-core");
const assert=require("node:assert/strict"), http=require("node:http"), fs=require("node:fs");
const html=fs.readFileSync(__dirname+"/index.html","utf8");
(async()=>{
  let fw="V20261213-rc134", rev=1, apps=[], blocked="", drop=0, lists=0, writes=0;
  let holdStatus=false, lateStatus, holdVersion=false, lateVersion, failStatus=0;
  let expired=false;
  const pages=[], errors=[], cached=[];
  const server=http.createServer(async(req,res)=>{
    let raw="";
    for await(const chunk of req)raw+=chunk;
    const path=req.url.split("?")[0];
    if(path==="/"){
      const tag='W/"ui-'+rev+'"';
      const hit=req.headers["if-none-match"]===tag;
      pages.push(hit?304:200);
      res.writeHead(pages.at(-1),{"Content-Type":"text/html; charset=utf-8","Cache-Control":"private, no-cache",ETag:tag});
      return res.end(hit?"":html+"<span id='rev'>"+rev+"</span>");
    }
    if(req.headers["if-none-match"])cached.push(path);
    const reply=(data,status=200)=>{
      res.writeHead(status,{"Content-Type":"application/json","Cache-Control":"no-store"});
      res.end(JSON.stringify(data));
    };
    if(path==="/api/version"){
      const data={ok:true,version:fw};
      if(holdVersion){holdVersion=false;lateVersion=()=>reply(data);return;}
      return reply(data);
    }
    if(path==="/api/status"){
      if(expired)return reply({ok:false,error:"unauthorized"},401);
      const data={ok:true,apps,tmp_total_kb:40,tmp_used_kb:5,data_total_kb:100,data_used_kb:30};
      if(holdStatus){holdStatus=false;lateStatus=()=>reply(data);return;}
      if(failStatus){failStatus--;return reply({ok:false},503);}
      return reply(data);
    }
    if(path==="/api/apps"){
      writes++;
      const version=raw.match(/# LX06-SCRIPT-VERSION: (V[\w-]+)/)[1];
      apps=[{name:"cachetest.sh",version,size:98,installed:1700000000,uninstallable:1}];
      return reply({ok:true,...apps[0],data_free_kb:50});
    }
    if(path==="/api/apps/uninstall"){apps=[];return reply({ok:true});}
    if(path==="/api/upgrade/status")return reply({ok:true,run_version:fw,ota:{state:"idle"},running_slot:"boot0",boot:"boot0"});
    if(req.url==="/api/wakeword/market?notice")return reply({ok:true,accepted:true,challenge:"a".repeat(64)});
    if(req.url==="/api/wakeword/market?list"){
      lists++;
      const params=JSON.parse(raw);
      assert.equal(params.compact,1);
      if(drop){drop--;return reply({ok:false,error:"network"});}
      if(blocked)return reply({ok:false,error:blocked});
      return reply({ok:true,v:1,p:["小冬",1,2,4,2,20],i:[[4,"你好小智",40,1]],d:[[2,"语音样本",3]],n:[params.page,10,12,5]});
    }
    if(req.url==="/api/wakeword/market?create")
      return reply(blocked?{ok:false,error:blocked}:{ok:true,id:44,title:JSON.parse(raw).title});
    if(path==="/api/autostart")return reply({ok:true,on:1});
    return reply({ok:false,error:"fixture"});
  });
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  const browser=await chromium.launch({channel:"chrome",headless:true});
  try{
    const page=await browser.newPage({viewport:{width:390,height:844}});
    page.setDefaultTimeout(4300);
    page.on("pageerror",e=>{errors.push(String(e)); console.error(e.message)});
    const url="http://127.0.0.1:"+server.address().port+"/";
    const click=sel=>page.locator(sel).first().evaluate(el=>el.click());
    const has=(sel,t)=>page.waitForFunction(([sel,t])=>document.querySelector(sel)?.textContent.includes(t),[sel,t]);
    const shown=sel=>page.waitForFunction(sel=>!document.querySelector(sel).hidden,sel);
    const upload=version=>page.setInputFiles("#scriptFile",{name:"cachetest.sh",mimeType:"text/plain",buffer:Buffer.from("#!/bin/sh\n# LX06-SCRIPT-VERSION: "+version+"\nexit 0\n")});
    const resume=()=>page.evaluate(()=>{
      Object.defineProperty(document,"hidden",{configurable:true,value:true});
      document.dispatchEvent(new Event("visibilitychange"));
      delete document.hidden;
      document.dispatchEvent(new Event("visibilitychange"));
    });
    const waitFor=async f=>{for(let i=0;!f()&&i<70;i++)await page.waitForTimeout(25);assert(f());};
    await page.goto(url);
    await has("#appsList","暂无脚本");await has("#fwver-admin",fw);
    holdStatus=true;holdVersion=true;
    await resume();await waitFor(()=>lateStatus && lateVersion);
    await page.fill("#appSearchInput","other");
    await click('[data-filter="skill"]');
    await upload(fw);
    await has("#appsList",fw);
    lateStatus();await page.waitForTimeout(100);
    assert.match(await page.textContent("#appsList"),/cachetest\.sh/);
    assert.equal(await page.textContent('[data-filter="all"] .filter-total'),"1");
    fw="V20261214-rc135";failStatus=1;
    await upload(fw);await has("#appsList",fw);
    assert.equal(writes,2);
    await click("#firmwareUpgradeButton");await has("#upgradeSlotInfo",fw);
    lateVersion();await page.waitForTimeout(100);
    for(const id of ["#fwver-main","#fwver-admin"])assert.equal(await page.textContent(id),fw);
    await click("#upgradeClose");
    await click("#appsList .danger");
    await page.locator("#siteConfirm button").last().click();
    await has("#appsList","暂无脚本");
    assert.equal(await page.textContent('[data-filter="all"] .filter-total'),"0");
    assert.deepEqual(pages,[200]);
    console.log("PASS upload, filtered list, late reads, replace, retry without replay, firmware, uninstall");
    await click("#wwMarketButton");await shown("#marketBrowse");
    await has("#modelIdentity","7 分");await has("#marketList","3 / 5");
    await click("#modelIdentity");blocked="registration";await click("#identityBack");
    await shown("#marketRetry");assert.equal(lists,2);
    for(const id of ["#marketList","#modelIdentity","#identityName"])assert.equal(await page.textContent(id),"");
    blocked="";drop=1;await click("#marketRetry");await shown("#marketBrowse");
    assert.equal(lists,4);
    await click("#marketList button");blocked="unavailable";await click("#marketBack");
    await shown("#marketRetry");await has("#marketStatus","暂不可用");
    assert.equal(lists,5);
    blocked="";await click("#marketRetry");await shown("#marketBrowse");
    await click("#marketAdd");await page.fill("#marketInput","新增测试");
    await click("#marketCreate");await has("#marketWord","新增测试");assert.equal(lists,6);
    await click("#marketBack");await shown("#marketBrowse");assert.equal(lists,7);
    await click("#marketAdd");await page.fill("#marketInput","测试录音");blocked="login";
    await click("#marketCreate");await shown("#marketRetry");await has("#marketStatus","请在米家确认绑定");
    await resume();await page.waitForTimeout(100);
    assert.equal(await page.locator("#wwMarket").evaluate(el=>el.open),false);
    await click("#wwMarketButton");await shown("#marketRetry");assert.equal(lists,8);
    assert.equal(await page.textContent("#marketList"),"");
    console.log("PASS market account expiry, ban, return, retry, create, logout, reopen");
    fw="V20261214-rc136";apps=[{name:"external.sh",uninstallable:1,version:fw}];
    await resume();await has("#appsList","external.sh");await has("#fwver-admin",fw);
    await page.goto("about:blank");await page.goto(url);await has("#appsList",fw);
    assert.deepEqual(pages,[200,304]);
    rev++;fw="V20261214-rc137";await page.goto("about:blank");await page.goto(url);
    await has("#rev","2");await has("#fwver-admin",fw);
    assert.deepEqual(pages,[200,304,200]);
    blocked="";
    await click("#wwMarketButton");await shown("#marketBrowse");
    await click("#marketNext");await has("#marketPage","2 / 2");await shown("#marketBrowse");
    blocked="binding";await click("#marketPrev");await shown("#marketRetry");
    assert.equal(await page.textContent("#modelIdentity"),"");
    blocked="";await click("#marketRetry");await shown("#marketBrowse");
    blocked="device";
    await page.evaluate(()=>document.querySelector("#marketSearch").requestSubmit());
    await shown("#marketRetry");assert.equal(await page.textContent("#marketList"),"");
    assert.equal(lists,13);
    expired=true;await resume();await shown("#loginPage");
    assert.equal(await page.textContent("#appsList"),"");
    assert.equal(await page.locator("#wwMarket").evaluate(el=>el.open),false);
    console.log("PASS page and search authorization, session expiry clears private content");
    assert.deepEqual(cached,[]);assert.deepEqual(errors,[]);
    console.log("PASS tab resume, revalidation 200/304/200, fresh version and dynamic data");
  }finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
