#!/usr/bin/env bash
# Update one machine row in STATE.json and commit + push (pull --rebase).
# Examples:
#   ./state.sh set --machine linux --name buffy-linux --doing "working on job 9"
#   ./state.sh queue --machine linux --id q-7 --state doing
#   ./state.sh sync --machine linux --name buffy-linux
set -u
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if command -v python3 >/dev/null 2>&1; then
  PY=python3
else
  PY=python
fi
exec "$PY" "$DIR/fleet_state.py" "$@"
