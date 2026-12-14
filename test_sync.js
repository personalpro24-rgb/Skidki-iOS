// Merge only public product records, retaining the newest observed price.
const androidDomains={OZON:'ozon.ru',WB:'wildberries.ru',YANDEX:'market.yandex.ru',DETMIR:'detmir.ru',GLOBUS:'s-globus.ru',PYATEROCHKA:'5ka.ru',MAGNIT:'magnit.ru',FIXPRICE:'fix-price.com',GALAMART:'galamart.ru',MAGNIT_COSMETIC:'magnit.ru',MAXI:'maxi-retail.ru',ZDRAVCITY:'zdravcity.ru',APTEKA:'apteka.ru',BRISTOL:'bristol.ru',KB:'krasnoeibeloe.ru'};
function mergeAndroidCatalog(base, feed, now=Date.now()){
 const day=86400000, map=new Map(base.items.map(p=>[p.key,p])), sources={...base.sources}, counts={};
 if(!feed||!Array.isArray(feed.items))return base;
 for(const p of feed.items){
  if(!p||typeof p!=='object'||!Object.hasOwn(androidDomains,p.market)||typeof p.title!=='string'||!p.title.trim()||typeof p.price!=='number'||!Number.isFinite(p.price)||p.price<=0||p.price>=1e9)continue;
  if(!Number.isFinite(p.checked)||p.checked>now+300000||p.checked<now-7*day)continue;
  let u;try{u=new URL(p.url);const d=androidDomains[p.market];if(u.protocol!=='https:'||u.username||u.password||u.port||(u.hostname!==d&&!u.hostname.endsWith('.'+d)))continue;u.search='';u.hash=''}catch{continue}
  const kind=typeof p.priceKind==='string'?p.priceKind.slice(0,40):'',city=typeof p.priceCity==='string'?p.priceCity.slice(0,80):'', key=[p.market,u.href,kind,city].join('|');
  const old=map.get(key), before=Number.isFinite(p.before)&&p.before>p.price?p.before:0;
  const discount=before?Math.round(100*(1-p.price/before)):Number.isInteger(p.discount)&&p.discount>=0&&p.discount<=99?p.discount:0;
  if(discount>99||(['WB','DETMIR'].includes(p.market)&&discount<30))continue;
  const history=new Map();for(const a of [...(Array.isArray(old?.history)?old.history:[]),...(Array.isArray(p.history)?p.history:[]),[p.checked,p.price]])if(Array.isArray(a)&&Number.isFinite(a[0])&&a[0]>=now-90*day&&a[0]<=now+300000&&Number.isFinite(a[1])&&a[1]>0&&a[1]<1e9)history.set(a[0],a[1]);
  const observed={key,market:p.market,title:p.title.trim().slice(0,300),url:u.href,photo:safeURL(p.photo),price:p.price,before,discount,priceKind:kind,priceCity:city,published:Number.isFinite(p.published)&&p.published>0&&p.published<=p.checked?p.published:p.checked,checked:p.checked};
  map.set(key,{...(!old||p.checked>=old.checked?observed:old),history:[...history.entries()].sort((a,b)=>a[0]-b[0]).slice(-90)});
  counts[p.market]=(counts[p.market]||0)+1;
 }
 for(const [market,n] of Object.entries(counts))sources[market]={...sources[market],ok:true,count:[...map.values()].filter(p=>p.market===market).length,android:n,reason:''};
 const updated=Math.max(base.updated||0,...[...map.values()].map(p=>p.checked||0));
 return {...base,items:[...map.values()],sources,updated:updated||null};
}
async function loadAndroidCatalog(){
 try{
  const url='https://raw.githubusercontent.com/personalpro24-rgb/Skidki-iOS/main/android-catalog.json';
  const r=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(8000)});
  if(!r.ok)return null;
  const n=await r.json();if(!Array.isArray(n.items)||n.items.length>10000)return null;
  save('skidki.android.catalog.v1',n);return n;
 }catch{return safeParse('skidki.android.catalog.v1',null)}
}

function safeURL(x){try{return new URL(x).protocol==='https:'?x:''}catch{return ''}}
const t=1800000000000;
const b={items:[],sources:{WB:{ok:false}},updated:0};
const p={market:'WB',title:'Товар',url:'https://www.wildberries.ru/catalog/123/detail.aspx?abc=1',price:100,before:200,checked:t,history:[[t-1000,150]]};
const x=mergeAndroidCatalog(b,{items:[p,{...p,url:'https://example.com/a'},{...p,checked:t-8*86400000}]},t);
if(x.items.length!==1||x.items[0].discount!==50||x.items[0].history.length!==2||!x.sources.WB.ok)throw Error('merge test');
const y=mergeAndroidCatalog(x,{items:[{...p,checked:t-1000,price:150}]},t);
if(y.items[0].price!==100)throw Error('newest price test');

const z=mergeAndroidCatalog(x,{items:[{...p,market:'OZON',url:'https://www.ozon.ru/product/test-123/',checked:t+100}]},t+100);
if(z.items.length!==2||!z.items.some(p=>p.market==='WB'))throw Error('partial snapshot must not remove other markets');
