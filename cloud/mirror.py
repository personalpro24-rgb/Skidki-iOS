import json, urllib.request, urllib.parse, time
from pathlib import Path
base='https://skidki-catalog.personalpro24.workers.dev'
def get(path):
    req=urllib.request.Request(base+path,headers={'User-Agent':'SkidkiCatalogMirror/1.0 (+https://personalpro24-rgb.github.io/Skidki-iOS/)','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=20) as r:
        return json.load(r)
print('Health:',get('/health'))
items={}
cursor=None
for _ in range(50):
    q={'limit':100}
    if cursor:q['cursor']=cursor
    page=get('/catalog?'+urllib.parse.urlencode(q))
    rows=page['items']
    if not isinstance(rows,list) or len(rows)>100:raise ValueError('Invalid catalog')
    for p in rows:
        if isinstance(p,dict) and isinstance(p.get('key'),str) and isinstance(p.get('checked'),(int,float)):
            items[p['key']]=p
    nxt=page.get('next')
    if not nxt:break
    if nxt==cursor:raise ValueError('Repeated cursor')
    cursor=nxt
p=Path('cloud-catalog.json')
data={'items':list(items.values()),'updated':max((x['checked'] for x in items.values()),default=0)}
p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
print('Cloud products:',len(items))
