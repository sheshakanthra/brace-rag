#!/usr/bin/env bash
# Roll the api back to the image the last deploy replaced (docs/10 §7).
#   deploy/scripts/rollback.sh ubuntu@<vm-ip>            # or: make rollback HOST=ubuntu@<vm-ip>
# Only the api image goes back. rules/, config/ and data/index on the server stay as deployed: to roll
# those back too, deploy the previous version of your folder. A new index's old collection is kept
# in Qdrant, so the next start with the old data/index swaps the alias back without re-embedding.
set -euo pipefail

HOST="${1:?usage: rollback.sh <user@host>}"
DIR="${REMOTE_DIR:-brace}"

ssh "$HOST" "DIR='$DIR' bash -s" <<'REMOTE'
set -euo pipefail
cd "$HOME/$DIR"
C="docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env"
docker image inspect brace-api:prev >/dev/null 2>&1 || { echo "no brace-api:prev image to roll back to" >&2; exit 1; }
docker tag brace-api:latest brace-api:rolled-back 2>/dev/null || true
docker tag brace-api:prev brace-api:latest
$C up -d --no-build api
for _ in $(seq 1 60); do
  state="$(docker inspect -f '{{.State.Health.Status}}' "$($C ps -q api)" 2>/dev/null || true)"
  [ "$state" = healthy ] && break
  sleep 5
done
[ "$state" = healthy ] || { echo "api is not healthy after the rollback; see: $C logs --tail 80 api" >&2; exit 1; }
echo "rolled back: api runs the previous image (the replaced one is tagged brace-api:rolled-back)"
REMOTE
