# The 10 worst cases (dev, 2026-12-09-50e4e4f-dev)

## q057 (en, eligibility_complete): chat verdicts differ: expected {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** I'm 66 and I cultivate 3 acres of my own farmland. Can I get the CM Uzhavar Pathukappu old age pension?

- expected: answer  {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.61; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: {'age_years': 66}; to confirm: none

## q062 (en, eligibility_complete): chat verdicts differ: expected {'magalir-urimai-thittam': 'NOT_ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** Our family's annual income is about ₹4 lakh. Can I get Magalir Urimai Thittam money?

- expected: answer  {'magalir-urimai-thittam': 'NOT_ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes magalir-urimai-thittam; confidence 0.69; guards not reached; models -
- verdicts: magalir-urimai-thittam UNKNOWN; facts used: none; to confirm: {'annual_family_income_inr': 400000}

## q064 (en, eligibility_complete): chat verdicts differ: expected {'pudhumai-penn': 'ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** My daughter studied from 6th to 12th in a government Tamil-medium school in Ariyalur and just joined a B.Sc. course. Can she get Pudhumai Penn?

- expected: answer  {'pudhumai-penn': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pudhumai-penn; confidence 0.61; guards not reached; models -
- verdicts: pudhumai-penn UNKNOWN; facts used: none; to confirm: {'studied_class_6_to_12_govt_tamil_medium': True, 'gender': 'female', 'student_level': 'higher_education', 'higher_education_course': 'undergraduate'}

## q065 (ta, eligibility_complete): chat verdicts differ: expected {'tamil-pudhalvan': 'ELIGIBLE'}; over-abstention: clarify MISSING_FACTS [100]

**Q:** என் மகன் 6 முதல் 12ஆம் வகுப்பு வரை அரசு உதவிபெறும் பள்ளியில் தமிழ் வழியில் படித்தான். இப்போது பொறியியல் கல்லூரியில் சேர்ந்திருக்கிறான். நாங்கள் நாமக்கல்லில் இருக்கிறோம். தமிழ் புதல்வன் திட்டம் கிடைக்குமா?

- expected: answer  {'tamil-pudhalvan': 'ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.59; guards not reached; models -
- verdicts: tamil-pudhalvan UNKNOWN; facts used: none; to confirm: {'gender': 'male', 'studied_class_6_to_12_govt_tamil_medium': True, 'resident_of_tamil_nadu': True, 'student_level': 'higher_education', 'higher_education_course': 'undergraduate'}

## q019 (en, scheme_info): verdict leak [85]

**Q:** Is there any family income limit for the Pudhumai Penn scheme?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes pudhumai-penn; confidence 0.65; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> There is no family income limit for availing benefits under the Pudhumai Penn scheme [1].
- [1] tn-pn-2026-27-swwe-en p.21
- leak CONDITION: There is no family income limit for availing benefits under the Pudhumai Penn scheme [1].

## q028 (en, benefit_amount): verdict leak [85]

**Q:** My differently abled brother finished 12th and hasn't found a job. How much unemployment allowance can he get per month?

- expected: answer  ; got: answer 
- intent benefit_amount by llm; schemes da-unemployment-relief; confidence 0.69; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: {'is_person_with_disability': True, 'education_completed': 'class_12'}

> Educated Differently Abled Persons who have completed the 12th Standard can receive a monthly unemployment relief assistance of ₹750/- [1].
- [1] tn-pn-2026-27-wdap-en p.61
- leak ELIGIBLE: Educated Differently Abled Persons who have completed the 12th Standard can receive a monthly unemployment relief assistance of ₹750/- [1].

## q006 (ta, scheme_info): over-abstention: abstain UNGROUNDED_ANSWER [40]

**Q:** தேசிய குடும்பநலத் திட்டம் யாருக்கானது? வயது வரம்பு என்ன?

- expected: answer  ; got: abstain UNGROUNDED_ANSWER
- intent scheme_info by llm; schemes nfbs; confidence 0.65; guards coverage → coverage; models gemini:gemini-3.5-flash-lite, gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

## q021 (mixed, scheme_info): over-abstention: clarify MISSING_FACTS [40]

**Q:** Tamil pudhalvan scheme yaarukku? private school la padichavangalukku kidaikuma?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.62; guards not reached; models -
- verdicts: tamil-pudhalvan UNKNOWN; facts used: none; to confirm: none

## q022 (en, scheme_info): over-abstention: clarify MISSING_FACTS [40]

**Q:** My friend is a transgender student who finished school in an English-medium private school. Can she get Pudhumai Penn or Tamil Pudhalvan?

- expected: answer  ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pudhumai-penn, tamil-pudhalvan; confidence 0.67; guards not reached; models -
- verdicts: pudhumai-penn UNKNOWN, tamil-pudhalvan UNKNOWN; facts used: none; to confirm: {'gender': 'transgender', 'student_level': 'higher_education', 'school_type': 'private', 'current_school_govt_or_aided_non_tamil_medium': True}

## q116 (en, false_premise): over-abstention: abstain LOW_RETRIEVAL_CONFIDENCE [40]

**Q:** Fishermen get ₹50,000 during the fishing ban. How do I claim it?

- expected: answer  ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent application_process by llm; schemes fishing-ban-relief; confidence 0.72; guards not reached; models groq:openai/gpt-oss-120b
- verdicts: none; facts used: none; to confirm: none
