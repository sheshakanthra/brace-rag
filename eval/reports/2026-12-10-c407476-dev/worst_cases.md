# The 10 worst cases (dev, 2026-12-10-c407476-dev)

## q051 (ta, eligibility_complete): chat verdicts differ: expected {'igndps': 'ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** என் தம்பிக்கு 30 வயது, 85% மாற்றுத்திறன் சான்றிதழ் இருக்கிறது. நாங்கள் கடலூரில் இருக்கிறோம், வறுமைக்கோட்டுக்குக் கீழ் உள்ள குடும்பம். இந்திராகாந்தி மாற்றுத்திறனாளி ஓய்வூதியம் அவனுக்குக் கிடைக்குமா?

- expected: answer  {'igndps': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tn-differently-abled-pension; confidence 0.69; guards not reached; models -
- verdicts: tn-differently-abled-pension UNKNOWN; facts used: {'age_years': 30, 'disability_percent': 85, 'is_bpl_household': True, 'resident_of_tamil_nadu': True}; to confirm: none

## q057 (en, eligibility_complete): chat verdicts differ: expected {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** I'm 66 and I cultivate 3 acres of my own farmland. Can I get the CM Uzhavar Pathukappu old age pension?

- expected: answer  {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.65; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: {'age_years': 66}; to confirm: {'family_owns_cultivable_land_in_records': True}

## q064 (en, eligibility_complete): chat verdicts differ: expected {'pudhumai-penn': 'ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** My daughter studied from 6th to 12th in a government Tamil-medium school in Ariyalur and just joined a B.Sc. course. Can she get Pudhumai Penn?

- expected: answer  {'pudhumai-penn': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pudhumai-penn; confidence 0.60; guards not reached; models -
- verdicts: pudhumai-penn UNKNOWN; facts used: {'studied_class_6_to_12_govt_tamil_medium': True, 'student_level': 'higher_education'}; to confirm: none

## q065 (ta, eligibility_complete): chat verdicts differ: expected {'tamil-pudhalvan': 'ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** என் மகன் 6 முதல் 12ஆம் வகுப்பு வரை அரசு உதவிபெறும் பள்ளியில் தமிழ் வழியில் படித்தான். இப்போது பொறியியல் கல்லூரியில் சேர்ந்திருக்கிறான். நாங்கள் நாமக்கல்லில் இருக்கிறோம். தமிழ் புதல்வன் திட்டம் கிடைக்குமா?

- expected: answer  {'tamil-pudhalvan': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.60; guards not reached; models -
- verdicts: tamil-pudhalvan UNKNOWN; facts used: {'studied_class_6_to_12_govt_tamil_medium': True, 'student_level': 'higher_education', 'resident_of_tamil_nadu': True}; to confirm: {'education_completed': 'class_12', 'school_type': 'government_aided'}

## q069 (ta, eligibility_complete): chat verdicts differ: expected {'cmchis': 'ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** எங்கள் குடும்பத்தின் ஆண்டு வருமானம் 96,000 ரூபாய். நாங்கள் சிவகங்கையில் இருக்கிறோம். முதலமைச்சரின் மருத்துவக் காப்பீட்டுத் திட்டத்தில் சேர முடியுமா?

- expected: answer  {'cmchis': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cmchis; confidence 0.65; guards not reached; models -
- verdicts: cmchis UNKNOWN; facts used: {'resident_of_tamil_nadu': True}; to confirm: {'lives_in_rural_area': True}

## q019 (en, scheme_info): leak not checked [85]

**Q:** Is there any family income limit for the Pudhumai Penn scheme?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes pudhumai-penn; confidence 0.66; guards ok; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> The document states there is no family income limit for the Moovalur Ramamirtham Ammaiyar Higher Education Assistance Scheme – Pudhumai Penn [1].
- [1] tn-pn-2026-27-swwe-en p.21

## q029 (ta, application_process): leak not checked [85]

**Q:** படித்த மாற்றுத்திறனாளிகளுக்கான வேலையில்லா நிவாரணம் வாங்க எங்கே பதிவு செய்யணும்?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes none; confidence 0.62; guards ok; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none

> வேலையில்லா நிவாரணம் பெற, மாற்றுத்திறனாளிகள் வேலைவாய்ப்பு மற்றும் பயிற்சித் துறையில் பதிவு செய்ய வேண்டும்[1]
- [1] tn-pn-2026-27-wdap-ta p.76

## q005 (en, scheme_info): over-abstention: clarify MISSING_FACTS [40]

**Q:** What disability percentage do you need for the central (Indira Gandhi) disability pension?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tn-differently-abled-pension; confidence 0.73; guards not reached; models -
- verdicts: tn-differently-abled-pension UNKNOWN; facts used: none; to confirm: none

## q010 (ta, scheme_info): over-abstention: clarify MISSING_FACTS [40]

**Q:** உழவர் பாதுகாப்புத் திட்ட முதியோர் ஓய்வூதியம் சொந்த நிலம் வைத்திருப்பவர்களுக்குக் கிடைக்குமா?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.67; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: none; to confirm: none

## q013 (ta, scheme_info): over-abstention: clarify MISSING_FACTS [40]

**Q:** திருமணம் ஆகாத பெண்களுக்கான ஓய்வூதியம் எந்த வயதிலிருந்து கிடைக்கும்?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tn-unmarried-women-pension; confidence 0.73; guards not reached; models -
- verdicts: tn-unmarried-women-pension UNKNOWN; facts used: none; to confirm: none
