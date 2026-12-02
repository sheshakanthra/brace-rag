# PHASE 06 · Evaluation: the proof
**Goal:** ≥ 100 (target 120) verified, hand-written golden items; recall@k, faithfulness and abstention
accuracy computed exactly as defined; thresholds calibrated on dev; one official run on test; the ship-gate
verdict.
**Effort:** M (+ human) · **Depends on:** 05; all rules verified (Phase 04 human task)
**Read first:** `docs/06-EVALUATION.md` (all), `.claude/rules/golden-set.md`

## Tasks
- [ ] **06.1 Readiness gate:** `uv run nalam golden stats`.
  - Need ≥ 100 verified non-example items, composition close to `06` §3, ≥ 20 cross-lingual items, and
    ≥ 3 per scheme.
  - If short: **stop and list exactly which strata need how many items** (you never write them). 🛑 Wait
    for the human.
- [ ] **06.2 Evidence assist:** `uv run nalam golden suggest-evidence <id>` writes candidate spans to
  `eval/golden/suggestions/<id>.yaml`. The human accepts them with `uv run nalam golden accept <id>`.
  Use it for answer items that lack evidence.
- [ ] **06.3 Faithfulness judge:**
  - `prompts/judge_faithfulness.md` (versioned).
  - One call per answer: decompose → label supported / unsupported / contradicted with a source id.
  - JUDGE_CHAIN uses a different model family from the generator; temperature 0; cached.
  - Macro and micro faithfulness, fully-faithful rate, contradiction rate.
- [ ] **06.4 Abstention metrics:** 3-class accuracy, binary accuracy, 3×3 confusion matrix, harmful-answer
  rate, over-abstention rate, reason-code agreement.
- [ ] **06.5 Eligibility metrics:** verdict accuracy in wizard mode (profile → engine); fact-extraction
  precision and recall in chat mode.
- [ ] **06.6 Secondary metrics:** citation precision, latency p50/p95 per stage, tokens per provider,
  cache hit rate, invalid-item count (D1).
- [ ] **06.7 Judge audit:**
  - `uv run nalam eval judge-sample --n 30` (stratified) → `eval/judge_audit/sample-<date>.csv`.
  - 🧑 The human labels it into `eval/judge_audit/labels-<date>.csv` (human-only file).
  - `uv run nalam eval judge-agreement …` reports agreement and κ. If κ < 0.60, switch the judge model or
    prompt, re-run, and report both.
- [ ] **06.8 Calibration (dev only):** `uv run nalam eval calibrate --split dev` (`06` §7). Write
  `config/thresholds.yaml` v2 with a `calibration:` block.
- [ ] **06.9 Official run (test, once):**
  - `uv run nalam eval full --split test` → `eval/reports/<date>-<sha>/` with `report.md` containing:
    ship-gate table ✅/❌, all slices with N, confusion matrix, the 10 worst cases with traces, versions,
    cost (₹0) and tokens.
  - Update `eval/reports/latest.json`.
- [ ] **06.10 Exports and CI:**
  - `uv run nalam export web-content` writes `apps/web/content/eval-latest.json` (+ `schemes.json` for
    static scheme pages).
  - Update `eval/baselines/retrieval.json` with a justification line.
  - Confirm the CI retrieval gate works (simulate a regression in a test, then revert).
- [ ] **06.11 Error analysis:** group failures by cause (retrieval miss, chunking, OCR text, rule, prompt,
  guard false positive, judge error). For each, give a concrete fix and the phase that fixes it.

## 🛑 Decision
If any **required** ship-gate metric fails, present the error analysis and options: fix now (re-run on dev
→ test once more), or continue to Phase 07 and fix in Phase 08. The human chooses.

## 🧑 Human
Finish the golden set (≥ 100 verified). Label the 30 judge items. Read the worst cases and sanity-check
them.

## Definition of Done
| # | Check | Command / evidence |
|---|---|---|
| 1 | Golden set ready | `uv run nalam golden stats` → ≥ 100 verified, composition table |
| 2 | Judge validated | κ and raw agreement reported (≥ 0.60 or documented action) |
| 3 | Calibrated | `config/thresholds.yaml` v2 with calibration block (dev split) |
| 4 | Official numbers | test-split report with the ship-gate table and every slice with N |
| 5 | Exports | `apps/web/content/eval-latest.json` and `schemes.json` exist |
| 6 | CI gate | retrieval regression gate demonstrated |
| 7 | Green | `make check` |

## Report and git
Suggested commit: `feat(eval): hand-written golden set metrics, faithfulness judge, calibration and ship gate`.
Put the ship-gate table at the very top of the report. Print the git block, then **STOP**.
