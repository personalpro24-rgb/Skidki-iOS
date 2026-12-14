from pathlib import Path
p=Path("app/site/app.js")
s=p.read_text()
old="async function refresh(){"
assert s.count(old)==1
s=s.replace(old,"// Merge only public product records, retaining the newest observed price.\nconst androidDomains={OZON:'ozon.ru',WB:'wildberries.ru',YANDEX:'market.yandex.ru',DETMIR:'detmir.ru',GLOBUS:'s-globus.ru',PYATEROCHKA:'5ka.ru',MAGNIT:'magnit.ru',FIXPRICE:'fix-price.com',GALAMART:'galamart.ru',MAGNIT_COSMETIC:'magnit.ru',MAXI:'maxi-retail.ru',ZDRAVCITY:'zdravcity.ru',APTEKA:'apteka.ru',BRISTOL:'bristol.ru',KB:'krasnoeibeloe.ru'};\nfunction mergeAndroidCatalog(base, feed, now=Date.now()){\n const day=86400000, map=new Map(base.items.map(p=>[p.key,p])), sources={...base.sources}, counts={};\n if(!feed||!Array.isArray(feed.items))return base;\n for(const p of feed.items){\n  if(!p||typeof p!=='object'||!Object.hasOwn(androidDomains,p.market)||typeof p.title!=='string'||!p.title.trim()||typeof p.price!=='number'||!Number.isFinite(p.price)||p.price<=0||p.price>=1e9)continue;\n  if(!Number.isFinite(p.checked)||p.checked>now+300000||p.checked<now-7*day)continue;\n  let u;try{u=new URL(p.url);const d=androidDomains[p.market];if(u.protocol!=='https:'||u.username||u.password||u.port||(u.hostname!==d&&!u.hostname.endsWith('.'+d)))continue;u.search='';u.hash=''}catch{continue}\n  const kind=typeof p.priceKind==='string'?p.priceKind.slice(0,40):'',city=typeof p.priceCity==='string'?p.priceCity.slice(0,80):'', key=[p.market,u.href,kind,city].join('|');\n  const old=map.get(key), before=Number.isFinite(p.before)&&p.before>p.price?p.before:0;\n  const discount=before?Math.round(100*(1-p.price/before)):Number.isInteger(p.discount)&&p.discount>=0&&p.discount<=99?p.discount:0;\n  if(discount>99||(['WB','DETMIR'].includes(p.market)&&discount<30))continue;\n  const history=new Map();for(const a of [...(Array.isArray(old?.history)?old.history:[]),...(Array.isArray(p.history)?p.history:[]),[p.checked,p.price]])if(Array.isArray(a)&&Number.isFinite(a[0])&&a[0]>=now-90*day&&a[0]<=now+300000&&Number.isFinite(a[1])&&a[1]>0&&a[1]<1e9)history.set(a[0],a[1]);\n  const observed={key,market:p.market,title:p.title.trim().slice(0,300),url:u.href,photo:safeURL(p.photo),price:p.price,before,discount,priceKind:kind,priceCity:city,published:Number.isFinite(p.published)&&p.published>0&&p.published<=p.checked?p.published:p.checked,checked:p.checked};\n  map.set(key,{...(!old||p.checked>=old.checked?observed:old),history:[...history.entries()].sort((a,b)=>a[0]-b[0]).slice(-90)});\n  counts[p.market]=(counts[p.market]||0)+1;\n }\n for(const [market,n] of Object.entries(counts))sources[market]={...sources[market],ok:true,count:[...map.values()].filter(p=>p.market===market).length,android:n,reason:''};\n const updated=Math.max(base.updated||0,...[...map.values()].map(p=>p.checked||0));\n return {...base,items:[...map.values()],sources,updated:updated||null};\n}\nasync function loadAndroidCatalog(){\n try{\n  const url='https://raw.githubusercontent.com/personalpro24-rgb/Skidki-iOS/main/android-catalog.json';\n  const r=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(8000)});\n  if(!r.ok)return null;\n  const n=await r.json();if(!Array.isArray(n.items)||n.items.length>10000)return null;\n  save('skidki.android.catalog.v1',n);return n;\n }catch{return safeParse('skidki.android.catalog.v1',null)}\n}\n"+old)
old="data=n;for(const p of n.items)"
assert s.count(old)==1
s=s.replace(old,"data=mergeAndroidCatalog(n,await loadAndroidCatalog());for(const p of data.items)")
s=s.replace("Скидки · iOS 1.1","Скидки · iOS 1.2")
p.write_text(s)


# Fetch independently from the hosted catalog; avoid raw GitHub cache, retain previous data on network failure.
a=s.index("async function loadAndroidCatalog(){")
b=s.index("async function refresh(){",a)
s=s[:a]+"""let androidSyncState='';let androidFeed=safeParse('skidki.android.catalog.v1',null);let baseCatalog=safeParse('skidki.base.catalog.v1',null)||{items:[],sources:{},updated:null};
async function loadAndroidCatalog(){
 try{
  const c=new AbortController(),timer=setTimeout(()=>c.abort(),15000);
  let r;try{r=await fetch('https://raw.githubusercontent.com/personalpro24-rgb/Skidki-iOS/main/android-catalog.json?t='+Date.now(),{cache:'no-store',signal:c.signal})}finally{clearTimeout(timer)}
  if(!r.ok)throw Error('HTTP '+r.status);
  const n=await r.json();if(!Array.isArray(n.items)||n.items.length>10000)throw Error('Invalid catalog');
  androidFeed=n;save('skidki.android.catalog.v1',n);androidSyncState='';return n;
 }catch{androidSyncState='Нет связи с Android-каталогом';return androidFeed}
}
"""+s[b:]
a=s.index("async function refresh(){")
b=s.index("function setTab(",a)
s=s[:a]+"""async function refresh(manual=false){
 if(loading)return;loading=true;error='';if(!data.items.length||manual===true)render();
 try{
  const base=async()=>{try{const r=await fetch('./data/catalog.json',{cache:'no-store'});if(!r.ok)throw Error();const n=await r.json();if(!Array.isArray(n.items))throw Error();baseCatalog=n;save('skidki.base.catalog.v1',n)}catch{error='Нет связи с основным каталогом.'}};
  await Promise.all([base(),loadAndroidCatalog()]);
  data=mergeAndroidCatalog(baseCatalog,androidFeed);
  for(const p of data.items)if(favorites[p.key])favorites[p.key]=p;
  save('skidki.favorites.v1',favorites);
 }finally{loading=false;render()}
}
"""+s[b:]
old="(data.updated?'Каталог: '+date(data.updated)+' · ':'')+items.length+' товаров'"
new="(items.length?'Цены проверены: '+date(Math.max(...items.map(p=>p.checked||0)))+' · ':'')+items.length+' товаров'+(androidSyncState?' · '+androidSyncState:'')"
assert s.count(old)==1
s=s.replace(old,new)
s=s.replace("$('refresh').onclick=refresh","$('refresh').onclick=()=>refresh(true)")
s=s.replace("if(!document.hidden)refresh()},300000)","if(!document.hidden)refresh()},60000)")
s=s.replace("Скидки · iOS 1.2","Скидки · iOS 1.3")
p.write_text(s)


# Optional shared cloud feed; keep original Android snapshot and Pages catalog.
s=s.replace("async function refresh(manual=false){","\nlet cloudFeed=safeParse('skidki.cloud.catalog.v1',null),cloudState='';\nasync function loadCloudCatalog(){\n const now=Date.now(), controller=new AbortController(),timer=setTimeout(()=>controller.abort(),12000);\n try{\n  const fresh=new Map();let cursor='';\n  // Bound requests and cache the recent union across refreshes.\n  for(let page=0;page<5;page++){\n   const url=new URL('https://skidki-catalog.personalpro24.workers.dev/catalog');\n   url.searchParams.set('limit','100');if(cursor)url.searchParams.set('cursor',cursor);\n   const r=await fetch(url.href,{signal:controller.signal});\n   if(!r.ok)throw Error('HTTP '+r.status);\n   const v=await r.json();if(!Array.isArray(v.items)||v.items.length>100)throw Error('Invalid cloud catalog');\n   for(const p of v.items){if(p&&typeof p.key==='string'&&Number.isFinite(p.checked))fresh.set(p.key,p)}\n   if(!v.next)break;cursor=v.next;\n  }\n  const combined=new Map((cloudFeed?.items||[]).filter(p=>p.checked>now-7*86400000).map(p=>[p.key,p]));\n  for(const [key,p] of fresh){const old=combined.get(key);if(!old||p.checked>=old.checked){\n    const history=Array.isArray(old?.history)?old.history.slice(-89):[];\n    if(!history.length||history[history.length-1][1]!==p.price)history.push([p.checked,p.price]);\n    combined.set(key,{...p,history});\n  }}\n  cloudFeed={items:[...combined.values()].sort((a,b)=>b.checked-a.checked).slice(0,5000)};\n  save('skidki.cloud.catalog.v1',cloudFeed);cloudState='';\n }catch{cloudState='Облачная база временно недоступна'}finally{clearTimeout(timer)}\n}\n"+"async function refresh(manual=false){")
old="await Promise.all([base(),loadAndroidCatalog()]);"
assert s.count(old)==1
s=s.replace(old,"await Promise.all([base(),loadAndroidCatalog(),loadCloudCatalog()]);")
old="data=mergeAndroidCatalog(baseCatalog,androidFeed);"
assert s.count(old)==1
s=s.replace(old,"data=mergeAndroidCatalog(mergeAndroidCatalog(baseCatalog,androidFeed),cloudFeed);")
s=s.replace("photo:safeURL(p.photo),price:p.price","photo:safeURL(p.photo)||old?.photo||'',price:p.price")
s=s.replace("+(androidSyncState?' · '+androidSyncState:'')","+(cloudState?' · '+cloudState:androidSyncState?' · '+androidSyncState:'')")
s=s.replace("Скидки · iOS 1.3","Скидки · iOS 1.4")
p.write_text(s)


# iOS can read the mirrored Cloudflare catalog even if workers.dev is unreachable.
s=s.replace("async function loadCloudCatalog(){","async function loadDirectCloudCatalog(){")
old="async function refresh(manual=false){"
assert s.count(old)==1
s=s.replace(old,"""async function loadCloudCatalog(){
 const c=new AbortController(),timer=setTimeout(()=>c.abort(),8000);
 try{
  const r=await fetch('https://raw.githubusercontent.com/personalpro24-rgb/Skidki-iOS/main/cloud-catalog.json?t='+Date.now(),{cache:'no-store',signal:c.signal});
  if(!r.ok)throw Error('HTTP '+r.status);
  const n=await r.json();if(!Array.isArray(n.items)||n.items.length>5000)throw Error('Invalid mirror');
  const combined=new Map((cloudFeed?.items||[]).filter(p=>p.checked>Date.now()-7*86400000).map(p=>[p.key,p]));
  for(const p of n.items){
   if(!p||typeof p.key!=='string'||!Number.isFinite(p.checked))continue;
   const old=combined.get(p.key);if(!old||p.checked>=old.checked){
    const history=Array.isArray(old?.history)?old.history.slice(-89):[];
    if(!history.length||history[history.length-1][1]!==p.price)history.push([p.checked,p.price]);
    combined.set(p.key,{...p,history});
   }
  }
  cloudFeed={items:[...combined.values()].sort((a,b)=>b.checked-a.checked).slice(0,5000)};
  save('skidki.cloud.catalog.v1',cloudFeed);cloudState='';
 }catch{await loadDirectCloudCatalog()}finally{clearTimeout(timer)}
}
"""+old)
s=s.replace("Скидки · iOS 1.4","Скидки · iOS 1.5")
p.write_text(s)


# Accumulate partial Android uploads instead of replacing all previous observations.
s=p.read_text()
a=s.index("async function loadAndroidCatalog(){")
b=s.index("\nlet cloudFeed=",a)
s=s[:a]+"""function combineAndroidFeeds(...feeds){
 const cutoff=Date.now()-7*86400000, map=new Map();
 for(const feed of feeds)for(const p of (Array.isArray(feed?.items)?feed.items:[])){
  if(!p||!p.market||!p.url||!Number.isFinite(p.checked)||p.checked<cutoff||p.checked>Date.now()+300000)continue;
  const key=[p.market,p.url,p.priceKind||'',p.priceCity||''].join('|'), old=map.get(key);
  if(!old||p.checked>=old.checked)map.set(key,{...p,photo:p.photo||old?.photo||''});
 }
 return {items:[...map.values()].sort((a,b)=>b.checked-a.checked).slice(0,8000)};
}
async function loadAndroidCatalog(){
 const get=async(url)=>{const c=new AbortController(),timer=setTimeout(()=>c.abort(),15000);
  try{const r=await fetch(url,{cache:'no-store',signal:c.signal});if(!r.ok)throw Error('HTTP '+r.status);const n=await r.json();if(!Array.isArray(n.items)||n.items.length>10000)throw Error('Invalid catalog');return n}catch{return null}finally{clearTimeout(timer)}};
 const raw='https://raw.githubusercontent.com/personalpro24-rgb/Skidki-iOS/main/', stamp='?t='+Date.now();
 const [archive,current,seed]=await Promise.all([get(raw+'android-archive.json'+stamp),get(raw+'android-catalog.json'+stamp),androidFeed?Promise.resolve(null):get('./data/android-archive.json')]);
 androidFeed=combineAndroidFeeds(seed,androidFeed,archive,current);
 save('skidki.android.catalog.v1',androidFeed);
 androidSyncState=archive||current?'':'Нет связи с Android-каталогом';return androidFeed;
}
"""+s[b:]
# Keep a stale mirror from preventing live cloud retrieval.
s=s.replace("save('skidki.cloud.catalog.v1',cloudFeed);cloudState='';\n }catch{await loadDirectCloudCatalog()}","save('skidki.cloud.catalog.v1',cloudFeed);cloudState='';\n  if(!n.updated||Date.now()-n.updated>600000){await loadDirectCloudCatalog();if(cloudState&&cloudFeed.items.length)cloudState='Облако: сохранённые данные';}\n }catch{await loadDirectCloudCatalog()}")
s=s.replace("Скидки · iOS 1.5","Скидки · iOS 1.6")
p.write_text(s)



# Android-compatible storefronts and search controls.
s=p.read_text()
s=s.replace("KB:'krasnoeibeloe.ru'","KB:'krasnoeibeloe.ru',LENTA:'lenta.com',PEREKRESTOK:'perekrestok.ru',METRO:'metro-cc.ru'")
s=s.replace("Object.hasOwn(androidDomains,p.market)","Object.prototype.hasOwnProperty.call(androidDomains,p.market)")
s=s.replace("if(discount>99||(['WB','DETMIR'].includes(p.market)&&discount<30))continue;","if(discount>99)continue;")
s=s.replace("if(!p||typeof p!=='object'||!Object.prototype.hasOwnProperty.call(androidDomains,p.market)","if(!p||typeof p!=='object'||['BRISTOL','KB'].includes(p.market)||!Object.prototype.hasOwnProperty.call(androidDomains,p.market)")
s=s.replace("Скидки · iOS 1.6","Скидки · iOS 1.7")
s+=r"""
;(()=>{
 const search=document.getElementById('search'), store=document.getElementById('store');
 if(!search||!store)return;
 const extra={LENTA:'Лента',PEREKRESTOK:'Перекрёсток',METRO:'METRO'};
 for(const option of [...store.options])if(['KB','BRISTOL'].includes(option.value))option.remove();
 for(const [id,name] of Object.entries(extra))if(![...store.options].some(o=>o.value===id)){const o=document.createElement('option');o.value=id;o.textContent=name;store.append(o)}
 const oldLabel=label;
 label=function(id){return extra[id]||oldLabel(id)};
 const rail=document.querySelector('.stores');
 if(rail){
  for(const b of rail.querySelectorAll('button'))if(['KB','BRISTOL'].includes(b.dataset.market))b.remove();
  for(const [id,name] of Object.entries(extra))if(!rail.querySelector('[data-market="'+id+'"]')){
   const b=document.createElement('button');b.type='button';b.dataset.market=id;
   const tile=document.createElement('div');tile.className='store-symbol';tile.textContent=name[0];tile.style.background='#275c91';tile.style.color='#fff';tile.style.borderRadius='12px';tile.style.padding='12px';
   const span=document.createElement('span');span.textContent=name;b.append(tile,span);
   b.onclick=()=>{store.value=id;store.dispatchEvent(new Event('change'));render()};rail.append(b);
  }
 }
 let history=safeParse('skidki.search.history.v1',[]);if(!Array.isArray(history))history=[];
 const list=document.createElement('datalist');list.id='android-search-suggestions';document.body.append(list);search.setAttribute('list',list.id);
 function suggest(){
  const q=search.value.trim().toLocaleLowerCase('ru'), values=new Set(history.filter(x=>typeof x==='string'&&(!q||x.toLocaleLowerCase('ru').includes(q))));
  if(q.length>=2)for(const p of data.items){if(values.size>=15)break;if(p.title.toLocaleLowerCase('ru').includes(q))values.add(p.title.slice(0,100))}
  list.replaceChildren();for(const name of [...values].slice(0,15)){const o=document.createElement('option');o.value=name;list.append(o)}
 }
 function remember(){const q=search.value.trim();if(q){history=[q,...history.filter(x=>x!==q)].slice(0,10);save('skidki.search.history.v1',history);suggest()}}
 search.addEventListener('focus',suggest);search.addEventListener('input',suggest);search.addEventListener('change',remember);search.addEventListener('keydown',e=>{if(e.key==='Enter'){remember();search.blur()}});
 const city=document.createElement('input');city.type='text';city.placeholder='Все города';city.setAttribute('aria-label','Город цены');city.value=safeParse('skidki.city.v1','')||'';
 const cityList=document.createElement('datalist');cityList.id='android-cities';city.setAttribute('list',cityList.id);document.body.append(cityList);
 const region=document.createElement('label');region.className='android-city-filter';region.textContent='Город цены';region.append(city);
 const parent=store.closest('label')||store;parent.parentElement.insertBefore(region,parent);
 const note=document.createElement('small');note.textContent='Показываются общие цены и предложения выбранного города.';region.append(note);
 function cities(){const names=new Set(['Киров','Кирово-Чепецк','Москва','Санкт-Петербург','Казань','Екатеринбург','Нижний Новгород','Пермь','Самара','Новосибирск','Краснодар']);for(const p of data.items)if(p.priceCity)names.add(p.priceCity);cityList.replaceChildren();for(const n of [...names].sort((a,b)=>a.localeCompare(b,'ru'))){const o=document.createElement('option');o.value=n;cityList.append(o)}}
 city.addEventListener('focus',cities);city.addEventListener('change',()=>{save('skidki.city.v1',city.value.trim());render()});
 const originalRender=render;
 render=function(...args){
  const original=data;
  const regionName=city.value.trim().toLocaleLowerCase('ru');
  try{data={...original,items:original.items.filter(p=>!['BRISTOL','KB'].includes(p.market)&&(!regionName||!p.priceCity||p.priceCity.toLocaleLowerCase('ru')===regionName))};return originalRender.apply(this,args)}
  finally{data=original}
 };
 render();cities();
})();
"""
p.write_text(s)
with Path("app/site/style.css").open("a") as f:f.write("\n.android-city-filter{display:flex;flex-direction:column;gap:6px;min-width:0;font-size:13px;margin:6px 0}.android-city-filter input{width:100%;min-height:44px;border:0;border-radius:12px;padding:10px;background:#f1f2f5;color:#242424}.android-city-filter small{font-size:11px;opacity:.72}\n")
