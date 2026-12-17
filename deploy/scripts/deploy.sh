#!/usr/bin/env bash
# Deploy to the VM (docs/10 §5 step 7): copy the working tree over SSH, then build and start the prod
# compose there. No git on the server: you decide what is deployed by what is in your folder.
#
# Usage (from the repo root, after `make web-build`):
#   deploy/scripts/deploy.sh ubuntu@<vm-ip>            # or: make deploy HOST=ubuntu@<vm-ip>
#   REMOTE_DIR=brace deploy/scripts/deploy.sh ...      # folder in the remote home (default: brace)
#
# Never copied: .env files (deploy/.env lives only on the server), raw/processed data, caches, var/,
# node_modules, virtualenvs. The previous api image is kept as brace-api:prev for `make rollback`.
set -euo pipefail

HOST="${1:?usage: deploy.sh <user@host>}"
DIR="${REMOTE_DIR:-brace}"

[ -f apps/web/out/index.html ] || { echo "no apps/web/out: run 'make web-build' first" >&2; exit 1; }
[ -f data/index/meta.json ] || { echo "no data/index artifact" >&2; exit 1; }

EXCLUDES=(
  .git .env .venv node_modules __pycache__ .pytest_cache .ruff_cache .hypothesis .mypy_cache
  data/raw data/processed data/index/cache var eval/cache backups
  apps/web/.next apps/web/test-results apps/web/playwright-report
)

echo "==> copying the working tree to $HOST:$DIR"
if command -v rsync >/dev/null && ssh "$HOST" command -v rsync >/dev/null; then
  args=()
  for e in "${EXCLUDES[@]}"; do args+=("--exclude=$e"); done
  # --delete removes files you deleted locally; excluded paths (deploy/.env, backups/) are kept.
  rsync -az --delete "${args[@]}" ./ "$HOST:$DIR/"
else
  # No rsync (e.g. Git Bash on Windows): a tar stream. Files deleted locally stay on the server.
  args=()
  for e in "${EXCLUDES[@]}"; do args+=("--exclude=./$e" "--exclude=*/$e"); done
  tar -czf - "${args[@]}" . | ssh "$HOST" "mkdir -p '$DIR' && tar -xzf - -C '$DIR'"
fi

echo "==> building and starting on the server"
ssh "$HOST" "DIR='$DIR' bash -s" <<'REMOTE'
set -euo pipefail
cd "$HOME/$DIR"
test -f deploy/.env || { echo "deploy/.env is missing on the server (cp deploy/.env.example deploy/.env)" >&2; exit 1; }
C="docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env"
if docker image inspect brace-api:latest >/dev/null 2>&1; then
  docker tag brace-api:latest brace-api:prev
  echo "previous image kept as brace-api:prev"
fi
$C build api
# data/index is mounted, not in the image: an index-only deploy leaves the image unchanged, and plain
# `up -d` would keep the old container. Always recreate the api so it re-reads rules, config and the
# index at start-up (and swaps the alias to a new index).
$C up -d --wait qdrant
$C up -d --no-deps --force-recreate api
$C up -d
# The first start downloads bge-m3 (~2.3 GB) and loads the index into Qdrant: allow 20 minutes.
for _ in $(seq 1 120); do
  state="$(docker inspect -f '{{.State.Health.Status}}' "$($C ps -q api)" 2>/dev/null || true)"
  [ "$state" = healthy ] && break
  sleep 10
done
$C ps
[ "$state" = healthy ] || { echo "api is not healthy; see: $C logs --tail 80 api" >&2; exit 1; }
echo "api healthy"
REMOTE
echo "==> done. Check it: make smoke URL=https://<your-domain>"
