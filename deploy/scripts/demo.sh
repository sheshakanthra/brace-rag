#!/usr/bin/env bash
# Laptop demo (docs/10 §9): the prod compose on http://127.0.0.1:${DEMO_PORT:-8080} with streaming off,
# then a Cloudflare quick tunnel that prints a public https://*.trycloudflare.com URL.
#   make demo                       # Ctrl+C stops the tunnel; `make demo-down` stops the stack
#   DEMO_TUNNEL=0 make demo         # the local stack only, no public URL
# Anyone with the printed URL can use the app while the tunnel runs: share it only for the demo.
# Quick tunnels: no account, no uptime guarantee, 200 requests in flight at most, no SSE.
set -euo pipefail

PORT="${DEMO_PORT:-8080}"
[ -f apps/web/out/index.html ] || { echo "no apps/web/out: run 'make web-build' first" >&2; exit 1; }
[ -f .env ] || { echo "no .env in the repo root (cp .env.example .env, then add your keys)" >&2; exit 1; }

export DOMAIN=":80" HTTP_PORT="$PORT" HTTPS_PORT="${DEMO_HTTPS_PORT:-8443}" ENV_FILE="../.env"
C=(docker compose -p brace-demo -f deploy/docker-compose.prod.yml -f deploy/compose.demo.yml)
"${C[@]}" up -d --build
echo "waiting for the API (the first start downloads bge-m3, ~2.3 GB)..."
for _ in $(seq 1 120); do
  [ "$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/api/readyz")" = 200 ] && break
  sleep 10
done
curl -fsS "http://127.0.0.1:$PORT/api/readyz" >/dev/null || { echo "API not ready: ${C[*]} logs api" >&2; exit 1; }
echo "local: http://127.0.0.1:$PORT/ta/"

[ "${DEMO_TUNNEL:-1}" = 1 ] || exit 0
if ! command -v cloudflared >/dev/null; then
  cat >&2 <<'MSG'
cloudflared is not installed. Install it, then run `make demo` again:
  Windows: winget install --id Cloudflare.cloudflared
  Ubuntu:  see https://pkg.cloudflare.com (the cloudflared package)
MSG
  exit 1
fi
echo "starting the quick tunnel; the public URL is printed below (Ctrl+C to stop)"
exec cloudflared tunnel --no-autoupdate --url "http://127.0.0.1:$PORT"
