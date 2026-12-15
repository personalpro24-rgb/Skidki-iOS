import json,time,os
from pathlib import Path
now=int(time.time()*1000)
rows={}
for name in ('android-archive.json','android-catalog.json'):
    p=Path(name)
    if not p.exists():continue
    for x in json.loads(p.read_text()).get('items',[]):
        if not isinstance(x,dict) or not x.get('market') or not x.get('url') or not isinstance(x.get('checked'),(int,float)) or not isinstance(x.get('price'),(int,float)):continue
        if not now-7*86400000<=x['checked']<=now+300000 or not 0<x['price']<1e9:continue
        if x['market'] in ('BRISTOL','KB'):continue
        k=tuple(x.get(f,'') for f in ('market','url','priceKind','priceCity'))
        old=rows.get(k,{})
        if x['checked']>=old.get('checked',0):
            x=dict(x,photo=x.get('photo') or old.get('photo',''))
            x['history']=x.get('history',[])[-12:]
            rows[k]=x
items=sorted(rows.values(),key=lambda x:x['checked'],reverse=True)[:5000]
Path('android-archive.json').write_text(json.dumps({'items':items,'updated':max((x['checked'] for x in items),default=0)},ensure_ascii=False,separators=(',',':')))
print('Accumulated Android products:',len(items))

# Compact live feeds omit long price histories; archive retains them.
live=Path('live');live.mkdir(exist_ok=True)
groups={}
for x in items:
    row={k:v for k,v in x.items() if k!='history'}
    groups.setdefault(x['market'],[]).append(row)
def write_live(name,products):
    if not name or not all(c.isupper() or c=='_' for c in name) and name!='all':return
    path=live/(name+'.json')
    path.write_text(json.dumps({'items':products,'updated':max((p['checked'] for p in products),default=0)},ensure_ascii=False,separators=(',',':')))
for name,products in groups.items():write_live(name,products[:400])
write_live('all',sorted((p for group in groups.values() for p in group[:80]),key=lambda p:p['checked'],reverse=True))
