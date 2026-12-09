# Retrieval eval: dev split

| Provenance | Value |
|---|---|
| golden file | eval/golden/golden.yaml |
| git | HEAD 50e4e4f (working tree not checked) |
| corpus (manifest sha256) | 5102fb00deaf |
| chunks sha256 | b7c81b0910be |
| rules version | registry v1 |
| thresholds version | 3 |
| collection | chunks_bb9d0054_bge-m3 |
| embedding model | BAAI/bge-m3 |
| reranker | none |
| query variants | original only (no LLM; see `brace eval tanglish`) |
| LLM cache hit rate | n/a (no LLM calls in retrieval eval) |
| date | 2026-12-09 |

**N = 33** eligible item(s). Excluded: not_answer 18, other_split 77.

## Overall and slices

| Slice | N | stage | recall@1 | recall@3 | recall@5 | recall@10 | hit@5 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|---|---|---|
| overall | 33 | final | 0.485 | 0.788 | 0.848 | 0.879 | 0.879 | 0.675 | 0.684 |
| overall | 33 | fused (pre) | 0.485 | 0.788 | 0.803 | 0.894 | 0.818 | 0.672 | 0.689 |
| lang=en | 14 | final | 0.500 | 0.857 | 0.929 | 0.929 | 0.929 | 0.681 | 0.726 |
| lang=en | 14 | fused (pre) | 0.500 | 0.857 | 0.857 | 0.929 | 0.857 | 0.679 | 0.724 |
| lang=mixed | 5 | final | 0.600 | 0.800 | 0.800 | 1.000 | 0.800 | 0.733 | 0.643 |
| lang=mixed | 5 | fused (pre) | 0.600 | 0.800 | 0.800 | 1.000 | 0.800 | 0.733 | 0.643 |
| lang=ta | 14 | final | 0.429 | 0.714 | 0.786 | 0.786 | 0.857 | 0.649 | 0.657 |
| lang=ta | 14 | fused (pre) | 0.429 | 0.714 | 0.750 | 0.821 | 0.786 | 0.643 | 0.670 |
| category=application_process | 2 | final | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.807 |
| category=application_process | 2 | fused (pre) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.807 |
| category=benefit_amount | 3 | final | 0.333 | 1.000 | 1.000 | 1.000 | 1.000 | 0.611 | 0.629 |
| category=benefit_amount | 3 | fused (pre) | 0.333 | 1.000 | 1.000 | 1.000 | 1.000 | 0.611 | 0.629 |
| category=comparison | 2 | final | 0.250 | 0.750 | 0.750 | 0.750 | 1.000 | 0.750 | 0.693 |
| category=comparison | 2 | fused (pre) | 0.250 | 0.750 | 1.000 | 1.000 | 1.000 | 0.750 | 0.825 |
| category=documents | 1 | final | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| category=documents | 1 | fused (pre) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| category=eligibility_complete | 11 | final | 0.409 | 0.773 | 0.864 | 0.864 | 0.909 | 0.644 | 0.676 |
| category=eligibility_complete | 11 | fused (pre) | 0.409 | 0.773 | 0.773 | 0.864 | 0.818 | 0.636 | 0.669 |
| category=false_premise | 2 | final | 0.500 | 0.500 | 1.000 | 1.000 | 1.000 | 0.600 | 0.693 |
| category=false_premise | 2 | fused (pre) | 0.500 | 0.500 | 0.500 | 1.000 | 0.500 | 0.583 | 0.678 |
| category=scheme_info | 12 | final | 0.500 | 0.750 | 0.750 | 0.833 | 0.750 | 0.639 | 0.655 |
| category=scheme_info | 12 | fused (pre) | 0.500 | 0.750 | 0.750 | 0.833 | 0.750 | 0.639 | 0.655 |
| cross_lingual=cross-lingual | 3 | final | 0.000 | 0.333 | 0.667 | 0.667 | 0.667 | 0.194 | 0.310 |
| cross_lingual=cross-lingual | 3 | fused (pre) | 0.000 | 0.333 | 0.333 | 0.667 | 0.333 | 0.167 | 0.285 |
| cross_lingual=same-language | 30 | final | 0.533 | 0.833 | 0.867 | 0.900 | 0.900 | 0.723 | 0.721 |
| cross_lingual=same-language | 30 | fused (pre) | 0.533 | 0.833 | 0.850 | 0.917 | 0.867 | 0.722 | 0.729 |

## 10 worst items (final recall@5, then MRR)

- **q006** (ta, scheme_info) recall@5=0.000 mrr=0.000 conf=0.653
  - gold: tn-pn-2026-27-revenue-ta p32
  - top-5: #1 tn-pn-2026-27-revenue-ta p29, #2 tn-pn-2026-27-revenue-en p28, #3 tn-pn-2026-27-revenue-en p32
- **q010** (ta, scheme_info) recall@5=0.000 mrr=0.000 conf=0.620
  - gold: tn-pn-2026-27-revenue-ta p29
  - top-5: #1 tn-pn-2026-27-revenue-ta p27, #2 tn-pn-2026-27-revenue-en p24, #3 tn-pn-2026-27-revenue-en p31, #4 tn-pn-2026-27-revenue-en p22
- **q057** (en, eligibility_complete, cross-lingual) recall@5=0.000 mrr=0.000 conf=0.557
  - gold: tn-pn-2026-27-revenue-ta p29
  - top-5: #1 tn-pn-2026-27-revenue-ta p27, #2 tn-pn-2026-27-revenue-en p31, #3 tn-pn-2026-27-revenue-en p24, #4 tn-pn-2026-27-revenue-en p22
- **q042** (mixed, scheme_info) recall@5=0.000 mrr=0.167 conf=0.475
  - gold: tn-pn-2026-27-fisheries-ta p27
  - top-5: #1 tn-pn-2026-27-fisheries-en p24, #2 tn-pn-2026-27-fisheries-en p25, #3 tn-pn-2026-27-fisheries-ta p27, #4 tn-pn-2026-27-swwe-en p26, #5 tn-pn-2026-27-wdap-en p61
- **q090** (ta, comparison) recall@5=0.500 mrr=0.500 conf=0.560
  - gold: tn-pn-2026-27-revenue-ta p31, tn-pn-2026-27-revenue-ta p28
  - top-5: #1 tn-pn-2026-27-revenue-ta p25, #2 tn-pn-2026-27-revenue-ta p31, #3 tn-pn-2026-27-revenue-ta p29, #4 tn-pn-2026-27-wdap-ta p74, #5 tn-pn-2026-27-wdap-ta p71
- **q056** (ta, eligibility_complete) recall@5=0.500 mrr=1.000 conf=0.640
  - gold: tn-pn-2026-27-revenue-ta p28, tn-pn-2026-27-revenue-ta p29
  - top-5: #1 tn-pn-2026-27-revenue-ta p27, #2 tn-pn-2026-27-revenue-en p24, #3 tn-pn-2026-27-revenue-en p31, #4 tn-pn-2026-27-revenue-en p22
- **q115** (en, false_premise) recall@5=1.000 mrr=0.200 conf=0.680
  - gold: tn-pn-2026-27-agri-en p78
  - top-5: #1 pmkisan-revised-operational-guidelines-en p1, #2 tn-pn-2026-27-agri-ta p103, #3 pmkisan-revised-operational-guidelines-en p2, #4 pmkisan-revised-operational-guidelines-en p4, #5 tn-pn-2026-27-agri-en p77
- **q065** (ta, eligibility_complete, cross-lingual) recall@5=1.000 mrr=0.250 conf=0.551
  - gold: tn-pn-2026-27-swwe-en p22
  - top-5: #1 tn-pn-2026-27-swwe-ta p71, #2 tn-pn-2026-27-swwe-ta p27, #3 tn-pn-2026-27-swwe-ta p73, #4 tn-pn-2026-27-swwe-en p21, #5 tn-pn-2026-27-swwe-en p19
- **q032** (ta, benefit_amount, cross-lingual) recall@5=1.000 mrr=0.333 conf=0.746
  - gold: tn-pn-2026-27-hfw-en p335
  - top-5: #1 tn-pn-2026-27-hfw-ta p371, #2 tn-pn-2026-27-hfw-ta p370, #3 tn-pn-2026-27-hfw-en p335, #4 tn-pn-2026-27-hfw-ta p103, #5 tn-pn-2026-27-hfw-en p333
- **q055** (en, eligibility_complete) recall@5=1.000 mrr=0.333 conf=0.637
  - gold: tn-pn-2026-27-revenue-en p27
  - top-5: #1 tn-pn-2026-27-revenue-en p24, #2 tn-pn-2026-27-revenue-en p28, #3 tn-pn-2026-27-revenue-en p27, #4 tn-pn-2026-27-revenue-ta p27, #5 tn-pn-2026-27-revenue-ta p33
