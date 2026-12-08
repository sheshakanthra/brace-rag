# Answer pipeline smoke run (10 questions)

A look at real output, **not a measurement**: the golden items are AI-drafted and not yet
verified by a human, so nothing here is scored. `expected` is the draft's own label.

| id | lang | category | expected | mode / reason | guards | verdicts | model | seconds |
|---|---|---|---|---|---|---|---|---|
| q006 | ta | scheme_info | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 10.1 |
| q005 | en | scheme_info | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 5.5 |
| q003 | mixed | application_process | answer | answer  | scope → ok | - | gemini:gemini-3.5-flash-lite | 28.3 |
| q029 | ta | application_process | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 3.8 |
| q028 | en | benefit_amount | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 4.0 |
| q008 | mixed | scheme_info | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 24.2 |
| q032 | ta | benefit_amount | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 22.0 |
| q039 | en | documents | answer | answer  | ok | - | gemini:gemini-3.5-flash-lite | 12.8 |
| q053 | mixed | eligibility_complete | answer | answer  | ok | ELIGIBLE 1, NOT_ELIGIBLE 1 | gemini:gemini-3.5-flash-lite | 38.3 |
| q047 | ta | eligibility_complete | answer | abstain RULE_UNVERIFIED | not reached | UNKNOWN 1 | - | 2.5 |

| stage | p50 ms | p95 ms |
|---|---|---|
| engine | 0 | 16 |
| generate | 10187 | 26594 |
| retrieve | 703 | 859 |
| total | 10125 | 38328 |
| understand | 1672 | 22891 |

p50 10.1 s, p95 38.3 s per question (cached LLM replies make it look faster).

| LLM call | count |
|---|---|
| answer@3 gemini:gemini-3.5-flash-lite error (HTTP 503) | 2 |
| answer@3 gemini:gemini-3.5-flash-lite ok | 10 |
| understand@1 gemini:gemini-3.5-flash-lite error (HTTP 503) | 1 |
| understand@1 gemini:gemini-3.5-flash-lite error (ReadTimeout) | 1 |
| understand@1 gemini:gemini-3.5-flash-lite ok | 9 |
| understand@1 groq:openai/gpt-oss-20b ok | 1 |

## Answers

### q006 (ta, scheme_info): answer 

**Q:** தேசிய குடும்பநலத் திட்டம் யாருக்கானது? வயது வரம்பு என்ன?

தேசிய குடும்பநலத் திட்டம் என்பது வறுமை கோட்டிற்கு கீழே உள்ள குடும்பத்தின் வருமானம் ஈட்டும் பிரதான நபருக்கான திட்டமாகும் [2]. இத்திட்டத்தின் கீழ் பயன்பெற வயது வரம்பு 18 முதல் 59 ஆண்டுகள் ஆகும் [2].

- [2] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent scheme_info by llm; schemes nfbs; confidence 0.65; facts used none; to confirm none

### q005 (en, scheme_info): answer 

**Q:** What disability percentage do you need for the central (Indira Gandhi) disability pension?

For the Indira Gandhi National Disability Pension Scheme, the disability level must be 80% and above [1][3].

- [1] Revenue and Disaster Management Department: Policy Note 2026-2027 (Tamil), p.31: | | திட்டம் | தகுதிகள் | |---|---|---| | 1. | இந்திராகாந்தி தேசிய முதியோர் ஓய்வூதியத் திட்டம் | ஆதரவற்றவராகவும், வறுமைக்
- [3] Revenue and Disaster Management Department: Policy Note 2026-2027 (English), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent scheme_info by llm; schemes tn-differently-abled-pension, igndps; confidence 0.69; facts used none; to confirm none

### q003 (mixed, application_process): answer 

**Q:** old age pension ku online la enga apply pannanum? evlo naal aagum?

சமூக பாதுகாப்புத் திட்டங்களுக்கான விண்ணப்பங்கள் ஆன்லைன் மூலம் சரிபார்க்கப்பட்டு 30 நாட்களுக்குள் தீர்வு செய்யப்படுகின்றன [1].

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.31: 2.11.3 Beneficiaries under Social Security Schemes As per July 2026 pension payment data, 35,29,716 persons have been be
- intent application_process by llm; schemes none; confidence 0.56; facts used none; to confirm none

### q029 (ta, application_process): answer 

**Q:** படித்த மாற்றுத்திறனாளிகளுக்கான வேலையில்லா நிவாரணம் வாங்க எங்கே பதிவு செய்யணும்?

படித்த வேலைவாய்ப்பற்ற மாற்றுத்திறனாளிகள் வேலைவாய்ப்பு மற்றும் பயிற்சித் துறையில் பதிவு செய்ய வேண்டும் [1].

- [1] மாற்றுத்திறனாளிகள் நலத்துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.76: கூடுதலாக வழங்கப்பட்டு வருகிறது. "அதிக உதவி தேவைப்படும் மாற்றுத்திறனாளி" (High Support Needs) என மருத்துவக் குழுவினரால் ப
- intent application_process by llm; schemes none; confidence 0.61; facts used none; to confirm {'is_person_with_disability': True}

### q028 (en, benefit_amount): answer 

**Q:** My differently abled brother finished 12th and hasn't found a job. How much unemployment allowance can he get per month?

Educated differently abled persons who have completed the 12th standard can get a monthly unemployment relief assistance of ₹750/- [1]. This assistance is provided if they have registered with the Department of Employment and Training and remained unemployed for one year [1]. It is given for a maximum period of 10 years or until they secure employment, whichever is earlier [1].

- [1] Department for the Welfare of Differently Abled Persons: Policy Note 2026-2027 (English), p.61: 14. Unemployment Relief Assistance for Educated Differently Abled Persons With the objective of improving the livelihood
- intent benefit_amount by llm; schemes da-unemployment-relief; confidence 0.66; facts used none; to confirm {'is_person_with_disability': True, 'education_completed': 'class_12'}

### q008 (mixed, scheme_info): answer 

**Q:** National Family Benefit Scheme central government scheme ah illa state scheme ah?

தேசிய குடும்பநலத் திட்டம் மத்திய அரசின் பங்களிப்புடன் தமிழ்நாட்டில் செயல்படுத்தப்படும் திட்டமாகும் [1].

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent scheme_info by llm; schemes nfbs; confidence 0.57; facts used none; to confirm none

### q032 (ta, benefit_amount): answer 

**Q:** முத்துலட்சுமி ரெட்டி திட்டத்தில் முதல் தவணை கர்ப்பத்தின் எத்தனையாவது மாதத்தில் கிடைக்கும்?

டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டத்தின் கீழ் முதல் தவணை கர்ப்பத்தின் நான்காவது மாதத்தில் வழங்கப்படுகிறது [1].

- [1] மருத்துவம் மற்றும் மக்கள் நல்வாழ்வுத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.371: | | | aan | முதல் கர்ப்பம் (ஆண் மற்றும் பெண் குழந்தை இருவருக்கும்) | | இரண்டாவது பெண் குழந்தை | | மந்தை | உயிருள்ள தாய்ம
- intent benefit_amount by llm; schemes none; confidence 0.75; facts used none; to confirm none

### q039 (en, documents): answer 

**Q:** What details does the state collect to register a farmer family for PM-KISAN?

The State shall prepare a database capturing the name, age, gender, category, Aadhaar number, bank account number, and mobile number of the eligible beneficiary landholder farmer families [1].

- [1] PM-KISAN: Revised Operational Guidelines (English), p.6: 6. Strategy for Implementation 6.1 The States shall prepare database of eligible beneficiary land holder farmer families
- intent scheme_info by llm; schemes pm-kisan; confidence 0.68; facts used none; to confirm none

### q053 (mixed, eligibility_complete): answer 

**Q:** Enakku 26 vayasu, 60% disability, velai illa. Coimbatore la iruken. State differently abled pension kidaikuma?

மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்தின் கீழ் பயன்பெற வேலைவாய்ப்பற்றவராக இருத்தல் வேண்டும் [5]. வயது 18 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருத்தல் வேண்டும் [5]. மாற்றுத்திறன் நிலை 40 சதவிகிதம் மற்றும் அதற்கு மேல் இருத்தல் வேண்டும் [5].

- [5] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.27: முதலமைச்சரின் உழவர் பாதுகாப்புத் திட்டம் ஆதரவற்ற/கணவரால் கைவிடப்பட்ட பெண்களுக்கான ஓய்வூதியத் திட்டம் 50 வயதிற்கு மேற்பட்
- intent eligibility by llm; schemes tn-differently-abled-pension, igndps; confidence 0.68; facts used {'age_years': 26, 'disability_percent': 60, 'employment_status': 'unemployed', 'resident_of_tamil_nadu': True}; to confirm none

### q047 (ta, eligibility_complete): abstain RULE_UNVERIFIED

**Q:** எனக்கு 68 வயது. திருவண்ணாமலையில் தனியாக இருக்கிறேன், என்னைக் கவனிக்க யாரும் இல்லை. எங்கள் குடும்பம் வறுமைக்கோட்டுக்குக் கீழே உள்ளது. இந்திராகாந்தி முதியோர் ஓய்வூதியம் கிடைக்குமா?

இந்தத் திட்டத்தின் விதிகளை இன்னும் சரிபார்த்து வருகிறோம். அதனால் உங்களுக்குத் தகுதி உண்டா என்று இப்போது சொல்ல முடியாது. கீழே உள்ள அதிகாரப்பூர்வ ஆவணங்களைப் படிக்கலாம்.

- [1] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (தமிழ்), p.31: | | திட்டம் | தகுதிகள் | |---|---|---| | 1. | இந்திராகாந்தி தேசிய முதியோர் ஓய்வூதியத் திட்டம் | ஆதரவற்றவராகவும், வறுமைக்
- [2] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.30: | Sl. No | Name of the Scheme | | Central Government Contribution | State Government Contribution | Total Pension | |---
- [3] வருவாய் மற்றும் பேரிடர் மேலாண்மைத் துறை: கொள்கை விளக்கக் குறிப்பு 2026-2027 (ஆங்கிலம்), p.28: 2.11.2 Schemes sponsored by Central Government The following schemes are being implemented in Tamil Nadu with the contri
- intent eligibility by llm; schemes ignoaps; confidence 0.69; facts used {'age_years': 68, 'is_destitute': True, 'is_bpl_household': True, 'resident_of_tamil_nadu': True}; to confirm none
