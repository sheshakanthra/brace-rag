# Phase 06 Report: Evaluation, part 1 (pre-work, then stopped at the readiness gate)

| Field | Value |
|---|---|
| Status | ⚠️ **Partial: stopped at 🛑 06.1.** The four pre-eval tasks you asked for are done. 0 of 128 golden items are verified, so nothing can be scored yet. |
| Date | 2026-12-09 |
| Commit base | `5de274a` + uncommitted changes |
| Corpus / rules / thresholds version | `bb9d0054` / 7 of 22 rules verified (you are finishing 3 more; `rules/schemes/*` not touched) / **v2** (was v1) |

## Ship gate (partial)
The scored test-split run (06.9) waits for verified golden items. The new required row has its first
numbers from the 10-question dev smoke runs. These are **not** a score: the items are unverified.

| Metric | Target | Result | Pass | Required |
|---|---|---|---|---|
| Verdict leaks (judge, every answer) | = 0 | 1 of 5 answers (after-run), 2 of 8 (before-run) | ❌ | ✅ |
| Every other metric in docs/06 §8 | see §8 | not run: 0 verified items | – | ✅ |

The one leak in the after-run is real, and the pattern guard missed it. q028, answered by Groq: "**He** can
receive ₹750 per month … because he has completed 12th standard [1]." The guard now catches he/she forms,
with tests (§5). The before-run's two flags were general third-person statements (q028, q039), which I
read as judge false alarms. The judge audit (06.7) will measure how often that happens.

## 1. Summary
- **Golden review tool:** `uv run brace golden review [--from qNNN]` lets you verify golden items in your
  own terminal.
- **Failover:** a 429, a 503 or a timeout now moves to the next provider at once.
- **q006 fix:** an answer about a thinly documented scheme must now say what the document does not state,
  or it is not shown.
- **Verdict-leak judge:** a judge checks every eval answer for verdict leaks.

Stopped at 🛑: **verify golden items with the new tool**. The eval continues once ≥ 100 are verified.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| 1. Golden review | `packages/cli/src/brace_cli/golden_review.py`, `golden_cmd.py` (`review`), `brace_evals/golden.py` (+`verified_by`, `verified_on`), `eval/golden/README.md` §9, schema regenerated | Shows the question, expected behaviour, reason, verdicts, key points, and each quote highlighted in the page text, with the match score and any digits not on the page. Keys: [a]ccept / [e]dit / [s]kip / [q]uit. Accept is offered only for items with no validation error, changes only that item, and checks that no other item changed. Resumable. Typeahead is flushed before every prompt. Needs a TTY and `REVIEWER_NAME`. Tested on temporary fixtures only (18 tests). **I never ran it on `golden.yaml`.** |
| 2. Latency | `llm/providers.py`, `llm/client.py`, `llm/config.py`, `.env.example`, `brace eval full --fresh` | 429/503/timeout: next provider at once, no same-provider retry. Timeouts: understand 6 s, generate 8 s. `LLM_RETRY_SAME_PROVIDER=true` restores the old policy (used only for the "before" run). |
| 3. q006 / thin schemes | `answer/coverage.py`, guard `coverage` (6th guard), `prompts/answer.md` **v4**, `config/thresholds.yaml` **v2** (`thin_scheme_tokens: 100`), `config/guard_lexicon.yaml` **v3** (`not_stated`, `thin_purpose`), API runtime and eval CLI compute the thin set at start-up | Thin today: `nfbs`, `cm-uzhavar-pathukappu-oap`, `tn-destitute-widow-pension`. Regression tests: `packages/rag/tests/test_coverage.py` (18), with the real registry, the real NFBS chunk and the real misleading answer. |
| 4. Verdict-leak judge | `brace_evals/verdict_leak.py`, `prompts/judge_verdict_leak.md` v1, `brace eval full` (gate row + every leak listed), docs/06 §5.4 and §8 | JUDGE_CHAIN (Groq gpt-oss-120b first), temperature 0, cached; questions are PII-scrubbed. An answer the judge could not check fails the gate. |
| Guard follow-up | `config/guard_lexicon.yaml` (he/she verdict forms) | The leak the judge found; 6 new test cases. |
| Settings | `.claude/settings.json` | **Tightening only:** denies `brace golden review` to Claude, like `golden accept`. Please look at this diff. |

## 3. Definition of Done: evidence
The phase DoD cannot be met yet: it needs ≥ 100 verified items. These are the checks for what was done:

| Item | Command | Result |
|---|---|---|
| 1 Golden set ready | `uv run brace golden stats` | ❌ 128 items, **0 verified** (§7) |
| Golden review tool | `uv run pytest packages/cli/tests/test_cli_golden_review.py` | ✅ 18 passed |
| Failover | `uv run pytest packages/rag/tests/test_llm.py` | ✅ 43 passed (429/503/timeout fail over with no wait; 500 still retried; old mode switchable) |
| q006 regression | `uv run pytest packages/rag/tests/test_coverage.py` | ✅ 18 passed: the 2026-12-07 answer is never shown; the "admits the gap but still says who it is for" answer is never shown; an honest answer is shown |
| Leak judge | `uv run pytest packages/evals/tests/test_verdict_leak.py` | ✅ 6 passed |
| Prompt changed → retrieval eval | `make eval-retrieval` | ✅ ran: `dev: N=0 (excluded: other_split 77, unverified 51)`, nothing to score |
| 7 Green | `make check` | ✅ exit 0: 1076 passed, 1 skipped (needs a Qdrant server), coverage 93%; ruff, pyright 0 errors, eslint, prettier, tsc, i18n parity, vitest 4/4 |
| 2–6 | judge κ, calibration, test run, exports, CI gate | not started (after 🛑) |

## 4. Quality: latency before and after
Same 10 dev questions (`brace eval full --split dev --limit 10 --fresh`), cache skipped, real free-tier
models, run back to back on 2026-12-09 with the same code. Only the failover policy differed. N = 10, so p95
is close to the slowest question; free-tier load changes from minute to minute.

| Run | Policy | p50 total | p95 total | understand p50 / p95 | generate p50 / p95 | Outcomes |
|---|---|---|---|---|---|---|
| Phase 05 (2026-12-07, for reference) | retry same provider, 20 s, cached replies allowed | 10.1 s | 38.3 s | 1.7 / 22.9 s | 10.2 / 26.6 s | 9 answers, 1 abstain |
| **Before** (`eval/reports/2026-12-09-5de274a-latency-before/`) | retry same provider, 20 s | 15.5 s | **109.1 s** | 5.1 / 18.5 s | 6.8 / 91.4 s | 8 answers, 1 `RULE_UNVERIFIED`, **1 `SERVICE_DEGRADED`** |
| **After** (`eval/reports/2026-12-09-5de274a-latency-after/`) | fail over at once, 6 s / 8 s | 15.0 s | **28.3 s** | 3.0 / 7.2 s | 10.4 / 18.9 s | 5 answers, 1 clarify, 1 `RULE_UNVERIFIED`, **3 `SERVICE_DEGRADED`** |

- **p95 fell by about 4×. p50 did not move.** Gemini returned 503s and timeouts all afternoon. Retrying it
  made the worst question wait 109 s. Failing over now lands on Groq within seconds.
- **The cost: 3 of 10 questions had no answer** (`SERVICE_DEGRADED`, 1 with the old policy). The 8 s generate
  limit cut off Gemini 3.5 Flash-Lite (3 times) and 3.6 Flash (3 times). Groq hit its own 429 twice and
  returned an HTTP 400 once (`json_object` mode, probably). Ollama on CPU timed out every time, so as the
  last step at 8 s it never helps. 🛑 **Your call** (§7.3).
- Even the after-run's p95 is far above the 6 s target: when Gemini fails, a question pays for the failed
  attempt (up to 8 s) and then Groq's time.

## 5. Decisions & deviations
- **ADR-030:** `brace golden review` is the only tool that writes `verified`, `verified_by` and `verified_on`.
- **ADR-031:** fail over at once on 429/503/timeout; 6 s / 8 s timeouts; `--fresh` for latency runs.
- **ADR-032:** thinly covered schemes. Thinness is measured **over the whole index**, not over the retrieved
  chunks. The per-question version flagged a well-documented State pension in q005 and added noise to that
  answer, so I replaced it. Thresholds move to v2, so Phase 06 calibration will write **v3** (the phase file
  says v2).
- **ADR-033:** judge-based verdict-leak check, now a required ship-gate row (docs/06 §8). I also added the
  he/she guard patterns, because the judge's first real catch showed the gap.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|
| 8 s generate timeout: 3 of 10 `SERVICE_DEGRADED` on a bad free-tier afternoon | fewer answers when Gemini is slow | your decision (§7.3); then 08 |
| Ollama as the last step cannot answer within 8 s on CPU | the local fallback is useless for `generate` | 08 (longer timeout for the last step, or a smaller model) |
| Groq returned HTTP 400 on one answer | one fallback lost | 06 error analysis |
| The leak judge flags general third-person statements (2 in the before-run) | false alarms count against a "= 0" gate | 06.7 judge audit; change the prompt only on evidence, on dev |
| Thin threshold 100 is a heuristic (`nfbs` scores 98, `igndps` 106) | a scheme near the line can flip if the corpus changes | 06.8: check against verified items |
| q008 answered by Groq: "உணவுப் பொருள் வழங்குபவர்" (food supplier) for "breadwinner" | bad Tamil | 06 model comparison (already listed in Phase 05) |
| Golden q006 `key_points` say "For the breadwinner of a BPL family", the same misleading wording | the item rewards the wrong answer | you (§7.2) |

## 7. 🧑 Human actions needed
1. 🛑 **Verify golden items with the new tool** (≥ 100 needed; 0 now). In your own terminal:
   ```
   export REVIEWER_NAME="Your Name"          # PowerShell: $env:REVIEWER_NAME = "Your Name"
   uv run brace golden review                # resumes where you stopped; --from q040 to jump
   ```
   Readiness gaps besides verification (from `eval/golden/STATS.md`): **cross-lingual items 15 / ≥ 20**, so
   5 more are needed (question in one language, evidence document in the other), and Tamil items 49 / ~50.
   Every category group and every scheme already has enough items *drafted*. Once verified, each scheme
   still needs ≥ 3 verified items.
2. **Fix q006 while reviewing it** ([e]dit). Suggested `key_points` (your wording decides):
   `"The document lists the breadwinner of a BPL family, aged 18 to 59, as the condition"` and
   `"The document does not state what the benefit is or when it is paid"`. Check q008 and q086 the same way.
3. **Decide the generate timeout:** keep 8 s (p95 28 s, more "service busy" replies), or try 10–12 s. That
   is one `.env` line, `LLM_TIMEOUT_GENERATE_S`. I can re-measure with `--fresh` after you choose.
4. **Add to your `.env`** (optional: the defaults are already these values):
   ```
   LLM_TIMEOUT_UNDERSTAND_S=6
   LLM_TIMEOUT_GENERATE_S=8
   LLM_RETRY_SAME_PROVIDER=false
   ```
5. **Check the thin-scheme list:** `nfbs`, `cm-uzhavar-pathukappu-oap`, `tn-destitute-widow-pension`. Do these
   three really get only a list or table line in the corpus? Is any other scheme just as thin?
6. Rules: finish `pm-kisan`, `cmchis` and `bc-mbc-scholarships` as planned (I did not touch `rules/schemes/*`).

## 8. Changes needing human review
- Under `rules/`: **nothing changed.**
- Under `eval/golden/`: `README.md` (new §9, new table row), `schema/golden.schema.json` (regenerated: adds
  `verified_by` and `verified_on`), `STATS.md` (regenerated). **`golden.yaml` not touched.**
- `config/`: `thresholds.yaml` v2, `guard_lexicon.yaml` v3. Prompts: `answer.md` v4, new `judge_verdict_leak.md` v1.
- `.claude/settings.json`: two new **deny** rules (`brace golden review`).
- New eval reports: `eval/reports/2026-12-09-5de274a-latency-before/`, `…-latency-after/`, `…-dev/` (retrieval, N = 0).
- Anything that must NOT be committed: nothing in the change set (`eval/cache/` is gitignored).

## 9. Next phase readiness
- [x] Tooling for 06.1: the review tool, plus the leak judge built into `eval full`.
- [ ] **Blocker:** ≥ 100 verified golden items (now 0) and 5 more cross-lingual items. Then I continue from
  06.2 (evidence assist), 06.3 (faithfulness judge) and the rest.

## 10. Git: run these yourself (optional mid-phase commit; the `phase-06` tag comes when the phase ends)
```
git status
git add -A
git commit -m "feat(eval): golden review tool, fast LLM failover, thin-scheme guard, leak judge" -m "brace golden review for human verification; 429/503/timeout fail over at once (p95 109 s to 28 s); answers on thinly covered schemes must say what the documents do not state (q006); judge-based verdict-leak check in eval full." -m "Phase 06 report (partial): docs/reports/PHASE-06-REPORT.md"
git push -u origin main
```
