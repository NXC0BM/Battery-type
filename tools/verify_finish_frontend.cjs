const {chromium}=require('C:/Users/MAT/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),https=require('https'),assert=require('assert/strict');
const origin='https://localhost:5401';
(async()=>{
 const cert=fs.readFileSync('C:/Web/Battery-type-frontend/.cert/battery_type-cert.pem');
 const tls=await new Promise((resolve,reject)=>https.get(origin+'/api/battery_type?limit=1',{ca:cert},r=>{let b='';r.on('data',c=>b+=c);r.on('end',()=>resolve({status:r.statusCode,protocol:r.socket.getProtocol(),body:JSON.parse(b)}));}).on('error',reject));
 assert.equal(tls.status,200);assert(tls.protocol.startsWith('TLS'));assert.equal(tls.body.items.length,1);
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
 try{
 const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1280,height:1000}}),page=await context.newPage();
 await page.goto(origin+'/#/battery_type');await page.getByText(/Страница 1 из/).waitFor();
 const app=await page.evaluate(async()=>{
  const {getBatteryTypePage,getFeedItem}=await import('/src/modules/batteryApi.ts');
  const result=await getBatteryTypePage(0,1,24,true);
  return {count:result.items.length,media:result.items.filter(i=>i.imageUrl).map(i=>i.imageUrl),first:result.items[0].id};
 });assert.equal(app.count,24);assert(app.media.every(url=>url.startsWith('/battery_type_media/')));
 // Read an existing MinIO object through the second HTTPS proxy route.
 const media=await page.request.get(origin+app.media[0]);
 assert.equal(media.status(),200);assert((await media.body()).length>100);
 await page.screenshot({path:'submission/evidence/lab8/https-catalog.png',fullPage:true});
 const fallbacks=await page.evaluate(async()=>{
  const mod=await import('/src/modules/batteryApi.ts');
  mod.api.defaults.baseURL='/unreachable-api';mod.generated.instance.defaults.baseURL='/unreachable-api';
  return null;
 });
 // Fail actual HTTP reads; there is no replacement Worker or API module.
 await page.route('**/unreachable-api/**',r=>r.abort('connectionrefused'));
 const checks=await page.evaluate(async()=>{
  const m=await import('/src/modules/batteryApi.ts');
  const guest=await m.getBatteryTypePage(3000,1,24,true);
  let userFailed=false;try{await m.getBatteryTypePage(0,1,24,false);}catch{userFailed=true;}
  const item=await m.getFeedItem(undefined,false,true);
  return {guestSource:guest.source,filtered:guest.items.every(i=>i.capacityMah>=3000),readOnly:guest.items.every(i=>i.isMine===0&&i.offlineMock),userFailed,feedFallback:!!item?.offlineMock};
 });assert.deepEqual(checks,{guestSource:'mock',filtered:true,readOnly:true,userFailed:true,feedFallback:true});
 await context.close();
 // Exercise the real Redux thunk and visible guest warning in a separate fresh page.
 const offline=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1280,height:1000}});
 await offline.route('**/api/battery_type?*',r=>r.abort('connectionrefused'));
 const p=await offline.newPage();await p.goto(origin+'/#/battery_type');
 await p.getByText('Сервер недоступен. Показаны демонстрационные данные только для просмотра.',{exact:true}).waitFor();
 assert.equal(await p.getByLabel('Изображение аккумулятора',{exact:true}).isDisabled(),true);
 await p.screenshot({path:'submission/evidence/lab8/guest-fallback.png',fullPage:true});
 fs.writeFileSync('submission/evidence/lab8/frontend-finish.json',JSON.stringify({date:new Date().toISOString(),tls:tls.protocol,certificateVerifiedAgainstLocalCert:true,httpsCatalog:true,minioProxy:true,...checks,visibleGuestWarning:true},null,2));
 console.log('PASS HTTPS + verified local certificate + MinIO proxy + guest-only fallback');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
