#!/usr/bin/env bash
# Safely store your UNC AI Gateway key in .env (input is hidden; nothing is echoed or logged).
# Usage (from DATA790_Milestone2/):  bash scripts/set_api_key.sh
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] || cp .env.example .env

printf "Paste your UNC_AI_API_KEY (input hidden), then press Enter: "
read -rs KEY
echo
[ -n "$KEY" ] || { echo "No key entered; .env unchanged." >&2; exit 1; }

# Pass the key via the environment (not argv) so it never shows up in `ps`.
KEY="$KEY" python3 - <<'PY'
import os, pathlib
p = pathlib.Path(".env")
lines = p.read_text().splitlines()
out, done = [], False
for line in lines:
    if line.startswith("UNC_AI_API_KEY="):
        out.append("UNC_AI_API_KEY=" + os.environ["KEY"]); done = True
    else:
        out.append(line)
if not done:
    out.append("UNC_AI_API_KEY=" + os.environ["KEY"])
p.write_text("\n".join(out) + "\n")
PY

chmod 600 .env
unset KEY
echo "Saved to .env (permissions 600). .env is git-ignored; never commit or share it."
