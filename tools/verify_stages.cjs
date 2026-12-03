const {chromium}=require('C:/Users/MAT/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),assert=require('assert/strict');
(async()=>{
 const next=await fetch('http://127.0.0.1:5410/api/battery_type/feed?next=true');assert.equal(next.status,200);assert(!('rotationJob' in await next.json()));
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
 const result=[];
 try{for(const stage of [6,7]){
  const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1280,height:1000}}),page=await context.newPage();
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(`${stage===6?'http':'https'}://localhost:541${stage}/#/battery_type`);
  await page.getByText(/Страница 1 из/).waitFor();
  assert.equal(await page.locator('.clipSearch').count(),0);
  const desktop=await page.locator('.appShell').evaluate(el=>el.getBoundingClientRect().width);
  await page.getByRole('button',{name:'Лента',exact:true}).click();await page.locator('video').waitFor();
  assert.equal(await page.locator('.batteryTypeModel').count(),0);
  await page.getByRole('button',{name:'Вход',exact:true}).click();await page.getByLabel('Логин',{exact:true}).waitFor();
  await page.setViewportSize({width:390,height:844});
  const width=await page.locator('.appShell').evaluate(el=>el.getBoundingClientRect().width);
  if(stage===6){assert.equal(desktop,420);assert.equal(width,420);}else{assert(desktop>420);assert(width<=390);}
  assert.equal(errors.length,0,errors.join('\n'));
  await page.screenshot({path:`submission/evidence/lab8/lab${stage}-snapshot.png`,fullPage:true});
  assert.equal(fs.existsSync(`C:/Web/stages/frontend-lab${stage}/dist/manifest.webmanifest`),stage===7);
  result.push({stage,video:true,clip:false,model3d:false,desktopWidth:desktop,mobileWidth:width,pwa:stage===7,errors});
  await context.close();
 }}finally{await browser.close();}
 fs.writeFileSync('submission/evidence/lab8/stage-branches.json',JSON.stringify({date:new Date().toISOString(),reconstructedSnapshots:true,backendAsyncDisabled:true,stages:result},null,2));
 console.log('PASS LR6/LR7 build and UI snapshots, no async/CLIP/3D extra');
})().catch(e=>{console.error(e.message);process.exitCode=1;});
