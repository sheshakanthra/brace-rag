# 10 · Deployment ($0)

## 1. Targets
| Target | Use | How | Cost |
|---|---|---|---|
| Local dev | daily work | WSL + `docker compose up -d qdrant` + `make dev-api` + `make dev-web` | ₹0 |
| Demo | share a link quickly | your laptop + full prod compose + **Cloudflare quick tunnel** (no SSE → `STREAMING_ENABLED=false`) | ₹0, no account |
| **Prod** | always-on public URL | **Oracle Cloud Always Free Ampere A1** (2 OCPU / 12 GB since 2026-06-15) + Docker Compose + Caddy + DuckDNS | ₹0 (card needed only for signup verification) |
| Optional | frontend CDN | Vercel Hobby (non-commercial only) serving the static export; API stays on the VM (CORS) | ₹0 |
Hugging Face Docker Spaces are **not** an option anymore (paid plan required for Docker/Gradio Spaces).

## 2. Images
- **`apps/api/Dockerfile`:**
  - Multi-stage `python:3.12-slim`; `uv sync --frozen --no-dev --package brace_api` (**no `ingest`
    extra**, so no PyMuPDF/Tesseract in prod).
  - CPU torch. Non-root user. `HEALTHCHECK` on `/readyz`.
  - Models are downloaded on first start into the `hf-cache` volume (or baked in with a build arg).
- **Multi-arch:** `docker buildx build --platform linux/amd64,linux/arm64` (Oracle A1 is arm64), or build
  directly on the VM.
- **Pinned images:** `qdrant/qdrant:vX.Y.Z` and `caddy:2.x.y` with explicit tags, never `latest`.

## 3. `deploy/docker-compose.prod.yml` (sketch)
```yaml
services:
  caddy:
    image: caddy:2                   # pin the exact 2.x.y at build time
    ports: ["80:80", "443:443"]
    volumes: ["./deploy/Caddyfile:/etc/caddy/Caddyfile:ro", "./apps/web/out:/srv/web:ro", "caddy-data:/data"]
    depends_on: [api]
    restart: unless-stopped
  api:
    build: {context: ., dockerfile: apps/api/Dockerfile}
    env_file: deploy/.env            # server-only secrets
    environment: {QDRANT_URL: "http://qdrant:6333", APP_ENV: prod}
    volumes: ["hf-cache:/home/app/.cache/huggingface", "./data/index:/app/data/index:ro", "./rules:/app/rules:ro", "app-var:/app/var"]
    depends_on: [qdrant]
    deploy: {resources: {limits: {cpus: "2", memory: 9g}}}
    restart: unless-stopped
  qdrant:
    image: qdrant/qdrant:vX.Y.Z      # pin the current stable release at build time
    volumes: ["qdrant-data:/qdrant/storage"]
    restart: unless-stopped
volumes: {caddy-data: {}, hf-cache: {}, qdrant-data: {}, app-var: {}}
```

## 4. `deploy/Caddyfile` (sketch)
```
{$DOMAIN} {
    encode zstd gzip
    handle_path /api/* {
        reverse_proxy api:8000 {
            flush_interval -1        # SSE
        }
    }
    handle {
        root * /srv/web
        try_files {path} {path}/index.html {path}.html
        file_server
    }
    handle_errors {
        root * /srv/web
        rewrite * /404.html
        file_server
    }
    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        Referrer-Policy "strict-origin-when-cross-origin"
        Permissions-Policy "microphone=(self), camera=(), geolocation=()"
        Content-Security-Policy "default-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    }
    # no `log` directive → Caddy writes no access logs (privacy); errors still go to stderr
}
```

## 5. Oracle VM runbook (🧑 you do this; Claude writes `docs/RUNBOOK.md` with exact commands)
1. **Create the Always Free tenancy.** Pick the home region nearest your users (e.g. an Indian region).
   Capacity for A1 varies, so retry or pick another availability domain if needed.
2. **Create the instance:** shape VM.Standard.A1.Flex, **2 OCPU / 12 GB**, Ubuntu 24.04 (arm64), your SSH
   key.
3. **Open ports in two places:**
   - VCN security list: ingress TCP 80 and 443.
   - **On the instance, too:** Oracle's Ubuntu images ship restrictive iptables rules. Allow 80/443 there
     and persist the rules.
4. Install Docker Engine + compose plugin, add your user to the `docker` group, enable unattended upgrades.
5. **DuckDNS:** create a free subdomain and add a cron job (`deploy/scripts/duckdns.sh`, every 5 min) that
   updates the IP.
6. Copy `deploy/.env` (secrets) to the server by hand. It is never in git.
7. Deploy from your machine with `make deploy HOST=ubuntu@<ip>`:
   - rsyncs the repo (excluding `data/raw`, `data/processed`, `.env`, `node_modules`, caches);
   - runs `docker compose -f deploy/docker-compose.prod.yml up -d --build` on the VM.
   - It doesn't use git on the server. You stay in control.
8. Check: `make smoke URL=https://<name>.duckdns.org` (healthz, readyz, meta, evaluate, ask in TA and EN,
   a static page, headers).

## 6. Updating corpus, rules and index
1. Locally run `make ingest index` and review the reports, plus `uv run brace rules review …` if needed.
2. Run `make eval-retrieval` (and `make eval-full` if prompts or models changed).
3. **You** commit (Claude prints the commands), then `make deploy`.
4. The API sees a new `data/index` artifact, loads it into a new collection, warms it, and **swaps the
   alias**. Check `GET /api/v1/meta` for the new versions.

## 7. Rollback and backup
- **Rollback:** the previous api image is tagged `:prev`, so run `make rollback`. Swap the index alias back
  with `uv run brace index alias --to <previous>`.
- **Backup** (`deploy/scripts/backup.sh`, weekly cron + on demand): SQLite (`.backup`), `rules/`,
  `data/index/meta.json` + checksum, `.env` fingerprint (not the secret), into a tarball pulled to your
  machine over SSH. Test a restore once (Phase 08 DoD).

## 8. Free monitoring
`.github/workflows/uptime.yml`, scheduled every 30 min, runs `curl -fsS https://<domain>/api/readyz`. A
failure fails the workflow and GitHub emails you. GitHub pauses schedules in repos with no activity for
60 days, so push something occasionally.

## 9. Demo mode (quick tunnel)
`make demo` builds the static web, runs the prod compose locally with `STREAMING_ENABLED=false`, and
starts `cloudflared tunnel --url http://localhost:80`. Share the printed `*.trycloudflare.com` URL. It
has no uptime guarantee and a 200 in-flight request cap, so it's for demos only.

## 10. CI/CD (GitHub Actions; no auto-deploy, you deploy)
| Workflow | Trigger | Does |
|---|---|---|
| `ci.yml` | push / PR | python lint, types, tests; rules + golden validate; web lint, typecheck, i18n check, unit tests, build; Playwright (mocked API) |
| `eval-retrieval.yml` | paths `packages/rag/**`, `config/**`, `data/index/**`; manual | recall@k regression gate vs baseline (HF model cache) |
| `uptime.yml` | schedule | readyz ping |

## 11. Release checklist (Phase 09)
- [ ] Final eval on the test split with the prod config → `eval/reports/v1.0.0/`; Trust page updated
- [ ] `make check`, `make e2e`, Lighthouse budgets, security checklist (`09` §6) all green
- [ ] RUNBOOK, README (quickstart, architecture, metrics, limitations, disclaimer), CHANGELOG, LICENSE (🛑 D4)
- [ ] Smoke test against prod URL green
- [ ] Git block for `v1.0.0` printed for the human
