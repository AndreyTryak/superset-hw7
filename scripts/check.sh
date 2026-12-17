#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
source /usr/cloudberry-db/cloudberry-env.sh
set -u
export PGCONNECT_TIMEOUT=8 PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=60000"
exec /usr/bin/python3 scripts/validate.py "$@"
