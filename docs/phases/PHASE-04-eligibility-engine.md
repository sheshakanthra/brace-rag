# PHASE 04 · Eligibility engine (rules in code)
**Goal:** a deterministic, explainable, three-valued engine; drafted, quote-validated rules for every
selected scheme; the human review workflow; eligibility API endpoints.
**Effort:** L (+ human verification) · **Depends on:** 02 (page text for quote checks), 01 (registries)
**Read first:** `docs/04-ELIGIBILITY-ENGINE.md` (all), `.claude/rules/engine.md`, `docs/08-API-CONTRACT.md`
(facts / eligibility / schemes)

## Tasks
- [ ] **04.1 Facts:** finalize `rules/facts.yaml`: types, domains, units/periods, sensitivity,
  `derive_from`, TA/EN questions and "why we ask". Validate enum values against official sources and cite
  them in comments. Keep `needs_review` on any Tamil string you aren't sure of.
- [ ] **04.2 DSL models:** Pydantic models for the nodes (`all` / `any` / `not` / `cond` / `unclear`), the
  operators table, `cite`, status, `age_as_of`, `display`, verification fields. Export JSON Schema to
  `rules/schema/`.
- [ ] **04.3 Evaluator** (`evaluator.py`, pure):
  - Kleene semantics, non-short-circuit traces, decisive leaves, missing facts from undecided subtrees.
  - Age logic: DOB, `age_as_of`, the ±1-year boundary rule.
  - Money compared exactly with `Fraction`, converting periods.
  - Verdict mapping with the reason codes in `04` §4.
- [ ] **04.4 Planner:** `next_questions` with the scoring in `04` §6, plus `asked` and `declined`
  handling.
- [ ] **04.5 Renderer:** bilingual templates (`04` §7) for conditions, reasons and `unclear`, with
  `en-IN` number formatting.
- [ ] **04.6 Loader/validator (`uv run nalam rules validate`):**
  - schema; facts exist; op/type compatible; values in domain;
  - cite resolvable, with the quote found on the page (fuzzy ≥ 95);
  - every active scheme in the registry has a rule file;
  - scenario tests pass.
- [ ] **04.7 Drafting (`uv run nalam rules draft <id>|--all`):**
  - An LLM (DRAFT_CHAIN, cached) reads the scheme's chunks and produces YAML with a `cite` on every node.
  - Anything ambiguous becomes `unclear`.
  - Output has `status: draft`. Rejected quotes are retried once, then the node is replaced with
    `unclear`.
  - Write `docs/reports/RULES_DRAFT_SUMMARY.md`: per scheme, the count of conditions and `unclear` nodes,
    plus open questions.
- [ ] **04.8 Review CLI (`uv run nalam rules review <id>`), for the human only** (deny-listed for you):
  - Rich TUI showing each condition with its quote and surrounding page text.
  - Actions: accept / edit (`$EDITOR`) / mark unclear / skip.
  - On full accept: stamp `status: verified`, `verified_by: $REVIEWER_NAME`, `verified_on`, then run that
    scheme's scenario tests.
  - Build it and test its logic with injected input, but **never run it against real rules**.
- [ ] **04.9 Scenario tests:** `rules/tests/<id>.yaml` with ≥ 3 cases per scheme. Generated boundary
  cases (value−1, value, value+1) get `origin: generated` and `needs_review: true`.
- [ ] **04.10 Property tests** (Hypothesis profile `ci` = 500 examples): Kleene laws, information
  monotonicity, determinism, no exceptions, and missing-facts soundness (`04` §9).
- [ ] **04.11 API:** `GET /v1/facts`, `POST /v1/eligibility/evaluate`, `GET /v1/schemes`,
  `GET /v1/schemes/{id}` (rendered rules + cited display fields). Unverified rules return UNKNOWN /
  `RULE_UNVERIFIED`. Facts are validated (422). Plus contract tests.
- [ ] **04.12 Readable rules:** generate `docs/reports/RULES_RENDERED.md` (TA + EN per scheme) for
  human review, and `uv run nalam rules render`.
- [ ] **04.13 Benchmark:** evaluate-all latency in-process and through the endpoint (p50/p95).

## 🧑 Human (critical path)
Verify every scheme: `uv run nalam rules review <scheme_id>` (≈ 10–15 min each). Review the Tamil
templates and fact questions. Confirm the generated scenario cases. Before the Phase 06 test-split eval,
**100% of selected schemes must be verified**, or explicitly marked retired.

## Definition of Done
| # | Check | Command / evidence |
|---|---|---|
| 1 | Coverage | `uv run pytest packages/engine --cov=nalam_engine` ≥ 95%; `evaluator.py` 100% |
| 2 | Properties | Hypothesis suite passes with the `ci` profile |
| 3 | Drafts | `uv run nalam rules draft --all` → every scheme drafted; summary written |
| 4 | Validation | `uv run nalam rules validate` → 0 errors |
| 5 | Scenarios | ≥ 3 per scheme; counts of human vs generated (needs_review) listed |
| 6 | API | endpoint tests green; evaluate-all p95 < 50 ms locally |
| 7 | Review aids | `RULES_RENDERED.md` and `RULES_DRAFT_SUMMARY.md` written |
| 8 | Green | `make check` |
| 9 | Verification status | table: scheme → draft / verified (it's fine if the human is still verifying; list what's left) |

## Report and git
Suggested commit: `feat(engine): deterministic 3-valued eligibility engine, rule DSL, drafts and review CLI`.
In "Changes needing human review", list every file under `rules/`. Print the git block, then **STOP**.
