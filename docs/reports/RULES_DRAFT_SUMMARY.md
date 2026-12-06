# Rule drafts: summary

Written by `uv run brace rules draft`. Do not edit by hand.

- Rules version `92cdb5b5cf02`: 22 rules, 0 verified.
- **10 of 22 rules can reach ELIGIBLE.** The others always stop at UNKNOWN (RULE_UNCLEAR) or NOT_ELIGIBLE, because the documents leave something undefined. Their open questions say what.

| Scheme | Status | Conditions | Unclear | Can be ELIGIBLE | Cases: human / generated |
|---|---|---|---|---|---|
| `bc-mbc-scholarships` | draft | 39 | 5 | yes | 0 / 15 |
| `cm-uzhavar-pathukappu-oap` | draft | 4 | 2 | no | 0 / 6 |
| `cmchis` | draft | 1 | 0 | yes | 0 / 4 |
| `da-maintenance-grant` | draft | 12 | 0 | yes | 0 / 8 |
| `da-unemployment-relief` | draft | 4 | 0 | yes | 0 / 7 |
| `fishermen-savings-relief` | draft | 2 | 2 | no | 0 / 4 |
| `fishing-ban-relief` | draft | 1 | 1 | no | 0 / 3 |
| `free-sewing-machine` | draft | 3 | 2 | no | 0 / 7 |
| `igndps` | draft | 3 | 0 | yes | 0 / 7 |
| `ignoaps` | draft | 2 | 1 | no | 0 / 5 |
| `ignwps` | draft | 5 | 2 | no | 0 / 7 |
| `magalir-urimai-thittam` | draft | 8 | 3 | no | 0 / 8 |
| `maternity-benefit-mrmbs` | draft | 9 | 3 | yes | 0 / 7 |
| `nfbs` | draft | 1 | 1 | no | 0 / 3 |
| `pm-kisan` | draft | 9 | 1 | yes | 0 / 8 |
| `pmay-g` | draft | 2 | 1 | no | 0 / 5 |
| `pudhumai-penn` | draft | 5 | 0 | yes | 0 / 6 |
| `tamil-pudhalvan` | draft | 5 | 0 | yes | 0 / 6 |
| `tn-deserted-wives-pension` | draft | 8 | 3 | no | 0 / 8 |
| `tn-destitute-widow-pension` | draft | 6 | 3 | no | 0 / 8 |
| `tn-differently-abled-pension` | draft | 5 | 0 | yes | 0 / 10 |
| `tn-unmarried-women-pension` | draft | 6 | 3 | no | 0 / 6 |

## Open questions

**Scholarship schemes for Backward Classes, Most Backward Classes and Denotified Communities students** (`bc-mbc-scholarships`)
- One file covers seven scholarships, so ELIGIBLE means "at least one of them". Should they be split into separate schemes?
- The post-matric PM-YASASVI details start after p.17, outside the ingested pages (11-17), so most college students get UNKNOWN. Extend the page scope.
- Exam fees: the Rs.2.50 lakh limit is stated only for Backward Class students.
- The draft treats "parental annual income" as family income.
- Is the Class 6 incentive (p.12) also limited to Government / aided schools in rural areas?

**Chief Minister's Uzhavar Pathukappu Thittam (OAP)** (`cm-uzhavar-pathukappu-oap`)
- The Policy Note says "destitute" but does not define it, so the verdict can never be ELIGIBLE. Add the Government Order that defines it.
- The free-house note (p.29-30) is printed under the NSAP table. Does it also apply to this State pension?
- The page does not say on which date age is counted; the draft uses the application date.

**Chief Minister's Comprehensive Health Insurance Scheme** (`cmchis`)
- p.21 is a summary that gives only the income ceiling. Is that enough for an ELIGIBLE verdict, or should other conditions be added as unclear?
- The page does not say whether the ceiling is for the family or the person; the draft uses family income.

**Maintenance Grant for Differently Abled Persons** (`da-maintenance-grant`)
- The table lists six categories. People with more than one disability are not covered by a separate row.

**Unemployment Relief Assistance for Educated Differently Abled Persons** (`da-unemployment-relief`)
- The relief lasts at most 10 years (p.61). The draft does not ask how long someone has already received it.
- The pages give no minimum disability percentage.

**Savings-cum-Relief Scheme for Marine Fishermen** (`fishermen-savings-relief`)
- The page does not say who can enrol, so the verdict can never be ELIGIBLE.
- Should the fisherwomen's scheme (p.27-28) be its own scheme?

**Fishing Ban Period Relief Assistance** (`fishing-ban-relief`)
- The page does not say how a family enrols (registration, cooperative or board membership), so the verdict can never be ELIGIBLE.

**Annai Sathyavani Muthu Ammaiyar Ninaivu Free Supply of Sewing Machine Scheme** (`free-sewing-machine`)
- "eligible" is not defined (income limit, training certificate, priority order), so the verdict can never be ELIGIBLE. Add the Government Order.
- The draft applies the 20 to 40 age limit to every group; the Tamil edition (p.32) supports that reading.
- The page does not say on which date age is counted; the draft uses the application date.

**Indira Gandhi National Disability Pension Scheme** (`igndps`)
- The page does not say on which date age is counted; the draft uses the application date.

**Indira Gandhi National Old Age Pension Scheme** (`ignoaps`)
- The Policy Note says "destitute" but does not define it, so the verdict can never be ELIGIBLE. Add the Government Order that defines it.
- The page does not say on which date age is counted; the draft uses the application date.

**Indira Gandhi National Widow Pension Scheme** (`ignwps`)
- The Policy Note says "destitute" but does not define it, so the verdict can never be ELIGIBLE. Add the Government Order that defines it.
- The page does not say on which date age is counted; the draft uses the application date.

**Magalir Urimai Thittam** (`magalir-urimai-thittam`)
- The Policy Note mentions ineligible categories but never lists them, so the verdict can never be ELIGIBLE. Add the scheme's Government Order.
- p.52 suggests women who are pensioners themselves are not covered. The draft leaves this inside the "ineligible categories" gap.
- "less than five acres of wetland or less than ten acres of dryland": are both limits needed, or is one enough?

**Dr. Muthulakshmi Reddy Maternity Benefit Scheme** (`maternity-benefit-mrmbs`)
- "other eligible low-income categories" is not defined, so a woman outside the named groups gets UNKNOWN, never NOT_ELIGIBLE.
- Table 6.1 varies the amount by number of children and for mothers from other States; the draft does not model amounts.

**National Family Benefit Scheme** (`nfbs`)
- p.29 gives only "Bread winner of the Below Poverty Line family, Age: 18 to 59 years": no event, no amount, no applicant. Add the NSAP guidelines.

**Pradhan Mantri Kisan Samman Nidhi** (`pm-kisan`)
- The guidelines are dated 29.03.2020. The 5-year freeze on land changes ended on 01.02.2024; has a newer cut-off been notified?
- The NRI exclusion is stated for new beneficiaries only.

**Pradhan Mantri Awaas Yojana - Gramin** (`pmay-g`)
- "eligible" is not defined (the official beneficiary list is not in the corpus), so the verdict can never be ELIGIBLE.
- The State also pays ₹1.20 lakh towards RCC roofing (p.209); the benefit line shows only the scheme's unit assistance.

**Moovalur Ramamirtham Ammaiyar Higher Education Assistance Scheme - Pudhumai Penn** (`pudhumai-penn`)
- The English pages do not list which courses or institutions count as higher education.
- The English page states ₹1,000 without a period; the Tamil edition says monthly (swwe-ta). Confirm the benefit text.

**Tamil Pudhalvan Scheme** (`tamil-pudhalvan`)
- The English pages do not list which courses or institutions count as higher education.
- The English page states ₹1,000 without a period; the Tamil edition says monthly (swwe-ta). Confirm the benefit text.

**Destitute/Deserted Wives Pension Scheme** (`tn-deserted-wives-pension`)
- The Policy Note says "destitute" but does not define it, so the verdict can never be ELIGIBLE. Add the Government Order that defines it.
- The free-house note (p.29-30) is printed under the NSAP table. Does it also apply to this State pension?
- The page does not say on which date age is counted; the draft uses the application date.
- Does "not less than 5 years" apply only to deserted wives (as drafted) or also to divorced ones?

**Destitute Widow Pension Scheme** (`tn-destitute-widow-pension`)
- The Policy Note says "destitute" but does not define it, so the verdict can never be ELIGIBLE. Add the Government Order that defines it.
- The free-house note (p.29-30) is printed under the NSAP table. Does it also apply to this State pension?
- The page does not say on which date age is counted; the draft uses the application date.

**Differently Abled Pension Scheme** (`tn-differently-abled-pension`)
- The page does not say on which date age is counted; the draft uses the application date.

**Pension to Poor Unmarried Women of age 50 years and above** (`tn-unmarried-women-pension`)
- The Policy Note says "destitute" but does not define it, so the verdict can never be ELIGIBLE. Add the Government Order that defines it.
- The free-house note (p.29-30) is printed under the NSAP table. Does it also apply to this State pension?
- The page does not say on which date age is counted; the draft uses the application date.
