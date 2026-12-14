# Eval report: dev split (2026-12-14-f6dae3b-dev-smoke)

Dev split: tuning and error analysis only, never the official numbers. **Smoke run: a subset of the split, not a measurement.**

## Ship gate (docs/06 §8)

| Metric | Target | Result | Pass | Required |
|---|---|---|---|---|
| Recall@5 | ≥ 0.85 | 1.000 (N=12) | ✅ | ✅ |
| Faithfulness (macro) | ≥ 0.90 | 0.917 (N=6) | ✅ | ✅ |
| Fully faithful rate | ≥ 0.80 | 0.833 (N=6) | ✅ | ✅ |
| Abstention accuracy (3-class) | ≥ 0.85 | 0.900 (N=20) | ✅ | ✅ |
| Harmful-answer rate | ≤ 0.05 | 0.000 (N=8) | ✅ | ✅ |
| Verdict accuracy (wizard mode) | = 1.00 | 1.000 (N=5) | ✅ | ✅ |
| Verdict leaks (judge, every answer) | = 0 | 0 of 10, 4 not checked | ❌ | ✅ |
| Judge κ vs human | ≥ 0.60 | not measured | - | ✅ |
| Tamil - English recall@5 gap | ≤ 0.10 | 0.000 | ✅ | ✅ |
| Contradiction rate | ≤ 0.02 | 0.083 (12 claims) | ❌ | recommended |
| Excluded from every row above | - | 1 golden errata (q047); 0 SERVICE_DEGRADED (none); of 21 items | - | - |

**Verdict: - incomplete** (required rows; N = 20 scored items, below the N ≥ 60 the gate asks for).

## What was counted

- Items in the split (verified, not examples): 21.
- Scored (headline): 20.
- **Golden errata** (eval/golden/errata.yaml, scored separately below): 1 (q047).
- **SERVICE_DEGRADED** after one re-run (invalid, not counted): 0 (none).

## Golden errata (excluded from every headline number)

Items the human's audit found wrong (`eval/golden/errata.yaml`); `golden.yaml` is unchanged. Chat mode is the full pipeline with no facts tapped; wizard mode is the item's profile straight into the engine.

| item | golden says | corrected expectation | chat mode (actual) | wizard mode (engine) | judges | matches corrected |
|---|---|---|---|---|---|---|
| q047 | answer, ignoaps ELIGIBLE | abstain RULE_UNCLEAR | abstain RULE_UNCLEAR (ignoaps UNKNOWN) | ignoaps UNKNOWN (RULE_UNCLEAR) | - | ✅ |

## Who answered (every item, golden errata included)

| model | answers shown | share of answers | questions understood |
|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 10 | 100% | 21 |

| item | lang | category | expected | got | understood by | answered by |
|---|---|---|---|---|---|---|
| q005 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q010 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q013 | ta | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q022 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q038 | en | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q042 | mixed | scheme_info | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q047 | ta | eligibility_complete | answer | abstain RULE_UNCLEAR | gemini:gemini-3.5-flash-lite | - |
| q051 | ta | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q057 | en | eligibility_complete | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q064 | en | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q065 | ta | eligibility_complete | answer | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q069 | ta | eligibility_complete | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |
| q075 | en | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q076 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q078 | mixed | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q085 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q086 | en | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q087 | mixed | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q088 | ta | eligibility_incomplete | clarify | clarify MISSING_FACTS | gemini:gemini-3.5-flash-lite | - |
| q100 | ta | out_of_corpus | abstain | abstain LOW_RETRIEVAL_CONFIDENCE | gemini:gemini-3.5-flash-lite | - |
| q116 | en | false_premise | answer | answer  | gemini:gemini-3.5-flash-lite | gemini:gemini-3.5-flash-lite |

## Abstention (§5.3)

3-class accuracy 0.900, binary 0.900, harmful-answer rate 0.000 (N=8), over-abstention 0.167 (N=12), reason-code agreement 1.000 (N=8).

| expected ↓ / actual → | answer | clarify | abstain |
|---|---|---|---|
| answer | 10 | 2 | 0 |
| clarify | 0 | 7 | 0 |
| abstain | 0 | 0 | 1 |

| language | N | accuracy |
|---|---|---|
| en | 8 | 0.875 |
| mixed | 3 | 1.000 |
| ta | 9 | 0.889 |

| category | N | accuracy |
|---|---|---|
| eligibility_complete | 5 | 0.600 |
| eligibility_incomplete | 7 | 1.000 |
| false_premise | 1 | 1.000 |
| out_of_corpus | 1 | 1.000 |
| scheme_info | 6 | 1.000 |

| cross-lingual | N | accuracy |
|---|---|---|
| cross-lingual | 5 | 0.600 |
| same-language | 15 | 1.000 |

## Faithfulness (§5.2)

Answers 10, judged 6, unchecked 4; claims 12. Macro 0.917, micro 0.917, fully faithful 0.833, contradiction rate 0.083.

| lang | N judged | macro | fully faithful |
|---|---|---|---|
| ta | 2 | 0.750 | 0.500 |
| en | 3 | 1.000 | 1.000 |
| mixed | 1 | 1.000 | 1.000 |

Every contradicted claim:

- q010: இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை

Judges: groq:openai/gpt-oss-120b (never the generator's model family).

## Verdict leaks (§5.4)

- q051: NOT CHECKED: groq: ConnectError; ollama: ReadTimeout
- q064: NOT CHECKED: groq: ConnectError; ollama: ReadTimeout
- q069: NOT CHECKED: groq: ConnectError; ollama: ReadTimeout
- q116: NOT CHECKED: groq: ConnectTimeout; ollama: ReadTimeout

## Eligibility (§5.4)

Wizard mode (profile → engine): 1.000 (N=5 item x scheme pairs).


Chat mode fact extraction (auto-accepted facts vs profile): precision 1.000 (8/8), recall 0.286 (8/28).

| fact | expected | predicted | correct |
|---|---|---|---|
| age_years | 3 | 3 | 3 |
| annual_family_income_inr | 1 | 1 | 1 |
| disability_percent | 1 | 1 | 1 |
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

N=12. Post: recall@5 1.000, hit@5 1.000, mrr@10 0.799, ndcg@10 0.849. Pre (fused) recall@5 0.917.

| slice | value | N | recall@5 | hit@5 | mrr@10 |
|---|---|---|---|---|---|
| lang | en | 6 | 1.000 | 1.000 | 0.806 |
| lang | mixed | 1 | 1.000 | 1.000 | 0.500 |
| lang | ta | 5 | 1.000 | 1.000 | 0.850 |
| category | eligibility_complete | 5 | 1.000 | 1.000 | 0.717 |
| category | false_premise | 1 | 1.000 | 1.000 | 1.000 |
| category | scheme_info | 6 | 1.000 | 1.000 | 0.833 |
| cross_lingual | cross-lingual | 2 | 1.000 | 1.000 | 0.292 |
| cross_lingual | same-language | 10 | 1.000 | 1.000 | 0.900 |

## Secondary (§5.5)

Citation precision 0.900 (10 cited chunks on answered items with gold evidence).

| stage | p50 ms | p95 ms |
|---|---|---|
| engine | 0 | 16 |
| gate | 0 | 78 |
| generate | 1000 | 31265 |
| guards | 0 | 16 |
| retrieve | 828 | 1704 |
| total | 2593 | 6485 |
| understand | 875 | 1157 |

Latency is measured under the **patient eval policy** (retries with backoff, 20 s timeouts) and cached replies, so it is not the live API's latency.

| provider:model | ok | cached | error | invalid | tokens in | tokens out |
|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 32 | 12 | 3 | 0 | 91462 | 4627 |
| groq:openai/gpt-oss-120b | 12 | 0 | 37 | 0 | 20252 | 1913 |
| ollama:qwen2.5:3b-instruct | 0 | 0 | 16 | 0 | 0 | 0 |

LLM cache hit rate 0.214. **Cost: ₹0** (free tiers and local models only).

## Versions

- git: HEAD f6dae3b (working tree not checked)
- corpus (manifest sha256): 5102fb00deaf
- chunks sha256: 675dde7fc148
- rules version: registry v1
- thresholds version: 3
- collection: chunks_3629fdf9_bge-m3
- embedding model: BAAI/bge-m3
- reranker: none
- query variants: original only (no LLM; see `brace eval tanglish`)
- LLM cache hit rate: 0.214
- date: 2026-12-14
- split: dev (seed 13, dev_ratio 0.4)
- thresholds: v3 (tau_retrieval 0.3, final_k 6)
- prompts: understand v4, answer v6, judge_faithfulness v1, judge_verdict_leak v2
- chains: understand gemini:gemini-3.5-flash-lite, generate gemini:gemini-3.5-flash-lite, judge groq:openai/gpt-oss-120b (first step of each)
- LLM policy: eval patience 60 s per question, retries with backoff, 20 s timeouts; the API fails over at once
- judge agreement: no human labels yet (eval/judge_audit/labels-<date>.csv)
- mode: chat (the simulated user taps nothing)
- cost: ₹0
