#!/usr/bin/env bash
# Prepare, but NEVER push, a clean copy of the project for its GitHub repository.
#   bash scripts/prepare_publish.sh [TARGET_DIR]        (default: ~/data790-milestone1-publish)
# 1. clones the GitHub repo into TARGET_DIR (or fast-forwards an existing clone)
# 2. mirrors this project into it, leaving out .env, virtualenvs, caches and other junk
# 3. aborts if a .env file is present or if your real UNC key / JWT secret appears in any file
# 4. stages everything and shows what would change. You review, commit and push yourself.
set -euo pipefail
REPO_URL="${REPO_URL:-https://github.com/willmaticQAI/william-mcdonald-data790-milestone1.git}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"     # .../DATA790_Milestone2
SRC="$(cd "$HERE/.." && pwd)"                # project root (repo root on GitHub)
TARGET="${1:-$HOME/data790-milestone1-publish}"

if [ -d "$TARGET/.git" ]; then
  git -C "$TARGET" pull --ff-only
else
  git clone "$REPO_URL" "$TARGET"
fi

# File modes on external drives are unreliable; do not report mode-only changes.
git -C "$TARGET" config core.fileMode false

# Mirror: delete everything tracked (except .git and the GitHub-created LICENSE) so removals
# show up, then copy fresh.
find "$TARGET" -mindepth 1 -maxdepth 1 -not -name .git -not -name 'LICENSE*' -exec rm -rf {} +
tar -C "$SRC" \
  --exclude=.git --exclude=.env --exclude=.venv --exclude=venv --exclude=node_modules \
  --exclude=__pycache__ --exclude=.pytest_cache --exclude=.ipynb_checkpoints --exclude=.DS_Store \
  -cf - . | tar -C "$TARGET" -xf -

cd "$TARGET"
echo "== safety gates"
if find . -path ./.git -prune -o \( -name '.env' -o -name '.env.local' \) -print | grep -q .; then
  echo "ABORT: a .env file is in the publish copy" >&2; exit 1
fi
KEYFILE="$HERE/.env" TARGET="$TARGET" python3 - <<'PY'
import os, pathlib, re, sys
secrets = []
kf = pathlib.Path(os.environ["KEYFILE"])
if kf.exists():
    for line in kf.read_text(encoding="utf-8").splitlines():
        for name in ("UNC_AI_API_KEY", "JWT_SECRET", "APP_API_KEYS"):
            if line.startswith(name + "="):
                v = line.split("=", 1)[1].strip()
                if len(v) >= 8:
                    secrets.append((name, v.encode()))
bad = []
for p in pathlib.Path(os.environ["TARGET"]).rglob("*"):
    if ".git" in p.parts or not p.is_file():
        continue
    try:
        data = p.read_bytes()
    except OSError:
        continue
    for name, v in secrets:
        if v in data:
            bad.append((str(p), name))
if bad:
    print("ABORT: real secret values found in:", *bad, sep="\n  ", file=sys.stderr); sys.exit(1)
print(f"secret scan: clean ({len(secrets)} secret value(s) from .env checked)")
PY
git add -A
if git ls-files | grep -E '(^|/)\.env$' >/dev/null; then echo "ABORT: .env is staged" >&2; exit 1; fi
echo "no .env staged: OK"
echo
echo "== what would change (staged, NOT committed)"
git status --short | awk '{print $1}' | sort | uniq -c | sed 's/^/  /'
git status --short | head -40
echo
git diff --cached --stat | tail -1
echo
echo "Nothing was committed or pushed. The repository is PUBLIC; review the list above."
echo "To publish:   cd $TARGET && git commit -m 'Final project' && git push origin main"
