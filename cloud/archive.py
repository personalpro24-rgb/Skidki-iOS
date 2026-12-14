import json, subprocess, time
from pathlib import Path
archive=Path('android-archive.json')
now=int(time.time()*1000)
cutoff=now-7*86400000
rows={}
def merge(data):
    for p in data.get('items',[]):
        if not isinstance(p,dict):continue
        checked=p.get('checked')
        if not isinstance(checked,(int,float)) or not cutoff<=checked<=now+300000:continue
        if not isinstance(p.get('price'),(int,float)) or not 0<p['price']<1e9:continue
        if not p.get('market') or not p.get('url'):continue
        k=tuple(str(p.get(x) or '') for x in ('market','url','priceKind','priceCity'))
        old=rows.get(k)
        if old is None or checked>=old['checked']:
            row=dict(p)
            row['photo']=p.get('photo') or (old or {}).get('photo','')
            history={}
            for point in (old or {}).get('history',[])+p.get('history',[])+[[checked,p['price']]]:
                if isinstance(point,list) and len(point)==2 and isinstance(point[0],(int,float)) and isinstance(point[1],(int,float)):
                    history[point[0]]=point[1]
            row['history']=sorted(history.items())[-12:]
            rows[k]=row
if archive.exists():merge(json.loads(archive.read_text()))
# Recover snapshots even when the last queued run was skipped by concurrency.
revs=subprocess.check_output(['git','log','-40','--format=%H','--','android-catalog.json'],text=True).splitlines()
for rev in reversed(revs):
    merge(json.loads(subprocess.check_output(['git','show',rev+':android-catalog.json'])))
if Path('android-catalog.json').exists():merge(json.loads(Path('android-catalog.json').read_text()))
items=sorted(rows.values(),key=lambda p:p['checked'],reverse=True)[:5000]
archive.write_text(json.dumps({'items':items,'updated':max((p['checked'] for p in items),default=0)},ensure_ascii=False,separators=(',',':'))+'\n')
print('Accumulated Android products:',len(items))
