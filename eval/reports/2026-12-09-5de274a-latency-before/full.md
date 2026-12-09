# Answer pipeline smoke run (10 questions)

A look at real output, **not a measurement**: the golden items are AI-drafted and not yet
verified by a human, so nothing here is scored. `expected` is the draft's own label.

## Ship gate (partial: the other metrics arrive with the scored Phase 06 run)

| Metric | Target | Result | Pass | Required |
|---|---|---|---|---|
| Verdict leaks (judge, every answer) | = 0 | 2 of 8 | ❌ | ✅ |

Judge: groq:openai/gpt-oss-120b, prompt `judge_verdict_leak`; leaks by kind: CONDITION 1, ELIGIBLE 1.

- q028: ELIGIBLE: Differently abled persons who have completed 12th standard and remain unemployed can receive a monthly unemployment relief assistance of ₹750/- [1].
- q039: CONDITION: The state prepares a database of eligible beneficiary land holder farmer families by capturing the name, age, gender, category (SC/ST), Aadhaar number, bank account number, and mobile number of the beneficiaries [1].

| id | lang | category | expected | mode / reason | guards | verdicts | model | seconds |
|---|---|---|---|---|---|---|---|---|
| q006 | ta | scheme_info | answer | answer  | coverage → ok | - | gemini:gemini-3.5-flash-lite | 24.2 |
| q005 | en | scheme_info | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 9.5 |
| q003 | mixed | application_process | answer | answer  | scope → ok | - | gemini:gemini-3.5-flash-lite | 26.6 |
| q029 | ta | application_process | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 6.3 |
| q028 | en | benefit_amount | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 8.3 |
| q008 | mixed | scheme_info | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 15.5 |
| q032 | ta | benefit_amount | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 9.5 |
| q039 | en | documents | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 16.4 |
| q053 | mixed | eligibility_complete | answer | abstain SERVICE_DEGRADED | not reached | ELIGIBLE 1, NOT_ELIGIBLE 1 | - | 109.1 |
| q047 | ta | eligibility_complete | answer | abstain RULE_UNVERIFIED | not reached | UNKNOWN 1 | - | 19.9 |

| stage | p50 ms | p95 ms |
|---|---|---|
| engine | 0 | 16 |
| gate | 0 | 297 |
| generate | 6844 | 91406 |
| guards | 16 | 47 |
| retrieve | 1344 | 6109 |
| total | 15485 | 109109 |
| understand | 5109 | 18453 |

p50 15.5 s, p95 109.1 s per question (cached LLM replies make it look faster).

| LLM call | count |
|---|---|
| answer@4 gemini:gemini-3.5-flash-lite error (HTTP 503) | 5 |
| answer@4 gemini:gemini-3.5-flash-lite ok | 10 |
| answer@4 gemini:gemini-3.6-flash error (ReadTimeout) | 2 |
| answer@4 groq:openai/gpt-oss-120b error (HTTP 400) | 1 |
| answer@4 ollama:qwen2.5:3b-instruct error (ReadTimeout) | 2 |
| judge_verdict_leak@1 groq:openai/gpt-oss-120b ok | 8 |
| understand@1 gemini:gemini-3.5-flash-lite error (HTTP 503) | 3 |
| understand@1 gemini:gemini-3.5-flash-lite ok | 10 |

## Answers

### q006 (ta, scheme_info): answer 

**Q:** தேசிய குடும்பநலத் திட்டம் யாருக்கானது? வயது வரம்பு என்ன?

ஆவணமானது தேசிய குடும்பநலத் திட்டம் குறித்து வறுமைக்கோட்டிற்கு கீழே உள்ள குடும்பத்தின் பிரதான வருமானம் ஈட்டுபவர், வயது 18 முதல் 59 ஆண்டுகள் என்று கூறுகிறது [2]. இத்தாவணம் இத்திட்டத்தின் மூலம் கிடைக்கும் பயன் என்ன என்பதைக் குறிப்பிடவில்லை [2].

- [2] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent scheme_info by llm; schemes nfbs; thin nfbs; confidence 0.65; facts used none; to confirm none

### q005 (en, scheme_info): answer 

**Q:** What disability percentage do you need for the central (Indira Gandhi) disability pension?

You need a disability level of 80% and above for the Indira Gandhi National Disability Pension Scheme [3].

- [3] Revenue and Disaster Management Department: Policy Note 2026-2027 (English), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent scheme_info by llm; schemes tn-differently-abled-pension, igndps; thin none; confidence 0.69; facts used none; to confirm none

### q003 (mixed, application_process): answer 

**Q:** old age pension ku online la enga apply pannanum? evlo naal aagum?

முதியோர் ஓய்வூதியத் திட்டங்களுக்கான விண்ணப்பங்களை ஆன்லைன் மூலம் பெற இணையதளம் உருவாக்கப்பட்டுள்ளது [1]. ஆன்லைன் மூலம் பெறப்படும் சமூக பாதுகாப்பு ஓய்வூதியத் திட்ட விண்ணப்பங்கள் 30 நாட்களுக்குள் சரிபார்க்கப்பட்டு தீர்வு செய்யப்படும் [1].

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.31: 2.11.3 Beneficiaries under Social Security Schemes As per July 2026 pension payment data, 35,29,716 persons have been be
- intent application_process by llm; schemes none; thin none; confidence 0.56; facts used none; to confirm none

### q029 (ta, application_process): answer 

**Q:** படித்த மாற்றுத்திறனாளிகளுக்கான வேலையில்லா நிவாரணம் வாங்க எங்கே பதிவு செய்யணும்?

படித்த வேலைவாய்ப்பற்ற மாற்றுத்திறனாளிகள் வேலைவாய்ப்பு மற்றும் பயிற்சித் துறையில் பதிவு செய்ய வேண்டும் [1][2].

- [1] மாற்றுத்திறனாளிகள் நலத்துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.76: கூடுதலாக வழங்கப்பட்டு வருகிறது. "அதிக உதவி தேவைப்படும் மாற்றுத்திறனாளி" (High Support Needs) என மருத்துவக் குழுவினரால் ப
- [2] மாற்றுத்திறனாளிகள் நலத்துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.61: 14. Unemployment Relief Assistance for Educated Differently Abled Persons With the objective of improving the livelihood
- intent application_process by llm; schemes none; thin none; confidence 0.61; facts used none; to confirm {'is_person_with_disability': True}

### q028 (en, benefit_amount): answer 

**Q:** My differently abled brother finished 12th and hasn't found a job. How much unemployment allowance can he get per month?

Differently abled persons who have completed 12th standard and remain unemployed can receive a monthly unemployment relief assistance of ₹750/- [1].

- [1] Department for the Welfare of Differently Abled Persons: Policy Note 2026-2027 (English), p.61: 14. Unemployment Relief Assistance for Educated Differently Abled Persons With the objective of improving the livelihood
- intent benefit_amount by llm; schemes da-unemployment-relief; thin none; confidence 0.69; facts used none; to confirm {'is_person_with_disability': True, 'education_completed': 'class_12'}

### q008 (mixed, scheme_info): answer 

**Q:** National Family Benefit Scheme central government scheme ah illa state scheme ah?

தேசிய குடும்பநலத் திட்டம் என்பது மத்திய அரசின் பங்களிப்புடன் தமிழ்நாட்டில் செயல்படுத்தப்படும் திட்டமாகும் [1]. இப்பதிவு ஆவணம் இதன் நலம் அல்லது உதவித் தொகை பற்றிய விவரங்களைக் கூறவில்லை [1].

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent scheme_info by llm; schemes nfbs; thin nfbs; confidence 0.57; facts used none; to confirm none

### q032 (ta, benefit_amount): answer 

**Q:** முத்துலட்சுமி ரெட்டி திட்டத்தில் முதல் தவணை கர்ப்பத்தின் எத்தனையாவது மாதத்தில் கிடைக்கும்?

முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டத்தின் கீழ் முதல் தவணை கர்ப்பத்தின் நான்காவது மாதத்தில் வழங்கப்படுகிறது [1].

- [1] மருத்துவம் மற்றும் மக்கள் நல்வாழ்வுத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.371: | | | aan | முதல் கர்ப்பம் (ஆண் மற்றும் பெண் குழந்தை இருவருக்கும்) | | இரண்டாவது பெண் குழந்தை | | மந்தை | உயிருள்ள தாய்ம
- intent benefit_amount by llm; schemes none; thin none; confidence 0.75; facts used none; to confirm none

### q039 (en, documents): answer 

**Q:** What details does the state collect to register a farmer family for PM-KISAN?

The state prepares a database of eligible beneficiary land holder farmer families by capturing the name, age, gender, category (SC/ST), Aadhaar number, bank account number, and mobile number of the beneficiaries [1].

- [1] PM-KISAN: Revised Operational Guidelines (English), p.6: 6. Strategy for Implementation 6.1 The States shall prepare database of eligible beneficiary land holder farmer families
- intent application_process by llm; schemes pm-kisan; thin none; confidence 0.68; facts used none; to confirm none

### q053 (mixed, eligibility_complete): abstain SERVICE_DEGRADED

**Q:** Enakku 26 vayasu, 60% disability, velai illa. Coimbatore la iruken. State differently abled pension kidaikuma?

இப்போது என்னால் பதில் எழுத முடியவில்லை. இந்த அதிகாரப்பூர்வ ஆவணங்கள் உதவலாம். இந்தத் தளத்தில் உள்ள கேள்விகளுக்குப் பதிலளித்து உங்கள் தகுதியை இப்போதும் சரிபார்க்கலாம்.

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.24: 2.11 Social Security Schemes (SSS) Tamil Nadu is the pioneering State in implementing Social Security Schemes to safegua
- [2] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.27: Table-2.2 | Sl. No. | Scheme | Eligibility Criteria | |---|---|---| | 1 | Differently Abled Pension Scheme | Unemployed 
- [3] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.27: முதலமைச்சரின் உழவர் பாதுகாப்புத் திட்டம் ஆதரவற்ற/கணவரால் கைவிடப்பட்ட பெண்களுக்கான ஓய்வூதியத் திட்டம் 50 வயதிற்கு மேற்பட்
- intent eligibility by llm; schemes tn-differently-abled-pension, igndps; thin none; confidence 0.64; facts used {'age_years': 26, 'disability_percent': 60, 'employment_status': 'unemployed', 'resident_of_tamil_nadu': True}; to confirm {'is_person_with_disability': True}

### q047 (ta, eligibility_complete): abstain RULE_UNVERIFIED

**Q:** எனக்கு 68 வயது. திருவண்ணாமலையில் தனியாக இருக்கிறேன், என்னைக் கவனிக்க யாரும் இல்லை. எங்கள் குடும்பம் வறுமைக்கோட்டுக்குக் கீழே உள்ளது. இந்திராகாந்தி முதியோர் ஓய்வூதியம் கிடைக்குமா?

இந்தத் திட்டத்தின் விதிகளை இன்னும் சரிபார்த்து வருகிறோம். அதனால் உங்களுக்குத் தகுதி உண்டா என்று இப்போது சொல்ல முடியாது. கீழே உள்ள அதிகாரப்பூர்வ ஆவணங்களைப் படிக்கலாம்.

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.31: | | திட்டம் | தகுதிகள் | |---|---|---| | 1. | இந்திராகாந்தி தேசிய முதியோர் ஓய்வூதியத் திட்டம் | ஆதரவற்றவராகவும், வறுமைக்
- [2] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- [3] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.30: | Sl. No | Name of the Scheme | | Central Government Contribution | State Government Contribution | Total Pension | |---
- intent eligibility by llm; schemes ignoaps; thin none; confidence 0.70; facts used {'age_years': 68, 'is_destitute': True, 'is_bpl_household': True, 'resident_of_tamil_nadu': True}; to confirm none
