require('dotenv').config({quiet:true});
const {createClient}=require('redis'),assert=require('assert/strict');
const api=process.env.BATTERY_TYPE_TEST_API_URL||'http://127.0.0.1:53000/api';
(async()=>{
 const redis=createClient({url:process.env.REDIS_URL});await redis.connect();
 const owned=[];
 async function guest(){
  const response=await fetch(api+'/battery_type?limit=24');assert.equal(response.status,200);
  const cookie=response.headers.get('set-cookie')?.split(';')[0];assert(cookie,'Initial catalogue request must create a guest session');
  const signed=decodeURIComponent(cookie.slice(cookie.indexOf('=')+1));
  const sid=signed.slice(2,signed.lastIndexOf('.'));assert(signed.startsWith('s:')&&sid);
  const key='battery_type:feed:'+sid;owned.push(key,'sess:'+sid);
  const state=JSON.parse(await redis.get(key));
  assert.equal(state.ids.length,100);assert.equal(new Set(state.ids).size,100);assert.equal(state.cursor,0);
  return {cookie,key,state};
 }
 try {
  const first=await guest(),second=await guest();assert.notEqual(first.key,second.key);
  first.state.cursor=5;await redis.set(first.key,JSON.stringify(first.state),{EX:60});
  const response=await fetch(api+'/battery_type?page=2&limit=24',{headers:{Cookie:first.cookie}});assert.equal(response.status,200);
  const after=JSON.parse(await redis.get(first.key));assert.equal(after.cursor,5);assert.deepEqual(after.ids,first.state.ids);
  const item=await (await fetch(api+'/battery_type/feed',{headers:{Cookie:first.cookie}})).json();
  assert.equal(item.feedPosition,6);assert.equal(item.id,first.state.ids[5]);
  console.log(JSON.stringify({date:new Date().toISOString(),api,checks:['Initial catalogue GET creates guest cookie and Redis batch','100 unique ids before opening feed','Two guests have distinct sessions','Page change preserves existing batch and cursor','First feed read returns the preserved position'],batchSize:100,cursorBeforeRefresh:5,cursorAfterRefresh:after.cursor,firstFeedPosition:item.feedPosition}));
 } finally {for(const key of owned)await redis.del(key);await redis.quit();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
