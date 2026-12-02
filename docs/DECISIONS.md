# Architecture Decision Records (append-only)

Format: `ADR-NNN · Title · Status · Date`, then context, decision, consequences. Claude appends new ADRs
whenever it deviates from the plan or a bake-off picks a winner. Never edit an accepted ADR; supersede it
with a new one.

---

### ADR-001 · Eligibility is evaluated by a deterministic 3-valued engine · Accepted · 2026-12-02
**Context:** the LLM must not decide eligibility, and the system must abstain when eligibility is unclear.
**Decision:** rules are YAML trees evaluated with Kleene strong logic (TRUE/FALSE/UNKNOWN). A missing fact
or an `unclear` node yields UNKNOWN, which becomes "ask for facts" or an abstention.
**Consequences:** abstention falls out of the logic instead of a heuristic. The wizard needs no LLM. The
rules need human verification.

### ADR-002 · Verdicts are rendered from engine JSON and locked against LLM drift · Accepted · 2026-12-02
The LLM may explain a verdict but never state a different one. A post-generation verdict-lock guard
compares the LLM's structured `verdict_mentions` with the engine output, and the UI badges read only engine
fields.

### ADR-003 · Hybrid retrieval: bge-m3 dense + sparse in Qdrant, RRF, cross-encoder rerank · Accepted (pending Phase 03 bake-off) · 2026-12-02
One multilingual model gives both semantic and lexical signals for Tamil and English without a Tamil
stemmer. Qdrant OSS runs as a server (prod) or embedded local mode (dev/tests) with the same client code.

### ADR-004 · Free LLMs via one OpenAI-compatible client and a fallback chain · Accepted · 2026-12-02
Gemini (free tier), then Groq (free plan), then local Ollama, all through the `openai` SDK with different
`base_url`s. Every call goes through a disk cache to save free-tier quota. Free-tier prompts may be used by
providers to improve products (Gemini states this), so PII is scrubbed before every call and the wizard
path never calls an LLM.

### ADR-005 · Progress-event streaming, not token streaming · Accepted · 2026-12-02
The faithfulness guards must run before users see text, so SSE carries stage events (searching → checking
eligibility → writing → verifying) followed by one verified result. A JSON fallback exists because
Cloudflare quick tunnels don't support SSE.

### ADR-006 · Golden evidence is labeled as quote spans, not chunk ids · Accepted · 2026-12-02
Chunk ids change when chunking changes. Labels are `(doc_id, page, quote)` and get mapped to chunks by
fuzzy overlap at eval time, so recall@k stays comparable across chunking experiments.

### ADR-007 · Offline index artifact; serving never needs OCR or GPU · Accepted · 2026-12-02
Ingestion and embedding run offline and export `data/index/` (parquet: payload + float16 dense + sparse).
At startup the API loads the artifact into Qdrant if the collection or alias is missing.

### ADR-008 · Static-export Next.js served by Caddy on the same origin as the API · Accepted · 2026-12-02
No SSR server to host, no CORS in prod (`/api/*` is proxied), and scheme pages are pre-rendered for SEO.
Vercel Hobby stays an optional alternative for non-commercial use.

### ADR-009 · $0 hosting: Oracle Cloud Always Free Arm VM · Accepted · 2026-12-02
Hugging Face Spaces now requires a paid plan for Docker/Gradio Spaces, so it is out. The Oracle Always Free
Ampere A1 allowance was halved on 2026-06-15 to 2 OCPU / 12 GB, which still fits the stack (~6–7 GB with
ONNX rerank). Fallback: run on your own machine with a Cloudflare quick tunnel for demos (no SSE, no
uptime guarantee).

### ADR-010 · Git is human-controlled, enforced by deny rules + PreToolUse hook · Accepted · 2026-12-02
Settings deny rules miss alternate forms (`git -C . push`), so a hook parses commands and blocks any
state-changing git or gh call. Claude prints commit commands at phase end.

### ADR-011 · Humans own ground truth (golden set + rule verification) · Accepted · 2026-12-02
A hook blocks Claude from editing `eval/golden/golden.yaml` and from writing any `verified` marker. Review
CLIs are deny-listed for Claude. This keeps the "hand-written" requirement and the metrics honest.

### ADR-012 · WSL2 as the dev environment on the Windows host · Accepted · 2026-12-02
Tesseract (tam), PyTorch CPU, Make, bash scripts and Docker all behave the same as on the Linux prod VM.
The repo lives in the WSL filesystem for I/O speed. Ollama stays on Windows and is reached via
`host.docker.internal` from containers.
