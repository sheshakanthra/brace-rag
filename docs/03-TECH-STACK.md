# 03 · Tech Stack ($0, local-first)

**Principles:** free forever, or free tier with a local fallback · permissive OSS licenses · boring where
possible, sharp where it matters (Tamil text, guards, evals) · one command to reproduce anything.
**Version policy:** use the latest stable release at build time, pinned by `uv.lock` and `pnpm-lock.yaml`.
The minimums below are floors, not targets.

## 1. Stack
| Layer | Choice | Why | License |
|---|---|---|---|
| Dev env | WSL2 Ubuntu 24.04 + Docker Desktop (WSL backend) | Same as the Linux prod VM; Tesseract and Torch behave | free |
| Python | **3.12** + **uv** workspace | fast resolver, lockfile, monorepo members | Apache/MIT |
| API | **FastAPI**, Uvicorn, Pydantic v2, pydantic-settings, structlog, limits, sse-starlette | typed, async, OpenAPI → TS types | MIT/BSD |
| CLI | Typer + Rich | human review CLIs (rules, golden) | MIT |
| Engine | pure Python + Pydantic; `fractions.Fraction` for money | deterministic, exact comparisons | — |
| PDF text | **PyMuPDF**, as an optional `ingest` extra only | best text, fonts, tables and rendering speed | **AGPL-3.0**: never install in the API image |
| OCR | **Tesseract 5** (`tam`, `eng`; `tessdata_best` Tamil if quality is low) via pytesseract | free, decent Tamil | Apache-2.0 |
| Tamil utils | `open-tamil` (legacy encodings → Unicode), stdlib `unicodedata` | Bamini/TSCII-era PDFs | MIT |
| Fuzzy match | rapidfuzz | quote validation, evidence matching | MIT |
| Embeddings | **BAAI/bge-m3** via FlagEmbedding (dense 1024 + sparse lexical) | multilingual, hybrid from one model, 8k ctx | MIT |
| Reranker | **none at query time** (ADR-025); bge-reranker-v2-m3 offline, retried in Phase 08 | too slow on CPU | Apache-2.0 |
| Vector DB | **Qdrant OSS** (server ≥ 1.15) via Docker; `qdrant-client` local mode in tests | hybrid prefetch + RRF, payload filters | Apache-2.0 |
| App DB | **SQLite** (WAL) | feedback, LLM cache and budgets; zero ops | public domain |
| LLM client | `httpx` on the providers' OpenAI-compatible endpoints (ADR-029) | one code path for Gemini, Groq, Ollama | BSD |
| LLM providers | **Gemini free tier** → **Groq free plan** → **Ollama** (local) | quality, then speed, then offline | free |
| Eval | own metrics in `packages/evals`, numpy, pandas, scikit-learn (κ) | transparent definitions, no framework churn | BSD |
| Frontend | **Next.js** (App Router, `output: 'export'`), React, **TypeScript strict** | static, SEO for scheme pages, no server to host | MIT |
| UI | **Tailwind CSS v4**, **shadcn/ui** (Radix), lucide-react | accessible primitives, themeable tokens | MIT |
| Design | **UI UX Pro Max** skill → persisted design system (Phase 07) | consistent tokens, UX rules | MIT |
| i18n | **next-intl** (`/ta`, `/en`) | static-export friendly | MIT |
| Data | TanStack Query, zod, openapi-typescript | typed API, caching | MIT |
| Markdown | react-markdown + rehype-sanitize | safe rendering | MIT |
| Fonts | Noto Sans Tamil + Noto Sans / Inter via `next/font` (self-hosted at build) | full Tamil coverage, no runtime Google calls | OFL |
| Tests | pytest, hypothesis, pytest-cov; Vitest + Testing Library; **Playwright** + @axe-core/playwright; **k6** | full pyramid + a11y + load | OSS |
| Quality | ruff, pyright, ESLint, Prettier, pip-audit, `pnpm audit`, gitleaks | lint, types, vulns, secrets | OSS |
| CI | GitHub Actions | free minutes for public repos | free |
| Hosting | **Oracle Cloud Always Free Ampere A1** + Docker Compose + **Caddy** (auto-HTTPS) + **DuckDNS** | $0 always-on | free |
| Demo fallback | your laptop + **Cloudflare quick tunnel** | no account, one command | free |

## 2. Free-tier facts (verified 2026-12-02; re-checked 2026-12-16 for Phase 09)
**Re-check 2026-12-16 (Phase 09.1).** Nothing breaks the plan, but two facts are now less certain:
- **Gemini:** Google no longer publishes free-tier limit tables. Third-party readings of AI Studio
  (Oct 2026) put Gemini 3.5 Flash-Lite at about 15 RPM / 500 RPD. Our daily budget of 200 stays
  conservative. The only reliable source is the project's own rate-limit page in AI Studio.
- **Groq:** most sources still give `openai/gpt-oss-120b` 30 RPM / 1K RPD / 8K TPM / 200K TPD.
  Unconfirmed reports say a cut to 10 RPM / 100 RPD took effect on 2026-12-14. Our 2026-12-16 dev
  eval made 118 Groq calls in a day, more than 100, so a hard 100 RPD cap is not visible yet. Groq is
  the eval judge and the API's second link, so check the console's Free Plan tab
  (`HUMAN_TASKS.md` #16).
- **Oracle:** the A1 cut to 2 OCPU / 12 GB is confirmed by several reports. Its enforcement date is
  given as 2026-06-15 or 2026-08-18. Instances above the limit are stopped or terminated.
- **Cloudflare quick tunnels:** unchanged (200 in-flight, then 429; no SSE; testing only).
- **Vercel Hobby:** unchanged (personal, non-commercial only).
| Service | Fact that shapes the design | Source |
|---|---|---|
| Gemini API | Free tier exists for text models (e.g. Gemini 3.x Flash / Flash-Lite and 2.5 Flash / Pro are listed). **Free-tier content is used to improve Google's products**, so PII is scrubbed and the wizard never calls an LLM. Limits are per project (RPM/TPM/RPD), shown in AI Studio. RPD resets at midnight Pacific (≈ 13:30 IST in winter). | ai.google.dev/pricing · ai.google.dev/gemini-api/docs/rate-limits |
| Groq | Free plan with no card. Limits apply per model at org level; e.g. `openai/gpt-oss-120b` ≈ 30 RPM, 1K RPD, 8K TPM (as of Sep 2026). Going over returns 429, never a bill. | console.groq.com/docs/rate-limits |
| Ollama | Local and unlimited; already installed on your Windows host. Used for eval re-runs and offline dev. | — |
| Hugging Face Spaces | Docker/Gradio Spaces **now require a paid plan** (static Spaces are still free), so **not used**. | huggingface.co/docs/hub/en/spaces-overview |
| Oracle Always Free | Ampere A1 allowance **halved on 2026-06-15** to 1,500 OCPU-h + 9,000 GB-h per month (= **2 OCPU + 12 GB** continuously). Enough for API + Qdrant + models (~6–7 GB). Signup asks for a card for identity verification; Always Free resources aren't charged. | docs.oracle.com … /FreeTier/resourceref.htm |
| Cloudflare quick tunnels | No account; random `*.trycloudflare.com` URL; 200 in-flight requests; **no SSE**; no uptime guarantee (demo only). | developers.cloudflare.com/tunnel/get-started/quick-tunnels/ |
| Vercel Hobby | Free, **personal non-commercial use only**. An optional frontend host. | vercel.com/docs/plans/hobby |

## 3. Model bake-off candidates (Phase 03): permissive licenses only
| Role | Candidate | License | Notes |
|---|---|---|---|
| Embedding | **BAAI/bge-m3** (baseline) | MIT | dense + sparse, 568M |
| Embedding | intfloat/multilingual-e5-large-instruct | MIT | dense only (pair with sparse from bge-m3 or BM25) |
| Embedding | Qwen/Qwen3-Embedding-0.6B | Apache-2.0 | dense, instruction-aware |
| Embedding | newer model topping MMTEB Tamil retrieval at build time | check | only if license is permissive |
| Reranker | **BAAI/bge-reranker-v2-m3** (baseline) | Apache-2.0 | 568M; ONNX int8 later |
| Reranker | ~~Alibaba-NLP/gte-multilingual-reranker-base~~ | Apache-2.0 | excluded: needs `trust_remote_code` (ADR-025) |
| Reranker | Qwen/Qwen3-Reranker-0.6B | Apache-2.0 | LLM-style reranker |
| ✗ excluded | jina-reranker-v2-base-multilingual | CC-BY-NC-4.0 | non-commercial license |

**LLM roles** (model ids chosen 2026-12-07, ADR-028; free lists change, so re-check them before Phase 09;
record them in `.env` and in every report):
| Role | Default | Fallbacks |
|---|---|---|
| Query understanding (fast, JSON) | `gemini-3.5-flash-lite` | Groq `openai/gpt-oss-20b` → Ollama |
| Answer generation | `gemini-3.5-flash-lite` | `gemini-3.6-flash` → Groq `openai/gpt-oss-120b` → Ollama |
| Eval judge (different family from the generator) | Groq `openai/gpt-oss-120b` | `gemini-3.6-flash` → Ollama |
| Rule drafting (offline) | `gemini-3.6-flash` | Groq `openai/gpt-oss-120b` |

## 4. Deliberately not used
- **LangChain / LlamaIndex:** every step must be explicit and auditable for guards, determinism and
  evaluation, and we save a lot of dependencies.
- **RAGAS:** we implement transparent metric definitions (`06-EVALUATION.md`). RAGAS is fine as an
  optional sanity cross-check.
- **Managed vector DBs, Supabase, Firebase, paid APIs:** these break the "$0, no subscriptions" rule.
- **Vercel AI SDK:** the backend is Python, so we use plain SSE with a JSON fallback.

## 5. Compute budget (prod VM: 2 OCPU Arm, 12 GB)
| Component | RAM (approx.) |
|---|---|
| bge-m3 (fp32, query-time) | 2.3 GB |
| bge-reranker-v2-m3: PyTorch fp32 → ONNX int8 | 2.3 GB → ~0.6 GB |
| Qdrant (≈ 5–20k chunks) | < 0.5 GB |
| FastAPI + workers | ~0.8 GB |
| Caddy | < 0.1 GB |
| **Total** | **~4.5–6.5 GB** (≥ 5 GB headroom) |
