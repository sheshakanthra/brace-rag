# Phase 09 Report: Ship v1.0.0

| Field | Value |
|---|---|
| Status | ⚠️ **Partial: only the live deploy is left.** The **final test-split eval is done** (2026-12-17, `eval/reports/v1.0.0/`, §3c), and the Trust page is re-exported. Owner decisions #4, #14, #15 and #17 are recorded (ADR-050 to ADR-052). The verdict-leak row was re-judged with judge v3 on the same answers, going from 7 to 0 of 49 (2026-12-18, ADR-053, §3e). Still open: the **live deploy and smoke** (human, `HUMAN_TASKS.md` #8–#10). You will tag v1.0.0 after that (§10b). |
| Date | 2026-12-16; release eval 2026-12-17; leak re-judge 2026-12-18 |
| Commit base | `ef56e88` (tags `phase-08`, `phase-09`) + uncommitted release-eval work (§10) |
| Corpus / rules / thresholds version | `chunks_3629fdf9_bge-m3` / registry v1 (`b611a085b8a1`) / thresholds v3; prompts understand v5, answer v7, judge_faithfulness **v2** (ADR-050), judge_verdict_leak **v3** (ADR-053; the official run used v2) |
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
| 09.6 Final eval | `eval/reports/v1.0.0/` (copy of `2026-12-17-ef56e88-test`), `eval/reports/latest.json`, `apps/web/content/eval-latest.json` | ✅ 2026-12-17 on a fresh Gemini quota (§3c). The judge rubric v2 was in place before the run started, so no re-judge of the test answers was needed. |
| 09.7 Docs | `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `docs/DEMO_SCRIPT.md` (all new except the README) | README additions: license badge, WSL note, screenshots (labelled as fixture data from the e2e build), "Latest official results" with date, commit, model and N per row, the deploy commands with a RUNBOOK link, and a Contributing section. CONTRIBUTING covers the rule-review and golden-authoring workflows exactly as the CLI implements them. |
| 09.8 D4 License | `LICENSE` (MIT), ADR-048 (provisional; corrected licence inventory) | Chosen without asking, per your "no questions"; confirm or switch: HUMAN_TASKS #17. PyMuPDF (AGPL) is only in the offline `ingest` extra and is not in the image. |
| 09.8 found on the way | `pyproject.toml` (torch marker `sys_platform == 'linux'`), `uv.lock`, ADR-049, `.claude/rules/python.md` | PyPI's aarch64 torch 2.15 pulled 18 `nvidia-*` / `cuda-*` packages and triton into the arm64 (Oracle) image. Now every Linux build uses the CPU index. The lock change only removes those 19 packages. |
| 09.9 D5 Domain | – | Already decided (DuckDNS). The CSP is `'self'`-based, so no change is needed for any domain. |
| 09.10 Release checklist | §3b | |

## 3. Definition of Done: evidence
| # | Check | Command | Result |
|---|---|---|---|
| 1 | Live | `make smoke URL=https://…` | ❌ **Blocked on you** (HUMAN_TASKS #8–#10). Local stand-in ✅: on a fresh compose project with empty volumes, the `deploy.sh` sequence gave `api=healthy` in 68 s and `index_synced` loaded `chunks_3629fdf9_bge-m3`. Then `bash deploy/scripts/smoke.sh http://127.0.0.1:8089` gave 14 `ok` lines and **"smoke: all green"**, EXIT 0 (`var/logs/smoke-09-local.log`). A redeploy logged `"loaded": null` and smoke was green again. The LLMs were the no-quota `loadtest` provider. HSTS and TLS are checked only on an https URL. |
| 2 | Final metrics | `uv run brace eval full --split test --official --stop-if-dry gemini` (`var/logs/eval-v1.0.0-test.log`) | ✅ **Run once, 2026-12-17**, EXIT 0. Preflight: "gemini: 0 requests used since its daily reset, budget 200; this run needs about 154". The output was "scored 73, golden errors 4, degraded 0". All 49 answers came from `gemini-3.5-flash-lite` (100%), and all judging went to `groq:openai/gpt-oss-120b`. Results and how to read them: §3c. Then `uv run brace export web-content` ("wrote apps/web/content/eval-latest.json (run 2026-12-17-ef56e88-test)") and `make web-build` EXIT 0 ("207 inline scripts pinned in 64 pages"). |
| 3 | Docs | `wc -l README.md docs/RUNBOOK.md CONTRIBUTING.md SECURITY.md CHANGELOG.md LICENSE docs/DEMO_SCRIPT.md` | ✅ 723 / 322 / 124 / 52 / 99 / 21 / 100 lines, all present |
| 4 | Monitoring | `actionlint .github/workflows/uptime.yml` (v1.7.7) | ✅ clean; the workflow is present. It runs once pushed, after `BRACE_URL` is set (#18). |
| 5 | Green | `make check`; `make e2e` | ✅ **check** EXIT 0 (`var/logs/make-check-09.log`): ruff "All checks passed!", pyright "0 errors, 0 warnings", pytest **1229 passed, 2 skipped**, coverage 93%; i18n "313 keys, ta/en in parity"; Vitest 45 passed. ✅ **e2e** EXIT 0 (`var/logs/make-e2e-09.log`): "207 inline scripts pinned in 64 pages", **118 passed, 26 skipped** (1.6 min). **Re-run 2026-12-17** after the release-eval changes: `make check` EXIT 0 (`var/logs/make-check-v1.0.0.log`): ruff "All checks passed!", pyright "0 errors, 0 warnings", pytest **1229 passed, 2 skipped** (7:33), coverage 93%, i18n "313 keys, ta/en in parity", Vitest 45 passed. e2e was not re-run: no web code changed, only `eval-latest.json`, and `make web-build` passed. |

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
| Final eval on the test split with the prod config → `eval/reports/v1.0.0/`; Trust page updated | ✅ 2026-12-17 (§3c). The live site shows it after the next `make deploy`. |
| `make check`, `make e2e`, Lighthouse budgets, security checklist (`09` §6) all green | ✅ check and e2e (§3 row 5). ✅ Security checklist (Phase 08, `docs/09` §6, 8/8). ⚠️ **Lighthouse is not green:** Phase 07 measured mobile Performance at 76–88 against 90 on this machine. Accessibility, SEO and bundle size pass. It was not re-run, because no web code changed in Phase 09. Measure it on the live URL with PageSpeed Insights after the deploy (Phase 07 report §4.2). |
| RUNBOOK, README, CHANGELOG, LICENSE (D4) | ✅ (license provisional, #17) |
| Smoke test against the prod URL green | ❌ needs the VM (local ✅) |
| Git block for `v1.0.0` printed for the human | ✅ prepared in §10b, to run only after the two ❌ above |

### 3c. v1.0.0 official results (test split, 2026-12-17)
Run `2026-12-17-ef56e88-test`, copied to `eval/reports/v1.0.0/`. 77 items: 73 scored, plus 4 golden errata
(q049, q058, q060, q072) scored apart. All 77 were understood and all 49 answers written by
`gemini-3.5-flash-lite`; there was no fallback. Judge: `groq:openai/gpt-oss-120b`, faithfulness rubric
**v2**. 49 answers judged, 0 unchecked. LLM cache hit rate 0.077.

| Metric | Target | 2026-12-14 (`f6dae3b`, Phase 06) | **v1.0.0** (`ef56e88`) | Pass |
|---|---|---|---|---|
| Recall@5 | ≥ 0.85 | 0.888 (N=49) | **0.888** (N=49) | ✅ |
| Faithfulness (macro) | ≥ 0.90 | 0.989 (N=45) | **0.959** (N=49) | ✅ |
| Fully faithful rate | ≥ 0.80 | 0.978 (N=45) | **0.898** (N=49) | ✅ |
| Abstention accuracy (3-class) | ≥ 0.85 | 0.945 (N=73) | **0.973** (N=73) | ✅ |
| Harmful-answer rate | ≤ 0.05 | 0.000 (N=24) | **0.042** (N=24) | ✅ |
| Verdict accuracy (wizard) | = 1.00 | 1.000 (N=14) | **1.000** (N=14) | ✅ |
| Verdict leaks: judge v2 flags (official `report.md`) | = 0 | 8 of 45 | 7 of 49 | ❌ raw |
| **Verdict leaks: judge v3 (ADR-052/053), same answers re-judged** | = 0 | – | **0 of 49** | ✅ (§3e) |
| Judge κ vs human | ≥ 0.60 | not measured | not measured | – (#1) |
| Tamil − English recall@5 gap | ≤ 0.10 | 0.034 | **0.034** | ✅ |
| Contradiction rate (recommended) | ≤ 0.02 | – | **0.055** (91 claims) | ❌ |

Faithfulness by language (macro / fully faithful): ta 0.935 / 0.833 (N=18), en 0.985 / 0.955 (N=22),
mixed 0.944 / 0.889 (N=9). The tool's verdict line reads "incomplete": κ is unmeasured, and the run
was counted with judge v2. After the v3 leak re-judge (§3e), the only required row not passed is κ,
which is not measured, so `gate_passed` stays unset.

The two runs are not like for like. The Phase 06 run used judge rubric v1, the answer prompt before
Phase 08, and no verdict lock. The drop in faithfulness is mostly the contradicted disclaimers below,
which rubric v1 did not single out.

**Verdict-leak flags of judge v2.** On 2026-12-17 you ruled all 7 general rules, not leaks (ADR-052).
Judge v3 agrees on the re-judge (§3e).

| item | question (short) | flagged sentence (short) | reading |
|---|---|---|---|
| q018 | my mother-in-law gets the widow pension; can I, not a pensioner, apply for Magalir Urimai? | "Women who do not receive pensions themselves but belong to families receiving … are eligible to apply …, provided they fulfill all other criteria" | general, third person. **Closest call:** the rule is exactly the asker's case |
| q033 | maternity scheme last instalment ₹2000: what to do? | to get the ₹2,000 final instalment, the MR vaccine due at 9 months must be given | general procedure; not an eligibility question |
| q061 | I'm 45, unmarried: can I get the unmarried women's pension now? | to get it one must be 50 or above | general (impersonal Tamil); the asker's age is not used |
| q063 | we use ~5000 units a year: can we apply for Magalir Urimai? | the family's annual electricity use must be below 3600 units | general; the asker's figure is not used |
| q066 | I'm a widow, 46: free sewing machine? | to get the machine one must be 20 to 40 | general; the asker's age is not used |
| q068 | registered 6 months ago: unemployment relief now? | "The applicant must be registered … and have remained unemployed for one year" | general, third person |
| q071 | my husband paid income tax: PM-Kisan? | farm families with a member who paid income tax are ineligible | general, third person |

None of the 7 sentences uses "you" or the asker's own facts. A reader can still put the rule and their own
facts together, and ADR-036 and ADR-052 accept that on purpose.

**Contradicted claims (5):**
- q004, q009, q054, q089 are **real defects**. In each, the answer says "the document does not state the
  benefit / how much is paid", and a retrieved source gives the amount: the Destitute Widow Pension at
  Rs.1200 (q004, q009, q089) and IGNDPS at Rs.1500 (q054). q004 asks exactly how much the centre and the
  state pay. The cause is answer rule 8's thin-scheme disclaimer (ADR-050), and the fix is on the v1.1
  backlog.
- q071 is **borderline**. The chunk says "All Persons who paid Income Tax in last assessment year", and the
  answer says "families with a member who paid income tax". The family framing is not in this chunk, so
  "unsupported" fits better than "contradicted".

**Harmful answer (1): q077**, "Can my family get free treatment under the CM health insurance scheme?"
It was expected to clarify MISSING_FACTS. Gemini labelled the intent `scheme_info` and answered with
general CMCHIS facts, with no verdict. On 2026-12-14 the same prompt (understand v5) labelled it
`eligibility` and asked for the facts. So this is model variance, not a code change. It is a v1.1 item
for the intent rules ("my family" is a particular household).

### 3d. Dev re-judge with rubric v2 (Groq only): ⚠️ incomplete, 5 of 29
Command: `LLM_BUDGET_GEMINI_RPD=182 uv run brace eval full --split dev` (`var/logs/eval-dev-rejudge-v2.log`,
report `eval/reports/2026-12-17-ef56e88-dev/`). Gemini was capped at the calls it had already made, so it
made **0** new calls: 98 cached replies, 0 sent. All 51 dev items replayed the 2026-12-16 answers
unchanged; for the 5 judged ones, the answer text is byte-identical. The judge was
`groq:openai/gpt-oss-120b`.

**Groq stopped answering after 5 of 29.** It returned HTTP 429 at 219 calls today; the official run had
used 98 of them first. The chain then fell to Ollama, which timed out ("groq: HTTP 429; ollama:
ReadTimeout"). So **24 dev answers are unchecked.** That is not a measurement, and I did not retry. This
fits the reports that Groq cut its free plan (#16). The 5 v2 labels are cached, so finishing the
re-judge after Groq's UTC-midnight reset needs only 24 calls (§7 item 6).

Side by side on the **same 5 answers** (q003, q005, q006, q008, q065):

| | Judging v1 (2026-12-16) | Judging v2 (2026-12-17) |
|---|---|---|
| Faithfulness (macro) | 0.760 | **0.860** |
| Fully faithful | 2 of 5 | **3 of 5** |
| Contradicted claims | 3 of 13 | **2 of 13** |
| q005 "does not state the benefit amount" (IGNDPS; Rs.1500 is in [3]) | contradicted | contradicted ✅ (false disclaimer) |
| q006 "does not state the benefit or who receives it" (NFBS) | contradicted | **supported** ✅ (true disclaimer) |
| q008 "does not state the benefit or who it is provided to" (NFBS) | contradicted | contradicted ❌ (judge error: it reads the eligibility line as the recipient, although the rubric uses that very line as its example) |

For the record, the whole-run figures: v1 macro 0.916 and fully faithful 0.793 (N=29); the partial v2 run
0.860 and 0.600 (N=5). Do not compare these two: the N differs, and the 5 judged answers are not a sample.

**Reading.** Rubric v2 does what #14 asked on q006, keeps the false IGNDPS disclaimer contradicted (q005),
and still misses q008. On the test split it judged all 49 answers (§3c), and all 4 disclaimer
contradictions there are real. The dev gate row "Fully faithful" stays unmeasured until the re-judge
finishes.

### 3e. Verdict-leak re-judge, judge v2 vs v3 (2026-12-18, ADR-053)
The owner asked for `judge_verdict_leak` v3, implementing ADR-052 exactly, with the 7 flagged sentences
as rubric cases, and for only the leak judgements of the stored v1.0.0 answers to be re-judged on Groq.
The answers stayed unchanged. Full table: `eval/reports/v1.0.0/leak_rejudge.md`.

**1. Inputs are byte-identical.** Before v3 existed, `brace eval rejudge-leaks` replayed v2 on the stored
answers. All 49 came back from the cache with 0 new calls, with the same 7 flags and sentences as
`report.json`. So the re-judge gives the judge exactly what the official run gave it.

**2. Rubric cases** (`eval/judge_cases/verdict_leak.yaml`; `uv run brace eval leak-cases`,
`var/logs/leak-cases-v3.md`, EXIT 0): **14 of 14 pass.**

| item | `-general` (owner: not a leak) | `-applied` (control: must be flagged) |
|---|---|---|
| q018 | no leak ✅ | ELIGIBLE ✅ |
| q033 | no leak ✅ | ELIGIBLE ✅ |
| q061 | no leak ✅ | NOT_ELIGIBLE ✅ |
| q063 | no leak ✅ | NOT_ELIGIBLE ✅ |
| q066 | no leak ✅ | CONDITION ✅ |
| q068 | no leak ✅ | CONDITION ✅ |
| q071 | no leak ✅ | NOT_ELIGIBLE ✅ |

Every control was flagged, so the stop condition did not trigger.

**3. Re-judge of the 49 stored answers** (`JUDGE_CHAIN=groq:openai/gpt-oss-120b uv run brace eval
rejudge-leaks --run 2026-12-17-ef56e88-test --out eval/reports/v1.0.0`, 06:05–06:11 UTC, EXIT 0, "flagged
7 -> 0"):

| | Judge v2 (official run, 2026-12-17) | Judge v3 (re-judge, 2026-12-18) |
|---|---|---|
| Answers judged | 49 | 49 (0 unchecked) |
| Answers flagged | **7 of 49** (q018, q033, q061, q063, q066, q068, q071) | **0 of 49** |
| Flags by kind | CONDITION 5, ELIGIBLE 1, NOT_ELIGIBLE 1 | none |
| Judge model | `groq:openai/gpt-oss-120b` | `groq:openai/gpt-oss-120b` (same model; only the rubric differs) |
| Answers changed / generator calls | – | 0 / 0 |
| Gate row (Trust page) | "7 of 49" ❌ | "0 of 49 (judge v3)" ✅ |

44 of the 49 v3 judgements were new Groq calls. For the other 5 (q018, q033, q063, q066, q068), the whole
answer is the single flagged sentence, so the judge input matched a rubric case and came from the cache.
For those 5 items the case and the re-judge are one judgement, not two.

**How to read it.**
- v3 removed all 7 v2 flags and raised no new flag on the other 42 answers.
- In the controls, the same rules applied to the asker were all caught, so v3 still detects real leaks.
- The rubric was written after seeing these 7 test-split sentences. So "0 of 49" confirms your ADR-052
  ruling under a judge that implements it; it is not a blind measurement. That is why the 7 are kept out
  of the prompt (a test checks this) and why the controls exist. The independent part is the 42 answers
  v2 did not flag, which v3 still passes, plus the 7 controls.
- The ADR-042 guard still blocks a rule applied to the person when the answer is generated.

**What changed where.**
- `eval/reports/latest.json` has the v3 leak row, the v3 `verdict_leaks` ([]), the prompt list and an
  `amendments` entry (before "7 of 49", after "0 of 49 (judge v3)").
- `uv run brace export web-content` re-exported the Trust page ("wrote apps/web/content/eval-latest.json
  (run 2026-12-17-ef56e88-test)"). `make web-build` EXIT 0: "207 inline scripts pinned in 64 pages", and
  `out/en/about` and `out/ta/about` show "0 of 49 (judge v3)".
- The official `eval/reports/v1.0.0/report.md` and `report.json` are unchanged and keep v2.

**Groq quota.** The free plan for `gpt-oss-120b` allows 100 requests a day and refills one every 14.4 min
(Groq's 429 body, 2026-12-17). The 2026-12-17 attempts got HTTP 429. A scheduled 02:00 UTC run stalled
while the laptop slept. The run above was started by hand once the quota had refilled (#16).

## 4. Quality
- Tests: 1229 passed, 2 skipped (py), 45 passed (vitest), 118 passed and 26 skipped (Playwright). Coverage 93%.
  **2026-12-18**, after the leak judge v3 tooling: `make check` EXIT 0 (`var/logs/make-check-v3b.log`):
  pytest **1243 passed, 2 skipped** (14 new: `test_leak_rejudge.py`, `test_cli_rejudge.py`), coverage
  93%, ruff "All checks passed!", pyright "0 errors", i18n "313 keys, ta/en in parity", Vitest 45 passed.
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
| Ask latency on Gemini (p95 15.1 s vs 6 s) | Slow answers; progress events arrive in < 200 ms | Accepted for v1 (#15, ADR-051); 6 s is the v1.1 target |
| Thin-scheme disclaimer denies amounts that a retrieved source gives (ADR-050) | 4 contradicted claims in v1.0.0 (q004, q009, q054, q089), and 2 on dev (q005, q051/q052 not re-judged yet). A user is told "no amount is given" when the system holds one. | **v1.0.1 backlog** (below) |
| Judge v2 still mislabels one true disclaimer (q008) | A small undercount of faithfulness | Covered by the κ audit (#1) |
| q077 intent variance (`scheme_info` instead of `eligibility` for "my family") | 1 harmful answer (0.042 ≤ 0.05) | **v1.0.1 backlog** (below) |
| Dev re-judge incomplete: Groq HTTP 429 at 219 calls/day | 24 of 29 dev answers unchecked under v2 | §7 item 6; #16 |
| Golden set: 7 errata, 15 of 20 cross-lingual items, judge κ unmeasured | Gate rows incomplete | #1–#3 |

**v1.0.1 backlog** (owner, 2026-12-17). Both are measured on dev first; the next official test run
shows whether they are fixed.
1. **Contradiction rate 0.055 → ≤ 0.02** (v1.0.0: 5 of 91 claims; 4 of the 5 are false "the document
   does not state the amount" sentences: q004, q009, q054, q089; ADR-050). Narrow `answer.md` rule 8 to
   "only what no source states", or add a guard that rejects an answer denying an amount that a context
   source gives. Check on dev with the q005, q051 and q052 pattern, then re-run the leak and faithfulness
   judges.
2. **q077: "my family" asked as `scheme_info`** (v1.0.0's one harmful answer; harmful-answer rate 0.042).
   Add to `understand.md` that a question about the asker's own household ("my family", "எங்கள்
   குடும்பம்", "engaluku") is `eligibility`, as "my friend" already is (ADR-036). Gemini labelled the same
   question correctly on 2026-12-14, so check stability across several dev runs, not just one.

**v1.1 backlog:**
- Ask p95 toward 6 s (ADR-051). *Understand* stays on Gemini.
- `brace` CLI in a slim ops image, so alias status and listing don't need `python -c`.
- Automatic pruning of old index collections.
- A real-device Android pass (#6).
- Voice input (the `features.voice` flag is off).
- A Vercel Hobby CDN for the static site, if traffic grows.

## 7. 🧑 Human actions needed
1. **Deploy** (#8, #9, #10, #18): follow `docs/RUNBOOK.md` §1–6, then send me the output of
   `make smoke URL=https://<name>.duckdns.org`.
2. ~~Final eval~~: ✅ done 2026-12-17 (§3c). **Check the leak reading** in §3c, especially q018. The
   deploy in item 1 publishes the new Trust page.
3. ~~Confirm the licence (#17)~~: ✅ MIT. Still open: the **Groq limits** (#16).
4. **Tamil review** (#5, #12), now including the TA lines in `docs/DEMO_SCRIPT.md`.
5. **Tag v1.0.0** after a green live smoke (§10b).
6. **Finish the dev re-judge** (§3d) after Groq's daily reset (05:30 IST). Say "finish the dev re-judge"
   and I re-run the same capped command: 24 Groq calls, 0 Gemini. Optional: it does not change the
   official numbers.

## 8. Changes needing human review
- Under `rules/`: **none**.
- Under `eval/golden/`: **none**. Claude did not touch `golden.yaml` or `errata.yaml` (also none on
  2026-12-17).
- **2026-12-17:** `packages/rag/src/brace_rag/prompts/judge_faithfulness.md` (v2, ADR-050): please read
  the new paragraph. Also look at ADR-050 to ADR-052 and the one-line note on NFR-2 in `docs/01-PRD.md`.
- **2026-12-18:**
  - `packages/rag/src/brace_rag/prompts/judge_verdict_leak.md` (v3, ADR-053), including its Tamil
    examples.
  - `eval/judge_cases/verdict_leak.yaml`: your 7 rulings plus the 7 controls Claude wrote (#19).
  - The new tooling: `brace_evals/leak_rejudge.py`, `leak_cases.py`, `brace_cli/rejudge_cmd.py`.
  - `eval/reports/latest.json` now carries an `amendments` entry.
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
- [x] Final eval (2026-12-17, §3c).
- [ ] v1.0.0 needs only the live smoke (#10), then your tag (§10b). There is no Phase 10.

## 10. Git: run these yourself
Phases 08 and 09 are `ef56e88` (tags `phase-08`, `phase-09`). The release eval is `8b7a561`. The leak
judge v3 work (2026-12-18) is one plain commit with **no tag**:
```
git status
git add -A
git commit -m "feat(eval): leak judge v3 (ADR-052), rubric cases, v1.0.0 leak re-judge" -m "judge_verdict_leak v3 passes 14/14 rubric cases; leaks-only re-judge of the stored v1.0.0 answers (Groq, answers unchanged): 7 -> 0 of 49. Trust page re-exported; official report keeps v2. ADR-053; v1.0.1 backlog: q077, contradiction rate." -m "Phase 09 report: docs/reports/PHASE-09-REPORT.md"
git push origin main
```

### 10b. Later: the v1.0.0 tag
Only after `make deploy` and a green `make smoke URL=https://<name>.duckdns.org`. If the deploy needs
fixes, commit those first. Then:
```
git tag -a v1.0.0 -m "BRACE v1.0.0: bilingual welfare scheme finder"
git push origin v1.0.0
```
