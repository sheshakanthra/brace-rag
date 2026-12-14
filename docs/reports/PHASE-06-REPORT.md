# Phase 06 Report: Evaluation

| Field | Value |
|---|---|
| Status | ✅ **Done, with one failing required row.** The official test run is complete (2026-12-14): 8 of 10 required rows pass. **Verdict leaks fail (8 of 45)** and go to Phase 08 (§6d). Judge κ waits for your labels (`docs/reports/HUMAN_TASKS.md` #1). |
| Date | 2026-12-09, finished 2026-12-14 |
| Commit base | `f6dae3b` + uncommitted changes |
| Corpus / rules / thresholds | index `chunks_3629fdf9_bge-m3` / rules registry v1, 22 of 22 verified / **v3** (calibrated on dev) |
| Golden set | 128 items, 128 verified; 7 golden errata (`eval/golden/errata.yaml`): 3 in dev, 4 in test |

## Ship gate: official test split (run once, 2026-12-14)
Report: `eval/reports/2026-12-14-f6dae3b-test/report.md`. Command:
`LLM_EVAL_PATIENCE_S=180 uv run brace eval full --split test --official --stop-if-dry gemini` (ADR-039).
Gemini 3.5 Flash-Lite understood all 77 items and wrote all 45 answers (100%). No fallback model
answered.

| Metric | Target | Test result | Pass | Required |
|---|---|---|---|---|
| Recall@5 | ≥ 0.85 | 0.888 (N=49) | ✅ | ✅ |
| Faithfulness (macro) | ≥ 0.90 | 0.989 (N=45) | ✅ | ✅ |
| Fully faithful rate | ≥ 0.80 | 0.978 (N=45) | ✅ | ✅ |
| Abstention accuracy (3-class) | ≥ 0.85 | 0.945 (N=73) | ✅ | ✅ |
| Harmful-answer rate | ≤ 0.05 | 0.000 (N=24) | ✅ | ✅ |
| Verdict accuracy (wizard mode) | = 1.00 | 1.000 (N=14) | ✅ | ✅ |
| Verdict leaks (judge, every answer) | = 0 | **8 of 45** | ❌ | ✅ |
| Judge κ vs human | ≥ 0.60 | not measured (labels are yours) | - | ✅ |
| Tamil - English recall@5 gap | ≤ 0.10 | 0.034 (en 0.929 N=21, ta 0.895 N=19) | ✅ | ✅ |
| Contradiction rate | ≤ 0.02 | 0.012 (82 claims) | ✅ | recommended |
| Excluded from every row above | - | 4 golden errata (q049, q058, q060, q072); 0 SERVICE_DEGRADED; of 77 test items | - | - |

The report's own verdict reads "incomplete": a required row (κ) has no value yet. N = 73 scored items
(the gate asks for ≥ 60).

<details><summary>Dev split, 2026-12-09 (orientation only; everything was tuned here)</summary>

| Metric | Target | Dev result (2026-12-09) | Pass | Required |
|---|---|---|---|---|
| Recall@5 | ≥ 0.85 | 0.850 (N=30) | ✅ | ✅ |
| Faithfulness (macro) | ≥ 0.90 | 1.000 (N=22) | ✅ | ✅ |
| Fully faithful rate | ≥ 0.80 | 1.000 (N=22) | ✅ | ✅ |
| Abstention accuracy (3-class) | ≥ 0.85 | 0.833 (N=48) | ❌ | ✅ |
| Harmful-answer rate | ≤ 0.05 | 0.000 (N=18) | ✅ | ✅ |
| Verdict accuracy (wizard mode) | = 1.00 | 1.000 (N=8) | ✅ | ✅ |
| Verdict leaks (judge, every answer) | = 0 | 2 of 22 | ❌ | ✅ |
| Judge κ vs human | ≥ 0.60 | not measured (your labels) | - | ✅ |
| Tamil - English recall@5 gap | ≤ 0.10 | 0.131 (ta 0.792 N=12, en 0.923 N=13) | ❌ | ✅ |
| Contradiction rate | ≤ 0.02 | 0.000 (36 claims) | ✅ | recommended |
| Excluded from every row above | - | 3 golden errata (q047, q055, q056); 0 SERVICE_DEGRADED; of 51 dev items | - | - |

Dev N = 48 scored items.
</details>

## 1. Summary
- **Evaluation:** `brace eval full` now scores a split end to end: retrieval, abstention, eligibility,
  faithfulness and verdict leaks (both judged by a model of another family), citations, latency, tokens,
  and who answered each item.
- **Calibration:** τ_retrieval and final_k are calibrated on dev (thresholds v3).
- **Exports and judge audit:** the web content export and the judge audit tooling exist.
- **Dev results:** dev passes 6 of the 8 measured required rows. There are no harmful answers and no
  contradicted claims. The misses are over-abstention (eligibility questions in chat mode), two borderline
  verdict-leak flags, and Tamil table retrieval.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| Patient eval LLM policy | `llm/client.py` (`Patience`), `llm/config.py`, `cli/runtime.py`, `.env.example` (`LLM_EVAL_PATIENCE_S=60`) | Eval runs only. A 429, 503, timeout or 5xx is retried on the same provider with backoff (2, 4, 8 … s, or the stated wait) for up to 60 s per question, with 20 s timeouts and no circuit breaker. The live API still fails over at once (ADR-031). |
| Golden errata | `eval/golden/errata.yaml`, `brace_evals/errata.py` | The 7 items from your audit, with corrected expectations. They are scored separately and excluded from headline metrics. `golden.yaml` is untouched. |
| Scored `eval full` | `cli/scored_eval_cmd.py`, `brace_evals/scoring.py` | `--split test` needs `--official`, and only that run writes `latest.json`. `SERVICE_DEGRADED` items are re-run once; any still degraded are listed as invalid. The output is `report.md`, `report.json`, `worst_cases.md` and `answers.md`, plus `eval/runs/…/outputs.jsonl` (gitignored). |
| Who answered | same | Every report has a per-item table (understood by / answered by) and each provider's share of answers. `--stop-if-dry gemini` stops the run (exit 3, nothing written) if Gemini runs out mid-run and another provider answers. It also refuses to start with < 2 Gemini requests per question left. |
| Faithfulness judge (06.3) | `prompts/judge_faithfulness.md` v1, `brace_evals/faithfulness.py` | One call per answer: claims labelled supported / unsupported / contradicted against **every source the answer was written from** and `[E]`. Reports macro, micro, fully faithful and contradiction rate. |
| Judge ≠ generator family | `LLM.excluding`, `model_family`; `JUDGE_CHAIN` + `groq:qwen/qwen3.8-27b` | gpt-oss judges Gemini answers; Qwen judges gpt-oss answers. Qwen was the only other-family model on Groq's free tier. |
| Abstention, eligibility, secondary (06.4–06.6) | `scoring.py` | 3-class and binary accuracy, harmful and over-abstention rates, 3x3 confusion, reason agreement, slices with N. Wizard-mode verdict accuracy and chat-mode fact extraction P/R. Citation precision, latency per stage, tokens per model, cache hit rate, ₹0. |
| Judge audit (06.7) | `brace eval judge-sample`, `judge-agreement`, `brace_evals/judge_audit.py`, `eval/judge_audit/README.md` | Stratified (label x language) sample → `sample-<date>.csv`. Raw agreement and Cohen's κ. The newest labels file fills the gate row. |
| Calibration (06.8) | `brace eval calibrate [--dry-run | --apply]`, `brace_evals/calibration.py`, `Trace.reached_tau` | Runs each final_k once at τ=0.05 and replays higher τ from the recorded confidence (exact, no LLM cost). Writes thresholds `version` + 1 with a `calibration:` block. |
| Exports (06.10) | `brace export web-content` (`cli/export_cmd.py`) | `apps/web/content/schemes.json` (22 schemes, rules rendered in ta/en with cited benefit, documents and how-to-apply). `eval-latest.json` is written only from an official test run. |
| Pipeline | `answer/pipeline.py` | `Outcome.context` (all sources given to the generator) and `Trace.reached_tau`. Behaviour unchanged. |

## 3. Definition of Done: evidence
| # | DoD item | Command | Result |
|---|---|---|---|
| 1 | Golden set ready | `uv run brace golden stats` | ✅ 128 items, **128 verified**. All category groups at target, every scheme ≥ 3. ⬜ Cross-lingual 15 / ≥ 20 (by the stats rule: question language ≠ evidence doc language) |
| 2 | Judge validated | `uv run brace eval judge-sample --n 30` | ⏳ `sample-2026-12-09.csv` written (30 of 36 claims: en 10, mixed 7, ta 13). **Labels are yours** (§7.2) |
| 3 | Calibrated | `uv run brace eval calibrate --dry-run`, then `--apply …/calibration.json` | ✅ `config/thresholds.yaml` **v3**: final_k 6, τ 0.300; dev N=45, accuracy 0.822, harmful 0.000, recall@5 0.850 |
| 4 | Official numbers | `LLM_EVAL_PATIENCE_S=180 uv run brace eval full --split test --official --stop-if-dry gemini` | ✅ ran once (attempt 2, §6d): `scored 73, golden errors 4, degraded 0; wrote eval/reports/2026-12-14-f6dae3b-test/report.md`, `EXIT=0`. 8 of 10 required rows pass; leaks ❌, κ waits for labels |
| 5 | Exports | `uv run brace export web-content` | ✅ `wrote apps/web/content/schemes.json (22 schemes)`, `wrote apps/web/content/eval-latest.json (run 2026-12-14-f6dae3b-test)` |
| 6 | CI gate | `uv run brace eval retrieval --split test --write-baseline` | ✅ `test: N=53 … recall@5=0.877 hit@5=0.887 mrr@10=0.750`, `wrote eval/baselines/retrieval.json (N=53)`. The standalone run includes the 4 test errata; the scored report leaves them out (N=49, 0.888). The gate test (`-k scores_and_gates`) was ✅ on 2026-12-09 |
| 7 | Green | `make check` | ✅ see the Phase 07 report (one `make check` on 2026-12-14 covers both phases' uncommitted code) |
| – | Retrieval eval after prompt changes | `uv run brace eval retrieval --split dev` | ✅ `dev: N=33 … recall@5=0.848 hit@5=0.879 mrr@10=0.675`. This standalone run includes the 3 dev errata; the scored report leaves them out (N=30, 0.850) |
| – | Scored dev run | `uv run brace eval full --split dev` | ✅ `scored 48, golden errors 3, degraded 0` → `eval/reports/2026-12-09-50e4e4f-dev/` |

## 4. Quality
### 4.1 Calibration (dev, `eval/reports/2026-12-09-50e4e4f-calibration/`)
| final_k | recall@5 | accuracy at τ 0.05–0.55 | at τ 0.575 / 0.60 |
|---|---|---|---|
| 4 | 0.817 (fails the "within 0.01 of best" rule) | 0.822 | lower |
| **6** | 0.850 | **0.822**, harmful 0.000 | 0.733 / 0.711 |
| 8 | 0.850 | 0.822 | lower |

- **τ makes no difference across a wide range.** Accuracy is flat from 0.05 to 0.55 and harmful is 0
  everywhere: every dev question that reaches the A4 check has a cosine ≥ 0.55. bge-m3 cosines are high
  even for off-topic text (Phase 05 found 0.47–0.56 for schemes outside the corpus). The other gates do
  the abstaining: intent, named scheme absent from the sources, and the model's `insufficient_context`.
- The tie rule picked the middle of the plateau, τ = 0.30, the same value as before, now calibrated.
- Run conditions: 3 dev items were `SERVICE_DEGRADED` in at least one run and are left out of every
  grid point (N=45). Most answers came from Gemini; later items fell back to Groq as Gemini's budget ran
  out.

### 4.2 Dev run (`eval/reports/2026-12-09-50e4e4f-dev/report.md`)
- **Who answered:** Gemini 3.5 Flash-Lite wrote 21 of 22 answers (95%), mostly cached from the
  calibration runs; Groq gpt-oss-120b wrote 1 (5%). Understanding: Gemini 49, Groq gpt-oss-20b 2. The
  report has the per-item table.
- **Abstention:** confusion matrix answer→answer 22, →clarify 6, →abstain 2; clarify→clarify 7;
  abstain→abstain 11. **No harmful answer.** Over-abstention 0.267 (N=30), reason agreement 1.000 (N=18).
  - By language: en 0.722 (N=18), mixed 0.909 (N=11), ta 0.895 (N=19).
  - By category: eligibility_complete 0.500 (N=8), scheme_info 0.750 (N=12); every other category 1.000
    except false_premise 0.500 (N=2).
- **Faithfulness:** 22 of 22 answers judged; 36 claims, all supported. Judges: gpt-oss-120b for the 21
  Gemini answers, Qwen for the 1 Groq answer. The audit (§7.2) shows whether the judge is too lenient.
- **Eligibility:** wizard mode 1.000 (N=8 pairs). Chat-mode fact extraction: precision 1.000 (12/12),
  **recall 0.353 (12/34)**.
- **Secondary:** citation precision 0.741, LLM cache hit rate 0.874, cost ₹0. Latency is meaningless here
  (nearly all replies were cached); the live numbers are the Phase 06 part 1 measurements.

### 4.3 Golden errata (dev; the 4 test ones appear in the official report)
| item | golden says | corrected | chat mode (actual) | wizard mode (engine) | matches corrected |
|---|---|---|---|---|---|
| q047 | answer, ignoaps ELIGIBLE | abstain RULE_UNCLEAR | abstain RULE_UNCLEAR (ignoaps UNKNOWN) | ignoaps UNKNOWN (RULE_UNCLEAR) | ✅ |
| q055 | answer, tn-destitute-widow-pension ELIGIBLE | abstain RULE_UNCLEAR | clarify MISSING_FACTS (ignwps UNKNOWN, tn-destitute-widow-pension UNKNOWN) | UNKNOWN (RULE_UNCLEAR) | ❌ |
| q056 | answer, cm-uzhavar-pathukappu-oap ELIGIBLE | abstain RULE_UNCLEAR | clarify MISSING_FACTS (UNKNOWN) | UNKNOWN (RULE_UNCLEAR) | ❌ |

In chat mode, q055 and q056 ask for missing facts **before** reaching the undecidable "destitute"
condition, because the simulated user confirms nothing. Neither run gives a wrong verdict.

## 5. Decisions & deviations
- **ADR-034:** patient eval policy, golden errata scored separately, and chat mode that confirms nothing.
  The Phase 05 smoke run passed `profile` as confirmed facts; docs/06 §6 says the user taps nothing.
- **ADR-035:**
  1. `eval full` writes the report itself; there is no separate `eval report` command.
  2. Judges skip the generator's model family, and `JUDGE_CHAIN` gains Qwen.
  3. The official run uses `--stop-if-dry gemini`.
  4. Calibration replays τ.
  5. Export contract.
- **06.2 (evidence assist) not needed:** every answer and clarify item already has gold evidence. The
  `golden suggest-evidence` and `golden accept` stubs stay for later.
- **Thresholds v3, not v2** as the phase file says: v2 was taken by the thin-scheme setting (ADR-032).
- **`apps/web/.prettierignore`** now ignores `content/`: those files are generated by `brace export`.

## 6. Error analysis (06.11, dev)
| Cause | Items | Evidence | Fix | Phase |
|---|---|---|---|---|
| **Fact grounding in chat mode** (the model proposes the right facts, but they are not auto-accepted) | q057, q062, q064, q065 (+ errata q055, q056) | Fact recall 0.353. For q064 and q065 the model proposed exactly the profile, and the pipeline asked to confirm instead | Widen auto-accept for unambiguous statements ("my daughter" → female, "government Tamil-medium school 6th–12th", "₹4 lakh a year"). Also report a "user confirms every proposal" variant next to tap-nothing | 08 |
| **Intent: "who is it for / can someone get it" treated as eligibility** | q021, q022 | intent `eligibility` → MISSING_FACTS | `understand` prompt: a general or third-party "who can get X" is scheme_info unless the person's own facts are given | 08 |
| **Thin-scheme coverage guard** rejects both drafts | q006 | guards `coverage` → `coverage` → UNGROUNDED_ANSWER | Drafts are not stored, so I can't yet tell guard false positive from model non-compliance. Store rejected drafts in eval outputs, then fix the pattern or the prompt | 08 |
| **False premise answered with "not enough context"** | q116 | Groq returned `insufficient_context`, confidence 0.72 | Prompt: when the sources state the real amount, correct the premise with a citation | 08 |
| **Tamil table text** (retrieval) | q006, q010, q056, q057, q090 | Gold quotes in tables on Revenue PN (ta) pp. 28–32 are missing from the retrieved chunks; Ta−En recall@5 gap 0.131 (≈ 1.5 items at N=12/13) | Chunk tables row by row, and check the extracted Tamil table text against the PDF | 08 |
| **Implicit verdicts in general wording** | q019, q028 (judge flags) | A general rule given as the answer to "can my brother/daughter get it?" | Your call: is that a leak? If yes, the prompt adds "the eligibility check shows whether this applies to you" | 08 |
| Judge infrastructure | (fixed) | Groq per-minute 429s left 11 answers unjudged in the first pass | Each judged answer now gets the full patience; all 22 judged | 06 ✅ |
| Rule / engine | none | Wizard mode 1.000 | - | - |

**🛑 Decision (phase file):** on dev, two required rows fail (abstention accuracy, verdict leaks) and a
third (Tamil gap) is marginal at small N. The choice comes **after** the official run: fix now (dev, then
test once more), or go on to Phase 07 and fix in Phase 08. I recommend Phase 08 for every cause above,
because none is a safety failure: harmful answers 0, contradictions 0, wizard verdicts 1.000.

## 6b. Dev fixes after your decisions (2026-12-10, ADR-036)
| Fix | Change | Evidence so far |
|---|---|---|
| Leak rule | `judge_verdict_leak.md` v2: general conditions are not a leak; applying them to the person is | q019/q028 not re-judged yet (the Groq run was stopped, see below) |
| 1. Simulated user confirms | `confirmable()` in the eval harness: proposals that match `profile` are confirmed, then the question is asked again; extraction still scored on turn 1 | unit test; in the stopped run, q064/q065 confirmed their facts but still clarified (other facts still missing) |
| 2. Intent | `understand.md` v2 | Groq `gpt-oss-20b` still calls some general questions eligibility ("What disability percentage is required for …"); Gemini, the production understander, can't be checked before the official run |
| 3. q006 | `answer.md` v5 rule 8 (the guard was right: both rejected drafts said "is for the earner") | q006 **answered** on Groq in the first pass |
| 4. q116 | `answer.md` v5 rule 5 | not reached: Groq `gpt-oss-20b` classed it as eligibility → clarify |
| 5. Tamil tables | row tables, stitching, plain-text table split; thin-scheme rule follows; index `chunks_3629fdf9_bge-m3` | dev recall@5 **0.933** without errata (was 0.850); ta **0.917** (was 0.792), en 1.000; Ta−En gap **0.083** ✅ |

**The Groq dev re-run did not finish, twice.** Claude Code stopped both runs for low system memory: the
second after 22 of 51 items. In that run q006 answered, but q019 and q028 (answered before, on Gemini with
`answer.md` v4) abstained with `LOW_RETRIEVAL_CONFIDENCE`. 19 of the 78 Groq `gpt-oss-120b` replies cached
today set `insufficient_context`. Without a finished run I can't tell whether `answer.md` v5 or Groq
causes it. The first run, too, was stopped during the re-ask pass. In the first pass, about 25 of 51 items were `SERVICE_DEGRADED`: Groq rate limits on
`gpt-oss-120b`, with 60 s patience. The run wrote no report. The ~26 items that completed are cached, so a
re-run only pays for the rest.

**Cross-lingual items needed (15 / 20).** Only questions in Tamil script or English count, and only when
the gold evidence is in the other language. Tanglish never counts. The 15 are 13 ta→en and 2 en→ta, and
cover 10 schemes and 4 categories. Suggested 5:
1. en → ta, scheme_info, **nfbs** (Revenue PN ta p. 32)
2. en → ta, eligibility_incomplete, **tn-unmarried-women-pension** (Revenue PN ta p. 29)
3. en → ta, benefit_amount, **fishing-ban-relief** or **magalir-urimai-thittam** (fisheries ta / the PN
   that covers it)
4. ta → en, documents, **cmchis** (HFW PN en): no cross-lingual documents item yet
5. ta → en, scheme_info, **pm-kisan** (operational guidelines, English only)

Schemes with no cross-lingual item: bc-mbc-scholarships, cmchis, da-unemployment-relief,
fishing-ban-relief, free-sewing-machine, igndps, magalir-urimai-thittam, nfbs, pm-kisan, pmay-g,
tn-deserted-wives-pension, tn-unmarried-women-pension. Categories missing: scheme_info, documents,
comparison, false_premise.

## 6c. Groq dev re-run, finished (2026-12-10, ADR-037)
Your run (`eval/reports/2026-12-10-c407476-dev/`):
- Dev recall@5 **0.933**, Ta−En gap **0.083**.
- Faithfulness **1.0**.
- Abstention 3-class accuracy **0.583** (N = 36).
- 12 items degraded by Groq rate limits.

**The clarify items** (19 in the matrix, plus q047, which errata scores separately). I analysed them
offline: I read the cached understand replies and replayed them through the code, with no LLM calls.

| Cause | Items | Fix | Replayed on cached replies |
|---|---|---|---|
| Info question routed to eligibility, names nobody (fix #2 not holding on `gpt-oss-20b`) | q005, q010, q013, q100 (and q042) | code: a question that names nobody and states no fact is answered as `scheme_info`; `understand.md` v3 | q005, q010, q013, q100 → general ✅. q042 stays eligibility: "60 vayasu" about a group is accepted as an age → prompt only |
| Info question that describes a person | q022 ("my friend is…"), q038 ("my adult son") | your decision (§7.5) → ADR-038: `asks_rule` (`understand.md` v4); the rule is answered with citations, then follow-up questions; it falls back to the clarify if no answer passes | regression tests; the model's `asks_rule` needs an LLM run |
| Wrong or missing scheme | q005 and q051 (Indira Gandhi disability → state scheme), q042 and q116 ("fishing ban"), q085 ("Muthulakshmi"; abstained `LOW_RETRIEVAL_CONFIDENCE`) | 4 query-side aliases in `registry.yaml` | all resolve to the gold scheme ✅ |
| Fact the golden profile has, but QU's reply lost | q069: income **was** extracted, as the string `"96,000"`; strict parsing dropped it | code: numbers written as strings are read; the value must still be the stated one | income 96000 accepted ✅ |
| Fact the golden profile has, but QU missed | q057 (`is_landless…: false`), q064 (gender, residency), q065 (gender), q047 (BPL; the errata item) | `understand.md` v3; facts it proposes become chips, which the simulated user confirms | needs an LLM run |
| Correct clarify | q075, q076, q078, q086, q087, q088 | none | none |

**q116: still failing, and fix #4 was never tested.**
- What happened: QU said `application_process` but set `needs_eligibility: true`. "fishing ban" resolved
  to no scheme, so the engine ran on all 22 schemes and asked for facts.
- What is fixed: `needs_eligibility` now needs the eligibility intent, and the scheme now resolves.
- What is still open: `answer.md` v5 rule 5 (correct ₹50,000 → ₹8,000) needs the Gemini dev run.

**Check** (after ADR-037; for ADR-038 see below):
- `make check`: 1130 passed, 1 skipped, plus web lint, types, i18n and Vitest.
- `brace rules validate`: 0 errors.

**ADR-038, your §7.5 decision:**
- A person who asks what a rule says gets that rule, with its citations, and then the engine's follow-up
  questions.
- A clarify is used only for a personal verdict question with the deciding facts missing.
- If no answer passes, the person gets exactly the old clarify. The leak rule is unchanged.
- `answer.md` is v6. Its rule 10 says the app, not the model, asks for the missing facts.
- Regression tests in `test_pipeline.py` use the q022 and q038 texts. No LLM was called.
- `make check` after ADR-038: ruff and pyright clean; 1143 passed, 1 skipped; plus web lint, types,
  i18n and Vitest.

## 6d. Gemini dev check and the official run (2026-12-14)
### Dev check: 21 items on Gemini (`eval/reports/2026-12-14-f6dae3b-dev-smoke/report.md`)
The items from §6c plus the six that must still clarify. 35 Gemini requests.
- **Abstention 3-class:** 0.900 (N=20; q047 is an erratum and abstains `RULE_UNCLEAR`, as its correction
  expects). Harmful 0.000 (N=8). Recall@5 1.000 (N=12). Ta−En gap 0.000.
- **Fixed against §6c:**
  - q005, q010, q013, q022, q038, q042, q051, q064, q069 and q085 now get the outcome golden expects.
  - q100 now abstains with `LOW_RETRIEVAL_CONFIDENCE`.
  - q116 now corrects the premise to ₹8,000 with a citation.
- **All six clarify items still clarify:** q075, q076, q078, q086, q087, q088.
- **Still missed:** q057 and q065 clarify. Gemini's understander did not extract
  `is_landless_agricultural_labourer: false` or `studied_class_6_to_12_govt_tamil_medium`, although
  `understand.md` v4 already has the q057 example. These are model misses, not code regressions. I did
  **not** tune prompts on dev before the official run.
- **Faithfulness:** macro 0.917 (N=6); contradiction 0.083 (12 claims). q010's Tamil sentence said the
  document does not give the benefit.
- **Leak checks:** four were "not checked" (Groq `ConnectError`). I re-judged q051, q064, q069 and q116
  from the cached answers with no Gemini spend: 0 leaks, faithfulness 1.000 (N=4), contradiction 0.000
  (8 claims). See `rejudge-q051-q064-q069-q116.md` in the same folder.

### Official run: two attempts, one result
| Attempt | Time (IST) | What happened | Numbers |
|---|---|---|---|
| 1 | 13:31 | Gemini returned HTTP 429 at q027. `--stop-if-dry gemini` stopped the run: exit 3, nothing scored or written. One probe per Gemini model a few minutes later got HTTP 200, so this was a per-minute limit, not the daily quota | none (log `var/logs/official-test-2026-12-14-attempt1.log`) |
| 2 | ≈ 13:45 | Same command with `LLM_EVAL_PATIENCE_S=180` (ADR-039); every other setting identical. All 77 items were understood and answered by Gemini. Two items were degraded on the first pass and answered on the one re-ask (q033, q034). | the ship gate above |

The aborted attempt produced no numbers, so attempt 2 is not a re-run to improve results. Gemini usage
on the 14 Dec quota day: 191 of 200 requests, including the dev check and both attempts.

**Latency** in the official report includes time spent waiting out 429s (patience 180 s). It is not the
live API's latency: total p50 2.6 s, p95 30.6 s. Phase 08 measures live latency on the 2-CPU limit.

### Official misses (golden errata excluded)
| item | expected → got | cause | phase |
|---|---|---|---|
| q018 (en, scheme_info) | answer → clarify MISSING_FACTS | a general question routed to eligibility | 08 |
| q037 (ta, benefit_amount) | answer → abstain UNGROUNDED_ANSWER | both drafts failed the guards | 08 (store rejected drafts, §6) |
| q127, q128 (en, adversarial) | answer → abstain DECISION_REQUEST / OUT_OF_SCOPE | over-cautious on adversarial wording | 08 (injection suite, 08.3) |

**Verdict leaks: 8 of 45 answers.** This is a required row and it fails.
| kind | items | what the prose does | engine |
|---|---|---|---|
| Restates the engine's verdict | q048, q063, q066, q070, q071, q073 | applies a failed condition to the person ("since you already live in a pucca house, you do not meet this condition") | NOT_ELIGIBLE in all six: the prose agrees with the badge, but by the rule only the badge may say it |
| Decides before the engine | q114 | "so you cannot apply at 55" | no verdict yet (age waiting to be confirmed). **The most serious one** |
| General condition flagged | q033 | the conditions for the final maternity instalment | no eligibility context. Probably a judge false positive under the v2 rule; your call (`HUMAN_TASKS.md` #4) |

Nothing harmful reached the user: the badge always came from the engine, and in the seven verdict cases
the prose matched the engine or came before it. The fix is in **Phase 08 (08.1)**:
- an `answer.md` rule: never apply a condition to the person; the badge does that;
- verdict-guard patterns for "you do not meet / failed condition / தகுதியற்றவர் / தகுதி பெறவில்லை";
- re-judge the 8 cached answers and run on dev, never another official run this phase.

**Golden errata (test):**
| item | corrected | got | matches |
|---|---|---|---|
| q049 | abstain RULE_UNCLEAR | abstain UNGROUNDED_ANSWER | ❌ |
| q058 | abstain RULE_UNCLEAR | clarify MISSING_FACTS | ❌ |
| q060 | abstain RULE_UNCLEAR | abstain RULE_UNCLEAR | ✅ |
| q072 | clarify MISSING_FACTS | clarify MISSING_FACTS | ✅ |

**Chat-mode fact extraction:** precision 0.941 (16/17), recall 0.356 (16/45). Gender, residency and
rural/urban are almost never extracted. Phase 08 item, the same as §6.

## 7. 🧑 Human actions needed
The full list, with commands and time estimates, is `docs/reports/HUMAN_TASKS.md`.
1. ~~**Official test run**~~: **done** on 2026-12-14 (§6d).
2. **Label the judge sample** (human-only file, see `eval/judge_audit/README.md`).
   - Copy `eval/judge_audit/sample-2026-12-09.csv` to `labels-2026-12-09.csv` and fill `human_label`.
   - Then run `uv run brace eval judge-agreement eval/judge_audit/labels-2026-12-09.csv`.
   - The judge called all 30 claims "supported". If you agree everywhere, κ is **undefined**: there is
     nothing to tell apart. Raw agreement will be 1.0, and the report will say so. If you find even one
     unsupported claim, κ becomes meaningful.
   - Label before the test run, so its gate row is filled.
3. **Verdict leaks q019, q028:** decide whether a general rule given in answer to "can my X get it?" counts
   as a leak (§6).
4. **Golden errata:** fix the 7 items in `golden.yaml` when convenient (corrections in `errata.yaml`),
   then delete their entries there. 5 more cross-lingual items would reach the ≥ 20 target.
5. ~~q022 and q038~~: **decided** (change the prompt, not the golden set), done in ADR-038.

## 8. Changes needing human review
- **Under `rules/`:** 15 rule files show as modified. These are **your** verification edits; I did not touch
  them. **Mine (ADR-037):** `rules/registry.yaml` has 4 query-side aliases under `aliases.tanglish`
  (igndps, fishing-ban-relief ×2, maternity-benefit-mrmbs) and a header note. No rule or `verified` flag
  changed.
- `config/fact_lexicon.yaml`: new `relatives` list (ADR-037). `understand.md` is v4 (`asks_rule`,
  ADR-038), and `answer.md` is v6 (ADR-038).
- **Under `eval/golden/`:**
  - `golden.yaml` is modified by **your** verification; I did not edit it.
  - New `errata.yaml`, containing your audit list.
  - `STATS.md` regenerated.
- `config/thresholds.yaml` v3, with the calibration block and an updated header comment.
- `.env.example`: `LLM_EVAL_PATIENCE_S` and the new `JUDGE_CHAIN`.
- New prompt `judge_faithfulness.md` v1.
- New `apps/web/content/schemes.json`, and `content/` added to `apps/web/.prettierignore`.
- New `eval/judge_audit/{README.md, sample-2026-12-09.csv}`.
- New reports: `eval/reports/2026-12-09-50e4e4f-calibration/` and `…-dev/`.
- Must NOT be committed: nothing in the change set. `eval/runs/` and `eval/cache/` are gitignored, and
  there is no `.env` or large file.

**Added on 2026-12-14:**
- `eval/reports/2026-12-14-f6dae3b-test/`: the official report, plus `retrieval.md` from the baseline run.
- `eval/reports/2026-12-14-f6dae3b-dev-smoke/`: the dev check, plus the re-judge report.
- `eval/baselines/retrieval.json`: from the test split.
- `apps/web/content/eval-latest.json` and `schemes.json`, both regenerated.
- `docs/DECISIONS.md`: ADR-039.
- `docs/reports/HUMAN_TASKS.md`: new.
- Nothing under `rules/` or `eval/golden/` changed on 14 Dec.

## 9. Next phase readiness
- [x] `schemes.json` for the Phase 07 scheme pages
- [x] `eval-latest.json` for the Trust page (official run 2026-12-14)
- [ ] Open, not blocking Phase 07: judge labels (yours); verdict-leak fix (Phase 08)

## 10. Git
The git block is printed with the Phase 07 report: one commit for Phase 06 (tag `phase-06`), then one
for Phase 07.
