import csv, json, subprocess, sys
from pathlib import Path
from decimal import Decimal
import tempfile, filecmp, os

def check(ok, message):
    if not ok:
        raise SystemExit('FAIL - '+message)

def sql(name):
    return Path('sql',name+'.sql').read_text().strip()

def row(r):
    day, zone, pax, dist, cents, vendor, start, end = r
    return day, int(zone), Decimal(pax).normalize(), Decimal(dist).normalize(), int(cents), int(vendor), start, end

tmp=tempfile.TemporaryDirectory()
def sorted_rows(rows,name):
    p=Path(tmp.name,name)
    with p.open('w') as stream:
        writer=csv.writer(stream)
        n=0
        for r in rows:
            writer.writerow(row(r))
            n+=1
    subprocess.run(['sort','-S','2M','--parallel=1','-T',tmp.name,'-o',p,p],
                   env={**os.environ,'LC_ALL':'C'},check=True)
    return n

raw=Path(sys.argv[1] if len(sys.argv)>1 else '/srv/gpfdist/taxi_small.csv')
columns='pickup_day,pickup_zone_id,passenger_count,trip_distance,amount_cents,vendor_id,pickup_at,dropoff_at'
with raw.open(newline='') as f:
    src=csv.reader(f,strict=True)
    check(next(src)==columns.split(','),'unexpected CSV header')
    n=sorted_rows(src,'raw')
check(n==100000 and raw.stat().st_size==7063247,'source size or count differs from HW6')
dataset=sql('01_dataset')
queries=(sql('03_validation')+'\n'+sql('02_analysis').replace('$dataset',dataset)).split(';')
parts=['BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;']
for s in queries:
    if s.strip():
        parts.append('SELECT coalesce(jsonb_agg(r), \'[]\'::jsonb) FROM (\n'+s+'\n) r;')
parts += ['COPY ('+sql('04_extract').replace('$dataset',dataset)+') TO STDOUT CSV;',
          "SELECT 'END_EXTRACT';",
          'COPY (SELECT '+columns+' FROM team22.team22_taxi) TO STDOUT CSV;', 'COMMIT;']
cmd=['psql','-XwqAt','-v','ON_ERROR_STOP=1','-h','team-05-nn','-U','team22','-d','idp']
names='db segments totals join daily_check boroughs zones vendors hours days'.split()
with tempfile.TemporaryFile(mode='w+') as output:
    subprocess.run(cmd,input='\n'.join(parts),text=True,stdout=output,check=True)
    output.seek(0)
    result={k:json.loads(next(output)) for k in names}
    extract=Path(tmp.name,'extract')
    with extract.open('w') as stream:
        for line in output:
            if line.strip()=='END_EXTRACT':
                break
            stream.write(line)
    check(sorted_rows(csv.reader(output),'db')==n,'database row count')
check(filecmp.cmp(Path(tmp.name,'raw'),Path(tmp.name,'db'),shallow=False),'CSV and DB rows differ')
result['source']=dict(rows=n,bytes=raw.stat().st_size)
db=result['db'][0]
check(db['current_user']=='team22' and db['current_database']=='idp' and 'Cloudberry' in db['version'],'wrong database')
check(db['fact_key']=='DISTRIBUTED BY (pickup_zone_id)' and db['zone_key']=='DISTRIBUTED BY (location_id)','distribution policy')
check(db['fact_bytes']>0 and db['daily_bytes']>0,'empty relations')
sizes=[r['trips'] for r in result['segments']]
check(len(sizes)>=2 and sum(sizes)==n and min(sizes)>0 and max(sizes)<2*min(sizes),'empty segment or skew >= 2')
t=result['totals'][0]
check(t['trips']==n and t['zones']>=len(sizes) and t['cents']==300438042,'HW6 totals')
check(result['join']==[dict(matches=n,missing=0)],'join dropped or multiplied trips')
check(result['daily_check']==[dict(differences=0)],'daily table out of sync')
for group in ('boroughs','vendors','hours','days'):
    items=result[group]
    check(sum(r.get('trips',r.get('trip_count')) for r in items)==n and sum(r['cents'] for r in items)==t['cents'],group+' totals')
check(len(result['hours'])==24 and len(result['zones'])==10 and result['zones'][0]['trips']>0,'empty chart data')
dest=Path('results/sql.json')
dest.parent.mkdir(exist_ok=True)
dest.with_suffix('.tmp').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
dest.with_suffix('.tmp').replace(dest)
import shutil
cache=Path('.runtime')
cache.mkdir(mode=0o700,exist_ok=True)
shutil.copyfile(extract,cache/'trips.tmp')
(cache/'trips.tmp').replace(cache/'trips.csv')
print('PASS',result['source'],t,'segments',sizes,'bytes',db['fact_bytes'],db['daily_bytes'])
