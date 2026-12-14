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
        page.goto(url,wait_until='domcontentloaded')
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
        assert not errors,errors
        print('Location, stores, city persistence and page runtime verified')
        browser.close()
finally:
    server.shutdown()
