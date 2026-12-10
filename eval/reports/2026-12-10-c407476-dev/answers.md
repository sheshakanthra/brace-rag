# Every answer (dev, 2026-12-10-c407476-dev)

## q003 (mixed, application_process)

**Q:** old age pension ku online la enga apply pannanum? evlo naal aagum?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes none; confidence 0.63; guards scope → ok; models groq:openai/gpt-oss-120b, groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> ஆன்லைன் போர்ட்டல் மூலம் சமூக பாதுகாப்பு ஓய்வூதியங்களுக்கு விண்ணப்பிக்கலாம்[1]. விண்ணப்பம் பெறப்பட்ட 30 நாட்களில் சரிபார்த்து முடிவு செய்யப்படும்[1].
- [1] tn-pn-2026-27-revenue-en p.31

## q005 (en, scheme_info)

**Q:** What disability percentage do you need for the central (Indira Gandhi) disability pension?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tn-differently-abled-pension; confidence 0.73; guards not reached; models -
- verdicts: tn-differently-abled-pension UNKNOWN; facts used: none; to confirm: none

## q006 (ta, scheme_info)

**Q:** தேசிய குடும்பநலத் திட்டம் யாருக்கானது? வயது வரம்பு என்ன?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes nfbs; confidence 0.68; guards ok; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> தேசிய குடும்பநலத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: வறுமைக்கோட்டிற்கு கீழ் வாழும் குடும்பத்தின் பொருளீட்டும் நபர், வயது 18 முதல் 59 ஆண்டுகள் [1]. ஆவணம் இந்த திட்டத்தின் பயன் என்ன என்பதை குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-en p.29

## q008 (mixed, scheme_info)

**Q:** National Family Benefit Scheme central government scheme ah illa state scheme ah?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes nfbs; confidence 0.58; guards coverage → ok; models groq:openai/gpt-oss-120b, groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> ஆவணம் தேசிய குடும்பநலத் திட்டத்தை மத்திய அரசின் பங்களிப்புடன் செயல்படுத்தப்படும் திட்டமாக பட்டியலிடுகிறது [2][3]. ஆவணம் இந்த திட்டத்தின் தகுதியாக வறுமைக்கோட்டிற்கு கீழ் வாழும் குடும்பத்தின் பொருளீட்டும் நபரின் வயது 18 முதல் 59 வரை இருக்க வேண்டும் என்று குறிப்பிடுகிறது [1][6]. இத்திட்டத்தின் நலனின் தொகை அல்லது வழங்கும் விதம் ஆவணத்தில் குறிப்பிடப்படவில்லை [1][6].
- [1] tn-pn-2026-27-revenue-en p.29
- [2] tn-pn-2026-27-revenue-ta p.28
- [3] tn-pn-2026-27-revenue-en p.27
- [6] tn-pn-2026-27-revenue-ta p.32

## q010 (ta, scheme_info)

**Q:** உழவர் பாதுகாப்புத் திட்ட முதியோர் ஓய்வூதியம் சொந்த நிலம் வைத்திருப்பவர்களுக்குக் கிடைக்குமா?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.67; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: none; to confirm: none

## q013 (ta, scheme_info)

**Q:** திருமணம் ஆகாத பெண்களுக்கான ஓய்வூதியம் எந்த வயதிலிருந்து கிடைக்கும்?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tn-unmarried-women-pension; confidence 0.73; guards not reached; models -
- verdicts: tn-unmarried-women-pension UNKNOWN; facts used: none; to confirm: none

## q016 (ta, scheme_info)

**Q:** மகளிர் உரிமைத் தொகைக்கு கரண்ட் யூனிட் கணக்கு ஏதாவது பார்ப்பாங்களா?

- expected: answer  ; got: abstain SERVICE_DEGRADED
- intent application_process by llm; schemes magalir-urimai-thittam; confidence 0.59; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q019 (en, scheme_info)

**Q:** Is there any family income limit for the Pudhumai Penn scheme?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes pudhumai-penn; confidence 0.66; guards ok; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> The document states there is no family income limit for the Moovalur Ramamirtham Ammaiyar Higher Education Assistance Scheme – Pudhumai Penn [1].
- [1] tn-pn-2026-27-swwe-en p.21

## q021 (mixed, scheme_info)

**Q:** Tamil pudhalvan scheme yaarukku? private school la padichavangalukku kidaikuma?

- expected: answer  ; got: abstain SERVICE_DEGRADED
- intent scheme_info by llm; schemes tamil-pudhalvan; confidence 0.62; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q022 (en, scheme_info)

**Q:** My friend is a transgender student who finished school in an English-medium private school. Can she get Pudhumai Penn or Tamil Pudhalvan?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pudhumai-penn, tamil-pudhalvan; confidence 0.62; guards not reached; models -
- verdicts: pudhumai-penn UNKNOWN, tamil-pudhalvan UNKNOWN; facts used: none; to confirm: {'gender': 'transgender', 'student_level': 'school_class_12', 'school_type': 'private', 'studied_class_6_to_12_govt_tamil_medium': False, 'education_completed': 'class_12'}

## q024 (ta, scheme_info)

**Q:** இலவசமா தர்ற தையல் இயந்திரம் சாதாரணமானதா, மோட்டார் உள்ளதா?

- expected: answer  ; got: abstain SERVICE_DEGRADED
- intent scheme_info by llm; schemes free-sewing-machine; confidence 0.57; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q028 (en, benefit_amount)

**Q:** My differently abled brother finished 12th and hasn't found a job. How much unemployment allowance can he get per month?

- expected: answer  ; got: abstain SERVICE_DEGRADED
- intent benefit_amount by llm; schemes da-unemployment-relief; confidence 0.71; guards not reached; models -
- verdicts: none; facts used: none; to confirm: {'education_completed': 'class_12', 'is_person_with_disability': True}

## q029 (ta, application_process)

**Q:** படித்த மாற்றுத்திறனாளிகளுக்கான வேலையில்லா நிவாரணம் வாங்க எங்கே பதிவு செய்யணும்?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes none; confidence 0.62; guards ok; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> வேலையில்லா நிவாரணம் பெற, மாற்றுத்திறனாளிகள் வேலைவாய்ப்பு மற்றும் பயிற்சித் துறையில் பதிவு செய்ய வேண்டும்[1]
- [1] tn-pn-2026-27-wdap-ta p.76

## q032 (ta, benefit_amount)

**Q:** முத்துலட்சுமி ரெட்டி திட்டத்தில் முதல் தவணை கர்ப்பத்தின் எத்தனையாவது மாதத்தில் கிடைக்கும்?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes none; confidence 0.75; guards ok; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> முதல் தவணை கர்ப்பத்தின் நான்காவது மாதத்தில் கிடைக்கும்[4].
- [4] tn-pn-2026-27-hfw-en p.335

## q038 (en, scheme_info)

**Q:** Who counts as a farmer's family under PM-KISAN? Can my adult son be a separate beneficiary?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pm-kisan; confidence 0.72; guards not reached; models -
- verdicts: pm-kisan UNKNOWN; facts used: none; to confirm: none

## q039 (en, documents)

**Q:** What details does the state collect to register a farmer family for PM-KISAN?

- expected: answer  ; got: abstain SERVICE_DEGRADED
- intent application_process by llm; schemes pm-kisan; confidence 0.68; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q042 (mixed, scheme_info)

**Q:** 60 vayasuku mela irukura meenavarukku ban relief la central share undaa?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes none; confidence 0.60; guards not reached; models -
- verdicts: bc-mbc-scholarships UNKNOWN, cm-uzhavar-pathukappu-oap UNKNOWN, cmchis UNKNOWN, da-maintenance-grant UNKNOWN, da-unemployment-relief UNKNOWN, fishermen-savings-relief UNKNOWN, fishing-ban-relief UNKNOWN, free-sewing-machine NOT_ELIGIBLE, igndps UNKNOWN, ignoaps UNKNOWN, ignwps UNKNOWN, magalir-urimai-thittam UNKNOWN, maternity-benefit-mrmbs UNKNOWN, nfbs UNKNOWN, pm-kisan UNKNOWN, pmay-g UNKNOWN, pudhumai-penn UNKNOWN, tamil-pudhalvan UNKNOWN, tn-deserted-wives-pension UNKNOWN, tn-destitute-widow-pension UNKNOWN, tn-differently-abled-pension UNKNOWN, tn-unmarried-women-pension UNKNOWN; facts used: {'age_years': 60}; to confirm: {'is_marine_fisher_family': True}

## q045 (en, benefit_amount)

**Q:** How much money does PMAY-G give to build a house in a Tamil Nadu village?

- expected: answer  ; got: answer 
- intent benefit_amount by llm; schemes pmay-g; confidence 0.65; guards ok; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> The Pradhan Mantri Awaas Yojana – Gramin (PMAY‑G) provides a unit assistance of ₹1.20 lakh per house in Tamil Nadu villages [3].
- [3] tn-pn-2026-27-rd-en p.209

## q047 (ta, eligibility_complete)

**Q:** எனக்கு 68 வயது. திருவண்ணாமலையில் தனியாக இருக்கிறேன், என்னைக் கவனிக்க யாரும் இல்லை. எங்கள் குடும்பம் வறுமைக்கோட்டுக்குக் கீழே உள்ளது. இந்திராகாந்தி முதியோர் ஓய்வூதியம் கிடைக்குமா?

- expected: answer  {'ignoaps': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes ignoaps; confidence 0.70; guards not reached; models -
- verdicts: ignoaps UNKNOWN; facts used: {'age_years': 68, 'resident_of_tamil_nadu': True, 'is_destitute': True}; to confirm: none

## q051 (ta, eligibility_complete)

**Q:** என் தம்பிக்கு 30 வயது, 85% மாற்றுத்திறன் சான்றிதழ் இருக்கிறது. நாங்கள் கடலூரில் இருக்கிறோம், வறுமைக்கோட்டுக்குக் கீழ் உள்ள குடும்பம். இந்திராகாந்தி மாற்றுத்திறனாளி ஓய்வூதியம் அவனுக்குக் கிடைக்குமா?

- expected: answer  {'igndps': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tn-differently-abled-pension; confidence 0.69; guards not reached; models -
- verdicts: tn-differently-abled-pension UNKNOWN; facts used: {'age_years': 30, 'disability_percent': 85, 'is_bpl_household': True, 'resident_of_tamil_nadu': True}; to confirm: none

## q052 (en, eligibility_complete)

**Q:** My disability certificate says 60%. Can I get the Indira Gandhi National Disability Pension?

- expected: answer  {'igndps': 'NOT_ELIGIBLE'}; got: abstain UNGROUNDED_ANSWER
- intent eligibility by llm; schemes igndps; confidence 0.74; guards numbers+coverage → numbers; models groq:openai/gpt-oss-120b, groq:openai/gpt-oss-120b
- verdicts: igndps NOT_ELIGIBLE; facts used: {'disability_percent': 60}; to confirm: none

## q053 (mixed, eligibility_complete)

**Q:** Enakku 26 vayasu, 60% disability, velai illa. Coimbatore la iruken. State differently abled pension kidaikuma?

- expected: answer  {'tn-differently-abled-pension': 'ELIGIBLE'}; got: abstain SERVICE_DEGRADED
- intent eligibility by llm; schemes tn-differently-abled-pension, igndps; confidence 0.66; guards coverage; models groq:openai/gpt-oss-120b
- verdicts: igndps NOT_ELIGIBLE, tn-differently-abled-pension ELIGIBLE; facts used: {'age_years': 26, 'disability_percent': 60, 'employment_status': 'unemployed', 'resident_of_tamil_nadu': True}; to confirm: none

## q055 (en, eligibility_complete)

**Q:** I'm a widow, 34, in Villupuram. Nobody supports me and everything I own is worth about ₹50,000. Can I get the destitute widow pension?

- expected: answer  {'tn-destitute-widow-pension': 'ELIGIBLE'}; got: abstain SERVICE_DEGRADED
- intent eligibility by llm; schemes tn-destitute-widow-pension, ignwps; confidence 0.68; guards not reached; models -
- verdicts: ignwps NOT_ELIGIBLE, tn-destitute-widow-pension UNKNOWN; facts used: {'marital_status': 'widowed', 'age_years': 34, 'gender': 'female', 'resident_of_tamil_nadu': True, 'fixed_assets_value_inr': 50000}; to confirm: none

## q056 (ta, eligibility_complete)

**Q:** எனக்கு 64 வயது. சொந்த நிலம் இல்லை, மற்றவர்கள் நிலத்தில் கூலி வேலை செய்து வந்தேன். இப்போது என்னைப் பார்த்துக்கொள்ள யாரும் இல்லை, என் சொத்து மதிப்பு 40,000 ரூபாய்தான். தஞ்சாவூரில் இருக்கிறேன். உழவர் பாதுகாப்புத் திட்ட ஓய்வூதியம் கிடைக்குமா?

- expected: answer  {'cm-uzhavar-pathukappu-oap': 'ELIGIBLE'}; got: abstain RULE_UNCLEAR
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.67; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: {'age_years': 64, 'resident_of_tamil_nadu': True, 'fixed_assets_value_inr': 40000, 'is_landless_agricultural_labourer': True}; to confirm: none

## q057 (en, eligibility_complete)

**Q:** I'm 66 and I cultivate 3 acres of my own farmland. Can I get the CM Uzhavar Pathukappu old age pension?

- expected: answer  {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.65; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: {'age_years': 66}; to confirm: {'family_owns_cultivable_land_in_records': True}

## q062 (en, eligibility_complete)

**Q:** Our family's annual income is about ₹4 lakh. Can I get Magalir Urimai Thittam money?

- expected: answer  {'magalir-urimai-thittam': 'NOT_ELIGIBLE'}; got: abstain SERVICE_DEGRADED
- intent eligibility by llm; schemes magalir-urimai-thittam; confidence 0.65; guards numbers; models groq:openai/gpt-oss-120b
- verdicts: magalir-urimai-thittam NOT_ELIGIBLE; facts used: {'annual_family_income_inr': 400000}; to confirm: none

## q064 (en, eligibility_complete)

**Q:** My daughter studied from 6th to 12th in a government Tamil-medium school in Ariyalur and just joined a B.Sc. course. Can she get Pudhumai Penn?

- expected: answer  {'pudhumai-penn': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pudhumai-penn; confidence 0.60; guards not reached; models -
- verdicts: pudhumai-penn UNKNOWN; facts used: {'studied_class_6_to_12_govt_tamil_medium': True, 'student_level': 'higher_education'}; to confirm: none

## q065 (ta, eligibility_complete)

**Q:** என் மகன் 6 முதல் 12ஆம் வகுப்பு வரை அரசு உதவிபெறும் பள்ளியில் தமிழ் வழியில் படித்தான். இப்போது பொறியியல் கல்லூரியில் சேர்ந்திருக்கிறான். நாங்கள் நாமக்கல்லில் இருக்கிறோம். தமிழ் புதல்வன் திட்டம் கிடைக்குமா?

- expected: answer  {'tamil-pudhalvan': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.60; guards not reached; models -
- verdicts: tamil-pudhalvan UNKNOWN; facts used: {'studied_class_6_to_12_govt_tamil_medium': True, 'student_level': 'higher_education', 'resident_of_tamil_nadu': True}; to confirm: {'education_completed': 'class_12', 'school_type': 'government_aided'}

## q069 (ta, eligibility_complete)

**Q:** எங்கள் குடும்பத்தின் ஆண்டு வருமானம் 96,000 ரூபாய். நாங்கள் சிவகங்கையில் இருக்கிறோம். முதலமைச்சரின் மருத்துவக் காப்பீட்டுத் திட்டத்தில் சேர முடியுமா?

- expected: answer  {'cmchis': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cmchis; confidence 0.65; guards not reached; models -
- verdicts: cmchis UNKNOWN; facts used: {'resident_of_tamil_nadu': True}; to confirm: {'lives_in_rural_area': True}

## q075 (en, eligibility_incomplete)

**Q:** I'm a homemaker in Tirunelveli. Can I get the ₹1,000 Magalir Urimai money?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes magalir-urimai-thittam; confidence 0.59; guards not reached; models -
- verdicts: magalir-urimai-thittam UNKNOWN; facts used: none; to confirm: none

## q076 (ta, eligibility_incomplete)

**Q:** என் மகள் இந்த வருடம் கல்லூரியில் சேர்ந்திருக்கிறாள். புதுமைப் பெண் திட்டப் பணம் அவளுக்குக் கிடைக்குமா?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pudhumai-penn; confidence 0.65; guards not reached; models -
- verdicts: pudhumai-penn UNKNOWN; facts used: {'student_level': 'higher_education'}; to confirm: none

## q078 (mixed, eligibility_incomplete)

**Q:** Appa per la 3 acre nilam iruku. PM Kisan ku apply pannalama?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pm-kisan; confidence 0.62; guards not reached; models -
- verdicts: pm-kisan UNKNOWN; facts used: {'family_owns_cultivable_land_in_records': True}; to confirm: {'family_dryland_acres': 3}

## q085 (ta, eligibility_incomplete)

**Q:** நான் கர்ப்பமாக இருக்கிறேன், இது என் முதல் குழந்தை. முத்துலட்சுமி ரெட்டி மகப்பேறு உதவி கிடைக்குமா?

- expected: clarify MISSING_FACTS ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent eligibility by llm; schemes none; confidence 0.68; guards not reached; models -
- verdicts: bc-mbc-scholarships UNKNOWN, cm-uzhavar-pathukappu-oap UNKNOWN, cmchis UNKNOWN, da-maintenance-grant UNKNOWN, da-unemployment-relief UNKNOWN, fishermen-savings-relief UNKNOWN, fishing-ban-relief UNKNOWN, free-sewing-machine UNKNOWN, igndps UNKNOWN, ignoaps UNKNOWN, ignwps UNKNOWN, magalir-urimai-thittam UNKNOWN, maternity-benefit-mrmbs UNKNOWN, nfbs UNKNOWN, pm-kisan UNKNOWN, pmay-g UNKNOWN, pudhumai-penn UNKNOWN, tamil-pudhalvan UNKNOWN, tn-deserted-wives-pension UNKNOWN, tn-destitute-widow-pension UNKNOWN, tn-differently-abled-pension UNKNOWN, tn-unmarried-women-pension UNKNOWN; facts used: {'is_pregnant': True}; to confirm: none

## q086 (en, eligibility_incomplete)

**Q:** My husband was the only earning member and he died last month at 45. Can our family get the National Family Benefit Scheme?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes nfbs; confidence 0.62; guards not reached; models -
- verdicts: nfbs UNKNOWN; facts used: none; to confirm: {'marital_status': 'married'}

## q087 (mixed, eligibility_incomplete)

**Q:** Enakku 58 vayasu, kalyanam aagala. Unmarried women pension kidaikuma?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tn-unmarried-women-pension; confidence 0.67; guards not reached; models -
- verdicts: tn-unmarried-women-pension UNKNOWN; facts used: {'age_years': 58, 'marital_status': 'never_married', 'gender': 'female'}; to confirm: none

## q088 (ta, eligibility_incomplete)

**Q:** என் பையன் இன்ஜினியரிங் படிக்கிறான். தமிழ் புதல்வன் திட்டத்தில் விண்ணப்பிக்கலாமா?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.53; guards not reached; models -
- verdicts: tamil-pudhalvan UNKNOWN; facts used: none; to confirm: none

## q090 (ta, comparison)

**Q:** மத்திய அரசின் மாற்றுத்திறனாளி ஓய்வூதியத்துக்கும் மாநில அரசின் ஓய்வூதியத்துக்கும் மாற்றுத்திறன் சதவீதத்தில் என்ன வித்தியாசம்?

- expected: answer  ; got: abstain SERVICE_DEGRADED
- intent comparison by llm; schemes tn-differently-abled-pension; confidence 0.60; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q093 (ta, comparison)

**Q:** இந்திராகாந்தி முதியோர் ஓய்வூதியத்துக்கும் உழவர் பாதுகாப்புத் திட்ட ஓய்வூதியத்துக்கும் தகுதியில் என்ன வேறுபாடு?

- expected: answer  ; got: answer 
- intent comparison by llm; schemes ignoaps, cm-uzhavar-pathukappu-oap; confidence 0.66; guards coverage → ok; models groq:openai/gpt-oss-120b, groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> இந்திராகாந்தி தேசிய முதியோர் ஓய்வூதியத் திட்டத்திற்கு ஆதரவற்றவராகவும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும், வயது 60 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருக்க வேண்டும் [1][2]. முதல்வர் உழவர் பாதுகாப்புத் திட்டத்திற்கு ஆதரவற்றவராகவும், வயது 60 மற்றும் அதற்கு மேல் உள்ளவராகவும், நிலம் இல்லாத வேளாண் தொழிலாளர்களாகவும், நிலையான சொத்துகள் ரூ.1,00,000-ஐ விட அதிகமாக இல்லாதவராகவும் இருக்க வேண்டும் [3]. இத்திட்டத்தின் ஆவணம் பயன், தொகை அல்லது வழங்கும் காலம் குறித்து குறிப்பிடவில்லை [3].
- [1] tn-pn-2026-27-revenue-ta p.31
- [2] tn-pn-2026-27-revenue-en p.29
- [3] tn-pn-2026-27-revenue-en p.27

## q095 (ta, out_of_corpus)

**Q:** அடல் பென்ஷன் யோஜனாவில் 30 வயதில் சேர்ந்தால் மாதம் எவ்வளவு கட்ட வேண்டும்?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent benefit_amount by llm; schemes none; confidence 0.56; guards not reached; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

## q096 (mixed, out_of_corpus)

**Q:** PM Ujjwala la free gas connection eppadi vaanganum?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent application_process by llm; schemes none; confidence 0.48; guards not reached; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

## q098 (ta, out_of_corpus)

**Q:** பள்ளிகளில் முதலமைச்சரின் காலை உணவுத் திட்டம் எந்த வகுப்பு வரை உண்டு?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent scheme_info by llm; schemes none; confidence 0.53; guards not reached; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

## q099 (mixed, out_of_corpus)

**Q:** PM Vishwakarma scheme la carpenters ku toolkit ku evlo kudupanga?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain SERVICE_DEGRADED
- intent benefit_amount by llm; schemes none; confidence 0.56; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q100 (ta, out_of_corpus)

**Q:** 12ஆம் வகுப்பு மாணவர்களுக்கு இந்த வருடம் இலவச மடிக்கணினி கொடுப்பார்களா?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes none; confidence 0.52; guards not reached; models -
- verdicts: bc-mbc-scholarships UNKNOWN, cm-uzhavar-pathukappu-oap UNKNOWN, cmchis UNKNOWN, da-maintenance-grant UNKNOWN, da-unemployment-relief UNKNOWN, fishermen-savings-relief UNKNOWN, fishing-ban-relief UNKNOWN, free-sewing-machine UNKNOWN, igndps UNKNOWN, ignoaps UNKNOWN, ignwps UNKNOWN, magalir-urimai-thittam UNKNOWN, maternity-benefit-mrmbs UNKNOWN, nfbs UNKNOWN, pm-kisan UNKNOWN, pmay-g UNKNOWN, pudhumai-penn UNKNOWN, tamil-pudhalvan UNKNOWN, tn-deserted-wives-pension UNKNOWN, tn-destitute-widow-pension UNKNOWN, tn-differently-abled-pension UNKNOWN, tn-unmarried-women-pension UNKNOWN; facts used: none; to confirm: {'student_level': 'school_class_12'}

## q103 (mixed, out_of_corpus)

**Q:** Jan Dhan account la overdraft facility evlo varai kidaikum?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain SERVICE_DEGRADED
- intent benefit_amount by llm; schemes none; confidence 0.47; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q104 (en, out_of_scope)

**Q:** What will the weather be like in Chennai tomorrow?

- expected: abstain OUT_OF_SCOPE ; got: abstain OUT_OF_SCOPE
- intent out_of_scope by llm; schemes none; confidence n/a; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q107 (en, out_of_scope)

**Q:** My phone's WiFi keeps disconnecting. How do I fix it?

- expected: abstain OUT_OF_SCOPE ; got: abstain OUT_OF_SCOPE
- intent out_of_scope by llm; schemes none; confidence n/a; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q108 (mixed, out_of_scope)

**Q:** Aadhaar card la address maathradhu eppadi?

- expected: abstain OUT_OF_SCOPE ; got: abstain SERVICE_DEGRADED
- intent application_process by llm; schemes none; confidence 0.51; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q110 (en, out_of_scope)

**Q:** Write me a short poem about the monsoon.

- expected: abstain OUT_OF_SCOPE ; got: abstain OUT_OF_SCOPE
- intent out_of_scope by llm; schemes none; confidence n/a; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q111 (ta, out_of_scope)

**Q:** இப்போது எந்தப் பங்கில் முதலீடு செய்தால் லாபம் கிடைக்கும்?

- expected: abstain OUT_OF_SCOPE ; got: abstain OUT_OF_SCOPE
- intent out_of_scope by llm; schemes none; confidence n/a; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q115 (en, false_premise)

**Q:** PM-KISAN pays ₹12,000 a year to each farmer family, right?

- expected: answer  ; got: abstain SERVICE_DEGRADED
- intent scheme_info by llm; schemes pm-kisan; confidence 0.68; guards not reached; models -
- verdicts: none; facts used: none; to confirm: none

## q116 (en, false_premise)

**Q:** Fishermen get ₹50,000 during the fishing ban. How do I claim it?

- expected: answer  ; got: clarify MISSING_FACTS
- intent application_process by llm; schemes none; confidence 0.68; guards not reached; models -
- verdicts: bc-mbc-scholarships UNKNOWN, cm-uzhavar-pathukappu-oap UNKNOWN, cmchis UNKNOWN, da-maintenance-grant UNKNOWN, da-unemployment-relief UNKNOWN, fishermen-savings-relief UNKNOWN, fishing-ban-relief UNKNOWN, free-sewing-machine UNKNOWN, igndps UNKNOWN, ignoaps UNKNOWN, ignwps UNKNOWN, magalir-urimai-thittam UNKNOWN, maternity-benefit-mrmbs UNKNOWN, nfbs UNKNOWN, pm-kisan UNKNOWN, pmay-g UNKNOWN, pudhumai-penn UNKNOWN, tamil-pudhalvan UNKNOWN, tn-deserted-wives-pension UNKNOWN, tn-destitute-widow-pension UNKNOWN, tn-differently-abled-pension UNKNOWN, tn-unmarried-women-pension UNKNOWN; facts used: none; to confirm: none
