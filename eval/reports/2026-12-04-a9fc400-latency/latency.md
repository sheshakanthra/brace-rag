# Retrieval latency: 50 probe queries, 3 warm-up, CPU only

| Stage | p50 ms | p95 ms | mean ms |
|---|---|---|---|
| embed | 475 | 730 | 504 |
| qdrant | 48 | 104 | 56 |
| rerank | 106431 | 116270 | 107237 |
| total | 106898 | 116939 | 107797 |
