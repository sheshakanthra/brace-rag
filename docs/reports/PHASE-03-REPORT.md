# Phase 03 Report: Retrieval (bge-m3 hybrid search on Qdrant, rerank, recall@k harness)

| Field | Value |
|---|---|
| Status | ⚠️ Partial (see Blockers): every DoD command ran; recall@k has N = 0 verified items, the reranker is far over the CPU latency budget, and the Phase 02 Tamil review is still open |
| Date | 2026-12-04 |
| Commit base | `a9fc400` + uncommitted Phase 03 work |
| Corpus / rules / thresholds version | manifest `5102fb00deaf`, chunks `b7c81b0910be`, collection `chunks_bb9d0054_bge-m3` / registry v1 / thresholds v1 |

## 1. Summary
- **Search.** `brace search` runs bge-m3 dense + sparse hybrid search on Qdrant: one `query_points` call
  per query, fused with RRF, with a doc-status filter, a scheme filter with fallback, bge-reranker-v2-m3,
  a section boost, at most 3 chunks per document, and a confidence score.
- **Index artifact.** The index exports to a 0.53 MB float16 artifact. Loading it back gives the same top-5
  on 5/5 queries.
- **Eval tooling.** The recall@k harness, the bake-off, the latency benchmark and the CI gate exist.
- **Before indexing.** Tamil OCR digit misreads are fixed from the PDF text layer (30 numbers on 22 pages)
  and cross-checked against the English edition.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| Embedder (03.1) | `brace_rag/index/embed.py` | `BGEM3Embedder` (dense 1024 + sparse lexical weights), `DenseSTEmbedder` (bake-off), `FakeEmbedder`. Cache keyed by (chunk_id, sha(embed_text), model) in `data/index/cache/` (gitignored). `local_model_path` downloads PyTorch weights only (skips the 2.2 GB ONNX copy). Query LRU of 2,048 entries. |
| Qdrant store (03.2) | `brace_rag/index/qdrant_store.py`, `index/build.py` | Collection `chunks_<corpus_version>_<model>`, named `dense` + `sparse` vectors, keyword payload indexes (scheme_ids, section, lang, doc_id, doc_status). Alias `chunks`, blue/green via `brace index alias --to`. URL (server) or PATH (embedded) mode. A rebuild with the same layout upserts in place, so the alias survives. |
| Artifact (03.3) | `brace_rag/index/artifact.py` | `data/index/chunks.parquet` (float16 dense, int32/float32 sparse, payload JSON, zstd) + `meta.json` (sha256-checked on load). |
| Retriever (03.4) | `brace_rag/retrieve/hybrid.py`, `retrieve/rerank.py` | Details in §1 Summary. Reranking runs on the original query text, the section boost applies only to the final score, and `--explain` shows every score and per-stage timings. |
| Scheme resolver (03.5) | `brace_rag/answer/resolve.py` | rapidfuzz on registry names + aliases. Tamil/Latin normalization and Tanglish spelling folding (zh→l, th→t, ee→i …). No fuzzy matching for aliases under 8 characters. Word-coverage score for partial names. |
| CLI (03.6) | `brace_cli/search_cmd.py`, `index_cmd.py`, `eval_cmd.py`, `runtime.py` | `brace search --lang/--en/--ta/--k/--explain/--section/--rerank`; `brace index build/export/load/alias/status`; `brace eval retrieval/bakeoff/latency`. Makefile targets `index`, `search Q=`, `eval-retrieval`; `setup` pre-downloads both models. |
| Split (03.7) | `eval/golden/split_config.yaml` | seed 13, dev_ratio 0.4, frozen. Split is a per-item id hash: dev 51 / test 77 of the 128 items. |
| Retrieval eval (03.8) | `brace_evals/retrieval.py` | Recall@{1,3,5,10}, Hit@k, MRR@10, nDCG@10, pre/post rerank, slices (lang, category, cross-lingual), N per cell, 10 worst items, provenance. `eval/baselines/retrieval.json` comes from test. Only verified items count (ADR-022). |
| Bake-off (03.9) | `brace_evals/bakeoff.py`, `brace_evals/probe.py` | Registry probe as the labelled proxy (dev has N = 0). Results in §4. |
| Latency (03.10) | `brace eval latency` | 50 probe queries, p50/p95 per stage. |
| CI (03.11) | `.github/workflows/eval-retrieval.yml` | Path-filtered. Caches the HF model directory, loads the committed artifact, runs `--split test --ci` (fails on > 0.03 drop of Recall@5 / Hit@5). |
| **Tamil digits** (owner request) | `ingest/reconcile.py`, `ingest/repair.py`, `ingest/crosscheck.py`, `ingest/report.py` | Order-preserving alignment of OCR and text-layer numbers per line/cell; plausible misreads take the layer's digits; `PageRecord.number_corrections`; EN-edition cross-check in `INGESTION_SUMMARY.md` (ADR-023). `EXTRACTOR_VERSION` 5. |
| Number parser fix | `ingest/normalize.py` | `₹2,761.80 lakh` was parsed as `₹2761` + `80 lakh`. Comma-grouped numbers now keep their decimals. This matters for the Phase 05 numeric-grounding guard. |
| Coverage gaps (Phase 02 answer) | `rules/registry.yaml`, `data/manifest.yaml` | swwe-ta p71 (§1.4.8 ↔ EN p56) and hfw-ta p103 (§3.9.2.2 ↔ EN p96) located by OCR. Scope ranges added: **swwe-ta 68–74** and **hfw-ta 100–106**. |
| Template fix (Phase 02 answer) | `eval/golden/golden.template.yaml` | ex002 evidence is now PM-KISAN p6 §6.1 (inside scope 1–6). |
| Section classifier (Phase 02 answer) | `data/labels/sections.holdout.yaml` | Embedding classifier tried on a fresh held-out sample: 0.600 < 0.66. **Not adopted**; the lexicon classifier stays (§4). |

## 3. Definition of Done: evidence
| DoD item | Command | Result |
|---|---|---|
| 1 Index from scratch | `make index` (= `brace index build` + `brace index export`) | ✅ `built chunks_bb9d0054_bge-m3: 116 chunks (116 embedded, 0 from cache) in 280.4s` · `alias chunks -> chunks_bb9d0054_bge-m3` · `data/index/chunks.parquet 0.53 MB`, `meta.json 0.00 MB` (limit 50 MB, so no LFS question) |
| 2 Artifact round-trip | `brace index load --qdrant-path <scratch>` → `loaded chunks_bb9d0054_bge-m3: 116 points (BAAI/bge-m3, sparse=True)`; then `load_artifact` into a fresh embedded store and the same 5 queries (EN, TA, Tanglish) against both stores with the full retriever | ✅ `SAME TOP-5: 5 / 5` |
| 3 Sensible results | `brace search "<q>" --explain --k 5` for 2 TA, 2 Tanglish, 2 EN (excerpt below) | ✅ ran, all `exit=0`. EN/TA: correct #1 with confidence 0.95–0.99. Tanglish: low confidence (0.13 / 0.06), so these would abstain. See §6. |
| 4 Recall v0 | `make eval-retrieval SPLIT=dev`; `brace eval retrieval --split test --write-baseline --ci` | ⚠️ commands pass and write tables with N per slice, but **N = 0**: `dev: N=0 (excluded: {'other_split': 77, 'unverified': 51})`, `test: N=0 (excluded: {'other_split': 51, 'unverified': 77})`. Every metric is n/a until golden items are verified (ADR-022). Baseline written with N = 0, so the gate is inactive. |
| 5 Bake-off | `brace eval bakeoff --only …` → `eval/reports/2026-12-04-a9fc400-bakeoff/bakeoff.md` | ✅ table + **ADR-024** (not ADR-013, which is taken). Proxy: registry probe, N = 66 queries. |
| 6 Latency | `brace eval latency --n 50` → `eval/reports/2026-12-04-a9fc400-latency/latency.md` | ✅ measured (table in §4). ❌ against the budget: total p95 **116.9 s** because of the reranker. |
| 7 Green | `make check` | ✅ ruff `All checks passed!`, format `103 files already formatted`, pyright `0 errors`, pytest `374 passed, 1 skipped, 7 deselected` (coverage 91%), eslint, prettier, tsc, `i18n:check OK: 10 keys, ta/en in parity`, vitest `4 passed` |
| Owner: Tamil digits | `pytest test_ingest_reconcile.py` (7 per-example cases + 6 rule tests) and `pytest -m slow test_ingest_digits_real.py` (the 7 examples re-extracted from the real PDFs) | ✅ `21 passed` and `7 passed in 22.80s` |
| Owner: section classifier | held-out 50 labelled blind; embedding nearest-centroid fitted on the old 38 labels (variant chosen by LOO 0.684) | ✅ ran: lexicon **31/50 = 0.620**, embedding **30/50 = 0.600**, majority class 0.500. The embedding classifier does not beat 0.66, so it is **not adopted**. |

**DoD 3 excerpt** (`--explain`; the scheme filter comes from the resolver):

| Query | Scheme filter | Confidence | #1 result (rerank) | Verdict |
|---|---|---|---|---|
| TA `புதுமைப் பெண் திட்டத்தில் மாதம் எவ்வளவு உதவித்தொகை?` | pudhumai-penn | 0.961 | swwe-ta p24–27 [benefits] (0.961) | correct (§1.1.5 Pudhumai Penn) |
| TA `முதியோர் ஓய்வூதியம் பெற என்ன தகுதி வேண்டும்?` | ignoaps | 0.978 | revenue-ta p29–31 [eligibility] (0.978); #2 revenue-ta p31–32 eligibility table (0.965) | correct |
| Tanglish `magalir urimai thogai yaarukku kidaikkum` | magalir-urimai-thittam | 0.130 | spi-en p50–53 "Way Forward" (0.130); the right chunk, spi-en p53–55 "Eligible women …", is #2 (0.042) | wrong #1, would abstain |
| Tanglish `pudhumai penn scheme la evvalavu panam kidaikkum` | pudhumai-penn | 0.064 | swwe-en p55–57 (0.064). The right chunk, swwe-en p21–23 (contains "financial assistance of Rs.1,000"), was **fused #1** but reranked to #2 (0.026) | wrong #1, would abstain; reranker demoted the right chunk |
| EN `What is the lean season allowance for marine fishermen?` | none | 0.989 | fisheries-en p24–26 §6.1.1 (0.989) | correct |
| EN `Who is excluded from PM-KISAN benefits?` | pm-kisan | 0.951 | pmkisan p2–3 exclusions (0.951) | correct |

With the English variant `--en "How much money does the Pudhumai Penn scheme give?"` (Phase 05 will produce
this), the fused ranking again had the right chunk at #1 (rrf 1.667), and the reranker again demoted it
(0.026). Reranking took 29–87 s per query.

## 4. Quality
- Tests: **374 passed, 1 skipped** (Qdrant server-mode test; needs `BRACE_TEST_QDRANT_URL`), 7 `slow`
  deselected and run separately (7/7 passed). Coverage 91% overall; modules not listed in the coverage
  table are at 100% (`skip_covered`), including the engine.
- Lint / types: ruff ✅, ruff format ✅, pyright ✅ (0 errors), eslint ✅, prettier ✅, tsc ✅, i18n parity ✅.
- **Retrieval (golden set):** N = 0 on both splits (dev 51 and test 77 items, all unverified). No Recall@k
  numbers exist yet. Previous report: none (first retrieval phase).
- **Bake-off (registry probe, N = 66: 22 en / 22 ta / 22 tanglish):**

  | Config | hit@1 | hit@5 | MRR@10 | tanglish hit@5 | ms/query |
  |---|---|---|---|---|---|
  | bge-m3 dense+sparse, 450, variants, no rerank (**chosen first stage**) | 0.742 | 1.000 | 0.859 | 1.000 | 650 (first config, incl. cold query encodes) |
  | bge-m3 dense only | 0.773 | 1.000 | 0.884 | 1.000 | 34 |
  | no query variants | 0.652 | 0.818 | 0.734 | **0.455** | 40 |
  | chunk 300 | 0.894 | 1.000 | **0.939** | 1.000 | 78 |
  | chunk 600 | 0.848 | 1.000 | 0.910 | 1.000 | 68 |
  | e5-large-instruct + bge-m3 sparse | 0.773 | 1.000 | 0.874 | 1.000 | 2,661 |
  | e5-large-instruct dense only | 0.788 | 0.955 | 0.864 | 0.955 | 2,826 |
  | + bge-reranker-v2-m3 (20 candidates) | 0.742 | 0.985 | 0.848 | 0.955 | **79,507** |
  | Qwen3-Embedding-0.6B | — | — | — | — | stopped (> 60 min to embed 116 chunks; ~3.4 s per query) |

- **Latency** (`brace eval latency --n 50`, 3 warm-up, CPU only; 12th-gen Intel mobile, 16 logical CPUs,
  torch 2.15 CPU with 12 threads; 30-candidate rerank pool per `config/thresholds.yaml`):

  | Stage | p50 ms | p95 ms | mean ms |
  |---|---|---|---|
  | embed (bge-m3 query) | 475 | 730 | 504 |
  | qdrant (one RRF query, embedded) | 48 | 104 | 56 |
  | rerank (bge-reranker-v2-m3, 30 pairs) | 106,431 | 116,270 | 107,237 |
  | **total** | **106,898** | **116,939** | **107,797** |

  Without the reranker, retrieval is under 1 s p95 on this laptop. The production target is 2 OCPU arm64,
  so expect several times slower: still a few seconds for embed + Qdrant, but minutes for the reranker.

- **Tamil numbers** (owner request):
  - **30 numbers changed on 22 of 99 Tamil pages.** Before and after hold the same token count (823);
    every change is an OCR value replaced by the text layer's value.
  - English cross-check: 489 of 582 Tamil numbers are confirmed on the matched English page (± 1). 21 are
    unconfirmed and 72 sit on pages with no English match.
  - All 21 unconfirmed numbers are OCR noise: stray single digits, `/7-` for `/-`, `04016` for the
    CMCHIS acronym, and chart junk on hfw-ta p372 (its text layer reads ₹1,158.47).
  - Corrections per document:

    | Document | Corrected |
    |---|---|
    | fisheries | 8 |
    | bcmbc | 5 |
    | swwe | 5 |
    | agri | 3 |
    | wdap | 3 |
    | revenue | 2 |
    | rd | 2 |
    | hfw | 1 |
    | spi | 1 |

  - Each of your examples, now corrected:
    - swwe p25: ₹4,000 → **₹1,000**. The same page also had 140,000 → 10,000 and §1.4.5 → §1.1.5.
    - wdap p77: ₹4,000 → **₹1,000**.
    - bcmbc p14: ₹4.00 → **₹1.00** lakh (plus 43.41 → 13.41).
    - fisheries p27: 4500 → **1,500** (plus 449.77 → 149.77 and 5.1,500 → 1,500).
    - rd p295: 42,000 → **12,000** and 20 → **1.20** lakh.
    - hfw p24: 4,329 → **1,329** crore.
  - Same pattern on other pages:
    - wdap p76/p78: 1,0007 → 1,000.
    - fisheries p28: 4500 → 1,500.
    - spi p69: 4000 → 1,000.
    - Section numbers on agri, bcmbc, revenue and swwe pages: 14.4 → 1.1.4 and similar.

## 5. Decisions & deviations
- **ADR-022:** the golden set is AI-drafted, human-verified. Metrics count verified items only.
  The owner asked for this ADR. N = 0 until verification starts.
- **ADR-023:** Tamil OCR numbers take the text layer's digits, and the English edition cross-checks them.
  The owner asked for the fix after finding 1→4 misreads.
- **ADR-024:** bake-off results and the retrieval configuration. It also records the CPU reranker cost.
  See the ADR for the table.
- Deviation: the bake-off selects on the **registry probe**, not dev Recall@5. Dev has N = 0 verified
  items (ADR-022). Every first-stage dimension is compared on the fused ranking, and the reranker is
  measured once, because CPU reranking takes ~2.8 s per pair.
- Deviation: the phase file says "Append ADR-013". ADR-013 is taken, so the bake-off ADR is **ADR-024**.
- Not tested: `gte-multilingual-reranker-base` needs `trust_remote_code=True`, which runs model-repo
  Python. It is skipped as a supply-chain risk; ADR-024 explains.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|
| **Reranker cost on CPU**: bge-reranker-v2-m3 at ~2.8 s/pair; p95 116.9 s at 30 candidates. On the probe it adds nothing (MRR 0.848 vs 0.859) and in DoD 3 it demoted the right Pudhumai Penn chunk. | PRD NFR-2 (`/v1/ask` p95 < 6 s on 2 vCPU) is impossible with it at query time. | 🛑 Human decision, options in ADR-024 / §7.1. Phase 05/08. |
| Golden set has 0 verified items | Recall@k = n/a; the bake-off used a proxy; the CI gate is inactive | Human verification (§7.2). Then re-run `brace eval bakeoff` and `brace eval retrieval --split test --write-baseline`. |
| The probe saturates at hit@5 (1.000 for 6 of 8 configs) | Weak model selection; only MRR separates configs | Replace with dev Recall@5 once verified items exist |
| Mixed-section chunks (e.g. swwe-en p21–23 joins §1.1.4 Protective Homes and §1.1.5 Pudhumai Penn) | Snippets look wrong, the reranker demotes them, citations are broader than needed | Confirm the 300-token target on dev, or split at every numbered heading (Phase 05 or 06) |
| Tanglish without variants: hit@5 0.455 on the probe; both Tanglish DoD queries had low confidence | Tanglish users get abstentions until Phase 05 produces `query_en`/`query_ta` | Phase 05 query understanding. The resolver already finds the scheme (filter applied in both cases). |
| No confidence without the reranker (`confidence = None`) | If option (a) is chosen, abstention needs another signal | Phase 05/06: calibrated dense-similarity or fused-score confidence on dev |
| Section classifier: lexicon 0.620 on fresh held-out data (0.66 on its dev sample); the embedding classifier is 0.600 | `section` is a soft signal (boost, display), so wrong tags slightly weaken section filters. Verdicts are unaffected. | Accepted for v1 (your Phase 02 answer). Revisit with more labelled data. |
| 21 unconfirmed Tamil numbers, 72 Tamil numbers on pages without an English match | All inspected ones are OCR noise. A misread with no layer counterpart (an image-only figure) is only flagged, not fixed. | Human spot-check (`INGESTION_SUMMARY.md`); Phase 05 numeric guard |
| Qdrant server mode not tested in this session (Docker was not running) | Embedded mode is tested; the URL code path only by a skipped test | §7.4 |
| `gte-multilingual-reranker-base` untested (`trust_remote_code`) | One planned bake-off candidate missing | Your call (ADR-024 option b) |
| e5 and Qwen3 query encoding is 2.6–3.4 s on CPU | Disqualifying for the CPU budget, regardless of quality | None needed (bge-m3 kept) |
| Bugs found and fixed this phase | (1) the embedding cache key collided for composite model ids, which invalidated the first e5/Qwen3+sparse results; (2) `extract_numbers` lost decimals of comma-grouped numbers; (3) the eval counted other-split items as "unverified"; (4) the e5 crash at > 512 tokens. All have regression tests. | Done |

## 7. 🧑 Human actions needed
1. **🛑 Decide the reranker** (ADR-024).
   - **(a)** No cross-encoder at query time; calibrate a dense-similarity confidence for abstention in
     Phase 06. *Recommended for v1.*
   - **(b)** Approve `gte-multilingual-reranker-base` with `trust_remote_code` pinned to a revision you
     reviewed. I then benchmark it (5–10 candidates, int8).
   - **(c)** Keep bge-reranker-v2-m3 and accept that NFR-2 cannot be met.

   Until you decide, nothing changes: `config/thresholds.yaml` keeps the documented baseline.
2. **Verify golden items** in `eval/golden/golden.yaml`. The phase target is ≥ 40 verified items, and 0 are
   verified now.
   - For each item: open the cited PDF page, check the quote, behaviour and verdicts, then set
     `verified: true`.
   - Then run `uv run brace golden validate` and `uv run brace eval retrieval --split dev`.
   - When dev has ≥ 40, rebuild the baseline:
     `uv run brace eval retrieval --split test --write-baseline`.
   - Note: the draft header still says Pudhumai Penn items use English evidence because of the ₹4,000
     misread. That page now reads ₹1,000 (ADR-023), so Tamil evidence is usable again.
3. **Tamil review (Phase 02 DoD 8, still open):** read `docs/reports/INGESTION_SAMPLES.md` (regenerated
   this phase) and answer "samples OK" or list doc + page + problem.
4. **Optional server-mode check:**
   - Start Docker Desktop, then run `make up`.
   - Then `BRACE_TEST_QDRANT_URL=http://127.0.0.1:6333 uv run pytest packages/rag/tests/test_index.py -k server`.
5. **Spot-check the two registry additions** (§8) against the PDFs: swwe-ta p71 and hfw-ta p103.
6. Optional: look at the 21 unconfirmed Tamil numbers in `docs/reports/INGESTION_SUMMARY.md`
   ("Tamil numbers" section) and at my blind labels in `data/labels/sections.holdout.yaml`.

## 8. Changes needing human review
- Under `rules/`:
  - `rules/registry.yaml`: two `status_evidence` page additions. pudhumai-penn and tamil-pudhalvan get
    `tn-pn-2026-27-swwe-ta` p71; maternity-benefit-mrmbs gets `tn-pn-2026-27-hfw-ta` p103.
    Both were located by OCR as the TA counterparts of EN p56 / p96. Please check them against the PDFs.
- Under `eval/golden/` (tooling only; Claude never edits `golden.yaml`):
  - `golden.template.yaml`: ex002 evidence moved to PM-KISAN p6 §6.1, with a new quote and key points.
  - `split_config.yaml` (new): seed 13, dev_ratio 0.4. Frozen from now on.
  - `golden.yaml` itself is unchanged in this phase.
- Data the human should look at: `docs/reports/INGESTION_SUMMARY.md` ("Tamil numbers" section, 21
  unconfirmed numbers) and `data/labels/sections.holdout.yaml` (my blind labels, a dev artifact).
- Must NOT be committed (all already gitignored): `var/qdrant/`, `data/index/cache/`, `data/raw/`,
  `data/processed/`. `data/index/chunks.parquet` is 0.53 MB and **is** meant to be committed (rag rules:
  < 50 MB per file). No `.env*`, model weights or `*.sqlite` files are in the change set.
- Line endings: files I edited from Python on Windows have CRLF in the working tree. Git converts them to LF
  on `git add`, so commits are unaffected.

## 9. Next phase readiness
- [x] Inputs Phase 04 needs: the registry, facts and engine plan are unaffected by retrieval. The index and
  `brace search` are available for rule authoring.
- [ ] Blockers: no technical blocker for Phase 04. Still open: Tamil review (Phase 02 DoD 8), golden
  verification (recall@k N = 0), and the reranker latency decision (ADR-024, needed before Phase 05/08).

## 10. Git: run these yourself
No file must be left out: nothing over 50 MB (the largest new file is `data/index/chunks.parquet`, 0.53 MB),
no `.env*`, no weights, no `*.sqlite`, and nothing from `data/raw/` or `data/processed/` (gitignored).
`var/qdrant/` and `data/index/cache/` are gitignored. Review `rules/registry.yaml` and the two
`eval/golden/` files listed in §8 before committing.

```
git status
git add -A
git commit -m "feat(retrieval): bge-m3 hybrid search, rerank and recall@k harness" -m "Qdrant dense+sparse RRF retriever, index artifact, scheme resolver, brace search/index/eval CLI, bake-off (ADR-024), CI gate; Tamil OCR digits fixed from the text layer (ADR-023); golden set AI-drafted, human-verified (ADR-022)." -m "Phase 03 report: docs/reports/PHASE-03-REPORT.md"
git tag -a phase-03 -m "Phase 03 complete: retrieval"
git push -u origin main --follow-tags
```
