#!/usr/bin/env bash
# Restore the SQLite files of a backup made by backup.sh into a volume (docs/10 §7).
# Every file is checked against SHA256SUMS and every database with PRAGMA integrity_check before
# anything is written. rules/ and the index metadata are only compared, never overwritten: the repo
# (git) is their source of truth.
#
# Usage (stop the api first so nothing writes meanwhile):
#   docker compose -f deploy/docker-compose.prod.yml stop api
#   deploy/scripts/restore.sh backups/brace-backup-<stamp>.tar.gz             # into brace_app-var
#   VOLUME=scratch-var deploy/scripts/restore.sh backups/brace-backup-<stamp>.tar.gz   # a drill
#   docker compose -f deploy/docker-compose.prod.yml start api
set -euo pipefail

tarball="${1:?usage: restore.sh <backup.tar.gz>}"
VOLUME="${VOLUME:-brace_app-var}"
IMAGE="${BACKUP_IMAGE:-python:3.12.13-slim-trixie}"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
tar -C "$work" -xzf "$tarball"
(cd "$work" && sha256sum --quiet -c SHA256SUMS)
echo "checksums: ok"

# The databases go in as a tar stream on stdin, so no host folder is mounted into the container.
read -r -d '' RESTORE <<'PY' || true
import pathlib
import sqlite3
import sys
import tarfile

incoming = pathlib.Path("/tmp/in")
incoming.mkdir()
with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as tar:
    tar.extractall(incoming, filter="data")
dbs = sorted(incoming.glob("*.sqlite"))
for db in dbs:
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as src:
        status = src.execute("PRAGMA integrity_check").fetchone()[0]
    if status != "ok":
        raise SystemExit(f"{db.name}: integrity_check says {status}; nothing restored")
for db in dbs:
    target = pathlib.Path("/data") / db.name
    for extra in (target.with_name(target.name + "-wal"), target.with_name(target.name + "-shm")):
        extra.unlink(missing_ok=True)
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as src, sqlite3.connect(target) as dst:
        src.backup(dst)
    with sqlite3.connect(target) as dst:
        tables = [r[0] for r in dst.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        rows = {t: dst.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0] for t in sorted(tables)}
    print(f"restored {db.name}: {rows}")
PY

docker volume create "$VOLUME" >/dev/null
tar -C "$work/sqlite" -cf - . | docker run --rm -i -v "$VOLUME:/data" "$IMAGE" python -c "$RESTORE"

if ! diff -rq "$work/rules" rules >/dev/null 2>&1; then
  echo "note: rules/ differs from the backup (compare with: tar -xzf $tarball ./rules)"
fi
if ! cmp -s "$work/index-meta.json" data/index/meta.json; then
  echo "note: data/index/meta.json differs from the backup's index-meta.json"
fi
echo "restore into volume $VOLUME: done"
