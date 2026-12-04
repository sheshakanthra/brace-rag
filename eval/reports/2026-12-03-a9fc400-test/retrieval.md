# Retrieval eval: test split

| Provenance | Value |
|---|---|
| golden file | eval/golden/golden.yaml |
| git | HEAD a9fc400 (working tree not checked) |
| corpus (manifest sha256) | 5102fb00deaf |
| chunks sha256 | b7c81b0910be |
| rules version | registry v1 |
| thresholds version | 1 |
| collection | chunks_bb9d0054_bge-m3 |
| embedding model | BAAI/bge-m3 |
| reranker | BAAI/bge-reranker-v2-m3 |
| query variants | original only (LLM query_en/query_ta arrive in Phase 05) |
| LLM cache hit rate | n/a (no LLM calls in retrieval eval) |
| date | 2026-12-03 |

**N = 0** eligible item(s). Excluded: other_split 51, unverified 77.

No verified answer items in this split, so every metric is **n/a**.
Metrics count only `verified: true`, non-example items with
`expected_behavior: answer` (docs/06 §5.1).

## Overall and slices

| Slice | N | stage | recall@1 | recall@3 | recall@5 | recall@10 | hit@5 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|---|---|---|
| overall | 0 | post-rerank | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| overall | 0 | fused (pre) | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

## 10 worst items (post-rerank recall@5, then MRR)

none
