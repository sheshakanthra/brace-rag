# PHASE 02 · Tamil-aware ingestion
**Goal:** high-fidelity text and structure from every PDF (Tamil and English), turned into normalized,
section-aware, deterministic chunks.
**Effort:** L · **Depends on:** 01
**Read first:** `docs/05-RAG-PIPELINE.md` §3–5, `.claude/rules/rag.md`, `docs/reports/CORPUS_AUDIT.md`

## Tasks
- [ ] **02.1 Extractor:** PyMuPDF `get_text("dict", sort=True)` blocks/spans with font size and flags;
  repeated header/footer removal; `find_tables()` → markdown tables. Lazy-import PyMuPDF (only installed
  with the `ingest` extra).
- [ ] **02.2 Tamil detectors** (`ingest/tamil.py`): `tamil_ratio`, `invalid_seq_rate`, `legacy_font`,
  `empty_text`, `garbage`, with the thresholds in `05` §3 (made configurable).
- [ ] **02.3 Repair chain:**
  - pre-base vowel reorder (exact regex in `05` §3) → NFC;
  - legacy conversion via `open-tamil` with validity scoring (accept ≥ 0.95);
  - OCR fallback (300 DPI, `tam+eng`, mean confidence recorded).

  Re-check the detectors after each step. Record `extraction_method`, `quality` and `tamil_ratio` per
  page.
- [ ] **02.4 Normalizer:**
  - NFC, ZWJ/ZWNJ cleanup, whitespace and hyphenation fixes.
  - Tamil digits → ASCII in the numbers index; currency unification.
  - **Number extraction**: Indian grouping, decimals, %, ranges, lakh/crore/thousand and
    லட்சம்/கோடி/ஆயிரம் → `numbers[]`.
- [ ] **02.5 Structure:**
  - Heading detection → `heading_path[]`.
  - Section classifier from `config/sections.yaml` (bilingual lexicon in `05` §5).
  - Label a 50-chunk sample (`data/labels/sections.sample.yaml`, a dev artifact, not ground truth) and
    report accuracy.
- [ ] **02.6 Chunker:**
  - bge-m3 tokenizer counts; target 350–500 tokens, max 700, 60-token overlap within a section.
  - Never split list items or table rows; large tables are split by rows with the header repeated.
  - `embed_text` = contextual header + text. `chunk_id = sha1(doc_id|page_start|normalized_text)[:16]`.
- [ ] **02.7 Outputs:** `data/processed/<doc_id>.pages.jsonl` and `data/processed/chunks.jsonl`. Wire up
  `uv run nalam ingest run [--doc <id>]` and `make ingest`.
- [ ] **02.8 Reports:**
  - `docs/reports/INGESTION_SUMMARY.md`: per doc, the method mix, quality, low-confidence OCR pages and
    chunk counts.
  - `docs/reports/INGESTION_SAMPLES.md`: 5 random chunks per doc, shown in full, for a human to eyeball.
- [ ] **02.9 Golden quote checks:** `nalam golden validate` now fuzzy-matches each human-written quote
  against page text (≥ 90). List mismatches for the human. **Do not edit `golden.yaml`.**
- [ ] **02.10 Tests:**
  - Detector and repair unit tests with crafted strings: reorder cases, a valid-text no-op, NFC
    recomposition of ொ/ோ.
  - Number-extraction tests (`1,20,000`, `1.2 lakh`, `1.2 லட்சம்`, `₹ 5,000`, `60%`, Tamil digits).
  - Chunker golden-file tests; determinism test (run twice → identical ids).
  - A tiny fixture PDF set under `packages/rag/tests/fixtures/` (generated, or permissively licensed
    pages).

## 🧑 Human
Read `INGESTION_SAMPLES.md`. **Only a Tamil reader can confirm the Tamil is correct.** Reply "samples OK"
or list the bad doc_ids. Fix any quote mismatches in your golden items. Keep writing golden questions.

## Definition of Done
| # | Check | Command / evidence |
|---|---|---|
| 1 | All docs processed | `make ingest` → summary table: 100% of docs, method mix |
| 2 | Tamil integrity | after repair, `invalid_seq_rate` < 0.1/100 chars on ≥ 98% of Tamil pages; the rest flagged |
| 3 | OCR quality listed | pages with mean confidence < 70 listed in the summary |
| 4 | Section classifier | accuracy ≥ 0.85 on the 50-chunk sample |
| 5 | Determinism | re-run → identical `chunk_id` set (diff count = 0) |
| 6 | Golden quotes | `uv run nalam golden validate` → mismatches listed (0 errors from tooling) |
| 7 | Green | `make check` |
| 8 | Human sign-off | "samples OK" recorded in the report (or "awaiting human" + doc list) |

## Report and git
Suggested commit: `feat(ingest): Tamil-aware PDF extraction, repair, OCR fallback and section chunking`.
Print the git block, then **STOP**.
