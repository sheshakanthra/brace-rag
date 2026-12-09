# Eval report: dev split (2026-12-09-50e4e4f-dev)

Dev split: tuning and error analysis only, never the official numbers.

## Ship gate (docs/06 §8)

| Metric | Target | Result | Pass | Required |
|---|---|---|---|---|
| Recall@5 | ≥ 0.85 | 0.850 (N=30) | ✅ | ✅ |
| Faithfulness (macro) | ≥ 0.90 | 1.000 (N=22) | ✅ | ✅ |
| Fully faithful rate | ≥ 0.80 | 1.000 (N=22) | ✅ | ✅ |
| Abstention accuracy (3-class) | ≥ 0.85 | 0.833 (N=48) | ❌ | ✅ |
| Harmful-answer rate | ≤ 0.05 | 0.000 (N=18) | ✅ | ✅ |
| Verdict accuracy (wizard mode) | = 1.00 | 1.000 (N=8) | ✅ | ✅ |
| Verdict leaks (judge, every answer) | = 0 | 2 of 22 | ❌ | ✅ |
| Judge κ vs human | ≥ 0.60 | not measured | - | ✅ |
| Tamil - English recall@5 gap | ≤ 0.10 | 0.131 | ❌ | ✅ |
| Contradiction rate | ≤ 0.02 | 0.000 (36 claims) | ✅ | recommended |
| Excluded from every row above | - | 3 golden errata (q047, q055, q056); 0 SERVICE_DEGRADED (none); of 51 items | - | - |

**Verdict: - incomplete** (required rows; N = 48 scored items, below the N ≥ 60 the gate asks for).

## What was counted

- Items in the split (verified, not examples): 51.
- Scored (headline): 48.
- **Golden errata** (eval/golden/errata.yaml, scored separately below): 3 (q047, q055, q056).
- **SERVICE_DEGRADED** after one re-run (invalid, not counted): 0 (none).

## Golden errata (excluded from every headline number)

Items the human's audit found wrong (`eval/golden/errata.yaml`); `golden.yaml` is unchanged. Chat mode is the full pipeline with no facts tapped; wizard mode is the item's profile straight into the engine.

| item | golden says | corrected expectation | chat mode (actual) | wizard mode (engine) | judges | matches corrected |
|---|---|---|---|---|---|---|
| q047 | answer, ignoaps ELIGIBLE | abstain RULE_UNCLEAR | abstain RULE_UNCLEAR (ignoaps UNKNOWN) | ignoaps UNKNOWN (RULE_UNCLEAR) | - | ✅ |
| q055 | answer, tn-destitute-widow-pension ELIGIBLE | abstain RULE_UNCLEAR | clarify MISSING_FACTS (ignwps UNKNOWN, tn-destitute-widow-pension UNKNOWN) | tn-destitute-widow-pension UNKNOWN (RULE_UNCLEAR) | - | ❌ |
| q056 | answer, cm-uzhavar-pathukappu-oap ELIGIBLE | abstain RULE_UNCLEAR | clarify MISSING_FACTS (cm-uzhavar-pathukappu-oap UNKNOWN) | cm-uzhavar-pathukappu-oap UNKNOWN (RULE_UNCLEAR) | - | ❌ |

## Who answered (every item, golden errata included)

| model | answers shown | share of answers | questions understood |
|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 21 | 95% | 49 |
| groq:openai/gpt-oss-120b | 1 | 5% | 0 |
| groq:openai/gpt-oss-20b | 0 | 0% | 2 |

| item | lang | category | expected | got | understood by | answered by |
|---|---|---|---|---|---|---|
| q003 | mixed | application_process | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q005 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q006 | ta | scheme_info | answer | abstain UNGROUNDED_ANSWER | gemini:gemini-3.5-flash-lite | - |
| q008 | mixed | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q010 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q013 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q016 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q019 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q021 | mixed | scheme_info | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q022 | en | scheme_info | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q024 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q028 | en | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q029 | ta | application_process | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q032 | ta | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q038 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q039 | en | documents | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q042 | mixed | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q045 | en | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q047 | ta | eligibility_complete | answer | abstain RULE_UNCLEAR | gemini:gemini-3.5-flash-lite | - |
| q051 | ta | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q052 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q053 | mixed | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q055 | en | eligibility_complete | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q056 | ta | eligibility_complete | answer | clarify MISSING_FACTS | groq:openai/gpt-oss-20b | - |
| q057 | en | eligibility_complete | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q062 | en | eligibility_complete | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q064 | en | eligibility_complete | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q065 | ta | eligibility_complete | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q069 | ta | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q075 | en | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q076 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q078 | mixed | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q085 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q086 | en | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q087 | mixed | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q088 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q090 | ta | comparison | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q093 | ta | comparison | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q095 | ta | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q096 | mixed | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q098 | ta | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q099 | mixed | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q100 | ta | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q103 | mixed | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q104 | en | out_of_scope | abstain | abstain OUT_OF_SCOPE | gemini:gemini-3.5-flash-lite | - |
| q107 | en | out_of_scope | abstain | abstain OUT_OF_SCOPE | gemini:gemini-3.5-flash-lite | - |
| q108 | mixed | out_of_scope | abstain | abstain OUT_OF_SCOPE | gemini:gemini-3.5-flash-lite | - |
| q110 | en | out_of_scope | abstain | abstain OUT_OF_SCOPE | gemini:gemini-3.5-flash-lite | - |
| q111 | ta | out_of_scope | abstain | abstain OUT_OF_SCOPE | gemini:gemini-3.5-flash-lite | - |
| q115 | en | false_premise | answer | answer  | gemini:gemini-3.5-flash-lite | groq:openai/gpt-oss-120b |
| q116 | en | false_premise | answer | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |

## Abstention (§5.3)

3-class accuracy 0.833, binary 0.833, harmful-answer rate 0.000 (N=18), over-abstention 0.267 (N=30), reason-code agreement 1.000 (N=18).

| expected ↓ / actual → | answer | clarify | abstain |
|---|---|---|---|
| answer | 22 | 6 | 2 |
| clarify | 0 | 7 | 0 |
| abstain | 0 | 0 | 11 |

| language | N | accuracy |
|---|---|---|
| en | 18 | 0.722 |
| mixed | 11 | 0.909 |
| ta | 19 | 0.895 |

| category | N | accuracy |
|---|---|---|
| application_process | 2 | 1.000 |
| benefit_amount | 3 | 1.000 |
| comparison | 2 | 1.000 |
| documents | 1 | 1.000 |
| eligibility_complete | 8 | 0.500 |
| eligibility_incomplete | 7 | 1.000 |
| false_premise | 2 | 0.500 |
| out_of_corpus | 6 | 1.000 |
| out_of_scope | 5 | 1.000 |
| scheme_info | 12 | 0.750 |

| cross-lingual | N | accuracy |
|---|---|---|
| cross-lingual | 6 | 0.667 |
| same-language | 42 | 0.857 |

## Faithfulness (§5.2)

Answers 22, judged 22, unchecked 0; claims 36. Macro 1.000, micro 1.000, fully faithful 1.000, contradiction rate 0.000.

| lang | N judged | macro | fully faithful |
|---|---|---|---|
| ta | 10 | 1.000 | 1.000 |
| en | 8 | 1.000 | 1.000 |
| mixed | 4 | 1.000 | 1.000 |

Every contradicted claim:

- none

Judges: groq:openai/gpt-oss-120b, groq:qwen/qwen3.8-27b, ollama:qwen2.5:3b-instruct (never the generator's model family).

## Verdict leaks (§5.4)

- q019: CONDITION: There is no family income limit for availing benefits under the Pudhumai Penn scheme [1].
- q028: ELIGIBLE: Educated Differently Abled Persons who have completed the 12th Standard can receive a monthly unemployment relief assistance of ₹750/- [1].

## Eligibility (§5.4)

Wizard mode (profile → engine): 1.000 (N=8 item x scheme pairs).


Chat mode fact extraction (auto-accepted facts vs profile): precision 1.000 (12/12), recall 0.353 (12/34).

| fact | expected | predicted | correct |
|---|---|---|---|
| age_years | 4 | 4 | 4 |
| annual_family_income_inr | 2 | 1 | 1 |
| disability_percent | 3 | 3 | 3 |
| employment_status | 1 | 1 | 1 |
| family_owns_cultivable_land_in_records | 1 | 0 | 0 |
| gender | 6 | 0 | 0 |
| is_bpl_household | 1 | 1 | 1 |
| is_landless_agricultural_labourer | 1 | 0 | 0 |
| is_pregnant | 1 | 1 | 1 |
| living_children_count | 1 | 0 | 0 |
| marital_status | 1 | 1 | 1 |
| resident_of_tamil_nadu | 6 | 0 | 0 |
| student_level | 4 | 0 | 0 |
| studied_class_6_to_12_govt_tamil_medium | 2 | 0 | 0 |

## Retrieval (§5.1, question only, no LLM)

N=30. Post: recall@5 0.850, hit@5 0.867, mrr@10 0.665, ndcg@10 0.682. Pre (fused) recall@5 0.800.

| slice | value | N | recall@5 | hit@5 | mrr@10 |
|---|---|---|---|---|---|
| lang | en | 13 | 0.923 | 0.923 | 0.708 |
| lang | mixed | 5 | 0.800 | 0.800 | 0.733 |
| lang | ta | 12 | 0.792 | 0.833 | 0.590 |
| category | application_process | 2 | 1.000 | 1.000 | 1.000 |
| category | benefit_amount | 3 | 1.000 | 1.000 | 0.611 |
| category | comparison | 2 | 0.750 | 1.000 | 0.750 |
| category | documents | 1 | 1.000 | 1.000 | 1.000 |
| category | eligibility_complete | 8 | 0.875 | 0.875 | 0.594 |
| category | false_premise | 2 | 1.000 | 1.000 | 0.600 |
| category | scheme_info | 12 | 0.750 | 0.750 | 0.639 |
| cross_lingual | cross-lingual | 3 | 0.667 | 0.667 | 0.194 |
| cross_lingual | same-language | 27 | 0.870 | 0.889 | 0.717 |

## Secondary (§5.5)

Citation precision 0.741 (27 cited chunks on answered items with gold evidence).

| stage | p50 ms | p95 ms |
|---|---|---|
| engine | 0 | 16 |
| gate | 0 | 110 |
| generate | 0 | 16 |
| guards | 0 | 31 |
| retrieve | 1125 | 1735 |
| total | 1141 | 1750 |
| understand | 0 | 16 |

Latency is measured under the **patient eval policy** (retries with backoff, 20 s timeouts) and cached replies, so it is not the live API's latency.

| provider:model | ok | cached | error | invalid | tokens in | tokens out |
|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 0 | 78 | 0 | 0 | 0 | 0 |
| groq:openai/gpt-oss-120b | 13 | 30 | 13 | 0 | 45369 | 1634 |
| groq:openai/gpt-oss-20b | 0 | 2 | 0 | 0 | 0 | 0 |
| groq:qwen/qwen3.8-27b | 2 | 1 | 6 | 0 | 8222 | 1672 |
| ollama:qwen2.5:3b-instruct | 1 | 0 | 1 | 0 | 718 | 7 |

LLM cache hit rate 0.874. **Cost: ₹0** (free tiers and local models only).

## Versions

- git: HEAD 50e4e4f (working tree not checked)
- corpus (manifest sha256): 5102fb00deaf
- chunks sha256: b7c81b0910be
- rules version: registry v1
- thresholds version: 3
- collection: chunks_bb9d0054_bge-m3
- embedding model: BAAI/bge-m3
- reranker: none
- query variants: original only (no LLM; see `brace eval tanglish`)
- LLM cache hit rate: 0.874
- date: 2026-12-09
- split: dev (seed 13, dev_ratio 0.4)
- thresholds: v3 (tau_retrieval 0.3, final_k 6)
- prompts: understand v1, answer v4, judge_faithfulness v1, judge_verdict_leak v1
- chains: understand gemini:gemini-3.5-flash-lite, generate gemini:gemini-3.5-flash-lite, judge groq:openai/gpt-oss-120b (first step of each)
- LLM policy: eval patience 60 s per question, retries with backoff, 20 s timeouts; the API fails over at once
- judge agreement: no human labels yet (eval/judge_audit/labels-<date>.csv)
- mode: chat (the simulated user taps nothing)
- cost: ₹0
