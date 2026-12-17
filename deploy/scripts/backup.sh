#!/usr/bin/env bash
# Back up what cannot be rebuilt from the repo (docs/10 §7): the SQLite files in the app-var volume
# (feedback, LLM cache and usage counters), plus rules/, the index metadata and a fingerprint of the
# server .env (its sha256, never its contents). The Qdrant collection is rebuilt from data/index with
# `brace index load`, so it is not in the backup.
#
# Usage (from the repo root on the server; weekly cron and on demand):
#   deploy/scripts/backup.sh                     # volume brace_app-var -> backups/
#   VOLUME=other_app-var OUT=/tmp/b deploy/scripts/backup.sh
# Pull the tarball to your own machine afterwards, e.g.:
#   scp ubuntu@<vm>:brace/backups/brace-backup-<stamp>.tar.gz .
set -euo pipefail

VOLUME="${VOLUME:-brace_app-var}"
OUT="${OUT:-backups}"
IMAGE="${BACKUP_IMAGE:-python:3.12.13-slim-trixie}"
KEEP="${KEEP:-8}" # tarballs kept in OUT (8 weekly = two months)

stamp="$(date -u +%Y%m%dT%H%M%SZ)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$OUT" "$work/sqlite"

docker volume inspect "$VOLUME" >/dev/null

# SQLite's online backup API gives a consistent copy while the api keeps writing. The copies come
# back as a tar stream on stdout, so no host folder is mounted into the container.
docker run --rm -i -v "$VOLUME:/data" "$IMAGE" python - <<'PY' | tar -C "$work/sqlite" -xf -
import io
import pathlib
import sqlite3
import sys
import tarfile

found = sorted(pathlib.Path("/data").glob("*.sqlite"))
out = pathlib.Path("/tmp/out")
out.mkdir()
for db in found:
    with sqlite3.connect(db) as src, sqlite3.connect(out / db.name) as dst:
        src.backup(dst)
buffer = io.BytesIO()
with tarfile.open(fileobj=buffer, mode="w") as tar:
    for db in sorted(out.iterdir()):
        tar.add(db, arcname=db.name)
sys.stdout.buffer.write(buffer.getvalue())
print(f"sqlite files: {len(found)}", file=sys.stderr)
PY

cp -R rules "$work/rules"
cp data/index/meta.json "$work/index-meta.json"
if [ -f deploy/.env ]; then
  sha256sum deploy/.env | cut -d' ' -f1 >"$work/env.sha256"
fi
(cd "$work" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum >SHA256SUMS)

tarball="$OUT/brace-backup-$stamp.tar.gz"
tar -C "$work" -czf "$tarball" .
echo "wrote $tarball ($(du -h "$tarball" | cut -f1))"

# Keep the newest $KEEP backups.
ls -1t "$OUT"/brace-backup-*.tar.gz 2>/dev/null | tail -n +"$((KEEP + 1))" | xargs -r rm -f
