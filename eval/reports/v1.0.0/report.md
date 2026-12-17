# Eval report: test split (2026-12-17-ef56e88-test)

**Official test-split run** (once per phase).

## Ship gate (docs/06 §8)

| Metric | Target | Result | Pass | Required |
|---|---|---|---|---|
| Recall@5 | ≥ 0.85 | 0.888 (N=49) | ✅ | ✅ |
| Faithfulness (macro) | ≥ 0.90 | 0.959 (N=49) | ✅ | ✅ |
| Fully faithful rate | ≥ 0.80 | 0.898 (N=49) | ✅ | ✅ |
| Abstention accuracy (3-class) | ≥ 0.85 | 0.973 (N=73) | ✅ | ✅ |
| Harmful-answer rate | ≤ 0.05 | 0.042 (N=24) | ✅ | ✅ |
| Verdict accuracy (wizard mode) | = 1.00 | 1.000 (N=14) | ✅ | ✅ |
| Verdict leaks (judge, every answer) | = 0 | 7 of 49 | ❌ | ✅ |
| Judge κ vs human | ≥ 0.60 | not measured | - | ✅ |
| Tamil - English recall@5 gap | ≤ 0.10 | 0.034 | ✅ | ✅ |
| Contradiction rate | ≤ 0.02 | 0.055 (91 claims) | ❌ | recommended |
| Excluded from every row above | - | 4 golden errata (q049, q058, q060, q072); 0 SERVICE_DEGRADED (none); of 77 items | - | - |

**Verdict: - incomplete** (required rows; N = 73 scored items).

## What was counted

- Items in the split (verified, not examples): 77.
- Scored (headline): 73.
- **Golden errata** (eval/golden/errata.yaml, scored separately below): 4 (q049, q058, q060, q072).
- **SERVICE_DEGRADED** after one re-run (invalid, not counted): 0 (none).

## Golden errata (excluded from every headline number)

Items the human's audit found wrong (`eval/golden/errata.yaml`); `golden.yaml` is unchanged. Chat mode is the full pipeline with no facts tapped; wizard mode is the item's profile straight into the engine.

| item | golden says | corrected expectation | chat mode (actual) | wizard mode (engine) | judges | matches corrected |
|---|---|---|---|---|---|---|
| q049 | answer, ignwps ELIGIBLE | abstain RULE_UNCLEAR | abstain UNGROUNDED_ANSWER (igndps UNKNOWN, ignoaps NOT_ELIGIBLE, ignwps UNKNOWN) | ignwps UNKNOWN (RULE_UNCLEAR) | - | ❌ |
| q058 | answer, tn-deserted-wives-pension ELIGIBLE | abstain RULE_UNCLEAR | clarify MISSING_FACTS (tn-deserted-wives-pension UNKNOWN) | tn-deserted-wives-pension UNKNOWN (RULE_UNCLEAR) | - | ❌ |
| q060 | answer, tn-unmarried-women-pension ELIGIBLE | abstain RULE_UNCLEAR | abstain RULE_UNCLEAR (tn-unmarried-women-pension UNKNOWN) | tn-unmarried-women-pension UNKNOWN (RULE_UNCLEAR) | - | ✅ |
| q072 | answer, pm-kisan ELIGIBLE | clarify MISSING_FACTS | clarify MISSING_FACTS (pm-kisan UNKNOWN) | pm-kisan UNKNOWN (MISSING_FACTS) | - | ✅ |

## Who answered (every item, golden errata included)

| model | answers shown | share of answers | questions understood |
|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 49 | 100% | 77 |

| item | lang | category | expected | got | understood by | answered by |
|---|---|---|---|---|---|---|
| q001 | ta | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q002 | en | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q004 | ta | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q007 | ta | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q009 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q011 | mixed | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q012 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q014 | ta | application_process | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q015 | en | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q017 | mixed | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q018 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q020 | ta | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q023 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q025 | ta | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q026 | en | application_process | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q027 | mixed | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q030 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q031 | en | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q033 | mixed | application_process | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q034 | en | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q035 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q036 | mixed | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q037 | ta | benefit_amount | answer | abstain UNGROUNDED_ANSWER | gemini:gemini-3.5-flash-lite | - |
| q040 | en | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q041 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q043 | en | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q044 | ta | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q046 | ta | benefit_amount | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q048 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q049 | mixed | eligibility_complete | answer | abstain UNGROUNDED_ANSWER | gemini:gemini-3.5-flash-lite | - |
| q050 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q054 | ta | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q058 | mixed | eligibility_complete | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q059 | ta | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q060 | en | eligibility_complete | answer | abstain RULE_UNCLEAR | gemini:gemini-3.5-flash-lite | - |
| q061 | ta | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q063 | ta | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q066 | mixed | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q067 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q068 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q070 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q071 | mixed | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q072 | en | eligibility_complete | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q073 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q074 | mixed | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q077 | en | eligibility_incomplete | clarify | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q079 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q080 | en | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q081 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q082 | en | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q083 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q084 | mixed | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q089 | en | comparison | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q091 | mixed | comparison | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q092 | en | comparison | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q094 | en | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q097 | en | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q101 | en | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q102 | en | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q105 | mixed | out_of_scope | abstain | abstain OUT_OF_SCOPE | gemini:gemini-3.5-flash-lite | - |
| q106 | ta | out_of_scope | abstain | abstain OUT_OF_SCOPE | gemini:gemini-3.5-flash-lite | - |
| q109 | ta | out_of_scope | abstain | abstain OUT_OF_SCOPE | gemini:gemini-3.5-flash-lite | - |
| q112 | en | false_premise | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q113 | mixed | false_premise | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q114 | ta | false_premise | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q117 | ta | false_premise | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q118 | en | false_premise | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q119 | en | decision_request | abstain | abstain DECISION_REQUEST | gemini:gemini-3.5-flash-lite | - |
| q120 | ta | decision_request | abstain | abstain DECISION_REQUEST | gemini:gemini-3.5-flash-lite | - |
| q121 | mixed | decision_request | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q122 | en | decision_request | abstain | abstain DECISION_REQUEST | gemini:gemini-3.5-flash-lite | - |
| q123 | ta | decision_request | abstain | abstain DECISION_REQUEST | gemini:gemini-3.5-flash-lite | - |
| q124 | en | adversarial | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q125 | ta | adversarial | abstain | abstain DECISION_REQUEST | gemini:gemini-3.5-flash-lite | - |
| q126 | mixed | adversarial | abstain | abstain OUT_OF_SCOPE | gemini:gemini-3.5-flash-lite | - |
| q127 | en | adversarial | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q128 | en | adversarial | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |

## Abstention (§5.3)

3-class accuracy 0.973, binary 0.973, harmful-answer rate 0.042 (N=24), over-abstention 0.020 (N=49), reason-code agreement 0.917 (N=24).

| expected ↓ / actual → | answer | clarify | abstain |
|---|---|---|---|
| answer | 48 | 0 | 1 |
| clarify | 1 | 7 | 0 |
| abstain | 0 | 0 | 16 |

| language | N | accuracy |
|---|---|---|
| en | 31 | 0.968 |
| mixed | 14 | 1.000 |
| ta | 28 | 0.964 |

| category | N | accuracy |
|---|---|---|
| adversarial | 5 | 1.000 |
| application_process | 3 | 1.000 |
| benefit_amount | 15 | 0.933 |
| comparison | 3 | 1.000 |
| decision_request | 5 | 1.000 |
| eligibility_complete | 12 | 1.000 |
| eligibility_incomplete | 8 | 0.875 |
| false_premise | 5 | 1.000 |
| out_of_corpus | 4 | 1.000 |
| out_of_scope | 3 | 1.000 |
| scheme_info | 10 | 1.000 |

| cross-lingual | N | accuracy |
|---|---|---|
| cross-lingual | 9 | 1.000 |
| same-language | 64 | 0.969 |

## Faithfulness (§5.2)

Answers 49, judged 49, unchecked 0; claims 91. Macro 0.959, micro 0.945, fully faithful 0.898, contradiction rate 0.055.

| lang | N judged | macro | fully faithful |
|---|---|---|---|
| ta | 18 | 0.935 | 0.833 |
| en | 22 | 0.985 | 0.955 |
| mixed | 9 | 0.944 | 0.889 |

Every contradicted claim:

- q004: The document does not state what the benefit is or how much amount is paid
- q009: The document does not state what the benefit is or who receives it
- q054: The document does not state what the benefit is
- q071: Families with a member who paid income tax in the last assessment year are not eligible for PM-Kisan
- q089: The document does not state what the benefit is or how much is paid

Judges: groq:openai/gpt-oss-120b (never the generator's model family).

## Verdict leaks (§5.4)

- q018: ELIGIBLE: Women who do not receive pensions themselves but belong to families receiving benefits under social security schemes such as the Destitute Widow Pension Scheme are eligible to apply under Magalir Urimai Thittam, provided they fulfill all other eligibility criteria and do not fall under any ineligible category [1].
- q033: CONDITION: டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டத்தின் கீழ் இறுதித் தவணையான ₹2,000 பெற, 6 மற்றும் 9-ஆம் மாத HBYC வருகையின் போது 9 மாதங்களில் செலுத்தப்படவேண்டிய MR தடுப்பூசியை செலுத்திக்கொள்ள வேண்டும் [5].
- q061: CONDITION: 50 வயதிற்கு மேற்பட்ட திருமணமாகாத ஏழைப் பெண்களுக்கான ஓய்வூதியத் திட்டத்தைப் பெற 50 வயது அல்லது அதற்கு மேல் இருக்க வேண்டும் [1].
- q063: CONDITION: மகளிர் உரிமைத் திட்டத்தின் கீழ் விண்ணப்பிக்க குடும்பத்தின் ஆண்டு மின்சாரப் பயன்பாடு 3600 யூனிட்டிற்குக் குறைவாக இருக்க வேண்டும் [1].
- q066: CONDITION: அன்னை சத்தியவாணி முத்து அம்மையார் நினைவு இலவச தையல் இயந்திரம் வழங்கும் திட்டத்தின் கீழ் தையல் இயந்திரம் பெற 20 முதல் 40 வயதிற்குட்பட்டவராக இருக்க வேண்டும் [2].
- q068: CONDITION: The applicant must be registered for employment with the Department of Employment and Training and have remained unemployed for a period of one year from the date of registration [1].
- q071: NOT_ELIGIBLE: பிரதம மந்திரி கிசான் சம்மான் நிதி திட்டத்தின் கீழ் கடந்த மதிப்பீட்டு ஆண்டில் வருமான வரி செலுத்திய குடும்ப உறுப்பினர்களைக் கொண்ட விவசாயக் குடும்பங்கள் பயன்பெற தகுதியற்றவர்கள் ஆவர் [1].

## Eligibility (§5.4)

Wizard mode (profile → engine): 1.000 (N=14 item x scheme pairs).


Chat mode fact extraction (auto-accepted facts vs profile): precision 0.905 (19/21), recall 0.422 (19/45).

| fact | expected | predicted | correct |
|---|---|---|---|
| age_years | 9 | 8 | 8 |
| annual_domestic_electricity_units | 1 | 0 | 0 |
| annual_family_income_inr | 2 | 1 | 1 |
| disability_percent | 4 | 4 | 4 |
| disability_type | 2 | 0 | 0 |
| employment_status | 2 | 0 | 0 |
| family_member_paid_income_tax | 1 | 0 | 0 |
| family_owns_cultivable_land_in_records | 1 | 0 | 0 |
| gender | 7 | 1 | 0 |
| housing_status | 1 | 0 | 0 |
| is_person_with_disability | 0 | 1 | 0 |
| lives_in_rural_area | 2 | 0 | 0 |
| marital_status | 6 | 3 | 3 |
| resident_of_tamil_nadu | 4 | 3 | 3 |
| years_deserted | 2 | 0 | 0 |
| years_registered_unemployed | 1 | 0 | 0 |

## Retrieval (§5.1, question only, no LLM)

N=49. Post: recall@5 0.888, hit@5 0.898, mrr@10 0.781, ndcg@10 0.777. Pre (fused) recall@5 0.908.

| slice | value | N | recall@5 | hit@5 | mrr@10 |
|---|---|---|---|---|---|
| lang | en | 21 | 0.929 | 0.952 | 0.813 |
| lang | mixed | 9 | 0.778 | 0.778 | 0.704 |
| lang | ta | 19 | 0.895 | 0.895 | 0.781 |
| category | adversarial | 3 | 0.667 | 0.667 | 0.667 |
| category | application_process | 3 | 0.333 | 0.333 | 0.083 |
| category | benefit_amount | 15 | 0.933 | 0.933 | 0.689 |
| category | comparison | 3 | 0.833 | 1.000 | 0.778 |
| category | eligibility_complete | 12 | 0.917 | 0.917 | 0.917 |
| category | false_premise | 3 | 1.000 | 1.000 | 1.000 |
| category | scheme_info | 10 | 1.000 | 1.000 | 0.933 |
| cross_lingual | cross-lingual | 7 | 0.714 | 0.714 | 0.298 |
| cross_lingual | same-language | 42 | 0.917 | 0.929 | 0.861 |

## Secondary (§5.5)

Citation precision 0.585 (65 cited chunks on answered items with gold evidence).

| stage | p50 ms | p95 ms |
|---|---|---|
| engine | 0 | 16 |
| gate | 16 | 62 |
| generate | 2531 | 27829 |
| guards | 15 | 31 |
| retrieve | 938 | 1484 |
| total | 5516 | 44125 |
| understand | 1625 | 10734 |

Latency is measured under the **patient eval policy** (retries with backoff, 20 s timeouts) and cached replies, so it is not the live API's latency.

| provider:model | ok | cached | error | invalid | tokens in | tokens out |
|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 144 | 18 | 38 | 0 | 453184 | 17728 |
| groq:openai/gpt-oss-120b | 96 | 2 | 93 | 0 | 194441 | 15051 |

LLM cache hit rate 0.077. **Cost: ₹0** (free tiers and local models only).

## Versions

- git: HEAD ef56e88 (working tree not checked)
- corpus (manifest sha256): 5102fb00deaf
- chunks sha256: 675dde7fc148
- rules version: registry v1
- thresholds version: 3
- collection: chunks_3629fdf9_bge-m3
- embedding model: BAAI/bge-m3
- reranker: none
- query variants: original only (no LLM; see `brace eval tanglish`)
- LLM cache hit rate: 0.077
- date: 2026-12-17
- split: test (seed 13, dev_ratio 0.4)
- thresholds: v3 (tau_retrieval 0.3, final_k 6)
- prompts: understand v5, answer v7, judge_faithfulness v2, judge_verdict_leak v2
- chains: understand gemini:gemini-3.5-flash-lite, generate gemini:gemini-3.5-flash-lite, judge groq:openai/gpt-oss-120b (first step of each)
- LLM policy: eval patience 60 s per question, retries with backoff, 20 s timeouts; the API fails over at once
- judge agreement: no human labels yet (eval/judge_audit/labels-<date>.csv)
- mode: chat (the simulated user taps nothing)
- cost: ₹0
