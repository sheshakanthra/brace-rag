# BRACE (Bilingual Retrieval, Abstention & Code-checked Eligibility): build and ship plan

**What we're building:** a bilingual (தமிழ் + English) welfare-scheme finder for Tamil Nadu. It answers
questions with RAG over official scheme PDFs. **Eligibility is computed by deterministic code, not by the
LLM.** It abstains whenever eligibility or the answer is unclear. Quality is proven with **recall@k,
faithfulness and abstention accuracy** on a **hand-written golden set of ≥ 100 questions**.

**Cost:** ₹0. No paid databases, no paid APIs, no subscriptions (`03-TECH-STACK.md`).
**Git:** 100% human-controlled. Claude prints the commands and you run them.

## The three guarantees (everything else serves these)
| # | Guarantee | Enforced by |
|---|---|---|
| G1 | Eligibility verdicts come only from code | `packages/engine` (Kleene 3-valued logic), verdict-lock guard, UI renders verdicts from engine JSON |
| G2 | The system abstains when unsure | abstention policy A1–A8 (`05-RAG-PIPELINE.md` §8), calibrated on the dev split |
| G3 | Every claim is grounded in an official document | citation guard + numeric-grounding guard + faithfulness metric |

## Files in this pack
```
CLAUDE.md                      Claude Code operating manual (loaded every session, < 200 lines)
KICKOFF.md                     setup + first prompt + per-phase prompt
.claude/settings.json          permissions: deny git writes, protect .env, allow dev commands
.claude/hooks/*.mjs            guardrail hooks (git, integrity) + self-tests
.claude/rules/*.md             path-scoped rules (engine, golden set, frontend, python, rag)
docs/01-PRD.md                 product: users, scope, requirements, success metrics
docs/02-ARCHITECTURE.md        system design, flows, data model, repo layout
docs/03-TECH-STACK.md          zero-cost stack, free-tier facts (verified 2026-12-02)
docs/04-ELIGIBILITY-ENGINE.md  facts registry, rule DSL, 3-valued evaluator, review workflow
docs/05-RAG-PIPELINE.md        Tamil-aware ingestion, hybrid retrieval, generation, guards, abstention
docs/06-EVALUATION.md          golden set spec, metric definitions, judge protocol, ship gate
docs/07-UI-UX.md               design brief for UI UX Pro Max, IA, pages, a11y, Tamil typography
docs/08-API-CONTRACT.md        endpoints, schemas, SSE events, errors
docs/09-SECURITY-PRIVACY.md    threat model, privacy design, DPDP-aligned practices
docs/10-DEPLOYMENT.md          $0 hosting options, prod compose, Caddy, runbook, CI
docs/DECISIONS.md              ADR log (append-only)
docs/phases/PHASE-00..09       one file per phase: goal, tasks, DoD, git step
docs/templates/PHASE_REPORT.md report skeleton Claude fills at each phase end
```

## Phase map
| Phase | Name | Effort | Claude builds | 🧑 You do | Exit artifact |
|---|---|---|---|---|---|
| 00 | Bootstrap | S | monorepo, tooling, compose, CI, guard self-test, skill check | WSL setup, keys | green `make check` |
| 01 | Corpus | M | manifest, fetcher, audit, scheme registry, golden tooling | pick schemes, download blocked PDFs, **start golden Qs** | `CORPUS_AUDIT.md` |
| 02 | Ingestion | L | Tamil-aware extraction, repair, OCR, chunking | eyeball Tamil samples | `chunks.jsonl` + samples |
| 03 | Retrieval | L | bge-m3 hybrid on Qdrant, rerank, recall@k v0, bake-off | ≥ 40 golden Qs | retrieval report |
| 04 | Eligibility engine | L | Kleene engine, DSL, drafts, review CLI, API | **verify every rule** | verified `rules/` |
| 05 | Answers + abstention | L | LLM layer, query understanding, guards, abstention, `/v1/ask` | smoke-test 10 answers | grounded answers |
| 06 | Evaluation | M | all metrics, judge, calibration, reports, CI gate | finish ≥ 100 Qs, label 30 judge items | eval report v1 |
| 07 | Frontend | L | UI UX Pro Max design system, bilingual app | review Tamil copy, phone test | web app + screenshots |
| 08 | Hardening | M | security, privacy, ONNX speedups, load test | — | hardening report |
| 09 | Ship | M | prod compose, Caddy, runbook, docs, final eval | create free VM and DNS, run deploy | live URL, v1.0.0 |

S ≈ 1 Claude Code session, M ≈ 1–2, L ≈ 2–3. Phases are sequential, while human tasks run in parallel.
**The critical path is human:** golden questions (start in Phase 01) and rule verification (Phase 04). Start
those early and nothing waits on you.

## Working agreement
1. Claude does one phase, writes `docs/reports/PHASE-XX-REPORT.md`, prints the git block and **stops**.
2. You review, run git, `/clear`, then `go phase NN`.
3. Deviations are allowed if better. They get logged in `docs/DECISIONS.md` and called out in the report.
4. Any 🛑 DECISION in a phase file means Claude asks you before proceeding.
