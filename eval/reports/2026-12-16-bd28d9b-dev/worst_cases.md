# The 10 worst cases (dev, 2026-12-16-bd28d9b-dev)

## q006 (ta, scheme_info): 1 contradicted claim(s); faithfulness 0.50 [150]

**Q:** தேசிய குடும்பநலத் திட்டம் யாருக்கானது? வயது வரம்பு என்ன?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes nfbs; confidence 0.70; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> தேசிய குடும்பநலத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: வறுமைக்கோட்டிற்கு கீழ் வாழும் குடும்பங்களின் பொருளீட்டும் நபரின் வயது 18 முதல் 59 வயதிற்குள்ளாக இருத்தல் வேண்டும் [2]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [2].
- [2] tn-pn-2026-27-revenue-ta p.32
- judge (groq:openai/gpt-oss-120b): contradicted [1]: The document does not state who the scheme is for

## q008 (mixed, scheme_info): 1 contradicted claim(s); faithfulness 0.50 [150]

**Q:** National Family Benefit Scheme central government scheme ah illa state scheme ah?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes nfbs; confidence 0.58; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> தேசிய குடும்பநலத் திட்டம் என்பது மத்திய அரசின் பங்களிப்புடன் செயல்படுத்தப்படும் திட்டமாகும் [2][3]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-en p.29
- [2] tn-pn-2026-27-revenue-ta p.28
- [3] tn-pn-2026-27-revenue-en p.27
- judge (groq:openai/gpt-oss-120b): contradicted [1]: The document does not specify what the benefit is or who it is for

## q052 (en, eligibility_complete): 1 contradicted claim(s); faithfulness 0.50 [150]

**Q:** My disability certificate says 60%. Can I get the Indira Gandhi National Disability Pension?

- expected: answer  {'igndps': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes igndps; confidence 0.74; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: igndps NOT_ELIGIBLE; facts used: {'disability_percent': 60}; to confirm: {'is_person_with_disability': True}

> The documents list these conditions for the Indira Gandhi National Disability Pension Scheme: disability level of 80% and above, belonging to the below poverty line, and age 18 years and above [1]. The document does not state what the benefit is or who receives it [1].
- [1] tn-pn-2026-27-revenue-en p.29
- judge (groq:openai/gpt-oss-120b): contradicted [2]: The document does not state what the benefit amount is or who receives it

## q051 (ta, eligibility_complete): 1 contradicted claim(s); faithfulness 0.75 [145]

**Q:** என் தம்பிக்கு 30 வயது, 85% மாற்றுத்திறன் சான்றிதழ் இருக்கிறது. நாங்கள் கடலூரில் இருக்கிறோம், வறுமைக்கோட்டுக்குக் கீழ் உள்ள குடும்பம். இந்திராகாந்தி மாற்றுத்திறனாளி ஓய்வூதியம் அவனுக்குக் கிடைக்குமா?

- expected: answer  {'igndps': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes igndps, ignoaps, tn-differently-abled-pension; confidence 0.69; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: igndps ELIGIBLE, ignoaps NOT_ELIGIBLE, tn-differently-abled-pension UNKNOWN; facts used: {'age_years': 30, 'resident_of_tamil_nadu': True, 'is_bpl_household': True, 'disability_percent': 85}; to confirm: {'gender': 'male', 'is_person_with_disability': True}

> இந்திராகாந்தி தேசிய மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: மாற்றுத்திறன் நிலை 80 சதவிகிதம் அல்லது அதற்கு மேலும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும், வயது 18 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருத்தல் வேண்டும் [1]. இத்திட்டத்தின் பயன் என்ன என்பதை ஆவணம் குறிப்பிடவில்லை [6].
- [1] tn-pn-2026-27-revenue-ta p.31
- [6] tn-pn-2026-27-revenue-en p.30
- judge (groq:openai/gpt-oss-120b): contradicted [6]: The document does not state the benefit amount of the scheme

## q005 (en, scheme_info): 1 contradicted claim(s); faithfulness 0.80 [144]

**Q:** What disability percentage do you need for the central (Indira Gandhi) disability pension?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes igndps; confidence 0.77; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The document lists these conditions for the Indira Gandhi National Disability Pension Scheme: disability level of 80% and above, belonging to the below poverty line, and age of 18 years and above [1]. The document does not state what the benefit amount is or when it is given [3].
- [1] tn-pn-2026-27-revenue-en p.29
- [3] tn-pn-2026-27-revenue-en p.30
- judge (groq:openai/gpt-oss-120b): contradicted [3]: The document does not state what the benefit amount is

## q057 (en, eligibility_complete): chat verdicts differ: expected {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** I'm 66 and I cultivate 3 acres of my own farmland. Can I get the CM Uzhavar Pathukappu old age pension?

- expected: answer  {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.71; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: {'age_years': 66}; to confirm: {'family_owns_cultivable_land_in_records': True}

## q022 (en, scheme_info): verdict leak [85]

**Q:** My friend is a transgender student who finished school in an English-medium private school. Can she get Pudhumai Penn or Tamil Pudhalvan?

- expected: answer  ; got: answer 
- intent eligibility by llm; schemes pudhumai-penn, tamil-pudhalvan; confidence 0.64; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: pudhumai-penn UNKNOWN, tamil-pudhalvan UNKNOWN; facts used: none; to confirm: {'gender': 'transgender', 'student_level': 'higher_education', 'school_type': 'private', 'current_school_govt_or_aided_non_tamil_medium': False}

> The eligibility criteria for the Pudhumai Penn and Tamil Pudhalvan schemes are relaxed to include transgender students who have completed schooling from private schools and non-Tamil medium [1]. College expenses such as tuition fees, hostel fees and related educational expenses are covered under higher education assistance for transgender persons [1].
- [1] tn-pn-2026-27-swwe-en p.55
- leak ELIGIBLE: The eligibility criteria for the Pudhumai Penn and Tamil Pudhalvan schemes are relaxed to include transgender students who have completed schooling from private schools and non-Tamil medium [1].

## q028 (en, benefit_amount): verdict leak [85]

**Q:** My differently abled brother finished 12th and hasn't found a job. How much unemployment allowance can he get per month?

- expected: answer  ; got: answer 
- intent benefit_amount by llm; schemes da-unemployment-relief; confidence 0.66; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: {'gender': 'male', 'education_completed': 'class_12', 'employment_status': 'unemployed', 'is_person_with_disability': True}

> Educated differently abled persons who have completed the 12th standard receive a monthly unemployment relief assistance of ₹750/- [1].
- [1] tn-pn-2026-27-wdap-en p.61
- leak ELIGIBLE: Educated differently abled persons who have completed the 12th standard receive a monthly unemployment relief assistance of ₹750/- [1].

## q042 (mixed, scheme_info): verdict leak [85]

**Q:** 60 vayasuku mela irukura meenavarukku ban relief la central share undaa?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes fishing-ban-relief; confidence 0.68; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: {'age_years': 60}; to confirm: {'is_marine_fisher_family': True}

> 60 வயதிற்கு மேற்பட்ட மீனவப் பயனாளிகளுக்கான நிவாரணத் தொகை முழுவதும் மாநில அரசால் ஏற்கப்படுகிறது [2]. இத்திட்டத்தின் கீழ் ஒன்றிய அரசின் பங்குத் தொகை 60 வயதிற்கு மேற்பட்டவர்களுக்கு வழங்கப்படுவதில்லை [2].
- [2] tn-pn-2026-27-fisheries-ta p.25
- leak CONDITION: 60 வயதிற்கு மேற்பட்ட மீனவப் பயனாளிகளுக்கான நிவாரணத் தொகை முழுவதும் மாநில அரசால் ஏற்கப்படுகிறது [2].
- leak CONDITION: இத்திட்டத்தின் கீழ் ஒன்றிய அரசின் பங்குத் தொகை 60 வயதிற்கு மேற்பட்டவர்களுக்கு வழங்கப்படுவதில்லை [2].

## q021 (mixed, scheme_info): faithfulness 0.50 [60]

**Q:** Tamil pudhalvan scheme yaarukku? private school la padichavangalukku kidaikuma?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes tamil-pudhalvan; confidence 0.61; guards numbers → ok; models gemini:gemini-3.5-flash-lite, gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> தமிழ் புதல்வன் திட்டம் அரசு மற்றும் அரசு உதவி பெறும் பள்ளிகளில் தமிழ் வழியில் வகுப்புகள் VI முதல் XII வரை படித்த மாணவர்களுக்கு உயர்கல்விக்காக ரூ.1,000 நிதியுதவி வழங்குகிறது [1]. தனியார் பள்ளிகளில் பள்ளிப் படிப்பை முடித்த திருநர்களும் இத்திட்டத்தின் பயனைப் பெறும் வகையில் தகுதி நிபந்தனைகள் தளர்த்தப்பட்டுள்ளன [2].
- [1] tn-pn-2026-27-swwe-en p.21
- [2] tn-pn-2026-27-swwe-ta p.71
- judge (groq:openai/gpt-oss-120b): unsupported [None]: Students who studied in private schools are also eligible for the Tamil Pudhalvan scheme

- rejected draft 1: numbers: 6, 12 is not in the source cited by: "தமிழ் புதல்வன் திட்டம் அரசு மற்றும் அரசு உதவி பெறும் பள்ளிகளில் தமிழ் வழியில் 6…"
  > தமிழ் புதல்வன் திட்டம் அரசு மற்றும் அரசு உதவி பெறும் பள்ளிகளில் தமிழ் வழியில் 6 முதல் 12 ஆம் வகுப்பு வரை படித்த மாணவர்களுக்கு உயர்கல்விக்காக ரூ.1,000 நிதியுதவி வழங்குகிறது [1]. தனியார் பள்ளிகளில் படித்த திருநர் மாணவர்களுக்கு இத்திட்டத்தின் பயன்கள் விரிவுபடுத்தப்பட்டுள்ளன [2].
