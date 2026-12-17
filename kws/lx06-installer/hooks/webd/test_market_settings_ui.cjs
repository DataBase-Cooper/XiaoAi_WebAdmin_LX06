// UI exercises against a loopback server. Read only extension declarations, never execute the scripts.
const {chromium}=require("playwright-core"),assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),http=require("node:http");
const html=fs.readFileSync(path.join(__dirname,"index.html"));
assert(!html.includes("owwNear") && !html.includes("近音词唤醒"));
const root=path.resolve(process.argv[2]||path.join(__dirname,"../../build/rc134-release/scripts"));
const names=fs.readdirSync(root).filter(n=>n.endsWith(".sh")).sort();
const scripts=Object.fromEntries(names.map(name=>{
  const s=JSON.parse(fs.readFileSync(path.join(root,name),"utf8").match(/# LX06-EXTENSION-BEGIN\r?\n# ([^\r\n]+)/)[1]);
  const field=s.fields.find(f=>["MODEL_INTERRUPT","XZ_INTERRUPT_TEXT","DB_INTERRUPT","speaker_room","weather_city","official_music","official_story","official_command","aux_priority"].includes(f.name));
  const step=s.flow?.steps.find(st=>st.fields.includes(field.name)&&st.actions.includes("save"))?.id;
  assert(field && s.actions.find(a=>a.id==="save").fields.includes(field.name),name);
  const check=field.type==="checkbox";
  return [name,{s,step,key:field.name,check,actual:check?"true":"首次读取",saved:check?"false":"修改内容",loads:0,writes:0}];
}));
assert(names.length>=12);
const errors=[],writes=[];
const accepted=new Set();
const scriptVersion="V20261216-rc159",scriptHash="b".repeat(64);
let ticket=null,read=false,denyUse=true;
let rejectionBatch=41,exempt=false,account="a",lists=0,accepts=0,attempts=0;
const apps=names.map(name=>({name,uninstallable:1,extension:1,size:123,version:"V20261213-rc134"}));
let nickname="小冬",count=0,report=0,phase="",cancelled=false,mode="",jobs=0,fail="",mark=0;
const installable=[[10,"你好小智",48,9,"nihao_xiaozhi",null,7,1796958597,null,3],[11,"你好管家",36,10,"nihao_guanjia","beta",6,1796958597,null,1],[72,"测试新词",25,10,"kw_72"]];
const installed=new Set(), stamps=new Map();
const history=[["a".repeat(64),1796958597],["b".repeat(64),1796958397],["c".repeat(64),1796958097]];
installable[0].push(history);installable[1].push(history.slice(0,2));
const downloads=[];
const syncRequests=[];
const routes=new Map();
const models=()=>({ok:true,openwakeword:true,ready:false,scripts:[],words:installable.filter(r=>installed.has(r[4])).map(r=>({id:r[4],label:r[1],legacy_pack:r===installable[1],target:routes.get(r[4])||"disabled",threshold:routes.get(r[4])==="warmup"?40:60,deployed:stamps.get(r[4])||0}))});
let plays=0,stops=0,protectedSeq=0,denyPlay=false,heardID="",denyFinish=false;
let hold=false,release,submitted=0,takeID='',fault='',failedEvent='';
const server=http.createServer(async(req,res)=>{
  const url=new URL(req.url,"http://localhost");
  const p=url.pathname;
  let raw="";for await(const chunk of req)raw+=chunk;
  const body=raw?JSON.parse(raw):{};
  const send=(data,code=200)=>{
    if(mode==="download"&&url.search==="?list"){
      // Stale server hints for an uninstalled beta and an uninstalled public model.
      data.updates=["nihao_guanjia","kw_72"].filter(id=>!installed.has(id)||process.env.WEB88_EN);
    }
    res.writeHead(code,{"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store"});
    res.end(JSON.stringify(data));
  };
  if(p==="/"){res.setHeader("Content-Type","text/html; charset=utf-8");return res.end(html);}
  if(p==="/api/status")return send({ok:true,apps});
  if(p==="/api/version")return send({ok:true,version:"V20261213-rc134"});
  if(p.startsWith("/api/apps/extension")){
    const name=url.searchParams.get("name")||body.name,a=scripts[name];
    if(p.endsWith("/action")){
      if(body.action==="load")a.loads++;
      else if(body.action==="save"){
        a.writes++;writes.push(body);
        if(mode!=="save-error")a.actual=body.values[a.key];
      }else errors.push("unexpected "+body.action);
      a.action=body.action;
      return send({ok:true});
    }
    if(p.endsWith("/state")){
      const event={step:a.step,message:"配置已读取"};
      const values={[a.key]:a.actual};
      if(name==="mijia_mcp.sh" && mode!=="partial")values.manual_devices="[]";
      if(a.action==="save" && mode==="save-error")return send({ok:true,running:false,exit:1,event:{message:"未保存"}});
      if(a.action==="load" && mode==="read-error")return send({ok:false,error:"读取失败"},503);
      const state={ok:true,running:false,exit:0,event,values};
      if(hold){hold=false;release=()=>send(state);return;}
      return send(state);
    }
    return send({ok:true,schema:a.s});
  }
  if(p==="/api/wakeword/openwakeword"){
    assert(installed.has(body.word));
    if(body.target==="warmup")assert.equal(body.challenge,account.repeat(64));
    routes.set(body.word,body.target);return send(models());
  }
  if(p==="/api/wakeword")return send(models());
  if(p==="/api/wakeword/market"){
    assert.equal(req.headers["x-lx06-wake-sample"],"1");
    const challenge=account.repeat(64);
    if(url.search==="?notice")return send({ok:true,accepted:accepted.has(account),challenge});
    if(url.search==="?accept"){
      if(body.challenge!==challenge)return send({ok:false,error:"account_changed"});
      if(fault==="save"){fault="";return send({ok:false,error:"consent_save"});}
      accepted.add(account);accepts++;
      return send({ok:true,accepted:true});
    }
    if(url.search==="?list" && body.engine==="oww-mlp2"){
      assert.equal(body.notice,2);assert.equal(body.versions,1);assert.equal(body.updates,1);
      if(body.sync_models)syncRequests.push(body);
      assert(!body.installed);lists++;
    }
    if(url.search!=="?remove")assert(accepted.has(account));
    const script={id:91,filename:"demo.sh",title:"Demo",description:"Sample",version:scriptVersion,author:"Publisher",sha256:scriptHash,compatible:true,size:90};
    if(url.search==="?scripts")return send({ok:true,page:0,items:[{...script,mine:true}],firmware:scriptVersion});
    if(url.search==="?preview"){
      assert.equal(typeof body.id,"string");
      return send({ok:true,data:Buffer.from("#!/bin/sh\necho demo").toString("base64")});
    }
    if(url.search==="?repairDraft"){
      assert.equal(body.filename,"xz_watch.sh");
      if(denyUse){denyUse=false;return send({ok:false,error:"not_used"});}
      return send({ok:true,filename:body.filename,version:scriptVersion,sha256:scriptHash,installed:1797000000,used:1797000100,log:"cookie=private\nline one\naccess_token=private\nline two"});
    }
    if(url.search==="?recipient")return send({ok:true,title:"Example",author:"Publisher"});
    if(url.search==="?repair"){
      assert.equal(body.stamp,"1797000000-1797000100");assert.equal(body.log,"line one\nline two");
      ticket={...script,...body,installed:1797000000,used:1797000100,submitted:1797000200,firmware:scriptVersion};
      return send({ok:true,saved:true});
    }
    if(url.search==="?inbox")return send({ok:true,unread:read?0:1,page:0,items:[{...ticket,seen:read}]});
    if(url.search==="?markread"){assert.equal(body.id,91);read=true;return send({ok:true});}
    if(mode==="download"){
      if(url.search==="?list")return send({ok:true,v:1,rejected_count:1,rejected_batch:42,download_exempt:exempt,p:[nickname,0,0,0,0,20],i:[...installable.slice(0,2),[89,"豆包豆包",25,0,null,"beta",2,1797293563,"kw_89",0],installable[2],[3,"小爱同学",0,0],[90,"舒克舒克",0,0],...(body.sort==="latest"?[[92,"Hey Jarvis",0,0,null,"beta",0,1797293563,"kw_92",0]]:[])],d:[],n:[0,10,installable.length+3,5]});
      assert(installable.some(r=>r[4]===body.word));
      if(fault==="offline"){fault="";return send({ok:false,error:"下载失败"},502);}
      if(fault==="full"){fault="";return send({ok:false,error:"目前系统只支持最多8个唤醒词"},409);}
      if(fault==="remove"){fault="";return send({ok:false,error:"卸载失败，请重试"},502);}
      if(url.search==="?download"){downloads.push(body);installed.add(body.word);stamps.set(body.word,body.word==="kw_72"?0:1796958600+attempts++);}
      else {assert.equal(url.search,"?remove");installed.delete(body.word);}
      return send(models());
    }
    if(fail==="pair")return send({ok:false,error:"pending",code:"ABCD00001234",ref:"0011BEEF",remaining:600},403);
    if(url.search==="?alias"){
      nickname=body.nickname;
      return send({ok:true,profile:{nickname,positives:count,negatives:report,scripts:0,negative_today:report,negative_limit:20,total:count+report}});
    }
    if(url.search==="?reviewPlay" || url.search==="?reviewStop"){
      assert.match(body.id,/^[a-f0-9]{32}$/);
      return send({ok:true,state:"protected"});
    }
    if(url.search==="?review"){
      if(body.dismiss){
        assert.equal(body.dismiss,rejectionBatch);
        if(fault==="dismiss"){fault="";return send({ok:false,error:"network"},503);}
        rejectionBatch=0;return send({ok:true,dismissed:true});
      }
      if(body.id){
        const wav=Buffer.alloc(32044);
        Buffer.from("52494646247d000057415645666d74201000000001000100803e0000007d00000200100064617461007d0000","hex").copy(wav);
        return send({ok:true,audio:wav.toString("base64")});
      }
      return send({ok:true,items:[{id:1,title:"豆包助手",reason:"可能缺字，请完整朗读",time:1797010200,negative:false}],more:!body.page});
    }
    if(url.search==="?create")return send({ok:true,id:8,title:"测试词"});
    return send({ok:true,v:1,rejected_count:rejectionBatch?6:0,rejected_batch:rejectionBatch,opened:lists===1,download_required:10,p:[nickname,count>=5?count:0,report,0,report,20],
      i:count>=5?[[8,"测试词",count,count]]:[],d:count<5?[[8,"测试词",count]]:[],n:[0,10,count>=5?1:0,5]});
  }
  if(p.endsWith("/market/record")){
    assert.equal(url.searchParams.get("review"),"1");
    assert(body.title&&body.title.length>=2);heardID="";
    takeID=url.searchParams.get("id");
    jobs++;phase="recording";cancelled=false;return send({ok:true,state:"verifying"});
  }
  if(p.endsWith("/market/listen")){
    assert.equal(req.headers["x-lx06-wake-sample"],"1");
    assert.equal(url.searchParams.get("id"),takeID);assert.equal(phase,"review");
    const wav=Buffer.alloc(32044);
    Buffer.from("52494646247d000057415645666d74201000000001000100803e0000007d00000200100064617461007d0000","hex").copy(wav);
    for(let i=0;i<16000;i++)wav.writeInt16LE(Math.round(800*Math.sin(i*.12)),44+2*i);
    res.writeHead(200,{"Content-Type":"audio/wav","Cache-Control":"no-store"});return res.end(wav);
  }
  if(p.endsWith("/market/play")||p.endsWith("/market/stop")||p.endsWith("/market/finish")){
    assert.equal(req.headers["x-lx06-wake-sample"],"1");
    assert.equal(url.searchParams.get("id"),takeID);
    const seq=Number(url.searchParams.get("seq"));
    assert(seq>0);
    if(p.endsWith("/finish")){
      assert.equal(protectedSeq,seq);
      if(denyFinish)return send({ok:false,error:"请完整试听本次录音"},409);
      heardID=takeID;protectedSeq=0;stops++;
      return send({ok:true});
    }
    if(p.endsWith("/stop")){
      if(protectedSeq===seq){protectedSeq=0;stops++;}
      return send({ok:true});
    }
    if(denyPlay)return send({ok:false,error:"未能暂停唤醒"},503);
    assert.equal(phase,"review");
    protectedSeq=seq;plays++;
    return send({ok:true,state:"protected"});
  }
  if(p.endsWith("/market/submit")){
    assert.equal(url.searchParams.get("id"),takeID);
    assert(["review","retry","retry_xiaomi"].includes(phase));
    assert.equal(heardID,takeID);
    submitted++;
    phase="uploading";
    if(fault==="lost-reply"){
      fault="";count++;phase="saved";
      return send({ok:false,error:"上次请求超时"},504);
    }
    return send({ok:true,state:"uploading"});
  }
  if(p.endsWith("/market/cancel")){cancelled=true;return send({ok:true,state:"cancelling"});}
  if(p.endsWith("/market/status")){
    assert.equal(url.searchParams.get("id"),takeID);
    if(cancelled)return send({ok:true,state:"cancelled"});
    if(fail)return send({ok:false,error:fail},fail.includes('账号')?403:409);
    if(phase==="recording"||phase==="review"){phase="review";return send({ok:true,state:phase});}
    if(phase==="uploading"&&fault==="offline"){fault="";phase="retry";}
    if(phase==="uploading"&&fault==="xiaomi"){fault="";phase="retry_xiaomi";}
    if(["retry","retry_xiaomi","saved"].includes(phase))return send({ok:true,state:phase});
    assert.equal(phase,"uploading");count++;return send({ok:true,state:"saved"});
  }
  if(p==="/api/wakeword/log")return send({ok:true,events:["你好小智","小爱同学","你好管家","你好小智"].map((word,i)=>({
    id:i+1,time:"2026-12-14 00:00:00",word,matched:i!==3,recording:true,reportable:i!==3
  }))});
  if(p==="/api/wakeword/log/report"){
    attempts++;
    if(!accepted.has(account)||body.challenge!==account.repeat(64))
      return send({ok:false,code:"consent_required",error:"请重新核验"},403);
    if(fail==="pair")return send({ok:false,code:"enrollment_required",error:"请绑定"},403);
    if(fault==="offline"){
      failedEvent=url.searchParams.get("id");fault="";
      return send({ok:false,error:"误唤上报失败，请检查网络后重试"},502);
    }
    if(failedEvent){assert.equal(url.searchParams.get("id"),failedEvent);failedEvent="";}
    mark++;
    if(fail.includes('已提交'))return send({ok:false,code:'duplicate',error:fail},409);
    if(fail)return send({ok:false,error:fail},403);
    report++;return send({ok:true});
  }
  return send({ok:false,error:"fixture"});
});
(async()=>{
  await new Promise(r=>server.listen(0,"127.0.0.1",r));
  const browser=await chromium.launch({channel:"chrome",headless:true});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  page.on("pageerror",e=>{errors.push(String(e));console.error(e.message);});
  const homepage=[];
  page.on("request",r=>homepage.push(new URL(r.url())));
  page.setDefaultTimeout(3200);
  const click=sel=>page.locator(sel).first().evaluate(el=>el.click());
  const has=(sel,t)=>page.waitForFunction(([sel,t])=>document.querySelector(sel)?.textContent.includes(t),[sel,t]);
  const waitFor=async f=>{for(let i=0;!f()&&i<80;i++)await page.waitForTimeout(25);assert(f());};
  const close=()=>click("#extensionClose");
  const checkFullSlots=async english=>{
    const button=page.locator('[aria-label="'+(english?"Download ":"下载")+'测试新词"]');
    const before=downloads.length;
    const size=page.viewportSize();
    for(const width of [320,390,1024]){
      await page.setViewportSize({width,height:width===320?568:800});
      fault="full";
      await button.click();
      await has("#marketTitle",english?"Model download failed":"模型下载失败");
      await has("#siteQuestionText",english?"up to 8 wake words":"目前系统只支持最多8个唤醒词");
      const dismiss=page.locator("#wwMarket .download-error .dialog-button");
      await dismiss.waitFor();
      assert(await dismiss.evaluate(el=>document.activeElement===el&&el.getBoundingClientRect().bottom<=innerHeight));
      assert(await page.locator("#siteQuestionText").evaluate(el=>{
        const r=el.getBoundingClientRect();
        return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight;
      }));
      if(process.env.MARKET_PREVIEW)await page.screenshot({animations:"disabled",path:process.env.MARKET_PREVIEW+"/full-"+(english?"en-":"zh-")+width+".png"});
      if(width===390)await page.keyboard.press("Escape");else await dismiss.click();
      assert(await button.isVisible()&&await button.isEnabled());
      assert.equal(downloads.length,before);
    }
    await page.setViewportSize(size);
    console.log("PASS full model slots: visible warning, dismiss and retry",english?"en":"zh");
  };
  const checkStamp=async(kind="update")=>{
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    const rows=page.locator("#marketList .model-"+kind);
    assert(await rows.count()>0);
    assert(await rows.evaluateAll((cards,beta)=>cards.every(el=>{
      const name=el.querySelector(".model-heading strong"),rect=name.getBoundingClientRect();
      const style=getComputedStyle(name,"::after"),bg=style.backgroundImage;
      const button=el.querySelector(".model-download,.model-heading>.mini-btn");
      const offset=parseFloat(style.left),stampRight=rect.left+offset+parseFloat(style.width);
      return bg.includes("image/svg+xml")&&bg.includes("rotate(-13")&&
        style.position==="absolute"&&Number(style.zIndex)>0&&style.pointerEvents==="none"&&
        Number(style.opacity)>0&&Number(style.opacity)<1&&
        offset>=0&&stampRight<=button.getBoundingClientRect().left&&
        (rect.width<108||offset>=3.5*parseFloat(getComputedStyle(name).fontSize))&&
        bg.includes(beta?"BETA":"NEW")&&!/[新版内测]/.test(decodeURIComponent(bg))&&
        !el.matches(".model-beta.model-update");
    }),kind==="beta"));
  };
  const checkButtons=async()=>{
    const sizes=await page.locator("#marketBrowse").evaluateAll(heads=>heads.flatMap(h=>
      [...h.querySelectorAll("#marketOrder button,.market-actions .mini-btn,#marketSearch .mini-btn,#marketPages .mini-btn,.model-heading>.mini-btn,.model-download")].filter(b=>b.offsetWidth).map(b=>{
        const inner=b.querySelector("button")||b;
        return [b.offsetWidth,b.offsetHeight,inner.scrollWidth-inner.clientWidth,inner.textContent];
      })));
    assert(sizes.length>=6&&sizes.every(([w,h,extra])=>w===sizes[0][0]&&h===32&&extra<=1),JSON.stringify(sizes));
    assert(sizes[0][0]>=70);
    assert.equal(await page.locator(".model-arrow").first().evaluate(e=>e.offsetWidth),22);
    assert(await page.locator("#marketList .model-download").evaluateAll(groups=>groups.every(g=>{
      const picker=g.querySelector("select"),arrow=picker.parentElement;
      picker.focus();
      const ok=document.activeElement===picker&&getComputedStyle(g).borderWidth==="1px"&&
        [picker,arrow,g.querySelector("button")].every(n=>getComputedStyle(n).borderWidth==="0px")&&
        [picker,arrow].every(n=>getComputedStyle(n).outlineStyle==="none"&&getComputedStyle(n).boxShadow==="none");
      picker.blur();return ok;
    })));
    assert(sizes.some(x=>["内测","Beta"].includes(x[3]))&&sizes.some(x=>["征集中","Collecting"].includes(x[3]))&&sizes.some(x=>["已安装","Installed"].includes(x[3])),JSON.stringify(sizes));
    console.log("PASS action width",page.viewportSize().width,sizes[0][0],sizes.map(s=>s[3]).join(" "));
  };
  const open=async name=>{
    await page.locator("#appsList .app-row").filter({hasText:name}).locator(".btn-primary-soft").first().evaluate(el=>el.click());
  };
  const expectValue=async (a,value)=>page.waitForFunction(([key,value])=>{
    const el=document.getElementById("extension-"+key);
    return el&&!el.disabled&&(el.type==="checkbox"?String(el.checked):el.value)===value;
  },[a.key,value]);
  const edit=async (a,value)=>{
    await page.evaluate(([key,value])=>{
      const el=document.getElementById("extension-"+key);
      if(el.type==="checkbox")el.checked=value==="true";else el.value=value;
      el.dispatchEvent(new Event("input",{bubbles:true}));el.dispatchEvent(new Event("change",{bubbles:true}));
    },[a.key,value]);
    await click("#extensionActions .extension-save");
  };
  try{
    await page.goto("http://127.0.0.1:"+server.address().port+"/");
    await has("#appsList","news_mcp.sh");
    await has("#owwWords","暂未安装");
    assert(!homepage.some(u=>u.hostname!=="127.0.0.1"||u.pathname.startsWith("/api/wakeword/market")));
    console.log("PASS home loads local state only");
    accepted.add(account);
    await click("#scriptStoreButton");await has("#storeList","Demo");
    await click("#storeList .script-title");await has("#storeSource","echo demo");
    await click("#storeClose");
    await page.route("**/api/apps/log?*",route=>route.fulfill({json:{ok:true,on:1,data:"visible\n",next:8,size:8,done:true}}));
    await page.locator("#appsList .app-row").filter({hasText:"xz_watch.sh"}).getByRole("button",{name:"日志",exact:true}).click();
    await has("#logBody","visible");await click("#showRepair");await has("#repairStatus","本次开机");
    await click("#repairRetry");await has("#repairAuthor","Publisher");
    assert.equal(await page.locator("#repairLog").textContent(),"line one\nline two");
    await click("#showScriptLog");await has("#logBody","visible");await click("#showRepair");
    await page.fill("#repairNote","<img src=x> failed");await page.click("#submitRepair");
    await has("#repairStatus","已将报修");await click("#closeLogButton");await page.unroute("**/api/apps/log?*");
    await click("#developerButton");await has("#inboxUnread","1");await page.click("#inboxList summary");
    await has("#inboxList","<img src=x> failed");await has("#inboxUnread","0");
    assert.equal(await page.locator("#inboxList img").count(),0);
    assert.equal(await page.locator("#inboxList pre").textContent(),"line one\nline two");
    await click("#inboxClose");accepted.delete(account);
    console.log("PASS script market, use gate, retry, log redaction, report and developer inbox");
    if(process.env.WEB88_EN){
      const leftovers=new Set();
      async function check(sel){
        await page.waitForTimeout(75);
        const result=await page.locator(sel).evaluate(el=>{
          const walker=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
          const text=[];
          for(let n=walker.nextNode();n;n=walker.nextNode()){
            const p=n.parentElement;
            if(p?.offsetWidth&&p.offsetHeight && !p.closest("textarea,script,style,code,.log-msg,[translate=no]")&&/[一-鿿]/.test(n.data.replace(/“[^”]*”/g,"")))text.push(n.data.trim().slice(0,110));
          }
          const overflow=[...el.querySelectorAll("button,h2,.panel-heading,.market-line,.window-body,.core-row,.app-row,.model-heading,.storage-card,.extension-scroll")].filter(e=>e.clientWidth&&e.scrollWidth>e.clientWidth+2).map(e=>e.id||e.className);
          return {text,overflow,wide:document.documentElement.scrollWidth>innerWidth};
        });
        for(const t of result.text)leftovers.add(t);
        for(const t of result.overflow)leftovers.add("overflow "+t);
        assert(!result.wide,"page overflow "+sel);
      }
      const lang=".admin-actions [data-language]";
      await click("#loginPage [data-language]");await has("#quickNav","Wake models");
      assert.equal(await page.locator("html").getAttribute("lang"),"en");
      assert(await page.locator("#loginButton").textContent().then(t=>t.includes("Sign in")));
      await click(lang);await has("#quickNav","唤醒模型");await click(lang);
      await page.evaluate(()=>{
        const o=document.createElement("option");o.textContent="本地直连";o.id="translationFixture";
        const select=document.createElement("select");select.hidden=true;select.append(o);document.body.append(select);
      });
      await has("#translationFixture","Local");
      assert.equal(await page.locator("#translationFixture").evaluate(e=>e.value),"本地直连");
      assert.equal(await page.locator("#password").getAttribute("placeholder"),"Enter your password");
      await page.reload();await has("#appsList","Doubao");
      accepted.add(account);
      await click("#scriptStoreButton");await has("#storeList","Publisher (me)");
      await check("#scriptStore");await click("#storeClose");
      await page.route("**/api/apps/log?*",route=>route.fulfill({json:{ok:true,on:1,data:"visible",next:7,size:7,done:true}}));
      await page.locator("#appsList .app-row").filter({hasText:"xz_watch.sh"}).getByRole("button",{name:"Log",exact:true}).click();
      await has("#logBody","visible");await click("#showRepair");await has("#repairAuthor","Publisher");
      await check("#repairPanel");await page.uncheck("#attachLog");
      assert(await page.locator("#repairLog").isHidden());
      await click("#closeLogButton");await page.unroute("**/api/apps/log?*");
      await click("#developerButton");await has("#inboxList","Demo");await page.click("#inboxList summary");
      await check("#developerInbox");await click("#inboxClose");accepted.delete(account);
      // Inject two real cursor advances, then read the same event through
      // the per-script history. No device, credentials or disk edits involved.
      let seq=0;
      const entry="[信息] MCP 目录已返回 2 页，搜索工具所在页 1，待取下一页 0";
      await page.route("**/api/apps/logs",route=>{
        seq++;
        return route.fulfill({json:{ok:true,entries:[{key:"xz_watch.sh:1",name:"xz_watch.sh",log_name:"小智",cursor:"a:"+seq+":e",copy_codes:1,data:seq===1?entry+"\n":seq===2?"[工具] 调用米家智能家居控制\n":""}]}});
      });
      await has("#consoleOutput","MCP catalog");
      await page.waitForFunction(()=>document.querySelector("#consoleOutput").textContent.includes("Calling Mi Home controls"),null,{timeout:6000});
      await page.route("**/api/apps/log?*",route=>route.fulfill({json:{ok:true,on:1,data:entry,next:125,size:125,done:true}}));
      await page.locator("#appsList .app-row").filter({hasText:"xz_watch.sh"}).getByRole("button",{name:"Log",exact:true}).click();
      await has("#logBody","Search tools on page 1");
      await click(lang);await has("#logBody","MCP 目录已返回 2 页");
      await click(lang);await has("#logBody","MCP catalog");
      await click("#closeLogButton");
      await page.unroute("**/api/apps/logs");
      await page.unroute("**/api/apps/log?*");
      console.log("PASS incoming bilingual live script feed and script history");
      const records=[
        "[xz_watch.sh] [信息] 已唤醒小智，开始对话（唤醒词：你好小智）",
        "[xz_watch.sh] [信息] MCP 目录已返回 2 页，搜索工具所在页 1，待取下一页 0",
        "[xz_watch.sh] [工具] 调用米家智能家居控制",
        "[xz_watch.sh] [提示] 绑定码 123456 请到 https://xiaozhi.me/console/agents 填写",
        "[doubao_watch.sh] [本机直连] self_news_search",
        "[chatgpt_account.sh] [工具] 本地直连 网络搜索",
        "[deepseek_account.sh] [工具] AI 选择 self.time",
        "[grok_account.sh] [工具] 查天气：北京",
        "[super_xiaoai_account.sh] [工具] 本地直连 后台任务",
        "[news_mcp.sh] [信息] 缓存未命中 类型=新闻 主题=热点",
        "[online_music_mcp.sh] [提示] 搜歌请求 歌手=南拳妈妈 歌名=下雨天",
        "[kids_story_mcp.sh] [信息] 故事已停止播放",
        "[mijia_mcp.sh] [成功] 操作指令已受理，未返回设备执行结果。",
        "[mcp_task_watch.sh] [信息] 已发起 MCP 调用（工具：task），等待返回…",
        "[open-door.sh] [成功] 开门指令已发送成功（code=200），请现场确认门体状态。",
        "[xz_watch.sh] [我说] 调用米家智能家居控制",
        "[xz_watch.sh] [回复] 音乐已停止播放",
        "[xz_watch.sh] [新闻原文] 他说 <img src=x onerror=throw(1)>",
        "[空间] TMP、DATA 数据已刷新"
      ].join("\n");
      await page.evaluate(text=>{
        for(const id of ["consoleOutput","logBody"]){
          const el=document.getElementById(id);
          el._rawLogText=text;el._logCodes=id==="logBody";
        }
        window.LX06Sheets.reprintLogs();
      },records);
      for(const id of ["#consoleOutput","#logBody"]){
        await has(id,"Xiaozhi is awake");await has(id,"Search tools on page 1");
        const output=await page.textContent(id);
        for(const expected of ["Calling Mi Home controls","Direct local call","Web Search","AI selected","Weather: 北京","Background task","Cache miss type=news topic=headlines","artist=南拳妈妈 title=下雨天","Story stopped","Command accepted","MCP call sent","Door request sent","TMP, DATA storage refreshed","你好小智","123456"])assert(output.includes(expected),expected+" missing from "+output);
        assert.equal(await page.locator(id+" img").count(),0);
        assert.equal(await page.locator(id+" .code-copy").count(),id==="#logBody"?1:0);
        assert((await page.textContent(id+" .k-user")).includes("调用米家智能家居控制"));
        assert((await page.textContent(id+" .k-reply")).includes("音乐已停止播放"));
      }
      await page.fill("#consoleSearchInput","cache miss");
      assert.equal(await page.locator("#consoleOutput .log-row:not([hidden])").count(),1);
      await click(lang);await has("#logBody","缓存未命中");
      assert.equal(await page.locator("#consoleOutput .log-row:not([hidden])").count(),0);
      await click(lang);await has("#logBody","Cache miss");
      assert.equal(await page.locator("#consoleOutput .log-row:not([hidden])").count(),1);
      assert.equal(await page.locator("#logBody").evaluate(el=>el._rawLogText),records);
      await page.fill("#consoleSearchInput","");
      await page.reload();await has("#appsList","Doubao");
      console.log("PASS bilingual logs, code permissions, filtering and raw transcripts");
      await has("#appsList","Super XiaoAI");await has("#appsList","Xiaozhi");
      await page.fill("#appSearchInput","super xiaoai");await has("#appsList","super_xiaoai_account.sh");
      await page.fill("#appSearchInput","");await has("#appsList","news_mcp.sh");
      for(const name of names){
        const a=scripts[name];await open(name);await expectValue(a,a.actual);
        await check("#extensionModal");
        const before=await page.locator("#extensionModal select").evaluateAll(els=>els.map(e=>[e.value,...Array.from(e.options,o=>o.value)]));
        await click(lang);await click(lang);await expectValue(a,a.actual);
        assert.deepEqual(await page.locator("#extensionModal select").evaluateAll(els=>els.map(e=>[e.value,...Array.from(e.options,o=>o.value)])),before);
        await edit(a,a.saved);await waitFor(()=>a.writes===1);await expectValue(a,a.saved);await close();assert.equal(a.actual,a.saved);
      }
      mode="download";installed.add("nihao_guanjia");await click("#wwMarketButton");await has(".wake-notice","Xiaomi");
      await check(".wake-notice");await click(".wake-notice .dialog-button-primary");
      await has("#marketList","Download");
      await page.locator("#marketList .model-update").waitFor();
      assert.equal(await page.locator("#marketList .market-line:first-child strong").textContent(),"你好管家");
      await has(".model-download select","Default");
      await has("#rejectedCount","AI rejected 1 clip");
      assert.equal(await page.locator("#dismissRejected").getAttribute("aria-label"),"Dismiss this notice");
      for(const width of [320,340,350,360,390,768,1024]){
        await page.setViewportSize({width,height:800});await check("#wwMarket");await checkButtons();
        await checkStamp();
        await checkStamp("beta");
        if(process.env.MARKET_PREVIEW)await page.screenshot({path:process.env.MARKET_PREVIEW+"/en-"+width+".png"});
      }
      assert.equal(await page.locator("#marketList .model-update").count(),1);
      assert.equal(await page.locator("#marketList .market-rank").first().textContent(),"01");
      await checkFullSlots(true);
      await click('[aria-label="Beta download 你好管家"]');
      await page.locator("#marketList .market-line:nth-child(2).model-beta").waitFor();
      assert.equal(await page.locator("#marketList .market-line:first-child strong").textContent(),"你好小智");
      await checkStamp("beta");
      assert.equal(await page.locator("#marketList .model-update").count(),0);
      console.log("PASS beta update restores beta stamp");
      await click('[aria-label="Train 你好小智"]');await has("#marketProgress","more to download");await check("#marketTrain");
      await has("#marketGuide","speaker");
      await has("#marketGuide","entire recording");
      if(process.env.MARKET_PREVIEW)await page.screenshot({path:process.env.MARKET_PREVIEW+"/guide-en.png"});
      await click("#marketBack");await has("#marketList","Download");await click("#marketClose");
      await click("#owwLogButton");await has("#owwLogList","Replay");await check("#owwLog");await click("#owwLog .dialog-close");
      await check("#adminPage");
      await click(lang);await has("#quickNav","唤醒模型");await has("#appsList","超级小爱");
      const missing=[...leftovers].filter(t=>!/^(Alarm|Wake-up|Reminder|Relative time|Timer|Devices|Status|Match local triggers|小冬 ·|你好小智$|你好管家$|小爱同学)/.test(t));
      assert.deepEqual(missing,[]);
      assert.deepEqual(errors,[]);console.log("PASS English",names.length);return;
    }
    for(const name of names){
      const a=scripts[name];
      console.log("checking",name,a.key);
      await open(name);await expectValue(a,a.actual);
      await edit(a,a.saved);await waitFor(()=>a.writes===1);
      assert.equal(a.actual,a.saved);
      await expectValue(a,a.saved);await close();
      await open(name);await expectValue(a,a.saved);await close();
      a.actual=a.check?"true":"外部变更";
      await open(name);await expectValue(a,a.actual);await close();
      assert.equal(a.loads,3);assert.equal(a.writes,1);
    }
    assert.equal(writes.length,names.length);
    if(process.env.LX06_UI_FIXTURE_OUTPUT)
      fs.writeFileSync(process.env.LX06_UI_FIXTURE_OUTPUT,JSON.stringify(writes),{mode:0o600});
    console.log("PASS script settings",names.length,"load/save/reopen/external change");
    mode="partial";await open("mijia_mcp.sh");await has("#extensionMessage","配置列表未读取完整");
    assert(await page.locator("#extensionActions .extension-save").isDisabled());
    mode="";await click("#extensionRetry");await expectValue(scripts["mijia_mcp.sh"],"外部变更");
    assert.equal(await page.locator("#extension-manual_devices").inputValue(),"[]");
    await close();console.log("PASS incomplete list blocked, explicit empty list accepted on retry");
    const name="news_mcp.sh",a=scripts[name];
    hold=true;await open(name);await waitFor(()=>!!release);await close();
    a.actual="新配置";await open(name);await expectValue(a,a.actual);
    release();await page.waitForTimeout(100);await expectValue(a,a.actual);
    mode="save-error";await edit(a,"坏配置");await has("#extensionMessage","未保存");await close();
    mode="read-error";await open(name);await has("#extensionMessage","读取失败");
    assert(await page.locator("#extensionActions .extension-save").isDisabled());
    mode="";await click("#extensionRetry");await expectValue(a,"新配置");await close();
    console.log("PASS late response, save failure, read failure, retry, live value");
    const shown=sel=>page.waitForFunction(sel=>!document.querySelector(sel).hidden,sel);
    const enabled=sel=>page.waitForFunction(sel=>!document.querySelector(sel).disabled,sel);
    const record=()=>click("#marketRecord");
    const notice=async()=>{
      await page.waitForSelector(".wake-notice");
      await has("dialog[open] h2","用户告知");
      await has("#siteQuestionText","录音由AI进行审核和训练");
      await has("#siteQuestionText","永久封禁");
      await has("#siteQuestionText","乱报误唤");
      assert(await page.locator(".wake-notice").evaluate(el=>{
        const heading=el.closest("dialog").querySelector("h2").getBoundingClientRect();
        const buttons=[...el.querySelectorAll("button")];
        return heading.top>=0 && heading.bottom<innerHeight && el.scrollWidth<=el.clientWidth+1 &&
          buttons.length===2 && buttons.every(button=>{
            const r=button.getBoundingClientRect();
            return r.left>=0 && r.right<=innerWidth && r.top>=heading.bottom && r.bottom<=innerHeight;
          });
      }));
    };
    const agree=()=>page.getByRole("button",{name:"同意并继续",exact:true}).click();
    const decline=()=>page.getByRole("button",{name:"暂不同意",exact:true}).click();
    for(const [width,height] of [[320,520],[360,640],[1024,760],[390,844]]){
      await page.setViewportSize({width,height});
      await click("#wwMarketButton");await notice();
      if(process.env.WAKE_SCREENSHOTS){
        await page.waitForTimeout(200);
        await page.screenshot({animations:"disabled",path:"build/model-lite/notice-"+width+".png"});
      }
      await decline();await page.waitForSelector("#wwMarket",{state:"hidden"});
      assert.equal(lists+accepts+attempts,0);
    }
    await click("#wwMarketButton");await notice();account="b";await agree();
    await has("#marketStatus","账号已变化");assert.equal(accepts+lists,0);
    account="a";fault="save";await click("#marketRetry");await notice();await agree();
    await has("#marketStatus","无法保存");assert.equal(accepts+lists,0);
    await click("#marketRetry");await notice();await agree();await shown("#marketBrowse");
    await shown("#marketOpening");await has("#marketOpening","开通成功");
    await has("#marketRejectedLink","AI 驳回 6 条录音");await click("#marketRejectedLink");
    await has("#marketRejectedList","可能缺字");await click("#rejectedNext");await has("#rejectedPage","第 2 页");
    await click("#marketRejectedList button");await has("#marketRejectedList button","停止");
    await has("#marketRejectedList button","试听");await click("#rejectedBack");await shown("#marketBrowse");
    console.log("PASS rejected audio, pagination and guarded playback");
    fault="dismiss";await click("#dismissRejected");await has("#marketStatus","未能关闭提醒");
    assert(await page.locator("#marketRejectedBanner").isVisible());
    await click("#dismissRejected");await page.locator("#marketRejectedBanner").waitFor({state:"hidden"});
    assert.equal(rejectionBatch,0);
    console.log("PASS dismiss failure, retry and close without playback");
    assert.equal(accepts,1);await click("#marketClose");await page.waitForTimeout(80);
    console.log("PASS notice layouts, decline, stale account, failed save and retry");
    await click("#wwMarketButton");await shown("#marketBrowse");
    assert(!await page.locator("#marketRejectedBanner").isVisible());
    rejectionBatch=43;await click("#marketClose");await click("#wwMarketButton");await shown("#marketBrowse");
    await page.locator("#marketRejectedBanner").waitFor({state:"visible"});
    await click("#marketAdd");await page.fill("#marketInput","测试词");
    await click("#marketCreate");await has("#marketWord","测试词");
    await has("#marketGuide","试听后才能上传");
    await has("#marketGuide","非手机或者电脑");
    if(process.env.MARKET_PREVIEW)await page.screenshot({path:process.env.MARKET_PREVIEW+"/guide.png"});
    await record();await enabled("#marketCancel");await click("#marketCancel");
    await has("#marketStatus","已取消");assert.equal(count,0);
    fail="录音重复，未增加次数，请重新录制";
    await record();await has("#marketStatus","录音重复");assert.equal(count,0);
    await has("#marketProgress","0 / 5");
    fail="";
    await record();await shown("#marketReview");
    const first=takeID;
    for(const width of [320,390,768]){
      await page.setViewportSize({width,height:844});
      const a=await page.locator("#marketListen").boundingBox(), b=await page.locator("#marketSubmit").boundingBox();
      assert(a.x+a.width<=b.x+1&&Math.abs(a.y-b.y)<2&&b.x+b.width<=width);
      if(process.env.MARKET_PREVIEW)await page.screenshot({path:process.env.MARKET_PREVIEW+"/listen-"+width+".png"});
    }
    await page.setViewportSize({width:390,height:844});
    assert.equal(await page.locator(".phrase-wave i").count(),30);
    await page.locator("#marketSubmit").evaluate(b=>{b.disabled=false;b.click();b.disabled=true;});
    assert.equal(submitted,0);
    await click("#marketSubmit");assert.equal(submitted,0);
    assert(await page.locator("#marketSubmit").isDisabled());
    await click("#marketRedo");await waitFor(()=>jobs===4);await shown("#marketReview");
    assert.notEqual(takeID,first);assert.equal(count,0);
    const listen=page.locator("#marketListen");
    assert.equal(plays,0);
    denyPlay=true;
    await listen.click();await has("#marketStatus","未能暂停唤醒");
    assert(await page.locator("#marketAudio").evaluate(el=>el.paused&&el.currentTime===0));
    denyPlay=false;
    await listen.click();await has("#marketListen","暂停试听");
    await listen.click();await waitFor(()=>stops===1);
    assert(await page.locator("#marketSubmit").isDisabled());
    assert.equal(protectedSeq,0);
    await listen.click();await enabled("#marketSubmit");await waitFor(()=>stops===2);
    await listen.click();await has("#marketListen","暂停试听");await click("#marketCancel");
    await waitFor(()=>stops===3);
    assert.equal(plays,stops);
    console.log("PASS deny unguarded playback, pause, resume, end, replay, cancel");
    await has("#marketStatus","已取消");assert.equal(submitted,0);
    assert.equal(await page.locator("#marketAudio").getAttribute("src"),null);
    console.log("PASS review, discard, redo, play twice, no automatic upload");
    for(let i=1;i<=6;i++){
      await record();await record();await shown("#marketReview");
      assert.equal(submitted,i-1);assert(await page.locator("#marketSubmit").isDisabled());
      if(i===1){
        await listen.click();await has("#marketListen","暂停试听");
        await page.locator("#marketAudio").evaluate(el=>el.currentTime=.94);
        await has("#marketStatus","未能确认完整试听");
        assert(await page.locator("#marketSubmit").isDisabled());
        await waitFor(()=>protectedSeq===0);
        denyFinish=true;
        await listen.click();await has("#marketListen","暂停试听");
        await waitFor(()=>protectedSeq===0);await enabled("#marketListen");
        assert(await page.locator("#marketSubmit").isDisabled());denyFinish=false;
        console.log("PASS skipped audio and denied completion keep Submit locked");
      }
      await page.locator("#marketListen").click();await enabled("#marketSubmit");
      assert.equal(submitted,i-1);
      await click("#marketSubmit");await click("#marketSubmit");
      await enabled("#marketRecord");
      assert.equal(count,i);assert.equal(submitted,i);assert.equal(jobs,i+4);
      if(i<5){
        await has("#marketProgress",i+" / 5");
        await has("#marketStatus","公开后计入贡献");
      }else if(i===5)await has("#marketStatus","已在市场公开");
      else await has("#marketProgress","我贡献了 6 条");
      if(i===2||i===5){
        await click("#marketBack");await shown("#marketBrowse");
        await has("#modelIdentity",i===2?"0 分":"5 分");
        await click("#marketList button:last-child");await shown("#marketTrain");
      }
    }
    for(const failure of ["offline","xiaomi","lost-reply","discard"]){
      const attempts=submitted,previousJobs=jobs,previousCount=count;
      await record();await shown("#marketReview");
      await has("#marketSubmit","确认提交");
      await page.locator("#marketListen").click();await enabled("#marketSubmit");
      const originalID=takeID;
      fault=failure==="discard"?"offline":failure;
      await click("#marketSubmit");await has("#marketSubmit","重试上传");
      if(failure==="xiaomi")await has("#marketStatus","未收到小米注册核验结果。原录音暂存约 2 分钟");
      await enabled("#marketSubmit");
      assert.equal(submitted,attempts+1);
      if(failure==="discard")await click("#marketCancel");
      else {await click("#marketSubmit");await click("#marketSubmit");}
      await enabled("#marketRecord");
      assert.equal(submitted,attempts+(["offline","xiaomi"].includes(failure)?2:1));
      assert.equal(jobs,previousJobs+1);assert.equal(takeID,originalID);
      assert.equal(count,previousCount+(failure==="discard"?0:1));
      if(failure==="discard")assert(cancelled);
    }
    console.log("PASS training retry same id, no duplicate on lost reply, discard failed upload");
    fail="请确认音箱已登录小米账号且账号未切换";
    await record();await shown("#marketRetry");await has("#marketStatus","小米账号");
    assert.equal(await page.textContent("#marketWord"),"");
    assert.equal(count,9);
    await click("#marketClose");fail="";
    console.log("PASS create, cancel, duplicate, stop double submit, resume draft, publish, contribute, reject expired account");
    const hit="#owwLogList .warn-soft";
    const openReport=async()=>{await click(hit);await enabled("#owwReportConfirmSubmit");};
    await click("#owwLogButton");await page.waitForSelector(hit,{state:"attached"});
    assert.equal(await page.locator(hit).count(),3);
    assert.equal(await page.locator("#owwLogList .play").count(),4);
    await openReport();await click("#owwReportConfirmCancel");assert.equal(mark,0);
    assert.equal(accepts,1);
    account="b";
    await click(hit);await notice();
    if(process.env.WAKE_SCREENSHOTS)await page.screenshot({animations:"disabled",path:"build/model-lite/notice-report.png"});
    await click("#owwLog .dialog-close");
    await page.waitForSelector(".wake-notice",{state:"hidden"});
    if(!await page.isVisible("#owwLog"))await click("#owwLogButton");
    await has("#owwLogTitle","唤醒日志");assert.equal(attempts,0);
    await click(hit);await notice();await page.keyboard.press("Escape");
    await page.waitForSelector("#owwReportConfirmDialog",{state:"hidden"});
    await click(hit);await notice();await decline();assert.equal(attempts,0);
    await click(hit);await notice();await agree();await enabled("#owwReportConfirmSubmit");
    assert.equal(attempts,0);assert.equal(accepts,2);
    account="c";await click("#owwReportConfirmSubmit");await notice();await agree();
    await enabled("#owwReportConfirmSubmit");assert.equal(attempts,1);assert.equal(mark,0);
    await click("#owwReportConfirmCancel");account="b";
    console.log("PASS market to report, escape, refusal, explicit confirmation, switch before upload");
    fail="pair";
    await openReport();await click("#owwReportConfirmSubmit");
    await has("#owwReportConfirmStatus","ABCD 0000 1234");
    await has("#owwReportConfirmSubmit","重新检查");
    assert.equal(report,0);
    fail="";
    await click("#owwReportConfirmSubmit");await has("#owwReportConfirmStatus","小米账号已绑定");
    assert.equal(report,0);
    await click("#owwReportConfirmCancel");
    fail="该功能暂不可用。";
    await openReport();await click("#owwReportConfirmSubmit");await has("#owwReportConfirmStatus",fail);
    assert.equal(report,0);
    fail="";
    await click("#owwReportConfirmCancel");
    await openReport();await has("#owwReportConfirmSubmit","确认提交");
    fault="offline";
    await click("#owwReportConfirmSubmit");await has("#owwReportConfirmStatus","检查网络");
    await has("#owwReportConfirmSubmit","重试上传");
    assert(failedEvent);assert.equal(report,0);
    await page.evaluate(()=>{for(let i=0;i<2;i++)document.querySelector("#owwReportConfirmForm").requestSubmit()});
    await has("#owwLogStatus","贡献 +1");assert.equal(mark,2);assert.equal(report,1);
    await click("#owwLogRefresh");await enabled("#owwLogRefresh");
    assert.equal(await page.locator(hit).first().textContent(),"已上报");
    assert(await page.locator(hit).first().isDisabled());
    await click("#owwLog .dialog-close");await page.waitForTimeout(100);
    fail="这条录音已提交，不重复计算贡献";
    await click("#owwLogButton");await page.waitForSelector(hit,{state:"attached"});await openReport();
    await click("#owwReportConfirmSubmit");await has("#owwLogStatus","不重复计算贡献");
    assert.equal(report,1);assert.equal(mark,3);
    await click("#owwLog .dialog-close");
    await click("#wwMarketButton");await shown("#marketBrowse");await has("#modelIdentity","10 分");
    assert.equal(accepts,3);
    console.log("PASS report to market with same consent");
    console.log("PASS report retry same event, cancel, ban, double click, success, refresh, duplicate and contribution");
    await click("#modelIdentity");await has("#idPositive","9");await has("#idNegative","1");
    await click("#identityEdit");await page.fill("#identityInput","小冬改名");await click("#identitySave");
    await has("#identityStatus","已保存");await click("#identityBack");await has("#modelIdentity","小冬改名");
    await click("#marketClose");await page.waitForTimeout(80);await click("#wwMarketButton");
    await has("#modelIdentity","小冬改名");await has("#modelIdentity","10 分");
    console.log("PASS profile update, contribution totals and fresh reopen");
    await click("#marketClose");await page.waitForTimeout(100);
    mode="download";fault="offline";
    const initialSyncs=syncRequests.length,initialLists=lists;
    await has("#owwWords","暂未安装");
    await click("#wwMarketButton");await shown("#marketBrowse");
    assert.equal(syncRequests.length,initialSyncs+1);assert.equal(lists,initialLists+1);
    assert.equal(await page.locator("#marketList .model-update").count(),0);
    assert.deepEqual((await page.locator("#marketList .model-heading strong").allTextContents()).slice(0,3),["你好小智","你好管家","豆包豆包"]);
    console.log("PASS no update stamp or promotion for absent public and beta models");
    assert(await page.locator("#marketOpening").isHidden());
    assert(await page.locator('[aria-label="下载你好小智"]').isDisabled());
    assert(await page.locator('[aria-label="内测下载你好管家"]').isEnabled());
    await has("#marketList","我已录 9 / 10");
    exempt=true;await click("#marketRefresh");await shown("#marketBrowse");
    assert(await page.locator('[aria-label="下载你好小智"]').isEnabled());
    await shown("#marketExemption");
    await click('[aria-label="内测豆包豆包"]');await has("#marketProgress","仍需内测权限");
    assert(await page.locator("#marketTrack").isHidden());
    exempt=false;await click("#marketBack");await shown("#marketBrowse");
    assert(await page.locator('[aria-label="下载你好小智"]').isDisabled());
    await shown("#marketRequirement");
    assert.deepEqual(await page.locator("#marketList .model-stats").first().locator("dd").allTextContents(),["7","48","3","51"]);
    await has("#marketList","最后训练时间 2026-12-11 11:09");
    assert(await page.locator('[aria-label="已安装小爱同学"]').isDisabled());
    assert(await page.locator('[aria-label="征集中舒克舒克"]').isDisabled());
    await click("#marketLatest");await has("#marketList","Hey Jarvis");
    assert.equal(syncRequests.length,initialSyncs+1);
    await click('[aria-label="内测Hey Jarvis"]');await has("#marketProgress","下载需内测权限");
    await click("#marketBack");await has("#marketList","Hey Jarvis");
    await click("#marketHot");await shown("#marketBrowse");
    assert.equal(await page.locator('[aria-label="内测Hey Jarvis"]').count(),0);
    await click('[aria-label="内测豆包豆包"]');await has("#marketProgress","可继续录音");
    assert.equal(await page.locator("#marketTrack span").count(),10);
    await click("#marketBack");await shown("#marketBrowse");
    assert.equal(await page.locator('[aria-label="下载豆包豆包"]').count(),0);
    assert.equal(await page.locator('[aria-label="训练 豆包豆包"]').count(),1);
    await page.setViewportSize({width:320,height:640});
    for(const width of [320,390,560,768,1024]){
      await page.setViewportSize({width,height:850});
      assert(await page.locator("#marketList").evaluate(el=>el.scrollWidth<=el.clientWidth+1));
      await checkButtons();
      await checkStamp("beta");
      assert.equal(await page.locator("#marketList .model-beta").count(),2);
      if(process.env.MARKET_PREVIEW&&[320,390,1024].includes(width))
        await page.locator("#marketList .model-beta").first().screenshot({path:process.env.MARKET_PREVIEW+"/beta-"+width+".png"});
      if(process.env.MARKET_PREVIEW && [320,390,1024].includes(width))
        await page.screenshot({animations:"disabled",path:process.env.MARKET_PREVIEW+"/lx06-"+width+".png"});
    }
    await page.setViewportSize({width:320,height:640});
    await click('[aria-label="训练 你好小智"]');await has("#marketProgress","再录 1 条可下载");
    await has("#marketStage","下载");await has("#marketDetails","参与人数 7 人");
    assert.equal(await page.locator("#marketTrack .filled").count(),9);
    installable[0][3]=10;await click("#marketBack");await shown("#marketBrowse");
    await click('[aria-label="下载你好小智"]');await has("#siteQuestionText","下载失败");
    await click("#wwMarket .download-error .dialog-button");
    await checkFullSlots(false);
    for(const [,name] of installable){
      await click('[aria-label="'+(name==="你好管家"?"内测下载":"下载")+name+'"]');await has("#owwWords",name);
      await page.locator("#marketList .market-line").filter({hasText:name}).locator(".model-installed").waitFor();
    }
    await has("#owwWords","部署时间 暂无记录");
    assert(!(await page.locator("#owwWords").innerText()).includes("旧版"));
    assert.equal(await page.locator("#owwWords .oww-deployed:has-text('旧版')").count(),0);
    const stamp=page.locator("#owwWords .oww-deployed time").first();
    assert.equal(await stamp.textContent(),new Date((stamps.get(installable[0][4])+28800)*1000).toISOString().slice(0,16).replace("T"," "));
    const prev=await stamp.getAttribute("datetime");
    installable[0][7]=stamps.get(installable[0][4])+1;
    await click('[aria-label="训练 你好小智"]');await click("#marketBack");await shown("#marketBrowse");
    assert.equal(await page.locator('[aria-label="更新你好小智"]').count(),0);
    assert.equal(await page.getByText("重新下载",{exact:true}).count(),0);
    await click('[aria-label="内测下载你好管家"]');await has("#marketStatus","你好管家已安装");
    installable[1][5]=null;
    await click("#marketRefresh");
    await page.locator('[aria-label="下载你好管家"]').waitFor();
    const publicCard=page.locator("#marketList .market-line").filter({hasText:"你好管家"});
    assert(await publicCard.evaluate(el=>!el.matches(".model-beta")&&!el.querySelector(".beta-download,.beta")));
    console.log("PASS public 你好管家 loses beta stamp and download label on refresh");
    const picker=page.locator('[aria-label="模型版本 你好小智"]');
    assert.equal(await picker.locator("option").count(),3);
    await picker.selectOption(history[1][0]);
    await click('[aria-label="下载你好小智"]');
    await page.waitForFunction(prev=>document.querySelector("#owwWords time").dateTime!==prev,prev);
    assert.deepEqual(downloads.at(-1),{word:"nihao_xiaozhi",version:history[1][0]});
    await page.locator("#marketList .model-update").waitFor();
    for(const width of [320,375,390,430,1024]){
      await page.setViewportSize({width,height:850});await checkStamp();
      await checkStamp("beta");
      if(process.env.MARKET_PREVIEW&&width===390){
        await page.locator("#marketList").evaluate(el=>el.scrollTop=0);
        await page.locator("#marketList").screenshot({path:process.env.MARKET_PREVIEW+"/both.png"});
      }
      if(process.env.MARKET_PREVIEW)await page.locator("#marketList .market-line").first().screenshot({path:process.env.MARKET_PREVIEW+"/update-"+width+".png"});
    }
    await page.setViewportSize({width:320,height:640});
    await checkStamp();
    assert(await page.locator("#marketList .model-update").evaluate(el=>{
      const geometry=()=>[el,...el.querySelectorAll("*")].map(e=>[e.offsetWidth,e.offsetHeight,e.offsetLeft,e.offsetTop]).join();
      const before=geometry();
      el.classList.remove("model-update");
      const same=geometry()===before;el.classList.add("model-update");
      return same&&el.querySelector(".market-rank").textContent==="01";
    }));
    assert(!(await page.locator("#owwWords").innerText()).includes("有新版本"));
    assert.equal(await picker.inputValue(),"");
    await click('[aria-label="下载你好小智"]');
    await page.waitForFunction(()=>!document.querySelector('[aria-label="下载你好小智"]').disabled);
    assert.deepEqual(downloads.at(-1),{word:"nihao_xiaozhi"});
    assert.equal(await page.locator("#marketList .model-update").count(),0);
    assert.equal(await page.locator("#marketList .market-line").first().evaluate(el=>getComputedStyle(el).backgroundImage),"none");
    const afterInstall=syncRequests.length;
    await click("#marketRefresh");await shown("#marketBrowse");
    assert.equal(syncRequests.length,afterInstall+1);
    await click("#marketRefresh");await shown("#marketBrowse");
    assert.equal(syncRequests.length,afterInstall+1);
    console.log("PASS sync once per open, no extra inventory on sort/refresh, resync after install");
    await click("#marketClose");
    for(const [,name] of installable){
      await click('[aria-label="配置'+name+'"]');await has("#owwConfigTitle",name);
      await shown("#owwThreshold");
      const checkCompact=async()=>assert(await page.locator("#owwConfig").evaluate(dialog=>{
        const body=dialog.querySelector(".window-body"),rect=dialog.getBoundingClientRect();
        const bottom=rect.bottom-dialog.querySelector("audio").getBoundingClientRect().bottom;
        return bottom>=10 && bottom<=22 && body.scrollWidth<=body.clientWidth+1 &&
          body.scrollHeight<=body.clientHeight+1 && Math.abs(rect.top+rect.bottom-innerHeight)<2;
      }));
      await checkCompact();
      assert.deepEqual((await page.locator("#owwTarget option").allTextContents()).slice(0,2),["模型预热","禁止唤醒"]);
      await page.selectOption("#owwTarget","warmup");await enabled("#owwTarget");
      await has("#owwWords","预热中 · 监控房间误唤醒");await has("#owwWarmInfo","自动上传");await checkCompact();
      assert.equal(await page.inputValue("#owwThreshold"),"0.40");
      assert(await page.isDisabled("#owwThresholdSlider") && await page.isDisabled("#owwDefault"));
      if(process.env.MARKET_PREVIEW && name==="你好小智")await page.screenshot({path:process.env.MARKET_PREVIEW+"/warm-local.png"});
      await click("#owwConfig .dialog-close");
      await click('[aria-label="配置'+name+'"]');
      await page.selectOption("#owwTarget","disabled");await enabled("#owwThreshold");
      await page.waitForFunction(()=>document.querySelector("#owwThreshold").value==="0.60",null,{timeout:3500}).catch(async e=>{
        console.error({name,targets:[...routes],feedback:await page.innerText("#owwConfigFeedback"),errors});throw e;
      });
      assert.equal(await page.inputValue("#owwThreshold"),"0.60");
      await click("#owwConfig .dialog-close");
      assert(!/阈值|0[.]60/.test(await page.locator("#owwWords").innerText()));
      assert.equal(await page.locator("#wwOfficialRow button:has-text('卸载')").count(),0);
      const remove = '[aria-label="卸载'+name+'"]';
      for(const width of [320,390,1024]){
        await page.setViewportSize({width,height:844});
        assert(await page.locator("#owwWords").evaluate(el=>el.scrollWidth<=el.clientWidth+1));
        if(process.env.MARKET_PREVIEW&&name==="你好小智")
          await page.locator("#owwWords").screenshot({animations:"disabled",path:process.env.MARKET_PREVIEW+"/deployed-"+width+".png"});
        const cfg=await page.locator('[aria-label="配置'+name+'"]').boundingBox();
        const del=await page.locator(remove).boundingBox();
        assert(del.x>=cfg.x+cfg.width && del.x+del.width<=width && Math.abs(cfg.y-del.y)<2);
      }
      page.once("dialog",d=>d.dismiss());await click(remove);
      await page.waitForTimeout(60);await has("#owwWords",name);
      fault="remove";
      page.once("dialog",d=>d.accept());await click(remove);
      await has("#owwRemoveFeedback","卸载失败");await enabled(remove);
      page.once("dialog",d=>d.accept());await click(remove);
      await page.waitForFunction(name=>!document.querySelector("#owwWords").textContent.includes(name),name);
    }
    await has("#owwWords","暂未安装");assert.equal(installed.size,0);
    console.log("PASS empty, offline retry, dynamic and legacy installs, configuration and uninstall");
    assert.deepEqual(errors,[]);
  }catch(e){
    console.error(await page.evaluate(()=>["extensionMessage","extensionStatus","marketStatus","owwLogStatus"].map(id=>document.getElementById(id)?.textContent)));
    throw e;
  }finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close()});
