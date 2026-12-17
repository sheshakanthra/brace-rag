# Phase 09 Report: Ship v1.0.0

| Field | Value |
|---|---|
| Status | ⚠️ **Partial.** Everything Claude can do without a live server or a fresh Gemini quota is done and verified. Still open: the **live deploy** (human, `HUMAN_TASKS.md` #8–#10) and the **final test-split eval** (Gemini quota is spent until about 13:30 IST on 2026-12-17). The v1.0.0 tag waits for both (§10b). |
| Date | 2026-12-16 |
| Commit base | `bd28d9b` + uncommitted (Phase 08 and Phase 09; Phase 08 is not committed yet, see §10) |
| Corpus / rules / thresholds version | `chunks_3629fdf9_bge-m3` / registry v1 (`b611a085b8a1`) / thresholds v3; prompts understand v5, answer v7 (all unchanged from Phase 08) |
| Live URL | **none yet.** It will be `https://<name>.duckdns.org` after HUMAN_TASKS #8–#10 |

## 1. Summary
- **What is new:**
  - One-command deploy, rollback, smoke and demo.
  - The server loads the shipped index by itself on its first start or on a new index, so there are no
    manual Qdrant steps.
  - A runbook a stranger can follow, from creating the Oracle VM to key rotation.
  - CONTRIBUTING, SECURITY, CHANGELOG, DEMO_SCRIPT and LICENSE.
  - An uptime workflow.
  - An arm64 image without CUDA.
- **Verified locally:**
  - A true first deploy on empty volumes, using the same compose sequence as `deploy.sh`, became healthy
    in 68 s and passed `smoke.sh` 14/14.
  - A second deploy re-used the index (`"loaded": null`).
  - The demo stack runs with streaming off.
- **How to see it:** `docs/RUNBOOK.md`, then `make deploy HOST=…` and `make smoke URL=…`.
  `var/logs/smoke-09-local.log`.

## 2. Delivered
| Task | Files / modules | Notes |
|---|---|---|
| 09.1 Free tiers re-checked | `docs/03-TECH-STACK.md` §2 ("re-checked 2026-12-16") | Gemini no longer publishes a limits table (Flash-Lite reported at ~15 RPM / 500 RPD). Groq has unconfirmed reports of a cut to 10 RPM / 100 RPD (HUMAN_TASKS #16). Oracle A1 is still 2 OCPU / 12 GB. Cloudflare quick tunnels and Vercel Hobby are unchanged. Nothing breaks the plan, so no 🛑. |
| 09.2 Prod config | `deploy/.env.example` (new), `deploy/docker-compose.prod.yml` (`INDEX_DIR`, `../data/index` mount), `deploy/scripts/{deploy,rollback,smoke,duckdns}.sh`, `Makefile` (`deploy`, `rollback`, `smoke`) | **`deploy.sh`:** rsync, or a tar stream when rsync is missing; never git. Excludes `.env`, raw and processed data, caches, `var/` and `backups/`. Tags `:prev`, builds on the VM, and **always recreates the api** (`up -d --wait qdrant`, then `--force-recreate api`, then `up -d`), because `data/index` is mounted, not baked into the image. Waits ≤ 20 min for healthy. **`smoke.sh`:** healthz, readyz, meta, evaluate, ask en/ta, `/ta/` and `/en/` lang, CSP / nosniff / referrer / permissions / COOP, HSTS on https, no `Server` header; optional 429 check. |
| Index sync at start-up | `brace_rag/index/artifact.py` (`sync_artifact`), `brace_api/runtime.py`, `settings.py` (`index_dir`), `.env.example` | If the `chunks` alias does not point at `meta.json`'s collection, the API loads the artifact (no embedding) and swaps the alias. Otherwise it does nothing. The old collection stays for rollback. Test: `test_sync_artifact_loads_once_and_swaps_on_a_new_artifact`. |
| 09.3 Demo mode | `deploy/scripts/demo.sh`, `deploy/compose.demo.yml`, `make demo` / `make demo-down` | Prod compose on 127.0.0.1:8080 with `STREAMING_ENABLED=false`, then `cloudflared tunnel --url`. `DEMO_TUNNEL=0` gives local only. `cloudflared` is not installed on this PC, so the tunnel itself is untested (§6). |
| 09.4 Runbook | `docs/RUNBOOK.md` (new) | VM and VCN, host iptables (persisted), Docker and unattended upgrades, DuckDNS cron, `deploy/.env`, first deploy, monitoring, routine deploys (code / corpus / rules / index), rollback (image and alias), backup cron, restore and drill, incident switches, key rotation, troubleshooting. No Ollama on the VM. |
| 09.5 Monitoring | `.github/workflows/uptime.yml` | Cron `17,47 * * * *` curls `/api/readyz` and expects `"status":"ready"`. It reads `vars.BRACE_URL` and does nothing until that is set (HUMAN_TASKS #18). |
| 09.6 Final eval | – | **Blocked** on the Gemini quota (§3 row 2). The command is ready (§7 item 2). |
| 09.7 Docs | `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `docs/DEMO_SCRIPT.md` (all new except the README) | README additions: license badge, WSL note, screenshots (labelled as fixture data from the e2e build), "Latest official results" with date, commit, model and N per row, the deploy commands with a RUNBOOK link, and a Contributing section. CONTRIBUTING covers the rule-review and golden-authoring workflows exactly as the CLI implements them. |
| 09.8 D4 License | `LICENSE` (MIT), ADR-048 (provisional; corrected licence inventory) | Chosen without asking, per your "no questions"; confirm or switch: HUMAN_TASKS #17. PyMuPDF (AGPL) is only in the offline `ingest` extra and is not in the image. |
| 09.8 found on the way | `pyproject.toml` (torch marker `sys_platform == 'linux'`), `uv.lock`, ADR-049, `.claude/rules/python.md` | PyPI's aarch64 torch 2.15 pulled 18 `nvidia-*` / `cuda-*` packages and triton into the arm64 (Oracle) image. Now every Linux build uses the CPU index. The lock change only removes those 19 packages. |
| 09.9 D5 Domain | – | Already decided (DuckDNS). The CSP is `'self'`-based, so no change is needed for any domain. |
| 09.10 Release checklist | §3b | |

## 3. Definition of Done: evidence
| # | Check | Command | Result |
|---|---|---|---|
| 1 | Live | `make smoke URL=https://…` | ❌ **Blocked on you** (HUMAN_TASKS #8–#10). Local stand-in ✅: on a fresh compose project with empty volumes, the `deploy.sh` sequence gave `api=healthy` in 68 s and `index_synced` loaded `chunks_3629fdf9_bge-m3`. Then `bash deploy/scripts/smoke.sh http://127.0.0.1:8089` gave 14 `ok` lines and **"smoke: all green"**, EXIT 0 (`var/logs/smoke-09-local.log`). A redeploy logged `"loaded": null` and smoke was green again. The LLMs were the no-quota `loadtest` provider. HSTS and TLS are checked only on an https URL. |
| 2 | Final metrics | `uv run brace eval full --split test --official --stop-if-dry gemini` | ❌ **Not run.** Today's Gemini quota went on the Phase 08 dev eval, the latency run and the live injection run. Your standing rule is that official runs use a fresh quota. The Trust page and README show the latest official run (2026-12-14, `f6dae3b`, N=73 scored), which is consistent but is not v1.0.0. |
| 3 | Docs | `wc -l README.md docs/RUNBOOK.md CONTRIBUTING.md SECURITY.md CHANGELOG.md LICENSE docs/DEMO_SCRIPT.md` | ✅ 723 / 322 / 124 / 52 / 99 / 21 / 100 lines, all present |
| 4 | Monitoring | `actionlint .github/workflows/uptime.yml` (v1.7.7) | ✅ clean; the workflow is present. It runs once pushed, after `BRACE_URL` is set (#18). |
| 5 | Green | `make check`; `make e2e` | ✅ **check** EXIT 0 (`var/logs/make-check-09.log`): ruff "All checks passed!", pyright "0 errors, 0 warnings", pytest **1229 passed, 2 skipped**, coverage 93%; i18n "313 keys, ta/en in parity"; Vitest 45 passed. ✅ **e2e** EXIT 0 (`var/logs/make-e2e-09.log`): "207 inline scripts pinned in 64 pages", **118 passed, 26 skipped** (1.6 min). |

Other checks run this phase:

| Check | Command | Result |
|---|---|---|
| Image | `docker build -f apps/api/Dockerfile -t brace-api:latest .` (`var/logs/docker-build-api-09.log`) | EXIT 0. In the image: `torch 2.15.0+cpu`, `sync_artifact` present, **0** `nvidia*` packages. |
| Lock | `uv lock --check`; `uv sync --frozen` | "Resolved 123 packages"; the sync removed only `onnx` and `ml-dtypes`, which were left over from the Phase 08 ONNX export. |
| Scripts | `shellcheck -S warning` (v0.10.0) on all 7 `deploy/scripts/*.sh`; `bash -n` | clean / ok |
| `deploy.sh` dry run (before the recreate fix) | against a local ssh stub | Copied 30 MB, no excluded path present, `.env.example` at both levels; the remote step stopped at the guard for a missing `deploy/.env`. |
| Demo | `DEMO_TUNNEL=0 make demo` | EXIT 0, "local: http://127.0.0.1:8080/ta/". `/ta/` 200, meta `"streaming":false`. No question was sent, so no quota was spent. Stopped with `make demo-down`. |
| Secrets in new files | regex scan for Gemini / Groq keys, UUID tokens and private keys over every Phase 09 file | none (`deploy/.env` is ignored: `.gitignore:4`) |

### 3b. Release checklist (`docs/10` §11)
| Item | State |
|---|---|
| Final eval on the test split with the prod config → `eval/reports/v1.0.0/`; Trust page updated | ❌ quota, next session (§7 item 2) |
| `make check`, `make e2e`, Lighthouse budgets, security checklist (`09` §6) all green | ✅ check and e2e (§3 row 5). ✅ Security checklist (Phase 08, `docs/09` §6, 8/8). ⚠️ **Lighthouse is not green:** Phase 07 measured mobile Performance at 76–88 against 90 on this machine. Accessibility, SEO and bundle size pass. It was not re-run, because no web code changed in Phase 09. Measure it on the live URL with PageSpeed Insights after the deploy (Phase 07 report §4.2). |
| RUNBOOK, README, CHANGELOG, LICENSE (D4) | ✅ (license provisional, #17) |
| Smoke test against the prod URL green | ❌ needs the VM (local ✅) |
| Git block for `v1.0.0` printed for the human | ✅ prepared in §10b, to run only after the two ❌ above |

## 4. Quality
- Tests: 1229 passed, 2 skipped (py), 45 passed (vitest), 118 passed and 26 skipped (Playwright). Coverage 93%.
- Lint and types: ruff ✅, pyright ✅ (0 errors), eslint ✅, tsc ✅.
- Metrics: no new eval this phase. The latest numbers are in the Phase 08 report: the dev run on
  2026-12-16 and the official test run on 2026-12-14.

## 5. Decisions & deviations
- **ADR-048** (D4 License): MIT, provisional. Its licence inventory is corrected: certifi and tqdm are
  MPL-2.0, FlagEmbedding has no licence metadata, and nothing is GPL or AGPL.
- **ADR-049:** torch comes from the CPU index on every Linux, including aarch64. This supersedes ADR-013's
  aarch64 assumption, and `.claude/rules/python.md` is updated to match. Please look at that rule-file
  diff.
- **Deviation:** the API loads the index at start-up through `INDEX_DIR` and `sync_artifact`, instead of a
  manual `brace index load` on the server. The server image has no CLI, and `docs/10` §6 already described
  this behaviour as the goal.
- **Deviation:** `deploy.sh` always force-recreates the api, because an index-only deploy would otherwise
  keep the old container.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix |
|---|---|---|
| Not deployed yet; arm64 build untested | The image has only been built for amd64. The arm64 build happens on the VM at first deploy. The CPU wheel for aarch64 exists in the lock (`torch-2.15.0+cpu-…manylinux_2_28_aarch64`) but has not been installed anywhere yet. | First deploy (#10). If the build fails, send Claude `docker compose … logs` / the build output. |
| `cloudflared` tunnel untested | `make demo` stops with an install hint when `cloudflared` is missing | `winget install --id Cloudflare.cloudflared`, then one test run (you decide when a public URL is OK) |
| `rollback.sh` not exercised | Its 6 remote lines are simple (retag, `up -d --no-build api`, wait), but it has never run against a VM | Run `make rollback HOST=…` once after the second deploy, as a drill |
| Lighthouse mobile Performance 76–88 vs 90 (Phase 07, local) | Possibly slow first load on low-end phones | Run PageSpeed Insights on the live URL; ideas in the Phase 07 report §4.2 |
| Ask latency on Gemini (p95 15.1 s vs 6 s) | Slow answers; progress events arrive in < 200 ms | Your decision, #15 |
| Judge flags true "document does not state" disclaimers as contradicted | Dev "fully faithful" is 0.793 against the 0.80 gate | #14, then one rubric line and a Groq-only re-judge |
| Verdict-leak definition for general third-person rules | The gate row stays ❌ by the judge's count | #4 |
| Golden set: 7 errata, 15 of 20 cross-lingual items, judge κ unmeasured | Gate rows incomplete | #1–#3 |

**v1.1 backlog:**
- Groq first for *understand* only (if #15 picks b).
- Judge rubric for negative claims (#14).
- `brace` CLI in a slim ops image, so alias status and listing don't need `python -c`.
- Automatic pruning of old index collections.
- A real-device Android pass (#6).
- Voice input (the `features.voice` flag is off).
- A Vercel Hobby CDN for the static site, if traffic grows.

## 7. 🧑 Human actions needed
1. **Deploy** (#8, #9, #10, #18): follow `docs/RUNBOOK.md` §1–6, then send me the output of
   `make smoke URL=https://<name>.duckdns.org`.
2. **Final eval**, on a fresh Gemini quota (after about 13:30 IST on 2026-12-17). Say "run the v1.0.0
   eval" and I will run:
   ```
   uv run brace eval full --split test --official --stop-if-dry gemini
   ```
   Then I copy the report to `eval/reports/v1.0.0/`, run `uv run brace export web-content` and
   `make web-build`, and you run `make deploy` again. It is better after #4 and #14, so the gate
   reading is settled first.
3. **Confirm the licence** (#17) and the **Groq limits** (#16).
4. **Tamil review** (#5, #12), now including the TA lines in `docs/DEMO_SCRIPT.md`.

## 8. Changes needing human review
- Under `rules/`: **none**.
- Under `eval/golden/`: **none**. Claude did not touch `golden.yaml` or `errata.yaml`.
- Also look at:
  - `.claude/rules/python.md` (the one-line torch fact, ADR-049);
  - `pyproject.toml` and `uv.lock` (19 CUDA/triton packages removed);
  - `LICENSE`.
- Must **not** be committed: `.env` and `deploy/.env` (both ignored, never read by Claude), and `var/`
  (ignored). No file over 50 MB. No model weights or `*.sqlite` in the tree.
- **Heads-up:** right now every *tracked* change is already **staged** (`git diff --cached` = 55 files)
  and the new files are not. Claude cannot stage, so this came from a `git add -u` on your side. The
  `git add -A` below covers both.

## 9. Next phase readiness
- [x] Everything needed to deploy is in the repo and verified locally.
- [ ] v1.0.0 needs: the live smoke (#10) and the final eval (§7 item 2). There is no Phase 10.

## 10. Git: run these yourself
Phase 08 was never committed, so its git block (in `PHASE-08-REPORT.md`) can no longer be run on its own:
`git add -A` would sweep in Phase 09 too. Make **one commit for both phases** and put both tags on it:
```
git status
git add -A
git commit -m "feat(deploy): hardening, deploy tooling, runbook and release docs" -m "Phase 08: abuse limits, verdict lock, injection suite, privacy retention, CSP hashes, backups, k6 (ADR-042..047). Phase 09: deploy/rollback/smoke/demo, start-up index sync, RUNBOOK, CONTRIBUTING, SECURITY, CHANGELOG, MIT LICENSE (ADR-048), CPU torch on arm64 (ADR-049)." -m "Phase reports: docs/reports/PHASE-08-REPORT.md, docs/reports/PHASE-09-REPORT.md"
git tag -a phase-08 -m "Phase 08 complete: Hardening"
git tag -a phase-09 -m "Phase 09: ship tooling and docs (v1.0.0 pending deploy and final eval)"
git push -u origin main --follow-tags
```

### 10b. Later: the v1.0.0 release
Run this only after the live smoke is green and `eval/reports/v1.0.0/` exists. I will print it again with
the real commit summary at that point.
```
git status
git add -A
git commit -m "release: v1.0.0 final eval, Trust page and live deploy" -m "Official test-split run in eval/reports/v1.0.0/, Trust page re-exported; smoke green on the live URL." -m "Phase 09 report: docs/reports/PHASE-09-REPORT.md"
git tag -a v1.0.0 -m "BRACE v1.0.0: bilingual welfare scheme finder"
git push -u origin main --follow-tags
```
