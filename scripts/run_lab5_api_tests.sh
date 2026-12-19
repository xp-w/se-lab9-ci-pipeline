#!/usr/bin/env bash
# Start the real lab5 Flask app on loopback, wait until it answers, execute the
# contract tests, and always stop the server. No failure is swallowed here.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
log="${RUNNER_TEMP:-/tmp}/lab5-api-server.log"

python lab5/app/api.py >"$log" 2>&1 &
api_pid=$!
cleanup() {
  kill "$api_pid" 2>/dev/null || true
  wait "$api_pid" 2>/dev/null || true
}
trap cleanup EXIT

ready=0
for _ in $(seq 1 40); do
  if curl --fail --silent --show-error http://127.0.0.1:5050/api/products >/dev/null 2>&1; then
    ready=1
    break
  fi
  if ! kill -0 "$api_pid" 2>/dev/null; then
    echo "lab5 API process exited before becoming ready"
    cat "$log"
    exit 1
  fi
  sleep 0.25
done

if [ "$ready" -ne 1 ]; then
  echo "lab5 API did not become ready at 127.0.0.1:5050"
  cat "$log"
  exit 1
fi

echo "lab5 API ready (pid=$api_pid); running contract tests"
python -m pytest -o addopts= -q lab5/tests/test_api.py
