from pathlib import Path
import requests,json
base='http://127.0.0.1:18122/api/v1'
session=requests.Session()
session.trust_env=False
def get(path):
    r=session.get(base+path,timeout=25)
    r.raise_for_status()
    return r.json()['result']
login=session.post(base+'/security/login',json=dict(username='user22',provider='db',
                   password=Path('.runtime/password').read_text().strip()),timeout=20)
login.raise_for_status()
session.headers['Authorization']='Bearer '+login.json()['access_token']
ids=json.loads(Path('.runtime/ids.json').read_text())
d=get('/dashboard/user22-nyc-taxi')
charts=get('/dashboard/user22-nyc-taxi/charts')
f=json.loads(d['json_metadata'])['native_filter_configuration']
if not (d['published'] and d['dashboard_title']=='user22' and d['id']==ids['dashboard']
        and sorted(c['id'] for c in charts)==sorted(ids['charts']) and len(charts)==7 and len(f)==2):
    raise SystemExit('FAIL — dashboard metadata')
print('PASS — published user22, 7 charts, 2 filters')
