from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(Path('app/site').resolve())))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        context=browser.new_context(geolocation={'latitude':58.6035,'longitude':49.6679,'accuracy':30},permissions=['geolocation'],service_workers='block',viewport={'width':390,'height':844})
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.route('https://**/*',lambda route: route.abort())
        page.add_init_script("""(() => {
          const fetchNow=window.fetch.bind(window);
          window.fetch=(...args)=>{const u=String(args[0]);if(u.includes('catalog.json')||u.includes('android-archive.json')||u.includes('workers.dev'))return new Promise((resolve,reject)=>setTimeout(()=>fetchNow(...args).then(resolve,reject),5000));return fetchNow(...args)};
        })()""")
        page.goto(url,wait_until='domcontentloaded')
        page.locator('#offers .card').first.wait_for(state='visible',timeout=2000)
        assert page.evaluate('loading')==True, 'Catalog must render while network is still pending'
        print('Startup products render before slow network response')
        locate=page.get_by_role('button',name='Моё местоположение',exact=False)
        locate.wait_for(state='visible',timeout=8000)
        locate.click()
        page.wait_for_function("document.querySelector('.android-city-filter input').value==='Киров'",timeout=8000)
        assert page.locator('#store option[value=LENTA]').count()==1
        assert page.locator('#store option[value=PEREKRESTOK]').count()==1
        assert page.locator('#store option[value=METRO]').count()==1
        assert page.locator('#store option[value=BRISTOL]').count()==0
        assert page.evaluate("JSON.parse(localStorage.getItem('skidki.city.v1'))")=='Киров'
        page.reload(wait_until='domcontentloaded')
        page.wait_for_function("document.querySelector('.android-city-filter input')?.value==='Киров'",timeout=8000)
        # Simulate iOS unable to reach raw GitHub; same-origin feed must still update.
        page.unroute('https://**/*')
        page.route('https://**/*',lambda route: route.abort())
        page.evaluate("window.fetch=window.__originalFetch || window.fetch")
        page.route('**/data/android-current.json*',lambda route: route.fulfill(json={'items':[{'market':'WB','title':'Тест обновления каталога','url':'https://www.wildberries.ru/catalog/999999999/detail.aspx','price':123,'before':246,'checked':__import__('time').time_ns()//1000000,'priceCity':''}]}))
        page.evaluate("pollDirectCatalog()")
        page.wait_for_function("data.items.some(p=>p.title==='Тест обновления каталога')",timeout=12000)
        # A rechecked product must surface even when it was first found yesterday.
        page.evaluate("""() => {
          const now=Date.now();
          const item={market:'WB',title:'Свежая контрольная карточка',url:'https://www.wildberries.ru/catalog/999999998/detail.aspx',price:199,before:398,checked:now+1000,published:now-86400000,priceCity:''};
          ingestAndroid({items:[item]},'test');
          $('store').value='WB';$('sort').value='new';$('search').value='';limit=30;
          rebuildCatalog();render();
        }""")
        page.locator('#offers .card').first.get_by_text('Свежая контрольная карточка',exact=True).wait_for(timeout=3000)
        page.evaluate("window.__sameCard=document.querySelector('#offers .card');render()")
        assert page.evaluate("window.__sameCard===document.querySelector('#offers .card')"), 'Unchanged feed must not recreate cards'
        assert not errors,errors
        print('Location, stores, city persistence and page runtime verified')
        browser.close()
        webkit=p.webkit.launch()
        wp=webkit.new_page(viewport={'width':390,'height':844})
        we=[]
        wp.on('pageerror',lambda e: we.append(str(e)))
        wp.route('https://**/*',lambda route: route.abort())
        wp.goto(url,wait_until='domcontentloaded')
        wp.locator('#offers .card').first.wait_for(state='visible',timeout=8000)
        wp.get_by_role('button',name='Моё местоположение',exact=False).wait_for(state='visible')
        assert not we,we
        print('WebKit startup and catalog cards verified')
        webkit.close()
finally:
    server.shutdown()
