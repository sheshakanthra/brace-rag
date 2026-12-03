# PHASE 01 · Corpus, registry and golden-set tooling
**Goal:** a curated, versioned corpus of **official** scheme documents (Tamil + English), a scheme
registry, a facts registry v0, and the tooling the human uses to start writing the golden set **today**.
**Effort:** M (human-heavy) · **Depends on:** 00
**Read first:** `docs/01-PRD.md` §4 and §8, `docs/05-RAG-PIPELINE.md` §2, `docs/06-EVALUATION.md` §2–4,
`.claude/rules/golden-set.md`

## Tasks
- [ ] **01.1 Candidate schemes:** research 30–40 candidates (central schemes applicable in TN + TN state
  schemes). Write `data/schemes.candidates.md` with one row per scheme:
  - name (TA/EN), level, department, beneficiary group;
  - official PDF URL(s) + landing page, and the languages available;
  - **evidence it is active** (latest G.O. or notice date), plus notes.

  Use only official sources (`*.gov.in`, `*.nic.in`, `tn.gov.in`, and the official PDFs linked from
  scheme portals' "sources" sections). Mark anything unverified as **UNVERIFIED**. Never fill gaps from
  memory.
- [ ] **01.2 🛑 D1:** present the candidates and ask the human to pick the final 20–30. Write
  `data/schemes.selected.yaml` from their answer. Keep working on 01.3–01.7 in the meantime.
- [ ] **01.3 Manifest:**
  - Pydantic model + JSON Schema for `data/manifest.yaml` (`05` §2).
  - Fill it for the selected schemes: 1–4 docs each, preferring TA + EN pairs and department Policy Notes.
  - Add `uv run brace corpus validate`.
- [ ] **01.4 Fetcher (`uv run brace corpus fetch`):**
  - Identify the User-Agent, wait ≥ 2 s between requests, retry with backoff, check the content type,
    fill in sha256 and page count, and skip unchanged files.
  - Anything that fails (login, CAPTCHA, JS-only page) goes into `data/raw/MANUAL_DOWNLOADS.md` with exact
    instructions. **Never bypass protections.**
- [ ] **01.5 Audit (`uv run brace corpus audit`):** write `docs/reports/CORPUS_AUDIT.md` with, per doc:
  pages, text-layer coverage, `tamil_ratio`, legacy font names, image-only pages, tables found, and
  whether `published_on` is known. Finish with a "risks for Phase 02" summary.
- [ ] **01.6 Registries:**
  - `rules/registry.yaml` (per scheme: names TA/EN, aliases including Tanglish spellings, level,
    department, categories, beneficiary tags, `doc_ids`, `scheme_status`).
  - `rules/facts.yaml` v0 (`04` §2): only the facts the selected schemes' eligibility sections actually
    use. TA/EN questions drafted, `needs_review: true`.
  - Pydantic models + validation (`uv run brace rules validate` covers both files for now).
- [ ] **01.7 Golden tooling:**
  - `eval/golden/README.md`: the full authoring guide from `06` §2–3, with examples and a "how to copy a
    quote + page" walkthrough.
  - `eval/golden/golden.template.yaml`: 3 items with `example: true` and `verified: false` (Tamil
    eligibility_incomplete, Tanglish documents question, English out_of_scope).
  - JSON Schema in `eval/golden/schema/`.
  - `uv run brace golden validate`: schema, unique ids, known scheme/doc ids, profile keys. Quote checks
    warn until Phase 02 text exists.
  - `uv run brace golden stats`: coverage matrix of scheme × language × category vs targets, written to
    `eval/golden/STATS.md`.

  **You never create or edit `eval/golden/golden.yaml`** (a hook blocks it). The human creates it from
  the template.
- [ ] **01.8 🛑 D3:** ask whether to commit PDFs. Default: `data/raw/` stays gitignored, and
  manifest + sha256 make it reproducible.

## 🧑 Human (start now; this is the critical path)
1. Pick the final schemes (D1).
2. Download the PDFs listed in `MANUAL_DOWNLOADS.md` into `data/raw/<doc_id>.pdf`.
3. `cp eval/golden/golden.template.yaml eval/golden/golden.yaml`, delete the examples, and start writing.
   Aim for **≥ 15 by the end of this phase** and ≥ 40 by the end of Phase 03.
4. Skim the Tamil questions in `rules/facts.yaml`.

## Definition of Done
| # | Check | Command |
|---|---|---|
| 1 | Manifest valid | `uv run brace corpus validate` |
| 2 | Docs present | `uv run brace corpus fetch` → every selected doc present or listed in MANUAL_DOWNLOADS |
| 3 | Audit written | `uv run brace corpus audit` → `docs/reports/CORPUS_AUDIT.md` |
| 4 | Registries valid | `uv run brace rules validate` |
| 5 | Golden tooling works | `uv run brace golden validate` (template → 0 errors) and `uv run brace golden stats` |
| 6 | Green | `make check` |

## Report and git
Suggested commit: `feat(corpus): manifest, polite fetcher, audit, registries and golden-set tooling`.
List D1 and D3 outcomes and the manual-download list in the report. Print the git block, then **STOP**.
