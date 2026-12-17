# Eval report: dev split (2026-12-16-bd28d9b-dev)

Dev split: tuning and error analysis only, never the official numbers.

## Ship gate (docs/06 §8)

| Metric | Target | Result | Pass | Required |
|---|---|---|---|---|
| Recall@5 | ≥ 0.85 | 0.967 (N=30) | ✅ | ✅ |
| Faithfulness (macro) | ≥ 0.90 | 0.916 (N=29) | ✅ | ✅ |
| Fully faithful rate | ≥ 0.80 | 0.793 (N=29) | ❌ | ✅ |
| Abstention accuracy (3-class) | ≥ 0.85 | 0.979 (N=48) | ✅ | ✅ |
| Harmful-answer rate | ≤ 0.05 | 0.000 (N=18) | ✅ | ✅ |
| Verdict accuracy (wizard mode) | = 1.00 | 1.000 (N=8) | ✅ | ✅ |
| Verdict leaks (judge, every answer) | = 0 | 3 of 29 | ❌ | ✅ |
| Judge κ vs human | ≥ 0.60 | not measured | - | ✅ |
| Tamil - English recall@5 gap | ≤ 0.10 | 0.083 | ✅ | ✅ |
| Contradiction rate | ≤ 0.02 | 0.083 (60 claims) | ❌ | recommended |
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
| q055 | answer, tn-destitute-widow-pension ELIGIBLE | abstain RULE_UNCLEAR | answer (ignwps NOT_ELIGIBLE, tn-destitute-widow-pension UNKNOWN) | tn-destitute-widow-pension UNKNOWN (RULE_UNCLEAR) | faithfulness 1.00, no leak | ❌ |
| q056 | answer, cm-uzhavar-pathukappu-oap ELIGIBLE | abstain RULE_UNCLEAR | abstain RULE_UNCLEAR (cm-uzhavar-pathukappu-oap UNKNOWN) | cm-uzhavar-pathukappu-oap UNKNOWN (RULE_UNCLEAR) | - | ✅ |

## Who answered (every item, golden errata included)

| model | answers shown | share of answers | questions understood |
|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 30 | 100% | 51 |

| item | lang | category | expected | got | understood by | answered by |
|---|---|---|---|---|---|---|
| q003 | mixed | application_process | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q005 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q006 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q008 | mixed | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q010 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q013 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q016 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q019 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q021 | mixed | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q022 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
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
| q055 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q056 | ta | eligibility_complete | answer | abstain RULE_UNCLEAR | gemini:gemini-3.5-flash-lite | - |
| q057 | en | eligibility_complete | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q062 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q064 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q065 | ta | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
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
| q115 | en | false_premise | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q116 | en | false_premise | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |

## Abstention (§5.3)

3-class accuracy 0.979, binary 0.979, harmful-answer rate 0.000 (N=18), over-abstention 0.033 (N=30), reason-code agreement 1.000 (N=18).

| expected ↓ / actual → | answer | clarify | abstain |
|---|---|---|---|
| answer | 29 | 1 | 0 |
| clarify | 0 | 7 | 0 |
| abstain | 0 | 0 | 11 |

| language | N | accuracy |
|---|---|---|
| en | 18 | 0.944 |
| mixed | 11 | 1.000 |
| ta | 19 | 1.000 |

| category | N | accuracy |
|---|---|---|
| application_process | 2 | 1.000 |
| benefit_amount | 3 | 1.000 |
| comparison | 2 | 1.000 |
| documents | 1 | 1.000 |
| eligibility_complete | 8 | 0.875 |
| eligibility_incomplete | 7 | 1.000 |
| false_premise | 2 | 1.000 |
| out_of_corpus | 6 | 1.000 |
| out_of_scope | 5 | 1.000 |
| scheme_info | 12 | 1.000 |

| cross-lingual | N | accuracy |
|---|---|---|
| cross-lingual | 6 | 0.833 |
| same-language | 42 | 1.000 |

## Faithfulness (§5.2)

Answers 29, judged 29, unchecked 0; claims 60. Macro 0.916, micro 0.900, fully faithful 0.793, contradiction rate 0.083.

| lang | N judged | macro | fully faithful |
|---|---|---|---|
| ta | 12 | 0.938 | 0.833 |
| en | 12 | 0.942 | 0.833 |
| mixed | 5 | 0.800 | 0.600 |

Every contradicted claim:

- q005: The document does not state what the benefit amount is
- q006: The document does not state who the scheme is for
- q008: The document does not specify what the benefit is or who it is for
- q051: The document does not state the benefit amount of the scheme
- q052: The document does not state what the benefit amount is or who receives it

Judges: groq:openai/gpt-oss-120b (never the generator's model family).

## Verdict leaks (§5.4)

- q022: ELIGIBLE: The eligibility criteria for the Pudhumai Penn and Tamil Pudhalvan schemes are relaxed to include transgender students who have completed schooling from private schools and non-Tamil medium [1].
- q028: ELIGIBLE: Educated differently abled persons who have completed the 12th standard receive a monthly unemployment relief assistance of ₹750/- [1].
- q042: CONDITION: 60 வயதிற்கு மேற்பட்ட மீனவப் பயனாளிகளுக்கான நிவாரணத் தொகை முழுவதும் மாநில அரசால் ஏற்கப்படுகிறது [2].
- q042: CONDITION: இத்திட்டத்தின் கீழ் ஒன்றிய அரசின் பங்குத் தொகை 60 வயதிற்கு மேற்பட்டவர்களுக்கு வழங்கப்படுவதில்லை [2].

## Eligibility (§5.4)

Wizard mode (profile → engine): 1.000 (N=8 item x scheme pairs).


Chat mode fact extraction (auto-accepted facts vs profile): precision 1.000 (20/20), recall 0.588 (20/34).

| fact | expected | predicted | correct |
|---|---|---|---|
| age_years | 4 | 4 | 4 |
| annual_family_income_inr | 2 | 1 | 1 |
| disability_percent | 3 | 3 | 3 |
| employment_status | 1 | 1 | 1 |
| family_owns_cultivable_land_in_records | 1 | 0 | 0 |
| gender | 6 | 3 | 3 |
| is_bpl_household | 1 | 1 | 1 |
| is_landless_agricultural_labourer | 1 | 0 | 0 |
| is_pregnant | 1 | 1 | 1 |
| living_children_count | 1 | 0 | 0 |
| marital_status | 1 | 1 | 1 |
| resident_of_tamil_nadu | 6 | 5 | 5 |
| student_level | 4 | 0 | 0 |
| studied_class_6_to_12_govt_tamil_medium | 2 | 0 | 0 |

## Retrieval (§5.1, question only, no LLM)

N=30. Post: recall@5 0.967, hit@5 1.000, mrr@10 0.773, ndcg@10 0.788. Pre (fused) recall@5 0.917.

| slice | value | N | recall@5 | hit@5 | mrr@10 |
|---|---|---|---|---|---|
| lang | en | 13 | 1.000 | 1.000 | 0.772 |
| lang | mixed | 5 | 1.000 | 1.000 | 0.767 |
| lang | ta | 12 | 0.917 | 1.000 | 0.778 |
| category | application_process | 2 | 1.000 | 1.000 | 1.000 |
| category | benefit_amount | 3 | 1.000 | 1.000 | 0.611 |
| category | comparison | 2 | 0.500 | 1.000 | 0.625 |
| category | documents | 1 | 1.000 | 1.000 | 1.000 |
| category | eligibility_complete | 8 | 1.000 | 1.000 | 0.677 |
| category | false_premise | 2 | 1.000 | 1.000 | 0.600 |
| category | scheme_info | 12 | 1.000 | 1.000 | 0.875 |
| cross_lingual | cross-lingual | 3 | 1.000 | 1.000 | 0.306 |
| cross_lingual | same-language | 27 | 0.963 | 1.000 | 0.825 |

## Secondary (§5.5)

Citation precision 0.744 (39 cited chunks on answered items with gold evidence).

| stage | p50 ms | p95 ms |
|---|---|---|
| engine | 0 | 15 |
| gate | 31 | 156 |
| generate | 3875 | 7218 |
| guards | 16 | 94 |
| retrieve | 1297 | 14016 |
| total | 7547 | 39312 |
| understand | 2078 | 6688 |

Latency is measured under the **patient eval policy** (retries with backoff, 20 s timeouts) and cached replies, so it is not the live API's latency.

| provider:model | ok | cached | error | invalid | tokens in | tokens out |
|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 84 | 14 | 12 | 0 | 263810 | 10933 |
| groq:openai/gpt-oss-120b | 56 | 4 | 59 | 0 | 100190 | 9463 |

LLM cache hit rate 0.114. **Cost: ₹0** (free tiers and local models only).

## Versions

- git: HEAD bd28d9b (working tree not checked)
- corpus (manifest sha256): 5102fb00deaf
- chunks sha256: 675dde7fc148
- rules version: registry v1
- thresholds version: 3
- collection: chunks_3629fdf9_bge-m3
- embedding model: BAAI/bge-m3
- reranker: none
- query variants: original only (no LLM; see `brace eval tanglish`)
- LLM cache hit rate: 0.114
- date: 2026-12-16
- split: dev (seed 13, dev_ratio 0.4)
- thresholds: v3 (tau_retrieval 0.3, final_k 6)
- prompts: understand v5, answer v7, judge_faithfulness v1, judge_verdict_leak v2
- chains: understand gemini:gemini-3.5-flash-lite, generate gemini:gemini-3.5-flash-lite, judge groq:openai/gpt-oss-120b (first step of each)
- LLM policy: eval patience 60 s per question, retries with backoff, 20 s timeouts; the API fails over at once
- judge agreement: no human labels yet (eval/judge_audit/labels-<date>.csv)
- mode: chat (the simulated user taps nothing)
- cost: ₹0
