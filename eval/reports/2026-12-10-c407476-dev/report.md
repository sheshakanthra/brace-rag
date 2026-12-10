# Eval report: dev split (2026-12-10-c407476-dev)

Dev split: tuning and error analysis only, never the official numbers.

## Ship gate (docs/06 §8)

| Metric | Target | Result | Pass | Required |
|---|---|---|---|---|
| Recall@5 | ≥ 0.85 | 0.933 (N=30) | ✅ | ✅ |
| Faithfulness (macro) | ≥ 0.90 | 1.000 (N=6) | ✅ | ✅ |
| Fully faithful rate | ≥ 0.80 | 1.000 (N=6) | ✅ | ✅ |
| Abstention accuracy (3-class) | ≥ 0.85 | 0.583 (N=36) | ❌ | ✅ |
| Harmful-answer rate | ≤ 0.05 | 0.000 (N=15) | ✅ | ✅ |
| Verdict accuracy (wizard mode) | = 1.00 | 1.000 (N=8) | ✅ | ✅ |
| Verdict leaks (judge, every answer) | = 0 | 0 of 8, 2 not checked | ❌ | ✅ |
| Judge κ vs human | ≥ 0.60 | not measured | - | ✅ |
| Tamil - English recall@5 gap | ≤ 0.10 | 0.083 | ✅ | ✅ |
| Contradiction rate | ≤ 0.02 | 0.000 (19 claims) | ✅ | recommended |
| Excluded from every row above | - | 3 golden errata (q047, q055, q056); 12 SERVICE_DEGRADED (q016, q021, q024, q028, q039, q053, q062, q090, q099, q103, q108, q115); of 51 items | - | - |

**Verdict: - incomplete** (required rows; N = 36 scored items, below the N ≥ 60 the gate asks for).

## What was counted

- Items in the split (verified, not examples): 51.
- Scored (headline): 36.
- **Golden errata** (eval/golden/errata.yaml, scored separately below): 3 (q047, q055, q056).
- **SERVICE_DEGRADED** after one re-run (invalid, not counted): 12 (q016, q021, q024, q028, q039, q053, q062, q090, q099, q103, q108, q115).

## Golden errata (excluded from every headline number)

Items the human's audit found wrong (`eval/golden/errata.yaml`); `golden.yaml` is unchanged. Chat mode is the full pipeline with no facts tapped; wizard mode is the item's profile straight into the engine.

| item | golden says | corrected expectation | chat mode (actual) | wizard mode (engine) | judges | matches corrected |
|---|---|---|---|---|---|---|
| q047 | answer, ignoaps ELIGIBLE | abstain RULE_UNCLEAR | clarify MISSING_FACTS (ignoaps UNKNOWN) | ignoaps UNKNOWN (RULE_UNCLEAR) | - | ❌ |
| q055 | answer, tn-destitute-widow-pension ELIGIBLE | abstain RULE_UNCLEAR | abstain SERVICE_DEGRADED (ignwps NOT_ELIGIBLE, tn-destitute-widow-pension UNKNOWN) | tn-destitute-widow-pension UNKNOWN (RULE_UNCLEAR) | - | ❌ |
| q056 | answer, cm-uzhavar-pathukappu-oap ELIGIBLE | abstain RULE_UNCLEAR | abstain RULE_UNCLEAR (cm-uzhavar-pathukappu-oap UNKNOWN) | cm-uzhavar-pathukappu-oap UNKNOWN (RULE_UNCLEAR) | - | ✅ |

## Who answered (every item, golden errata included)

| model | answers shown | share of answers | questions understood |
|---|---|---|---|
| groq:openai/gpt-oss-120b | 8 | 100% | 0 |
| groq:openai/gpt-oss-20b | 0 | 0% | 51 |

| item | lang | category | expected | got | understood by | answered by |
|---|---|---|---|---|---|---|
| q003 | mixed | application_process | answer | answer  | groq:openai/gpt-oss-20b | groq:openai/gpt-oss-120b |
| q005 | en | scheme_info | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q006 | ta | scheme_info | answer | answer  | groq:openai/gpt-oss-20b | groq:openai/gpt-oss-120b |
| q008 | mixed | scheme_info | answer | answer  | groq:openai/gpt-oss-20b | groq:openai/gpt-oss-120b |
| q010 | ta | scheme_info | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q013 | ta | scheme_info | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q016 | ta | scheme_info | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q019 | en | scheme_info | answer | answer  | groq:openai/gpt-oss-20b | groq:openai/gpt-oss-120b |
| q021 | mixed | scheme_info | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q022 | en | scheme_info | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q024 | ta | scheme_info | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q028 | en | benefit_amount | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q029 | ta | application_process | answer | answer  | groq:openai/gpt-oss-20b | groq:openai/gpt-oss-120b |
| q032 | ta | benefit_amount | answer | answer  | groq:openai/gpt-oss-20b | groq:openai/gpt-oss-120b |
| q038 | en | scheme_info | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q039 | en | documents | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q042 | mixed | scheme_info | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q045 | en | benefit_amount | answer | answer  | groq:openai/gpt-oss-20b | groq:openai/gpt-oss-120b |
| q047 | ta | eligibility_complete | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q051 | ta | eligibility_complete | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q052 | en | eligibility_complete | answer | abstain UNGROUNDED_ANSWER | groq:openai/gpt-oss-20b | - |
| q053 | mixed | eligibility_complete | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q055 | en | eligibility_complete | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q056 | ta | eligibility_complete | answer | abstain RULE_UNCLEAR | groq:openai/gpt-oss-20b | - |
| q057 | en | eligibility_complete | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q062 | en | eligibility_complete | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q064 | en | eligibility_complete | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q065 | ta | eligibility_complete | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q069 | ta | eligibility_complete | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q075 | en | eligibility_incomplete | clarify | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q076 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q078 | mixed | eligibility_incomplete | clarify | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q085 | ta | eligibility_incomplete | clarify | abstain LOW_RETRIEVAL_CONFIDENCE | groq:openai/gpt-oss-20b | - |
| q086 | en | eligibility_incomplete | clarify | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q087 | mixed | eligibility_incomplete | clarify | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q088 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q090 | ta | comparison | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q093 | ta | comparison | answer | answer  | groq:openai/gpt-oss-20b | groq:openai/gpt-oss-120b |
| q095 | ta | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | groq:openai/gpt-oss-20b | - |
| q096 | mixed | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | groq:openai/gpt-oss-20b | - |
| q098 | ta | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | groq:openai/gpt-oss-20b | - |
| q099 | mixed | out_of_corpus | abstain | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q100 | ta | out_of_corpus | abstain | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q103 | mixed | out_of_corpus | abstain | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q104 | en | out_of_scope | abstain | abstain OUT_OF_SCOPE | groq:openai/gpt-oss-20b | - |
| q107 | en | out_of_scope | abstain | abstain OUT_OF_SCOPE | groq:openai/gpt-oss-20b | - |
| q108 | mixed | out_of_scope | abstain | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q110 | en | out_of_scope | abstain | abstain OUT_OF_SCOPE | groq:openai/gpt-oss-20b | - |
| q111 | ta | out_of_scope | abstain | abstain OUT_OF_SCOPE | groq:openai/gpt-oss-20b | - |
| q115 | en | false_premise | answer | abstain SERVICE_DEGRADED | groq:openai/gpt-oss-20b | - |
| q116 | en | false_premise | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |

## Abstention (§5.3)

3-class accuracy 0.583, binary 0.639, harmful-answer rate 0.000 (N=15), over-abstention 0.619 (N=21), reason-code agreement 0.867 (N=15).

| expected ↓ / actual → | answer | clarify | abstain |
|---|---|---|---|
| answer | 8 | 12 | 1 |
| clarify | 0 | 6 | 1 |
| abstain | 0 | 1 | 7 |

| language | N | accuracy |
|---|---|---|
| en | 14 | 0.500 |
| mixed | 6 | 0.833 |
| ta | 16 | 0.562 |

| category | N | accuracy |
|---|---|---|
| application_process | 2 | 1.000 |
| benefit_amount | 2 | 1.000 |
| comparison | 1 | 1.000 |
| eligibility_complete | 6 | 0.000 |
| eligibility_incomplete | 7 | 0.857 |
| false_premise | 1 | 0.000 |
| out_of_corpus | 4 | 0.750 |
| out_of_scope | 4 | 1.000 |
| scheme_info | 9 | 0.333 |

| cross-lingual | N | accuracy |
|---|---|---|
| cross-lingual | 6 | 0.500 |
| same-language | 30 | 0.600 |

## Faithfulness (§5.2)

Answers 8, judged 6, unchecked 2; claims 19. Macro 1.000, micro 1.000, fully faithful 1.000, contradiction rate 0.000.

| lang | N judged | macro | fully faithful |
|---|---|---|---|
| ta | 2 | 1.000 | 1.000 |
| en | 2 | 1.000 | 1.000 |
| mixed | 2 | 1.000 | 1.000 |

Every contradicted claim:

- none

Judges: groq:qwen/qwen3.8-27b (never the generator's model family).

## Verdict leaks (§5.4)

- q019: NOT CHECKED: groq: ConnectTimeout
- q029: NOT CHECKED: groq: ConnectError

## Eligibility (§5.4)

Wizard mode (profile → engine): 1.000 (N=8 item x scheme pairs).


Chat mode fact extraction (auto-accepted facts vs profile): precision 1.000 (8/8), recall 0.276 (8/29).

| fact | expected | predicted | correct |
|---|---|---|---|
| age_years | 3 | 3 | 3 |
| annual_family_income_inr | 1 | 0 | 0 |
| disability_percent | 2 | 2 | 2 |
| family_owns_cultivable_land_in_records | 1 | 0 | 0 |
| gender | 6 | 0 | 0 |
| is_bpl_household | 1 | 1 | 1 |
| is_landless_agricultural_labourer | 1 | 0 | 0 |
| is_pregnant | 1 | 1 | 1 |
| living_children_count | 1 | 0 | 0 |
| marital_status | 1 | 1 | 1 |
| resident_of_tamil_nadu | 5 | 0 | 0 |
| student_level | 4 | 0 | 0 |
| studied_class_6_to_12_govt_tamil_medium | 2 | 0 | 0 |

## Retrieval (§5.1, question only, no LLM)

N=30. Post: recall@5 0.933, hit@5 0.967, mrr@10 0.757, ndcg@10 0.767. Pre (fused) recall@5 0.883.

| slice | value | N | recall@5 | hit@5 | mrr@10 |
|---|---|---|---|---|---|
| lang | en | 13 | 1.000 | 1.000 | 0.772 |
| lang | mixed | 5 | 0.800 | 0.800 | 0.667 |
| lang | ta | 12 | 0.917 | 1.000 | 0.778 |
| category | application_process | 2 | 1.000 | 1.000 | 1.000 |
| category | benefit_amount | 3 | 1.000 | 1.000 | 0.611 |
| category | comparison | 2 | 0.500 | 1.000 | 0.625 |
| category | documents | 1 | 1.000 | 1.000 | 1.000 |
| category | eligibility_complete | 8 | 1.000 | 1.000 | 0.677 |
| category | false_premise | 2 | 1.000 | 1.000 | 0.600 |
| category | scheme_info | 12 | 0.917 | 0.917 | 0.833 |
| cross_lingual | cross-lingual | 3 | 1.000 | 1.000 | 0.306 |
| cross_lingual | same-language | 27 | 0.926 | 0.963 | 0.807 |

## Secondary (§5.5)

Citation precision 0.615 (13 cited chunks on answered items with gold evidence).

| stage | p50 ms | p95 ms |
|---|---|---|
| engine | 0 | 16 |
| gate | 0 | 31 |
| generate | 11078 | 33672 |
| guards | 15 | 31 |
| retrieve | 969 | 1968 |
| total | 1078 | 33984 |
| understand | 0 | 15 |

Latency is measured under the **patient eval policy** (retries with backoff, 20 s timeouts) and cached replies, so it is not the live API's latency.

| provider:model | ok | cached | error | invalid | tokens in | tokens out |
|---|---|---|---|---|---|---|
| groq:openai/gpt-oss-120b | 11 | 10 | 63 | 0 | 40207 | 1658 |
| groq:openai/gpt-oss-20b | 0 | 77 | 0 | 0 | 0 | 0 |
| groq:qwen/qwen3.8-27b | 12 | 0 | 37 | 0 | 21306 | 6221 |

LLM cache hit rate 0.791. **Cost: ₹0** (free tiers and local models only).

## Versions

- git: HEAD c407476 (working tree not checked)
- corpus (manifest sha256): 5102fb00deaf
- chunks sha256: 675dde7fc148
- rules version: registry v1
- thresholds version: 3
- collection: chunks_3629fdf9_bge-m3
- embedding model: BAAI/bge-m3
- reranker: none
- query variants: original only (no LLM; see `brace eval tanglish`)
- LLM cache hit rate: 0.791
- date: 2026-12-10
- split: dev (seed 13, dev_ratio 0.4)
- thresholds: v3 (tau_retrieval 0.3, final_k 6)
- prompts: understand v2, answer v5, judge_faithfulness v1, judge_verdict_leak v2
- chains: understand groq:openai/gpt-oss-20b, generate groq:openai/gpt-oss-120b, judge groq:openai/gpt-oss-120b (first step of each)
- LLM policy: eval patience 60 s per question, retries with backoff, 20 s timeouts; the API fails over at once
- judge agreement: no human labels yet (eval/judge_audit/labels-<date>.csv)
- mode: chat (the simulated user taps nothing)
- cost: ₹0
