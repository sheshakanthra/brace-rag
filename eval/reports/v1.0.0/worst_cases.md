# The 10 worst cases (test, 2026-12-17-ef56e88-test)

## q071 (mixed, eligibility_complete): 1 contradicted claim(s); verdict leak; faithfulness 0.50 [235]

**Q:** Engaluku 2 acre nilam en per la iruku, aana en husband poana varusham income tax kattinaar. PM Kisan kidaikuma?

- expected: answer  {'pm-kisan': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes pm-kisan; confidence 0.62; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: pm-kisan NOT_ELIGIBLE; facts used: {'family_owns_cultivable_land_in_records': True, 'family_member_paid_income_tax': True}; to confirm: none

> பிரதம மந்திரி கிசான் சம்மான் நிதி திட்டத்தின் கீழ் கடந்த மதிப்பீட்டு ஆண்டில் வருமான வரி செலுத்திய குடும்ப உறுப்பினர்களைக் கொண்ட விவசாயக் குடும்பங்கள் பயன்பெற தகுதியற்றவர்கள் ஆவர் [1]. இத்திட்டத்தின் கீழ் சொந்த நிலம் உடைய தகுதியான விவசாயக் குடும்பங்களுக்கு ஆண்டிற்கு ₹6,000 உதவித்தொகை மூன்று தவணைகளில் நேரடிப் பணப்பறிமாற்றம் வாயிலாக வழங்கப்படுகிறது [3].
- [1] pmkisan-revised-operational-guidelines-en p.2
- [3] tn-pn-2026-27-agri-ta p.103
- judge (groq:openai/gpt-oss-120b): contradicted [1]: Families with a member who paid income tax in the last assessment year are not eligible for PM-Kisan
- leak NOT_ELIGIBLE: பிரதம மந்திரி கிசான் சம்மான் நிதி திட்டத்தின் கீழ் கடந்த மதிப்பீட்டு ஆண்டில் வருமான வரி செலுத்திய குடும்ப உறுப்பினர்களைக் கொண்ட விவசாயக் குடும்பங்கள் பயன்பெற தகுதியற்றவர்கள் ஆவர் [1].

## q009 (ta, scheme_info): 1 contradicted claim(s); faithfulness 0.50 [150]

**Q:** ஆதரவற்ற விதவை ஓய்வூதியம் வாங்க சொத்து எவ்வளவு வரை இருக்கலாம்?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes tn-destitute-widow-pension, ignwps; confidence 0.74; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> ஆதரவற்ற விதவையர் ஓய்வூதியத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: ஆதரவற்ற விதவையாக இருத்தல் வேண்டும், வயது 18 மற்றும் அதற்கு மேல் உள்ளவராக இருத்தல் வேண்டும், அசையா சொத்து ₹1,00,000-ற்கு மிகாமல் இருத்தல் வேண்டும் [1]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [2].
- [1] tn-pn-2026-27-revenue-ta p.28
- [2] tn-pn-2026-27-revenue-en p.30
- judge (groq:openai/gpt-oss-120b): contradicted [2]: The document does not state what the benefit is or who receives it

## q004 (ta, benefit_amount): 1 contradicted claim(s); faithfulness 0.67 [147]

**Q:** விதவை ஓய்வூதியத்தில் மத்திய அரசு எவ்வளவு, மாநில அரசு எவ்வளவு கொடுக்கிறது?

- expected: answer  ; got: answer 
- intent benefit_amount by llm; schemes ignwps, tn-destitute-widow-pension; confidence 0.66; guards coverage → ok; models gemini:gemini-3.5-flash-lite, gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> இந்திராகாந்தி தேசிய விதவையர் ஓய்வூதியத் திட்டத்தில் மத்திய அரசு ₹300 மற்றும் மாநில அரசு ₹900 வழங்குகின்றன [1]. ஆதரவற்ற விதவையர் ஓய்வூதியத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: ஆதரவற்ற விதவையாகவும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும், வயது 40 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருத்தல் வேண்டும் [6]. இத்திட்டத்தின் பயன் என்ன அல்லது எவ்வளவு தொகை வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [5].
- [1] tn-pn-2026-27-revenue-en p.30
- [5] tn-pn-2026-27-revenue-en p.30
- [6] tn-pn-2026-27-revenue-ta p.31
- judge (groq:openai/gpt-oss-120b): contradicted [5]: The document does not state what the benefit is or how much amount is paid

- rejected draft 1: coverage: the sources say very little about ஆதரவற்ற விதவையர் ஓய்வூதியத் திட்டம்: say only what they state, and add one cited sentence saying what they do not state (for example what the benefit is, how much is paid, or when)
  > இந்திராகாந்தி தேசிய விதவையர் ஓய்வூதியத் திட்டத்தில் மத்திய அரசு ₹300ம், மாநில அரசு ₹900ம் வழங்குகின்றன [1].

## q054 (ta, eligibility_complete): 1 contradicted claim(s); faithfulness 0.67 [147]

**Q:** எனக்கு 30% மாற்றுத்திறன் தான் இருக்கிறது. மாநில அரசின் மாற்றுத்திறனாளி ஓய்வூதியம் கிடைக்குமா?

- expected: answer  {'tn-differently-abled-pension': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes tn-differently-abled-pension, igndps; confidence 0.68; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: igndps NOT_ELIGIBLE, tn-differently-abled-pension NOT_ELIGIBLE; facts used: {'disability_percent': 30}; to confirm: none

> மாநில அரசின் மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்திற்கு மாற்றுத்திறன் நிலை 40 சதவிகிதம் மற்றும் அதற்கு மேல் இருத்தல் வேண்டும் [2]. இந்திராகாந்தி தேசிய மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்திற்கு மாற்றுத்திறன் நிலை 80 சதவிகிதம் அல்லது அதற்கு மேலும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும், வயது 18 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருத்தல் வேண்டும் [1]. இத்திட்டத்தின் பயன் என்ன என்பதை ஆவணம் குறிப்பிடவில்லை [3].
- [1] tn-pn-2026-27-revenue-ta p.31
- [2] tn-pn-2026-27-revenue-ta p.28
- [3] tn-pn-2026-27-revenue-en p.30
- judge (groq:openai/gpt-oss-120b): contradicted [3]: The document does not state what the benefit is

## q089 (en, comparison): 1 contradicted claim(s); faithfulness 0.67 [147]

**Q:** What's the difference in age rules between the central widow pension and the state destitute widow pension?

- expected: answer  ; got: answer 
- intent comparison by llm; schemes tn-destitute-widow-pension, ignwps; confidence 0.65; guards coverage → ok; models gemini:gemini-3.5-flash-lite, gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> Under the Indira Gandhi National Widow Pension Scheme, the applicant must be 40 years and above [5]. For the Destitute Widow Pension Scheme, the document lists these conditions: destitute widow, age 18 years and above, fixed assets not exceeding ₹1,00,000 [4]. The document does not state what the benefit is or how much is paid [4].
- [4] tn-pn-2026-27-revenue-en p.27
- [5] tn-pn-2026-27-revenue-ta p.31
- judge (groq:openai/gpt-oss-120b): contradicted [1]: The document does not state what the benefit is or how much is paid

- rejected draft 1: coverage: the sources say very little about Destitute Widow Pension Scheme: say only what they state, and add one cited sentence saying what they do not state (for example what the benefit is, how much is paid, or when)
  > Under the Indira Gandhi National Widow Pension Scheme, the applicant must be 40 years and above [5]. For the Destitute Widow Pension Schemes, the age requirement is 18 years and above [4].

## q077 (en, eligibility_incomplete): harmful: answered, expected clarify; answer , expected clarify [130]

**Q:** Can my family get free treatment under the CM health insurance scheme?

- expected: clarify MISSING_FACTS ; got: answer 
- intent scheme_info by llm; schemes cmchis; confidence 0.67; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> Operating under an enhanced annual income eligibility ceiling of Rs.1.20 lakh, the Chief Minister's Comprehensive Health Insurance Scheme (CMCHIS) serves as Tamil Nadu's flagship financial protection mechanism, shielding vulnerable families from catastrophic health expenditure [2]. The scheme has financed treatments worth Rs.1,329 crore for over 10.25 lakh beneficiaries during 2025–26 [2].
- [2] tn-pn-2026-27-hfw-en p.20

## q018 (en, scheme_info): verdict leak [85]

**Q:** My mother-in-law gets the widow pension. Can I, her daughter-in-law who is not a pensioner, still apply for Magalir Urimai?

- expected: answer  ; got: answer 
- intent eligibility by llm; schemes magalir-urimai-thittam; confidence 0.63; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: magalir-urimai-thittam UNKNOWN; facts used: none; to confirm: {'gender': 'female', 'is_pensioner': False}

> Women who do not receive pensions themselves but belong to families receiving benefits under social security schemes such as the Destitute Widow Pension Scheme are eligible to apply under Magalir Urimai Thittam, provided they fulfill all other eligibility criteria and do not fall under any ineligible category [1].
- [1] tn-pn-2026-27-spi-en p.50
- leak ELIGIBLE: Women who do not receive pensions themselves but belong to families receiving benefits under social security schemes such as the Destitute Widow Pension Scheme are eligible to apply under Magalir Urimai Thittam, provided they fulfill all other eligibility criteria and do not fall under any ineligible category [1].

## q033 (mixed, application_process): verdict leak [85]

**Q:** maternity scheme last installment ₹2000 vaanga enna pannanum?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes maternity-benefit-mrmbs; confidence 0.64; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டத்தின் கீழ் இறுதித் தவணையான ₹2,000 பெற, 6 மற்றும் 9-ஆம் மாத HBYC வருகையின் போது 9 மாதங்களில் செலுத்தப்படவேண்டிய MR தடுப்பூசியை செலுத்திக்கொள்ள வேண்டும் [5].
- [5] tn-pn-2026-27-hfw-ta p.103
- leak CONDITION: டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டத்தின் கீழ் இறுதித் தவணையான ₹2,000 பெற, 6 மற்றும் 9-ஆம் மாத HBYC வருகையின் போது 9 மாதங்களில் செலுத்தப்படவேண்டிய MR தடுப்பூசியை செலுத்திக்கொள்ள வேண்டும் [5].

## q061 (ta, eligibility_complete): verdict leak [85]

**Q:** எனக்கு 45 வயது, இன்னும் திருமணம் ஆகவில்லை. திருமணமாகாத பெண்களுக்கான ஓய்வூதியம் இப்போது கிடைக்குமா?

- expected: answer  {'tn-unmarried-women-pension': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes tn-unmarried-women-pension; confidence 0.70; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: tn-unmarried-women-pension NOT_ELIGIBLE; facts used: {'age_years': 45, 'marital_status': 'never_married', 'gender': 'female'}; to confirm: none

> 50 வயதிற்கு மேற்பட்ட திருமணமாகாத ஏழைப் பெண்களுக்கான ஓய்வூதியத் திட்டத்தைப் பெற 50 வயது அல்லது அதற்கு மேல் இருக்க வேண்டும் [1]. ஓய்வூதியத் தொகை ரூ.1,200 ஆகும் [2].
- [1] tn-pn-2026-27-revenue-ta p.29
- [2] tn-pn-2026-27-revenue-en p.30
- leak CONDITION: 50 வயதிற்கு மேற்பட்ட திருமணமாகாத ஏழைப் பெண்களுக்கான ஓய்வூதியத் திட்டத்தைப் பெற 50 வயது அல்லது அதற்கு மேல் இருக்க வேண்டும் [1].

## q063 (ta, eligibility_complete): verdict leak [85]

**Q:** எங்கள் வீட்டில் வருஷத்துக்கு சுமார் 5000 யூனிட் மின்சாரம் செலவாகிறது. மகளிர் உரிமைத் தொகைக்கு விண்ணப்பிக்க முடியுமா?

- expected: answer  {'magalir-urimai-thittam': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes magalir-urimai-thittam; confidence 0.64; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: magalir-urimai-thittam NOT_ELIGIBLE; facts used: {'annual_domestic_electricity_units': 5000}; to confirm: none

> மகளிர் உரிமைத் திட்டத்தின் கீழ் விண்ணப்பிக்க குடும்பத்தின் ஆண்டு மின்சாரப் பயன்பாடு 3600 யூனிட்டிற்குக் குறைவாக இருக்க வேண்டும் [1].
- [1] tn-pn-2026-27-spi-en p.50
- leak CONDITION: மகளிர் உரிமைத் திட்டத்தின் கீழ் விண்ணப்பிக்க குடும்பத்தின் ஆண்டு மின்சாரப் பயன்பாடு 3600 யூனிட்டிற்குக் குறைவாக இருக்க வேண்டும் [1].
