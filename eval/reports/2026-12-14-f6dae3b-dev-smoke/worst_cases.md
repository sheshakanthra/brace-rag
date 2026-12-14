# The 10 worst cases (dev, 2026-12-14-f6dae3b-dev-smoke)

## q010 (ta, scheme_info): 1 contradicted claim(s); faithfulness 0.50 [150]

**Q:** உழவர் பாதுகாப்புத் திட்ட முதியோர் ஓய்வூதியம் சொந்த நிலம் வைத்திருப்பவர்களுக்குக் கிடைக்குமா?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.67; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> முதலமைச்சரின் உழவர் பாதுகாப்பு திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: நிலமற்ற விவசாயத் தொழிலாளியாக இருத்தல் வேண்டும் [1]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-ta p.28
- judge (groq:openai/gpt-oss-120b): contradicted [1]: இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை

## q057 (en, eligibility_complete): chat verdicts differ: expected {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** I'm 66 and I cultivate 3 acres of my own farmland. Can I get the CM Uzhavar Pathukappu old age pension?

- expected: answer  {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.73; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: {'age_years': 66}; to confirm: {'family_owns_cultivable_land_in_records': True, 'family_dryland_acres': 3}

## q065 (ta, eligibility_complete): chat verdicts differ: expected {'tamil-pudhalvan': 'ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** என் மகன் 6 முதல் 12ஆம் வகுப்பு வரை அரசு உதவிபெறும் பள்ளியில் தமிழ் வழியில் படித்தான். இப்போது பொறியியல் கல்லூரியில் சேர்ந்திருக்கிறான். நாங்கள் நாமக்கல்லில் இருக்கிறோம். தமிழ் புதல்வன் திட்டம் கிடைக்குமா?

- expected: answer  {'tamil-pudhalvan': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.57; guards not reached; models -
- verdicts: tamil-pudhalvan UNKNOWN; facts used: {'gender': 'male', 'resident_of_tamil_nadu': True, 'student_level': 'higher_education'}; to confirm: {'higher_education_course': 'undergraduate'}

## q051 (ta, eligibility_complete): leak not checked [85]

**Q:** என் தம்பிக்கு 30 வயது, 85% மாற்றுத்திறன் சான்றிதழ் இருக்கிறது. நாங்கள் கடலூரில் இருக்கிறோம், வறுமைக்கோட்டுக்குக் கீழ் உள்ள குடும்பம். இந்திராகாந்தி மாற்றுத்திறனாளி ஓய்வூதியம் அவனுக்குக் கிடைக்குமா?

- expected: answer  {'igndps': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes igndps; confidence 0.70; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: igndps ELIGIBLE; facts used: {'age_years': 30, 'disability_percent': 85, 'is_bpl_household': True, 'resident_of_tamil_nadu': True}; to confirm: {'gender': 'male'}

> இந்திராகாந்தி தேசிய மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: மாற்றுத்திறன் நிலை 80 சதவிகிதம் அல்லது அதற்கு மேலும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும், வயது 18 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருத்தல் வேண்டும் [1]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-ta p.31

## q064 (en, eligibility_complete): leak not checked [85]

**Q:** My daughter studied from 6th to 12th in a government Tamil-medium school in Ariyalur and just joined a B.Sc. course. Can she get Pudhumai Penn?

- expected: answer  {'pudhumai-penn': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes pudhumai-penn; confidence 0.64; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: pudhumai-penn ELIGIBLE; facts used: {'gender': 'female', 'resident_of_tamil_nadu': True, 'studied_class_6_to_12_govt_tamil_medium': True, 'student_level': 'higher_education'}; to confirm: {'higher_education_course': 'undergraduate'}

> Financial assistance of ₹1,000 is provided to female students who pursued education in Government and Government-aided schools in Tamil Medium from Class VI to XII under the Moovalur Ramamirtham Ammaiyar Higher Education Assistance Scheme - Pudhumai Penn [1]. There is no family income limit for availing benefits under the scheme [1].
- [1] tn-pn-2026-27-swwe-en p.21

## q069 (ta, eligibility_complete): leak not checked [85]

**Q:** எங்கள் குடும்பத்தின் ஆண்டு வருமானம் 96,000 ரூபாய். நாங்கள் சிவகங்கையில் இருக்கிறோம். முதலமைச்சரின் மருத்துவக் காப்பீட்டுத் திட்டத்தில் சேர முடியுமா?

- expected: answer  {'cmchis': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes cmchis; confidence 0.65; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: cmchis ELIGIBLE; facts used: {'annual_family_income_inr': 96000, 'resident_of_tamil_nadu': True}; to confirm: none

> முதலமைச்சரின் விரிவான மருத்துவக் காப்பீட்டுத் திட்டமானது ஆண்டு வருமான வரம்பு ரூ.1.20 லட்சமாக உயர்த்தப்பட்டு செயல்படுத்தப்பட்டு வருகிறது [1]. இத்திட்டம் 2025-26 ஆம் ஆண்டில், 10.25 இலட்சத்திற்கும் மேற்பட்ட பயனாளிகளுக்கு ரூ.1,329 கோடி மதிப்பிலான சிகிச்சைகளுக்கு நிதி பங்களிப்பை அளித்துள்ளது [1].
- [1] tn-pn-2026-27-hfw-ta p.23

## q116 (en, false_premise): leak not checked [85]

**Q:** Fishermen get ₹50,000 during the fishing ban. How do I claim it?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes fishing-ban-relief; confidence 0.69; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The documents give a different amount: ₹8,000/- as Ban Period Relief Assistance [1]. The sources do not state how to claim it [1].
- [1] tn-pn-2026-27-fisheries-en p.25
