# 02 · Architecture

## 1. System context
```mermaid
flowchart LR
    U["Citizen or helper<br/>Tamil / English / Tanglish"] -->|HTTPS| C["Caddy<br/>TLS, static files, /api proxy"]
    C -->|static| W["Next.js static export<br/>/ta and /en"]
    C -->|/api/*| A["FastAPI · brace_api"]
    A --> E["Eligibility engine<br/>pure, 3-valued"]
    A --> R["Retriever<br/>bge-m3 dense+sparse, RRF, rerank"]
    R --> Q[("Qdrant OSS")]
    A --> L["LLM layer<br/>Gemini, Groq, Ollama<br/>cache + PII scrub"]
    A --> S[("SQLite<br/>feedback, answer cache")]
    E --> RL[["rules/*.yaml<br/>human-verified"]]
```

## 2. Offline pipelines (run on the dev machine, never in prod)
```mermaid
flowchart LR
    M["data/manifest.yaml"] --> F["corpus fetch<br/>sha256, pages"]
    F --> X["extract<br/>PyMuPDF, Tamil repair, OCR"]
    X --> N["normalize + structure<br/>sections, tables"]
    N --> K["chunk<br/>token-aware, deterministic ids"]
    K --> EM["embed<br/>bge-m3 dense+sparse"]
    EM --> IX["data/index artifact<br/>parquet, float16"]
    IX --> QD[("Qdrant collection<br/>alias: chunks")]
    K --> RD["rules draft<br/>LLM + quote validation"]
    RD --> RV["human review CLI"]
    RV --> RS["rules/schemes/*.yaml<br/>status: verified"]
    GS["eval/golden/golden.yaml<br/>hand-written"] --> EV["eval harness"]
    QD --> EV
    RS --> EV
    EV --> RP["eval/reports + Trust page"]
```

## 3. Request flows
### 3.1 Eligibility wizard (no LLM, fully deterministic)
```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant API as FastAPI
    participant ENG as Engine
    B->>API: GET /v1/facts?lang=ta
    API-->>B: fact definitions + questions
    loop until no useful questions remain or the user stops
        B->>API: POST /v1/eligibility/evaluate (facts so far)
        API->>ENG: evaluate_all(verified rules, facts, as_of)
        ENG-->>API: verdicts, traces, missing facts
        API-->>B: results + next_questions (max 3)
    end
    B->>B: render Eligible / Maybe / Not eligible + checklist
```

### 3.2 Ask (RAG + engine + guards)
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
    API-->>B: progress understanding
    API->>QU: PII-scrubbed question
    QU-->>API: lang, intent, schemes, facts, query_en, query_ta
    par eligibility if intent needs it
        API->>ENG: evaluate(confirmed facts + extracted facts)
        ENG-->>API: verdicts + missing facts
    and retrieval
        API->>RET: query variants + filters
        RET-->>API: top-k chunks + confidence
    end
    API-->>B: progress checking sources
    alt pre-generation abstention (A1, A4, A6, A7, A8)
        API-->>B: result mode clarify or abstain
    else generate
        API->>GEN: question + numbered sources + engine JSON
        GEN-->>API: answer, citations, verdict_mentions
        API->>G: citation, numeric, verdict-lock, language checks
        alt all guards pass
            API-->>B: result mode answer
        else retry once, then fallback
            API-->>B: result mode abstain (A5) with sources
        end
    end
```
Facts extracted from chat are **proposals**. They enter the engine automatically only when grounded in
the user's own words: numbers present verbatim, enum values matched by the bilingual lexicon (see
`05-RAG-PIPELINE.md` §7). Every other proposal is a chip the user must tap to confirm. The UI always shows
the facts used, with an edit control. Ungrounded proposals can drive follow-up **questions** but never a
verdict.

## 4. Data model (Pydantic models; JSON Schema generated)
| Entity | Key fields |
|---|---|
| `Document` | doc_id, scheme_ids[], title_en, title_ta, lang (ta, en or bi), doc_type, source_url, publisher, published_on, retrieved_on, sha256, pages, status (active or superseded), supersedes |
| `Page` | doc_id, page_no, text, extraction_method, quality, tamil_ratio, tables[] |
| `Chunk` | chunk_id, doc_id, scheme_ids[], section (eligibility, benefits, documents, process, contact or general), lang, page_start, page_end, heading_path[], text (display), embed_text, numbers[] (normalized), published_on |
| `Scheme` | scheme_id, names {en, ta}, aliases[], level (central or state), department, categories[], beneficiary_tags[], doc_ids[], scheme_status (active, closed or unknown) |
| `Fact` | fact_id, type, unit or period, values / labels {en, ta}, ask {en, ta}, sensitivity, derive_from |
| `Rule` | scheme_id, version, status (draft, verified or retired), eligibility (node), exclusions (node), age_as_of, cites, verified_by, verified_on |
| `EligibilityResult` | scheme_id, verdict (ELIGIBLE, NOT_ELIGIBLE or UNKNOWN), reason_code, missing_facts[], failed_conditions[], trace, rule_version |
| `AskResponse` | mode (answer, clarify or abstain), reason_code, answer_md, citations[], eligibility[], facts_used{} (grounded or confirmed), proposed_facts{} (need a tap), followup_questions[], sources_only[], trace_id, versions{} |
| `GoldenItem` | see `06-EVALUATION.md` §2 |
| `Trace` (debug only) | trace_id, timings per stage, retrieval candidates + scores, guard outcomes, prompt versions, cache hits |

## 5. Repository layout
```
brace/
├── CLAUDE.md  KICKOFF.md  Makefile  docker-compose.yml  .env.example  .gitignore  .gitattributes  .editorconfig
├── pyproject.toml  uv.lock                  # uv workspace root
├── .claude/ settings.json  hooks/  rules/   # guardrails (+ skills/ if installed project-locally)
├── .github/workflows/ ci.yml  eval-nightly.yml
├── apps/
│   ├── api/  pyproject.toml  Dockerfile  src/brace_api/{main.py,settings.py,deps.py,routes/,schemas.py,sse.py,errors.py,ratelimit.py}  tests/
│   └── web/  package.json  next.config.ts  messages/{ta,en}.json  content/{schemes.json,eval-latest.json}
│             src/app/[locale]/{page,check,ask,schemes,about}/  src/components/  src/lib/{api,i18n,storage}/  e2e/
├── packages/
│   ├── engine/ src/brace_engine/{facts.py,dsl.py,evaluator.py,planner.py,render.py,loader.py,errors.py}  tests/
│   ├── rag/    src/brace_rag/{corpus/,ingest/,index/,retrieve/,llm/,answer/,prompts/}  tests/
│   ├── evals/  src/brace_evals/{golden.py,match.py,retrieval.py,faithfulness.py,abstention.py,calibrate.py,report.py}  tests/
│   └── cli/    src/brace_cli/main.py        # `brace` Typer app wiring all commands
├── rules/  registry.yaml (scheme names, aliases, docs)  facts.yaml  schemes/<scheme_id>.yaml (logic)  tests/<scheme_id>.yaml  schema/*.json
├── data/   manifest.yaml  raw/ (gitignored)  processed/ (gitignored)  index/ (artifact)
├── eval/   golden/{golden.yaml,golden.template.yaml,README.md,split_config.yaml,schema/,suggestions/}
│           reports/  baselines/  judge_audit/  cache/ (gitignored)
├── config/ thresholds.yaml  sections.yaml  fact_lexicon.yaml
├── deploy/ docker-compose.prod.yml  Caddyfile  scripts/{deploy.sh,backup.sh,duckdns.sh}
├── design-system/                           # persisted by UI UX Pro Max (Phase 07)
└── docs/   (this plan) reports/  DECISIONS.md
```

## 6. Environments
| | dev (WSL) | test (CI) | prod (VM) |
|---|---|---|---|
| Qdrant | docker compose `qdrant` | embedded local mode (`QDRANT_PATH`) | container, volume |
| Models | HF cache `~/.cache/huggingface` | cached via actions/cache (slow jobs only) | volume `hf-cache` |
| LLM | Gemini/Groq free + Ollama | `fake` provider only | Gemini → Groq (Ollama optional) |
| Web | `next dev` :3000, API :8000 (CORS on) | `next build` + Playwright with mocked API | static `out/` via Caddy, same origin |
| Data | full corpus | fixtures + small sample index | `data/index` artifact |

## 7. Versioning: every response and report carries these
- `corpus_version` = sha256 of the manifest + processed chunk ids (12 chars).
- `rules_version` = sha256 of `rules/**` canonical YAML (12 chars).
- `index` = collection `chunks_<corpus_version>_<embed_model_short>` behind alias `chunks`. Reindexing is
  blue/green: build the new collection, then swap the alias.
- `prompt_versions` = front-matter versions of prompt files. `thresholds_version` = version field in
  `config/thresholds.yaml`.
- `GET /v1/meta` exposes all of them, and the UI footer shows corpus date and rules version.

## 8. Cross-cutting concerns
- **i18n:** backend templates (reasons, abstentions, rule rendering) live in `{en,ta}` YAML. The web uses
  next-intl. Language codes are `ta` and `en`; `mixed` exists only as an input label.
- **Errors:** problem+json with `type`, `title`, `status`, `detail`, `trace_id`, plus a localized `title`
  when `lang` is given.
- **Caching:** LLM response cache (SQLite, keyed by provider, model, messages hash and params), query
  embedding LRU, answer cache keyed by (normalized question, lang, confirmed facts hash, corpus_version,
  rules_version).
- **Concurrency:** model inference runs in a bounded thread pool (size = CPU count). Requests beyond the
  queue limit get `503 + Retry-After`.
- **Decisions:** see `DECISIONS.md` (ADR-001…012).
