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
s=s.replace("save('skidki.cloud.catalog.v1',cloudFeed);cloudState='';\n }catch{await loadDirectCloudCatalog()}","save('skidki.cloud.catalog.v1',cloudFeed);cloudState='';\n  if(!(n.mirrored_at||n.updated)||Date.now()-(n.mirrored_at||n.updated)>600000){await loadDirectCloudCatalog();if(cloudState&&cloudFeed.items.length)cloudState='Облако: сохранённые данные';}\n }catch{await loadDirectCloudCatalog()}")
s=s.replace("Скидки · iOS 1.5","Скидки · iOS 1.6")
p.write_text(s)



# Android-compatible storefronts and search controls.
s=p.read_text()
s=s.replace("KB:'krasnoeibeloe.ru'","KB:'krasnoeibeloe.ru',LENTA:'lenta.com',PEREKRESTOK:'perekrestok.ru',METRO:'metro-cc.ru'")
s=s.replace("Object.hasOwn(androidDomains,p.market)","Object.prototype.hasOwnProperty.call(androidDomains,p.market)")
s=s.replace("if(discount>99||(['WB','DETMIR'].includes(p.market)&&discount<30))continue;","if(discount>99)continue;")
s=s.replace("if(!p||typeof p!=='object'||!Object.prototype.hasOwnProperty.call(androidDomains,p.market)","if(!p||typeof p!=='object'||['BRISTOL','KB'].includes(p.market)||!Object.prototype.hasOwnProperty.call(androidDomains,p.market)")
s=s.replace("Скидки · iOS 1.6","Скидки · iOS 1.9")
s+=r"""
;(()=>{
 const search=document.getElementById('search'), store=document.getElementById('store');
 if(!search||!store)return;
 const extra={LENTA:'Лента',PEREKRESTOK:'Перекрёсток',METRO:'METRO'};
 for(const option of [...store.options])if(['KB','BRISTOL'].includes(option.value))option.remove();
 for(const [id,name] of Object.entries(extra))if(![...store.options].some(o=>o.value===id)){const o=document.createElement('option');o.value=id;o.textContent=name;store.append(o)}
 for(let i=markets.length-1;i>=0;i--)if(['KB','BRISTOL'].includes(markets[i][0]))markets.splice(i,1);
 for(const [id,name] of Object.entries(extra))if(!markets.some(m=>m[0]===id))markets.push([id,name,name[0],'#275c91']);
 const rail=document.querySelector('.stores');
 if(rail){
  for(const b of rail.querySelectorAll('button'))if(['KB','BRISTOL'].includes(b.dataset.market))b.remove();
  for(const [id,name] of Object.entries(extra))if(!rail.querySelector('[data-market="'+id+'"]')){
   const b=document.createElement('button');b.type='button';b.dataset.market=id;
   const tile=el('b','',name[0]);b.style.setProperty('--store','#275c91');
   const span=document.createElement('span');span.textContent=name;b.append(tile,span);
   b.onclick=()=>{store.value=store.value===id?'':id;setTab('home')};rail.append(b);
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
 const parent=store.closest('label')||store;const filters=parent.parentElement;filters.parentElement.insertBefore(region,filters);
 const locate=document.createElement('button');locate.type='button';locate.className='android-locate';locate.textContent='◎ Моё местоположение';region.append(locate);
 const note=document.createElement('small');note.setAttribute('role','status');note.setAttribute('aria-live','polite');region.append(note);
 const locations=[['Киров',58.6035,49.6679],['Кирово-Чепецк',58.5539,50.0399],['Слободской',58.731,50.177],['Котельнич',58.303,48.347],['Яранск',57.304,47.886],['Тужа',57.603,47.94],['Вятские Поляны',56.226,51.064],['Омутнинск',58.665,52.18],['Советск',57.585,48.958],['Москва',55.7558,37.6176],['Санкт-Петербург',59.9343,30.3351],['Казань',55.7961,49.1064],['Екатеринбург',56.8389,60.6057],['Нижний Новгород',56.3269,44.0059],['Пермь',58.0105,56.2502],['Самара',53.1959,50.1002],['Новосибирск',55.0084,82.9357],['Краснодар',45.0355,38.9753],['Челябинск',55.1644,61.4368],['Уфа',54.7388,55.9721],['Ростов-на-Дону',47.2357,39.7015],['Красноярск',56.0153,92.8932],['Воронеж',51.6608,39.2003],['Волгоград',48.708,44.5133],['Омск',54.9885,73.3242],['Саратов',51.5336,46.0343],['Тюмень',57.153,65.5343],['Тольятти',53.5088,49.4192],['Ижевск',56.8527,53.2115],['Березники',59.408,56.805],['Барнаул',53.348,83.779],['Ульяновск',54.314,48.403],['Иркутск',52.287,104.282],['Хабаровск',48.48,135.071],['Ярославль',57.626,39.884],['Владивосток',43.115,131.886],['Томск',56.4977,84.9744],['Оренбург',51.768,55.097],['Кемерово',55.354,86.088],['Рязань',54.63,39.74],['Тула',54.193,37.617],['Калининград',54.71,20.51],['Сочи',43.585,39.723],['Архангельск',64.539,40.516],['Вологда',59.22,39.89],['Сыктывкар',61.668,50.836],['Йошкар-Ола',56.632,47.896],['Чебоксары',56.143,47.248],['Кострома',57.768,40.927],['Тверь',56.859,35.917],['Пенза',53.195,45.018],['Липецк',52.61,39.594],['Белгород',50.595,36.587],['Курск',51.73,36.193],['Смоленск',54.783,32.045],['Брянск',53.243,34.364],['Иваново',57.0,40.973],['Владимир',56.13,40.407],['Мурманск',68.97,33.075],['Петрозаводск',61.785,34.346],['Набережные Челны',55.743,52.395],['Магнитогорск',53.407,58.98],['Ставрополь',45.043,41.969],['Астрахань',46.349,48.04],['Сургут',61.254,73.396],['Нижневартовск',60.939,76.569]];
 let locationMessage='';
 function nearestCity(lat,lon,accuracy){
  const rad=Math.PI/180;
  const ranks=locations.map(([name,y,x])=>{const a=Math.sin((y-lat)*rad/2)**2+Math.cos(lat*rad)*Math.cos(y*rad)*Math.sin((x-lon)*rad/2)**2;return {name,km:12742*Math.asin(Math.sqrt(Math.min(1,a)))} }).sort((a,b)=>a.km-b.km);
  const nearest=ranks[0],margin=Math.max(0,accuracy||0)/1000;
  if(!nearest||margin>10||nearest.km+margin>25||(ranks[1]&&ranks[1].km-nearest.km<2*margin))return null;
  return nearest.name;
 }
 locate.onclick=()=>{
  if(!navigator.geolocation){locationMessage='Геолокация недоступна. Выберите город вручную.';render();return}
  locate.disabled=true;locationMessage='Определяем город…';render();
  navigator.geolocation.getCurrentPosition(pos=>{
   locate.disabled=false;
   const name=nearestCity(pos.coords.latitude,pos.coords.longitude,pos.coords.accuracy);
   if(name){city.value=name;save('skidki.city.v1',name);locationMessage='Город определён: '+name+'.'}
   else locationMessage='Не удалось уверенно определить город. Выберите его вручную.';
   render();
  },err=>{locate.disabled=false;locationMessage=err.code===1?'Доступ к геолокации не разрешён. Выберите город вручную или разрешите доступ в настройках iOS.':'Не удалось получить местоположение. Выберите город вручную.';render()},{enableHighAccuracy:false,timeout:12000,maximumAge:60000});
 };

 function cities(){const names=new Set(locations.map(x=>x[0]));for(const p of data.items)if(p.priceCity)names.add(p.priceCity);cityList.replaceChildren();for(const n of [...names].sort((a,b)=>a.localeCompare(b,'ru'))){const o=document.createElement('option');o.value=n;cityList.append(o)}}
 city.addEventListener('focus',cities);city.addEventListener('change',()=>{locationMessage='';save('skidki.city.v1',city.value.trim());render()});
 const originalRender=render;
 render=function(...args){
  const original=data;
  const regionName=city.value.trim().toLocaleLowerCase('ru');
  const localCount=original.items.filter(p=>p.priceCity&&p.priceCity.toLocaleLowerCase('ru')===regionName).length;
  note.textContent=(locationMessage?locationMessage+' ':'')+(regionName?(localCount?'Местных предложений: '+localCount+'. ':'Нет подтверждённых цен для этого города. ')+'Товары без указанного региона показываются отдельно как общие цены; наличие уточняйте в магазине.':'Все города. Координаты не передаются на сервер.');
  try{data={...original,items:original.items.filter(p=>!['BRISTOL','KB'].includes(p.market)&&(!regionName||!p.priceCity||p.priceCity.toLocaleLowerCase('ru')===regionName))};return originalRender.apply(this,args)}
  finally{data=original}
 };
 render();cities();
})();
"""
p.write_text(s)
with Path("app/site/style.css").open("a") as f:f.write("\n.android-city-filter{display:flex;flex-direction:column;gap:6px;min-width:0;font-size:13px;margin:6px 0}.android-city-filter input{width:100%;min-height:44px;border:0;border-radius:12px;padding:10px;background:#f1f2f5;color:#242424}.android-city-filter small{font-size:11px;opacity:.72}\n")

with Path("app/site/style.css").open("a") as f:f.write("\n.android-locate{min-height:44px;background:#fff0f3;color:#b60e35;border:1px solid #e8bbc5;border-radius:12px;font-weight:600;padding:10px}.android-locate:disabled{opacity:.6}\n")

with Path("app/site/style.css").open("a") as f:f.write("\n.android-city-filter{background:white;border-radius:16px;padding:12px;margin:12px 0}.android-city-filter input{box-sizing:border-box}\n")


# Fast startup: render saved records immediately, then merge each source as it arrives.
s=p.read_text()
a=s.index("async function refresh(manual=false){")
b=s.index("function setTab(",a)
s=s[:a]+"""function rebuildCatalog(){
 data=mergeAndroidCatalog(mergeAndroidCatalog(baseCatalog,androidFeed),cloudFeed);
}
let paintPending=false;
function publishCatalog(){
 if(paintPending)return;
 paintPending=true;
 setTimeout(()=>{paintPending=false;rebuildCatalog();render()},80);
}
async function refresh(manual=false){
 if(loading)return;loading=true;error='';render();
 try{
  const base=async()=>{
   const c=new AbortController(),timer=setTimeout(()=>c.abort(),8000);
   try{
    const r=await fetch('./data/catalog.json',{cache:'no-store',signal:c.signal});if(!r.ok)throw Error('HTTP '+r.status);
    const n=await r.json();if(!Array.isArray(n.items))throw Error('Invalid catalog');
    baseCatalog=n;save('skidki.base.catalog.v1',n);publishCatalog();
   }catch{error='Нет связи с основным каталогом.'}finally{clearTimeout(timer)}
  };
  await Promise.allSettled([base(),loadAndroidCatalog(),loadCloudCatalog().then(publishCatalog)]);
  rebuildCatalog();
  for(const p of data.items)if(favorites[p.key])favorites[p.key]=p;
  save('skidki.favorites.v1',favorites);
 }finally{loading=false;render()}
}
"""+s[b:]
a=s.index("async function loadAndroidCatalog(){")
b=s.index("let cloudFeed=",a)
s=s[:a]+"""async function loadAndroidCatalog(){
 const raw='https://raw.githubusercontent.com/personalpro24-rgb/Skidki-iOS/main/',stamp='?t='+Date.now();
 let received=0;
 const get=async(url,ms)=>{
  const c=new AbortController(),timer=setTimeout(()=>c.abort(),ms);
  try{
   const r=await fetch(url,{cache:'no-store',signal:c.signal});if(!r.ok)throw Error('HTTP '+r.status);
   const n=await r.json();if(!Array.isArray(n.items)||n.items.length>10000)throw Error('Invalid catalog');
   androidFeed=combineAndroidFeeds(androidFeed,n);received++;androidSyncState='';publishCatalog();
  }catch{}finally{clearTimeout(timer)}
 };
 await Promise.all([get('./data/android-archive.json',8000),get(raw+'android-archive.json'+stamp,10000),get(raw+'android-catalog.json'+stamp,10000)]);
 if(received)save('skidki.android.catalog.v1',androidFeed);
 androidSyncState=received?'':'Нет связи с Android-каталогом';return androidFeed;
}
"""+s[b:]
old="render();refresh();"
assert s.count(old)==1
s=s.replace(old,"androidFeed=combineAndroidFeeds(window.__SKIDKI_SEED__,androidFeed);rebuildCatalog();render();refresh();")
# Merge the mirror before trying the slow direct cloud endpoint.
s=s.replace("save('skidki.cloud.catalog.v1',cloudFeed);cloudState='';","save('skidki.cloud.catalog.v1',cloudFeed);cloudState='';publishCatalog();")
s=s.replace("Скидки · iOS 1.9","Скидки · iOS 2.0")
p.write_text(s)

# Embed a small representative startup catalog from real recent observations, no network dependency.
import json,time
root=Path("app/site")
rows={}
now=int(time.time()*1000)
for name in ("catalog.json","android-archive.json","android-catalog.json"):
    path=root/"data"/name if (root/"data"/name).exists() else Path(name)
    if not path.exists():continue
    for row in json.loads(path.read_text()).get("items",[]):
        if not isinstance(row,dict) or not row.get("market") or not row.get("url") or not isinstance(row.get("checked"),(int,float)) or not isinstance(row.get("price"),(int,float)):continue
        if not now-7*86400000<=row["checked"]<=now+300000 or not 0<row["price"]<1e9:continue
        if row["market"] in ("KB","BRISTOL"):continue
        key=tuple(row.get(k,"") for k in ("market","url","priceKind","priceCity"))
        old=rows.get(key,{})
        if row["checked"]>=old.get("checked",0):
            rows[key]=dict(row,photo=row.get("photo") or old.get("photo",""),history=row.get("history",[])[-2:])
items=[]
counts={}
for row in sorted(rows.values(),key=lambda x:x["checked"],reverse=True):
    m=row["market"]
    if counts.get(m,0)>=12:continue
    counts[m]=counts.get(m,0)+1
    items.append(row)
assert items,"No real startup catalog observations"
(root/"seed.js").write_text("window.__SKIDKI_SEED__="+json.dumps({"items":items},ensure_ascii=True,separators=(",",":"))+";\n")
html=root/"index.html";z=html.read_text();assert z.count('<script src="app.js" defer></script>')==1
html.write_text(z.replace('<script src="app.js" defer></script>','<script src="seed.js" defer></script><script src="app.js" defer></script>'))
sw=root/"sw.js";z=sw.read_text();assert "'./app.js'" in z
sw.write_text(z.replace("'./app.js'","'./seed.js','./app.js'"))
print("Startup products:",len(items))


# Retain unknown-region public observations without treating them as local prices.
s=p.read_text()
def region_edit(old,new):
    global s
    assert s.count(old)==1, "iOS region sync anchor: "+old[:100]
    s=s.replace(old,new)
region_edit("const androidDomains={","function normalizedPriceCity(v){const c=typeof v==='string'?v.trim().slice(0,80):'';return /не подтвержд|не определ/i.test(c)?'':c;}\nconst androidDomains={")
region_edit("city=typeof p.priceCity==='string'?p.priceCity.slice(0,80):''","city=normalizedPriceCity(p.priceCity)")
region_edit("const key=[p.market,p.url,p.priceKind||'',p.priceCity||''].join('|'), old=map.get(key);","const priceCity=normalizedPriceCity(p.priceCity),key=[p.market,p.url,p.priceKind||'',priceCity].join('|'), old=map.get(key);")
region_edit("map.set(key,{...p,photo:p.photo||old?.photo||''});","map.set(key,{...p,priceCity,photo:p.photo||old?.photo||''});")
region_edit("const localCount=original.items.filter(p=>p.priceCity&&p.priceCity.toLocaleLowerCase('ru')===regionName).length;","const localCity=p=>normalizedPriceCity(p.priceCity).replace(/\\s*·\\s*выбран на сайте$/i,'').toLocaleLowerCase('ru');\n  const localCount=original.items.filter(p=>localCity(p)&&localCity(p)===regionName).length;")
region_edit("(!regionName||!p.priceCity||p.priceCity.toLocaleLowerCase('ru')===regionName)","(!regionName||!localCity(p)||localCity(p)===regionName)")
region_edit("if(p.priceCity)names.add(p.priceCity)","if(normalizedPriceCity(p.priceCity))names.add(normalizedPriceCity(p.priceCity).replace(/\\s*·\\s*выбран на сайте$/i,''))")
s=s.replace("METRO:'metro-cc.ru'}","METRO:'metro-cc.ru',VKUSVILL:'vkusvill.ru'}")
s=s.replace("Скидки · iOS 2.0","Скидки · iOS 2.1")
p.write_text(s)

# Fast direct-export polling while iOS is visible; keep the slower complete
# multi-source refresh at its existing cadence. No duplicate renders for an
# unchanged snapshot, and never query the cloud write endpoint.
s=p.read_text()
needle="androidFeed=combineAndroidFeeds(window.__SKIDKI_SEED__,androidFeed);rebuildCatalog();render();refresh();"
assert s.count(needle)==1
s=s.replace(needle,needle+"""
let fastDirectBusy=false,fastDirectSignature='';
async function pollDirectCatalog(){
 if(document.hidden||loading||fastDirectBusy)return;
 fastDirectBusy=true;
 const c=new AbortController(),timer=setTimeout(()=>c.abort(),8000);
 try{
  const r=await fetch('https://raw.githubusercontent.com/personalpro24-rgb/Skidki-iOS/main/android-catalog.json?t='+Date.now(),{cache:'no-store',signal:c.signal});
  if(!r.ok)return;
  const n=await r.json();if(!Array.isArray(n.items)||n.items.length>10000)return;
  const signature=n.items.length+':'+n.items.reduce((max,p)=>Math.max(max,Number(p.checked)||0),0);
  if(signature===fastDirectSignature)return;
  fastDirectSignature=signature;
  androidFeed=combineAndroidFeeds(androidFeed,n);
  save('skidki.android.catalog.v1',androidFeed);
  androidSyncState='';
  publishCatalog();
 }catch{}finally{clearTimeout(timer);fastDirectBusy=false}
}
setInterval(pollDirectCatalog,15000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)pollDirectCatalog()});
""")
s=s.replace("Скидки · iOS 2.1","Скидки · iOS 2.2")
p.write_text(s)

# Diversify only the default new-products feed; preserve explicit searches and exact sorts.
s=p.read_text()
category_js="const diverseRules=[\"рюкзак|портфел|ранец|ранц|сумк|чемодан\",\"кроссовк|кед[ыа]?|ботин|сапог|туфл|тапоч|сандал|обув\",\"футболк|майк|рубашк|блуз|плать|брюк|джинс|леггинс|лосин|юбк|толстовк|свитер|куртк|жилет|носк|колгот|одежд|пижам|трус|шорт|худи\",\"шампун|крем|сыворотк|помад|тушь|косметик|мыло|дезодорант|гель|маск[аи]\",\"наушник|смартфон|телефон|кабел|заряд|планшет|ноутбук|колонк|мышь|клавиатур|пауэрбанк\",\"кастрюл|сковород|тарелк|кружк|ложк|вилк|чайник|контейнер|посуда\",\"полотенц|плед|подушк|простын|наволоч|одеял|постельн|штор|коврик\",\"игрушк|конструктор|пазл|кукл|машинк|раскраск|настольн\",\"кофе|чай|шоколад|печень|макарон|крупа|орех|конфет|сыр|молоко|йогурт|хлеб|колбас\",\"отвёртк|отвертк|инструмент|рулетк|плоскогуб|саморез|дрель|шурупов\",\"корм|наполнител|поводок|ошейник|зоотовар\",\"тетрад|блокнот|карандаш|фломастер|ручк|пенал|линейк\",\"автомобил|автотовар|для авто|в машину|щетк[аи] стекло\",\"бутылк|эспандер|гантел|скакалк|спортинвентар\",\"семена|садов|рассад|горшок для цвет\"].map(x=>new RegExp('(?<![а-яa-z])(?:'+x+')'));\nfunction diverseCategory(raw){\n const title=String(raw||'').toLowerCase().replace(/ё/g,'е');\n const known=diverseRules.findIndex(r=>r.test(title));\n if(known>=0)return 'c'+known;\n for(const word of title.replace(/[^а-яa-z ]/g,' ').trim().split(/\\s+/)){\n  if(word.length<4||/^(женский|мужской|детский|новый|набор|товар|бренд|проверен|универсальный|женская|мужская)$/.test(word))continue;\n  return 'w'+word.slice(0,5);\n }\n return 'other';\n}\nfunction diverseProducts(ranked){\n const groups=new Map();\n ranked.forEach((p,i)=>{const k=diverseCategory(p.title);if(!groups.has(k))groups.set(k,{key:k,indices:[],pos:0});groups.get(k).indices.push(i)});\n const heap=[],rank=b=>b.indices[b.pos];\n function push(b){let i=heap.length;heap.push(b);while(i>0){const parent=(i-1)>>1;if(rank(heap[parent])<=rank(b))break;heap[i]=heap[parent];i=parent}heap[i]=b}\n function pop(){const top=heap[0],end=heap.pop();if(heap.length){let i=0;while(i*2+1<heap.length){let j=i*2+1;if(j+1<heap.length&&rank(heap[j+1])<rank(heap[j]))j++;if(rank(end)<=rank(heap[j]))break;heap[i]=heap[j];i=j}heap[i]=end}return top}\n groups.forEach(push);const result=[];let last=null;\n while(heap.length){let b=pop();if(b.key===last&&heap.length){const other=pop();push(b);b=other}result.push(ranked[b.indices[b.pos++]]);last=b.key;if(b.pos<b.indices.length)push(b)}\n return result;\n}\n"
needle="function render(){const isFav=tab==='favorites';"
assert s.count(needle)==1
s=s.replace(needle,category_js+needle)
needle="items.sort((a,b)=>sort==='old'?a.published-b.published:sort==='price'?a.price-b.price:sort==='discount'?b.discount-a.discount:b.published-a.published)"
assert s.count(needle)==1
s=s.replace(needle,needle+";if(!q&&sort!=='old'&&sort!=='price'&&sort!=='discount')items=diverseProducts(items)")
s=s.replace('Скидки · iOS 2.2','Скидки · iOS 2.3')
p.write_text(s)

# Apply the same title-quality and balanced category rules to the iPhone feed.
s=p.read_text()
needle="function diverseCategory(raw){"
assert s.count(needle)==1
s=s.replace(needle,r"""function validMarketplaceTitle(raw){
 const t=String(raw||'').trim();
 return t.length>=3&&!/^(?:с\s+)?(?:wb|вб|wildberries)\s*кошель|^(?:хорошая|лучшая|выгодная|супер)\s*цена|^(?:бренд проверен|скидка|акция|распродажа|оригинал|реклама|новинка|хит продаж|быстрый просмотр|в корзину|купить|доставка|фото|изображение|товар)(?:\s|$)/i.test(t);
}
"""+needle)
needle="items.sort((a,b)=>sort==='old'?"
assert s.count(needle)==1
s=s.replace(needle,"items=items.filter(p=>p.market!=='WB'||validMarketplaceTitle(p.title));"+needle)
needle="indices:[],pos:0"
assert s.count(needle)==1
s=s.replace(needle,"indices:[],pos:0") # positions also count how many products have been emitted
needle="const heap=[],rank=b=>b.indices[b.pos];"
assert s.count(needle)==1
s=s.replace(needle,"const heap=[],rank=b=>b.pos*(ranked.length+1)+b.indices[b.pos];")
s=s.replace("Скидки · iOS 2.3","Скидки · iOS 2.4")
p.write_text(s)

# Group inflected names and all skin/hair/body-care products consistently.
s=p.read_text()
old="шампун|крем|сыворотк|помад|тушь|косметик|мыло|дезодорант|гель|маск[аи]"
assert s.count(old)==1
s=s.replace(old,"шампун|крем|сыворотк|помад|тушь|косметик|мыл[оа]|дезодорант|антиперспирант|гел[ьяею]|пенк|пен[аыу]|умыван|очищени[ея]|скраб|бальзам|лосьон|тоник|мицелляр|парфюм|духи|мас[кч][аеио]|зубн|гигиен|ватн|маникюр|педикюр|лак для ногтей|расческ|заколк|резинки для волос")
old=" const known=diverseRules.findIndex(r=>r.test(title));"
assert s.count(old)==1
s=s.replace(old," if(diverseRules[3].test(title)&&!title.includes('для обуви'))return 'c3';\n"+old)
a=s.index(" for(const word of title.replace(",s.index("function diverseCategory(raw){"))
b=s.index(" return 'other';",a)
s=s[:a]+s[b:]
s=s.replace("Скидки · iOS 2.4","Скидки · iOS 2.5")
p.write_text(s)

# Prevent visually similar product families and same-scan clusters.
s=p.read_text()
old="корм|наполнител|поводок|ошейник|зоотовар"
assert s.count(old)==1
s=s.replace(old,"корм|наполнител|повод(?:ок|к)|ошейник|шлейк|намордник|зоотовар|для собак|для кошек|для выгула|выгул|для животных|лежанк|когтеточк|переноск|лоток для|миска для животных")
old=" if(diverseRules[3].test(title)"
assert s.count(old)==1
s=s.replace(old," if(diverseRules[10].test(title))return 'c10';\n"+old)
a=s.index(" const heap=[],rank=",s.index("function diverseProducts(ranked)"))
b=s.index(" return result;",a)
s=s[:a]+""" const active=[...groups.values()],result=[],recentCategories=[],recentBatches=[];
 const batch=p=>p.published>0?p.market+':'+p.published:'';
 while(active.length){
  let best=null,bestPenalty=Infinity;
  for(const g of active){
   const i=g.indices[g.pos],key=batch(ranked[i]);
   const penalty=(g.key===recentCategories.at(-1)?100:0)+(key&&key===recentBatches.at(-1)?40:0)+(recentCategories.includes(g.key)?8:0)+(key&&recentBatches.includes(key)?4:0);
   if(!best||penalty<bestPenalty||(penalty===bestPenalty&&(g.pos<best.pos||(g.pos===best.pos&&i<best.indices[best.pos])))){best=g;bestPenalty=penalty}
  }
  const p=ranked[best.indices[best.pos++]];result.push(p);
  recentCategories.push(best.key);recentBatches.push(batch(p));
  if(recentCategories.length>3)recentCategories.shift();
  if(recentBatches.length>3)recentBatches.shift();
  if(best.pos===best.indices.length)active.splice(active.indexOf(best),1);
 }
"""+s[b:]
s=s.replace("Скидки · iOS 2.5","Скидки · iOS 2.6")
p.write_text(s)


# Reliable iOS catalog transport: direct JSON, GitHub API fallback, and fresh same-origin snapshots.
s=p.read_text()
a=s.index("async function loadAndroidCatalog(){")
b=s.index("let cloudFeed=",a)
s=s[:a]+"""const catalogRoot='https://raw.githubusercontent.com/personalpro24-rgb/Skidki-iOS/main/';
const catalogApi='https://api.github.com/repos/personalpro24-rgb/Skidki-iOS/contents/';
let lastAndroidFetch=0,lastFullArchive=0;
function feedLatest(n){return (n?.items||[]).reduce((max,p)=>Math.max(max,Number(p.checked)||0),0)}
async function fetchFeed(url,ms=8000,api=false){
 const c=new AbortController(),timer=setTimeout(()=>c.abort(),ms);
 try{
  const opts={cache:'no-store',signal:c.signal};
  if(api)opts.headers={Accept:'application/vnd.github.raw+json'};
  const r=await fetch(url,opts);if(!r.ok)throw Error('HTTP '+r.status);
  const n=await r.json();if(!Array.isArray(n.items)||n.items.length>10000)throw Error('Invalid catalog');
  return n;
 }finally{clearTimeout(timer)}
}
function ingestAndroid(n){
 if(!n?.items?.length)return false;
 const oldLatest=feedLatest(androidFeed);
 androidFeed=combineAndroidFeeds(androidFeed,n);
 lastAndroidFetch=Math.max(lastAndroidFetch,feedLatest(n));
 androidSyncState='';
 save('skidki.android.catalog.v1',androidFeed);
 publishCatalog();
 return feedLatest(n)>=oldLatest;
}
async function loadAndroidCatalog(){
 const stamp='?t='+Date.now(),jobs=[];
 let fresh=false;
 const receive=n=>{if(ingestAndroid(n)&&Date.now()-feedLatest(n)<300000)fresh=true;return n};
 const attempt=(url,ms,api=false)=>fetchFeed(url,ms,api).then(receive).catch(()=>null);
 jobs.push(attempt(catalogRoot+'android-catalog.json'+stamp,7000));
 jobs.push(attempt('./data/android-current.json'+stamp,7000));
 if(Date.now()-lastFullArchive>300000||!androidFeed?.items?.length){
  lastFullArchive=Date.now();
  jobs.push(attempt(catalogRoot+'android-archive.json'+stamp,10000));
  jobs.push(attempt('./data/android-archive.json'+stamp,8000));
 }
 await Promise.all(jobs);
 if(!fresh&&Date.now()-lastAndroidFetch>300000){
  await attempt(catalogApi+'android-catalog.json?ref=main&t='+Date.now(),8000,true);
 }
 androidSyncState=Date.now()-Math.max(lastAndroidFetch,feedLatest(androidFeed))>600000?'Android: сохранённые данные':'';
 return androidFeed;
}
"""+s[b:]
a=s.index("let fastDirectBusy=false,fastDirectSignature='';")
b=s.index("setInterval(pollDirectCatalog,15000);",a)
s=s[:a]+"""let fastDirectBusy=false,fastDirectSignature='';
async function pollDirectCatalog(){
 if(document.hidden||fastDirectBusy)return;
 fastDirectBusy=true;
 try{
  const stamp='?t='+Date.now();
  const candidates=[catalogRoot+'android-catalog.json'+stamp,'./data/android-current.json'+stamp];
  await Promise.all(candidates.map(async url=>{
   try{
    const n=await fetchFeed(url,6500),signature=n.items.length+':'+feedLatest(n);
    if(signature===fastDirectSignature||feedLatest(n)<lastAndroidFetch)return;
    fastDirectSignature=signature;ingestAndroid(n);
   }catch{}
  }));
 }finally{fastDirectBusy=false}
}
"""+s[b:]
# Older Safari compatibility and no misleading cloud failure hiding Android freshness.
s=s.replace("recentCategories.at(-1)","recentCategories[recentCategories.length-1]").replace("recentBatches.at(-1)","recentBatches[recentBatches.length-1]")
s=s.replace("+(cloudState?' · '+cloudState:androidSyncState?' · '+androidSyncState:'')","+(androidSyncState?' · '+androidSyncState:'')")
s=s.replace("Скидки · iOS 2.6","Скидки · iOS 2.7")
p.write_text(s)
# Catalog cache keys are stable; always try the network before serving offline data.
sw=Path("app/site/sw.js")
z=sw.read_text()
old="const c=await caches.open(CACHE);try{const r=await fetch(e.request);if(r.ok)await c.put(e.request,r.clone());return r}catch{return await c.match(e.request)"
new="const c=await caches.open(CACHE);const isData=u.pathname.includes('/data/');const key=isData?u.origin+u.pathname:e.request;try{const r=await fetch(e.request,isData?{cache:'no-store'}:{});if(r.ok)await c.put(key,r.clone());return r}catch{return await c.match(key)"
assert z.count(old)==1
sw.write_text(z.replace(old,new))


# Refresh visible offers from the actual latest observations, independent of first discovery date.
s=p.read_text()
needle="items.sort((a,b)=>sort==='old'?a.published-b.published:sort==='price'?a.price-b.price:sort==='discount'?b.discount-a.discount:b.published-a.published);if(!q&&sort!=='old'&&sort!=='price'&&sort!=='discount')items=diverseProducts(items)"
assert s.count(needle)==1
s=s.replace(needle,"""items.sort((a,b)=>sort==='old'?a.published-b.published:sort==='price'?a.price-b.price:sort==='discount'?b.discount-a.discount:sort==='discovery'?b.published-a.published:(b.checked||0)-(a.checked||0)||b.published-a.published);if(!q&&sort==='new')items=freshDiverseProducts(items)""")
needle="function render(){const isFav=tab==='favorites';"
assert s.count(needle)==1
s=s.replace(needle,"""function freshDiverseProducts(items){
 // Balance categories within a recent time band, never put yesterday's
 // products ahead of recently checked offers merely for variety.
 const result=[];let group=[],start=0;
 for(const p of items){
  const time=p.checked||0;
  if(group.length&&start-time>300000){result.push(...diverseProducts(group));group=[]}
  if(!group.length)start=time;
  group.push(p);
 }
 if(group.length)result.push(...diverseProducts(group));
 return result;
}
"""+needle)
# Safari before 16.4 lacks lookbehind; this equivalent boundary is sufficient for .test().
s=s.replace("(?<![а-яa-z])(?:","(?:^|[^а-яa-z])(?:")
# Let the user distinguish the latest successful download from product timestamps.
needle="let lastAndroidFetch=0,lastFullArchive=0;"
assert s.count(needle)==1
s=s.replace(needle,needle+"let lastLiveReceived=0,lastLiveSource='';")
needle="function ingestAndroid(n){"
assert s.count(needle)==1
s=s.replace(needle,"function ingestAndroid(n,source='каталог'){")
needle=" lastAndroidFetch=Math.max(lastAndroidFetch,feedLatest(n));"
assert s.count(needle)==1
s=s.replace(needle,needle+"\n if(feedLatest(n)>=oldLatest){lastLiveReceived=Date.now();lastLiveSource=source;}")
# Run independent compact-feed polling even during a slow complete archive refresh.
a=s.index("let fastDirectBusy=false,fastDirectSignature='';")
b=s.index("setInterval(pollDirectCatalog,15000);",a)
s=s[:a]+"""let fastDirectBusy=false,fastDirectSignature='';
async function pollDirectCatalog(force=false){
 if((document.hidden&&!force)||fastDirectBusy)return;
 fastDirectBusy=true;
 try{
  const stamp='?t='+Date.now(),market=$('store').value;
  const name=market&&/^[A-Z_]+$/.test(market)?market:'all';
  const compact='live/'+name+'.json';
  const candidates=[
   [catalogRoot+compact+stamp,'прямая лента'],
   ['./data/'+compact+stamp,'резервная лента'],
   [catalogRoot+'android-catalog.json'+stamp,'Android'],
   ['./data/android-current.json'+stamp,'резервный каталог']
  ];
  let received=false;
  await Promise.all(candidates.map(async ([url,source])=>{
   try{
    const n=await fetchFeed(url,10000);
    if(!n.items.length)return;
    received=true;
    const signature=source+':'+n.items.length+':'+feedLatest(n);
    if(signature===fastDirectSignature)return;
    fastDirectSignature=signature;
    // A selected store may be older than another store; merge per product,
    // not by a global newest timestamp.
    ingestAndroid(n,source);
   }catch{}
  }));
  if(!received)androidSyncState='Нет связи с каталогом';
 }finally{fastDirectBusy=false;render()}
}
"""+s[b:]
needle="setInterval(pollDirectCatalog,15000);"
assert s.count(needle)==1
s=s.replace(needle,needle+"""
$('store').addEventListener('change',()=>pollDirectCatalog(true));
$('refresh').onclick=()=>{pollDirectCatalog(true);refresh(true);navigator.serviceWorker?.getRegistration().then(r=>r?.update()).catch(()=>{})};
""")
# Label last data receipt separately and surface stale product observations.
needle="+(androidSyncState?' · '+androidSyncState:'')"
assert s.count(needle)==1
s=s.replace(needle,needle+"+(lastLiveReceived?' · Получено '+date(lastLiveReceived):'')")
s=s.replace("Скидки · iOS 2.7","Скидки · iOS 2.8")
p.write_text(s)
html=Path("app/site/index.html")
z=html.read_text()
old='<option value="new">Новые товары</option>'
assert z.count(old)==1
html.write_text(z.replace(old,'<option value="new">Свежие предложения</option><option value="discovery">Новые товары</option>'))


# Minimize download, merge, storage and repaint work on slower iPhones/iPads.
s=p.read_text()
a=s.index("let fastDirectBusy=false,fastDirectSignature='';")
b=s.index("setInterval(pollDirectCatalog,15000);",a)
s=s[:a]+"""let fastDirectBusy=false,lastFallbackAt=0,lastApiAt=0;
const seenFeeds=new Map();
function feedSignature(n){
 let h=2166136261;
 for(const p of n.items){
  const v=[p.market,p.url,p.priceKind,p.priceCity,p.checked,p.published,p.price,p.before,p.title,p.photo].join('|');
  for(let i=0;i<v.length;i++)h=Math.imul(h^v.charCodeAt(i),16777619);
 }
 return n.items.length+':'+feedLatest(n)+':'+(h>>>0);
}
function acceptLive(n,key,source){
 if(!n?.items?.length)return false;
 const signature=feedSignature(n);
 if(seenFeeds.get(key)!==signature){seenFeeds.set(key,signature);ingestAndroid(n,source)}
 return true;
}
async function pollDirectCatalog(force=false){
 if((document.hidden&&!force)||fastDirectBusy)return;
 fastDirectBusy=true;
 try{
  const stamp='?t='+Date.now(),market=$('store').value;
  const name=market&&/^[A-Z_]+$/.test(market)?market:'all';
  const compact='live/'+name+'.json';
  let primary=null,received=false;
  try{
   primary=await fetchFeed(catalogRoot+compact+stamp,5000);
   received=acceptLive(primary,compact,'прямая лента');
  }catch{}
  const stale=!primary||Date.now()-feedLatest(primary)>90000;
  if((stale||force)&&Date.now()-lastFallbackAt>30000){
   lastFallbackAt=Date.now();
   const fallback=[
    ['./data/'+compact+stamp,'резервная лента',false],
    [catalogRoot+'android-catalog.json'+stamp,'Android',false],
    ['./data/android-current.json'+stamp,'резервный каталог',false]
   ];
   // Bypass a potentially stale raw CDN via GitHub's official API, at most
   // once per 90 seconds per open client, only when needed.
   if(stale&&Date.now()-lastApiAt>90000){lastApiAt=Date.now();fallback.push([catalogApi+compact+'?ref=main&t='+Date.now(),'GitHub API',true])}
   await Promise.all(fallback.map(async ([url,source,api])=>{
    try{const n=await fetchFeed(url,7000,api);if(acceptLive(n,source+':'+name,source))received=true}catch{}
   }));
  }
  if(!received)androidSyncState='Нет связи с каталогом';
 }finally{fastDirectBusy=false;render()}
}
"""+s[b:]
s=s.replace("setInterval(pollDirectCatalog,15000);","setInterval(pollDirectCatalog,10000);")
# Full archive work is no longer repeated every minute; the live feed is independent.
s=s.replace("if(!document.hidden)refresh()},60000)","if(!document.hidden)refresh()},180000)")
# Keep price history when an abbreviated live record arrives.
old="map.set(key,{...p,priceCity,photo:p.photo||old?.photo||''});"
assert s.count(old)==1
s=s.replace(old,"map.set(key,{...p,priceCity,photo:p.photo||old?.photo||'',history:Array.isArray(p.history)&&p.history.length?p.history:old?.history||[]});")
# Batch synchronous localStorage writes instead of repeating them for every source.
old=" save('skidki.android.catalog.v1',androidFeed);\n publishCatalog();\n return feedLatest(n)>=oldLatest;"
assert s.count(old)==1
s=s.replace(old," queueCatalogSave();\n publishCatalog();\n return feedLatest(n)>=oldLatest;")
old="function ingestAndroid(n,source='каталог'){"
assert s.count(old)==1
s=s.replace(old,"""let catalogSaveTimer=0;
function flushCatalogSave(){if(catalogSaveTimer)clearTimeout(catalogSaveTimer);catalogSaveTimer=0;save('skidki.android.catalog.v1',androidFeed)}
function queueCatalogSave(){if(!catalogSaveTimer)catalogSaveTimer=setTimeout(flushCatalogSave,1800)}
window.addEventListener('pagehide',()=>{if(catalogSaveTimer)flushCatalogSave()});
"""+old)
# Do not recreate cards and reload their images on every poll if nothing visible changed.
old="$('offers').replaceChildren(...items.slice(0,limit).map(card));"
assert s.count(old)==1
s=s.replace(old,"paintOfferCards(items);")
old="function render(){const isFav=tab==='favorites';"
assert s.count(old)==1
s=s.replace(old,"""let lastPaintKey='';
function paintOfferCards(items){
 const visible=items.slice(0,limit);
 const key=JSON.stringify([tab,...visible.map(p=>[p.key,p.title,p.price,p.before,p.discount,p.checked,p.photo,p.priceKind,p.priceCity,!!favorites[p.key],p.history?.length||0])]);
 if(visible.length&&key===lastPaintKey)return;
 lastPaintKey=key;
 $('offers').replaceChildren(...visible.map(card));
}
"""+old)
s=s.replace("Скидки · iOS 2.8","Скидки · iOS 2.9")
p.write_text(s)
