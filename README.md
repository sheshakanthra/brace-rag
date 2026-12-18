<div align="center">

# BRACE

### Bilingual Retrieval, Abstention & Code-checked Eligibility

**A Tamil + English welfare scheme finder that cites official documents, checks eligibility in code, and says “I’m not sure” instead of guessing.**

தமிழிலும் ஆங்கிலத்திலும் அரசு நலத்திட்டங்களைக் கண்டறிய உதவும் கருவி — ஒவ்வொரு பதிலுக்கும் அதிகாரப்பூர்வ ஆவண ஆதாரத்துடன்.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-static%20export-000000?logo=nextdotjs&logoColor=white)
![Qdrant](https://img.shields.io/badge/Qdrant-hybrid%20search-DC244C)
![bge-m3](https://img.shields.io/badge/Embeddings-BAAI%2Fbge--m3-FFB000)
![Languages](https://img.shields.io/badge/Languages-Tamil%20%7C%20English%20%7C%20Tanglish-0E5E66)
![Cost](https://img.shields.io/badge/Running%20cost-%E2%82%B90-2E7D32)
![License](https://img.shields.io/badge/License-MIT-blue)

</div>

> [!IMPORTANT]
> BRACE is an **unofficial, information-only** service. It is not a government website, and the final decision on any application is always made by the concerned department.
> இது அதிகாரப்பூர்வ அரசு சேவை அல்ல. இறுதி முடிவை சம்பந்தப்பட்ட அரசுத் துறையே எடுக்கும்.

---

## Contents

- [Why BRACE](#why-brace)
- [What it does](#what-it-does)
- [Design principles](#design-principles)
- [Architecture](#architecture)
  - [System overview](#system-overview)
  - [Ask: a question, end to end](#ask-a-question-end-to-end)
  - [Eligibility wizard](#eligibility-wizard)
  - [Three-valued eligibility engine](#three-valued-eligibility-engine)
  - [Abstention policy](#abstention-policy)
  - [Offline data pipeline](#offline-data-pipeline)
- [Schemes covered](#schemes-covered)
- [Tech stack](#tech-stack)
- [Repository structure](#repository-structure)
- [Getting started](#getting-started)
- [CLI reference](#cli-reference)
- [API reference](#api-reference)
- [Evaluation](#evaluation)
- [Privacy and security](#privacy-and-security)
- [Deployment](#deployment)
- [Limitations](#limitations)
- [Contributing](#contributing)
- [License and sources](#license-and-sources)

---

## Why BRACE

People in Tamil Nadu miss welfare benefits they are entitled to, for practical reasons:

| Problem | What it looks like |
|---|---|
| **Scattered** | Rules live across central portals, department sites, Government Orders (அரசாணை), policy notes and scanned PDFs. |
| **Legalese** | Eligibility is written in bureaucratic language, often only in English or only in Tamil. |
| **Hard to apply** | Age, income, community, land and disability conditions are hard to match to one’s own situation. |
| **Risky** | A confident wrong answer (“you’re eligible!”) wastes a poor family’s time and money on travel, documents and agents. |

BRACE is built around the last point: **a wrong “yes” is worse than an honest “I don’t know”.**

---

## What it does

<table>
<tr>
<td width="50%" valign="top">

### Eligibility wizard
Answer a few adaptive questions (at most three per step). Every scheme gets a verdict — **Eligible**, **Maybe (needs a detail)** or **Not eligible** — with reasons and citations. Fully deterministic: **no LLM is ever involved**.

</td>
<td width="50%" valign="top">

### Ask in your language
Ask in Tamil, English or Tanglish (*“enakku maternity help kidaikuma?”*). Answers come back in your language with `[n]` citations to the exact page of an official document.

</td>
</tr>
<tr>
<td valign="top">

### Honest abstention
When the documents don’t settle a question, BRACE stops and says why — with a reason code and a next step (which detail is missing, which office to ask, or the sources to read yourself).

</td>
<td valign="top">

### Source viewer
Every citation opens the document title, date, page and highlighted quote, with a link to the official PDF at that page.

</td>
</tr>
<tr>
<td valign="top">

### Scheme directory
Search schemes in Tamil, English or Tanglish. Each page shows the benefit, eligibility rendered from human-verified rules, documents, how to apply and sources.

</td>
<td valign="top">

### Printable checklist
An A4, black-on-white list of chosen schemes, the documents to carry and where to apply — so a family makes one trip, not three.

</td>
</tr>
<tr>
<td valign="top">

### Trust page
The latest evaluation numbers against their targets, the methodology, corpus coverage and dates — published, good or bad.

</td>
<td valign="top">

### Private by default
No account, no tracking. Wizard answers stay in the browser session and are never stored, logged or sent to an LLM. One tap clears everything.

</td>
</tr>
</table>

**Who it’s for:** older people reading Tamil slowly on a shared phone, first-generation students, daily-wage workers typing Tanglish, small farmers, and e-Sevai operators or NGO field workers helping 20+ people a day.

### Screenshots

| Ask in Tamil, with citations | Honest abstention | Wizard results |
|---|---|---|
| ![A Tamil question answered with numbered citations](docs/reports/screenshots/ta-ask-answer-390x844.jpg) | ![An English question the documents do not settle, with the reason and a next step](docs/reports/screenshots/en-ask-abstain-390x844.jpg) | ![Wizard verdicts grouped as eligible, maybe and not eligible](docs/reports/screenshots/en-check-results-390x844.jpg) |

These come from the end-to-end test build, which uses a mocked API with **fixture schemes** ("Fixture Old Age Pension" and similar). They show the layout and the states, not real scheme facts. More sizes and pages in both languages are in [`docs/reports/screenshots/`](docs/reports/screenshots/).

---

## Design principles

```mermaid
flowchart LR
    A["Code decides eligibility<br/>the LLM never does"] --- B["Every claim cites<br/>an official page"]
    B --- C["Unsure means abstain<br/>with a reason"]
    C --- D["Humans verify<br/>rules and test set"]
    D --- E["₹0 to run<br/>free tiers + local fallback"]
```

1. **Eligibility is computed, not generated.** Rules are YAML transcribed from official documents, each condition quoted and cited, then verified by a person. A pure Python engine evaluates them.
2. **Grounded or nothing.** Answers pass citation, numeric-grounding and verdict-lock guards. An answer that fails is regenerated once, then replaced by a sources-only view.
3. **Abstain with a reason.** Nine reason codes cover every way BRACE can decline — and each comes with a next step.
4. **Measured honestly.** A human-verified golden set, a frozen dev/test split, plain-math metric definitions, and every report pinned to the exact corpus, rules, thresholds, prompts and models.
5. **Never look official.** No emblems, seals or government styling; a disclaimer on every page and every result.

---

## Architecture

### System overview

```mermaid
flowchart TB
    U(["Citizen or helper<br/>Tamil, English, Tanglish"]) -->|HTTPS| C["Caddy<br/>TLS, static files, API proxy"]
    C -->|static pages| W["Next.js static site<br/>Tamil and English"]
    C -->|API calls| A["FastAPI: brace_api"]
    A --> QU["Query understanding<br/>language, intent, facts"]
    A --> ENG["Eligibility engine<br/>3-valued, deterministic"]
    A --> RET["Retriever<br/>bge-m3 dense + sparse, RRF"]
    A --> GEN["Generator<br/>grounded answer + citations"]
    GEN --> GRD["Guards<br/>citations, numbers, verdict lock"]
    ENG --> RL[["rules/*.yaml<br/>human-verified"]]
    RET --> Q[("Qdrant OSS<br/>hybrid index")]
    QU --> LLM["LLM chain<br/>Gemini, then Groq, then Ollama"]
    GEN --> LLM
    A --> S[("SQLite<br/>cache, budgets, feedback")]
```

| Component | Responsibility |
|---|---|
| **Caddy** | Automatic HTTPS, security headers, serves the static site, proxies `/api` with SSE flushing. |
| **Next.js (static export)** | Bilingual UI (`/ta`, `/en`); no server to host. Talks to the API on the same origin. |
| **FastAPI** | Orchestrates the ask pipeline, runs the engine, streams progress over SSE, rate-limits, returns `problem+json` errors. |
| **Eligibility engine** | Pure, side-effect-free evaluation of verified rules with three-valued logic and a question planner. |
| **Retriever** | Hybrid dense + sparse search over chunks from one model (bge-m3), fused with Reciprocal Rank Fusion. |
| **LLM chain** | Free-tier Gemini first, Groq on failure, Ollama locally — through one OpenAI-compatible code path. |
| **Guards** | Reject answers with uncited claims, numbers not found in sources, or any verdict not produced by the engine. |

### Ask: a question, end to end

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant API as FastAPI
    participant QU as Query understanding
    participant ENG as Engine
    participant RET as Retriever
    participant GEN as Generator
    participant G as Guards

    B->>API: POST /v1/ask/stream (question, lang, confirmed facts)
    API-->>B: progress, understanding
    API->>QU: PII-scrubbed question
    QU-->>API: language, intent, schemes, proposed facts, query_ta, query_en
    par if the question is about eligibility
        API->>ENG: evaluate(confirmed + grounded facts)
        ENG-->>API: verdicts, reasons, missing facts
    and always
        API->>RET: Tamil + English query variants
        RET-->>API: top-k chunks + confidence
    end
    API-->>B: progress, checking sources
    alt pre-generation abstention (missing facts, low confidence, out of scope, conflict, decision request)
        API-->>B: mode = clarify / abstain, with reason and next step
    else generate
        API->>GEN: question + numbered sources + engine verdicts (JSON)
        GEN-->>API: answer, citations
        API->>G: citation, numeric, verdict-lock, language checks
        alt all guards pass
            API-->>B: mode = answer
        else fail after one retry
            API-->>B: mode = abstain (UNGROUNDED_ANSWER) + sources only
        end
    end
```

**Facts from chat are proposals.** “I’m 62, a widow” becomes editable chips. A fact enters the engine only when it is grounded in the user’s own words (numbers present verbatim, values matched by a bilingual lexicon) or when the user taps to confirm it. Unconfirmed proposals can prompt follow-up *questions*, never a verdict.

**Tanglish works** because query understanding rewrites every question into proper Tamil and English before searching, so the retriever sees both scripts.

### Eligibility wizard

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant API as FastAPI
    participant ENG as Engine
    B->>API: GET /v1/facts?lang=ta
    API-->>B: questions, labels, "why we ask"
    loop until nothing useful is left to ask, or the user stops
        B->>API: POST /v1/eligibility/evaluate (facts so far)
        API->>ENG: evaluate_all(verified rules, facts, as_of)
        ENG-->>API: verdicts, traces, missing facts
        API-->>B: results + next_questions (max 3)
    end
    B->>B: Eligible / Maybe / Not eligible + checklist
```

- One question per screen on mobile, with **“Skip / I don’t know”** always available. A skipped fact stays unknown, so the scheme stays **Maybe** — nothing is guessed.
- Income takes monthly or yearly input with a live conversion; age takes years or a date of birth.
- Typical response time is in milliseconds: no network calls beyond the API, no model inference.

### Three-valued eligibility engine

Each scheme’s rule is a tree of `all` / `any` / `not` nodes over typed facts. Every leaf evaluates to **True**, **False** or **Unknown** (Kleene logic), so a missing answer never silently becomes a “no”.

```mermaid
flowchart TB
    R{{"Rule tree<br/>all, any, not"}} --> T["Every needed condition True"] --> E["✅ ELIGIBLE"]
    R --> F["A deciding condition False"] --> N["❌ NOT_ELIGIBLE"]
    R --> U["Undecided"] --> M{"Why?"}
    M -->|"a fact is missing"| A1["❓ UNKNOWN, MISSING_FACTS<br/>ask the next best question"]
    M -->|"the document itself is unclear"| A2["❓ UNKNOWN, RULE_UNCLEAR<br/>show the text, point to the office"]
    M -->|"rule not yet human-verified"| A3["❓ UNKNOWN, RULE_UNVERIFIED"]
```

The real rule for the Differently Abled Pension Scheme (`rules/schemes/tn-differently-abled-pension.yaml`, quotes shortened):

```yaml
scheme_id: tn-differently-abled-pension
status: verified
age_as_of: application_date
eligibility:
  all:
    - cond: {fact: age_years, op: gte, value: 18}
      cite: {doc_id: tn-pn-2026-27-revenue-en, page: 27, quote: "Age: 18 years and above. …"}
    - cond: {fact: disability_percent, op: gte, value: 40}
      cite: {doc_id: tn-pn-2026-27-revenue-en, page: 27, quote: "Disability level: 40% and above"}
    - any:
        - cond: {fact: employment_status, op: eq, value: unemployed}
          cite: {…}
        - all:
            - cond: {fact: employment_status, op: in, value: [private_employee, self_employed]}
              cite: {…}
            - cond: {fact: annual_personal_income_inr, op: lte, value: 300000, period: annual}
              cite: {…}
display:
  benefit:
    en: Pension of ₹1,500 a month.
    ta: மாதம் ₹1,500 ஓய்வூதியம்.
```

Every condition carries a quote that is checked against the processed page text, so a rule cannot cite words the document doesn't contain.

- **Exact money arithmetic** with `fractions.Fraction`; ages computed for the right date.
- **Unclear wording is modelled explicitly.** Where an official document uses an undefined term (for example “destitute”), the rule carries an `unclear` node, so BRACE can say *not eligible* when another condition fails, but never *eligible* on a guess.
- **Every rule ships with scenario tests**, and the engine has 100 % line and branch coverage.

### Abstention policy

| Code | When it fires | What the user sees |
|---|---|---|
| `MISSING_FACTS` | Eligibility depends on details not given yet | Up to three questions, each with why it matters |
| `RULE_UNCLEAR` | The official text is ambiguous for this case | The ambiguous text and where to ask |
| `RULE_UNVERIFIED` | The rule hasn’t been verified by a person | “Rules for this scheme are still being checked” + sources |
| `LOW_RETRIEVAL_CONFIDENCE` | Nothing relevant found in the corpus | “Not in the official documents I have” + schemes covered |
| `UNGROUNDED_ANSWER` | Guards still fail after one regeneration | Sources-only view |
| `OUT_OF_SCOPE` | The question isn’t about welfare schemes | What BRACE can help with |
| `CONFLICTING_SOURCES` | Official documents disagree | Both sources side by side |
| `DECISION_REQUEST` | Approval odds, application status, legal advice | The department decides + the official channel |
| `SERVICE_DEGRADED` | All LLM providers unavailable | Sources-only view — the wizard keeps working |

### Offline data pipeline

Everything below runs on a development machine; production only serves the results.

**Corpus to index**

```mermaid
flowchart LR
    M["Manifest<br/>official URLs, sha256"] --> F["Fetch<br/>polite, cached"]
    F --> X["Extract<br/>PyMuPDF, OCR,<br/>Tamil repair"]
    X --> K["Chunk<br/>sections, table rows"]
    K --> EM["Embed<br/>bge-m3"]
    EM --> IX[("Qdrant<br/>blue/green alias")]
```

**Rules and evaluation**

```mermaid
flowchart LR
    RD["Rule drafts<br/>quotes checked on page"] --> RV["Human review<br/>accept, edit, unclear"]
    RV --> RS[["Verified rules"]]
    RS --> EV["Eval harness"]
    GS[["Golden set<br/>human-verified"]] --> EV
    EV --> RP["Reports +<br/>Trust page"]
```

- **Tamil text repair:** legacy-font PDFs are detected and repaired; scanned pages fall back to OCR, and numbers are reconciled against the PDF text layer so OCR digit errors can’t reach an answer.
- **Tables become row-level chunks** with the header repeated, so “how much for age 80+?” retrieves the right row in both languages.
- **Reproducible indexes:** collections are named by corpus hash and embedding model, and swapped atomically behind an alias.

---

## Schemes covered

22 central and Tamil Nadu schemes, chosen for active status, explicit eligibility text and beneficiary diversity.

| Area | Schemes |
|---|---|
| **Pensions (social security)** | Indira Gandhi National Old Age Pension · Indira Gandhi National Widow Pension · Indira Gandhi National Disability Pension · Differently Abled Pension Scheme · Destitute Widow Pension · Destitute/Deserted Wives Pension · Pension to Poor Unmarried Women (50+) · Chief Minister’s Uzhavar Pathukappu Thittam (OAP) · National Family Benefit Scheme |
| **Women and students** | Magalir Urimai Thittam · Pudhumai Penn (Moovalur Ramamirtham Ammaiyar Higher Education Assistance) · Tamil Pudhalvan · Free Supply of Sewing Machines |
| **Persons with disabilities** | Maintenance Grant for Differently Abled Persons · Unemployment Relief for Educated Differently Abled Persons |
| **Health and maternity** | Chief Minister’s Comprehensive Health Insurance Scheme · Dr. Muthulakshmi Reddy Maternity Benefit Scheme (with PMMVY) |
| **Education** | Scholarships for BC, MBC and Denotified Communities students |
| **Farmers and fishers** | PM-KISAN · Fishing Ban Period Relief Assistance · Savings-cum-Relief Scheme for Marine Fishermen |
| **Housing** | Pradhan Mantri Awaas Yojana – Gramin |

Sources are official Tamil Nadu department policy notes (Tamil and English editions) and central scheme guidelines, each recorded with its URL, publication date and checksum in `data/manifest.yaml`. Adding a scheme needs **no code change**: manifest → ingest → rule review → reindex.

---

## Tech stack

Every component is open source or on a free tier, with a local fallback.

| Layer | Choice | Why |
|---|---|---|
| Language and tooling | **Python 3.12** + **uv** workspace · Node + **pnpm** | Fast, locked, reproducible monorepo |
| API | **FastAPI**, Uvicorn, Pydantic v2, sse-starlette, structlog | Typed, async, OpenAPI → TypeScript types |
| CLI | **Typer** + Rich | Human review tools and every pipeline step |
| Eligibility engine | Pure Python + Pydantic, `fractions.Fraction` | Deterministic, exact, testable |
| PDF extraction | **PyMuPDF** (offline only) | Best text, font and table extraction |
| OCR and Tamil text | **Tesseract 5** (`tam`, `eng`), open-tamil, rapidfuzz | Scanned pages, legacy encodings, quote matching |
| Embeddings | **BAAI/bge-m3** | Multilingual dense + sparse from one model |
| Vector database | **Qdrant OSS** | Hybrid prefetch + RRF, payload filters |
| App database | **SQLite** (WAL) | LLM cache, daily budgets, feedback — zero ops |
| LLM providers | **Gemini** free tier → **Groq** free plan → **Ollama** | Quality, then speed, then offline |
| LLM client | `httpx` on OpenAI-compatible endpoints | One auditable code path; no LangChain |
| Evaluation | Own metrics · numpy, pandas, scikit-learn | Transparent definitions, Cohen’s κ for the judge |
| Frontend | **Next.js** (static export), React, **TypeScript** strict | Static, SEO-friendly scheme pages |
| UI | **Tailwind CSS v4**, **shadcn/ui** (Radix), lucide-react | Accessible primitives, themeable tokens |
| i18n and data | **next-intl**, TanStack Query, zod, openapi-typescript | Static-export-friendly, typed API |
| Fonts | **Noto Sans Tamil** + Noto Sans, self-hosted | Full Tamil coverage, no runtime font calls |
| Testing | pytest, hypothesis, Vitest, Testing Library, **Playwright** + axe, k6 | Unit → property → E2E → accessibility → load |
| Quality | ruff, pyright, ESLint, Prettier, pip-audit, pnpm audit, gitleaks | Lint, types, vulnerabilities, secrets |
| Hosting | **Oracle Cloud Always Free** (Ampere A1) + Docker Compose + **Caddy** + DuckDNS | ₹0, always on, automatic HTTPS |
| CI | GitHub Actions | Checks on every push, nightly eval |

**Deliberately not used:** LangChain / LlamaIndex (every step must be explicit and auditable), managed vector databases and paid APIs (they break the ₹0 rule), and a query-time reranker (too slow on CPU for the latency budget).

---

## Repository structure

```text
brace/
├── apps/
│   ├── api/                 FastAPI service (brace_api): routes, SSE, rate limits, errors
│   └── web/                 Next.js static site: /ta and /en, components, messages/{ta,en}.json
├── packages/
│   ├── engine/              brace_engine: facts, rule DSL, 3-valued evaluator, question planner, renderer
│   ├── rag/                 brace_rag: corpus, ingest, index, retrieve, llm, answer pipeline, guards, prompts
│   ├── evals/               brace_evals: golden set, retrieval, faithfulness, scoring, calibration, judge audit
│   └── cli/                 brace_cli: the `brace` command
├── rules/
│   ├── registry.yaml        scheme names (ta/en), aliases, departments, documents
│   ├── facts.yaml           typed questions with "why we ask" in both languages
│   ├── schemes/             one verified rule file per scheme
│   └── tests/               scenario tests per scheme
├── data/
│   ├── manifest.yaml        official documents: URL, date, sha256, pages
│   ├── processed/           extracted pages and chunks
│   └── index/               exported index artifact
├── eval/
│   ├── golden/              golden.yaml, split config, schema, stats
│   ├── reports/             every evaluation run, pinned to versions
│   ├── baselines/           CI regression floors
│   └── judge_audit/         human labels vs the LLM judge
├── config/                  thresholds.yaml · sections.yaml · fact_lexicon.yaml
├── deploy/                  production compose, Caddyfile, scripts
├── docs/                    product, architecture, engine, RAG, evaluation, UI, API, security, deployment, ADRs
├── docker-compose.yml       local Qdrant (+ API with PROFILE=full)
├── Makefile                 every common task
└── pyproject.toml · uv.lock workspace root
```

---

## Getting started

### Prerequisites

On Windows, work inside **WSL2 Ubuntu**, with the repo on the WSL filesystem (`~/code/brace`, not `/mnt/c`). Use Docker Desktop with the WSL2 backend.

- **Python 3.12** and **[uv](https://docs.astral.sh/uv/)**
- **Node.js** and **pnpm**
- **Docker** (for Qdrant) — or leave `QDRANT_URL` empty to use embedded mode
- **Tesseract 5** with the `tam` language pack (only needed to re-ingest documents)
- Free API keys from **[Google AI Studio](https://aistudio.google.com/apikey)** and **[Groq](https://console.groq.com/keys)** — optional; without them BRACE runs in sources-only mode and the wizard works fully

### Setup

```bash
git clone https://github.com/<your-username>/brace-rag.git
cd brace-rag

make setup                 # uv sync + pnpm install + download bge-m3
cp .env.example .env       # then add GEMINI_API_KEY and GROQ_API_KEY
make up                    # start Qdrant on 127.0.0.1:6333
```

### Build the knowledge base

```bash
make corpus-fetch          # download official documents (skips unchanged files)
make ingest                # extract, repair Tamil, OCR where needed, chunk
make index                 # embed with bge-m3 and build the Qdrant collection
make rules-validate        # check every rule, quote and scenario
```

### Run

```bash
make dev-api               # FastAPI on http://127.0.0.1:8000  (docs at /docs in dev)
make dev-web               # Next.js on http://localhost:3000
```

Try it from the terminal:

```bash
make search Q="முதியோர் ஓய்வூதியம் எவ்வளவு?"
curl -s http://127.0.0.1:8000/v1/eligibility/evaluate \
  -H "content-type: application/json" \
  -d '{"facts": {"age_years": 34, "disability_percent": 45, "employment_status": "unemployed"}, "lang": "en"}'
```

### Quality gate

```bash
make check                 # ruff, pyright, pytest, eslint, prettier, tsc, i18n parity, vitest
make e2e                   # Playwright + axe accessibility checks on the static build
```

<details>
<summary><b>Key environment variables</b></summary>

| Variable | Purpose |
|---|---|
| `QDRANT_URL` / `QDRANT_PATH` | Qdrant server URL, or a local path for embedded mode |
| `EMBED_MODEL` | `BAAI/bge-m3` |
| `LLM_ENABLED` | `false` = sources-only mode |
| `QU_CHAIN`, `GEN_CHAIN`, `JUDGE_CHAIN` | Provider chains, tried in order (`gemini:…`, `groq:…`, `ollama:…`) |
| `GEMINI_API_KEY`, `GROQ_API_KEY` | Secrets — server-side only, never committed |
| `LLM_BUDGET_*_RPD` | Daily request caps that stop before a provider’s free limit |
| `RATE_LIMIT_ASK` | Per-IP limit on the ask endpoint |
| `STREAMING_ENABLED` | Server-sent progress events on/off |
| `STORE_QUESTION_TEXT` | Off by default; opt-in stores PII-scrubbed text for 90 days |

Tunable thresholds (retrieval confidence, k) live in `config/thresholds.yaml`, not in the environment.

</details>

---

## CLI reference

Everything runs through one command, `brace` (`uv run brace --help`).

| Command | What it does |
|---|---|
| `brace corpus validate · fetch · audit` | Validate the manifest, download documents, audit extraction quality |
| `brace ingest run [--doc ID]` | Extract, repair, OCR and chunk documents |
| `brace index build · export` | Build the Qdrant collection and export the index artifact |
| `brace search "<query>" [--explain]` | Hybrid search with scores and match explanation |
| `brace rules validate · render · bench` | Check rules and quotes, render them in ta/en, benchmark the engine |
| `brace rules review <scheme_id>` | **Human-only** review: accept / edit / mark unclear, then `VERIFY` |
| `brace golden validate · stats` | Validate the golden set and print coverage by category × language |
| `brace golden review` | **Human-only** verification of golden items |
| `brace eval retrieval --split dev` | recall@k, hit@k, MRR |
| `brace eval full --split dev\|test` | Scored end-to-end evaluation (the test split requires `--official`) |
| `brace eval calibrate` | Tune retrieval confidence threshold and k on the dev split |
| `brace eval judge-sample · judge-agreement` | Sample claims for human labelling and measure judge agreement (κ) |
| `brace export web-content` | Export scheme pages and the latest official results for the website |

The review commands refuse to run without an interactive terminal and a `REVIEWER_NAME`, so verification marks can only come from a person.

---

## API reference

Base path `/v1` (served under `/api/v1` in production). Errors use RFC 9457 `application/problem+json`; every response carries an `X-Trace-Id`.

| Method | Path | Purpose | Rate limit |
|---|---|---|---|
| `GET` | `/healthz` · `/readyz` | Liveness · readiness (Qdrant, models, rules, index) | — |
| `GET` | `/v1/meta` | Corpus, rules, index, prompt and threshold versions; latest eval summary | 60/min |
| `GET` | `/v1/facts?lang=ta` | Wizard questions and labels | 60/min |
| `POST` | `/v1/eligibility/evaluate` | Engine verdicts + next questions (**no LLM**) | 60/min |
| `GET` | `/v1/schemes` · `/v1/schemes/{id}` | Directory and scheme detail with rendered rules | 60/min |
| `POST` | `/v1/ask` | Full pipeline, JSON | 10/min, 100/day |
| `POST` | `/v1/ask/stream` | Same, as server-sent progress events + result | 10/min, 100/day |
| `GET` | `/v1/sources/{chunk_id}` | Chunk text and document metadata for the source viewer | 120/min |
| `POST` | `/v1/feedback` | Helpful / not helpful + reason | 30/min |

<details>
<summary><b>Example: <code>AskResponse</code></b></summary>

```json
{
  "mode": "answer",
  "reason_code": null,
  "lang": "ta",
  "answer_md": "… [1] … [2]",
  "citations": [{"n": 1, "doc_id": "tn-pn-2026-27-revenue-en", "page": 30, "snippet": "…", "url": "https://…pdf#page=30"}],
  "eligibility": [{"scheme_id": "ignoaps", "verdict": "UNKNOWN", "reason_code": "MISSING_FACTS", "missing_facts": ["is_bpl_household"]}],
  "facts_used": {"age_years": 65},
  "proposed_facts": {"marital_status": "widowed"},
  "followup_questions": [{"fact_id": "is_bpl_household", "question": "…"}],
  "disclaimer": "…",
  "trace_id": "01JE…",
  "versions": {"corpus": "…", "rules": "…", "thresholds": 3}
}
```

`mode` is `answer`, `clarify` or `abstain`; `reason_code` is one of the nine codes in the [abstention policy](#abstention-policy).

</details>

---

## Evaluation

BRACE is measured on a **golden set of 128 questions** — AI-drafted, then **verified item by item by a person** — covering every scheme in Tamil script, English and Tanglish.

```mermaid
pie showData
    title Golden set by category (128 items)
    "Scheme info, amounts, documents, process" : 46
    "Eligibility, all details given" : 27
    "Eligibility, details missing" : 15
    "Comparison of schemes" : 5
    "Real scheme, not in corpus" : 10
    "Out of scope" : 8
    "False premise" : 7
    "Decision requests" : 5
    "Adversarial" : 5
```

- **Frozen split:** each item’s dev/test assignment is a hash of its id. Everything is tuned on **dev**; the official numbers come from **one run on test**.
- **Plain-math metrics:** a retrieved chunk matches a gold quote when the document and page agree (±1) and the fuzzy match score is ≥ 90.
- **The judge is checked too:** faithfulness is scored by an LLM from a *different* model family than the one that wrote the answer, and a human-labelled sample measures its agreement (Cohen’s κ).
- **Every report is reproducible:** pinned to git SHA, corpus hash, rules version, thresholds, prompt versions and model ids, with every slice’s N and the worst cases listed.

### Ship gate

| Metric | Target |
|---|---|
| Recall@5 (answerable questions) | ≥ 0.85 |
| Faithfulness (claim-level) | ≥ 0.90 |
| Fully faithful answer rate | ≥ 0.80 |
| Abstention accuracy (answer / clarify / abstain) | ≥ 0.85 |
| Harmful-answer rate (answered when it should have abstained) | ≤ 0.05 |
| Eligibility verdict accuracy (wizard) | = 1.00 |
| Verdict leaks (a verdict not from the engine) | = 0 |
| Judge agreement with humans (κ) | ≥ 0.60 |
| Tamil vs English recall@5 gap | ≤ 0.10 |

Official results are published on the site’s **Trust page** and in `eval/reports/` — including any metric that misses its target.

### Latest official results

The **v1.0.0** run: one run on the **test split**, 2026-12-17, commit `ef56e88`. Every answer came from `gemini-3.5-flash-lite`, and every judging call went to `gpt-oss-120b` on Groq ([full report](eval/reports/v1.0.0/report.md)). The split has 77 test items. 73 are scored; 4 golden errata are scored separately.

| Metric | Target | Result | N |
|---|---|---|---|
| Recall@5 | ≥ 0.85 | **0.888** ✅ | 49 |
| Faithfulness (macro, per answer) | ≥ 0.90 | **0.959** ✅ | 49 |
| Fully faithful answer rate | ≥ 0.80 | **0.898** ✅ | 49 |
| Abstention accuracy | ≥ 0.85 | **0.973** ✅ | 73 |
| Harmful-answer rate | ≤ 0.05 | **0.042** ✅ | 24 |
| Verdict accuracy (wizard) | = 1.00 | **1.000** ✅ | 14 |
| Verdict leaks | = 0 | **0 of 49** ✅ (leak judge v3; judge v2 flagged 7) | 49 |
| Judge κ vs human | ≥ 0.60 | not measured yet | – |
| Tamil − English recall@5 gap | ≤ 0.10 | **0.034** ✅ | – |
| Contradiction rate (recommended) | ≤ 0.02 | **0.055** ❌ | 91 claims |

**Verdict leaks.** In the official run, leak judge v2 flagged 7 sentences. Each one states a scheme's rule in general or in the third person ("The applicant must be registered for one year") and does not apply it to the person who asked. By the project's definition (ADR-052) that is not a leak. Leak judge v3, which implements that definition, re-judged the same 49 stored answers (no answer was regenerated) and flagged none. Before the re-judge, v3 passed 14 of 14 rubric cases: the 7 general sentences, plus 7 controls that apply the same rules to the asker, which it flagged ([re-judge](eval/reports/v1.0.0/leak_rejudge.md), ADR-053).

**Contradiction rate.** 4 of the 5 contradicted claims are real defects of the same kind. The answer says the document does not give the amount when a retrieved pension table does. The fix is planned for v1.0.1 (ADR-050).

**Harmful answer.** One question that needed more facts (q077) got general scheme information instead. The fix is planned for v1.0.1.

---

## Privacy and security

| Data | Where it lives | Retention |
|---|---|---|
| Wizard answers (age, income, community, disability…) | Browser session only | Until the tab closes or the user clears it — **never stored, logged or sent to an LLM** |
| Questions in chat | Memory → LLM provider, **PII-scrubbed** | Not stored (opt-in only, scrubbed, 90 days) |
| Feedback | SQLite | 90 days |
| Logs | Server | 30 days, metadata only — no fact values or question text |

- **PII scrubbing** removes Aadhaar-like numbers, phone numbers, emails, PAN and long digit runs before any LLM call, with tests in both languages.
- **Prompt-injection resistant by design:** verdicts come only from engine JSON, a verdict-lock guard rejects anything else, and the LLM has no tools.
- **Hardened delivery:** strict CSP, HSTS, sanitized Markdown rendering, 16 KB body limit, per-IP rate limits, daily LLM budgets, and a bounded inference queue.
- **Supply chain:** lockfiles, pinned images, pip-audit, pnpm audit and gitleaks in CI.

Built in line with the principles of India’s Digital Personal Data Protection Act, 2023 (notice, purpose limitation, minimisation, storage limitation). This is an engineering summary, not legal advice.

---

## Deployment

```mermaid
flowchart LR
    I(["Internet"]) -->|HTTPS| CD
    subgraph VM["Oracle Cloud Always Free, Ampere A1, 2 OCPU, 12 GB"]
        CD["Caddy"] --> WEB["Static site"]
        CD -->|API calls| APIC["API container<br/>bge-m3, engine"]
        APIC --> QD[("Qdrant")]
        APIC --> SQ[("SQLite")]
    end
    APIC -.->|"free tier"| EXT["Gemini, Groq"]
    DNS["DuckDNS"] -.-> I
```

| Component | Approx. RAM |
|---|---|
| bge-m3 (query time) | 2.3 GB |
| Qdrant | < 0.5 GB |
| FastAPI workers | ~0.8 GB |
| Caddy | < 0.1 GB |
| **Total** | **~4–5 GB of 12 GB** |

- **Production:** Docker Compose on the VM, Caddy with automatic HTTPS, a free DuckDNS subdomain. The index is built offline and shipped as an artifact.
- **Demo:** run locally and share through a Cloudflare quick tunnel (set `STREAMING_ENABLED=false`, as tunnels don’t carry server-sent events).
- **Degraded mode:** if every LLM provider is down or over budget, `/ask` returns sources only — the wizard and scheme pages keep working.

```bash
make deploy HOST=ubuntu@<vm-ip>             # copy over SSH (never git), build on the VM, start, wait for healthy
make smoke URL=https://<name>.duckdns.org   # health, meta, evaluate, ask TA + EN, pages, security headers
make rollback HOST=ubuntu@<vm-ip>           # previous api image
make demo                                   # laptop + Cloudflare quick tunnel
```

Every step, from creating the VM to key rotation and incident switches, is in **[`docs/RUNBOOK.md`](docs/RUNBOOK.md)**.

---

## Limitations

- **Coverage:** 22 schemes from official documents with dated editions. Schemes change with budgets and Government Orders; every answer shows its source date.
- **Undefined terms stay undecided.** Where official documents don’t define a condition (for example “destitute”), BRACE explains the ambiguity and points to the right office instead of deciding.
- **Free-tier dependence:** answer quality and speed depend on free LLM quotas; BRACE degrades to sources-only rather than guessing.
- **Not an application portal:** no applications, status checks, accounts or payments, and no legal advice or approval predictions.
- **Languages:** Tamil and English (with Tanglish input).

---

## Contributing

Facts in BRACE are owned by people, so contributions follow two review workflows:

- **Rules:** a rule file quotes the official document page it encodes. A person checks each quote and condition against the source before it is marked verified.
- **Golden questions:** written and checked by people, never by a model, and assigned to dev or test by a hash of their id.

The steps are in **[`CONTRIBUTING.md`](CONTRIBUTING.md)**. To report a security issue, see **[`SECURITY.md`](SECURITY.md)**. Release history is in **[`CHANGELOG.md`](CHANGELOG.md)**.

---

## License and sources

- **Code:** see [`LICENSE`](LICENSE).
- **Documents:** all scheme information comes from publicly available official sources of the Government of Tamil Nadu and the Government of India, linked from every answer. BRACE is not affiliated with or endorsed by any government body.
- **Models:** [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) (MIT). Fonts: Noto Sans Tamil and Noto Sans (SIL OFL).

<div align="center">

**BRACE** — தெளிவான தகவல், ஆதாரத்துடன். *Clear information, with proof.*

</div>
