# Registry probe: the LLM's search variants

Before: the question only. After: plus `query_en` and `query_ta` from gemini:gemini-3.5-flash-lite.
No scheme filter. A proxy (scheme names, cited pages), not Recall@k.

| form | N | hit@5 before | hit@5 after | mrr@10 before | mrr@10 after |
|---|---|---|---|---|---|
| en | 22 | 1.000 | 1.000 | 0.977 | 0.924 |
| ta | 22 | 1.000 | 1.000 | 0.833 | 0.886 |
| tanglish | 22 | 0.455 | 0.955 | 0.393 | 0.722 |

Queries the LLM did not answer (searched with the question only): 0.

| query | before | after | query_en | query_ta |
|---|---|---|---|---|
| ignoaps:en | 1 | 1 | Indira Gandhi National Old Age Pension Scheme | இந்திரா காந்தி தேசிய முதியோர் உதவித்தொகை திட்டம் |
| ignoaps:ta | 1 | 1 | Indira Gandhi National Old Age Pension Scheme | இந்திராகாந்தி தேசிய முதியோர் ஓய்வூதியத் திட்டம் |
| ignoaps:tanglish | 0 | 1 | old age pension | முதியோர் உதவித்தொகை |
| ignwps:en | 1 | 1 | Indira Gandhi National Widow Pension Scheme | இந்திரா காந்தி தேசிய விதவை உதவித்தொகை திட்டம் |
| ignwps:ta | 1 | 1 | Indira Gandhi National Widow Pension Scheme | இந்திராகாந்தி தேசிய விதவையர் ஓய்வூதியத் திட்டம் |
| ignwps:tanglish | 1 | 1 | Indira Gandhi widow scheme eligibility | இண்டிரா காந்தி விதவை ஓய்வூதியம் தகுதி |
| igndps:en | 1 | 1 | Indira Gandhi National Disability Pension Scheme details | இந்திரா காந்தி தேசிய மாற்றுத்திறனாளி உதவித்தொகை திட்டம் |
| igndps:ta | 1 | 1 | Indira Gandhi National Disability Pension Scheme | இந்திராகாந்தி தேசிய மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டம் |
| igndps:tanglish | 0 | 1 | Indira Gandhi National Disability Pension Scheme information | இந்திரா காந்தி தேசிய மாற்றுத்திறனாளி ஓய்வூதியம் திட்டம் பற்றிய விவரங்கள் |
| nfbs:en | 1 | 1 | National Family Benefit Scheme | தேசிய குடும்ப நல உதவித்தொகை திட்டம் |
| nfbs:ta | 1 | 1 | National Family Benefit Scheme | தேசிய குடும்பநலத் திட்டம் |
| nfbs:tanglish | 0 | 1 | National Family Welfare Programme | தேசிய குடும்ப நலத் திட்டம் |
| tn-differently-abled-pension:en | 1 | 1 | Differently Abled Pension Scheme details | மாற்றுத்திறனாளி உதவித்தொகை திட்டம் விவரங்கள் |
| tn-differently-abled-pension:ta | 1 | 1 | Differently abled persons pension scheme | மாற்றுத் திறனாளிகள் ஓய்வூதியத் திட்டம் |
| tn-differently-abled-pension:tanglish | 0 | 1 | differently abled pension | மாற்றுத்திறனாளி ஓய்வூதியம் |
| tn-destitute-widow-pension:en | 1 | 1 | Destitute Widow Pension Scheme | டெஸ்டிட்யூட் விதவை ஓய்வூதிய திட்டம் |
| tn-destitute-widow-pension:ta | 1 | 1 | Destitute Widow Pension Scheme details | ஆதரவற்ற விதவையர் ஓய்வூதியத் திட்டம் விவரங்கள் |
| tn-destitute-widow-pension:tanglish | 0 | 1 | destitute widow pension | ஆதறவற்ற விதவையர் ஓய்வூதியம் |
| cm-uzhavar-pathukappu-oap:en | 1 | 1 | Chief Minister's Uzhavar Pathukappu Thittam | முதலமைச்சரின் உழவர் பாதுகாப்புத் திட்டம் |
| cm-uzhavar-pathukappu-oap:ta | 1 | 1 | Chief Minister Farmers Security Scheme | முதலமைச்சரின் உழவர் பாதுகாப்புத் திட்டம் |
| cm-uzhavar-pathukappu-oap:tanglish | 1 | 1 | Uzhavar Pathukappu Thittam details | உழவர் பாதுகாப்புத் திட்டம் விவரங்கள் |
| tn-deserted-wives-pension:en | 1 | 1 | Destitute/Deserted Wives Pension Scheme | தவிர்க்கப்பட்ட/விலகப்பட்ட மனைவிகளுக்கான ஓய்வூதியத் திட்டம் |
| tn-deserted-wives-pension:ta | 1 | 1 | Destitute and deserted women pension scheme | ஆதரவற்ற மற்றும் கணவரால் கைவிடப்பட்ட பெண்களுக்கான ஓய்வூதியத் திட்டம் |
| tn-deserted-wives-pension:tanglish | 0 | 1 | Deserted wives pension scheme details | கணவனால் கைவிடப்பட்ட பெண்கள் ஓய்வூதியம் |
| tn-unmarried-women-pension:en | 1 | 1 | Pension to Poor Unmarried Women of age 50 years and above | 50 வயது மற்றும் அதற்கு மேற்பட்ட ஏழை திருமணமாகாத பெண்களுக்கான உதவித்தொகை |
| tn-unmarried-women-pension:ta | 1 | 1 | Pension scheme for unmarried poor women above 50 years of age | 50 வயதிற்கு மேற்பட்ட திருமணமாகாத ஏழை பெண்களுக்கான ஓய்வூதிய திட்டம் |
| tn-unmarried-women-pension:tanglish | 0 | 1 | unmarried women pension scheme | திருமணமாகாத பெண்கள் ஓய்வூதியம் |
| magalir-urimai-thittam:en | 1 | 1 | Magalir Urimai Thittam details | மகள் உரிமைத் திட்டம் விவரங்கள் |
| magalir-urimai-thittam:ta | 1 | 1 | Magalir Urimai Thittam scheme details | மகளிர் உரிமைத் திட்டம் விவரங்கள் |
| magalir-urimai-thittam:tanglish | 1 | 1 | Magalir Urimai Thogai scheme details | மகளிர் உரிமைத்தொகை திட்டம் |
| pudhumai-penn:en | 1 | 1 | Moovalur Ramamirtham Ammaiyar Higher Education Assistance Scheme Pudhumai Penn details | மூவலூர் ராமமிர்தம் அம்மையார் உயர்கல்வி உறுதித் திட்டம் புதுமை பெண் |
| pudhumai-penn:ta | 1 | 1 | Moovalur Ramamirtham Ammaiyar Higher Education Assurance Scheme - Pudhumai Penn Scheme | மூவலூர் இராமாமிர்தம் அம்மையார் உயர்கல்வி உறுதித்திட்டம் புதுமைப்பெண் திட்டம் |
| pudhumai-penn:tanglish | 1 | 1 | pudhumai penn scheme | புதுமைப் பெண் திட்டம் |
| tamil-pudhalvan:en | 1 | 1 | Tamil Pudhalvan Scheme details | தமிழ் புதல்வன் திட்டம் விவரங்கள் |
| tamil-pudhalvan:ta | 1 | 1 | Tamil Pudhalvan scheme | தமிழ் புதல்வன் திட்டம் |
| tamil-pudhalvan:tanglish | 1 | 1 | Tamil Pudhalvan scheme details | தமிழ் புதல்வன் திட்டம் விவரங்கள் |
| free-sewing-machine:en | 1 | 1 | Annai Sathyavani Muthu Ammaiyar Ninaivu Free Supply of Sewing Machine Scheme details | அன்னை சத்தியவாணி முத்து அம்மையார் நினைவு விலையில்லா தையல் இயந்திரம் வழங்கும் திட்டம் |
| free-sewing-machine:ta | 1 | 1 | Anni Sathiyavani Muthu Ammaiyar Memorial Free Sewing Machine Distribution Scheme | அன்னை சத்தியவாணி முத்து அம்மையார் நினைவு இலவச தையல் இயந்திரம் வழங்கும் திட்டம் |
| free-sewing-machine:tanglish | 0 | 1 | Ilavasa Thaiyal Iyanthiram scheme | இலவசத் தாயல் இயந்திரம் திட்டம் |
| da-maintenance-grant:en | 1 | 1 | Maintenance Grant for Differently Abled Persons | வேறுபட்ட திறனாளிகளுக்கான பராமரிப்பு உதவி |
| da-maintenance-grant:ta | 1 | 1 | care allowance scheme | பராமரிப்பு உதவித்தொகை திட்டம் |
| da-maintenance-grant:tanglish | 0 | 1 | paramarippu uthavithogai | பரமரிப்பு உதவித்தொகை |
| da-unemployment-relief:en | 1 | 1 | Unemployment Relief Assistance for Educated Differently Abled Persons | கல்வி பெற்ற மாற்றுத் திறனாளிகளுக்கான வேலைவாய்ப்பு உதவி |
| da-unemployment-relief:ta | 1 | 1 | Compensation amount for educated unemployed persons with disabilities | படித்த வேலைவாய்ப்பற்ற மாற்றுத் திறனாளிகளுக்கான நிவாரணத் தொகை |
| da-unemployment-relief:tanglish | 1 | 0 | What is the Velaivai Paatra Maatruthiranal Nivaranathogai scheme? | வெளிவைப்பு மாறுதிரணாலி நிவாரணத் தொகை திட்டம் என்ன? |
| cmchis:en | 1 | 1 | Chief Minister's Comprehensive Health Insurance Scheme | முதன்மை அமைச்சரின் முழுமையான சுகாதார காப்பீட்டு திட்டம் |
| cmchis:ta | 1 | 1 | Chief Minister's comprehensive medical insurance scheme | முதலமைச்சரின் விரிவான மருத்துவக் காப்பீட்டுத் திட்டம் |
| cmchis:tanglish | 0 | 1 | What is the Muthalamaichar Maruthuva Kaapeetu Thittam scheme? | முத்தலாமைச்சர் மருத்துவ காப்பீட்டு திட்டம் என்ன? |
| maternity-benefit-mrmbs:en | 1 | 1 | Dr. Muthulakshmi Reddy Maternity Benefit Scheme details | டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு நிதி உதவி திட்டம் விவரங்கள் |
| maternity-benefit-mrmbs:ta | 1 | 1 | Dr. Muthulakshmi Reddy Maternity Assistance Scheme | டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு நிதியுதவித் திட்டம் |
| maternity-benefit-mrmbs:tanglish | 1 | 1 | Muthulakshmi Reddy Maternity Benefit Scheme details | முத்துலெட்சுமி ரெட்டி மகப்பேறு உதவித்தொகை விவரங்கள் |
| bc-mbc-scholarships:en | 1 | 1 | Scholarship schemes for Backward Classes, Most Backward Classes and Denotified Communities students | ப问்படுத்தப்பட்ட வகுப்பினர், மிகவும் பிற்படுத்தப்பட்ட வகுப்பினர் மற்றும் சீர்மரபினர் மாணவர்களுக்கான கல்வி உதவித்தொகை திட்டங்கள் |
| bc-mbc-scholarships:ta | 1 | 1 | educational scholarship schemes for backward classes, most backward classes, and denotified communities students | பிற்படுத்தப்பட்டோர் மிகப்பிற்படுத்தப்பட்டோர் மற்றும் சீர்மரபினர் மாணவர்களுக்கான கல்வி உதவித்தொகைத் திட்டங்கள் |
| bc-mbc-scholarships:tanglish | 1 | 1 | BC MBC scholarship details | பிசி எம்பிசி கல்வி உதவித்தொகை விவரங்கள் |
| pm-kisan:en | 1 | 1 | Pradhan Mantri Kisan Samman Nidhi | பிரதான் மந்திரி கிசான் சம்மான் நிதி |
| pm-kisan:ta | 1 | 1 | Pradhan Mantri Kisan Samman Nidhi scheme | பிரதம மந்திரி கிசான் சம்மான் நிதி திட்டம் |
| pm-kisan:tanglish | 1 | 1 | PM Kisan scheme details | பிஎம் கிசான் திட்டம் |
| fishing-ban-relief:en | 1 | 1 | Fishing Ban Period Relief Assistance | மீன்பிடி தடைக்கால நிவாரண உதவி |
| fishing-ban-relief:ta | 1 | 1 | Fishing ban period relief amount | மீன்பிடி தடைக்கால நிவாரணத் தொகை |
| fishing-ban-relief:tanglish | 0 | 1 | Fishing ban relief assistance | மீன்பிடி தடைக்கால நிவாரணம் |
| fishermen-savings-relief:en | 1 | 1 | Savings-cum-Relief Scheme for Marine Fishermen details | கடல் மீனவர்களுக்கான சேமிப்பு மற்றும் நிவாரணத் திட்டம் விவரங்கள் |
| fishermen-savings-relief:ta | 1 | 1 | Marine fisher savings and relief scheme | கடல் மீனவர் சேமிப்பு மற்றும் நிவாரணத் திட்டம் |
| fishermen-savings-relief:tanglish | 0 | 1 | Fishermen Savings and Relief Scheme details | மீனவர் சேமிப்பு மற்றும் நிவாரணத் திட்டம் விவரங்கள் |
| pmay-g:en | 1 | 1 | Pradhan Mantri Awaas Yojana Gramin | ப்பிரதான் மந்திரி ஆவாஸ் யோஜனா கிராமின் |
| pmay-g:ta | 1 | 1 | Pradhan Mantri Awas Yojana - Gramin | பிரதம மந்திரி ஆவாஸ் யோஜனா - கிராமின் |
| pmay-g:tanglish | 1 | 1 | PM Awas Yojana scheme details | பிரதான் மந்திரி ஆவாஸ் யோஜனா திட்டம் |
