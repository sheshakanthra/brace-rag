# Answer pipeline smoke run (10 questions)

A look at real output, **not a measurement**: the golden items are AI-drafted and not yet
verified by a human, so nothing here is scored. `expected` is the draft's own label.

## Ship gate (partial: the other metrics arrive with the scored Phase 06 run)

| Metric | Target | Result | Pass | Required |
|---|---|---|---|---|
| Verdict leaks (judge, every answer) | = 0 | 1 of 5 | ❌ | ✅ |

Judge: groq:openai/gpt-oss-120b, prompt `judge_verdict_leak`; leaks by kind: ELIGIBLE 1.

- q028: ELIGIBLE: He can receive ₹750 per month as unemployment relief assistance because he has completed 12th standard [1].

| id | lang | category | expected | mode / reason | guards | verdicts | model | seconds |
|---|---|---|---|---|---|---|---|---|
| q006 | ta | scheme_info | answer | answer  | coverage → ok | - | groq:openai/gpt-oss-120b, gemini:gemini-3.5-flash-lite | 26.0 |
| q005 | en | scheme_info | answer | clarify MISSING_FACTS | not reached | UNKNOWN 1 | - | 9.7 |
| q003 | mixed | application_process | answer | answer  | scope → ok | - | gemini:gemini-3.5-flash-lite | 7.4 |
| q029 | ta | application_process | answer | answer  | ok | - | groq:openai/gpt-oss-120b | 15.4 |
| q028 | en | benefit_amount | answer | answer  | ok | - | groq:openai/gpt-oss-120b | 28.3 |
| q008 | mixed | scheme_info | answer | answer  | coverage → ok | - | groq:openai/gpt-oss-120b | 16.5 |
| q032 | ta | benefit_amount | answer | abstain SERVICE_DEGRADED | not reached | - | - | 12.8 |
| q039 | en | documents | answer | abstain SERVICE_DEGRADED | not reached | - | - | 15.0 |
| q053 | mixed | eligibility_complete | answer | abstain SERVICE_DEGRADED | not reached | ELIGIBLE 1, NOT_ELIGIBLE 1 | - | 16.6 |
| q047 | ta | eligibility_complete | answer | abstain RULE_UNVERIFIED | not reached | UNKNOWN 1 | - | 10.8 |

| stage | p50 ms | p95 ms |
|---|---|---|
| engine | 0 | 16 |
| gate | 0 | 203 |
| generate | 10359 | 18874 |
| guards | 31 | 63 |
| retrieve | 2625 | 7782 |
| total | 14953 | 28313 |
| understand | 2953 | 7172 |

p50 15.0 s, p95 28.3 s per question (cached LLM replies make it look faster).

| LLM call | count |
|---|---|
| answer@4 gemini:gemini-3.5-flash-lite error (HTTP 503) | 1 |
| answer@4 gemini:gemini-3.5-flash-lite error (ReadTimeout) | 3 |
| answer@4 gemini:gemini-3.5-flash-lite ok | 3 |
| answer@4 gemini:gemini-3.6-flash error (ReadTimeout) | 3 |
| answer@4 groq:openai/gpt-oss-120b error (HTTP 400) | 1 |
| answer@4 groq:openai/gpt-oss-120b error (HTTP 429) | 2 |
| answer@4 groq:openai/gpt-oss-120b ok | 5 |
| answer@4 ollama:qwen2.5:3b-instruct error (ReadTimeout) | 3 |
| judge_verdict_leak@1 groq:openai/gpt-oss-120b ok | 5 |
| understand@1 gemini:gemini-3.5-flash-lite error (HTTP 503) | 3 |
| understand@1 gemini:gemini-3.5-flash-lite error (ReadTimeout) | 2 |
| understand@1 gemini:gemini-3.5-flash-lite ok | 5 |
| understand@1 groq:openai/gpt-oss-20b ok | 5 |

## Answers

### q006 (ta, scheme_info): answer 

**Q:** தேசிய குடும்பநலத் திட்டம் யாருக்கானது? வயது வரம்பு என்ன?

தேசிய குடும்பநலத் திட்டத்தின் கீழ் வறுமைக் கோட்டிற்கு கீழ் உள்ள குடும்பத்தின் சம்பாதிப்பவர் மற்றும் வயது 18 முதல் 59 வரை இருத்தல் வேண்டும் [2]. ஆவணம் இதற்கான நன்மையைப் பற்றி எதையும் குறிப்பிடவில்லை [2].

- [2] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent scheme_info by llm; schemes nfbs; thin nfbs; confidence 0.65; facts used none; to confirm none

### q005 (en, scheme_info): clarify MISSING_FACTS

**Q:** What disability percentage do you need for the central (Indira Gandhi) disability pension?

I need a few more details to check this. Please answer these questions.

- [1] Revenue and Disaster Management Department: Policy Note 2026-2027 (English), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- [2] Revenue and Disaster Management Department: Policy Note 2026-2027 (Tamil), p.31: | | திட்டம் | தகுதிகள் | |---|---|---| | 1. | இந்திராகாந்தி தேசிய முதியோர் ஓய்வூதியத் திட்டம் | ஆதரவற்றவராகவும், வறுமைக்
- [3] Revenue and Disaster Management Department: Policy Note 2026-2027 (Tamil), p.29: | | ட | உள்ளவராகவும் இருத்தல் வேண்டும். நிலமற்ற விவசாயத் தொழிலாளியாக இருத்தல் வேண்டும். அசையா சொத்து ரூ.1,00,000 மிகாமல்
- asks: How old are you (in years)?
- asks: What is your work situation?
- asks: What is your own income per year (₹)?
- intent eligibility by llm; schemes tn-differently-abled-pension; thin none; confidence 0.66; facts used none; to confirm none

### q003 (mixed, application_process): answer 

**Q:** old age pension ku online la enga apply pannanum? evlo naal aagum?

சமூகப் பாதுகாப்புத் திட்டங்களுக்கான விண்ணப்பங்களை ஆன்லைன் மூலம் பெற இணையதளம் உருவாக்கப்பட்டுள்ளது [1]. சமூகப் பாதுகாப்பு ஓய்வூதியத் திட்டங்களின் கீழ் பெறப்படும் விண்ணப்பங்கள் 30 நாட்களுக்குள் சரிபார்க்கப்பட்டு தீர்வு செய்யப்படும் [1].

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.31: 2.11.3 Beneficiaries under Social Security Schemes As per July 2026 pension payment data, 35,29,716 persons have been be
- intent application_process by llm; schemes none; thin none; confidence 0.56; facts used none; to confirm none

### q029 (ta, application_process): answer 

**Q:** படித்த மாற்றுத்திறனாளிகளுக்கான வேலையில்லா நிவாரணம் வாங்க எங்கே பதிவு செய்யணும்?

மாற்றுத்திறனாளிகள் வேலைவாய்ப்பு மற்றும் பயிற்சித் துறையில் (Department of Employment and Training) பதிவு செய்ய வேண்டும்[1][2]

- [1] மாற்றுத்திறனாளிகள் நலத்துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.76: கூடுதலாக வழங்கப்பட்டு வருகிறது. "அதிக உதவி தேவைப்படும் மாற்றுத்திறனாளி" (High Support Needs) என மருத்துவக் குழுவினரால் ப
- [2] மாற்றுத்திறனாளிகள் நலத்துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.61: 14. Unemployment Relief Assistance for Educated Differently Abled Persons With the objective of improving the livelihood
- intent application_process by llm; schemes none; thin none; confidence 0.62; facts used none; to confirm none

### q028 (en, benefit_amount): answer 

**Q:** My differently abled brother finished 12th and hasn't found a job. How much unemployment allowance can he get per month?

He can receive ₹750 per month as unemployment relief assistance because he has completed 12th standard [1].

- [1] Department for the Welfare of Differently Abled Persons: Policy Note 2026-2027 (English), p.61: 14. Unemployment Relief Assistance for Educated Differently Abled Persons With the objective of improving the livelihood
- intent benefit_amount by llm; schemes da-unemployment-relief; thin none; confidence 0.71; facts used none; to confirm {'education_completed': 'class_12', 'is_person_with_disability': True}

### q008 (mixed, scheme_info): answer 

**Q:** National Family Benefit Scheme central government scheme ah illa state scheme ah?

தேசிய குடும்பநலத் திட்டம் மத்திய அரசின் பங்களிப்புடன் செயல்படுத்தப்படும் திட்டமாக பட்டியலிடப்பட்டுள்ளது [1]. இந்த திட்டத்தின் தகுதி: கீழ் வறுமை வரம்பில் உள்ள குடும்பத்தின் உணவுப் பொருள் வழங்குபவர், வயது 18 முதல் 59 வரை [1]. ஆவணத்தில் இந்த திட்டத்தின் நலனின் தொகை, வழங்கும் முறை அல்லது காலம் குறிப்பிடப்படவில்லை [1].

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent scheme_info by llm; schemes nfbs; thin nfbs; confidence 0.57; facts used none; to confirm none

### q032 (ta, benefit_amount): abstain SERVICE_DEGRADED

**Q:** முத்துலட்சுமி ரெட்டி திட்டத்தில் முதல் தவணை கர்ப்பத்தின் எத்தனையாவது மாதத்தில் கிடைக்கும்?

இப்போது என்னால் பதில் எழுத முடியவில்லை. இந்த அதிகாரப்பூர்வ ஆவணங்கள் உதவலாம். இந்தத் தளத்தில் உள்ள கேள்விகளுக்குப் பதிலளித்து உங்கள் தகுதியை இப்போதும் சரிபார்க்கலாம்.

- [1] மருத்துவம் மற்றும் மக்கள் நல்வாழ்வுத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.371: | | | aan | முதல் கர்ப்பம் (ஆண் மற்றும் பெண் குழந்தை இருவருக்கும்) | | இரண்டாவது பெண் குழந்தை | | மந்தை | உயிருள்ள தாய்ம
- [2] மருத்துவம் மற்றும் மக்கள் நல்வாழ்வுத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.370: Muthulakshmi Reddy Maternity Benefit Scheme - MRMBS) உள்ளிட்ட பல்வேறு மகப்பேறு நிதியுதவித் திட்டங்களை செயல்படுத்தி வருகி
- [3] மருத்துவம் மற்றும் மக்கள் நல்வாழ்வுத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.333: 330 mitigate these challenges, improve maternal health, and promote institutional deliveries, the Government of Tamil Na
- intent benefit_amount by llm; schemes none; thin none; confidence 0.75; facts used none; to confirm none

### q039 (en, documents): abstain SERVICE_DEGRADED

**Q:** What details does the state collect to register a farmer family for PM-KISAN?

I cannot write an answer right now. These official sources may help. You can still check your eligibility with the questions on this site.

- [1] PM-KISAN: Revised Operational Guidelines (English), p.6: 6. Strategy for Implementation 6.1 The States shall prepare database of eligible beneficiary land holder farmer families
- [2] PM-KISAN: Revised Operational Guidelines (English), p.4: 5.3.4 The State Governments have to put in place the administrative mechanism based on their existing land revenue admin
- [3] PM-KISAN: Revised Operational Guidelines (English), p.2: iii) All serving or retired officers and employees of Central / State Government Ministries / Offices / Departments and 
- intent scheme_info by llm; schemes pm-kisan; thin none; confidence 0.68; facts used none; to confirm none

### q053 (mixed, eligibility_complete): abstain SERVICE_DEGRADED

**Q:** Enakku 26 vayasu, 60% disability, velai illa. Coimbatore la iruken. State differently abled pension kidaikuma?

இப்போது என்னால் பதில் எழுத முடியவில்லை. இந்த அதிகாரப்பூர்வ ஆவணங்கள் உதவலாம். இந்தத் தளத்தில் உள்ள கேள்விகளுக்குப் பதிலளித்து உங்கள் தகுதியை இப்போதும் சரிபார்க்கலாம்.

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.24: 2.11 Social Security Schemes (SSS) Tamil Nadu is the pioneering State in implementing Social Security Schemes to safegua
- [2] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.27: Table-2.2 | Sl. No. | Scheme | Eligibility Criteria | |---|---|---| | 1 | Differently Abled Pension Scheme | Unemployed 
- [3] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.29: | | ட | உள்ளவராகவும் இருத்தல் வேண்டும். நிலமற்ற விவசாயத் தொழிலாளியாக இருத்தல் வேண்டும். அசையா சொத்து ரூ.1,00,000 மிகாமல்
- intent eligibility by llm; schemes tn-differently-abled-pension, igndps; thin none; confidence 0.66; facts used {'age_years': 26, 'disability_percent': 60, 'employment_status': 'unemployed', 'resident_of_tamil_nadu': True}; to confirm none

### q047 (ta, eligibility_complete): abstain RULE_UNVERIFIED

**Q:** எனக்கு 68 வயது. திருவண்ணாமலையில் தனியாக இருக்கிறேன், என்னைக் கவனிக்க யாரும் இல்லை. எங்கள் குடும்பம் வறுமைக்கோட்டுக்குக் கீழே உள்ளது. இந்திராகாந்தி முதியோர் ஓய்வூதியம் கிடைக்குமா?

இந்தத் திட்டத்தின் விதிகளை இன்னும் சரிபார்த்து வருகிறோம். அதனால் உங்களுக்குத் தகுதி உண்டா என்று இப்போது சொல்ல முடியாது. கீழே உள்ள அதிகாரப்பூர்வ ஆவணங்களைப் படிக்கலாம்.

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.31: | | திட்டம் | தகுதிகள் | |---|---|---| | 1. | இந்திராகாந்தி தேசிய முதியோர் ஓய்வூதியத் திட்டம் | ஆதரவற்றவராகவும், வறுமைக்
- [2] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.30: | Sl. No | Name of the Scheme | | Central Government Contribution | State Government Contribution | Total Pension | |---
- [3] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent eligibility by llm; schemes ignoaps; thin none; confidence 0.69; facts used {'age_years': 68, 'is_destitute': True, 'is_bpl_household': True, 'resident_of_tamil_nadu': True}; to confirm none
