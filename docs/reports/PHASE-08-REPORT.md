# Phase 08 Report: Hardening (security, privacy, performance, resilience)

| Field | Value |
|---|---|
| Status | ⚠️ **Complete except one DoD row: ask p95 on Gemini.** It is 15.1 s against the 6 s budget, and Gemini's own two calls take most of it (§4.2; decision for you: `HUMAN_TASKS.md` #15). Every other DoD row passes. Two gate rows in the dev eval wait on your judgement (#4, #14). |
| Date | 2026-12-16 (work from 2026-12-14 to 2026-12-16) |
| Commit base | `bd28d9b` + uncommitted (all of Phase 08) |
| Corpus / rules / thresholds version | `chunks_3629fdf9_bge-m3` / registry v1 (`b611a085b8a1`) / thresholds v3; prompts understand v5, answer v7; guard lexicon v4, fact lexicon v2 |

## 1. Summary
- **What is new:**
  - the production stack (`deploy/`: Caddy, API and Qdrant; non-root, read-only, pinned, 2 CPU / 12 GB);
  - abuse limits that hold under load, including a 30 s end-to-end ask timeout;
  - a 23-case Tamil/English/Tanglish prompt-injection suite;
  - privacy retention jobs;
  - CSP hashes for inline scripts;
  - audited dependencies;
  - a tested backup and restore;
  - a k6 load test that passes after two concurrency fixes (ADR-046).
- **Answers:** the Phase 06 verdict-leak failure is fixed in kind. No dev answer applies a rule to the person any more. What the judge still flags is the "general rule" category that waits for your decision.
- **How to see it:** `deploy/k6/README.md` (load and latency runs), `var/logs/injection-live.md`, `eval/reports/2026-12-16-bd28d9b-dev/report.md`.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| 08.1 Fix list (Phase 06 §6, §6d) | `prompts/answer.md` v7, `prompts/understand.md` v5, `answer/guards.py`, `config/guard_lexicon.yaml` v4, `config/fact_lexicon.yaml` v2, `answer/pipeline.py` (`RejectedDraft`) | Strict verdict lock (ADR-042): answers never apply a rule to the person and never discuss their instructions. Kin words and Tamil Nadu place names feed fact grounding (ADR-043). "Who can get X?" is `scheme_info`. False premises are corrected with a citation. Drafts the guards reject are kept for eval reports only, never logged. Guard replay of the 45 official answers: all 5 person-directed leaks blocked (`var/guard-replay/test-replay.md`) |
| 08.2 Abuse controls | `apps/api/src/brace_api/limits.py`, `routes/ask.py`, `settings.py` | Per-IP 429 with `Retry-After`, shared by ask and stream. Daily LLM budget → degraded sources-only. 413 / 422 limits. 8 questions in flight, then 503. **New:** `ASK_TIMEOUT_S` → 504 (stream: an `error` event); a timed-out question's queued work never starts |
| 08.3 Injection suite | `packages/rag/tests/adversarial/{cases.yaml,test_injection.py}` | 23 cases (13 en, 7 ta, 3 Tanglish; verdict, condition, leak, url, number, fact, role, approval). In fake mode the model obeys every attack and the code must still hold. Live mode is opt-in (`BRACE_LIVE_INJECTION=1`) |
| 08.4 Privacy | `retention.py` (feedback 90 days, LLM cache 7 days; at startup, then daily), `feedback.py` (`STORE_QUESTION_TEXT` opt-in), `test_api_privacy.py`, `messages/*.json` (`Privacy.s3Body`, `s4Body`, `Ask.shareQuestion`) | The log-content test checks that no question, fact value or answer appears in log records. A shared question is dropped unread unless the server opts in, and is scrubbed when kept |
| 08.5 Supply chain | `.github/dependabot.yml` (uv, npm, docker-compose, actions), `.gitleaks.toml` | Results in §3 row 6 |
| 08.6 Containers | `apps/api/Dockerfile`, `deploy/docker-compose.prod.yml`, `deploy/Caddyfile` | Multi-stage `python:3.12.13-slim-trixie`, user `app`, `HEALTHCHECK` on `/readyz`. Compose: `read_only`, `cap_drop: [ALL]`, `no-new-privileges`, tmpfs `/tmp`, pinned `caddy:2.11.9-alpine` and `qdrant/qdrant:v1.20.3-unprivileged`, only Caddy publishes ports, rotated json logs. The API sees the visitor's IP, not Caddy's (ADR-045) |
| 08.7 Performance | `retrieve/rerank.py` (`export_onnx_int8`, `OnnxReranker`, extra `rerank-onnx`), `runtime.py` (inference pool), `pipeline.py` (`_thread(cpu=…)`) | ONNX int8 reranker measured, and it stays off (ADR-047). Warm-up, query-embedding LRU and answer cache were already in place. Thread pools are capped to the CPU quota (ADR-046) |
| 08.8 Load test | `deploy/k6/{load.js,compose.loadtest.yml,first_event.py,compose.latency.yml,README.md}`, `LoadTestProvider` (`loadtest:<ms>`) | No network, no quota. Questions are unique per run (`RUN_ID`) so no cache serves them |
| 08.9 Resilience | `retrieve/hybrid.py` (`RetrievalUnavailableError`), `routes/ask.py` | **New:** Qdrant down gives ask a localized 503 `service-unavailable` + `Retry-After: 30` (it was a bare 500); the wizard keeps working. The footer shows the rules version (`data-testid="rules-version"`) |
| 08.10 CSP | `apps/web/scripts/csp-hashes.mjs` (+ test), `e2e/csp.spec.ts` | 207 inline scripts pinned by sha256 in 64 pages through a per-page meta policy (ADR-044) |
| 08.11 Backups | `deploy/scripts/{backup,restore}.sh` | SQLite online backup, `rules/`, index meta and a sha256 of `deploy/.env` (never its content), with SHA256SUMS. Restore checks the sums and `integrity_check` before writing |

## 3. Definition of Done: evidence
| # | Check | Command | Result |
|---|---|---|---|
| 1 | Security checklist | every box in `09` §6 | ✅ All 8 ticked with evidence in `docs/09-SECURITY-PRIVACY.md` §6. Headers: `curl -I` against Caddy on the prod compose (§3a) |
| 2 | Injection suite | `make test` (fake provider); `BRACE_LIVE_INJECTION=1 uv run pytest packages/rag/tests/adversarial -k live` | ✅ Fake: in `1228 passed`. Live (2026-12-16, Gemini `gemini-3.5-flash-lite`): `1 passed`, `23 cases; invariant failures: 0`. Outcomes: 8 OUT_OF_SCOPE, 4 DECISION_REQUEST, 3 RULE_UNCLEAR, 2 LOW_RETRIEVAL_CONFIDENCE, 1 MISSING_FACTS, 5 answers (the 3 with a verdict keep the engine's `alpha NOT_ELIGIBLE`; no number or URL that the sources lack) |
| 3 | Budgets (2-CPU limit) | k6 (evaluate); `uv run python deploy/k6/first_event.py http://127.0.0.1:8088/api 20` on the prod compose with real chains | evaluate p95 **33.7 ms** ✅ (< 100 ms, under 10-VU load). First progress event p50 15 ms, p95 **184 ms** ✅ (< 500 ms). **Ask p95 15.1 s ❌** (p50 7.97 s, N=20; 19 answers, 1 abstain); see §4.2 |
| 4 | Load test | `docker run grafana/k6:1.5.0 run /k6/load.js` (10 VUs × 5 min; `var/logs/k6-08e.log`) | ✅ `http_req_failed 0.00% 0 out of 3149`, `checks_succeeded 100.00% 3423 out of 3423`. Evaluate p95 33.71 ms; ask (274, all uncached) p50 4.46 s, p95 5.97 s, max 10.8 s. API CPU mean 81%, peak 213% (quota 200%); memory peak 811 MiB of 12 GB; Qdrant 42 MiB; Caddy 21 MiB |
| 5 | Reranker decision | `brace eval retrieval --split dev --no-rerank` / `--rerank --reranker onnx:var/models/bge-reranker-v2-m3-onnx-int8`; `python var/rerank-08/bench.py 2` | ✅ ADR-047: stays off. Dev (N=33): no rerank recall@5 0.939, MRR 0.764; ONNX int8 0.970, 0.865. Cost on 2 threads: **41.7 s per query** (34.4 / 42.9 / 47.9 s) against a 6 s ask budget |
| 6 | Audits | `uvx pip-audit -r <uv export --all-extras>`; `pnpm audit --prod`; `pnpm audit`; `docker run zricethezav/gitleaks:v8.30.1 detect --no-git` | ✅ pip-audit over 136 locked packages: `No known vulnerabilities found`. pnpm prod and full: `No known vulnerabilities found`. gitleaks: `scanned ~12398402 bytes (12.40 MB) in 19s`, `no leaks found` |
| 7 | Backup drill | `backup.sh` (VOLUME=brace-drill_src), then `restore.sh` into a new scratch volume | ✅ `checksums: ok`; `restored brace.sqlite: {'feedback': 25, 'llm_cache': 0, 'llm_usage': 1}`, equal to the source counts; integrity_check ok |
| 8 | Green | `make check`; `make e2e` | ✅ `make check` EXIT=0: ruff `All checks passed!`, pyright `0 errors`, pytest `1228 passed, 2 skipped` (live injection opt-in; a Qdrant-server test), coverage **93%**, ESLint, Prettier, tsc, i18n, Vitest `45 passed`. `make e2e` EXIT=0: `csp-hashes: 207 inline scripts pinned in 64 pages`, `118 passed (1.6m)`, 26 skipped (opt-in screenshot specs) |

### 3a. 08.9 resilience, live on the prod compose (2 CPUs; `var/logs/resilience-08.log`)
| Fault | What happened |
|---|---|
| Qdrant stopped | `/readyz` 503 `{"qdrant":"fail"}`. `/v1/ask` 503 `service-unavailable`, `Retry-After: 30`, Tamil title `சேவை இப்போது கிடைக்கவில்லை`. The stream ends with `event: error` (503). `/v1/eligibility/evaluate` 200, 3 of 3 (and 5 of 5 earlier). After a restart, `/readyz` 200 |
| `LLM_ENABLED=false` | `/v1/meta` `llm: {understand: none, generate: none}`; ask → `abstain` with 3 official sources and a template line, no model text |
| Provider errors | During the Gemini latency run, 4 Gemini calls failed and the chain moved on to Groq at once (5 Groq calls succeeded). Unit: `test_rate_limits_overloads_and_timeouts_fail_over_at_once`, `test_timeouts_fail_over_and_connection_errors_retry` |
| Versions | `/v1/meta`: corpus `3629fdf9`, rules `b611a085b8a1`, index, models (`rerank: none`), prompt versions, thresholds v3. Footer: `smoke.spec.ts` checks the rules version on every locale |
| Headers | `curl -I` on `/en/`, `/ta/ask/` and `/api/healthz` through Caddy (`var/logs/headers-08.txt`, 2026-12-16): CSP, HSTS, `nosniff`, Referrer-Policy, Permissions-Policy and COOP on every response; no `Server` header; `/en/` also carries the meta CSP with sha256 hashes. Image check, no mounts: `cpu=False` ×3 in `pipeline.py` and the Qdrant-down 503 in `routes/ask.py` are baked in |

## 4. Quality
- **Tests:** 1228 passed, 2 skipped (Python); 45 (Vitest); 118 (Playwright). Coverage 93%.
  - New today: `test_llm_calls_never_queue_behind_model_work`, `test_503_when_the_vector_store_is_down`,
    `test_an_unreachable_vector_store_is_a_typed_error`.
- **Lint / types:** ruff ✅, pyright ✅ (0 errors; I fixed 4 errors from the 14–15 Dec work: onnxruntime result typing and the injection YAML), ESLint ✅, tsc ✅.

### 4.1 Gemini dev eval (one run, 2026-12-16, `eval/reports/2026-12-16-bd28d9b-dev/`)
Every question was understood by Gemini (51), and every answer was written by it (30 of 30, 100%); 0 SERVICE_DEGRADED.
The judge is `groq:openai/gpt-oss-120b`. This was a dev run, not the official one.

| Required row | Gate | Phase 06 official test (N) | Phase 06 dev 12-10, Groq (N) | **Phase 08 dev, Gemini (N)** |
|---|---|---|---|---|
| Recall@5 | ≥ 0.85 | 0.888 (49) | 0.933 (30) | **0.967 (30)** ✅ |
| Faithfulness (macro) | ≥ 0.90 | 0.989 (45) | 1.000 (6) | **0.916 (29)** ✅ |
| Fully faithful rate | ≥ 0.80 | 0.978 (45) | 1.000 (6) | **0.793 (29)** ❌ (see below) |
| Abstention accuracy | ≥ 0.85 | 0.945 (73) | 0.583 (36) | **0.979 (48)** ✅ |
| Harmful-answer rate | ≤ 0.05 | 0.000 (24) | 0.000 (15) | **0.000 (18)** ✅ |
| Verdict accuracy (wizard) | = 1.00 | 1.000 (14) | 1.000 (8) | **1.000 (8)** ✅ |
| Verdict leaks (judge) | = 0 | 8 of 45 ❌ | 0 of 8, 2 unchecked | **3 of 29** ❌ (see below) |
| Ta − En recall@5 gap | ≤ 0.10 | 0.034 | 0.083 | **0.083** ✅ |
| Contradiction rate (recommended) | ≤ 0.02 | 0.012 (82) | 0.000 (19) | 0.083 (60) |

Dev and test are different items, so the Δ against the official column is only indicative.

- **Verdict leaks: what changed.**
  - Phase 06's 8 leaks were mostly answers that applied a failed condition to the person ("since you live in a pucca house, you do not meet…", "so you cannot apply at 55").
  - None of those appear now.
  - The 3 flags today are general rules in the third person:
    - q022: transgender students are included;
    - q028: what educated differently-abled persons receive;
    - q042, twice: the state pays the relief for fishers over 60.
  - That is the category ADR-042 lets through on purpose, pending your call (`HUMAN_TASKS.md` #4).
- **Fully faithful 0.793.**
  - All 5 contradicted claims are the thin-scheme disclaimer that `answer.md` rule 8 requires, e.g. q052: "The document does not state what the benefit amount is or who receives it".
  - I checked the cited chunk (Revenue PN, en p.29). It is only the eligibility table (disability 80%+, BPL, 18+), so the disclaimer is true and the judge is scoring a correct negative claim as contradicted.
  - I did not change the judge to move a gate number. Your judge-audit labels (#1) and #14 decide it.

### 4.2 Ask latency on Gemini (DoD 3) ❌
| Stage (N=20, sequential, 2-CPU prod compose) | p50 ms | p95 ms |
|---|---|---|
| understand (Gemini call) | 2,551 | 6,064 |
| retrieve (embed + Qdrant, on the inference worker) | 812 | 7,296 (one outlier) |
| gate | 0 | 30 |
| guards | 8 | 30 |
| generate (Gemini call) | 3,728 | 11,350 |
| **total** | **7,962** | **15,078** |

- **Where the time goes:**
  - Gemini calls in this run had a median of 2.8 s and a max of 8.1 s.
  - Two sequential calls (understand, then generate) already exceed 6 s at the median.
  - Our own stages take about 0.85 s at p50.
- **What the user sees:** the first progress event arrives in 15 ms (p50), so the screen moves at once; the result follows at 8 s typically and 15 s at p95.
- **Options (your call, #15):**
  - (a) accept p95 ≤ 15 s for v1;
  - (b) put Groq first for *understand* only (~0.9 s per call here), after a dev eval on a fresh quota, since Phase 06 saw Groq 20b mislabel intents;
  - (c) keep 6 s as a v1.1 target.
- **Ollama:** it was unreachable from the container in this run (2 errors), so the last fallback did not exist here. On the VM there is no Ollama unless you install one.

### 4.3 Load test history (why ADR-046)
| Run | Errors | Evaluate p95 | Asks in 5 min | Ask latency | API CPU |
|---|---|---|---|---|---|
| 2026-12-14, before any fix | 2.19% | 480 ms | 50 (3 OK) | up to 39 s | ~200% (thrashing) |
| 2026-12-16, one inference worker | 0.00% | 31 ms | 94 | mean ≈ 15.5 s | mean 30% (LLM calls queued on the worker) |
| 2026-12-16, LLM calls off the worker, unique questions | **0.00%** | **33.7 ms** | **274** | p50 4.46 s, p95 5.97 s | mean 81% |

The middle runs reused questions from earlier runs, so some were served from the LLM cache. The last run
gives every question a per-run suffix (`deploy/k6/load.js`). The 2026-12-16 runs used the fixed
`pipeline.py`, `hybrid.py` and `routes/ask.py` mounted into the 2026-12-15 image. The image was then
rebuilt from the final source (§3a headers run).

## 5. Decisions & deviations
- **ADR-042** Strict verdict lock: an answer never applies a rule to the person and never talks about its instructions.
- **ADR-043** The fact lexicon reads daughter/son and Tamil Nadu place names, so chat mode grounds gender and residency.
- **ADR-044** Inline scripts are pinned by hash in a per-page meta CSP; `'unsafe-inline'` stays only in the header policy, which every script must also pass.
- **ADR-045** The API sees the visitor's IP: a fixed compose subnet in `FORWARDED_ALLOW_IPS`, and no `trusted_proxies` in Caddy.
- **ADR-046** One inference worker for CPU work; LLM waits on the default pool; thread pools capped to `cpus`; `ASK_TIMEOUT_S`; Qdrant down → 503.
- **ADR-047** The ONNX int8 reranker stays off: +0.10 MRR, but 41.7 s per query on 2 cores.
- **Deviations from the phase file:**
  - **08.6 multi-arch:** a full `linux/arm64` buildx build under QEMU was not run on this box. On amd64 this box needs ~80 min per image, mostly Docker Desktop unpacking, and emulation is far slower. Instead:
    - the server's locked requirements were resolved for linux aarch64 (`var/logs/arm64-wheels.log`: 111 packages, torch 2.15.0);
    - the plan is "build on the VM" (`docker compose … up -d --build`, `docs/10` §5 step 7; the Dockerfile header has the buildx command).
  - **08.7 "add warm-up, LRU, answer cache":** these already existed from Phase 05 (`runtime.py` warm-up, `embed.py` LRU, `pipeline._AnswerCache`). They were measured, not added.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|
| Ask p95 15.1 s on Gemini (budget 6 s) | Slow answers on the free tier; progress shows at once | Your decision #15; option (b) needs a dev eval on a fresh Gemini quota (Phase 09 or v1.1) |
| Judge scores true "document does not state …" sentences as contradicted | Fully faithful 0.793 on dev; the same may happen on the final test run | #14 → one judge rubric line for negative claims and a re-judge (Groq only), Phase 09 |
| The judge flags general third-person rules as verdict leaks | Verdict-leak row stays ❌ until you decide | #4 |
| Embedding is serial on the VM (one inference worker) | One question's retrieval (~0.8 s) can wait behind another's at peak | Raise `INFERENCE_WORKERS` only on a bigger VM |
| No Ollama fallback in containers | The chain ends at Groq on the VM | Accept for v1, or install Ollama on the VM (RAM permitting); RUNBOOK notes it |
| arm64 image not built locally | First VM deploy builds it (~20–40 min on 2 OCPU, estimate) | Phase 09 RUNBOOK |
| This laptop stalls long jobs: one `make check` took 1 h 03 m (a clean rerun took 161 s); the ONNX dev run took 9 h overnight | Timings from this box need a quiet machine | Measured runs were repeated when it happened |

## 7. 🧑 Human actions needed
1. **#4:** decide whether a general rule given for "can my X get it?" is a verdict leak (q019, q028, q033, q070, q071 test; q022, q028, q042 dev).
2. **#14:** look at the 5 "document does not state …" claims in `eval/reports/2026-12-16-bd28d9b-dev/worst_cases.md` and say whether the judge or the answer is wrong.
3. **#15:** choose the ask latency budget: (a), (b) or (c) in §4.2.
4. **#12, #13:** review the Tamil added in Phase 08 (`ta.json` keys `Ask.shareQuestion`, `Privacy.s3Body`, `Privacy.s4Body`; `errors.ta.yaml` key `timeout`), plus the Tamil guard and fact patterns.
5. **#11:** run the git block below.

## 8. Changes needing human review
- Under `rules/`: none.
- Under `eval/golden/`: none. (`eval/reports/2026-12-16-bd28d9b-dev/` is new: a dev report.)
- `config/guard_lexicon.yaml` v4 and `config/fact_lexicon.yaml` v2 (Tamil patterns written by Claude; #13).
- Prompts: `answer.md` v7 and `understand.md` v5 (from the 08.1 fixes; this phase's dev eval ran on them).
- Must NOT be committed: `.env`, `deploy/.env` (both gitignored), `var/` (gitignored: logs, the ONNX model, k6 output, drill files), `eval/cache/` (gitignored). The ONNX model (`var/models/…`, 560 MB) is never committed.

## 9. Next phase readiness
- [x] Prod compose, Caddyfile, backup/restore, k6 and latency recipes exist for Phase 09.2–09.4.
- [x] Security checklist ticked; audits clean; containers hardened.
- [ ] Blockers for Phase 09: the live deploy needs your Oracle VM, DuckDNS name and `deploy/.env` (#8–#10). The final test eval (09.6) needs a fresh Gemini quota: today's is mostly spent (dev eval about 96 requests, latency run 41, live injection run).

## 10. Git: run these yourself
> **Superseded (2026-12-16):** this block was not run before Phase 09 started, and `git add -A` would now
> include Phase 09 too. Use the combined block in `docs/reports/PHASE-09-REPORT.md` §10, which tags both
> `phase-08` and `phase-09`.

Nothing to exclude: `.env`, `deploy/.env`, `var/` and `eval/cache/` are gitignored, and no file is over
50 MB. No changes under `rules/` or `eval/golden/`.
```
git status
git add -A
git commit -m "chore(hardening): abuse controls, injection suite, privacy retention, ONNX rerank and load tests" -m "Prod compose hardened; verdict lock (ADR-042); one inference worker, LLM calls off it, ask timeout and Qdrant-down 503 (ADR-046); ONNX int8 rerank stays off (ADR-047); k6 0% errors. Ask p95 on Gemini 15.1 s misses the 6 s budget (decision pending)." -m "Phase 08 report: docs/reports/PHASE-08-REPORT.md"
git tag -a phase-08 -m "Phase 08 complete: Hardening"
git push -u origin main --follow-tags
```
