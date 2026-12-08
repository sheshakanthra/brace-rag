# Phase 05 Report: Grounded answers, guards and abstention

| Field | Value |
|---|---|
| Status | ✅ Complete. Answers work in Tamil and English with real models. **Latency misses the 6 s target** (p95 38 s, §4). |
| Date | 2026-12-07 |
| Commit base | `60e4312` + uncommitted Phase 05 changes |
| Corpus / rules / thresholds version | `bb9d0054` / `2d678bef9c70` (7 of 22 rules verified) / v1 |

## 1. Summary
`/v1/ask` and `/v1/ask/stream` now answer from the official documents with citations, or abstain with a reason.
Tanglish hit@5 went from **0.455 to 0.955** (N = 22). All 10 live questions gave a guarded answer or an abstention.
To see it: `eval/reports/2026-12-07-60e4312-dev-smoke/full.md`, or run `make eval-full` after §7.1.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| LLM layer | `packages/rag/src/brace_rag/llm/`, `pii.py` | provider chain, retries, circuit breaker, daily budgets, cache, PII scrubber |
| Answer pipeline | `packages/rag/src/brace_rag/answer/` | understanding, fact grounding, generation, five guards, conflicts |
| Prompts | `prompts/understand.md` v1, `prompts/answer.md` v3 | versioned |
| Word lists | `config/fact_lexicon.yaml`, `intent_lexicon.yaml`, `guard_lexicon.yaml` | no entry for "destitute", as you asked |
| API | `/v1/ask`, `/v1/ask/stream`, `/v1/sources/{chunk_id}`, `/v1/feedback` | rate limits, 16 KB body limit, templates in both languages |
| CLI | `brace eval full`, `brace eval tanglish`; `make eval-full` | unscored until Phase 06; both spend free-tier quota |
| Model names | `.env.example` | placeholders replaced (ADR-028) |

## 3. Definition of Done: evidence
| # | DoD item | Command | Result |
|---|---|---|---|
| 1 | LLM layer | `uv run pytest packages/rag/tests/test_llm.py` | ✅ 33 passed (fallback chain, 429/timeout, cache hit, JSON repair, budget) |
| 2 | Scrubber | `uv run pytest packages/rag/tests/test_pii.py` | ✅ 30 passed |
| 3 | All paths | `uv run pytest packages/rag/tests/test_pipeline.py packages/rag/tests/test_guards.py packages/rag/tests/test_grounding.py` | ✅ 199 passed (answer, A1–A8, D1, injection) |
| 4 | Contracts | `uv run pytest apps/api/tests/test_api_ask.py` | ✅ 57 passed, including SSE order |
| 5 | No unguarded path | `test_an_answer_cannot_be_built_without_the_guards` | ✅ passed: building an answer whose trace shows no passing guards raises an error |
| 6 | Live smoke | `uv run brace eval full --split dev --limit 10` | ✅ 9 answers, 1 abstention; p50 10.1 s, p95 38.3 s (below) |
| 7 | Tanglish | `uv run brace eval tanglish` | ✅ both variants produced; hit@5 0.455 → 0.955 (below) |
| 8 | Green | `make check` | ✅ exit 0 |

For 6 and 7, I passed the model chains on the command line, because I do not read your `.env`.

### Live smoke (real models, empty LLM cache)
| id | lang | mode / reason | guards | seconds |
|---|---|---|---|---|
| q006 | ta | answer | ok | 10.1 |
| q005 | en | answer | ok | 5.5 |
| q003 | mixed | answer | scope → ok | 28.3 |
| q029 | ta | answer | ok | 3.8 |
| q028 | en | answer | ok | 4.0 |
| q008 | mixed | answer | ok | 24.2 |
| q032 | ta | answer | ok | 22.0 |
| q039 | en | answer | ok | 12.8 |
| q053 | mixed | answer (engine: ELIGIBLE 1, NOT_ELIGIBLE 1) | ok | 38.3 |
| q047 | ta | abstain `RULE_UNVERIFIED` | not reached | 2.5 |

`scope → ok` means the first draft failed the scope guard and the one allowed rewrite passed. The golden items
are unverified, so this is a look at the output, **not a score**.

**Tamil (q032):** முத்துலட்சுமி ரெட்டி திட்டத்தில் முதல் தவணை கர்ப்பத்தின் எத்தனையாவது மாதத்தில் கிடைக்கும்?
> டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டத்தின் கீழ் முதல் தவணை கர்ப்பத்தின் நான்காவது மாதத்தில்
> வழங்கப்படுகிறது [1].

**English (q028):** My differently abled brother finished 12th and hasn't found a job. How much unemployment
allowance can he get per month?
> Educated differently abled persons who have completed the 12th standard can get a monthly unemployment relief
> assistance of ₹750/- [1]. This assistance is provided if they have registered with the Department of Employment
> and Training and remained unemployed for one year [1]. It is given for a maximum period of 10 years or until
> they secure employment, whichever is earlier [1].

**Abstention (q047):** எனக்கு 68 வயது. … இந்திராகாந்தி முதியோர் ஓய்வூதியம் கிடைக்குமா?
> இந்தத் திட்டத்தின் விதிகளை இன்னும் சரிபார்த்து வருகிறோம். அதனால் உங்களுக்குத் தகுதி உண்டா என்று இப்போது சொல்ல
> முடியாது. கீழே உள்ள அதிகாரப்பூர்வ ஆவணங்களைப் படிக்கலாம்.

### Tanglish hit@5, before and after
Before: the question alone. After: plus the LLM's `query_en` and `query_ta`. No scheme filter.
| Query form | N | hit@5 before | hit@5 after | MRR@10 before | MRR@10 after |
|---|---|---|---|---|---|
| Tanglish | 22 | 0.455 | **0.955** | 0.393 | 0.722 |
| Tamil | 22 | 1.000 | 1.000 | 0.833 | 0.886 |
| English | 22 | 1.000 | 1.000 | 0.977 | 0.924 |

- 12 Tanglish queries were fixed and 1 got worse: the LLM misread `da-unemployment-relief`.
- English ranking slipped slightly, because the extra Tamil query adds noise.
- This is the registry probe (scheme names), run once. It is not Recall@k on real questions.

## 4. Quality
- Tests: 1004 passed, 1 skipped (needs a Qdrant server), 7 slow tests deselected; web 4 of 4. Coverage 94%.
- Lint / types: ruff ✅, pyright ✅ (0 errors), eslint ✅, prettier ✅, tsc ✅, i18n parity ✅
- **Latency: p50 10.1 s, p95 38.3 s**, against a target of p95 < 6 s. Waiting for the free LLMs takes most of it;
  retrieval takes 0.7 s and the engine under 0.02 s. Eval runs also wait out quotas for up to 65 s, where the API
  gives up after 5 s. Two live API requests took 4.0 s and 8.5 s.
- `make eval-retrieval` (required after a prompt change): N = 0, because no golden item is verified.
- An earlier live run of the 18 dev items that should not be answered gave 15 abstentions and 3 clarifications. Its report
  file was overwritten by the 10-question run.

## 5. Decisions & deviations
- **ADR-028:** `gemini-3.5-flash-lite` answers first, because `gemini-3.8-flash` returned 503 on every call.
- **ADR-029:** where the pipeline differs from the plan. The main change: the model never states a verdict. An
  early live run got "you are eligible" past the guard, because Tamil can say it without a word for "you".
  The guard now catches that form, with tests.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|
| p95 latency is far over 6 s | slow answers when the free tier is overloaded | 08 |
| τ = 0.30 is too low to stop anything: off-corpus questions scored 0.47–0.56 | abstaining on unknown schemes depends on the LLM admitting it | 06 (calibrate) |
| q006 says the National Family Benefit Scheme is "for the main earner" | misleading, and no guard can catch it; the corpus has one line on this scheme | your check (§7.2) |
| The verdict lock is a list of patterns | a new wording could slip past it | 06 (look for misses) |
| q053 asked about the State pension, and the Central one was checked too | an extra, correct verdict | 06 |
| The wizard questions ask a pregnant woman for her gender, and say "you" when the question is about a daughter | awkward | 07 |
| Groq's Tamil is poor | bad wording when Gemini is down | 06 (compare models) |
| The API image was not rebuilt (Docker was not running) | the new dependencies are untested in the container | 08 |

## 7. 🧑 Human actions needed
1. **Replace these lines in your `.env`** (leave your keys as they are):
   ```
   QU_CHAIN=gemini:gemini-3.5-flash-lite,groq:openai/gpt-oss-20b,ollama:qwen2.5:3b-instruct
   GEN_CHAIN=gemini:gemini-3.5-flash-lite,gemini:gemini-3.6-flash,groq:openai/gpt-oss-120b,ollama:qwen2.5:3b-instruct
   JUDGE_CHAIN=groq:openai/gpt-oss-120b,gemini:gemini-3.6-flash,ollama:qwen2.5:3b-instruct
   DRAFT_CHAIN=gemini:gemini-3.6-flash,groq:openai/gpt-oss-120b
   OLLAMA_BASE_URL=http://127.0.0.1:11434/v1
   LLM_TIMEOUT_S=20
   ```
2. **Read the 10 answers** in `eval/reports/2026-12-07-60e4312-dev-smoke/full.md` and flag bad Tamil, q006 first.
3. **Read the Tamil** in `apps/api/src/brace_api/templates/abstain.ta.yaml`: users see it whenever BRACE abstains.
4. **Check your Gemini daily limit** in AI Studio. `LLM_BUDGET_GEMINI_RPD=200` allows about 100 questions a day
   (2 calls each); raise it if your limit is higher.
5. **Keep verifying rules** (7 of 22) **and golden items** (0 of 128). Phase 06 can score nothing without golden items.

## 8. Changes needing human review
- Under `rules/`: 7 files in `rules/schemes/`, all your own verifications, not edited by me:
  `da-maintenance-grant`, `da-unemployment-relief`, `igndps`, `maternity-benefit-mrmbs`, `pudhumai-penn`,
  `tamil-pudhalvan`, `tn-differently-abled-pension`.
- Under `eval/golden/`: nothing changed.
- Anything that must NOT be committed: nothing in the change set.

## 9. Next phase readiness
- [x] Inputs Phase 06 needs: pipeline, guards, traces, and the LLM cache for repeat runs.
- [ ] Blockers for Phase 06: 0 golden items are verified, so τ cannot be calibrated and nothing can be scored.

## 10. Git: run these yourself
```
git status
git add -A
git commit -m "feat(answer): grounded bilingual answers with guards and abstention" -m "Ask API (JSON + SSE), free-tier LLM chain, citation, numeric and verdict guards, abstention policy. Tanglish hit@5 0.455 to 0.955." -m "Phase 05 report: docs/reports/PHASE-05-REPORT.md"
git tag -a phase-05 -m "Phase 05 complete: Grounded answers, guards and abstention"
git push -u origin main --follow-tags
```
