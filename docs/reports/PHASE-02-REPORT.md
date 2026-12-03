# Phase 02 Report: Tamil-aware ingestion

| Field | Value |
|---|---|
| Status | ⚠️ Partial: DoD 4 (section classifier 0.66 < 0.85) not met; DoD 8 awaiting human. All other DoD items ✅ |
| Date | 2026-12-03 |
| Commit base | `85aef6f` + uncommitted Phase 02 work |
| Corpus / rules / thresholds version | manifest v1 with `ingest_pages` (`data/manifest.yaml` sha256 `66641fd8d21d…`), 19 PDFs, 194 of 4,390 pages ingested / registry v1 + facts v1 (unchanged) / thresholds v1 (unchanged) / `config/ingest.yaml` v1, `config/sections.yaml` v2, extractor v4 |

## 1. Summary
`uv run brace ingest run` (or `make ingest`) turns the 19 corpus PDFs into `data/processed/<doc_id>.pages.jsonl` and
`data/processed/chunks.jsonl`: 107 deterministic, section-tagged, bilingual chunks from 194 scheme-relevant pages.
The TAU-Marutham Tamil text layer cannot be trusted, so Tamil pages are OCR'd and the OCR is reconciled with the
text layer. All 85 Tamil pages pass the invalid-sequence check. See `docs/reports/INGESTION_SUMMARY.md` and `INGESTION_SAMPLES.md`.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| Config | `config/ingest.yaml` (new), `config/sections.yaml` v2 | Detector thresholds, OCR, layout and chunk settings are data. The section lexicon was extended in both languages and `general` got cues. |
| Tamil detectors and repairs | `brace_rag/ingest/tamil.py` | `tamil_ratio`, `invalid_seq_rate`, `garbage`, `legacy_font`, `empty_text`, word validity. Pre-base vowel reorder is a left-to-right scan whose look-behind reads the *output*, so chained syllables are fixed; then NFC. A legacy converter runs only where open-tamil has a faithful mapping. `corpus/audit.py` now reuses these detectors. |
| Extraction | `ingest/extract.py`, `ingest/ocr.py` | PyMuPDF (lazy) layout with rotation; `find_tables()` with a fallback grid built from ruling lines for rotated landscape tables. Tesseract adapter: full page with masks, regions with rotation, 400 dpi zoom, cell-edge snapping. |
| Repair chain | `ingest/repair.py`, `ingest/reconcile.py` | Per line and cell: as-is → reorder → convert → OCR. Whole-page OCR when ≥ 30% of letters are bad. New method `text+ocr_lines`. OCR is reconciled with the layer (decimal points, bullets, enumerators; unconfirmed numbers counted). A 300/400 dpi recheck runs on lines that still have invalid sequences. |
| Normalizer | `ingest/normalize.py` | NFC; joiner cleanup (kept only in க்‌ஷ); hyphenation and whitespace fixes. Number extraction: Indian grouping, decimals, %, ranges (-, –, to, முதல்), lakh/crore/thousand and இலட்சம்/கோடி/ஆயிரம், Tamil digits, ₹/Rs/INR/ரூ., dd.mm.yyyy dates. |
| Structure | `ingest/structure.py` | Running header/footer removal (digit-wildcard, 10% band, > 60% of pages); heading levels; `heading_path` (reset at page gaps in scoped ranges); list items; bilingual lexicon section classifier. English cues match whole words; English scheme names don't vote. |
| Chunker | `ingest/chunk.py`, `ingest/tokens.py` | bge-m3 tokenizer counts; target 350–500, max 700, 60-token overlap within a section. List items and table rows are never split; table header repeated. `embed_text` = contextual header + text. `chunk_id = sha1(doc_id\|page_start\|normalized_text)[:16]`. Scheme matching by name/alias, else page proximity. |
| Pipeline and reports | `ingest/pipeline.py`, `ingest/report.py`, `ingest/models.py`, `ingest/config.py` | Process pool (12 workers, `OMP_THREAD_LIMIT=1`). Extraction cache keyed by sha256, page list, config and `EXTRACTOR_VERSION`. Writes `INGESTION_SUMMARY.md` and `INGESTION_SAMPLES.md`. |
| Scope (ADR-021) | `corpus/scope.py`, `corpus/manifest.py` (`ingest_pages`, `expand_ranges`, `compress_ranges`, `pages_to_ingest`), `data/manifest.yaml`, `data/schema/manifest.schema.json` | `brace corpus scope [--write]` sets registry-cited pages ± 3 per document. |
| CLI and Makefile | `brace_cli/ingest_cmd.py`, `main.py`, `paths.py`, `Makefile` | `brace corpus scope`, `brace ingest run [--doc] [--workers] [--force] [--all-pages]`, `brace ingest sections-sample` and `sections-score`. `make ingest [DOC=…]`. `make setup` pre-downloads the bge-m3 tokenizer. |
| Golden tooling | `brace_evals/golden.py` | The quote check message now says when a page is outside the ingest scope. `golden.yaml` is not touched. |
| Labels (dev artifact) | `data/labels/sections.sample.yaml` | 50 stratified chunks, labelled by Claude from the excerpt text without seeing predictions. Not ground truth. |
| Tests and fixtures | `packages/rag/tests/test_ingest_{tamil,normalize,reconcile,structure,chunk,repair,extract}.py`, `test_corpus_scope.py`, `ingest_fakes.py`, `fixtures/make_fixtures.py`, `fixtures/ingest_sample.pdf`, `fixtures/chunks.snapshot.json`, `packages/cli/tests/test_cli_ingest.py` | The fixture PDF is generated with invented placeholder text: header/footer, bold headings, bullets, a ruled table and an image-only page. OCR paths are tested with a fake OCR engine. |
| Deps | `packages/rag/pyproject.toml` `ingest` extra: + `tokenizers`, `huggingface-hub`; `uv.lock` | Free, local. The AGPL PyMuPDF stays in the offline-only extra. |

## 3. Definition of Done: evidence
| DoD item | Command | Result |
|---|---|---|
| 1 All docs processed | `make ingest` (cached), and earlier `uv run brace ingest run --force` (221 s wall) | ✅ `19/19 docs, 194 pages, 107 chunks`. Method mix: `text` 105, `text+reorder` 0, `legacy_converted` 0, `text+ocr_lines` 3, `ocr` 86 |
| 2 Tamil integrity | same run, `INGESTION_SUMMARY.md` | ✅ `85 / 85 Tamil pages (100.0%) have invalid_seq_rate < 0.1/100`. Caveat: this detects *invalid sequences* only. Wrong-but-valid OCR words exist (e.g. டுசயல்படுத்துவதற்காக in agri-ta p101 for செயல்படுத்துவதற்காக), hence DoD 8. |
| 3 OCR quality listed | same | ✅ `OCR pages with mean confidence < 70: 0`. Lowest page quality is hfw-ta 0.77. The 30 pages with OCR numbers not confirmed by the text layer are listed in the summary. |
| 4 Section classifier | `uv run brace ingest sections-score` | ❌ `section accuracy: 33/50 = 0.660`. It was 0.520 with the spec lexicon; v2 lexicon plus whole-word matching plus scheme-name masking reached 0.660. A parameter sweep (heading weight 0–3 × body window 200–full) peaked at 36/50. Not tuned further, to avoid fitting cues to these 50 items. No held-out sample was labelled. See §6. |
| 5 Determinism | ids saved → `uv run brace ingest run --force` (full re-extraction and re-OCR) → ids diffed | ✅ `107` vs `107`, `diff lines: 0`. Also `test_deterministic_ids` and the fixture pipeline test (run twice, same ids). |
| 6 Golden quotes | `uv run brace golden validate` | ✅ `eval/golden/golden.template.yaml: 3 item(s) valid: 0 error(s), 1 warning(s)`. 0 quote mismatches; ex001's two quotes matched (≥ 90) on revenue-en p27 and p29. ex002 is unchecked: pmkisan p8 is outside `ingest_pages` (1-6). `golden.yaml` does not exist yet. |
| 7 Green | `make check` | ✅ exit 0. ruff: all checks passed, 75 files formatted. pyright: 0 errors. pytest: `285 passed`, coverage 89%. Web: 4 tests passed. |
| 8 Human sign-off | — | ⏳ **awaiting human**: Tamil review of `INGESTION_SAMPLES.md` for all 9 TA docs (revenue-ta, spi-ta, swwe-ta, wdap-ta, hfw-ta, bcmbc-ta, agri-ta, fisheries-ta, rd-ta) |

## 4. Quality
- Tests: 285/285 Python passed (Phase 01: 192, so +93 in this phase: rag ingest/scope + CLI), web 4/4. Total
  coverage 89% (Phase 01: 94%; Δ −5 points from the Tesseract adapter and the HF download path).
  New modules: tamil 99%, normalize 98%, structure 94%, ingest_cmd 90%, reconcile 89%, extract 85%, repair 83%,
  report 80%, pipeline 79%, chunk 75%, ocr 44% (the Tesseract adapter needs a real Tesseract; it is exercised
  by the ingestion runs, not by unit tests), tokens 54% (the HF download path).
- Lint / types: ruff ✅, pyright ✅ (0 errors), eslint ✅, tsc ✅ (via `make check`).
- Ingestion metrics (N = pages or chunks, from `INGESTION_SUMMARY.md`):

  | Metric | Value |
  |---|---|
  | Pages ingested | 194 (EN 109, TA 85) |
  | Tamil pages passing integrity | 85/85 (first run this phase: 78/85) |
  | Mean OCR page quality (TA) | 0.89–0.92 per doc; min 0.77 (hfw-ta) |
  | Pages with unconfirmed OCR numbers | 30 (all TA) |
  | Chunks | 107; tokens min 26 / median 423 / max 500 |
  | Sections | general 52, benefits 40, eligibility 13, process 2 |
  | Section accuracy (50-chunk dev sample) | 33/50 = 0.66 |

- **OCR time saved by the scope (ADR-021):** measured whole-page OCR costs about 11.5–11.9 s of CPU per Tamil page.
  - Every Tamil page: 2,376 pages ≈ 7.6–7.9 CPU-hours, about 40 min wall on 12 workers.
  - Scoped: 85 pages ≈ 17 CPU-minutes. A full forced run of all 194 pages takes 221 s wall.
  - Saving: about 96% of the OCR work, roughly 7.5 CPU-hours per full re-extraction.
  - Cached re-runs (chunking only) take about 1 s.

## 5. Decisions & deviations
- **ADR-020**: TAU-Marutham Tamil is OCR'd, not converted. The converter was time-boxed to about 15 of 30 minutes.
  Best open-tamil word validity was 0.792 (anjal), below the 0.95 bar, and wrong mappings are often well-formed.
  OCR is reconciled with the text layer. This adds the `text+ocr_lines` method, cell-wise table OCR with rule-snapped
  edges and rotated-table grids, and the 300/400 dpi recheck.
- **ADR-021**: v1 ingests only registry pages ± 3, recorded as `ingest_pages` in the manifest. This saves about 96%
  of OCR time and keeps off-topic budget narrative out of the index.
- Minor, no ADR:
  - `config/sections.yaml` v2. Matching rules: whole-word English cues; capitalised English scheme names don't vote.
  - `EXTRACTOR_VERSION` is part of the extraction cache key.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|
| Section classifier 0.66 < 0.85 (DoD 4). Misses are mostly overview chunks that list several schemes (general vs benefits) and long chunks that mix sections. | `section` is a soft retrieval/display signal, so wrong tags slightly weaken section filters. It does not affect verdicts, which come from the engine. | 🛑 **Human decision**, options in §7 |
| Wrong-but-valid OCR words are not detectable by sequence checks | Some Tamil words are misspelt in chunks (agri-ta p101). This can hurt lexical retrieval and quotes. | Human sample review (DoD 8). Possible later step: a Tamil wordlist / spell-check signal (Phase 03+) |
| 30 TA pages have OCR numbers the text layer could not confirm | An amount could be misread. The guard re-grounds numbers against chunks, not against the PDF. | Human spot-check of the listed pages. Phase 05 numeric guard plus engine-only verdicts limit the impact. |
| Parity gaps: `swwe-en` 53-59 and `hfw-en` 93-99 have no TA counterpart pages in the registry | TA users get no chunks for those scheme pages | Human adds TA pages to `rules/registry.yaml`, then `brace corpus scope --write` and `make ingest` |
| Pages outside `ingest_pages` are not searchable | Out-of-scope facts abstain, as designed | Widen scope per scheme as needed (`--context`, registry pages) |
| OCR adapter (`ocr.py`) 44% unit coverage | Tesseract paths are covered only by real runs | Optional `slow`-marked Tesseract test (Phase 03) |
| Stale copy `C:\Users\shesh\Desktop\.claude\rules\` (outside the repo) still says `nalam_rag` | Confusing for sessions started in `Desktop/` | Human deletes or updates it |

## 7. 🧑 Human actions needed
1. **Tamil review (DoD 8):** read `docs/reports/INGESTION_SAMPLES.md` (5 chunks per doc). Reply "samples OK" or list
   the bad doc_ids. Only a Tamil reader can confirm the Tamil.
2. **🛑 Decide DoD 4 (section classifier, 0.66 vs 0.85).** Options:
   - (a) Accept it for v1 as a soft signal and revisit in Phase 03, where bge-m3 embeddings are loaded anyway: an
     embedding nearest-section classifier, scored on a fresh held-out sample.
   - (b) Relabel and re-score yourself (`data/labels/sections.sample.yaml`; Claude's labels are one annotator's
     reading and general/benefits is often ambiguous). Then `uv run brace ingest sections-score`.
   - (c) Allow multi-label sections, so a chunk can be both general and benefits.

   Claude recommends (a).
3. Spot-check the pages listed under "OCR numbers not confirmed" in `INGESTION_SUMMARY.md` against the PDFs.
4. Optional: add TA registry pages for the swwe/hfw parity gaps (§6), then run `uv run brace corpus scope --write` and `make ingest`.
5. Create `eval/golden/golden.yaml` from the template and keep writing golden questions.
   ex002's evidence page (pmkisan p8) is outside the current scope. Either pick an in-scope page or add p8 to the
   registry's pages for PM-KISAN.

## 8. Changes needing human review
- Under `rules/`: **none** (registry, facts and schemas unchanged).
- Under `eval/golden/`: **none** (`golden.template.yaml` and schemas unchanged; only the validator message in
  `packages/evals` changed).
- `data/manifest.yaml`: `ingest_pages` added to all 19 documents (ADR-021). `data/schema/manifest.schema.json`
  was regenerated.
- Must NOT be committed: nothing found. `data/raw/` and `data/processed/` are gitignored; no `.env*`, `*.sqlite`
  or files over 50 MB in the change set. The largest file is `docs/reports/INGESTION_SAMPLES.md` at 264 KB.

## 9. Next phase readiness
- [x] Inputs Phase 03 needs are present: `data/processed/chunks.jsonl` (107 chunks with `embed_text`, `numbers`,
  `section`, `scheme_ids`), deterministic ids, bge-m3 tokenizer cached.
- [ ] Blockers: DoD 4 decision (§7.2) and Tamil sign-off (§7.1). Neither blocks indexing work technically.

## 10. Git: run these yourself
```
git status
git add -A
git commit -m "feat(ingest): Tamil-aware extraction, OCR fallback, section chunking" -m "PyMuPDF layout + Tamil detectors/repair, TAU-Marutham OCR reconciled with the text layer, scoped ingest ranges, normalizer, bge-m3 chunker, reports (ADR-020, ADR-021)." -m "Phase 02 report: docs/reports/PHASE-02-REPORT.md"
git tag -a phase-02 -m "Phase 02 complete: Tamil-aware ingestion"
git push -u origin main --follow-tags
```
