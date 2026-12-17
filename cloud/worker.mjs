const domains={OZON:['ozon.ru'],WB:['wildberries.ru'],YANDEX:['market.yandex.ru'],DETMIR:['detmir.ru'],GLOBUS:['globus.ru','s-globus.ru'],MAGNIT:['magnit.ru'],FIXPRICE:['fix-price.com','fix-price.ru'],GALAMART:['galamart.ru'],MAGNIT_COSMETIC:['magnit.ru'],MAXI:['maxi-retail.ru'],ZDRAVCITY:['zdravcity.ru'],APTEKA:['apteka.ru'],PYATEROCHKA:['5ka.ru']};
const DAY=86400000, MAX=30, DAILY=16000;
const encoder=new TextEncoder();
const hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(s))),x=>x.toString(16).padStart(2,'0')).join('');
const random=()=>Array.from(crypto.getRandomValues(new Uint8Array(32)),x=>x.toString(16).padStart(2,'0')).join('');
function cleanURL(s,allowed){
 try{const u=new URL(s);if(u.protocol!=='https:'||u.username||u.password||u.port||!allowed.some(d=>u.hostname===d||u.hostname.endsWith('.'+d)))return null;u.search='';u.hash='';return u.href.slice(0,1000)}catch{return null}
}
function normalize(p,now){
 if(!p||typeof p!=='object'||!Object.hasOwn(domains,p.market)||typeof p.title!=='string'||!p.title.trim()||!Number.isFinite(p.price)||p.price<=0||p.price>1e7||!Number.isSafeInteger(p.checked)||p.checked<now-2*DAY||p.checked>now+60000)return null;
 const url=cleanURL(p.url,domains[p.market]);if(!url)return null;
 const kind=typeof p.priceKind==='string'?p.priceKind.slice(0,40):'',city=typeof p.priceCity==='string'?p.priceCity.slice(0,80):'';
 const before=Number.isFinite(p.before)&&p.before>p.price&&p.before<=1e7?p.before:0;
 const discount=before?Math.min(99,Math.round(100*(1-p.price/before))):0;
 return {market:p.market,title:p.title.trim().slice(0,250),url,photo:'',price:p.price,before,discount,priceKind:kind,priceCity:city,checked:Math.min(p.checked,now)};
}
const response=(body,status=200,cache='no-store')=>new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json; charset=utf-8','Access-Control-Allow-Origin':'*','Cache-Control':cache,'X-Content-Type-Options':'nosniff'}});
async function body(req){
 if(!req.body)throw Error('empty');
 const reader=req.body.getReader(), chunks=[];let size=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>65536){await reader.cancel();throw Error('too large')}chunks.push(value)}}finally{reader.releaseLock()}
 const bytes=new Uint8Array(size);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.length}
 return JSON.parse(new TextDecoder().decode(bytes));
}
const bearer=req=>{const x=req.headers.get('Authorization')||'';return x.startsWith('Bearer ')?x.slice(7):''};
async function admin(req,env){const k=bearer(req);return !!env.ADMIN_SECRET&&k.length>=32&&k.length<=256&&(await hash(k))===(await hash(env.ADMIN_SECRET))}
async function device(req,env){const k=bearer(req);if(!/^[a-f0-9]{64}$/.test(k))return null;const h=await hash(k);const d=await env.DB.prepare('SELECT hash FROM devices WHERE hash=? AND revoked=0').bind(h).first();return d?h:null}
// Cache only validated public reads; never include authorization or device data.
async function publicRead(req,ctx,params,load){
 const u=new URL(req.url);
 u.search='';
 for(const [key,value] of params)if(value!=='')u.searchParams.set(key,String(value));
 const key=new Request(u.href,{method:'GET'});
 const cache=globalThis.caches?.default;
 if(cache){try{const hit=await cache.match(key);if(hit)return hit}catch{}}
 const result=await load();
 if(cache&&ctx&&result.ok){
  const copy=result.clone();
  ctx.waitUntil(cache.put(key,copy).catch(()=>{}));
 }
 return result;
}
async function route(req,env,ctx){
 const u=new URL(req.url),now=Date.now(),db=env.DB;
 if(req.method==='OPTIONS')return new Response(null,{status:204,headers:{'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET,POST,OPTIONS','Access-Control-Allow-Headers':'Content-Type,Authorization'}});
 if(req.method==='GET'&&u.pathname==='/health')return response({ok:true,version:2,autoEnroll:env.AUTO_ENROLL!=='off'&&typeof env.ADMIN_SECRET==='string'&&env.ADMIN_SECRET.length>=32});
 if(req.method==='POST'&&u.pathname==='/admin/invite'){
  if(!await admin(req,env))return response({error:'unauthorized'},401);
  const code=random();await db.prepare('INSERT INTO invites(hash,expires) VALUES(?,?)').bind(await hash(code),now+DAY).run();return response({code,expires:now+DAY});
 }
 if(req.method==='POST'&&u.pathname==='/admin/revoke'){
  if(!await admin(req,env))return response({error:'unauthorized'},401);
  const x=await body(req);if(!/^[a-f0-9]{64}$/.test(x.deviceId||''))return response({error:'invalid id'},400);
  await db.prepare('UPDATE devices SET revoked=1 WHERE hash=?').bind(x.deviceId).run();return response({ok:true});
 }
 // Public enrollment is deliberately limited; a token only authorizes submissions, not administration.
 if(req.method==='POST'&&u.pathname==='/enroll/auto'){
  if(env.AUTO_ENROLL==='off'||typeof env.ADMIN_SECRET!=='string'||env.ADMIN_SECRET.length<32)return response({error:'registration disabled'},503);
  const x=await body(req);
  if(x.consent!==true||x.version!==1)return response({error:'consent required'},400);
  const ip=req.headers.get('CF-Connecting-IP');
  if(!ip||ip.length>100)return response({error:'network unavailable'},403);
  const day=new Date(now).toISOString().slice(0,10);
  const scoped=await hash(env.ADMIN_SECRET+'|enroll|'+day+'|'+ip);
  const take=async(key,max)=>db.prepare('INSERT INTO quota(day,used) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET used=used+1 WHERE used<? RETURNING used').bind(key,max).first();
  // Daily pseudonym rather than a stored IP; prevent one address exhausting the global limit.
  if(!await take('auto-ip:'+day+':'+scoped,3))return response({error:'network registration limit'},429);
  if(!await take('auto-total:'+day,30))return response({error:'daily registration limit'},429);
  const token=random(),id=await hash(token);
  await db.prepare('INSERT INTO devices(hash,created) VALUES(?,?)').bind(id,now).run();
  // The quota table uses separate namespaces from the daily product submission budget.
  return response({token,deviceId:id});
 }
 if(req.method==='POST'&&u.pathname==='/enroll'){
  const x=await body(req);if(!/^[a-f0-9]{64}$/.test(x.code||''))return response({error:'invalid code'},400);
  const h=await hash(x.code), token=random(),id=await hash(token);
  const used=await db.prepare('DELETE FROM invites WHERE hash=? AND expires>? RETURNING hash').bind(h,now).first();
  if(!used)return response({error:'invalid or used invite'},403);
  await db.prepare('INSERT INTO devices(hash,created) VALUES(?,?)').bind(id,now).run();return response({token,deviceId:id});
 }
 if(req.method==='POST'&&u.pathname==='/submit'){
  const id=await device(req,env);if(!id)return response({error:'unauthorized'},401);
  const x=await body(req);if(!Array.isArray(x.items)||x.items.length<1||x.items.length>MAX)return response({error:'batch size 1-30'},400);
  const unique=new Map();
  for(const p of x.items){const n=normalize(p,now);if(!n)continue;const key=[n.market,n.url,n.priceKind,n.priceCity].join('|');const old=unique.get(key);if(!old||old.checked<=n.checked)unique.set(key,n)}
  if(!unique.size)return response({error:'no valid items'},400);
  const permitted=await db.prepare('UPDATE devices SET last_write=? WHERE hash=? AND revoked=0 AND last_write<=? RETURNING hash').bind(now,id,now-300000).first();
  if(!permitted)return response({error:'one batch per five minutes'},429);
  const day=new Date(now).toISOString().slice(0,10),n=unique.size;
  const quota=await db.prepare('INSERT INTO quota(day,used) VALUES(?,?) ON CONFLICT(day) DO UPDATE SET used=used+excluded.used WHERE used+excluded.used<=? RETURNING used').bind(day,n,DAILY).first();
  if(!quota)return response({error:'daily budget exhausted'},429);
  const writes=[];
  for(const [key,p] of unique){
   const productId=await hash(key);
   const payload=JSON.stringify({...p,key});
   writes.push(db.prepare('INSERT INTO products(id,market,payload,checked,first_seen) VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,checked=excluded.checked WHERE excluded.checked>products.checked').bind(productId,p.market,payload,p.checked,p.checked));
   writes.push(db.prepare('INSERT OR IGNORE INTO prices(id,checked,price) SELECT ?,?,? WHERE NOT EXISTS (SELECT 1 FROM prices WHERE id=? AND checked>=? AND price=?)').bind(productId,p.checked,p.price,productId,p.checked-3600000,p.price));
  }
  await db.batch(writes);return response({accepted:n});
 }
 if(req.method==='GET'&&u.pathname==='/catalog'){
  const market=u.searchParams.get('market')||'';
  if(market&&!Object.hasOwn(domains,market))return response({error:'market'},400);
  const limit=Math.min(100,Math.max(1,parseInt(u.searchParams.get('limit')||'50',10)||50));
  const cursor=u.searchParams.get('cursor')||'';let t=now+1,id='~';
  if(cursor){const parts=cursor.split(':');t=Number(parts[0]);id=parts[1];if(parts.length!==2||!Number.isSafeInteger(t)||!(/^[a-f0-9]{64}$/.test(id)))return response({error:'cursor'},400)}
  const args=market?[market,now-7*DAY,t,id,limit]:[now-7*DAY,t,id,limit];
  return publicRead(req,ctx,[['market',market],['limit',limit],['cursor',cursor?t+':'+id:'']],async()=>{
  const rows=(await db.prepare('SELECT id,payload,checked,first_seen FROM products WHERE '+(market?'market=? AND ':'')+'checked>=? AND (checked,id)<(?,?) ORDER BY checked DESC,id DESC LIMIT ?').bind(...args).all()).results;
  const last=rows.at(-1);return response({items:rows.map(r=>({...JSON.parse(r.payload),published:r.first_seen,id:r.id})),next:rows.length===limit?last.checked+':'+last.id:null},200,'public, max-age=60');
  });
 }
 if(req.method==='GET'&&u.pathname==='/history'){
  const id=u.searchParams.get('id')||'';if(!/^[a-f0-9]{64}$/.test(id))return response({error:'id'},400);
  return publicRead(req,ctx,[['id',id]],async()=>{
  const rows=(await db.prepare('SELECT checked,price FROM prices WHERE id=? AND checked>=? ORDER BY checked DESC LIMIT 90').bind(id,now-90*DAY).all()).results;return response({history:rows.reverse().map(p=>[p.checked,p.price])},200,'public, max-age=60');
  });
 }
 return response({error:'not found'},404);
}
export {normalize};
export default {async fetch(req,env,ctx){try{return await route(req,env,ctx)}catch(e){if(e instanceof SyntaxError||e.message==='too large'||e.message==='empty')return response({error:'bad request'},400);return response({error:'service unavailable'},503)}}};
