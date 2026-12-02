# PHASE 09 · Ship v1.0.0
**Goal:** a public HTTPS URL on $0 infrastructure, final metrics on the Trust page, docs a stranger can
follow, and a clean v1.0.0 release you tag yourself.
**Effort:** M (+ human provisioning) · **Depends on:** 08
**Read first:** `docs/10-DEPLOYMENT.md` (all), `docs/03-TECH-STACK.md` §2 (re-verify free-tier facts)

## Tasks
- [ ] **09.1 Re-verify free tiers** (Gemini, Groq, Oracle, Cloudflare, Vercel): free tiers changed several
  times in 2026. Update `03` §2 with the dates. If anything breaks the plan, 🛑 ask.
- [ ] **09.2 Prod config:**
  - `deploy/docker-compose.prod.yml`, `deploy/Caddyfile` (`10` §3–4), `deploy/.env.example` (server keys
    documented, no values).
  - `make deploy HOST=…` (rsync + remote compose, **no git on the server**), `make rollback`,
    `make smoke URL=…`.
- [ ] **09.3 Demo mode:** `make demo` (local prod compose + `STREAMING_ENABLED=false` + `cloudflared
  tunnel --url http://localhost:80`).
- [ ] **09.4 `docs/RUNBOOK.md`:** exact commands for:
  - Oracle A1 provisioning (2 OCPU / 12 GB, Ubuntu 24.04 arm64), opening ports in the VCN **and** host
    iptables, Docker install, DuckDNS cron;
  - first deploy, updating corpus/rules/index, rollback, backup/restore;
  - key rotation and incident switches (`LLM_ENABLED=false`).
- [ ] **09.5 Monitoring:** `.github/workflows/uptime.yml` (30-min readyz ping).
- [ ] **09.6 Final eval:** with the **prod config**, `uv run nalam eval full --split test` →
  `eval/reports/v1.0.0/`. Export it to the Trust page, rebuild the web app, and redeploy after the human
  deploys.
- [ ] **09.7 Docs:**
  - `README.md`: what/why, screenshots, architecture diagram, quickstart (WSL), metrics table with date and
    N, limitations, disclaimer, how to contribute golden items or rules.
  - `CONTRIBUTING.md` (rules review + golden authoring workflows), `SECURITY.md` (reporting),
    `CHANGELOG.md` (phases → v1.0.0), `docs/DEMO_SCRIPT.md` (3-minute demo in TA and EN).
- [ ] **09.8 🛑 D4 License:** ask MIT or Apache-2.0 and add `LICENSE`. Note that PyMuPDF (AGPL) is only an
  offline ingestion extra and is not in the server image.
- [ ] **09.9 🛑 D5 Domain:** DuckDNS subdomain or your own domain. Update the Caddy `DOMAIN` and CSP if
  needed.
- [ ] **09.10 Release checklist** (`10` §11): tick every item with evidence.

## 🧑 Human
1. Create the Oracle Always Free account and the A1 VM (2 OCPU / 12 GB), following `RUNBOOK.md`.
2. Create the DuckDNS subdomain.
3. Copy `deploy/.env` to the server.
4. Run `make deploy HOST=ubuntu@<ip>`, then `make smoke URL=https://<name>.duckdns.org`.
5. Run the final git block, including the `v1.0.0` tag.

## Definition of Done
| # | Check | Command / evidence |
|---|---|---|
| 1 | Live | `make smoke URL=https://…` green (healthz, readyz, meta, evaluate, ask TA + EN, static page, headers) |
| 2 | Final metrics | `eval/reports/v1.0.0/report.md` with the ship-gate table; Trust page shows the same numbers |
| 3 | Docs | README, RUNBOOK, CONTRIBUTING, SECURITY, CHANGELOG, LICENSE, DEMO_SCRIPT present |
| 4 | Monitoring | uptime workflow present (runs once pushed) |
| 5 | Green | `make check`, `make e2e` |

## Report and git (final)
Write `docs/reports/PHASE-09-REPORT.md` with the live URL, final metrics, known limitations and a v1.1
backlog. The git block ends with:
```
git tag -a v1.0.0 -m "Nalam v1.0.0: bilingual welfare scheme finder"
git push -u origin main --follow-tags
```
Then **STOP**. 🎉
