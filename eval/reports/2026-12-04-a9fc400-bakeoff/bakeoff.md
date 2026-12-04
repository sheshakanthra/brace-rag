# Retrieval bake-off

Golden dev split: N = 0 verified answer item(s). Selection therefore uses the **registry probe** (a proxy: scheme names → cited pages; see `packages/evals/src/brace_evals/probe.py`), not Recall@5.

Per-form columns are hit@5 for queries written as the English name, the Tamil name
and the first Tanglish alias. Latency is the mean per query on this CPU (no GPU).

| Config | embed | sparse | reranker | variants | chunk | N | hit@1 | hit@5 | mrr@10 | ta hit@5 | en hit@5 | tanglish hit@5 | ms/query (embed / qdrant / rerank / total) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fused-dense-only | bge-m3 | off | none | on | 450 | 66 | 0.773 | 1.000 | 0.884 | 1.000 | 1.000 | 1.000 | 0 / 34 / 0 / 34 |
| fused-chunk-600 | bge-m3 | on | none | on | 600 | 66 | 0.848 | 1.000 | 0.910 | 1.000 | 1.000 | 1.000 | 0 / 68 / 0 / 68 |
| fused-chunk-300 | bge-m3 | on | none | on | 300 | 66 | 0.894 | 1.000 | 0.939 | 1.000 | 1.000 | 1.000 | 0 / 78 / 0 / 78 |
| fused | bge-m3 | on | none | on | 450 | 66 | 0.742 | 1.000 | 0.859 | 1.000 | 1.000 | 1.000 | 564 / 85 / 0 / 650 |
| fused-e5+bge-sparse | e5-large-instruct | on | none | on | 450 | 66 | 0.773 | 1.000 | 0.874 | 1.000 | 1.000 | 1.000 | 2584 / 77 / 0 / 2661 |
| rerank-bge@20 | bge-m3 | on | bge-reranker-v2-m3 @20 | on | 450 | 66 | 0.742 | 0.985 | 0.848 | 1.000 | 1.000 | 0.955 | 0 / 69 / 79437 / 79507 |
| fused-e5-dense | e5-large-instruct | off | none | on | 450 | 66 | 0.788 | 0.955 | 0.864 | 0.955 | 0.955 | 0.955 | 2784 / 42 / 0 / 2826 |
| fused-no-variants | bge-m3 | on | none | off | 450 | 66 | 0.652 | 0.818 | 0.734 | 1.000 | 1.000 | 0.455 | 0 / 40 / 0 / 40 |
