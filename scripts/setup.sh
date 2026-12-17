#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p .runtime
if [[ ! -x .runtime/uv ]]; then
python3 - <<'PY'
import hashlib, urllib.request, json, zipfile, io, pathlib
def get(url):
    return urllib.request.urlopen(url,timeout=60).read()
files=json.loads(get('https://pypi.org/pypi/uv/0.11.15/json'))['urls']
item=next(x for x in files if 'manylinux' in x['filename'] and 'x86_64' in x['filename'])
data=get(item['url'])
if hashlib.sha256(data).hexdigest()!=item['digests']['sha256']:
    raise SystemExit('uv checksum mismatch')
z=zipfile.ZipFile(io.BytesIO(data))
p=pathlib.Path('.runtime/uv')
p.write_bytes(z.read(next(s for s in z.namelist() if s.endswith('/scripts/uv') or s.endswith('/bin/uv'))))
p.chmod(0o700)
PY
fi
export UV_CONCURRENT_DOWNLOADS=3 UV_CONCURRENT_BUILDS=1 UV_CACHE_DIR="$PWD/.runtime/cache"
[[ -x .venv/bin/python ]] || .runtime/uv venv -p /usr/bin/python3.12 .venv
if [[ -f requirements.lock ]]; then
  .runtime/uv pip install --python .venv/bin/python -r requirements.lock
else
  .runtime/uv pip install --python .venv/bin/python 'apache-superset==6.0.0' 'psycopg2-binary==2.9.11' 'gunicorn==23.0.0' 'marshmallow<4' 'pillow' 'setuptools<81' 'rich'
fi
.runtime/uv pip check --python .venv/bin/python
.runtime/uv pip freeze --python .venv/bin/python > .runtime/freeze.txt
