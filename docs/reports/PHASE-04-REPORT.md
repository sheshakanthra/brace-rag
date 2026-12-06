# Phase 04 Report: Eligibility engine (rules in code)

| Field | Value |
|---|---|
| Status | ✅ Complete. **0 of 22 rules are verified**, so the API answers UNKNOWN for every scheme until you review them. |
| Date | 2026-12-06 |
| Commit base | `c0dfd83` + uncommitted Phase 04 changes |
| Corpus / rules / thresholds version | manifest `5102fb00deaf` / rules `92cdb5b5cf02` / thresholds v1 |

## 1. Summary
The engine, the rule format, 22 draft rules with 148 scenario cases, the human review tool and four
eligibility endpoints now exist. To see them: `uv run brace rules validate`, `docs/reports/RULES_RENDERED.md`.
**Only 10 of the 22 rules can ever say ELIGIBLE**, because the documents leave the rest undefined (§7.2).

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| Engine | `packages/engine/src/brace_engine/` | three-valued logic, evaluator, question planner, TA/EN renderer, scenario runner; no I/O |
| Facts | `rules/facts.yaml` v2 | 49 facts, each with a label, question and "why we ask" in TA and EN |
| Rules | `rules/schemes/`, `rules/tests/` | 22 drafts, 148 cases |
| Rule files | `brace_rag/rulekit.py`, `quotes.py`, `rule_reports.py` | loading, quote checks, reports |
| Drafting | `brace_rag/llm.py`, `rule_draft.py`, `prompts/rule_draft.md` | built and tested with a fake LLM; no real LLM was called (ADR-027) |
| CLI | `brace rules validate / draft / render / review / bench` | `review` is for you only |
| API | `/v1/facts`, `/v1/eligibility/evaluate`, `/v1/schemes`, `/v1/schemes/{id}` | `/readyz` checks the rules; errors follow the request's language |
| Reranker decision | `brace search`, `brace eval`, Makefile, CI, `/v1/meta` | off by default; a test forbids `trust_remote_code` (ADR-025) |
| Plan updates | `docs/phases/PHASE-05`, `PHASE-08`, `docs/03`, `04`, `05`, `08` | your Tanglish and reranker instructions are now tasks in Phases 05 and 08 |

## 3. Definition of Done: evidence
| # | DoD item | Command | Result |
|---|---|---|---|
| 1 | Coverage | `uv run pytest packages/engine --cov=brace_engine --cov-branch` | ✅ 223 passed; 100% lines and branches (697 statements, 220 branches), including `evaluator.py` |
| 2 | Properties | same run; `ci` profile (500 examples) is the default | ✅ passed |
| 3 | Drafts | `uv run brace rules draft --all` | ✅ 22 of 22 have a draft and the summary is written. ⚠️ Claude Code wrote them, so the run printed `kept` for all 22 (ADR-027). |
| 4 | Validation | `uv run brace rules validate` | ✅ `0 error(s), 25 warning(s)`. 24 warnings are pending reviews; 1 is a value for you to check (§7.3). |
| 5 | Scenarios | same command | ✅ 3 to 15 per scheme: 0 human, 148 generated (`needs_review`) |
| 6 | API | `make check`; `uv run brace rules bench` (n = 500) | ✅ endpoint tests pass; evaluate-all p50 9.04 ms, **p95 12.10 ms** (target 50). Engine alone: p50 2.13 ms, p95 4.43 ms. |
| 7 | Review aids | `uv run brace rules render` | ✅ `RULES_RENDERED.md`, `RULES_DRAFT_SUMMARY.md` |
| 8 | Green | `make check` | ✅ exit 0 |
| 9 | Verification status | table below | ✅ 22 draft, 0 verified |

The benchmark times the rules as if they were verified, in memory only, because draft rules are skipped and
would look faster. It uses no network.

| Scheme | Status | Can say ELIGIBLE once verified |
|---|---|---|
| `bc-mbc-scholarships` | draft | yes |
| `cmchis` | draft | yes |
| `da-maintenance-grant` | draft | yes |
| `da-unemployment-relief` | draft | yes |
| `igndps` | draft | yes |
| `maternity-benefit-mrmbs` | draft | yes |
| `pm-kisan` | draft | yes |
| `pudhumai-penn` | draft | yes |
| `tamil-pudhalvan` | draft | yes |
| `tn-differently-abled-pension` | draft | yes |
| `cm-uzhavar-pathukappu-oap` | draft | no: "destitute" undefined |
| `ignoaps` | draft | no: "destitute" undefined |
| `ignwps` | draft | no: "destitute" undefined |
| `tn-deserted-wives-pension` | draft | no: "destitute" undefined |
| `tn-destitute-widow-pension` | draft | no: "destitute" undefined |
| `tn-unmarried-women-pension` | draft | no: "destitute" undefined |
| `magalir-urimai-thittam` | draft | no: the ineligible categories are not listed |
| `free-sewing-machine` | draft | no: "eligible" undefined |
| `pmay-g` | draft | no: the beneficiary list is not in the corpus |
| `fishing-ban-relief` | draft | no: how a family enrols is not stated |
| `fishermen-savings-relief` | draft | no: who can enrol is not stated |
| `nfbs` | draft | no: one line of text, with no event or applicant |

## 4. Quality
- Tests: 681 passed, 1 skipped (needs a Qdrant server), 7 slow tests deselected; web 4 of 4. Coverage 93%
  overall, engine 100%.
- Lint / types: ruff ✅, pyright ✅ (0 errors), eslint ✅, prettier ✅, tsc ✅, i18n parity ✅
- Live smoke test on `127.0.0.1:8010`: `/readyz` ready, the four endpoints respond, and a bad value gives a 422
  that does not repeat the value in the reply or the log.

## 5. Decisions & deviations
- **ADR-025:** no reranker at query time; never load models that need `trust_remote_code` (your decision).
- **ADR-026:** where the engine differs from docs/04: file loading lives in `brace_rag`, ages are an exact
  interval instead of ±1 year, and digits in quotes must match exactly.
- **ADR-027:** Claude Code wrote the drafts, because no Gemini or Groq key is configured.
- `brace_rag.llm` calls the OpenAI-compatible APIs with `httpx` instead of the `openai` SDK named in docs/03.
  Phase 05 can revisit this.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|
| 0 rules verified | every verdict is UNKNOWN / `RULE_UNVERIFIED` | your review (§7.1), before the Phase 06 test-split eval |
| 12 rules can never say ELIGIBLE | users of those schemes get "unclear" or "not eligible" at best | your decision (§7.2) |
| One author wrote both the rules and their scenarios | passing scenarios do not show that a document was read correctly | your review |
| `rules draft` was never run with a real LLM | its prompt is untested in practice | Phase 05, once keys exist |
| `rules review` was tested with scripted answers only | its screen and keyboard handling have never been used | your first review; tell me what is awkward |
| CI has no page text | CI cannot check quotes; it only warns | run `rules validate` locally before verifying (ADR-026) |
| The API image was not rebuilt (Docker was not running) | the Dockerfile change (copies `rules/` and the manifest) is untested | run `docker compose` when Docker is up |
| Per-field 422 messages are English | the UI must translate them from the error `type` | Phase 07 |
| Rate limits and the request size limit are not in place | none while local | Phase 05 |

## 7. 🧑 Human actions needed
1. **Verify rules**, starting with the 10 that can say ELIGIBLE. In a normal terminal:
   ```
   $env:REVIEWER_NAME = "Your Name"
   uv run brace rules review tn-differently-abled-pension
   ```
   Each takes about 10–15 minutes. All 22 must be verified or retired before the Phase 06 test-split eval.
2. **Decide about the 12 rules that cannot say ELIGIBLE.**
   - **(a)** Add the Government Orders or guidelines that define the terms, and I redraft. *Recommended, starting
     with "destitute": it blocks 6 pensions.*
   - **(b)** Keep them as they are. They can still say NOT_ELIGIBLE, and otherwise explain what is unclear.
   - **(c)** Retire some of them from v1.
3. **Answer the open questions** in `docs/reports/RULES_DRAFT_SUMMARY.md`. The most important:
   - `bc-mbc-scholarships`: one file covers seven scholarships. Split it? Its post-matric pages (after p.17) are
     also not ingested. Please also check its "Class 11 or above" condition, which its quote does not state.
   - `cmchis`: the page gives only an income ceiling. Is that enough for ELIGIBLE?
   - `pm-kisan`: the guidelines are from 2020. Is there a newer land cut-off date?
4. **Review the Tamil**: the 49 fact questions in `rules/facts.yaml` and the wording in `RULES_RENDERED.md`.
5. **Confirm the 148 generated cases** in `rules/tests/`.
6. **For Phase 05: add a free Gemini or Groq key** and real model names to `.env`. Without one, only a weak
   local model is available for answers and for Tanglish.
7. Still open from earlier phases: golden items (0 verified) and the Tamil samples (Phase 02 DoD 8).

## 8. Changes needing human review
- Under `rules/`:
  - `rules/facts.yaml` (changed, v2)
  - `rules/schema/facts.schema.json` (changed); `rule.schema.json`, `scenarios.schema.json` (new). All generated.
  - 22 new files in `rules/schemes/` and 22 in `rules/tests/`, with the same names in both:
    `bc-mbc-scholarships`, `cm-uzhavar-pathukappu-oap`, `cmchis`, `da-maintenance-grant`,
    `da-unemployment-relief`, `fishermen-savings-relief`, `fishing-ban-relief`, `free-sewing-machine`,
    `igndps`, `ignoaps`, `ignwps`, `magalir-urimai-thittam`, `maternity-benefit-mrmbs`, `nfbs`, `pm-kisan`,
    `pmay-g`, `pudhumai-penn`, `tamil-pudhalvan`, `tn-deserted-wives-pension`, `tn-destitute-widow-pension`,
    `tn-differently-abled-pension`, `tn-unmarried-women-pension`
- Under `eval/golden/`: nothing changed.
- Anything that must NOT be committed: nothing in the change set. `.env.example` changed (a comment only).

## 9. Next phase readiness
- [x] Inputs Phase 05 needs: engine, endpoints, retrieval and the base LLM layer are present.
- [ ] Blockers for Phase 05: no LLM key. Everything can be built with the fake provider, but the live smoke test
  (05.12) and the Tanglish "after" figure need a real model.

## 10. Git: run these yourself
```
git status
git add -A
git commit -m "feat(engine): 3-valued eligibility engine, rule drafts and review CLI" -m "Pure engine, rule DSL, 22 unverified drafts with 148 scenarios, rules CLI, eligibility API; no reranker at query time (ADR-025)." -m "Phase 04 report: docs/reports/PHASE-04-REPORT.md"
git tag -a phase-04 -m "Phase 04 complete: eligibility engine"
git push -u origin main --follow-tags
```
