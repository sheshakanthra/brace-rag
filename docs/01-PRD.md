# 01 · Product Requirements: BRACE (Bilingual Retrieval, Abstention & Code-checked Eligibility)

## 1. Problem
People in Tamil Nadu miss welfare benefits they are entitled to. The reasons are practical:
- **Scattered:** information is spread across central portals, state department sites, Government Orders
  (அரசாணை), policy notes and scanned PDFs.
- **Legalese:** eligibility is written in bureaucratic language, often only in English or only in Tamil.
- **Unclear:** eligibility conditions (age, income, community, land, disability) are hard to apply to one's
  own situation without help.
- **Risky:** a confident wrong answer ("you're eligible!") wastes a poor family's time and money on
  travel, documents and agents.

## 2. Users
| Persona | Situation | Needs |
|---|---|---|
| **Valliammal, 67**, widow, village near Madurai | Reads Tamil slowly; uses her grandson's Android phone | Pension eligibility in simple Tamil; which documents to carry |
| **Karthik, 19**, first-generation college student, Salem | Tamil + English, mobile-first | Scholarships and education help; deadlines; how to apply |
| **Selvi, 34**, daily-wage worker, Chennai | Types Tanglish on WhatsApp ("enakku maternity help kidaikuma") | Maternity and women's schemes, fast, without judgement |
| **Murugan, 45**, small farmer, delta region | Feature-phone habits, uses a shared smartphone | Farmer income support, insurance, documents |
| **Anitha**, e-Sevai operator / NGO field worker | Helps 20+ people a day | Fast eligibility checks, printable checklists, reasons she can explain |

Accessibility is a requirement, not a persona: low vision, low literacy, older users, slow networks.

## 3. Jobs to be done
1. "Tell me which schemes I can get, and **why**."
2. "Answer my question about scheme X in **my language**, and show where it says so."
3. "If you're not sure, **say so** and tell me who to ask."
4. "Give me the **document checklist** so I make one trip, not three."

## 4. Scope
**In (v1)**
- 20–30 schemes (central schemes applicable in TN plus TN state schemes), official documents only.
- Tamil and English UI and answers. Tanglish/romanized Tamil input is accepted.
- Eligibility wizard (deterministic, no LLM), Q&A with citations, scheme directory, printable checklist,
  Trust page with the eval metrics.

**Out (non-goals)**
- Submitting applications, checking application status, accounts or logins, payments.
- Being or looking official: no government emblems, seals or logos. A clear "Unofficial, information only"
  notice.
- Legal advice, approval predictions, appeals.
- Languages other than Tamil and English in v1 (the architecture keeps i18n extensible).

## 5. Functional requirements
| ID | Pri | Requirement |
|---|---|---|
| FR-1 | P0 | Full Tamil and English UI, switchable anytime. The choice persists (session by default). |
| FR-2 | P0 | Free-text questions in Tamil, English or Tanglish get answers in the chosen language, with `[n]` citations to official documents. |
| FR-3 | P0 | **Eligibility wizard:** adaptive questions (only facts that matter, max 3 per step). Each scheme gets a verdict **Eligible / Maybe (needs info) / Not eligible** with reasons and citations. |
| FR-4 | P0 | **Abstention:** when unsure the system says so, gives a reason code (A1–A8) and a next step (which fact is missing, which office or official source to consult). It never guesses. |
| FR-5 | P0 | **Source viewer:** each citation shows document title, page, quote and the official link. |
| FR-6 | P0 | **Scheme directory and detail pages:** benefits, eligibility (rendered from verified rules), documents, how to apply, sources, "as per document dated …". |
| FR-7 | P1 | **Checklist:** printable or saveable list of chosen schemes, documents and where to apply. |
| FR-8 | P1 | **Chat ↔ wizard bridge:** facts detected in chat ("I'm 62, widow") show as editable chips and are used only after the user confirms. |
| FR-9 | P1 | Feedback on each answer (helpful / not helpful + reason). |
| FR-10 | P1 | **Trust page:** latest eval metrics (recall@k, faithfulness, abstention accuracy), methodology, corpus coverage and dates. |
| FR-11 | P2 | Voice input (ta-IN/en-IN) and read-aloud, where the browser supports it. |
| FR-12 | P0 | **Privacy:** no account, wizard data session-only by default, "Clear my data" button. |
| FR-13 | P0 | Disclaimer on every result: "Information only. The final decision is made by the concerned department." / "இது அதிகாரப்பூர்வ அரசு சேவை அல்ல. இறுதி முடிவை சம்பந்தப்பட்ட அரசுத் துறையே எடுக்கும்." |
| FR-14 | P1 | **Freshness:** each answer shows the source document date; the footer shows the corpus last-updated date. |

## 6. Non-functional requirements
| ID | Requirement |
|---|---|
| NFR-1 | **Cost:** ₹0 recurring. Free tiers only, with a local fallback (see `03-TECH-STACK.md`). |
| NFR-2 | **Latency:** `/v1/eligibility/evaluate` p95 < 100 ms server-side. `/v1/ask` p95 < 6 s end-to-end on a 2-vCPU VM. First progress event < 500 ms. (v1 ships with ask p95 ≈ 15 s; 6 s is the v1.1 target: ADR-051.) |
| NFR-3 | **Degradation:** if the LLM is down or out of quota, ask switches to sources-only mode and the wizard is unaffected. |
| NFR-4 | **Accessibility:** WCAG 2.2 AA. Usable on a 2 GB RAM Android phone over 4G. Text scales to 200%. |
| NFR-5 | **Bilingual parity:** 100% message-key parity. Tamil copy reviewed by a native speaker. |
| NFR-6 | **Privacy:** no PII in logs, PII scrubbed before LLM calls, no third-party trackers, self-hosted fonts. |
| NFR-7 | **Security:** OWASP-ASVS-L1-style baseline, rate limits, strict CSP (`09-SECURITY-PRIVACY.md`). |
| NFR-8 | **Maintainability:** adding a scheme or document needs no code change (manifest → ingest → rules review → reindex). |
| NFR-9 | **Reproducibility:** every metric is traceable to corpus hash, rules version, model ids, thresholds and git SHA. |

## 7. Success metrics
**Ship gate:** measured on the held-out **test** split of the golden set (`06-EVALUATION.md`).
| Metric | Target |
|---|---|
| Recall@5 (answerable items) | ≥ 0.85 |
| Faithfulness (claim-level, judge, human-audited) | ≥ 0.90 |
| Fully faithful answer rate | ≥ 0.80 |
| Abstention accuracy (3-class: answer / clarify / abstain) | ≥ 0.85 |
| Harmful-answer rate (answered when it should abstain) | ≤ 0.05 |
| Verdict accuracy on complete-fact eligibility items | 1.00 (deterministic; any miss is a bug) |
| Tamil vs English recall@5 gap | ≤ 0.10 |

**After launch:** helpful rate, % of sessions that reach a checklist, production abstention rate by reason
(a high A4 rate points to corpus gaps).

## 8. Corpus selection criteria
A scheme makes v1 if it: (a) is **active** (verified against the official source at build time); (b) has an
official document with **explicit eligibility**; (c) ideally has both Tamil and English text; and (d) adds
**beneficiary diversity** (elderly, women, students, farmers, persons with disabilities, workers,
transgender persons, fishers). State schemes change with budgets and governments, so record dates and
re-verify before launch.

## 9. Risks
| Risk | Mitigation |
|---|---|
| Garbled Tamil from PDFs (legacy fonts, glyph order) | Detectors, repair, OCR fallback, human eyeballing of samples (Phase 02) |
| Rule transcription errors | Cite + quote validation, human verification, scenario tests, verdict accuracy metric |
| Free-tier limits change (they did in 2026) | Provider chain, cache, Ollama fallback, budget guard; wizard needs no LLM; portable Docker deploy |
| Outdated scheme facts | Dates on every doc, conflict detection (A7), refresh runbook, "as per document dated" display |
| Users treat it as official | Disclaimers, no emblems, "final decision by department" |
| Sensitive attributes (community, income, disability) | Session storage, no logging, scrubbing, minimal facts asked |
| Golden set too small or biased | ≥ 120 target, stratified by language and category, multiple authors, held-out test split |
| Political sensitivity (scheme names, government changes) | Strictly factual and neutral tone, no opinions, no party colours in the UI |

## 10. 🛑 Decisions reserved for the human
- **D1** Final scheme list (Phase 01).
- **D2** Product name: **decided, "BRACE"** (Bilingual Retrieval, Abstention & Code-checked Eligibility), see ADR-015.
- **D3** Whether PDFs are committed to git (Phase 01).
- **D4** License (MIT or Apache-2.0) (Phase 09).
- **D5** Domain: free DuckDNS subdomain or your own (Phase 09).

## 11. Glossary
| English | தமிழ் |
|---|---|
| Scheme | திட்டம் |
| Eligibility | தகுதி |
| Beneficiary | பயனாளி |
| Government Order (G.O.) | அரசாணை |
| Income certificate | வருமானச் சான்றிதழ் |
| Community certificate | சாதிச் சான்றிதழ் |
| Ration / family card | குடும்ப அட்டை |
| Village Administrative Officer | கிராம நிர்வாக அலுவலர் (VAO) |
| Taluk office | வட்டாட்சியர் அலுவலகம் |
| e-Sevai centre | இ-சேவை மையம் |
