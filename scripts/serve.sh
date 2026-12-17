#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export SUPERSET_HOME="$PWD/.runtime" SUPERSET_CONFIG_PATH="$PWD/scripts/superset_config.py"
export FLASK_APP=superset OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MALLOC_ARENA_MAX=2
export PATH="$PWD/.venv/bin:$PATH"
mkdir -p .runtime
python3 scripts/prepare.py
if [[ ! -x .venv/bin/superset ]]; then
    bash scripts/setup.sh
fi
if [[ ! -e .runtime/initialized ]]; then
    superset db upgrade >.runtime/migration.log 2>&1
    superset init >.runtime/init.log 2>&1
    touch .runtime/initialized
fi
python scripts/dashboard.py
if [[ -f .runtime/gunicorn.pid ]] && kill -0 "$(cat .runtime/gunicorn.pid)" 2>/dev/null; then
    curl -fsS http://127.0.0.1:18122/health
    exit 0
fi
nice -n 10 gunicorn --daemon --pid "$PWD/.runtime/gunicorn.pid" --bind 127.0.0.1:18122 \
  --workers 1 --threads 2 --timeout 120 --error-logfile "$PWD/.runtime/gunicorn.log" 'superset.app:create_app()'
for i in {1..60}; do
    if curl -fsS http://127.0.0.1:18122/health 2>/dev/null | grep -q OK; then
        echo 'Superset ready on 127.0.0.1:18122'
        exit 0
    fi
    sleep 2
done
echo "Check .runtime/gunicorn.log" >&2
exit 1
