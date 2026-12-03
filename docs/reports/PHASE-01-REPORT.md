# Phase 01 Report: Corpus, registries and golden-set tooling

| Field | Value |
|---|---|
| Status | ✅ Complete (human review items in §7) |
| Date | 2026-12-03 |
| Commit base | `1bc017a` + uncommitted Phase 01 work |
| Corpus / rules / thresholds version | manifest v1, `data/manifest.yaml` sha256 `9816d603f3b4…`, 19 PDFs / 4,390 pages / registry v1 + facts v1 (v0 draft content) / thresholds unchanged |

## 1. Summary
BRACE now has a pinned, fetched and audited corpus: 2026-27 TN Policy Notes in Tamil and English for 9
departments, plus the PM-KISAN guidelines. It also has a registry of the 22 selected schemes, a facts
registry v0 with page citations, and the tooling a human needs to start writing the golden set today.
See it work: `uv run brace corpus fetch`, `uv run brace rules validate`, `uv run brace golden stats`.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| Phase 00 follow-up: git guard | `.claude/hooks/guard-git.mjs`, `guards.test.mjs` | Redirections (`2>&1`, `>file`, `<file`, `&>`, `>&-`, fd prefixes) are skipped when the guard reads git args. Heredoc bodies are still scanned on purpose (`bash <<EOF` runs them). +13 block / +12 allow cases; diff shown in chat. |
| D1 candidates & selection | `data/schemes.candidates.md`, `data/schemes.selected.yaml` | 37 candidates with page refs and status evidence. D1 → 22 schemes. |
| Manifest + validate | `brace_rag.corpus.manifest`, `data/manifest.yaml`, `brace corpus validate` | Only https `.gov.in`/`.nic.in` sources. sha256 + pages + retrieved_on are filled in by fetch. Tamil titles read from the rendered covers. |
| Polite fetcher | `brace_rag.corpus.fetch`, `brace corpus fetch` | Identifying UA, ≥ 2 s between requests, backoff that honours Retry-After, content-type and `%PDF` checks, atomic writes, skips unchanged files. 401/403/HTML/CAPTCHA responses go to `MANUAL_DOWNLOADS.md` and are never bypassed. TLS uses the OS trust store (ADR-018). |
| Audit | `brace_rag.corpus.audit`, `brace corpus audit`, `docs/reports/CORPUS_AUDIT.md` | Per doc: text-layer %, tamil_ratio, invalid Tamil sequences, legacy fonts, image-only pages, tables (sampled, ADR-019), published_on, plus a "Risks for Phase 02" section. |
| Scheme registry | `brace_rag.corpus.registry`, `rules/registry.yaml` | 22 schemes: TA/EN names, aliases (incl. Tanglish and the old "Kalaignar Magalir Urimai" name), level, department, categories, beneficiary tags, docs, status evidence, eligibility pages. All `needs_review: true`. |
| Facts registry v0 | `brace_engine.facts` (pure), `rules/facts.yaml`, `brace rules validate` | 38 facts. Each one cites the scheme page(s) that use it. TA/EN asks drafted. All `needs_review: true`. |
| Golden tooling | `brace_evals.golden`, `brace_evals.stats`, `eval/golden/README.md`, `golden.template.yaml`, `brace golden validate/stats`, `eval/golden/STATS.md` | Schema, unique ids, known schemes/docs/pages, profile keys in facts, fuzzy quote check (≥ 90, warns until Phase 02 text exists), script detection, coverage matrix vs targets, deterministic split function. |
| JSON Schemas | `brace schemas [--check]` → `data/schema/`, `rules/schema/`, `eval/golden/schema/` | A drift test fails if a committed schema differs from its model. |
| Makefile | `corpus-validate`, `corpus-fetch`, `corpus-audit`, `rules-validate`, `golden-validate`, `golden-stats`, `schemas` | Real commands now; no git anywhere. |

## 3. Definition of Done: evidence
All commands were run in this session on 2026-12-03 (Windows, Git Bash).
| DoD item | Command | Result |
|---|---|---|
| 1 Manifest valid | `uv run brace corpus validate` | ✅ `data/manifest.yaml is valid: 0 error(s), 19 warning(s)` (18 × published_on unknown, 1 × no title.ta for the EN-only PM-KISAN guidelines) |
| 2 Docs present | `uv run brace corpus fetch` | ✅ `19/19 present; 0 listed in data/raw/MANUAL_DOWNLOADS.md; 0 changed upstream` |
| 3 Audit written | `uv run brace corpus audit` | ✅ `Wrote docs/reports/CORPUS_AUDIT.md: 19 audited, 0 missing.` (3 m 44 s, tables mode `sample`) |
| 4 Registries valid | `uv run brace rules validate` | ✅ `rules/registry.yaml and rules/facts.yaml are valid: 0 error(s), 2 warning(s)` (22 schemes / 38 facts need review) |
| 5 Golden tooling | `uv run brace golden validate` / `uv run brace golden stats` | ✅ `eval/golden/golden.template.yaml: 3 item(s) valid: 0 error(s), 3 warning(s)` (3 × "quote not checked … (Phase 02)") / ✅ `Wrote eval/golden/STATS.md: 0 item(s), 3 example(s) excluded.` |
| 6 Green | `make check` | ✅ exit 0: ruff `All checks passed!`, pyright `0 errors, 0 warnings`, pytest `192 passed`, web Vitest `4 passed` |
| (Phase 00 answer) hook tests | `node --test .claude/hooks/guards.test.mjs` | ✅ `tests 61, pass 61, fail 0` |

## 4. Quality
- Tests: Python 192/192 passed; total coverage 94%; `packages/engine` 100% (20 tests). Web 4/4.
- Lint / types: ruff ✅, pyright ✅ (0 errors; strict on engine), eslint ✅, tsc ✅ (via `make check`).
- Corpus metrics (from `CORPUS_AUDIT.md`):

| | EN (10 docs) | TA (9 docs) |
|---|---|---|
| Pages | 2,014 | 2,376 |
| Text-layer coverage | 87–100% | 91–99% |
| tamil_ratio | 0.00–0.01 | 0.63–0.98 |
| Legacy font (TAU-Marutham etc.) | 7 docs (Tamil words only) | 9 / 9 |
| Image-only pages | 88 | 73 |

## 5. Decisions & deviations
- **D1** (human): "Starred, minus weak rules" → **22 schemes**. Correction: I first said 26 were starred,
  but there are 25. 25 minus the weak ones gives 22, not 23 (noted in `data/schemes.candidates.md`).
- **D3** (human): keep `data/raw/` gitignored. The manifest pins URL + sha256, and `brace corpus fetch`
  rebuilds the folder.
- **ADR-016** Corpus v1 = 2026-27 TN Policy Notes (TA+EN) + PM-KISAN guidelines; known limits (G.O.-only details).
- **ADR-017** Facts models live pure in `brace_engine`; money facts may be `point_in_time` (fixed-asset caps).
- **ADR-018** Fetcher verifies TLS against the OS trust store (`truststore`), because pmkisan.gov.in serves
  an incomplete chain. Verification is never disabled.
- **ADR-019** Audit samples `find_tables()` on 12 pages/doc by default (`--tables full|off` exist).
- Small, no ADR: golden `verified`/`example` are `StrictBool`, so the string `"yes"` can never count as
  verified. The audit strips stacked subset prefixes (`AAAZCN+DNNKZS+TAU-Marutham`) and decodes `#20`.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|
| Tamil PDFs use TAU-Marutham. Copied text is scrambled (invalid sequences 2.1–11.6 per 100 chars). | Tamil retrieval and Tamil golden quotes can't use the raw text layer. | 02: reorder → legacy-font conversion → OCR chain, per-page `extraction_method` |
| 161 image-only pages | Content missed without OCR | 02 (needs Tesseract `tam`, human install) |
| `published_on` unknown for 18 Policy Notes (no PDF date metadata) | Freshness / conflict handling | 02 or human: read the date from the document or the cms page |
| Policy Notes lack some rule details: Magalir Urimai ineligible categories, the definition of "destitute", the NFBS trigger, BC/MBC sub-scheme conditions on p.15 | Those rules must stay unclear/unverified | 04, plus the human adds the relevant G.O.s to the manifest |
| NFBS benefit amount not found in the Revenue note | Amount questions → abstain | Add a source if wanted |
| Table counts are sampled | Lower bound only | 02 table-aware chunking detects tables itself |
| A stale copy of the old Nalam rules sits above the repo: `C:\Users\shesh\Desktop\.claude\rules\*.md` | Claude Code loads it with `nalam_*` names alongside the repo's own rules (harmless but confusing) | Human: delete or rename that folder |

## 7. 🧑 Human actions needed
1. **Review the Tamil in `rules/registry.yaml`** (22 `names.ta`, `department.ta`, Tanglish aliases). I read
   the Tamil from rendered page images, because the text layer is unusable. Leave `needs_review: true` until
   you have checked each one: Phase 04 tooling will flip it, not Claude.
2. **Review `rules/facts.yaml`** (38 facts): the Tamil questions, enum values (`community`, `disability_type`,
   `marital_status`), and the `is_destitute` self-declaration wording.
3. **Start the golden set:** copy `eval/golden/golden.template.yaml` to `eval/golden/golden.yaml`, read
   `eval/golden/README.md`, and write ≥ 15 items (target 120). Then run `uv run brace golden validate` and
   `uv run brace golden stats`.
4. **Install Tesseract with Tamil** before Phase 02 (Windows: `winget install UB-Mannheim.TesseractOCR`, then
   make sure `tam.traineddata` is in its `tessdata` folder).
5. Optional: the G.O.s for Magalir Urimai Thittam (ineligible categories) and the pension "destitute"
   definition. If you find official PDFs, tell me and I'll add them to the manifest.
6. Delete the stale `C:\Users\shesh\Desktop\.claude\rules\` folder (old Nalam copies).

## 8. Changes needing human review
- **Under `rules/`** (all new):
  - `rules/registry.yaml`: 22 schemes, all `needs_review: true`.
  - `rules/facts.yaml`: 38 facts v0, all `needs_review: true`.
  - `rules/schema/registry.schema.json` and `rules/schema/facts.schema.json`: generated by `uv run brace schemas`.
  - No rule files (`rules/schemes/`) yet, and nothing is marked verified.
- **Under `eval/golden/`** (tooling only; `golden.yaml` was not created or touched):
  - `README.md`: the authoring guide.
  - `golden.template.yaml`: 3 items, `example: true`, `verified: false`. Their quotes were copied from PDF
    text: revenue-en p27/p29, pmkisan p8.
  - `schema/golden.schema.json`: generated.
  - `STATS.md`: generated, 0 items.
- **Must NOT be committed:** nothing found. `data/raw/` (19 PDFs + `MANUAL_DOWNLOADS.md`) shows as
  ignored (`!!`). There is no `.env`, no file over 50 MB outside `data/raw/`, and no `*.sqlite`.
- Also review: `.claude/hooks/guard-git.mjs` (redirect fix you approved), `docs/DECISIONS.md`
  (ADR-016 to ADR-019), `Makefile`.

## 9. Next phase readiness
- [x] Inputs for Phase 02 are present: 19 PDFs with sha256, and the audit with per-doc risks.
- [x] Golden tooling is ready for the human to start writing.
- [ ] Blockers for Phase 02: Tesseract `tam` not yet installed (OCR of 161 pages). Phase 02 can start
  with text extraction + Tamil repair and use fixtures for OCR until it is installed.

## 10. Git: run these yourself
```
git status
git add -A
git commit -m "feat(corpus): manifest, fetcher, audit, registries, golden tooling" -m "Phase 01: 19 official TA/EN docs pinned and audited, 22-scheme registry, facts v0, golden README/template/validate/stats, JSON schemas; git guard ignores redirects. ADR-016..019." -m "Phase 01 report: docs/reports/PHASE-01-REPORT.md"
git tag -a phase-01 -m "Phase 01 complete: corpus, registries and golden-set tooling"
git push -u origin main --follow-tags
```
