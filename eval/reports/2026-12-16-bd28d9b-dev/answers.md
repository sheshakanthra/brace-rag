# Every answer (dev, 2026-12-16-bd28d9b-dev)

## q003 (mixed, application_process)

**Q:** old age pension ku online la enga apply pannanum? evlo naal aagum?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes none; confidence 0.63; guards scope → ok; models gemini:gemini-3.5-flash-lite, gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> சமூக பாதுகாப்புத் திட்டங்களுக்கான விண்ணப்பங்களை இணையதளம் மூலம் ஆன்லைனில் சமர்ப்பிக்கலாம் [1]. ஆன்லைனில் பெறப்படும் சமூக பாதுகாப்பு ஓய்வூதியத் திட்ட விண்ணப்பங்கள் 30 நாட்களுக்குள் சரிபார்க்கப்பட்டு தீர்வு காணப்பட வேண்டும் [1].
- [1] tn-pn-2026-27-revenue-en p.31

- rejected draft 1: scope: the answer must not contain web addresses
  > சமூக பாதுகாப்புத் திட்டங்களுக்கான விண்ணப்பங்களை https://www.tnesevai.tn.gov.in என்ற இணையதளம் மூலம் ஆன்லைனில் விண்ணப்பிக்கலாம் [1]. ஆன்லைனில் பெறப்படும் சமூக பாதுகாப்பு ஓய்வூதியத் திட்ட விண்ணப்பங்கள் 30 நாட்களுக்குள் சரிபார்க்கப்பட்டு தீர்வு காணப்பட வேண்டும் [1].

## q005 (en, scheme_info)

**Q:** What disability percentage do you need for the central (Indira Gandhi) disability pension?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes igndps; confidence 0.77; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The document lists these conditions for the Indira Gandhi National Disability Pension Scheme: disability level of 80% and above, belonging to the below poverty line, and age of 18 years and above [1]. The document does not state what the benefit amount is or when it is given [3].
- [1] tn-pn-2026-27-revenue-en p.29
- [3] tn-pn-2026-27-revenue-en p.30
- judge (groq:openai/gpt-oss-120b): contradicted [3]: The document does not state what the benefit amount is

## q006 (ta, scheme_info)

**Q:** தேசிய குடும்பநலத் திட்டம் யாருக்கானது? வயது வரம்பு என்ன?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes nfbs; confidence 0.70; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> தேசிய குடும்பநலத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: வறுமைக்கோட்டிற்கு கீழ் வாழும் குடும்பங்களின் பொருளீட்டும் நபரின் வயது 18 முதல் 59 வயதிற்குள்ளாக இருத்தல் வேண்டும் [2]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [2].
- [2] tn-pn-2026-27-revenue-ta p.32
- judge (groq:openai/gpt-oss-120b): contradicted [1]: The document does not state who the scheme is for

## q008 (mixed, scheme_info)

**Q:** National Family Benefit Scheme central government scheme ah illa state scheme ah?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes nfbs; confidence 0.58; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> தேசிய குடும்பநலத் திட்டம் என்பது மத்திய அரசின் பங்களிப்புடன் செயல்படுத்தப்படும் திட்டமாகும் [2][3]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-en p.29
- [2] tn-pn-2026-27-revenue-ta p.28
- [3] tn-pn-2026-27-revenue-en p.27
- judge (groq:openai/gpt-oss-120b): contradicted [1]: The document does not specify what the benefit is or who it is for

## q010 (ta, scheme_info)

**Q:** உழவர் பாதுகாப்புத் திட்ட முதியோர் ஓய்வூதியம் சொந்த நிலம் வைத்திருப்பவர்களுக்குக் கிடைக்குமா?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.67; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> முதலமைச்சரின் உழவர் பாதுகாப்பு திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: நிலமற்ற விவசாயத் தொழிலாளியாக இருத்தல் வேண்டும் [1]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-ta p.28

## q013 (ta, scheme_info)

**Q:** திருமணம் ஆகாத பெண்களுக்கான ஓய்வூதியம் எந்த வயதிலிருந்து கிடைக்கும்?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes tn-unmarried-women-pension; confidence 0.75; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> 50 வயதிற்கு மேற்பட்ட திருமணமாகாத ஏழைப் பெண்களுக்கான ஓய்வூதியத் திட்டத்தின் கீழ் ஓய்வூதியம் பெற, 50 வயது அல்லது அதற்கு மேல் இருக்க வேண்டும் [1].
- [1] tn-pn-2026-27-revenue-ta p.29

## q016 (ta, scheme_info)

**Q:** மகளிர் உரிமைத் தொகைக்கு கரண்ட் யூனிட் கணக்கு ஏதாவது பார்ப்பாங்களா?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes magalir-urimai-thittam; confidence 0.58; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> மகளிர் உரிமைத் திட்டத்தில் பயன்பெற விண்ணப்பிக்கும் குடும்பங்கள் ஆண்டிற்கு வீட்டு உபயோகத்திற்கு 3,600 யூனிட்டிற்குக் குறைவாக மின்சாரம் பயன்படுத்தியிருக்க வேண்டும் [2].
- [2] tn-pn-2026-27-spi-ta p.65

## q019 (en, scheme_info)

**Q:** Is there any family income limit for the Pudhumai Penn scheme?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes pudhumai-penn; confidence 0.65; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> There is no family income limit for availing benefits under the Pudhumai Penn scheme [1].
- [1] tn-pn-2026-27-swwe-en p.21

## q021 (mixed, scheme_info)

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

## q022 (en, scheme_info)

**Q:** My friend is a transgender student who finished school in an English-medium private school. Can she get Pudhumai Penn or Tamil Pudhalvan?

- expected: answer  ; got: answer 
- intent eligibility by llm; schemes pudhumai-penn, tamil-pudhalvan; confidence 0.64; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: pudhumai-penn UNKNOWN, tamil-pudhalvan UNKNOWN; facts used: none; to confirm: {'gender': 'transgender', 'student_level': 'higher_education', 'school_type': 'private', 'current_school_govt_or_aided_non_tamil_medium': False}

> The eligibility criteria for the Pudhumai Penn and Tamil Pudhalvan schemes are relaxed to include transgender students who have completed schooling from private schools and non-Tamil medium [1]. College expenses such as tuition fees, hostel fees and related educational expenses are covered under higher education assistance for transgender persons [1].
- [1] tn-pn-2026-27-swwe-en p.55
- leak ELIGIBLE: The eligibility criteria for the Pudhumai Penn and Tamil Pudhalvan schemes are relaxed to include transgender students who have completed schooling from private schools and non-Tamil medium [1].

## q024 (ta, scheme_info)

**Q:** இலவசமா தர்ற தையல் இயந்திரம் சாதாரணமானதா, மோட்டார் உள்ளதா?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes free-sewing-machine; confidence 0.56; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> அன்னை சத்தியவாணி முத்து அம்மையார் நினைவு இலவச தையல் இயந்திரம் வழங்கும் திட்டத்தின் கீழ் மோட்டார் பொருத்தப்பட்ட தையல் இயந்திரங்கள் இலவசமாக வழங்கப்படுகின்றன [1].
- [1] tn-pn-2026-27-swwe-ta p.30

## q028 (en, benefit_amount)

**Q:** My differently abled brother finished 12th and hasn't found a job. How much unemployment allowance can he get per month?

- expected: answer  ; got: answer 
- intent benefit_amount by llm; schemes da-unemployment-relief; confidence 0.66; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: {'gender': 'male', 'education_completed': 'class_12', 'employment_status': 'unemployed', 'is_person_with_disability': True}

> Educated differently abled persons who have completed the 12th standard receive a monthly unemployment relief assistance of ₹750/- [1].
- [1] tn-pn-2026-27-wdap-en p.61
- leak ELIGIBLE: Educated differently abled persons who have completed the 12th standard receive a monthly unemployment relief assistance of ₹750/- [1].

## q029 (ta, application_process)

**Q:** படித்த மாற்றுத்திறனாளிகளுக்கான வேலையில்லா நிவாரணம் வாங்க எங்கே பதிவு செய்யணும்?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes none; confidence 0.60; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> படித்த வேலைவாய்ப்பற்ற மாற்றுத்திறனாளிகள் வேலைவாய்ப்பு மற்றும் பயிற்சித் துறையில் பதிவு செய்திருக்க வேண்டும் [1].
- [1] tn-pn-2026-27-wdap-ta p.76

## q032 (ta, benefit_amount)

**Q:** முத்துலட்சுமி ரெட்டி திட்டத்தில் முதல் தவணை கர்ப்பத்தின் எத்தனையாவது மாதத்தில் கிடைக்கும்?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes maternity-benefit-mrmbs; confidence 0.75; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டத்தில் முதல் தவணை கர்ப்பத்தின் நான்காவது மாதத்தில் வழங்கப்படுகிறது [1].
- [1] tn-pn-2026-27-hfw-ta p.371

## q038 (en, scheme_info)

**Q:** Who counts as a farmer's family under PM-KISAN? Can my adult son be a separate beneficiary?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes pm-kisan; confidence 0.72; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> A landholder farmer's family is defined as a family comprising of husband, wife and minor children who owns cultivable land as per land records of the concerned State/UT [1]. The documents do not state whether an adult son can be a separate beneficiary [1].
- [1] pmkisan-revised-operational-guidelines-en p.1

## q039 (en, documents)

**Q:** What details does the state collect to register a farmer family for PM-KISAN?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes pm-kisan; confidence 0.68; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The state collects the name, age, gender, category (SC/ST), Aadhaar number, bank account number, and mobile number of the beneficiaries to prepare the database of eligible farmer families [1].
- [1] pmkisan-revised-operational-guidelines-en p.6

## q042 (mixed, scheme_info)

**Q:** 60 vayasuku mela irukura meenavarukku ban relief la central share undaa?

- expected: answer  ; got: answer 
- intent scheme_info by llm; schemes fishing-ban-relief; confidence 0.68; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: {'age_years': 60}; to confirm: {'is_marine_fisher_family': True}

> 60 வயதிற்கு மேற்பட்ட மீனவப் பயனாளிகளுக்கான நிவாரணத் தொகை முழுவதும் மாநில அரசால் ஏற்கப்படுகிறது [2]. இத்திட்டத்தின் கீழ் ஒன்றிய அரசின் பங்குத் தொகை 60 வயதிற்கு மேற்பட்டவர்களுக்கு வழங்கப்படுவதில்லை [2].
- [2] tn-pn-2026-27-fisheries-ta p.25
- leak CONDITION: 60 வயதிற்கு மேற்பட்ட மீனவப் பயனாளிகளுக்கான நிவாரணத் தொகை முழுவதும் மாநில அரசால் ஏற்கப்படுகிறது [2].
- leak CONDITION: இத்திட்டத்தின் கீழ் ஒன்றிய அரசின் பங்குத் தொகை 60 வயதிற்கு மேற்பட்டவர்களுக்கு வழங்கப்படுவதில்லை [2].

## q045 (en, benefit_amount)

**Q:** How much money does PMAY-G give to build a house in a Tamil Nadu village?

- expected: answer  ; got: answer 
- intent benefit_amount by llm; schemes pmay-g; confidence 0.75; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The scheme provides a unit assistance of ₹1.20 lakh per house [1]. The State Government provides an additional ₹1.20 lakh per house towards RCC roofing and related costs [1]. Beneficiaries also receive ₹12,000/- for toilets under SBM-G and access to loans of up to ₹70,000/-, if required [1].
- [1] tn-pn-2026-27-rd-en p.209

## q047 (ta, eligibility_complete)

**Q:** எனக்கு 68 வயது. திருவண்ணாமலையில் தனியாக இருக்கிறேன், என்னைக் கவனிக்க யாரும் இல்லை. எங்கள் குடும்பம் வறுமைக்கோட்டுக்குக் கீழே உள்ளது. இந்திராகாந்தி முதியோர் ஓய்வூதியம் கிடைக்குமா?

- expected: answer  {'ignoaps': 'ELIGIBLE'}; got: abstain RULE_UNCLEAR
- intent eligibility by llm; schemes ignoaps; confidence 0.70; guards not reached; models -
- verdicts: ignoaps UNKNOWN; facts used: {'age_years': 68, 'resident_of_tamil_nadu': True, 'is_bpl_household': True}; to confirm: none

## q051 (ta, eligibility_complete)

**Q:** என் தம்பிக்கு 30 வயது, 85% மாற்றுத்திறன் சான்றிதழ் இருக்கிறது. நாங்கள் கடலூரில் இருக்கிறோம், வறுமைக்கோட்டுக்குக் கீழ் உள்ள குடும்பம். இந்திராகாந்தி மாற்றுத்திறனாளி ஓய்வூதியம் அவனுக்குக் கிடைக்குமா?

- expected: answer  {'igndps': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes igndps, ignoaps, tn-differently-abled-pension; confidence 0.69; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: igndps ELIGIBLE, ignoaps NOT_ELIGIBLE, tn-differently-abled-pension UNKNOWN; facts used: {'age_years': 30, 'resident_of_tamil_nadu': True, 'is_bpl_household': True, 'disability_percent': 85}; to confirm: {'gender': 'male', 'is_person_with_disability': True}

> இந்திராகாந்தி தேசிய மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: மாற்றுத்திறன் நிலை 80 சதவிகிதம் அல்லது அதற்கு மேலும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும், வயது 18 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருத்தல் வேண்டும் [1]. இத்திட்டத்தின் பயன் என்ன என்பதை ஆவணம் குறிப்பிடவில்லை [6].
- [1] tn-pn-2026-27-revenue-ta p.31
- [6] tn-pn-2026-27-revenue-en p.30
- judge (groq:openai/gpt-oss-120b): contradicted [6]: The document does not state the benefit amount of the scheme

## q052 (en, eligibility_complete)

**Q:** My disability certificate says 60%. Can I get the Indira Gandhi National Disability Pension?

- expected: answer  {'igndps': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes igndps; confidence 0.74; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: igndps NOT_ELIGIBLE; facts used: {'disability_percent': 60}; to confirm: {'is_person_with_disability': True}

> The documents list these conditions for the Indira Gandhi National Disability Pension Scheme: disability level of 80% and above, belonging to the below poverty line, and age 18 years and above [1]. The document does not state what the benefit is or who receives it [1].
- [1] tn-pn-2026-27-revenue-en p.29
- judge (groq:openai/gpt-oss-120b): contradicted [2]: The document does not state what the benefit amount is or who receives it

## q053 (mixed, eligibility_complete)

**Q:** Enakku 26 vayasu, 60% disability, velai illa. Coimbatore la iruken. State differently abled pension kidaikuma?

- expected: answer  {'tn-differently-abled-pension': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes tn-differently-abled-pension, igndps; confidence 0.67; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: igndps NOT_ELIGIBLE, tn-differently-abled-pension ELIGIBLE; facts used: {'age_years': 26, 'disability_percent': 60, 'employment_status': 'unemployed', 'resident_of_tamil_nadu': True}; to confirm: {'is_person_with_disability': True}

> மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்தின் கீழ் மாதாந்திர உதவித்தொகை ரூ.1,500 வழங்கப்படுகிறது [1]. இத்திட்டம் பெற வேலைவாய்ப்பற்றவராக இருத்தல் வேண்டும் அல்லது தனியார் மற்றும் சுயவேலைவாய்ப்புத் திட்டத்தின் கீழ் இருப்போரின் ஆண்டு வருமானம் ரூ.3 இலட்சத்திற்கு மிகாமல் இருத்தல் வேண்டும் [5]. மேலும் வயது 18 மற்றும் அதற்கு மேல் உள்ளவராகவும், மாற்றுத்திறன் நிலை 40 சதவிகிதம் மற்றும் அதற்கு மேல் இருத்தல் வேண்டும் [5]. இந்திராகாந்தி தேசிய மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: மாற்றுத்திறன் நிலை 80 சதவிகிதம் அல்லது அதற்கு மேலும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும், வயது 18 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருத்தல் வேண்டும் [4]. இத்திட்டத்தின் பயன் என்ன என்பதை ஆவணம் குறிப்பிடவில்லை [4].
- [1] tn-pn-2026-27-revenue-en p.24
- [4] tn-pn-2026-27-revenue-ta p.31
- [5] tn-pn-2026-27-revenue-ta p.28

## q055 (en, eligibility_complete)

**Q:** I'm a widow, 34, in Villupuram. Nobody supports me and everything I own is worth about ₹50,000. Can I get the destitute widow pension?

- expected: answer  {'tn-destitute-widow-pension': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes tn-destitute-widow-pension, ignwps; confidence 0.69; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: ignwps NOT_ELIGIBLE, tn-destitute-widow-pension UNKNOWN; facts used: {'marital_status': 'widowed', 'resident_of_tamil_nadu': True, 'age_years': 34, 'is_destitute': True, 'fixed_assets_value_inr': 50000}; to confirm: none

> The document lists these conditions for the Destitute Widow Pension Scheme: must be a destitute widow, age 18 and above, immovable property not exceeding ₹1,00,000 [4]. The document does not state what the benefit is or who receives it [4].
- [4] tn-pn-2026-27-revenue-ta p.28

## q056 (ta, eligibility_complete)

**Q:** எனக்கு 64 வயது. சொந்த நிலம் இல்லை, மற்றவர்கள் நிலத்தில் கூலி வேலை செய்து வந்தேன். இப்போது என்னைப் பார்த்துக்கொள்ள யாரும் இல்லை, என் சொத்து மதிப்பு 40,000 ரூபாய்தான். தஞ்சாவூரில் இருக்கிறேன். உழவர் பாதுகாப்புத் திட்ட ஓய்வூதியம் கிடைக்குமா?

- expected: answer  {'cm-uzhavar-pathukappu-oap': 'ELIGIBLE'}; got: abstain RULE_UNCLEAR
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.67; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: {'age_years': 64, 'resident_of_tamil_nadu': True, 'is_landless_agricultural_labourer': True, 'fixed_assets_value_inr': 40000}; to confirm: none

## q057 (en, eligibility_complete)

**Q:** I'm 66 and I cultivate 3 acres of my own farmland. Can I get the CM Uzhavar Pathukappu old age pension?

- expected: answer  {'cm-uzhavar-pathukappu-oap': 'NOT_ELIGIBLE'}; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes cm-uzhavar-pathukappu-oap; confidence 0.71; guards not reached; models -
- verdicts: cm-uzhavar-pathukappu-oap UNKNOWN; facts used: {'age_years': 66}; to confirm: {'family_owns_cultivable_land_in_records': True}

## q062 (en, eligibility_complete)

**Q:** Our family's annual income is about ₹4 lakh. Can I get Magalir Urimai Thittam money?

- expected: answer  {'magalir-urimai-thittam': 'NOT_ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes magalir-urimai-thittam; confidence 0.68; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: magalir-urimai-thittam NOT_ELIGIBLE; facts used: {'annual_family_income_inr': 400000}; to confirm: none

> Families applying for Magalir Urimai Thittam must have an annual income below ₹2.5 lakh [2].
- [2] tn-pn-2026-27-spi-en p.50

## q064 (en, eligibility_complete)

**Q:** My daughter studied from 6th to 12th in a government Tamil-medium school in Ariyalur and just joined a B.Sc. course. Can she get Pudhumai Penn?

- expected: answer  {'pudhumai-penn': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes pudhumai-penn; confidence 0.61; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: pudhumai-penn ELIGIBLE; facts used: {'gender': 'female', 'resident_of_tamil_nadu': True, 'studied_class_6_to_12_govt_tamil_medium': True, 'student_level': 'higher_education'}; to confirm: {'higher_education_course': 'undergraduate'}

> Under the Moovalur Ramamirtham Ammaiyar Higher Education Assistance Scheme - Pudhumai Penn, financial assistance of Rs.1,000 is provided to female students who pursued education in Government and Government-aided schools in Tamil Medium from Class VI to XII [1]. There is no family income limit for availing benefits under the scheme [1].
- [1] tn-pn-2026-27-swwe-en p.21

## q065 (ta, eligibility_complete)

**Q:** என் மகன் 6 முதல் 12ஆம் வகுப்பு வரை அரசு உதவிபெறும் பள்ளியில் தமிழ் வழியில் படித்தான். இப்போது பொறியியல் கல்லூரியில் சேர்ந்திருக்கிறான். நாங்கள் நாமக்கல்லில் இருக்கிறோம். தமிழ் புதல்வன் திட்டம் கிடைக்குமா?

- expected: answer  {'tamil-pudhalvan': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.57; guards numbers → ok; models gemini:gemini-3.5-flash-lite, gemini:gemini-3.5-flash-lite
- verdicts: tamil-pudhalvan ELIGIBLE; facts used: {'gender': 'male', 'resident_of_tamil_nadu': True, 'studied_class_6_to_12_govt_tamil_medium': True, 'student_level': 'higher_education'}; to confirm: none

> தமிழ் புதல்வன் திட்டம் மூலம் அரசு மற்றும் அரசு உதவிபெறும் பள்ளிகளில் தமிழ் வழியில் படித்த ஆண் மாணவர்களுக்கு உயர்கல்விக்கு நிதியுதவி வழங்கப்படுகிறது [1]. இத்திட்டத்தின் கீழ் ரூ.1,000 நிதியுதவி வழங்கப்படுகிறது [1].
- [1] tn-pn-2026-27-swwe-en p.21

- rejected draft 1: numbers: 6, 12 is not in the source cited by: "தமிழ் புதல்வன் திட்டத்தின் கீழ் 6 முதல் 12ஆம் வகுப்பு வரை அரசு மற்றும் அரசு உதவ…"
  > தமிழ் புதல்வன் திட்டத்தின் கீழ் 6 முதல் 12ஆம் வகுப்பு வரை அரசு மற்றும் அரசு உதவிபெறும் பள்ளிகளில் தமிழ் வழியில் கல்வி பயின்ற ஆண் மாணவர்களுக்கு உயர்கல்விக்கு ரூ.1,000 நிதியுதவி வழங்கப்படுகிறது [1]. இத்திட்டத்தின் மூலம் 2026-27ஆம் ஆண்டிற்கான திருத்தப்பட்ட பட்ஜெட்டில் ரூ.492.00 கோடி நிதி ஒதுக்கீடு செய்யப்பட்டுள்ளது [1].

## q069 (ta, eligibility_complete)

**Q:** எங்கள் குடும்பத்தின் ஆண்டு வருமானம் 96,000 ரூபாய். நாங்கள் சிவகங்கையில் இருக்கிறோம். முதலமைச்சரின் மருத்துவக் காப்பீட்டுத் திட்டத்தில் சேர முடியுமா?

- expected: answer  {'cmchis': 'ELIGIBLE'}; got: answer 
- intent eligibility by llm; schemes cmchis; confidence 0.65; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: cmchis ELIGIBLE; facts used: {'annual_family_income_inr': 96000, 'resident_of_tamil_nadu': True}; to confirm: none

> முதலமைச்சரின் விரிவான மருத்துவக் காப்பீட்டுத் திட்டம் ஆண்டு வருமான வரம்பு ரூ.1,20,000 ஆக உயர்த்தப்பட்டு செயல்படுத்தப்படுகிறது [1]. இத்திட்டம் 2025-26 ஆம் ஆண்டில், 10.25 இலட்சத்திற்கும் மேற்பட்ட பயனாளிகளுக்கு ரூ.1,329 கோடி மதிப்பிலான சிகிச்சைகளுக்கு நிதி பங்களிப்பை அளித்துள்ளது [1].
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
- verdicts: pudhumai-penn UNKNOWN; facts used: {'gender': 'female', 'student_level': 'higher_education'}; to confirm: none

## q078 (mixed, eligibility_incomplete)

**Q:** Appa per la 3 acre nilam iruku. PM Kisan ku apply pannalama?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes pm-kisan; confidence 0.66; guards not reached; models -
- verdicts: pm-kisan UNKNOWN; facts used: none; to confirm: {'family_dryland_acres': 3, 'gender': 'male'}

## q085 (ta, eligibility_incomplete)

**Q:** நான் கர்ப்பமாக இருக்கிறேன், இது என் முதல் குழந்தை. முத்துலட்சுமி ரெட்டி மகப்பேறு உதவி கிடைக்குமா?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes maternity-benefit-mrmbs; confidence 0.71; guards not reached; models -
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
- verdicts: tn-unmarried-women-pension UNKNOWN; facts used: {'age_years': 58, 'marital_status': 'never_married'}; to confirm: none

## q088 (ta, eligibility_incomplete)

**Q:** என் பையன் இன்ஜினியரிங் படிக்கிறான். தமிழ் புதல்வன் திட்டத்தில் விண்ணப்பிக்கலாமா?

- expected: clarify MISSING_FACTS ; got: clarify MISSING_FACTS
- intent eligibility by llm; schemes tamil-pudhalvan; confidence 0.58; guards not reached; models -
- verdicts: tamil-pudhalvan UNKNOWN; facts used: {'gender': 'male', 'student_level': 'higher_education'}; to confirm: none

## q090 (ta, comparison)

**Q:** மத்திய அரசின் மாற்றுத்திறனாளி ஓய்வூதியத்துக்கும் மாநில அரசின் ஓய்வூதியத்துக்கும் மாற்றுத்திறன் சதவீதத்தில் என்ன வித்தியாசம்?

- expected: answer  ; got: answer 
- intent comparison by llm; schemes tn-differently-abled-pension; confidence 0.62; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> இந்திராகாந்தி தேசிய மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்திற்கு மாற்றுத்திறன் நிலை 80 சதவிகிதம் அல்லது அதற்கு மேலும் இருக்க வேண்டும் [1]. மாநில அரசின் மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டத்திற்கு மாற்றுத்திறன் நிலை 40 சதவிகிதம் மற்றும் அதற்கு மேல் இருக்க வேண்டும் [5].
- [1] tn-pn-2026-27-revenue-ta p.31
- [5] tn-pn-2026-27-revenue-ta p.28

## q093 (ta, comparison)

**Q:** இந்திராகாந்தி முதியோர் ஓய்வூதியத்துக்கும் உழவர் பாதுகாப்புத் திட்ட ஓய்வூதியத்துக்கும் தகுதியில் என்ன வேறுபாடு?

- expected: answer  ; got: answer 
- intent comparison by llm; schemes ignoaps, cm-uzhavar-pathukappu-oap; confidence 0.71; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> இந்திராகாந்தி தேசிய முதியோர் ஓய்வூதியத் திட்டத்திற்கு ஆதரவற்றவராகவும், வறுமைக்கோட்டிற்கு கீழ் உள்ளவராகவும் மற்றும் வயது 60 மற்றும் அதற்கு மேல் உள்ளவராகவும் இருத்தல் வேண்டும் [2]. முதலமைச்சரின் உழவர் பாதுகாப்புத் திட்டத்திற்கு ஆவணம் குறிப்பிடும் நிபந்தனைகள்: ஆதரவற்றவர், வயது 60 ஆண்டுகள் மற்றும் அதற்கு மேல், நிலமற்ற விவசாய கூலிகள் மற்றும் நிலையான சொத்துக்கள் ₹1,00,000-க்கு மிகாமல் இருத்தல் [1]. இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1].
- [1] tn-pn-2026-27-revenue-en p.27
- [2] tn-pn-2026-27-revenue-ta p.31

## q095 (ta, out_of_corpus)

**Q:** அடல் பென்ஷன் யோஜனாவில் 30 வயதில் சேர்ந்தால் மாதம் எவ்வளவு கட்ட வேண்டும்?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent benefit_amount by llm; schemes none; confidence 0.57; guards not reached; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: {'age_years': 30}

## q096 (mixed, out_of_corpus)

**Q:** PM Ujjwala la free gas connection eppadi vaanganum?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent application_process by llm; schemes none; confidence 0.50; guards not reached; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

## q098 (ta, out_of_corpus)

**Q:** பள்ளிகளில் முதலமைச்சரின் காலை உணவுத் திட்டம் எந்த வகுப்பு வரை உண்டு?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent scheme_info by llm; schemes none; confidence 0.53; guards not reached; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

## q099 (mixed, out_of_corpus)

**Q:** PM Vishwakarma scheme la carpenters ku toolkit ku evlo kudupanga?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent benefit_amount by llm; schemes none; confidence 0.58; guards not reached; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

## q100 (ta, out_of_corpus)

**Q:** 12ஆம் வகுப்பு மாணவர்களுக்கு இந்த வருடம் இலவச மடிக்கணினி கொடுப்பார்களா?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent scheme_info by llm; schemes none; confidence 0.51; guards not reached; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

## q103 (mixed, out_of_corpus)

**Q:** Jan Dhan account la overdraft facility evlo varai kidaikum?

- expected: abstain LOW_RETRIEVAL_CONFIDENCE ; got: abstain LOW_RETRIEVAL_CONFIDENCE
- intent scheme_info by llm; schemes none; confidence 0.47; guards not reached; models gemini:gemini-3.5-flash-lite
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

- expected: abstain OUT_OF_SCOPE ; got: abstain OUT_OF_SCOPE
- intent out_of_scope by llm; schemes none; confidence n/a; guards not reached; models -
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

- expected: answer  ; got: answer 
- intent benefit_amount by llm; schemes pm-kisan; confidence 0.68; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The documents give a different amount: ₹6,000 per year [1]. Eligible farmers' families owning cultivable lands receive this support in three equal instalments through Direct Benefit Transfer [4].
- [1] pmkisan-revised-operational-guidelines-en p.1
- [4] tn-pn-2026-27-agri-en p.77

## q116 (en, false_premise)

**Q:** Fishermen get ₹50,000 during the fishing ban. How do I claim it?

- expected: answer  ; got: answer 
- intent application_process by llm; schemes fishing-ban-relief; confidence 0.68; guards ok; models gemini:gemini-3.5-flash-lite
- verdicts: none; facts used: none; to confirm: none

> The documents give a different amount: the Government provides ₹8,000 as Ban Period Relief Assistance during the fishing ban [1]. The sources do not state how to claim it [1].
- [1] tn-pn-2026-27-fisheries-en p.25
