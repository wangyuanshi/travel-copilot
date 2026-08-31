#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/bin:$PATH"

python3 -m uvicorn app.main:app --app-dir "$ROOT/gateway" --host 0.0.0.0 --port 18766 &
GW_PID=$!
trap 'kill $GW_PID 2>/dev/null || true' EXIT

cd "$ROOT/web"
npx next dev --hostname 0.0.0.0 --port 43123
