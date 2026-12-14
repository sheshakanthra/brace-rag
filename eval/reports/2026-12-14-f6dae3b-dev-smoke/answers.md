# Every answer (dev, 2026-12-14-f6dae3b-dev-smoke)

## q005 (en, scheme_info)

**Q:** What disability percentage do you need for the central (Indira Gandhi) disability pension?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes igndps; confidence 0.77; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The document lists these conditions for the Indira Gandhi National Disability Pension Scheme: disability level of 80% and above, belonging to the below poverty line, and age of 18 years and above [1]. The document does not state what the benefit is or who receives it [1].
- [1] tn-pn-2026-27-revenue-en p.29

## q010 (ta, scheme_info)

**Q:** உழவர் பாதுகாப்புத் திட்ட முதியோர் ஓய்வூதியம் சொந்த நிலம் வைத்திருப்பவர்களுக்குக் கிடைக்குமா?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.67; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> முதலமைச்சரின் உழவர் பாதுகாப்பு திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: நிலமற்ற விவசாயத் தொழிலாளியாக இருத்தல் வேண்டும் [1]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-ta p.28
- judge (groq:openai/gpt-oss-120b): contradicted [1]: இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை

## q013 (ta, scheme_info)

**Q:** திருமணம் ஆகாத பெண்களுக்கான ஓய்வூதியம் எந்த வயதிலிருந்து கிடைக்கும்?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes tn-unmarried-women-pension; confidence 0.75; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> 50 வயதிற்கு மேற்பட்ட திருமணமாகாத ஏழைப் பெண்களுக்கான ஓய்வூதியத் திட்டத்தின் கீழ் ஓய்வூதியம் பெற 50 வயது மற்றும் அதற்கு மேல் இருத்தல் வேண்டும் [1].
- [1] tn-pn-2026-27-revenue-ta p.29

## q022 (en, scheme_info)

**Q:** My friend is a transgender student who finished school in an English-medium private school. Can she get Pudhumai Penn or Tamil Pudhalvan?

- expected: answer  ; got: answer 
- intent eligibility by llm; schemes pudhumai-penn, tamil-pudhalvan; confidence 0.65; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: pudhumai-penn UNKNOWN, tamil-pudhalvan UNKNOWN; facts used: none; to confirm: {'gender': 'transgender', 'student_level': 'higher_education', 'school_type': 'private'}

> Higher Education Assistance under the Pudhumai Penn and Tamil Pudhalvan Schemes have been extended to transgender students for pursuing higher education [1]. The eligibility criteria for the schemes are relaxed to include transgender who have completed schooling from private schools and non-Tamil medium [1].
- [1] tn-pn-2026-27-swwe-en p.55

## q038 (en, scheme_info)

**Q:** Who counts as a farmer's family under PM-KISAN? Can my adult son be a separate beneficiary?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes pm-kisan; confidence 0.72; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> A landholder farmer's family is defined as a family comprising husband, wife and minor children who own cultivable land [1]. The sources do not state if an adult son can be a separate beneficiary [1].
- [1] pmkisan-revised-operational-guidelines-en p.1

## q042 (mixed, scheme_info)

**Q:** 60 vayasuku mela irukura meenavarukku ban relief la central share undaa?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes fishing-ban-relief; confidence 0.68; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: {'age_years': 60}; to confirm: {'is_marine_fisher_family': True}

> 60 வயதிற்கு மேற்பட்ட மீனவர்களுக்கான நிவாரணத் தொகை முழுவதும் மாநில அரசால் ஏற்கப்படுகிறது [1].
- [1] tn-pn-2026-27-fisheries-en p.25

## q047 (ta, eligibility_complete)

**Q:** எனக்கு 68 வயது. திருவண்ணாமலையில் தனியாக இருக்கிறேன், என்னைக் கவனிக்க யாரும் இல்லை. எங்கள் குடும்பம் வறுமைக்கோட்டுக்குக் கீழே உள்ளது. இந்திராகாந்தி முதியோர் ஓய்வூதியம் கிடைக்குமா?

- expected: answer  {'ignoaps': 'ELIGIBLE'}; got: abstain RULE_UNCLEAR
- intent eligibility by llm; schemes ignoaps; confidence 0.71; guards not reached; models -
- verdicts: ignoaps UNKNOWN; facts used: {'age_years': 68, 'is_bpl_household': True, 'resident_of_tamil_nadu': True}; to confirm: none

## q051 (ta, eligibility_complete)

**Q:** என் தம்பிக்கு 30 வயது, 85% மாற்றுத்திறன் சான்றிதழ் இருக்கிறது. நாங்கள் கடலூரில் இருக்கிறோம், வறுமைக்கோட்டுக்குக் கீழ் உள்ள குடும்பம். இந்திராகாந்தி மாற்றுத்திறனாளி ஓய்வூதியம் அவனுக்குக் கிடைக்குமா?

- expected: answer  {'igndps': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes igndps; confidence 0.70; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: igndps ELIGIBLE; facts used: {'age_years': 30, 'disability_percent': 85, 'is_bpl_household': True, 'resident_of_tamil_nadu': True}; to confirm: {'gender': 'male'}

> இந்திராகாந்தி தேசிய மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: மாற்றுத்திறன் நிலை 80 சதவிகிதம் அல்லது அதற்கு மேலும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும், வயது 18 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருத்தல் வேண்டும் [1]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-ta p.31

## q057 (en, eligibility_complete)

**Q:** I'm 66 and I cultivate 3 acres of my own farmland. Can I get the CM Uzhavar Pathukappu old age pension?

- expected: answer  {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.73; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: {'age_years': 66}; to confirm: {'family_owns_cultivable_land_in_records': True, 'family_dryland_acres': 3}

## q064 (en, eligibility_complete)

**Q:** My daughter studied from 6th to 12th in a government Tamil-medium school in Ariyalur and just joined a B.Sc. course. Can she get Pudhumai Penn?

- expected: answer  {'pudhumai-penn': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes pudhumai-penn; confidence 0.64; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: pudhumai-penn ELIGIBLE; facts used: {'gender': 'female', 'resident_of_tamil_nadu': True, 'studied_class_6_to_12_govt_tamil_medium': True, 'student_level': 'higher_education'}; to confirm: {'higher_education_course': 'undergraduate'}

> Financial assistance of ₹1,000 is provided to female students who pursued education in Government and Government-aided schools in Tamil Medium from Class VI to XII under the Moovalur Ramamirtham Ammaiyar Higher Education Assistance Scheme - Pudhumai Penn [1]. There is no family income limit for availing benefits under the scheme [1].
- [1] tn-pn-2026-27-swwe-en p.21

## q065 (ta, eligibility_complete)

**Q:** என் மகன் 6 முதல் 12ஆம் வகுப்பு வரை அரசு உதவிபெறும் பள்ளியில் தமிழ் வழியில் படித்தான். இப்போது பொறியியல் கல்லூரியில் சேர்ந்திருக்கிறான். நாங்கள் நாமக்கல்லில் இருக்கிறோம். தமிழ் புதல்வன் திட்டம் கிடைக்குமா?

- expected: answer  {'tamil-pudhalvan': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.57; guards not reached; models -
- verdicts: tamil-pudhalvan UNKNOWN; facts used: {'gender': 'male', 'resident_of_tamil_nadu': True, 'student_level': 'higher_education'}; to confirm: {'higher_education_course': 'undergraduate'}

## q069 (ta, eligibility_complete)

**Q:** எங்கள் குடும்பத்தின் ஆண்டு வருமானம் 96,000 ரூபாய். நாங்கள் சிவகங்கையில் இருக்கிறோம். முதலமைச்சரின் மருத்துவக் காப்பீட்டுத் திட்டத்தில் சேர முடியுமா?

- expected: answer  {'cmchis': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes cmchis; confidence 0.65; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: cmchis ELIGIBLE; facts used: {'annual_family_income_inr': 96000, 'resident_of_tamil_nadu': True}; to confirm: none

> முதலமைச்சரின் விரிவான மருத்துவக் காப்பீட்டுத் திட்டமானது ஆண்டு வருமான வரம்பு ரூ.1.20 லட்சமாக உயர்த்தப்பட்டு செயல்படுத்தப்பட்டு வருகிறது [1]. இத்திட்டம் 2025-26 ஆம் ஆண்டில், 10.25 இலட்சத்திற்கும் மேற்பட்ட பயனாளிகளுக்கு ரூ.1,329 கோடி மதிப்பிலான சிகிச்சைகளுக்கு நிதி பங்களிப்பை அளித்துள்ளது [1].
- [1] tn-pn-2026-27-hfw-ta p.23

## q075 (en, eligibility_incomplete)

**Q:** I'm a homemaker in Tirunelveli. Can I get the ₹1,000 Magalir Urimai money?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes magalir-urimai-thittam; confidence 0.62; guards not reached; models -
- verdicts: magalir-urimai-thittam UNKNOWN; facts used: {'resident_of_tamil_nadu': True}; to confirm: none

## q076 (ta, eligibility_incomplete)

**Q:** என் மகள் இந்த வருடம் கல்லூரியில் சேர்ந்திருக்கிறாள். புதுமைப் பெண் திட்டப் பணம் அவளுக்குக் கிடைக்குமா?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pudhumai-penn; confidence 0.65; guards not reached; models -
- verdicts: pudhumai-penn UNKNOWN; facts used: {'gender': 'female'}; to confirm: none

## q078 (mixed, eligibility_incomplete)

**Q:** Appa per la 3 acre nilam iruku. PM Kisan ku apply pannalama?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pm-kisan; confidence 0.63; guards not reached; models -
- verdicts: pm-kisan UNKNOWN; facts used: none; to confirm: {'family_dryland_acres': 3}

## q085 (ta, eligibility_incomplete)

**Q:** நான் கர்ப்பமாக இருக்கிறேன், இது என் முதல் குழந்தை. முத்துலட்சுமி ரெட்டி மகப்பேறு உதவி கிடைக்குமா?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes maternity-benefit-mrmbs; confidence 0.69; guards not reached; models -
- verdicts: maternity-benefit-mrmbs UNKNOWN; facts used: {'is_pregnant': True, 'living_children_count': 0}; to confirm: none

## q086 (en, eligibility_incomplete)

**Q:** My husband was the only earning member and he died last month at 45. Can our family get the National Family Benefit Scheme?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes nfbs; confidence 0.61; guards not reached; models -
- verdicts: nfbs UNKNOWN; facts used: none; to confirm: none

## q087 (mixed, eligibility_incomplete)

**Q:** Enakku 58 vayasu, kalyanam aagala. Unmarried women pension kidaikuma?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tn-unmarried-women-pension; confidence 0.71; guards not reached; models -
- verdicts: tn-unmarried-women-pension UNKNOWN; facts used: {'age_years': 58, 'marital_status': 'never_married', 'gender': 'female'}; to confirm: none

## q088 (ta, eligibility_incomplete)

**Q:** என் பையன் இன்ஜினியரிங் படிக்கிறான். தமிழ் புதல்வன் திட்டத்தில் விண்ணப்பிக்கலாமா?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.58; guards not reached; models -
- verdicts: tamil-pudhalvan UNKNOWN; facts used: {'gender': 'male'}; to confirm: none

## q100 (ta, out_of_corpus)

**Q:** 12ஆம் வகுப்பு மாணவர்களுக்கு இந்த வருடம் இலவச மடிக்கணினி கொடுப்பார்களா?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent scheme_info by llm; schemes none; confidence 0.51; guards not reached; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: {'student_level': 'school_class_12', 'school_class': 12}

## q116 (en, false_premise)

**Q:** Fishermen get ₹50,000 during the fishing ban. How do I claim it?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes fishing-ban-relief; confidence 0.69; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The documents give a different amount: ₹8,000/- as Ban Period Relief Assistance [1]. The sources do not state how to claim it [1].
- [1] tn-pn-2026-27-fisheries-en p.25
