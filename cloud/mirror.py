import json, urllib.request, urllib.parse, time
from pathlib import Path
base='https://skidki-catalog.personalpro24.workers.dev'
DAY=86400000
now=int(time.time()*1000)
p=Path('cloud-catalog.json')
def get(path):
    req=urllib.request.Request(base+path,headers={'User-Agent':'SkidkiCatalogMirror/1.0 (+https://personalpro24-rgb.github.io/Skidki-iOS/)','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=20) as r:
        return json.load(r)
def valid(row):
    return isinstance(row,dict) and isinstance(row.get('key'),str) and isinstance(row.get('checked'),(int,float)) and now-7*DAY<=row['checked']<=now+60000
try:
    previous=json.loads(p.read_text())
    if not isinstance(previous.get('items'),list):raise ValueError('Invalid previous catalog')
except (OSError,ValueError,TypeError):
    previous={}
full=not previous.get('full_scan_at') or now-previous['full_scan_at']>=3600000 or not previous.get('mirrored_at')
# Keep the five-minute schedule; only read recent pages between full hourly reconciliations.
# Overlap 15 minutes; the hourly full scan catches delayed observations.
cutoff=now-7*DAY if full else max(now-7*DAY,previous['mirrored_at']-900000)
items={} if full else {row['key']:row for row in previous['items'] if valid(row)}
cursor=None
pages=0
for _ in range(50):
    q={'limit':100}
    if cursor:q['cursor']=cursor
    page=get('/catalog?'+urllib.parse.urlencode(q))
    pages+=1
    rows=page['items']
    if not isinstance(rows,list) or len(rows)>100:raise ValueError('Invalid catalog')
    for row in rows:
        if valid(row):
            old=items.get(row['key'])
            if not old or row['checked']>=old['checked']:items[row['key']]=row
    nxt=page.get('next')
    if not nxt or (not full and any(valid(row) and row['checked']<cutoff for row in rows)):break
    if nxt==cursor:raise ValueError('Repeated cursor')
    cursor=nxt
ordered=sorted(items.values(),key=lambda row:(row['checked'],row.get('id','')),reverse=True)[:5000]
data={'items':ordered,'updated':max((x['checked'] for x in ordered),default=0),'mirrored_at':now,'full_scan_at':now if full else previous['full_scan_at']}
tmp=p.with_suffix('.tmp')
tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
tmp.replace(p)
print('Cloud products:',len(ordered),'pages:',pages,'mode:','full' if full else 'incremental')
