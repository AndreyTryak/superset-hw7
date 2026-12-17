#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export COPYFILE_DISABLE=1
mkdir -p results .runtime
db=(ssh -o StrictHostKeyChecking=yes -o BatchMode=yes)
bi=("${db[@]}")
if [[ -n ${HW7_KEY:-} ]]; then
    db+=(-o IdentitiesOnly=yes -i "$HW7_KEY")
    bi+=(-o IdentitiesOnly=yes -i "$HW7_KEY")
fi
[[ -z ${HW7_DB_SOCKET:-} ]] || db+=(-S "$HW7_DB_SOCKET")
[[ -z ${HW7_BI_SOCKET:-} ]] || bi+=(-S "$HW7_BI_SOCKET")
db+=(team22@171.22.73.82)
bi+=(team@2.59.80.29)
echo '1/3 - Verify Cloudberry and CSV'
tar -cf - sql scripts/check.sh scripts/validate.py .gitignore | "${db[@]}" '
  set -e
  umask 077
  mkdir -p hw7
  cd hw7
  tar -xf - --warning=no-unknown-keyword
  bash scripts/check.sh'
echo '2/3 - Fetch checked aggregate'
"${db[@]}" 'cd hw7 && tar -cf - results/sql.json .runtime/trips.csv' | tar -xf -
echo '3/3 - Build Superset on team-22-en'
tar -cf - scripts sql requirements.lock .gitignore results/sql.json .runtime/trips.csv | "${bi[@]}" '
  set -e
  umask 077
  mkdir -p hw7-andrey
  cd hw7-andrey
  tar -xf - --warning=no-unknown-keyword
  bash scripts/serve.sh
  .venv/bin/python scripts/health.py'
