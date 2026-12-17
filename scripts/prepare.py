import csv, json, sqlite3, os, secrets
from pathlib import Path
from decimal import Decimal
folder=Path('.runtime').resolve()
folder.mkdir(exist_ok=True,mode=0o700)
for name in ['secret','password']:
    path=folder/name
    if not path.exists():
        with path.open('x') as out:
            os.chmod(path,0o600)
            out.write(secrets.token_urlsafe(42)+'\n')
ref=json.loads(Path('results/sql.json').read_text())
tmp=folder/'taxi.new'
db=sqlite3.connect(tmp)
db.execute('DROP TABLE IF EXISTS trips')
db.execute("""CREATE TABLE trips(pickup_day DATE, hour_label TEXT, borough TEXT,
 zone_name TEXT, zone_id INTEGER, vendor TEXT, trips INTEGER, cents INTEGER, miles REAL)""")
with (folder/'trips.csv').open() as f:
    db.executemany('INSERT INTO trips VALUES (?,?,?,?,?,?,?,?,?)',
        ((d,h.zfill(2),b,z,int(i),v,int(n),int(c),float(m))
         for d,h,b,z,i,v,n,c,m in csv.reader(f)))
def verify(ok,reason):
    if not ok:
        raise SystemExit('FAIL - '+reason)
n,c,m=db.execute('SELECT sum(trips),sum(cents),sum(miles)/sum(trips) FROM trips').fetchone()
t=ref['totals'][0]
verify((n,c,round(m,6))==(t['trips'],t['cents'],t['avg_distance']),'KPIs')
for group,field,key in [('hours','hour_label','pickup_hour'),('boroughs','borough','borough'),
                        ('vendors','vendor','vendor'),('days','pickup_day','pickup_day')]:
    rows=db.execute(f'SELECT {field},sum(trips),sum(cents) FROM trips GROUP BY 1')
    actual={(int(k) if group=='hours' else k,a,b) for k,a,b in rows}
    expected={(x[key],x.get('trips',x.get('trip_count')),x['cents']) for x in ref[group]}
    verify(actual==expected,group)
top=db.execute('SELECT zone_id,zone_name,borough,sum(trips) AS n FROM trips GROUP BY 1,2,3 ORDER BY n DESC,1 LIMIT 10').fetchall()
verify(top==[(x['pickup_zone_id'],x['zone_name'],x['borough'],x['trips']) for x in ref['zones']],'zones')
db.commit()
db.close()
tmp.replace(folder/'taxi.db')
print('PASS - SQLite snapshot',n,c,round(m,6))
