# Scheme candidates for BRACE v1 (Phase 01 · task 01.1)

Researched 2026-12-03 by Claude for the human's decision **D1** (pick the final 20–30).
Every row was checked against an official PDF fetched in this session (HTTP 200, `application/pdf`),
except where it says **UNVERIFIED**. Nothing below was filled from memory.

## How to read this
- **Source key**: the document the row was checked against. Page numbers are 1-based PDF page indexes of
  the **English** edition (as a PDF viewer shows them), not the printed page numbers.
- **Active evidence**: all TN rows cite a *2026-27 Policy Note* (tabled in the 2026 Assembly session; PDF
  creation dates Aug 2026) that reports the scheme as running and/or gives a 2026-27 allocation.
- **Eligibility in source**: `explicit` = age / income / category conditions are stated in the document;
  `partial` = some conditions; `summary` = target group only (a G.O. would be needed for rules).
- **Tamil names** are left blank on purpose. The Tamil editions' text layer is broken (legacy-font glyph
  mapping, e.g. `சபண்களின்` where the page shows a different word), so names cannot be copied from text.
  They will be read from rendered page images of the TA edition for the selected schemes (task 01.6) and
  reviewed by a Tamil speaker.
- ★ = Claude's recommendation (explicit eligibility, TA + EN available, adds beneficiary diversity).

## Source documents (all official; HEAD-checked 2026-12-03)
| Key | Document | Languages | URL (EN; TA = same with `_t_`) | Notes |
|---|---|---|---|---|
| REV | Revenue & Disaster Management Dept., Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/revenue_e_pn_2026_27.pdf | 232 pp EN / 250 pp TA. §2.11 Social Security Schemes, eligibility Tables 2.2–2.4 (pp 27–30) |
| SPI | Special Programme Implementation Dept., Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/spi_e_pn_2026_27.pdf | 56 pp EN / 72 pp TA |
| SWWE | Social Welfare & Women Empowerment Dept., Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/swwe_e_pn_2026_27.pdf | 163 pp EN / 200 pp TA |
| WDAP | Dept. for the Welfare of Differently Abled Persons, Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/wdap_e_pn_2026_27.pdf | 107 pp EN |
| HFW | Health & Family Welfare Dept., Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/hfw_e_pn_2026_27.pdf | **640 pp** EN (large) |
| BCMBC | BC, MBC & Minorities Welfare Dept., Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/bcmbc_e_pn_2026_27.pdf | 70 pp EN |
| ADTW | Adi Dravidar & Tribal Welfare Dept., Policy Note **2025-26** | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/adtw_e_pn_2025_26.pdf | 181 pp EN. **No 2026-27 edition found** (`adtw_e_pn_2026_27.pdf` → 404) |
| AGRI | Agriculture–Farmers Welfare Dept., Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/agri_e_pn_2026_27.pdf | 321 pp EN |
| FISH | Fisheries Dept., Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/fisheries_e_pn_2026_27.pdf | 173 pp EN |
| LWSD | Labour Welfare & Skill Development Dept., Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/lwsd_e_pn_2026_27.pdf | 217 pp EN |
| RD | Rural Development & Panchayat Raj Dept., Policy Note 2026-27 | en, ta | https://cms.tn.gov.in/cms_migrated/document/docfiles/rd_e_pn_2026_27.pdf | 17 MB. Also on tnrd.tn.gov.in (`42--PN-RuralDev PN-2026-27--ENG--WEB.pdf` / `--TAM--WEB.pdf`) |
| PMK | PM-KISAN Revised Operational Guidelines (Govt. of India) | en | https://pmkisan.gov.in/Documents/RevisedPM-KISANOperationalGuidelines(English).pdf | Revised 29.03.2020 per search snippet (date to confirm in the PDF) |

Also checked: `hud`, `coop`, `mw` 2026-27 notes exist (not mined). `wcd.nic.in` (Mission Shakti / PMMVY
guidelines) did **not resolve** from this machine on 2026-12-03.

## Candidates (37)
| # | ★ | Proposed scheme_id | Name (EN, as in source) | Level | Department | Beneficiary group | Source · pages | Eligibility in source | Active evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ★ | `ignoaps` | Indira Gandhi National Old Age Pension Scheme (IGNOAPS) | Central (NSAP), state top-up | Revenue & DM | Elderly, BPL | REV p29–30 | explicit (destitute, BPL, 60+) | REV 2026-27 Table 2.3; pension split by age band (p30) | Amount = central + state share (Table 2.4) |
| 2 | ★ | `ignwps` | Indira Gandhi National Widow Pension Scheme (IGNWPS) | Central (NSAP) | Revenue & DM | Widows, BPL | REV p29–30 | explicit (destitute widow, BPL, 40+) | REV 2026-27 Table 2.3 | |
| 3 | ★ | `igndps` | Indira Gandhi National Disability Pension Scheme (IGNDPS) | Central (NSAP) | Revenue & DM | PwD, BPL | REV p29–30 | explicit (80%+, BPL, 18+) | REV 2026-27 Table 2.3 | |
| 4 | ★ | `nfbs` | National Family Benefit Scheme (NFBS) | Central (NSAP) | Revenue & DM | Families who lost the breadwinner | REV p29 | explicit (BPL breadwinner aged 18–59) | REV 2026-27 Table 2.3 | Benefit amount not seen in REV: needs a second source |
| 5 | ★ | `tn-differently-abled-pension` | Differently Abled Pension Scheme (DAPS) | State | Revenue & DM | PwD | REV p27, p30 | explicit (40%+, 18+, income ≤ stated limit if self-employed) | REV 2026-27 Table 2.2 | Distinct from WDAP maintenance grant (#23) |
| 6 | ★ | `tn-destitute-widow-pension` | Destitute Widow Pension Scheme (DWPS) | State | Revenue & DM | Widows | REV p27, p30 | explicit (age, fixed-asset limit) | REV 2026-27 Table 2.2 | |
| 7 | ★ | `cm-uzhavar-pathukappu-oap` | Chief Minister's Uzhavar Pathukappu Thittam – OAP | State | Revenue & DM | Landless agricultural labourers, elderly | REV p27, p30 | explicit (60+, landless, asset limit) | REV 2026-27 Table 2.2 | |
| 8 | ★ | `tn-deserted-wives-pension` | Destitute/Deserted Wives Pension Scheme (DDWPS) | State | Revenue & DM | Deserted/divorced women | REV p27, p30 | explicit (30+, ≥5 yrs deserted or court separation, asset limit) | REV 2026-27 Table 2.2 | |
| 9 | ★ | `tn-unmarried-women-pension` | Pension to Poor Unmarried Women of age 50 years and above (UWP) | State | Revenue & DM | Unmarried women 50+ | REV p27–28, p30 | explicit | REV 2026-27 Table 2.2 | |
| 10 | | `sl-tamils-camp-pension` | Pension to Srilankan Tamils in Rehabilitation Camp | State | Revenue & DM | Refugees in camps | REV p28, p30 | partial (refers to OAP/DAP/DWP/DDWP criteria) | REV 2026-27 | Niche; depends on #5–8 |
| 11 | ★ | `magalir-urimai-thittam` | Magalir Urimai Thittam | State | Special Programme Implementation | Women (family-level criteria) | SPI p51–54 | explicit (family income, land, electricity use; inclusion clauses) | SPI 2026-27: ~1.31 crore women; 2026-27 earmark (p54) | Press/older docs call it "Kalaignar Magalir Urimai Thogai/Thittam": keep as alias. Exclusion list not in SPI: needs the G.O. for full rules |
| 12 | ★ | `pudhumai-penn` | Moovalur Ramamirtham Ammaiyar Higher Education Assistance Scheme – Pudhumai Penn | State | SWWE | Girl students (higher education) | SWWE p22 | partial (school type/medium, classes VI–XII, no income limit) | SWWE 2026-27 RBE allocation (p22) | SWWE p56: #12 and #13 extended to transgender students, with relaxed school/medium criteria |
| 13 | ★ | `tamil-pudhalvan` | Tamil Pudhalvan Scheme | State | SWWE | Boy students (higher education) | SWWE p22 | partial (as #12) | SWWE 2026-27 RBE allocation (p22) | |
| 14 | ★ | `intercaste-marriage-assistance` | Dr. Muthulakshmi Reddy Ninaivu Inter-Caste Marriage Assistance Scheme | State | SWWE | Inter-caste couples | SWWE p27–28 | summary (amount stated; conditions not) | SWWE 2026-27 RBE (four marriage schemes together, p28) | Rules need the G.O. |
| 15 | ★ | `widow-remarriage-assistance` | Dr. Dharmambal Ammaiyar Ninaivu Widow Remarriage Assistance Scheme | State | SWWE | Widows remarrying | SWWE p28 | summary | SWWE 2026-27 RBE (p28) | Rules need the G.O. |
| 16 | | `evr-maniammaiyar-marriage-assistance` | E.V.R. Maniammaiyar Ninaivu Marriage Assistance Scheme | State | SWWE | Daughters of poor widows | SWWE p28 | summary | SWWE 2026-27 RBE (p28) | Rules need the G.O. |
| 17 | | `annai-teresa-marriage-assistance` | Annai Teresa Ninaivu Marriage Assistance Scheme | State | SWWE | Orphan girls | SWWE p28 | summary | SWWE 2026-27 RBE (p28) | Rules need the G.O. |
| 18 | | `annan-seer` | Annan Seer Scheme | State | SWWE | Brides from poor/middle-income families | SWWE p29 | **none** (new scheme; benefit stated, eligibility not) | SWWE 2026-27 RBE allocation (p29) | New in 2026-27: eligibility **UNVERIFIED** until a G.O. is found |
| 19 | ★ | `free-sewing-machine` | Annai Sathyavani Muthu Ammaiyar Ninaivu Free Supply of Sewing Machine Scheme | State | SWWE | Widows, destitute/deserted women, EWS women | SWWE p27 | partial (target groups, age 20–40) | SWWE 2026-27 RBE allocation (p27) | |
| 20 | ★ | `girl-child-protection` | Chief Minister's Girl Child Protection Scheme | State | SWWE | Girl children / families | SWWE p34–35 | **UNVERIFIED** (only p34 intro read) | SWWE 2026-27 (p34) | Read p35+ before selecting |
| 21 | | `free-bus-travel-women` | Free bus travel for women | State | SWWE (Transport) | Women | SWWE p25 | summary (women, town buses) | SWWE 2026-27 (p25) | Good for Q&A; little for the wizard |
| 22 | | `transgender-welfare` | Transgender Welfare Board measures / Transgender identity card | State | SWWE | Transgender persons | SWWE p53 | summary | SWWE 2026-27 (p53) | No scheme with explicit eligibility found yet: **gap for PRD §8(d)** |
| 23 | ★ | `da-maintenance-grant` | Maintenance Grant for Differently Abled Persons | State | WDAP | PwD (six categories) | WDAP p58–60 | partial (six categories, no income ceiling; category table to read) | WDAP 2026-27 allocation | High Support Need allowance on p60 (could be a 2nd scheme) |
| 24 | ★ | `da-unemployment-relief` | Unemployment Relief Assistance for Educated Differently Abled Persons | State | WDAP | Unemployed educated PwD | WDAP p61 | explicit (registered ≥ 1 yr, amounts by qualification, max 10 yrs) | WDAP 2026-27 allocation (p62) | |
| 25 | | `da-marriage-assistance` | Marriage Assistance Scheme (Differently Abled) | State | WDAP | PwD and spouses | WDAP p62 | partial (text continues past p62) | WDAP 2026-27 | |
| 26 | ★ | `cmchis` | Chief Minister's Comprehensive Health Insurance Scheme (CMCHIS) | State (with central integration UNVERIFIED) | HFW | Low-income families | HFW p21 | partial (annual income ceiling stated) | HFW 2026-27 (2025-26 claims figures) | PM-JAY integration not found in HFW text: **UNVERIFIED** |
| 27 | ★ | `maternity-benefit-mrmbs` | Dr. Muthulakshmi Reddy Maternity Benefit Scheme (co-branded MRMBS–PMMVY 2.0) | State + Central | HFW | Pregnant and lactating women | HFW p96, p334 | partial (instalment conditions; "vulnerable" categories) | HFW 2026-27 | One scheme in TN covering PMMVY 2.0; central PMMVY guideline URL **UNVERIFIED** (wcd.nic.in unreachable) |
| 28 | ★ | `bc-mbc-scholarships` | Scholarship schemes for BC / MBC / DNC students | State | BCMBC | BC/MBC/DNC students | BCMBC p14 (+ nearby) | explicit (parental income limits per scheme) | BCMBC 2026-27 | Several sub-schemes: may need splitting |
| 29 | | `bc-mbc-free-bicycle` | Bicycle Distribution Scheme | State | BCMBC | Class 11 BC/MBC/DNC students | BCMBC p20 | partial | BCMBC 2026-27 allocation | |
| 30 | | `adw-post-matric-scholarship` | Post Matric Scholarship Scheme (Adi Dravidar students) | State + Central | ADTW | SC/ST students | ADTW **2025-26** p26 | partial (income limit not yet read) | **UNVERIFIED for 2026-27** (only the 2025-26 note found) | Important for diversity; activity must be confirmed |
| 31 | ★ | `pm-kisan` | Pradhan Mantri Kisan Samman Nidhi (PM-KISAN) | Central | Agriculture (implemented by TN) | Farmer families with cultivable land | AGRI p78; PMK (exclusions) | explicit in PMK (exclusion criteria) | AGRI 2026-27 p78 | PMK is English-only; AGRI gives TA + EN summary |
| 32 | ★ | `fishing-ban-relief` | Fishing Ban Period Relief Assistance | State | Fisheries | Marine fishers | FISH p25 | partial | FISH 2026-27 | |
| 33 | ★ | `fishermen-savings-relief` | Savings-cum-Relief Scheme for Marine Fishermen | State (+ central share UNVERIFIED) | Fisheries | Marine fishers | FISH p27 | partial (contribution + relief amounts) | FISH 2026-27 (2025-26 disbursement) | |
| 34 | | `construction-workers-board` | Tamil Nadu Construction Workers Welfare Board benefits | State (board) | LWSD | Registered construction workers | LWSD p63 (+ later) | **UNVERIFIED** (eligibility not located) | LWSD 2026-27 (p63 lists the board) | Workers are a PRD §8(d) group: worth a G.O./board doc search |
| 35 | ★ | `pmay-g` | Pradhan Mantri Awaas Yojana – Gramin (PMAY-G) | Central + State | Rural Development | Houseless / kutcha-house rural households | RD p209 | partial | RD 2026-27 | |
| 36 | | `vetri-veedu-thittam` | Vetri Veedu Thittam (new rural housing scheme) | State | Rural Development | Rural hut dwellers | RD p75 | partial (new; unit cost stated) | RD 2026-27 (first phase 2026-27) | New: rules may still be changing |
| 37 | | `pm-sym` | Pradhan Mantri Shram Yogi Maan-dhan (PM-SYM) | Central | Labour & Employment (GoI) | Unorganised workers | https://labour.gov.in/brief-pm-sym (HTML, 200) | **UNVERIFIED** (no official PDF found) | **UNVERIFIED** | Only secondary sources gave age/income: not used |

★ count: 25. (The D1 question said 26 by mistake; the starred rows are #1–9, 11–15, 19–20, 23–24, 26–28,
31–33, 35.)

## D1 outcome (2026-12-03)
The human chose **"starred, minus weak rules"**: the ★ set without #14 (inter-caste marriage), #15 (widow
remarriage) and #20 (girl child protection), whose eligibility is summary-only or unverified until their
G.O.s are found. Result: **22 schemes**, recorded in `data/schemes.selected.yaml`.

## Coverage of PRD §8(d) beneficiary groups by the ★ set
| Group | ★ schemes |
|---|---|
| Elderly | 1, 7 |
| Women | 2, 6, 8, 9, 11, 14, 15, 19, 27 |
| Students | 12, 13, 28 |
| Farmers / agricultural labourers | 7, 31 |
| Persons with disabilities | 3, 5, 23, 24 |
| Workers | **gap** (34 and 37 UNVERIFIED) |
| Transgender persons | 12, 13 (SWWE p56 relaxation for transgender students); no dedicated scheme with explicit eligibility (22 is summary only) |
| Fishers | 32, 33 |
| Families / health / housing | 4, 20, 26, 35 |

## Risks noticed during research (feed into the audit and Phase 02)
1. **Tamil text layers are broken** in the TA Policy Notes sampled (SPI, REV, SWWE): legacy glyph mapping
   with Tamil-range code points that spell the wrong letters, 608 pre-base vowel signs without a consonant in
   SPI alone, and duplicated bold-heading fragments. Expect OCR or a custom mapping in Phase 02.
2. **Name churn after the 2026 change of government**: several schemes were renamed or are new in the
   2026-27 notes (Magalir Urimai Thittam, Perunthalaivar Kamarajar Breakfast Scheme, Annan Seer, Vetri Veedu
   Thittam). Aliases must include older names users still say.
3. **Policy Notes are summaries.** For several ★ schemes (marriage assistance, Magalir Urimai exclusions) the
   full rules live in G.O.s. Plan: start with Policy Notes, add G.O.s per scheme in Phase 04 when a rule
   needs them (each new doc goes through the manifest).
4. **Large shared documents** (HFW is 640 pages) mean many chunks are irrelevant to the selected schemes.
