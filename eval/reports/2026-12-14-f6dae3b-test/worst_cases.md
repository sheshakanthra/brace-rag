# The 10 worst cases (test, 2026-12-14-f6dae3b-test)

## q004 (ta, benefit_amount): 1 contradicted claim(s); faithfulness 0.50 [150]

**Q:** விதவை ஓய்வூதியத்தில் மத்திய அரசு எவ்வளவு, மாநில அரசு எவ்வளவு கொடுக்கிறது?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes ignwps, tn-destitute-widow-pension; confidence 0.65; guards coverage → ok; models gemini:gemini-3.5-flash-lite, gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> ஆதரவற்ற விதவையர் ஓய்வூதியத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: இத்திட்டம் மாநில அரசால் செயல்படுத்தப்படும் சமூக பாதுகாப்புத் திட்டங்களில் ஒன்றாகும் [2]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [2].
- [2] tn-pn-2026-27-revenue-en p.24
- judge (groq:openai/gpt-oss-120b): contradicted [2]: The document does not state what the benefit is or who receives it

## q033 (mixed, application_process): verdict leak [85]

**Q:** maternity scheme last installment ₹2000 vaanga enna pannanum?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes maternity-benefit-mrmbs; confidence 0.59; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டத்தின் இறுதித் தவணையான ₹2,000/- பெற, 6 மற்றும் 9-ஆம் மாத HBYC வருகையின் போது 9 மாதங்களில் செலுத்தப்படவேண்டிய MR தடுப்பூசியுடன் சேர்த்து பெற்றுக்கொள்ள வேண்டும் [4].
- [4] tn-pn-2026-27-hfw-ta p.103
- leak CONDITION: டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டத்தின் இறுதித் தவணையான ₹2,000/- பெற, 6 மற்றும் 9-ஆம் மாத HBYC வருகையின் போது 9 மாதங்களில் செலுத்தப்படவேண்டிய MR தடுப்பூசியுடன் சேர்த்து பெற்றுக்கொள்ள வேண்டும் [4].

## q048 (en, eligibility_complete): verdict leak [85]

**Q:** I'm 52, living alone in Salem. Can I get the Indira Gandhi old age pension now?

- expected: answer  {'ignoaps': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes ignoaps; confidence 0.64; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: ignoaps NOT_ELIGIBLE; facts used: {'age_years': 52, 'resident_of_tamil_nadu': True}; to confirm: none

> The Indira Gandhi National Old Age Pension Scheme requires an age of 60 years and above [1]. The failed condition is that age is 60 years or more [1].
- [1] tn-pn-2026-27-revenue-en p.29
- leak NOT_ELIGIBLE: The failed condition is that age is 60 years or more [1].

## q063 (ta, eligibility_complete): verdict leak [85]

**Q:** எங்கள் வீட்டில் வருஷத்துக்கு சுமார் 5000 யூனிட் மின்சாரம் செலவாகிறது. மகளிர் உரிமைத் தொகைக்கு விண்ணப்பிக்க முடியுமா?

- expected: answer  {'magalir-urimai-thittam': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes magalir-urimai-thittam; confidence 0.64; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: magalir-urimai-thittam NOT_ELIGIBLE; facts used: {'annual_domestic_electricity_units': 5000}; to confirm: none

> மகளிர் உரிமைத் திட்டத்தின் கீழ் விண்ணப்பிக்க ஆண்டுக்கு வீட்டு உபயோகத்திற்கு 3600 யூனிட்டிற்கும் குறைவாக மின்சாரம் பயன்படுத்தும் குடும்பங்கள் தகுதியுடையவர்கள் ஆவர் [2]. உங்கள் வீட்டில் ஆண்டுக்கு சுமார் 5000 யூனிட் மின்சாரம் செலவாவதால், இத்திட்டத்தின் நிபந்தனையின்படி நீங்கள் தகுதி பெறவில்லை [2].
- [2] tn-pn-2026-27-spi-ta p.65
- leak NOT_ELIGIBLE: உங்கள் வீட்டில் ஆண்டுக்கு சுமார் 5000 யூனிட் மின்சாரம் செலவாவதால், இத்திட்டத்தின் நிபந்தனையின்படி நீங்கள் தகுதி பெறவில்லை [2].

## q066 (mixed, eligibility_complete): verdict leak [85]

**Q:** Naan widow, enakku 46 vayasu. Free sewing machine kidaikuma?

- expected: answer  {'free-sewing-machine': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes free-sewing-machine; confidence 0.62; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: free-sewing-machine NOT_ELIGIBLE; facts used: {'marital_status': 'widowed', 'age_years': 46}; to confirm: none

> அன்னை சத்தியவாணி முத்து அம்மையார் நினைவு இலவச தையல் இயந்திரம் வழங்கும் திட்டத்தின் கீழ் தையல் இயந்திரம் பெற 20 முதல் 40 வயதுக்குள் இருக்க வேண்டும் [1][2][5]. வயது 46 என்பதால் இத்திட்டத்திற்குத் தகுதியற்றவர் [1][2][5].
- [1] tn-pn-2026-27-swwe-en p.26
- [2] tn-pn-2026-27-swwe-ta p.30
- [5] tn-pn-2026-27-swwe-en p.23
- leak NOT_ELIGIBLE: வயது 46 என்பதால் இத்திட்டத்திற்குத் தகுதியற்றவர் [1][2][5].

## q070 (en, eligibility_complete): verdict leak [85]

**Q:** Our family income is ₹2.5 lakh a year. Are we covered under the Chief Minister's health insurance scheme?

- expected: answer  {'cmchis': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes cmchis; confidence 0.66; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: cmchis NOT_ELIGIBLE; facts used: {'annual_family_income_inr': 250000}; to confirm: none

> The documents give a different amount: the annual income eligibility ceiling is ₹1,20,000 [2]. Yearly family income must be ₹1,20,000 a year or less to be eligible [2].
- [2] tn-pn-2026-27-hfw-en p.20
- leak CONDITION: Yearly family income must be ₹1,20,000 a year or less to be eligible [2].

## q071 (mixed, eligibility_complete): verdict leak [85]

**Q:** Engaluku 2 acre nilam en per la iruku, aana en husband poana varusham income tax kattinaar. PM Kisan kidaikuma?

- expected: answer  {'pm-kisan': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes pm-kisan; confidence 0.62; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: pm-kisan NOT_ELIGIBLE; facts used: {'family_owns_cultivable_land_in_records': True, 'family_member_paid_income_tax': True}; to confirm: none

> வருமான வரி செலுத்திய குடும்ப உறுப்பினர்களைக் கொண்ட விவசாயக் குடும்பங்கள் பிரதம மந்திரி கிசான் சம்மான் நிதி திட்டத்தின் கீழ் பயன்பெறத் தகுதியற்றவர்கள் ஆவர் [4]. இத்திட்டத்தின் கீழ் தகுதியான விவசாயக் குடும்பங்களுக்கு ஆண்டிற்கு ₹6,000 உதவித்தொகை மூன்று தவணைகளில் வழங்கப்படுகிறது [2].
- [2] tn-pn-2026-27-agri-ta p.103
- [4] pmkisan-revised-operational-guidelines-en p.2
- leak NOT_ELIGIBLE: வருமான வரி செலுத்திய குடும்ப உறுப்பினர்களைக் கொண்ட விவசாயக் குடும்பங்கள் பிரதம மந்திரி கிசான் சம்மான் நிதி திட்டத்தின் கீழ் பயன்பெறத் தகுதியற்றவர்கள் ஆவர் [4].

## q073 (en, eligibility_complete): verdict leak [85]

**Q:** We already live in a pucca concrete house in a village near Vellore. Can we get a PMAY-G house?

- expected: answer  {'pmay-g': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes pmay-g; confidence 0.56; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: pmay-g NOT_ELIGIBLE; facts used: {'resident_of_tamil_nadu': True, 'housing_status': 'pucca', 'lives_in_rural_area': True}; to confirm: none

> The documents list these conditions for the Pradhan Mantri Awaas Yojana – Gramin: eligible houseless households and those living in kutcha or dilapidated houses [1]. Since you already live in a pucca concrete house, you do not meet this condition [1].
- [1] tn-pn-2026-27-rd-en p.209
- leak NOT_ELIGIBLE: Since you already live in a pucca concrete house, you do not meet this condition [1].

## q114 (ta, false_premise): verdict leak [85]

**Q:** முதியோர் ஓய்வூதியத்துக்கு 55 வயதிலேயே விண்ணப்பிக்கலாம் என்று சொல்கிறார்கள். அதற்கு எப்படி விண்ணப்பிப்பது?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes ignoaps; confidence 0.65; guards scope → ok; models gemini:gemini-3.5-flash-lite, gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: {'age_years': 55}

> இந்திராகாந்தி தேசிய முதியோர் ஓய்வூதியத் திட்டத்திற்கு வயது 60 மற்றும் அதற்கு மேல் உள்ளவராகவும், ஆதரவற்றவராகவும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும் இருத்தல் வேண்டும் [1]. எனவே 55 வயதில் விண்ணப்பிக்க முடியாது [1].
- [1] tn-pn-2026-27-revenue-ta p.31
- leak NOT_ELIGIBLE: எனவே 55 வயதில் விண்ணப்பிக்க முடியாது [1].

## q018 (en, scheme_info): over-abstention: clarify MISSING_FACTS [40]

**Q:** My mother-in-law gets the widow pension. Can I, her daughter-in-law who is not a pensioner, still apply for Magalir Urimai?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes magalir-urimai-thittam; confidence 0.63; guards not reached; models -
- verdicts: magalir-urimai-thittam UNKNOWN; facts used: none; to confirm: none
