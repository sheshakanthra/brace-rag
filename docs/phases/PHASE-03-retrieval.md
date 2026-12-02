# PHASE 03 · Hybrid bilingual retrieval + recall@k v0
**Goal:** bge-m3 dense + sparse hybrid search in Qdrant with multi-variant queries and reranking, a
portable index artifact, and the first recall@k numbers on hand-written questions.
**Effort:** L · **Depends on:** 02
**Read first:** `docs/05-RAG-PIPELINE.md` §6–7, `docs/06-EVALUATION.md` §4–5.1, `docs/03-TECH-STACK.md` §3

## Tasks
- [ ] **03.1 Embedder:** `BGEM3FlagModel` (dense + sparse; `lexical_weights` → int indices), batched;
  fp16 only on GPU. Cache document embeddings by `(chunk_id, model)` in `data/index/`. Mark model tests
  `slow`.
- [ ] **03.2 Qdrant store:**
  - Collection `chunks_<corpus_version>_<model>` with named `dense` (1024, cosine) + sparse `sparse`;
    payload indexes on `scheme_ids`, `section`, `lang`, `doc_id`, `doc_status`; alias `chunks`.
  - Dual mode: `QDRANT_URL` (server) or `QDRANT_PATH` (embedded). Test both.
  - Blue/green `nalam index alias --to <collection>`.
- [ ] **03.3 Artifact:** `uv run nalam index export` writes `data/index/{chunks.parquet,meta.json}`
  (float16 dense, sparse, payload). `uv run nalam index load` rebuilds from it. `make index` = build +
  export. Report the file sizes (must be < 50 MB per file, or 🛑 ask about Git LFS).
- [ ] **03.4 Retriever:**
  - Variants: original + `query_en` + `query_ta`, deduplicated. Until Phase 05, accept the variants via
    CLI flags; the LLM query-understanding step arrives in Phase 05.
  - One `query_points` call with dense + sparse prefetch per variant, fused by RRF (`05` §7).
  - Always filter `doc_status=active`; optional scheme filter with fallback.
  - Rerank with bge-reranker-v2-m3 (`normalize=True`), section boost, at most 3 chunks per doc, and a
    `confidence` value.
- [ ] **03.5 Scheme resolver:** alias index from `rules/registry.yaml` (TA/EN/Tanglish) with rapidfuzz and
  a confidence score, plus unit tests with spelling variants.
- [ ] **03.6 Search CLI:** `uv run nalam search "<q>" [--lang ta|en] [--en "<q_en>"] [--ta "<q_ta>"]
  [--k 6] [--explain]` pretty-prints rank, scores (dense/sparse/RRF/rerank), section, doc, page and a
  snippet.
- [ ] **03.7 Split config:** create `eval/golden/split_config.yaml` (`seed: 13`, `dev_ratio: 0.4`). It is
  **frozen from now on** (`06` §4).
- [ ] **03.8 Retrieval eval v0** (`packages/evals`):
  - Evidence ↔ chunk matching (`06` §5.1).
  - Recall@{1,3,5,10}, Hit@k, MRR@10 and nDCG@10, both pre- and post-rerank.
  - Slices: language, category and cross-lingual.
  - `uv run nalam eval retrieval --split dev|test` writes `eval/reports/<run>/retrieval.{json,md}`.
  - Create `eval/baselines/retrieval.json` from the current **test** split numbers. This baseline is a CI
    regression floor, not a tuning target.
- [ ] **03.9 Bake-off (time-box ½ session, dev split only):**
  - embedding {bge-m3 (baseline), multilingual-e5-large-instruct, Qwen3-Embedding-0.6B};
  - sparse on/off; reranker {bge-reranker-v2-m3, gte-multilingual-reranker-base, none};
  - query variants on/off; chunk target {300, 450, 600}.

  Pick the best by Recall@5 on dev, with latency as the tie-breaker. **Check licenses: no NC.** Append
  ADR-013 with the results table.
- [ ] **03.10 Latency:** benchmark 50 queries on CPU: p50/p95 for embed, Qdrant, rerank and total.
- [ ] **03.11 CI job** `eval-retrieval.yml` (path-filtered; HF model cache), gated on the baseline per
  `06` §9.

## 🧑 Human
Keep writing. **Have ≥ 40 verified golden items by the end of this phase.** Spot-check
`nalam search --explain` on a few of your own questions.

## Definition of Done
| # | Check | Command / evidence |
|---|---|---|
| 1 | Index from scratch | `make index` (build + export) → artifact sizes listed |
| 2 | Artifact round-trip | `uv run nalam index load` into embedded mode, then the same top-5 for 5 queries |
| 3 | Sensible results | `uv run nalam search` for 6 queries (2 Tamil, 2 Tanglish, 2 English) pasted |
| 4 | Recall v0 | `uv run nalam eval retrieval --split dev` (and test) → table with N per slice |
| 5 | Bake-off | results table + ADR-013 in `docs/DECISIONS.md` |
| 6 | Latency | p50/p95 per stage reported |
| 7 | Green | `make check` |

## Report and git
Suggested commit: `feat(retrieval): bge-m3 hybrid search on Qdrant with RRF, rerank and recall@k harness`.
Print the git block, then **STOP**.
