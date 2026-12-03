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

### ADR-013 · Native Windows dev environment instead of WSL2 (supersedes ADR-012 for this machine) · Accepted · 2026-12-02
**Context:** the developer works on native Windows 11 (PowerShell + Git Bash) with the repo at
`C:\Users\shesh\Desktop\nalam-plan`, not in WSL. CLAUDE.md and KICKOFF.md assume WSL2 Ubuntu.
**Decision:**
- The **Makefile stays the single task interface**. Recipes run in bash (`SHELL := bash`): natively on
  Linux/CI, via **Git Bash** on Windows. Run `make` from Git Bash; in PowerShell, `bash` can resolve to the
  WSL launcher. GNU make comes from `winget install --id ezwinports.make -e` (user scope, no admin).
- **Python 3.12 is uv-managed** (`.python-version`); the system Python 3.14 is left untouched.
- **Ollama** is used directly at `http://localhost:11434` from the host. Containers use
  `http://host.docker.internal:11434` (verified from a container on 2026-12-02).
- **Local URLs use `127.0.0.1`, not `localhost`**: on Windows `localhost` resolves to `::1` first, which
  added ~1.3 s per call to Docker services published on IPv4 only (measured on `/readyz`).
- **The CLI forces UTF-8 stdout/stderr**: piped Windows streams default to cp1252, which cannot encode
  Tamil (`nalam --help` crashed with `UnicodeEncodeError`).
- **Torch:** on Windows `platform_machine == 'AMD64'`, so the `x86_64` marker does not select the PyTorch
  CPU index; PyPI's Windows torch wheels are CPU-only anyway. No config change.
- **Tesseract** is the Windows build in `C:\Program Files\Tesseract-OCR` (needs the `tam` pack).
- CI and prod stay Linux. `.gitattributes` (`eol=lf`) keeps line endings identical across systems.

**Consequences:** Linux-only behaviour (case-sensitive paths, file modes) is not exercised locally; the
ubuntu CI jobs and the Linux Docker image build catch it. Docs that say "inside WSL" read as "in Git Bash"
for this developer.

### ADR-014 · Web toolchain pins: ESLint 9 and TypeScript 6.0 · Accepted · 2026-12-02
**Context:** "latest stable" at build time resolved ESLint 10 and TypeScript 7, but `eslint-config-next`
16.4's plugins (react, jsx-a11y, import) and typescript-eslint 8.74 require ESLint ≤ 9 and
TypeScript < 6.1 (unmet peer dependencies).
**Decision:** pin `eslint@^9` and `typescript@~6.0`, the newest versions the lint stack supports. The web
app is a standalone pnpm project in `apps/web` (lockfile `apps/web/pnpm-lock.yaml`). Build scripts for
`@parcel/watcher` and `@swc/core` (next-intl's optional message extractor, prebuilt binaries) are
explicitly denied in `apps/web/pnpm-workspace.yaml`. The app was hand-written rather than generated with
create-next-app, because that tool initializes a repository from a child process the git guard cannot see.

**Consequences:** ESLint 9 is flagged deprecated upstream. Revisit both pins when `eslint-config-next` and
typescript-eslint support ESLint 10 / TypeScript 7 (check in Phase 07).

### ADR-015 · Product renamed from Nalam (நலம்) to BRACE · Accepted · 2026-12-03
**Context:** PRD decision D2 (product name) was open with the placeholder "Nalam / நலம்". Before Phase 01 the
human chose **BRACE = Bilingual Retrieval, Abstention & Code-checked Eligibility**, which names the system's
three guarantees.
**Decision:** rename everywhere before any data or rules exist:
| Before | After |
|---|---|
| Python packages `nalam_api` `nalam_engine` `nalam_rag` `nalam_evals` `nalam_cli` | `brace_api` `brace_engine` `brace_rag` `brace_evals` `brace_cli` |
| Distributions `nalam` `nalam-api` `nalam-engine` `nalam-rag` `nalam-evals` `nalam-cli`, web `nalam-web` | `brace`, `brace-*`, `brace-web` (uv.lock regenerated with `uv sync --all-packages`) |
| CLI `nalam …` | `brace …` |
| `.claude/settings.json` allow/deny rules (`uv run nalam rules review *`, `nalam golden accept *` …) | same rules with `brace` |
| Compose project `nalam`, image `nalam-api`, logger names `nalam.*` | `brace`, `brace-api`, `brace.*` |
| `var/nalam.sqlite`, `https://nalam.example/problems/*`, `~/code/nalam`, `<you>/nalam.git` | `var/brace.sqlite`, `https://brace.example/problems/*`, `~/code/brace`, `<you>/brace.git` |
| UI `appName`/`title`: en "Nalam", ta "நலம்" | "BRACE" in both locales; the Tamil UI keeps the brand in Latin script ("BRACE: நலத்திட்டத் தேடல்") |

Kept as written, on purpose: ADR-001 to ADR-014 (this log is append-only) and the evidence in
`docs/reports/PHASE-00-REPORT.md` (commands that were really run), which gets a pointer to this ADR instead;
real filesystem names (the repo folder `nalam-plan`, the plan archive `nalam-plan.zip` in KICKOFF.md).
A new guard test asserts the `brace` deny rules exist and no `nalam` rule is left in `settings.json`.

**Consequences:** read any `nalam*` name in earlier ADRs and the Phase 00 report as the `brace*` name above.
The compose project rename creates a new Qdrant volume `brace_qdrant-data`; the old `nalam_qdrant-data`
volume and `nalam-api:latest` image are orphaned (Phase 00 stored no data in them) and can be removed by the
human. A local `.env` copied from the old `.env.example` may still say `SQLITE_PATH=var/nalam.sqlite`; it still
works, but update it to match. Problem `type` URIs changed; there are no API clients yet.

### ADR-016 · Corpus v1 = 2026-27 TN Policy Notes (TA + EN) + PM-KISAN guidelines; 22 schemes · Accepted · 2026-12-03
**Context:** Phase 01 needs official, current, bilingual documents for each selected scheme. Scheme
portals are mostly JS pages or English-only; G.O.s are scattered and often scanned. The Tamil Nadu
departmental **Policy Notes 2026-2027** are published by every department in Tamil and English as text
PDFs on `cms.tn.gov.in`, carry the post-2026 scheme names, and state eligibility for most welfare schemes.
**Decision:** corpus v1 is 9 departments × 2 languages of Policy Notes (Revenue & DM, SPI, SWWE, WDAP,
HFW, BC/MBC, Agriculture, Fisheries, RD) plus the GoI *PM-KISAN Revised Operational Guidelines* (EN,
pmkisan.gov.in) for the central exclusions = 19 PDFs, 4,390 pages. D1 (human): the starred candidates
minus weak rules → **22 schemes** (`data/schemes.selected.yaml`; the starred count was 25, not 26 as first
reported). D3 (human): PDFs stay gitignored; `data/manifest.yaml` pins URL + sha256 so anyone can re-fetch.
**Consequences:** Policy Notes summarise; some rule details live only in G.O.s (Magalir Urimai Thittam
ineligible categories, the meaning of "destitute", the NFBS trigger). Those rules stay unclear/unverified
until a human adds the G.O. to the manifest. The Tamil editions use the legacy TAU-Marutham font, so their
text layer is broken: Phase 02 must repair or OCR it (see `docs/reports/CORPUS_AUDIT.md`). Policy Notes
carry no publication date in their metadata; `published_on` stays unknown for 18 docs.

### ADR-017 · Facts models live in `brace_engine` (pure); money facts may be `point_in_time` · Accepted · 2026-12-03
**Context:** `docs/04` §2 defines `rules/facts.yaml`. The engine is pure (no I/O) and must own the fact
types it evaluates. The pension schemes cap **fixed assets** (a value held at one moment), but the unit
rule requires every money fact to declare `annual` or `monthly`.
**Decision:** `brace_engine.facts` holds frozen Pydantic models and `parse_facts(data)`; reading YAML and
cross-checking against the registry/manifest happens in `brace_cli` (`brace rules validate`). `Period` is
`annual | monthly | point_in_time`; `point_in_time` is only for stocks such as asset values. Comparisons
across periods stay forbidden without an explicit conversion.
**Consequences:** Phase 04's evaluator imports the same models. Rule validation must reject comparing a
`point_in_time` fact with a flow threshold.

### ADR-018 · Corpus fetcher verifies TLS against the OS trust store (`truststore`) · Accepted · 2026-12-03
**Context:** `pmkisan.gov.in` serves an incomplete certificate chain. `httpx` with certifi fails
(`CERTIFICATE_VERIFY_FAILED`), while browsers and Windows succeed because the OS fetches the missing
intermediate (AIA). Turning verification off is not acceptable.
**Decision:** the fetcher builds its `httpx.Client` with `truststore.SSLContext` (OS trust store; full
verification stays on, self-signed or wrong-host certificates are still rejected). New dependency:
`truststore` in `brace-rag` (free, MIT).
**Consequences:** fetch results can differ by OS trust store; on Linux CI the same chain may still fail and
end up in `data/raw/MANUAL_DOWNLOADS.md`, which is the intended fallback.

### ADR-019 · Corpus audit samples table detection (12 pages/doc by default) · Accepted · 2026-12-03
**Context:** PyMuPDF `find_tables()` costs ~2 s per page; a full pass over 4,390 pages takes hours.
**Decision:** `brace corpus audit --tables sample` (default) checks 12 evenly spread pages per document;
`--tables full` and `--tables off` exist. The report states the mode and pages checked. All other metrics
(text coverage, Tamil ratio, invalid sequences, fonts, image-only pages) use every page.
**Consequences:** table counts are a lower bound; Phase 02's table-aware chunking must not rely on them.

### ADR-020 · TAU-Marutham Tamil is OCR'd, not converted; OCR is reconciled with the text layer · Accepted · 2026-12-03
**Context:** every Tamil Policy Note uses TAU-Marutham subset fonts. Their text layer is unusable:
- the ToUnicode CMap is broken, so unmapped ligature glyphs come out as Latin-1/C1 codes (Þ, Ü, ä);
- pre-base vowels are in visual order;
- worst of all, many words map to *wrong but well-formed* letters (சபண்களின் for பெண்களின்), which no
  sequence detector can catch.

The subset fonts carry no cmap, no GSUB and no glyph names, so there is no table to rebuild a mapping
from. The converter attempt was time-boxed to 30 min (took about 15). Results on 54 pages / 3,768 Tamil
words:
- word validity: raw 0.720, after reorder 0.747;
- best open-tamil converter: anjal 0.792 (tscii 0.787, tab 0.778). No converter covers TAU-*.

All of these are below the 0.95 acceptance bar, and a "valid" word can still be wrong.

**Decision:**
1. A legacy conversion runs only for font families with a faithful open-tamil converter (Bamini,
   Vanavil, …). TAU-* and LT-TM fonts go to Tesseract (`tam+eng`, 300 dpi).
2. A page is OCR'd whole when ≥ 30% of its letters are bad or its Tamil ratio is too low; otherwise only
   the bad lines/cells are OCR'd. This is a new `extraction_method` value, `text+ocr_lines`, added to the
   four in `.claude/rules/rag.md`.
3. OCR output is reconciled with the text layer at the same position. Digit runs restore a dropped `.`/`,`
   (ரூ.25 → ரூ.2.5). Bullets and enumerators come from the layer only where the OCR token has no Tamil.
   Numbers the layer cannot confirm are counted per page (`number_mismatches`) and listed for review.
   Purely numeric table cells keep the layer text.
4. Tables are OCR'd cell by cell. Cell edges are snapped to the visible ruling lines (one TAU page had a
   detected edge inside the text). Landscape tables with rotated text get a grid from the drawn rules and
   per-cell upright OCR.
5. A line that still has invalid sequences is re-OCR'd alone (line mode at 300, then 400 dpi). The new
   reading is kept only if it has fewer invalid sequences. Combining marks are never stripped.

**Consequences:**
- About 12 s of CPU per Tamil page; ADR-021 keeps the page count small.
- Tamil integrity (DoD 2) measures *invalid sequences* only. A wrong-but-valid OCR word (டுசயல்படுத்த for
  செயல்படுத்த) passes it, so the human Tamil review of `INGESTION_SAMPLES.md` stays essential.
- The extractor carries `EXTRACTOR_VERSION` in the page cache key, so code changes re-extract.

### ADR-021 · v1 ingests only scheme-relevant page ranges (registry pages ± 3), recorded in the manifest · Accepted · 2026-12-03
**Context:** the corpus has 4,390 pages, mostly departmental budget narrative unrelated to the 22 schemes.
2,376 of them are TAU-Marutham Tamil pages, which need OCR (ADR-020). At the measured ~11.5 s of CPU per
page, OCR of every Tamil page costs about 7.6 CPU-hours (about 40 min wall on 12 workers), and it would
fill the index with off-topic text.
**Decision:** `brace corpus scope --write` derives per-document `ingest_pages` from
`rules/registry.yaml`:
- every `eligibility_pages` and `status_evidence` page, ± 3 pages of context (`chunk.context_pages`);
- clipped to the document and merged;
- stored in `data/manifest.yaml`, so a run is reproducible.

`ingest_pages: null` still means every page, and `brace ingest run --all-pages` ignores the scope.
**Consequences:**
- 194 of 4,390 pages are ingested, 85 of them Tamil OCR pages: about 16 CPU-minutes of OCR. A full forced
  run takes about 3.5 min wall.
- Facts outside the ranges are not retrievable. Golden quotes on such pages are reported as unchecked
  (e.g. PM-KISAN p8).
- Parity gaps: the EN ranges `swwe-en` 53–59 and `hfw-en` 93–99 have no registry page in the TA
  counterpart, so TA coverage there is missing until a human adds those pages to the registry and
  re-runs `brace corpus scope --write`.
