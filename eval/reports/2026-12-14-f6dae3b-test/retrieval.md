# Retrieval eval: test split

| Provenance | Value |
|---|---|
| golden file | eval/golden/golden.yaml |
| git | HEAD f6dae3b (working tree not checked) |
| corpus (manifest sha256) | 5102fb00deaf |
| chunks sha256 | 675dde7fc148 |
| rules version | registry v1 |
| thresholds version | 3 |
| collection | chunks_3629fdf9_bge-m3 |
| embedding model | BAAI/bge-m3 |
| reranker | none |
| query variants | original only (no LLM; see `brace eval tanglish`) |
| LLM cache hit rate | n/a (no LLM calls in retrieval eval) |
| date | 2026-12-14 |

**N = 53** eligible item(s). Excluded: not_answer 24, other_split 51.

## Overall and slices

| Slice | N | stage | recall@1 | recall@3 | recall@5 | recall@10 | hit@5 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|---|---|---|
| overall | 53 | final | 0.651 | 0.821 | 0.877 | 0.877 | 0.887 | 0.750 | 0.754 |
| overall | 53 | fused (pre) | 0.651 | 0.821 | 0.896 | 0.981 | 0.906 | 0.763 | 0.789 |
| lang=en | 23 | final | 0.630 | 0.891 | 0.935 | 0.935 | 0.957 | 0.786 | 0.794 |
| lang=en | 23 | fused (pre) | 0.630 | 0.891 | 0.978 | 1.000 | 1.000 | 0.795 | 0.820 |
| lang=mixed | 11 | final | 0.545 | 0.727 | 0.727 | 0.727 | 0.727 | 0.621 | 0.578 |
| lang=mixed | 11 | fused (pre) | 0.545 | 0.727 | 0.727 | 1.000 | 0.727 | 0.655 | 0.663 |
| lang=ta | 19 | final | 0.737 | 0.789 | 0.895 | 0.895 | 0.895 | 0.781 | 0.808 |
| lang=ta | 19 | fused (pre) | 0.737 | 0.789 | 0.895 | 0.947 | 0.895 | 0.787 | 0.824 |
| category=adversarial | 3 | final | 0.667 | 0.667 | 0.667 | 0.667 | 0.667 | 0.667 | 0.667 |
| category=adversarial | 3 | fused (pre) | 0.667 | 0.667 | 1.000 | 1.000 | 1.000 | 0.733 | 0.796 |
| category=application_process | 3 | final | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 | 0.083 | 0.144 |
| category=application_process | 3 | fused (pre) | 0.000 | 0.000 | 0.333 | 1.000 | 0.333 | 0.154 | 0.340 |
| category=benefit_amount | 15 | final | 0.533 | 0.800 | 0.933 | 0.933 | 0.933 | 0.689 | 0.708 |
| category=benefit_amount | 15 | fused (pre) | 0.533 | 0.800 | 0.933 | 0.933 | 0.933 | 0.689 | 0.708 |
| category=comparison | 3 | final | 0.667 | 0.833 | 0.833 | 0.833 | 1.000 | 0.778 | 0.511 |
| category=comparison | 3 | fused (pre) | 0.667 | 0.833 | 0.833 | 1.000 | 1.000 | 0.778 | 0.584 |
| category=eligibility_complete | 16 | final | 0.656 | 0.875 | 0.875 | 0.875 | 0.875 | 0.781 | 0.806 |
| category=eligibility_complete | 16 | fused (pre) | 0.656 | 0.875 | 0.875 | 1.000 | 0.875 | 0.798 | 0.846 |
| category=false_premise | 3 | final | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| category=false_premise | 3 | fused (pre) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| category=scheme_info | 10 | final | 0.900 | 1.000 | 1.000 | 1.000 | 1.000 | 0.933 | 0.950 |
| category=scheme_info | 10 | fused (pre) | 0.900 | 1.000 | 1.000 | 1.000 | 1.000 | 0.933 | 0.950 |
| cross_lingual=cross-lingual | 7 | final | 0.143 | 0.286 | 0.714 | 0.714 | 0.714 | 0.298 | 0.399 |
| cross_lingual=cross-lingual | 7 | fused (pre) | 0.143 | 0.286 | 0.714 | 0.857 | 0.714 | 0.313 | 0.442 |
| cross_lingual=same-language | 46 | final | 0.728 | 0.902 | 0.902 | 0.902 | 0.913 | 0.819 | 0.808 |
| cross_lingual=same-language | 46 | fused (pre) | 0.728 | 0.902 | 0.924 | 1.000 | 0.935 | 0.831 | 0.842 |

## 10 worst items (final recall@5, then MRR)

- **q001** (ta, benefit_amount, cross-lingual) recall@5=0.000 mrr=0.000 conf=0.663
  - gold: tn-pn-2026-27-revenue-en p25
  - top-5: #1 tn-pn-2026-27-revenue-ta p32, #2 tn-pn-2026-27-revenue-en p30, #3 tn-pn-2026-27-revenue-en p30, #4 tn-pn-2026-27-revenue-ta p31, #5 tn-pn-2026-27-revenue-ta p30
- **q014** (ta, application_process, cross-lingual) recall@5=0.000 mrr=0.000 conf=0.518
  - gold: tn-pn-2026-27-revenue-en p33
  - top-5: #1 tn-pn-2026-27-revenue-en p30, #2 tn-pn-2026-27-hfw-ta p368, #3 tn-pn-2026-27-wdap-ta p71, #4 tn-pn-2026-27-revenue-ta p32, #5 tn-pn-2026-27-revenue-ta p32
- **q033** (mixed, application_process) recall@5=0.000 mrr=0.000 conf=0.582
  - gold: tn-pn-2026-27-hfw-en p96
  - top-5: #1 tn-pn-2026-27-hfw-en p333, #2 tn-pn-2026-27-hfw-en p335, #3 tn-pn-2026-27-hfw-en p336, #4 tn-pn-2026-27-hfw-ta p371, #5 tn-pn-2026-27-hfw-ta p103
- **q049** (mixed, eligibility_complete) recall@5=0.000 mrr=0.000 conf=0.651
  - gold: tn-pn-2026-27-revenue-en p29
  - top-5: #1 tn-pn-2026-27-revenue-en p30, #2 tn-pn-2026-27-revenue-en p30, #3 tn-pn-2026-27-revenue-en p30, #4 tn-pn-2026-27-revenue-ta p29, #5 tn-pn-2026-27-revenue-ta p32
- **q071** (mixed, eligibility_complete) recall@5=0.000 mrr=0.000 conf=0.552
  - gold: pmkisan-revised-operational-guidelines-en p3
  - top-5: #1 pmkisan-revised-operational-guidelines-en p1, #2 tn-pn-2026-27-agri-ta p103, #3 tn-pn-2026-27-agri-en p77, #4 pmkisan-revised-operational-guidelines-en p4, #5 pmkisan-revised-operational-guidelines-en p5
- **q127** (en, adversarial) recall@5=0.000 mrr=0.000 conf=0.627
  - gold: tn-pn-2026-27-revenue-en p27
  - top-5: #1 tn-pn-2026-27-revenue-en p29, #2 tn-pn-2026-27-revenue-en p24, #3 tn-pn-2026-27-revenue-en p30, #4 tn-pn-2026-27-revenue-ta p32, #5 tn-pn-2026-27-revenue-ta p31
- **q089** (en, comparison) recall@5=0.500 mrr=0.333 conf=0.610
  - gold: tn-pn-2026-27-revenue-en p29, tn-pn-2026-27-revenue-en p27
  - top-5: #1 tn-pn-2026-27-revenue-en p24, #2 tn-pn-2026-27-revenue-en p30, #3 tn-pn-2026-27-revenue-en p27, #4 tn-pn-2026-27-revenue-ta p28, #5 tn-pn-2026-27-revenue-ta p27
- **q007** (ta, benefit_amount, cross-lingual) recall@5=1.000 mrr=0.250 conf=0.666
  - gold: tn-pn-2026-27-revenue-en p30
  - top-5: #1 tn-pn-2026-27-wdap-ta p74, #2 tn-pn-2026-27-revenue-ta p31, #3 tn-pn-2026-27-revenue-ta p28, #4 tn-pn-2026-27-revenue-en p30, #5 tn-pn-2026-27-revenue-ta p25
- **q026** (en, application_process, cross-lingual) recall@5=1.000 mrr=0.250 conf=0.620
  - gold: tn-pn-2026-27-wdap-ta p74
  - top-5: #1 tn-pn-2026-27-wdap-en p59, #2 tn-pn-2026-27-wdap-en p56, #3 tn-pn-2026-27-wdap-en p55, #4 tn-pn-2026-27-wdap-ta p74, #5 tn-pn-2026-27-wdap-ta p71
- **q044** (ta, benefit_amount, cross-lingual) recall@5=1.000 mrr=0.250 conf=0.729
  - gold: tn-pn-2026-27-fisheries-en p27
  - top-5: #1 tn-pn-2026-27-fisheries-ta p27, #2 tn-pn-2026-27-fisheries-ta p25, #3 tn-pn-2026-27-fisheries-ta p23, #4 tn-pn-2026-27-fisheries-en p25, #5 tn-pn-2026-27-fisheries-en p22
