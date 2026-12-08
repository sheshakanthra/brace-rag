# 08 · API Contract (FastAPI, `/v1`)

In prod the browser calls `/api/v1/...` on the same origin; Caddy strips `/api`. In dev the browser calls
`http://localhost:8000/v1/...` with CORS on.
- **Language:** `lang` (`ta` | `en`) as a query param or body field; it localizes templates, labels and
  errors.
- **Every response** has an `X-Trace-Id` header. Rate-limit headers are on limited routes.
- **Errors:** RFC 9457 `application/problem+json`.
- **OpenAPI:** `/openapi.json`. Swagger UI is dev only. `uv run brace export openapi` writes
  `apps/api/openapi.json` (committed), and the web generates `src/lib/api/types.gen.ts` from it
  (`pnpm run gen:api`).

## Endpoints
| Method | Path | Purpose | Rate limit (default) |
|---|---|---|---|
| GET | `/healthz` | liveness | — |
| GET | `/readyz` | readiness: qdrant, models warmed, rules loaded, index alias | — |
| GET | `/v1/meta` | versions, features, latest eval summary | 60/min/IP |
| GET | `/v1/facts` | fact definitions + localized questions | 60/min/IP |
| POST | `/v1/eligibility/evaluate` | engine verdicts + next questions (**no LLM**) | 60/min/IP |
| GET | `/v1/schemes` | directory list (`q`, `level`, `tag`) | 60/min/IP |
| GET | `/v1/schemes/{scheme_id}` | detail with rendered rules and cited display fields | 60/min/IP |
| POST | `/v1/ask` | full pipeline, JSON | 10/min/IP, 100/day/IP |
| POST | `/v1/ask/stream` | the same, as SSE progress events + result | 10/min/IP, 100/day/IP |
| GET | `/v1/sources/{chunk_id}` | chunk text + document metadata for SourceDrawer | 120/min/IP |
| POST | `/v1/feedback` | helpful / not helpful | 30/min/IP |

## Schemas (abridged; the Pydantic models are the source of truth)
**`GET /v1/meta`**
```json
{"corpus_version": "3f9a1c0e7b2d", "corpus_updated_on": "2026-12-10", "rules_version": "a1b2c3d4e5f6",
 "index": "chunks_3f9a1c0e7b2d_bgem3", "models": {"embed": "BAAI/bge-m3", "rerank": "none"},
 "llm": {"generate": "gemini:<model>", "understand": "gemini:<model>"}, "prompt_versions": {"answer": 3, "understand": 2},
 "thresholds_version": 2, "features": {"streaming": true, "voice": true},
 "eval": {"date": "2026-12-20", "n_test": 72, "recall_at_5": 0.0, "faithfulness": 0.0, "abstention_accuracy": 0.0}}
```
`features.streaming` is read at runtime by the web app (no rebuild needed). Set it to `false` behind
Cloudflare quick tunnels, which have no SSE.

**`GET /v1/facts?lang=ta`**
```json
{"version": 1, "facts": [{"fact_id": "age_years", "type": "integer", "min": 0, "max": 120, "unit": "years",
  "question": "உங்கள் வயது என்ன (ஆண்டுகளில்)?", "why": "…", "sensitivity": "low"},
 {"fact_id": "gender", "type": "enum", "values": [{"value": "female", "label": "பெண்"}], "question": "…"}]}
```

**`POST /v1/eligibility/evaluate`**
```json
// request
{"facts": {"age_years": 64, "resident_of_tamil_nadu": true}, "scheme_ids": null, "as_of": null,
 "lang": "en", "asked": ["age_years"], "declined": []}
// response
{"results": [{"scheme_id": "…", "name": {"en": "…", "ta": "…"}, "verdict": "UNKNOWN", "reason_code": "MISSING_FACTS",
   "reasons": ["Age 64 meets: 60 or more [1]"], "missing_facts": ["annual_family_income_inr"],
   "failed_conditions": [], "cites": [{"n": 1, "doc_id": "…", "page": 2, "quote": "…", "url": "…#page=2"}],
   "benefit": {"text": "…", "cite_n": 2}}],
 "summary": {"eligible": 2, "maybe": 5, "not_eligible": 11},
 "next_questions": [{"fact_id": "annual_family_income_inr", "question": "…", "why": "Needed for 4 schemes"}],
 "facts_used": {"age_years": 64, "resident_of_tamil_nadu": true}, "as_of": "2026-12-02", "rules_version": "a1b2c3d4e5f6"}
```
Invalid facts (wrong type, out of domain, unknown fact) → **422** problem+json with per-field `errors[]`.

**`POST /v1/ask`** request:
`{"question": "…", "lang": "ta", "facts": {"age_years": 65}, "scheme_ids": null, "session_id": "uuid-optional"}`
(`facts` = confirmed facts; ≤ 1,000 chars question).
**`AskResponse`**
```json
{"mode": "answer", "reason_code": null, "lang": "ta",
 "answer_md": "… [1] … [2]",
 "citations": [{"n": 1, "chunk_id": "9f2c1a0b7d3e4f51", "doc_id": "…", "title": "…", "published_on": "2025-03-14",
                "page": 2, "section": "eligibility", "snippet": "…", "url": "https://…pdf#page=2"}],
 "eligibility": [{"scheme_id": "…", "verdict": "UNKNOWN", "reason_code": "MISSING_FACTS",
                  "missing_facts": ["annual_family_income_inr"], "reasons": ["…"]}],
 "facts_used": {"age_years": 65}, "proposed_facts": {"marital_status": "widowed"},
 "followup_questions": [{"fact_id": "annual_family_income_inr", "question": "…"}],
 "sources_only": [], "notes": [], "covered_schemes": [], "disclaimer": "…", "trace_id": "01JE…",
 "versions": {"corpus": "…", "rules": "…", "prompts": {"answer": 3}, "thresholds": 2}}
```
`mode ∈ {answer, clarify, abstain}`. `reason_code ∈ {MISSING_FACTS, RULE_UNCLEAR, RULE_UNVERIFIED,
LOW_RETRIEVAL_CONFIDENCE, UNGROUNDED_ANSWER, OUT_OF_SCOPE, CONFLICTING_SOURCES, DECISION_REQUEST,
SERVICE_DEGRADED}`. With mode = abstain, `answer_md` is a localized template and `sources_only` may hold
the top sources.

**`POST /v1/ask/stream`** (`text/event-stream`)
```
event: progress
data: {"stage": "understanding", "message": "புரிந்துகொள்கிறேன்…"}

event: progress
data: {"stage": "retrieving", "message": "ஆவணங்களில் தேடுகிறேன்…"}

event: result
data: {…AskResponse…}
```
- Stages: `understanding → retrieving → checking_eligibility → generating → verifying`. A heartbeat comment
  `: ping` goes out every 15 s.
- On failure: `event: error` with problem+json.
- Caddy must proxy with `flush_interval -1`.

**`GET /v1/sources/{chunk_id}`** →
`{"chunk_id", "doc_id", "title": {"en", "ta"}, "published_on", "page_start", "page_end", "section", "text", "source_url", "page_url"}`.

**`POST /v1/feedback`** →
`{"trace_id": "…", "helpful": false, "reason": "wrong|unclear|missing|other", "comment": "≤ 500 chars"}` →
**204**. The comment is PII-scrubbed before storage.

## Errors (problem+json)
```json
{"type": "https://brace.example/problems/rate-limited", "title": "Too many requests", "status": 429,
 "detail": "Try again in 40 seconds.", "trace_id": "01JE…", "title_localized": "சிறிது நேரம் கழித்து மீண்டும் முயலவும்"}
```
| Status | When |
|---|---|
| 400 | malformed input |
| 404 | unknown scheme, chunk or route |
| 413 | body > 16 KB |
| 422 | fact or schema validation |
| 429 | rate limit (`Retry-After`) |
| 503 | not ready, overloaded queue, or LLM chain down for `/ask` (`Retry-After`). `/ask` prefers a 200 with mode = abstain, reason `SERVICE_DEGRADED`, when sources are available |

## Versioning
Additive changes only within `/v1`. Breaking changes go to `/v2`, with `/v1` kept for one release.
