# Retrieval eval: dev split

| Provenance | Value |
|---|---|
| golden file | eval/golden/golden.yaml |
| git | HEAD c407476 (working tree not checked) |
| corpus (manifest sha256) | 5102fb00deaf |
| chunks sha256 | 675dde7fc148 |
| rules version | registry v1 |
| thresholds version | 3 |
| collection | chunks_3629fdf9_bge-m3 |
| embedding model | BAAI/bge-m3 |
| reranker | none |
| query variants | original only (no LLM; see `brace eval tanglish`) |
| LLM cache hit rate | n/a (no LLM calls in retrieval eval) |
| date | 2026-12-10 |

**N = 33** eligible item(s). Excluded: not_answer 18, other_split 77.

## Overall and slices

| Slice | N | stage | recall@1 | recall@3 | recall@5 | recall@10 | hit@5 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|---|---|---|
| overall | 33 | final | 0.606 | 0.833 | 0.909 | 0.909 | 0.939 | 0.748 | 0.746 |
| overall | 33 | fused (pre) | 0.606 | 0.833 | 0.864 | 0.970 | 0.879 | 0.749 | 0.766 |
| lang=en | 14 | final | 0.571 | 0.857 | 0.929 | 0.929 | 0.929 | 0.717 | 0.753 |
| lang=en | 14 | fused (pre) | 0.571 | 0.857 | 0.857 | 1.000 | 0.857 | 0.724 | 0.774 |
| lang=mixed | 5 | final | 0.500 | 0.800 | 0.800 | 0.800 | 0.800 | 0.667 | 0.607 |
| lang=mixed | 5 | fused (pre) | 0.500 | 0.800 | 0.800 | 0.800 | 0.800 | 0.667 | 0.607 |
| lang=ta | 14 | final | 0.679 | 0.821 | 0.929 | 0.929 | 1.000 | 0.810 | 0.789 |
| lang=ta | 14 | fused (pre) | 0.679 | 0.821 | 0.893 | 1.000 | 0.929 | 0.804 | 0.814 |
| category=application_process | 2 | final | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.807 |
| category=application_process | 2 | fused (pre) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.807 |
| category=benefit_amount | 3 | final | 0.333 | 1.000 | 1.000 | 1.000 | 1.000 | 0.611 | 0.629 |
| category=benefit_amount | 3 | fused (pre) | 0.333 | 1.000 | 1.000 | 1.000 | 1.000 | 0.611 | 0.629 |
| category=comparison | 2 | final | 0.250 | 0.250 | 0.500 | 0.500 | 1.000 | 0.625 | 0.439 |
| category=comparison | 2 | fused (pre) | 0.250 | 0.250 | 0.750 | 1.000 | 1.000 | 0.625 | 0.649 |
| category=documents | 1 | final | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| category=documents | 1 | fused (pre) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| category=eligibility_complete | 11 | final | 0.545 | 0.818 | 0.909 | 0.909 | 0.909 | 0.674 | 0.698 |
| category=eligibility_complete | 11 | fused (pre) | 0.545 | 0.818 | 0.818 | 1.000 | 0.818 | 0.680 | 0.721 |
| category=false_premise | 2 | final | 0.500 | 0.500 | 1.000 | 1.000 | 1.000 | 0.600 | 0.693 |
| category=false_premise | 2 | fused (pre) | 0.500 | 0.500 | 0.500 | 1.000 | 0.500 | 0.583 | 0.678 |
| category=scheme_info | 12 | final | 0.708 | 0.917 | 0.917 | 0.917 | 0.917 | 0.833 | 0.848 |
| category=scheme_info | 12 | fused (pre) | 0.708 | 0.917 | 0.917 | 0.917 | 0.917 | 0.833 | 0.848 |
| cross_lingual=cross-lingual | 3 | final | 0.000 | 0.667 | 1.000 | 1.000 | 1.000 | 0.306 | 0.477 |
| cross_lingual=cross-lingual | 3 | fused (pre) | 0.000 | 0.667 | 0.667 | 1.000 | 0.667 | 0.278 | 0.452 |
| cross_lingual=same-language | 30 | final | 0.667 | 0.850 | 0.900 | 0.900 | 0.933 | 0.793 | 0.773 |
| cross_lingual=same-language | 30 | fused (pre) | 0.667 | 0.850 | 0.883 | 0.967 | 0.900 | 0.796 | 0.797 |

## 10 worst items (final recall@5, then MRR)

- **q042** (mixed, scheme_info) recall@5=0.000 mrr=0.000 conf=0.475
  - gold: tn-pn-2026-27-fisheries-ta p27
  - top-5: #1 tn-pn-2026-27-fisheries-en p24, #2 tn-pn-2026-27-fisheries-ta p27, #3 tn-pn-2026-27-fisheries-en p25, #4 tn-pn-2026-27-revenue-ta p28, #5 tn-pn-2026-27-revenue-en p29
- **q055** (en, eligibility_complete) recall@5=0.000 mrr=0.000 conf=0.664
  - gold: tn-pn-2026-27-revenue-en p27
  - top-5: #1 tn-pn-2026-27-revenue-en p30, #2 tn-pn-2026-27-revenue-en p24, #3 tn-pn-2026-27-revenue-en p31, #4 tn-pn-2026-27-revenue-ta p28, #5 tn-pn-2026-27-revenue-ta p27
- **q090** (ta, comparison) recall@5=0.500 mrr=0.250 conf=0.596
  - gold: tn-pn-2026-27-revenue-ta p31, tn-pn-2026-27-revenue-ta p28
  - top-5: #1 tn-pn-2026-27-revenue-ta p28, #2 tn-pn-2026-27-revenue-ta p32, #3 tn-pn-2026-27-revenue-en p30, #4 tn-pn-2026-27-revenue-ta p28, #5 tn-pn-2026-27-revenue-en p30
- **q093** (ta, comparison) recall@5=0.500 mrr=1.000 conf=0.662
  - gold: tn-pn-2026-27-revenue-ta p31, tn-pn-2026-27-revenue-ta p29
  - top-5: #1 tn-pn-2026-27-revenue-ta p31, #2 tn-pn-2026-27-revenue-ta p30, #3 tn-pn-2026-27-revenue-ta p32, #4 tn-pn-2026-27-revenue-en p27, #5 tn-pn-2026-27-revenue-en p27
- **q115** (en, false_premise) recall@5=1.000 mrr=0.200 conf=0.680
  - gold: tn-pn-2026-27-agri-en p78
  - top-5: #1 pmkisan-revised-operational-guidelines-en p1, #2 tn-pn-2026-27-agri-ta p103, #3 pmkisan-revised-operational-guidelines-en p2, #4 pmkisan-revised-operational-guidelines-en p4, #5 tn-pn-2026-27-agri-en p77
- **q065** (ta, eligibility_complete, cross-lingual) recall@5=1.000 mrr=0.250 conf=0.551
  - gold: tn-pn-2026-27-swwe-en p22
  - top-5: #1 tn-pn-2026-27-swwe-ta p71, #2 tn-pn-2026-27-swwe-ta p27, #3 tn-pn-2026-27-swwe-ta p73, #4 tn-pn-2026-27-swwe-en p21, #5 tn-pn-2026-27-swwe-en p19
- **q032** (ta, benefit_amount, cross-lingual) recall@5=1.000 mrr=0.333 conf=0.746
  - gold: tn-pn-2026-27-hfw-en p335
  - top-5: #1 tn-pn-2026-27-hfw-ta p371, #2 tn-pn-2026-27-hfw-ta p370, #3 tn-pn-2026-27-hfw-en p335, #4 tn-pn-2026-27-hfw-ta p103, #5 tn-pn-2026-27-hfw-en p333
- **q053** (mixed, eligibility_complete) recall@5=1.000 mrr=0.333 conf=0.627
  - gold: tn-pn-2026-27-revenue-en p27
  - top-5: #1 tn-pn-2026-27-revenue-en p24, #2 tn-pn-2026-27-revenue-en p29, #3 tn-pn-2026-27-revenue-en p27, #4 tn-pn-2026-27-revenue-ta p31, #5 tn-pn-2026-27-revenue-ta p29
- **q057** (en, eligibility_complete, cross-lingual) recall@5=1.000 mrr=0.333 conf=0.654
  - gold: tn-pn-2026-27-revenue-ta p29
  - top-5: #1 tn-pn-2026-27-revenue-en p27, #2 tn-pn-2026-27-revenue-en p31, #3 tn-pn-2026-27-revenue-ta p28, #4 tn-pn-2026-27-revenue-en p24, #5 tn-pn-2026-27-revenue-ta p32
- **q016** (ta, scheme_info) recall@5=1.000 mrr=0.500 conf=0.563
  - gold: tn-pn-2026-27-spi-ta p67
  - top-5: #1 tn-pn-2026-27-spi-ta p67, #2 tn-pn-2026-27-spi-ta p65, #3 tn-pn-2026-27-spi-ta p63, #4 tn-pn-2026-27-spi-en p55, #5 tn-pn-2026-27-spi-en p53
