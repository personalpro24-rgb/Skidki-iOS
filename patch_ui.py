from pathlib import Path
p=Path("app/site/app.js")
s=p.read_text()
old="if(!items.length)$('offers').append(el('div','empty',isFav?'Добавляйте товары кнопкой «Следить».':data.updated?'Нет товаров по выбранным условиям.':'Каталог ещё не загружен. После первого успешного сбора здесь появятся реальные товары.'));"
new="""if(!items.length){
 const market=$('store').value,st=data.sources?.[market],box=el('div','empty');
 const blocked=!isFav&&market&&st&&!st.ok;
 box.append(el('p','',isFav?'Добавляйте товары кнопкой «Следить».':blocked?'Магазин не передал свежий каталог. Товары временно недоступны.':data.updated?'Нет товаров по выбранным условиям.':'Каталог ещё не загружен.'));
 if(!isFav){
  const all=el('button','follow','Все доступные товары');
  all.onclick=()=>{$('store').value='';$('search').value='';$('max').value='';limit=30;render()};box.append(all);
  const links={OZON:'https://www.ozon.ru/',WB:'https://www.wildberries.ru/',YANDEX:'https://market.yandex.ru/',PYATEROCHKA:'https://5ka.ru/special_offers/',BRISTOL:'https://bristol.ru/',KB:'https://krasnoeibeloe.ru/'};
  if(blocked&&links[market]){const a=el('a','primary','Открыть '+label(market));a.href=links[market];a.target='_blank';a.rel='noopener noreferrer';box.append(a)}
 }
 $('offers').append(box)
}"""
assert s.count(old)==1
s=s.replace(old,new)
old="document.querySelectorAll('.stores button').forEach(b=>b.classList.toggle('selected',b.dataset.market===$('store').value))"
new="""document.querySelectorAll('.stores button').forEach(b=>{
 const id=b.dataset.market,n=data.items.filter(p=>p.market===id).length,st=data.sources?.[id];
 b.classList.toggle('selected',id===$('store').value);
 b.querySelector('span').textContent=label(id)+(data.updated?' · '+n:'');
 b.title=st&&!st.ok?'Нет свежих данных':n+' товаров'
})"""
assert s.count(old)==1
s=s.replace(old,new).replace('Скидки · iOS 1.0','Скидки · iOS 1.1')
p.write_text(s)
css=Path("app/site/style.css")
with css.open("a") as f:f.write("\n.empty .follow,.empty .primary{display:inline-block;margin:8px 4px;min-height:44px;padding:12px;border-radius:12px;text-decoration:none}.empty p{margin:0 0 8px}\n")
