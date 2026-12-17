# The 10 worst cases (dev, 2026-12-17-ef56e88-dev)

## q008 (mixed, scheme_info): 1 contradicted claim(s); faithfulness 0.50 [150]

**Q:** National Family Benefit Scheme central government scheme ah illa state scheme ah?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes nfbs; confidence 0.58; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> தேசிய குடும்பநலத் திட்டம் என்பது மத்திய அரசின் பங்களிப்புடன் செயல்படுத்தப்படும் திட்டமாகும் [2][3]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-en p.29
- [2] tn-pn-2026-27-revenue-ta p.28
- [3] tn-pn-2026-27-revenue-en p.27
- judge (groq:openai/gpt-oss-120b): contradicted [1]: The document does not state what the benefit is or who it is provided to

## q005 (en, scheme_info): 1 contradicted claim(s); faithfulness 0.80 [144]

**Q:** What disability percentage do you need for the central (Indira Gandhi) disability pension?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes igndps; confidence 0.77; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The document lists these conditions for the Indira Gandhi National Disability Pension Scheme: disability level of 80% and above, belonging to the below poverty line, and age of 18 years and above [1]. The document does not state what the benefit amount is or when it is given [3].
- [1] tn-pn-2026-27-revenue-en p.29
- [3] tn-pn-2026-27-revenue-en p.30
- judge (groq:openai/gpt-oss-120b): contradicted [3]: the document does not state what the benefit amount is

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
