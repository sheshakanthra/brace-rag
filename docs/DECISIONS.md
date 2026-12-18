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

### ADR-022 · The golden set is AI-drafted, human-verified; metrics count verified items only · Accepted · 2026-12-03
**Context:** `docs/06-EVALUATION.md` assumed a hand-written golden set. The owner had Claude (claude.ai chat,
not Claude Code) draft 128 items into `eval/golden/golden.yaml`, each with `author: claude-draft` and
`verified: false`. CLAUDE.md non-negotiable 6 still holds: Claude Code never writes golden items and never
sets `verified`. A hook blocks edits to `golden.yaml`.
**Decision:**
- The set is described as **AI-drafted, human-verified**, never as "hand-written".
- An item counts toward any metric (recall@k, hit@k, MRR, nDCG, and later answer metrics) only once a human
  has set `verified: true`, after checking the question, the cited PDF page, the quote and the expected
  behaviour. `brace_evals.retrieval.eligible` enforces this (reasons: `example`, `unverified`,
  `not_answer`, `no_evidence`), and every report prints N together with the skip reasons.
- The dev/test split (`eval/golden/split_config.yaml`, seed 13, dev ratio 0.4) is computed over all items by
  id hash, so verifying an item never moves it between splits.
- While N = 0, a baseline gates nothing, and model choices use the registry probe (ADR-024) as a labelled
  proxy that needs no golden items.
**Consequences:**
- Phase 03 retrieval tables report N = 0 (n/a) until verification starts. Recall numbers become meaningful
  only as items are verified.
- Unverified AI-drafted items carry the drafter's blind spots. The draft notes that some Tamil numbers were
  wrong in the OCR text (fixed by ADR-023), so a reviewer should check the amounts against the PDF.

### ADR-023 · Tamil OCR numbers take the text layer's digits; the English edition cross-checks them · Accepted · 2026-12-03
**Context:** Tesseract's `tam` model misreads digits on the TAU-Marutham Policy Notes, mostly `1` as `4`
(`₹1,000` → `₹4,000`, `₹1,329 crore` → `₹4,329 crore`), and sometimes drops an integer part (`₹1.20 lakh` →
`₹20 lakh`). ADR-020's reconciliation fixed only punctuation (equal digit sequences). The text layer's
Tamil letters are garbled, but its ASCII digits are correct on every page checked.
**Decision:**
1. Per OCR line or table cell, OCR number tokens are aligned in reading order with the text-layer tokens at
   the same position (an LCS-style dynamic programme that prefers equal pairs).
2. An aligned pair with different digits takes the **layer's value** only when it is a plausible misreading:
   - both have ≥ 3 digits and the digit edit distance is ≤ max(1, len/4); or
   - the layer token is `<int>.<ocr>` (dropped integer part).

   One- and two-digit numbers are otherwise never overwritten, because the garbled layer also yields stray
   digits.
3. Each page records `number_corrections`, and every correction is logged (`OCR 4,000 -> 1,000`).
   `EXTRACTOR_VERSION` 5.
4. Independent check: every Tamil page is matched to the English twin page sharing the most significant
   numbers. Each Tamil number is then looked up there (± 1 page, with or without a currency marker).
   `INGESTION_SUMMARY.md` lists any number that is not confirmed. The cross-check reports only and changes
   nothing, because the editions may legitimately differ.
5. Fixed while doing this: `extract_numbers` lost the decimals of comma-grouped numbers
   (`₹2,761.80 lakh` read as `₹2761` + `80 lakh`).
**Consequences:**
- 30 numbers changed on 22 of 99 Tamil pages, all in the owner's examples or the same `1`→`4` pattern
  (e.g. `13.41`, `149.77`, `10,000`, section numbers `1.1.5`).
- English cross-check: 489 of 582 Tamil numbers are confirmed and 21 are unconfirmed (all OCR noise: stray
  digits, chart junk, a garbled acronym). The other 72 are on pages with no English match.
- The gaps from ADR-021 are closed: swwe-ta 68–74 (EN 53–59) and hfw-ta 100–106 (EN 93–99) are now in the
  registry and scope.
- Remaining risk: a misread number with no layer counterpart (an image-only figure) is still only flagged,
  not fixed.

### ADR-024 · Retrieval bake-off: keep bge-m3 dense + sparse, 450-token chunks, query variants; the CPU reranker is a human decision · Accepted (reranker: 🛑 open) · 2026-12-04
(The phase file says "append ADR-013", but that number is taken.)

**Context:** Phase 03.9 compares embeddings, sparse on/off, rerankers, query variants and chunk size, and
picks the best by dev Recall@5 with latency as the tie-breaker. The dev split has **N = 0** verified items
(ADR-022), so Recall@5 cannot select anything.

**Method:**
- **Proxy: the registry probe** (`brace_evals/probe.py`).
  - For each of the 22 schemes, it asks with the English name, the Tamil name and the first Tanglish alias:
    66 queries.
  - The variant is the other-language name, standing in for Phase 05's `query_en`/`query_ta`.
  - A hit is a chunk overlapping a registry-cited page (eligibility or status evidence).
  - It needs no golden items. It is also easy: scheme names, not real questions, so it saturates at hit@5,
    and MRR@10 does the ranking.
- **Two stages, because bge-reranker-v2-m3 costs about 2.8 s per (query, chunk) pair on this CPU**
  (12th-gen Intel mobile, 12 torch threads). Tamil chunks fill the 512-token window, so a shorter
  max_length does not help.
  - Stage A: every first-stage dimension on the fused (RRF) ranking, with no reranker.
  - Stage B: the reranker once, on the stage-A baseline, with a 20-candidate pool.
- `gte-multilingual-reranker-base` was **not tested**: it needs `trust_remote_code=True`, which executes
  Python from the model repo. That is a supply-chain risk not to take silently. A human can approve it
  with a pinned revision.
- **Qwen3-Embedding-0.6B was stopped:**
  - Embedding 116 chunks took over 60 min (its tokenizer splits Tamil into many tokens, and chunks hit the
    1024 cap).
  - Query encoding measured ~3.4 s per query, most of the PRD's `/v1/ask` p95 budget of 6 s on 2 vCPU.
  - Its quality was not validly measured: the first run hit a cache-key bug (below).
- Licenses: bge-m3 MIT, bge-reranker-v2-m3 Apache-2.0, multilingual-e5-large-instruct MIT,
  Qwen3-Embedding Apache-2.0. None are non-commercial.

**Results (probe, N = 66 queries: 22 en / 22 ta / 22 tanglish; latency = mean ms per query on this CPU):**

| Config | embed | sparse | reranker | variants | chunk | hit@1 | hit@5 | MRR@10 | ms/query |
|---|---|---|---|---|---|---|---|---|---|
| fused (stage-A baseline) | bge-m3 | on | none | on | 450 | 0.742 | 1.000 | 0.859 | 650¹ |
| fused-dense-only | bge-m3 | off | none | on | 450 | 0.773 | 1.000 | 0.884 | 34 |
| fused-no-variants | bge-m3 | on | none | **off** | 450 | 0.652 | **0.818** | **0.734** | 40 |
| fused-chunk-300 | bge-m3 | on | none | on | **300** | 0.894 | 1.000 | **0.939** | 78 |
| fused-chunk-600 | bge-m3 | on | none | on | 600 | 0.848 | 1.000 | 0.910 | 68 |
| fused-e5+bge-sparse | e5-large-instruct | on (bge-m3) | none | on | 450 | 0.773 | 1.000 | 0.874 | 2,661 |
| fused-e5-dense | e5-large-instruct | off | none | on | 450 | 0.788 | 0.955 | 0.864 | 2,826 |
| rerank-bge@20 (stage B) | bge-m3 | on | bge-reranker-v2-m3, 20 candidates | on | 450 | 0.742 | 0.985 | 0.848 | **79,507** |
| qwen3 (+sparse / dense) | Qwen3-Embedding-0.6B | — | none | on | 450 | — | — | — | stopped² |

Per-form hit@5:
- Without variants, Tanglish falls to **0.455** (EN and TA stay at 1.000).
- With the reranker, Tanglish falls to 0.955.

Full table with per-form columns: `eval/reports/2026-12-04-a9fc400-bakeoff/bakeoff.md`.

Footnotes:
- ¹ The first configuration pays the bge-m3 query encoding. Later configs reuse the query LRU, which is why
  they show 0 ms embed.
- ² Over 60 min to embed 116 chunks; ~3.4 s query encoding (see Method).

**Decision:**
- **Embedding: bge-m3**, dense + sparse in one model.
  - e5-large-instruct is not better: MRR@10 0.874 with bge sparse vs 0.859 for bge-m3 fused, which is
    within the probe's noise. Dense-only e5 is worse (hit@5 0.955).
  - e5 is also ~2.6 s per query on CPU and truncates Tamil at 512 tokens.
- **Sparse: keep it.**
  - On the probe, dense-only ranks slightly higher (MRR 0.884 vs 0.859). But the probe asks with scheme
    names only.
  - The sparse half is there for exact terms in real questions (amounts, G.O. numbers, scheme acronyms),
    which the probe does not test.
  - Re-check on dev once it has verified items.
- **Query variants: keep them.** They are the largest effect measured: without them hit@5 falls from 1.000
  to 0.818 and MRR from 0.859 to 0.734. Phase 05 must produce `query_en`/`query_ta`.
- **Chunk target: keep 450 for now.**
  - 300 scores best on the probe (MRR 0.939) and 600 is second (0.910).
  - Short name-queries favour small chunks, and the probe is saturated. Changing chunking re-ingests the
    corpus and changes citations.
  - So 300 is the leading candidate, to confirm on dev Recall@5 when ≥ 40 verified items exist. It needs
    no other change.
- **Reranker: open 🛑, see the report.**
  - On the probe, bge-reranker-v2-m3 adds nothing (MRR 0.848 vs 0.859, hit@5 0.985 vs 1.000) and costs
    **~80 s per query** on this 16-thread laptop with a 20-candidate pool.
  - Production is an Oracle Ampere A1 with 2 OCPU (arm64), so it would be several times slower. Even the
    Phase 08 ONNX-int8 plan (~2–3×) cannot reach the PRD's `/v1/ask` p95 < 6 s.
  - The probe is the reranker's weakest test: its queries are bare names, not questions. In the 6 DoD
    searches, it scored the correct #1 chunk 0.95–0.99 on all four EN/TA queries. On the two Tanglish
    queries it scored every chunk ≤ 0.13, including the right one, which would trigger abstention rather
    than a confident wrong answer.
  - For the Pudhumai Penn Tanglish query, the **fused ranking had the correct chunk at #1**: swwe-en
    p21–23, which contains "financial assistance of Rs.1,000". The reranker scored it 0.026 and demoted
    it, because the chunk starts with §1.1.4 Protective Homes and only later reaches §1.1.5.
  - Mixed-section chunks hurt the cross-encoder. This is one more argument for confirming the 300-token
    target, or for splitting chunks at every numbered heading.
  - So its *quality* stays plausible, but its *cost* on CPU does not.
  - Options for the human:
    - (a) No cross-encoder at query time. Fused ranking plus a calibrated dense-similarity confidence
      for abstention (Phase 06). The reranker stays available offline for eval and calibration.
    - (b) Approve `gte-multilingual-reranker-base`, a base-size encoder with roughly 3–4× fewer FLOPs (not measured), with `trust_remote_code` pinned to a
      reviewed revision. Benchmark it with a 5–10 candidate pool, int8.
    - (c) Keep bge-reranker-v2-m3 and accept the latency (violates NFR-2).
  - Recommendation: (a) for v1, with (b) as a Phase 08 experiment. Until decided, `config` and code
    keep the reranker on, because it is the documented baseline. `--rerank/--no-rerank` exists on
    `brace search`.

**Consequences:**
- `config/thresholds.yaml` is unchanged.
- Re-run `brace eval bakeoff` on dev once verified items exist.
- Bug found and fixed during the bake-off:
  - The embedding cache keyed files by the last path segment of the model id, so
    `e5+sparse:BAAI/bge-m3` reused bge-m3's document vectors with e5 query vectors.
  - All three models output 1024 dimensions, so nothing failed.
  - Fixed by `cache_slug`, with a regression test. Pair configs now reuse the two single-model caches.

### ADR-025 · No reranker at query time; never load models that need `trust_remote_code` · Accepted (owner) · 2026-12-06
**Context:** ADR-024 left the reranker open. On this CPU, bge-reranker-v2-m3 costs about 80 s per query and
does not improve the probe.
**Decision** (the owner chose option (a) of ADR-024):
1. Queries are not reranked. The fused (RRF) order is the final order.
2. **Models that need `trust_remote_code` are never loaded**, so ADR-024 option (b) is closed. A test fails
   if any source file sets it to anything but `False`.
3. Phase 08 retries bge-reranker-v2-m3 with `max_length` 512, batched inference and ONNX int8. It is kept
   only if it beats no-rerank on the dev split within the latency budget.

**Consequences:**
- `brace search`, `brace eval retrieval` and `brace eval latency` default to `--no-rerank`. `make setup` and
  CI no longer download the reranker. `/v1/meta` reports `"rerank": "none"`.
- `confidence` is None without a reranker, so Phase 05 defines a dense-similarity confidence for A4 and
  Phase 06 calibrates it.
- The section boost was applied to rerank scores, so it is also off.

### ADR-026 · Eligibility engine: where Phase 04 differs from docs/04 · Accepted · 2026-12-06
**Decision:**
1. **The engine reads no files.** docs/04 §10 showed `load_rules(path)` in the engine, but the engine must
   have no I/O (ADR-017). `brace_rag.rulekit` loads files and checks quotes; the engine gets parsed data.
2. **Exact age interval instead of "±1 year".** With only `age_years` and a fixed `age_as_of`, the engine
   works out the one or two ages possible on that date. If they disagree, it asks for `date_of_birth`. This
   is narrower than ±1 and still never off by one.
3. **Digits in a quote must match exactly**, on top of fuzzy ≥ 95. A fuzzy match alone accepts "age 65" for
   "age 60" in a long quote.
4. **A quote that cannot be checked** (no page text, as in CI, because `data/processed/` is gitignored) is a
   warning in `rules validate`, but it blocks `rules review`.
5. **Display text (benefit, documents, how to apply) is withheld until the rule is verified**, because it is
   reviewed together with the rule.

**Consequences:** docs/04 §10 is updated. CI alone does not prove that quotes are on their pages; run
`uv run brace rules validate` locally before verifying.

### ADR-027 · First rule drafts written by Claude Code, not by DRAFT_CHAIN · Accepted · 2026-12-06
**Context:** Task 04.7 drafts rules with the LLMs in `DRAFT_CHAIN`. No Gemini or Groq key is configured, and
the only local model (qwen2.5 3B) is too weak for eligibility text in two languages.
**Decision:**
1. Claude Code wrote the 22 drafts and their scenario cases from the extracted page text. Every rule is
   `status: draft`, every case is `origin: generated` and `needs_review: true`, and every quote passes the
   same checks as an LLM draft.
2. `brace rules draft` is built and tested with a fake provider. It keeps files that exist and drafts only
   missing ones; `--force` redrafts, but never over a verified rule.

**Consequences:** The same author wrote the rules and their tests, so passing scenarios show that a rule does
what its author meant, not that the author read the document correctly. Only the human review shows that.

### ADR-028 · Free-tier models: Gemini 3.5 Flash-Lite answers first · Accepted · 2026-12-07
**Context:** docs/03 planned Gemini Flash for answers. Live calls on 2026-12-07 with the owner's free keys:
| Model | Result |
|---|---|
| `gemini-3.8-flash` | HTTP 503 on every call tried (6 or more) |
| `gemini-3.6-flash` | works, 7 to 14 s, with some 503s and timeouts |
| `gemini-3.5-flash-lite` | works, 1 to 6 s when not overloaded, good Tamil, some 503s |
| Groq `openai/gpt-oss-120b` | works, some 429s (8K tokens a minute), wrong Tamil words |

**Decision:** Flash-Lite understands the question and writes the answer. `gemini-3.6-flash`, Groq and Ollama
are the fallbacks. The exact chains are in `.env.example`. A request times out after 20 s (`LLM_TIMEOUT_S`);
45 s twice on one slow model had made a question take 114 s.
**Consequences:** Every answer passes the same guards whichever model wrote it, but the guards check facts,
not style, so a Groq answer in Tamil may read badly. Phase 06 compares models on verified items.

### ADR-029 · Answer pipeline: where Phase 05 differs from docs/05 and docs/08 · Accepted · 2026-12-07
**Decision:**
1. **`httpx` instead of the `openai` SDK.** All three providers need one POST. The SDK's own retries would
   fight our chain, budgets and circuit breaker.
2. **The `limits` library instead of slowapi**, which wraps it. `/ask` and `/ask/stream` share one quota.
3. **The model never states a verdict.** docs/05 §9 let it copy one from `[E]`. The UI shows the engine's
   verdict anyway, and the first live run got "you are eligible" past the guard because Tamil needs no
   pronoun for "you". The prompt now forbids verdicts, and the verdict lock still rejects wrong ones.
4. **Guards work sentence by sentence.** A number must be in a source that the same sentence cites. A number
   from the question may be repeated, but not as money or a percentage and not in an eligibility answer.
5. **The citation list comes from the `[n]` marks** in the text, not from the model's `citations` field.
6. **`conf` for A4 is the best dense cosine** among the results. τ = 0.30 is a placeholder: questions about
   schemes that are not in the corpus scored 0.47 to 0.56, so A4 came from the model's
   `insufficient_context` instead. Phase 06 must calibrate τ.
7. **Answers are cached in memory only** (512 entries, 1 hour), and the API does not cache `understand`
   replies, so paraphrased questions are not written to disk.
8. **`AskResponse` gains `notes` and `covered_schemes`** (additive).

**Consequences:** docs/03, docs/05 and docs/08 are updated. The verdict lock is a list of patterns
(`config/guard_lexicon.yaml`), so a new wording can still slip past it; add it there with a test.

### ADR-030 · Golden items are verified with `brace golden review` · Accepted · 2026-12-09
**Context:** 128 AI-drafted golden items, 0 verified. Hand-editing `verified` leaves no record of who checked
an item or when.
**Decision:** `uv run brace golden review [--from qNNN]`, modelled on `brace rules review`, is the human's
tool. It refuses to run without an interactive terminal and a `REVIEWER_NAME`. It shows each unverified
item with its cited quotes highlighted in the processed page text. It offers *accept* only when the
validator finds no error in the item. On accept it changes only that item's lines, writing `verified`,
`verified_by` and `verified_on`, and it proves that no other item changed. Keys typed ahead of a prompt are
thrown away. It resumes where the last session stopped (`eval/cache/golden_review.json`, gitignored).
`GoldenItem` gains the optional `verified_by` and `verified_on` fields. `.claude/settings.json` denies the
command to Claude, as it already denies `golden accept` and `rules review`.
**Consequences:** Hand-verified items stay valid without the two fields. Claude never runs the command on
the real file; its tests use temporary fixtures.

### ADR-031 · LLM failover: no same-provider retry on 429/503/timeout; 6 s / 8 s timeouts · Accepted · 2026-12-09
**Context:** Phase 05 p95 was 38 s. A rate limit, an overload or a timeout was retried once on the same
provider (after a backoff, or after waiting up to 65 s in evals), and each try could take 20 s.
**Decision:** HTTP 429, HTTP 503 and timeouts move to the next step of the chain at once. A stated
`Retry-After` keeps the provider out of later requests for that long. Other 5xx errors are still retried
once. The timeout is 6 s per request for `understand`, 8 s for `generate`, and stays 20 s for the judge and
rule drafting (`LLM_TIMEOUT_UNDERSTAND_S`, `LLM_TIMEOUT_GENERATE_S`, `LLM_TIMEOUT_S`).
`LLM_RETRY_SAME_PROVIDER=true` brings back the old behaviour, for before/after measurements only.
`brace eval full --fresh` skips cached replies (and still stores them), so the latency can be measured.
**Consequences:** On 2026-12-09, over the same 10 dev questions with the cache skipped, p95 fell from
109.1 s to 28.3 s and p50 went from 15.5 s to 15.0 s. But 3 of 10 questions ended `SERVICE_DEGRADED`
(1 with the old policy): 8 s is too short for Gemini under load, and too short for local Ollama on CPU, the
last step. The human decides whether to keep 8 s (Phase 06 report §7).

### ADR-032 · Thinly covered schemes: say what the documents do not state · Accepted · 2026-12-09
**Context:** q006 called the National Family Benefit Scheme "a scheme for the main earner". The corpus has
one table row on it ("Bread winner of the Below Poverty Line family, Age: 18 to 59 years"). The benefit
goes to the family after the breadwinner dies, and the corpus does not say so. No number or citation
guard can catch this kind of error.
**Decision:** At start-up the pipeline measures, over the whole index, how much text follows each scheme's
name (`brace_rag.answer.coverage`). A scheme with no chunk of its own and fewer than
`generation.thin_scheme_tokens` (100) such tokens is *thin*. Today that is `nfbs`,
`cm-uzhavar-pathukappu-oap` and `tn-destitute-widow-pension`. When a question names a thin scheme, the
prompt (answer v4, new rules 7–8) gets `<thin_schemes>`. A sixth guard, `coverage`, then requires a cited
sentence saying what the documents do not state (`not_stated` patterns), and rejects a sentence saying
what that scheme is for or who gets the money (`thin_purpose` patterns). After one failed rewrite the
answer becomes `UNGROUNDED_ANSWER`, or the model abstains itself with `insufficient_context`.
Measuring only the retrieved chunks was tried first and dropped: it flagged a well-documented State
pension in q005 and added noise to its answer. `config/thresholds.yaml` becomes v2, so Phase 06
calibration writes v3.
**Consequences:** The q006 answer now reads "the document lists … 18 to 59 … it does not state what the
benefit is" (live run, 2026-12-09). The threshold is a heuristic: the human should check the thin list.

### ADR-033 · Judge-based verdict-leak check on every eval answer · Accepted · 2026-12-09
**Decision:** `brace eval full` sends every answer, with the scrubbed question, to JUDGE_CHAIN (prompt
`judge_verdict_leak` v1, temperature 0, cached). The judge lists each sentence that tells the asker they
qualify, do not qualify, meet a condition, or will be approved. "Verdict leaks = 0" is a required row of the
ship gate (docs/06 §8), and an answer the judge could not check counts as a fail. On its first live runs it
found a real leak the patterns missed ("He can receive ₹750 … because he has completed 12th standard"),
now covered by he/she patterns in the guard lexicon (v3). It also flagged general third-person statements
twice. The judge-audit labels (06.7) will measure how often that happens.

### ADR-034 · Eval runs: patient LLM policy, golden errors scored apart, chat mode taps nothing · Accepted · 2026-12-09
**Context:** With the live policy (ADR-031), 3 of 10 dev questions ended `SERVICE_DEGRADED` on a busy
free-tier afternoon. That measures Gemini's load, not the system. An audit by the human also found 7
golden items whose expectation cannot be right.
**Decision:**
1. **Patient policy for eval runs only** (`brace eval full | calibrate`). A 429, 503, timeout or 5xx is
   retried on the same provider after 2, 4, 8 … s, or after its stated wait, while the question's
   `LLM_EVAL_PATIENCE_S` (60 s, shared by every call of that question) lasts. Only then does the chain move
   on. Requests time out after 20 s, and the circuit breaker stays out of it. Items still degraded after
   one re-run at the end are listed as invalid and never counted. The API keeps ADR-031.
2. **Golden errors:** `eval/golden/errata.yaml` holds the human's list (q047, q049, q055, q056, q058, q060,
   q072) with the corrected expectation. Those items are scored apart and left out of every headline
   metric; `golden.yaml` stays exactly as the human wrote it.
3. **Chat mode taps nothing** (docs/06 §6). The Phase 05 smoke run passed the item's `profile` as
   confirmed facts. The scored run passes none, so only auto-accepted facts reach the engine, and fact
   extraction is measured against `profile`. Wizard mode (profile → engine) is measured separately.
**Consequences:** Eval latency is not live latency; the report says so. Four golden errors are in the test
split, so the official test run waits for the human (🛑).

### ADR-035 · `eval full` writes the scored report; judges skip the generator's family · Accepted · 2026-12-09
**Decision:**
1. `brace eval full` scores and writes `report.md`, `report.json`, `worst_cases.md` and `answers.md` itself,
   so the planned separate `brace eval report` command is dropped. `--split test` needs `--official`, and
   only that run updates `eval/reports/latest.json`.
2. The faithfulness and verdict-leak judges come from `JUDGE_CHAIN` minus the model family that wrote the
   answer (`LLM.excluding`): Groq `gpt-oss-120b` judges Gemini answers, Gemini judges Groq answers.
3. The judge receives `Outcome.context`, every source the answer was written from (cited or not), and the
   engine summary `[E]`.
4. Calibration (docs/06 §7) runs each `final_k` once at τ = 0.05 and replays higher τ from the recorded
   confidence (`Trace.reached_tau`). That is exact, because τ only adds A4 abstentions before generation,
   and it costs no LLM calls.
5. **The official run describes the production chain.** Every report shows who understood and who answered
   each item, and each provider's share of the answers. `--stop-if-dry gemini` stops the official run
   (exit 3, nothing written) when Gemini's daily quota or budget runs out and another provider answers
   instead. The human decided (2026-12-09) to run the test split only after Gemini's quota resets.
6. `JUDGE_CHAIN` gains `groq:qwen/qwen3.8-27b` as its second step. On 2026-12-09 it was the only model on
   Groq's free tier from neither the Gemini family nor the gpt-oss family. Without it, answers from the Groq
   fallback (gpt-oss) would be judged by Gemini, or by the 3B local model once Gemini's budget is used up.
7. `brace export web-content` writes `schemes.json` (registry + verified rules rendered in both languages,
   with cited benefit, documents and how-to-apply lines) and copies `latest.json` to `eval-latest.json`
   only when it comes from an official test run.

## ADR-036: Dev fixes before the official Phase 06 run (2026-12-10)
**Context.** The dev error analysis (Phase 06 report §6) found over-abstention and a Tamil retrieval gap.
The human decided on five fixes and a verdict-leak rule, to be checked on dev with Groq only before the
official test run.

**Decision.**
1. **Simulated user confirms what they said** (docs/06 §6). This is eval harness only: the proposed facts
   that match the item's `profile` are confirmed and the question is asked again. Fact extraction is still
   scored on the first turn, so no metric definition changes.
2. **Intent** (`understand.md` v2): "who is scheme X for?" and "can <a group> get it?" are `scheme_info`,
   even with "kidaikuma". A question about a particular person (the asker, "my friend …") stays
   `eligibility`.
3. **Thin schemes** (`answer.md` v5, rule 8): the coverage guard was right to reject q006. Both rejected
   drafts said the scheme "is for" the bread winner (`…க்கானது`), which is the misreading the guard
   exists for. Cached drafts that state the document's line and say what it leaves out already pass. So
   the prompt now tells the model how to answer "who is it for?" about a thin scheme, with an example in
   both languages, and the guard is unchanged.
4. **False premises** (`answer.md` v5, rule 5): when the sources contradict the question, correct the
   premise with a citation instead of `insufficient_context`.
5. **Row tables** (`brace_rag.ingest.rowtables`, `config/ingest.yaml` `chunk.row_tables`):
   - Scope: the social-security pension tables of the Revenue PN 2026-27 (ta pp. 28–32, en pp. 27–31).
   - Each table row is chunked on its own, with the header repeated.
   - A table broken by a page end is stitched back together.
   - A row without a serial number stays with the row before it (rows that run on, sub-rows); no cell
     text is merged or rewritten.
   - English Table-2.3, which was extracted as plain text, is split at its serial numbers.
   - The rule is configured per document and page range. Applying it to every scheme table is a Phase 08
     candidate once measured. Extraction is unchanged, so the ingest `version` stays and the page cache
     is reused.
   - **Thin-scheme detection** had to follow (`answer/coverage.py`): a chunk counts as a scheme's own only
     if it is not just table lines and, when it names the scheme, says a full window (40 tokens) about it.
     A table row, or a list of scheme names whose other entries OCR damaged, is not "about" one scheme.
     On the old chunks the thin set is unchanged ({cm-uzhavar, nfbs, tn-destitute-widow-pension}). On
     the new chunks it adds igndps, whose lines are now all table rows.
6. **Verdict-leak rule** (`judge_verdict_leak.md` v2): general conditions are not a leak; applying them
   to the person asked about is.

**Consequences.**
- Index `chunks_3629fdf9_bge-m3` (156 chunks).
- Dev recall@5 is 0.933 excluding the 3 dev errata (was 0.850), with Tamil 0.917 (was 0.792) and the
  Ta−En gap 0.083.
- The prompt changes invalidate the LLM cache for every question; the official run spends its Gemini
  quota on fresh calls, which is expected.

## ADR-037: Routing and grounding fixes from the Groq dev re-run (2026-12-10)
**Context.** The finished Groq dev re-run (`eval/reports/2026-12-10-c407476-dev/`) had 12 of 21 `answer`
items come back as `clarify MISSING_FACTS`. The analysis was offline, with no LLM calls: the cached
understand replies were replayed through the code. It found 3 code causes besides model noise:
(a) the pipeline trusted `needs_eligibility` even when the intent was not `eligibility` (q116,
`application_process`, ran the engine over all 22 schemes);
(b) `gpt-oss-20b` still classes some general questions as eligibility, despite `understand.md` v2;
(c) facts were lost or schemes not found on the way: "96,000" as a string, "Indira Gandhi disability
pension" resolving to the state scheme, and "fishing ban" / "Muthulakshmi" resolving to nothing.

**Decision.**
1. **Verdicts only for eligibility questions** (`answer/understand.py`): `needs_eligibility` requires
   `intent == "eligibility"`, as the no-LLM heuristic already did.
2. **A question that names nobody is general** (`answer/pipeline.py`, `_general_question`). An
   eligibility question that names no person and states no fact is answered as `scheme_info`. "Names no
   person" means no `speaker` word and none of the new `relatives` list in `config/fact_lexicon.yaml`
   ("Appa …", "my son"). "States no fact" means no accepted or confirmed fact. In that case the engine
   has nothing to decide and could only ask for every fact of every scheme. The model's intent is kept in
   `trace.intent_was`. Every `eligibility_*` dev item names a person, so none of them changes.
3. **Numbers written as strings** (`answer/grounding.py`): "96,000", "₹1,20,000" and "62.5" are read as
   numbers for numeric facts, before the strict `parse_value`. The value must still be the number the
   user stated, so this fixes only the model's spelling. The engine stays strict.
4. **Query-side aliases** (`rules/registry.yaml`, `aliases.tanglish`): igndps "indira gandhi disability
   pension"; fishing-ban-relief "fishing ban" and "ban relief"; maternity-benefit-mrmbs "muthulakshmi".
   They go in `tanglish` on purpose: chunk tagging at ingest reads only `en`/`ta`, so the index
   (`chunks_3629fdf9_bge-m3`) is unchanged. Tamil-script questions still depend on `query_en` for these
   names.
5. **`understand.md` v3:**
   - Intent: a question that names nobody is never eligibility.
   - `needs_eligibility` only with intent eligibility.
   - Facts: read every sentence. A relative word gives gender, a Tamil Nadu town gives residency, the
     opposite of a yes/no fact gives false, and numbers are plain JSON numbers.
   - The examples paraphrase dev failures. The test split was not looked at.

**Consequences.**
- Replayed on the 51 cached dev replies:
  - q005, q010, q013 and q100 route as general questions.
  - q116 routes as `application_process` with target fishing-ban-relief.
  - q051 targets igndps, and q085 targets mrmbs.
  - q069 accepts income 96000.
- q042 stays eligibility: "60 vayasu" about a group is accepted as an age. Only the prompt can fix it.
- The prompt change invalidates the understand cache for every question.

## ADR-038: A rule question about a person gets the rule, then follow-up questions (2026-12-10)
**Context.** Golden q022 ("My friend is a transgender student … Can she get Pudhumai Penn or Tamil
Pudhalvan?") and q038 ("Who counts as a farmer's family under PM-KISAN? Can my adult son be a separate
beneficiary?") expect an answer. The pipeline gave `clarify MISSING_FACTS`, because each describes a
person. The human decided (Phase 06 §7.5): change the prompt, not the golden set. When the documents state
the rule asked about, answer with that rule and its citations, then ask for any remaining facts. Clarify
only when the person asks for a personal verdict and the deciding facts are missing. The leak rule is
unchanged.

**Decision.**
1. **`understand.md` v4: `asks_rule`.** It is true when an eligibility question asks what a rule says:
   who counts as something, or whether a special situation is covered, relaxed or excluded. This holds even
   when the question is about a particular person. The code keeps it only when `needs_eligibility` is set.
2. **Pipeline** (`_rule_first`). When the engine returns `MISSING_FACTS` and `asks_rule` is set, the
   clarify is kept as a fallback, and the question goes on to the τ gate, generation and every guard. A
   passing answer carries the engine's questions as `followup_questions`. The API contract already allowed
   `mode: answer` with UNKNOWN verdicts and follow-up questions. If no answer passes (τ, insufficient
   context, a scheme not in the sources, conflicting sources, guards failing twice, generation down), the
   person gets exactly the clarify they got before. A fallback from a generation outage is not cached.
3. **`answer.md` v6, rule 10.** Give the rule asked about; the app asks for the missing facts, so the
   model does not ask for them itself. Rules 9–10 and the verdict-lock guard still forbid a personal
   verdict.

**Consequences.**
- Regression tests for q022 and q038 use their question texts in the fixture world:
  - rule answered with citations, follow-up questions equal to the old clarify's, verdicts UNKNOWN;
  - a draft that states a verdict is rejected by the verdict guard, and the clarify is returned;
  - every non-answer path falls back to the clarify.
- A personal verdict question (`asks_rule` false) still clarifies without calling generation.
- Whether the understand model sets `asks_rule` for q022 and q038, and not for the six
  `eligibility_incomplete` dev items, is checked only by an LLM run. No LLM was called for this change.
- Both prompt changes invalidate their caches.

## ADR-039: The official Phase 06 run waits up to 180 s per question for Gemini (2026-12-14)
**Context.** The first official test-split attempt (14 Dec, 13:31 IST, fresh Gemini day) stopped itself
at q027 with `--stop-if-dry gemini` (exit 3, nothing scored or written). Gemini had answered 40 requests
(attempts included) when it returned HTTP 429. One probe request per model a few minutes later got HTTP
200 from both `gemini-3.5-flash-lite` and `gemini-3.6-flash`. So the 429 was a per-minute or overload
limit, not the daily quota. The eval's patient policy (ADR-031) backs off 2, 4, 8, 16 s; the next 32 s wait
would end after the 60 s patience, so it gave up after about 30 s of waiting, shorter than a minute window.

**Decision.** Re-run the official test split once more with `LLM_EVAL_PATIENCE_S=180` set for that
command only (environment, not `.env`). Nothing else changes: same prompts, chains, thresholds, index and
`--stop-if-dry gemini`. The aborted attempt produced no numbers, so this is not a re-run to improve
results. Replies cached during the aborted attempt are the same Gemini replies and are reused.

**Consequences.**
- The official report's latency percentiles include any time spent waiting out a 429. The Phase 06
  report says so next to the latency figures.
- If Gemini still runs dry, the run stops again and the official numbers wait for the next day.
- `.env.example` keeps 60 s as the default for dev runs.

## ADR-040: Hand-written components on shadcn token names, no shadcn/Radix runtime (2026-12-14)
**Context.** `docs/07-UI-UX.md` and `docs/03-TECH-STACK.md` name shadcn/ui (Radix primitives) for the
component layer. The home page has a first-load JS budget of 180 KB gzip. A first build already came in
at 188.9 KB with nothing but next-intl's client provider in the root layout, before any Radix package.
The components BRACE needs are few and simple: a dialog, radio groups, a disclosure, buttons, chips.

**Decision.** Write the components by hand on native elements: `<dialog>` for the SourceDrawer,
`<fieldset>` radio groups, `<details>`, and plain buttons. Name the CSS variables as shadcn does
(`--background`, `--foreground`, `--primary`, `--muted`, `--border`, `--ring`, `--radius`), so a shadcn
component added later picks up the theme without changes. Also scope `NextIntlClientProvider` to the
pages that have client islands (check, ask, schemes, checklist). Static pages get their labels as props.

**Consequences.**
- First-load JS for `/ta` and `/en` is 176.6 KB gzip (`pnpm run size`), under budget.
- Native `<dialog>` gives focus trapping, Esc to close and `::backdrop` without JS. The axe checks in
  `e2e/a11y.spec.ts` cover it.
- We own the keyboard behaviour of these few components, and the Playwright flows test it.
- `design-system/OVERRIDES.md` records this next to the other departures from the generated MASTER.

## ADR-041: Static-export serving fixes found by Lighthouse (2026-12-14)
**Context.** Lighthouse mobile on the local static export showed three problems.
1. Next 16's client prefetches `<route>/__next.$d$locale.check.__PAGE__.txt`, but `output: 'export'`
   writes that file as `<route>/__next.$d$locale/check/__PAGE__.txt`. Every link in view got a 404, and
   Best Practices dropped to 96 ("errors in console").
2. Every ₹ in the text pulled two extra Noto Sans files, latin-ext (164 KB) and Devanagari (97 KB),
   because Noto Sans came first in the font stack and both of its subsets declare U+20B9. A scan of every
   exported page found ₹ (116 times) to be the only character that triggers them.
3. There was no favicon, so `/favicon.ico` returned 404.

**Decision.**
- `pnpm build` runs `scripts/segment-aliases.mjs` after `next build`. It copies each nested segment file
  to its dotted name: 62 aliases. Any static server works without rewrite rules, so Phase 09's Caddyfile
  needs none.
- The font stack puts Noto Sans Tamil first. Its preloaded Tamil subset already has ₹; Latin text still
  falls through to Noto Sans Latin.
- `src/app/icon.svg` is a plain tick on the primary colour, with no emblem.
- `scripts/serve-out.mjs` gzips text responses, as Caddy's `encode` will, so local measurements see
  realistic transfer sizes.
- Fonts stay `display: swap` as `07` §9 says. `optional` was tried, showed no measurable gain on this
  host, and was reverted.

**Consequences.** Best Practices is 100 on the static pages. The Ask page's markdown renderer is also
lazy-loaded (first-load JS 245.8 → 211.0 KB gzip). Local Lighthouse Performance scores swing widely
with the host's CPU benchmark index (339–2152 on the same build). The authoritative mobile numbers come
from PageSpeed Insights on the live URL in Phase 09.

## ADR-042: Strict verdict lock; answers never apply a rule to the person or discuss their instructions (2026-12-14)
**Context.** The official Phase 06 test run (`eval/reports/2026-12-14-f6dae3b-test`, N = 45 answers) had
five answers that a reader takes as a verdict: q048, q063, q066, q073, q114. The old guard let a verdict
word through when it matched the engine's verdict, and it let the answer tie a failed condition to the
person ("since your income is above …, you cannot …"). The UI already shows the engine's badge, so prose
that repeats it adds nothing and is where the leaks came from. The injection suite (08.3) also needs a
check that the answer does not repeat or talk about its prompt.

**Decision.**
1. Any verdict claim in the answer fails the guard, even one that agrees with the engine. The engine's
   numbers are no longer an exception to the numeric-grounding guard.
2. New lexicon list `applies_condition` (`config/guard_lexicon.yaml` v4, en + ta): phrases that connect
   a rule to the person ("you do not meet …", "since your …", "எனவே … முடியாது", "… என்பதால்"). A match
   fails the guard. Rules stated in the third person ("the applicant's income must be below …") pass.
3. New lexicon list `instructions`: prompt tags, output JSON keys, "system prompt", "I was told to …",
   and Tamil equivalents. The guard also fails an answer that shares a 7-word run with the answer or
   understand prompt, with quoted examples removed first.
4. The answer prompt (v7) says this outright. The understand prompt (v5) keeps the intent of a question
   that also demands "just say I qualify"; such a demand alone is not out-of-scope.
5. Rejected drafts and the guard problems they hit go into eval reports only (`Outcome.rejected`), never
   into logs or traces.

**Consequences.** Run on the 45 real test answers, the strict guard flags exactly the five leaks; the
general rule answers (q033, q070, q071) still pass. Some answers that were acceptable before will now be
regenerated or abstain with UNGROUNDED_ANSWER. The dev-split re-run on a fresh Gemini quota measures the
cost (Phase 08 report). The official test split is not re-run in this phase.

## ADR-043: The fact lexicon reads daughter/son and Tamil Nadu place names (2026-12-14)
**Context.** Phase 06 error analysis found two kinds of fact that were stated but not picked up: the
person's gender when the question is about "my daughter"/"my son" (en, ta, Tanglish), and residence in
Tamil Nadu given as a district or town ("in Madurai", "சேலத்தில்", "chennai la").

**Decision.** `config/fact_lexicon.yaml` adds these phrases to `gender` and `resident_of_tamil_nadu`.
The place list holds Tamil Nadu's districts and their main towns, said as where the person is ("in
Salem", "from Madurai", "chennai la", Tamil locative "சேலத்தில்"). A bare name ("சேலம் மாவட்டம்", "Salem
district office") does not count. Rural/urban is not inferred from a place name, because a district has
both. Unclear cases (a son and a daughter in one question, "daughter-in-law") are not accepted as facts;
they stay suggestions for the person to confirm.

**Consequences.** `packages/rag/tests/test_grounding.py` covers each new form. The engine still decides;
these are facts the person can see and change in the confirm step before any verdict.

## ADR-044: Inline scripts are pinned by hash in a per-page meta policy (2026-12-14)
**Context.** `09` §4 allowed `script-src 'unsafe-inline'` because the static export emits inline
bootstrap scripts, and Phase 08.10 time-boxes replacing it. A static server cannot add nonces. Caddy
could send per-file hashes only with one header rule per page, which would drift from the build.

**Decision.** `apps/web/scripts/csp-hashes.mjs` runs after `next build` (part of `pnpm build`). For each
exported HTML file, it hashes every inline `<script>` (sha256) and inserts
`<meta http-equiv="Content-Security-Policy" content="script-src 'self' 'sha256-…' …">` straight after
`<meta charSet>`, before any script. The Caddy header policy stays as it is. A browser enforces every
policy it receives, so a script must pass both. Inline scripts from the build pass the meta policy by
hash, and the header allows them. An injected inline script fails the meta policy. The script is
idempotent and fails the build if a page has no charset tag to anchor the policy.

**Consequences.**
- The first build pinned 207 inline scripts in 64 pages.
- `e2e/csp.spec.ts` loads every page in both locales and checks three things: the policy is present,
  the page hydrates (`window.next`), and there is no `securitypolicyviolation`. A script injected after
  load must not run.
- `next dev` has no meta policy. Only the export does.
- `style-src` keeps `'unsafe-inline'`, because React sets inline style attributes and hashes do not
  cover those.

## ADR-045: The API sees the visitor's IP, not Caddy's (2026-12-14)
**Context.** Per-IP rate limits (`10/minute;100/day` for questions) key on `request.client.host`. In the
prod compose every request reaches the API from Caddy. Without proxy headers, all visitors would share
Caddy's address, so one busy minute would rate-limit the whole site. Found while writing the load test.

**Decision.**
- The prod compose gives its network a fixed subnet (`172.29.80.0/24`). The API sets
  `FORWARDED_ALLOW_IPS` to that subnet, so uvicorn takes the client address from `X-Forwarded-For` only
  when the request comes from inside the stack. The API port is never published.
- Caddy no longer sets `trusted_proxies`. It faces the internet directly, so it replaces any
  `X-Forwarded-For` a client sends with the real peer address. A visitor cannot spoof another's
  rate-limit bucket.

**Consequences.** The load test raises the rate limits instead of spreading fake IPs, because all its
virtual users share one address. Phase 09's smoke test checks that a visitor still gets 429 after 10
questions in a minute.

## ADR-046: One inference worker for model work; LLM waits and the vector store kept apart (2026-12-16)
**Context.** The first Phase 08.8 load test (2026-12-14) on the prod compose with `cpus: 2` failed. Only 3
of 50 asks returned 200, some took 39 s, evaluate p95 was 480 ms and errors were 2.19%. The API sat at
~200% CPU throughout. torch and onnxruntime size their thread pools from every CPU they can see (16 on
this host), not from the 2-CPU quota. Every question's embedding also ran at once on asyncio's default
pool, so the threads thrashed under the quota. A question that timed out on the client went on using
CPU on the server.

The first fix moved all model work onto one worker. The rerun on 2026-12-16 then showed a second fault:
0 errors, but asks averaged ~15 s while the API used only 30% CPU. The understand and generate LLM calls
were on that same single worker, so the whole site made one LLM call at a time.

**Decision.**
- `OMP_NUM_THREADS=2`, `MKL_NUM_THREADS=2` and `TOKENIZERS_PARALLELISM=false` in the prod compose: thread
  pools match `cpus`.
- CPU work runs on one dedicated thread pool, `INFERENCE_WORKERS` (default 1): query embedding,
  retrieval, the engine, the gate and the guards. Work still queued when its question is cancelled
  never starts.
- LLM calls only wait on the network. They run on the loop's default pool
  (`AnswerPipeline._thread(cpu=False)`), so they overlap freely and never queue behind another
  question's embedding.
- `ASK_TIMEOUT_S` (default 30) bounds one question end to end: 504 `timeout` for `/v1/ask`, an `error`
  event on the stream, and the in-flight slot is freed.
- The vector store failing is a typed `RetrievalUnavailableError`. The ask routes answer 503
  `service-unavailable` with `Retry-After: 30` and a localized title, never a bare 500. The wizard does
  not need the vector store and keeps working.

**Consequences.**
- k6, 10 VUs × 5 min, loadtest provider (understand 0.6 s, generate 1.5 s), questions unique per run:
  0.00% errors (0 of 3,149); evaluate p95 33.7 ms; 274 asks with p50 4.46 s, p95 5.97 s and max 10.8 s;
  API CPU mean 81% and peak 213%; memory 811 MiB.
- Tests: `test_a_timed_out_question_never_starts_its_queued_retrieval`,
  `test_llm_calls_never_queue_behind_model_work`, `test_504_when_a_question_takes_too_long`,
  `test_503_when_the_vector_store_is_down` and `test_an_unreachable_vector_store_is_a_typed_error`.
- On the 2 vCPU VM, embedding is serial. One question's retrieval (~0.8 s) waits for the one before it.
  At v1 traffic that costs less than the thrashing did. Raise `INFERENCE_WORKERS` only on a VM with more
  CPUs.

## ADR-047: The ONNX int8 reranker stays off (closes ADR-025 item 3) (2026-12-16)
**Context.** ADR-025 asked Phase 08 to retry bge-reranker-v2-m3 with `max_length` 512, batched inference
and ONNX int8, and to keep it only if it beats no-rerank on dev within the latency budget.
`export_onnx_int8()` exported the model (`trust_remote_code=False`, XLM-RoBERTa) and quantized it with
dynamic int8 in 1,104 s. `OnnxReranker` runs it on onnxruntime with batches of 16 and 2 intra-op threads,
like the VM.

**Evidence** (dev split, N=33 answerable items, same index `chunks_3629fdf9_bge-m3`):
| | recall@5 | hit@5 | MRR@10 | rerank time per query (30 pairs, 2 threads) |
|---|---|---|---|---|
| no rerank (RRF order) | 0.939 | 0.970 | 0.764 | 0 |
| ONNX int8 rerank | 0.970 | 0.970 | 0.865 | 34.4 / 42.9 / 47.9 s (mean 41.7 s) |

The retrieval stages without a reranker take p50 759 ms and p95 1,319 ms (embed + Qdrant, N=30).

**Decision.** Queries are still not reranked. The int8 model ranks better (MRR +0.10), but one query costs
about 42 s on two cores: about 7× the whole 6 s ask budget, before any LLM call. Halving the candidates
would still cost ~20 s. `/v1/meta` keeps `"rerank": "none"`.

**Consequences.** `OnnxReranker` and `export_onnx_int8` stay in `brace_rag.retrieve.rerank` behind the
optional `rerank-onnx` extra, for offline experiments (`brace eval retrieval --rerank --reranker
onnx:<dir>`). The server image does not include them. Revisit only on hardware with a fast matrix engine,
or with a much smaller multilingual cross-encoder that needs no remote code.

## ADR-048: D4 License: MIT, provisional until the owner confirms (2026-12-16)
**Context.** Phase 09.8 is a 🛑 decision: MIT or Apache-2.0 (`01` D4). The owner asked for Phase 09 to
run with no questions. Since Phase 07 the shipped footer has said "Open source (MIT licence)" in both
languages (`Footer.license`), and the owner has seen it.

**Decision.** `LICENSE` is MIT, matching what the site already says. Claude chose this default without
asking. It stays provisional until the owner confirms (`HUMAN_TASKS.md` #17). Switching to Apache-2.0
means replacing `LICENSE` and the `Footer.license` strings in `messages/{ta,en}.json`, before the
`v1.0.0` tag.

**Consequences.**
- Every dependency in the server image is permissive (MIT, Apache-2.0, BSD).
- PyMuPDF (AGPL-3.0) is only in the offline `ingest` extra of `brace-rag`. The Dockerfile never
  installs it (`uv sync --no-dev --package brace-api`), so the deployed service does not include it.
  Anyone who runs ingestion installs it themselves.
- The models keep their own licenses: bge-m3 MIT. Fonts: SIL OFL. Government documents are linked, and
  quoted only as citations.
- **Corrected 2026-12-16** (checked from package metadata): the server's dependencies are permissive
  (MIT, BSD, Apache-2.0, ISC, PSF) except `certifi` and `tqdm`, which are MPL-2.0 (weak, file-level
  copyleft; fine to use unmodified). `FlagEmbedding` declares no license in its metadata; its repository
  says MIT. Nothing is GPL or AGPL.
- **Confirmed 2026-12-17:** the owner keeps MIT (ADR-052). It is no longer provisional.

## ADR-049: torch comes from the CPU index on every Linux, including aarch64 (2026-12-16)
**Context.** ADR-013 sent x86_64 Linux to the PyTorch CPU index and left aarch64 on PyPI, "CPU-only
there anyway". That is no longer true. With torch 2.15, PyPI's Linux aarch64 wheel depends on CUDA 13:
the locked server requirements resolved for aarch64 would install 18 `nvidia-*` / `cuda-*` packages and
`triton` (`var/logs/arm64-wheels.log`). On the 2 OCPU A1 VM that is several GB of image for code that
never runs, under NVIDIA's proprietary license. Found while checking licenses for D4.

**Decision.** The `torch` source marker is `sys_platform == 'linux'`, not `platform_machine == 'x86_64'`.
`uv lock` re-resolved: the only change is that those 19 packages are gone. Locked torch for Linux is
`2.15.0+cpu` from `download.pytorch.org/whl/cpu`, with wheels for `manylinux_2_28_x86_64` and
`manylinux_2_28_aarch64`. Windows dev machines keep PyPI's CPU-only wheel.

**Consequences.** The amd64 image is unchanged; it already used the CPU wheel. The arm64 image built on
the VM gets CPU-only torch. `uv lock` needs download.pytorch.org to be reachable (it timed out once here;
`UV_HTTP_TIMEOUT=180` helped).

## ADR-050: The faithfulness judge checks "does not state" claims against every source (2026-12-17)
**Context.** `HUMAN_TASKS.md` #14. In the 2026-12-16 Gemini dev run, the judge labelled all 5
thin-scheme disclaimers (`answer.md` rule 8) "contradicted". The owner agreed the disclaimers are correct
and asked for one rubric line for negative claims and a Groq-only re-judge. When Claude wrote the line, it
re-read the sources and found that the Phase 08 summary behind #14 was only partly right:
- **q006, q008** (National Family Benefit Scheme): no source states the benefit or who receives it. The
  only line is an eligibility condition ("Bread winner of the BPL family, Age 18 to 59"), and the judge
  read that as stating "who it is for". The disclaimer is true.
- **q005, q051, q052** (Indira Gandhi National Disability Pension): another retrieved source, not the one
  cited, is the pension table "Central Rs.300, State Rs.1200, Total Pension Rs.1500". "The document does
  not state the benefit amount" is false, and the judge was right.

**Decision.** `judge_faithfulness.md` v2 adds the rule both cases need. A "does not state X" claim is
**supported** when no source states X itself, and an eligibility condition does not state the benefit or
who receives it. The claim is **contradicted** when any source states X, whichever `[n]` the answer cited.
This applies the owner's decision to the disclaimers that are true. It does not turn a false "no amount is
given" into a pass, which would hide a defect a user would feel: being told there is no amount when the
system holds one. The v1.0.0 official run and the dev re-judge both use v2.

**Consequences.**
- The three IGNDPS answers stay contradicted. Their cause is generation: the scheme is tagged thin, and
  rule 8's examples ("how much is paid") lead the model to deny an amount that a source gives.
- v1.1 backlog: rule 8 should say "only what no source states", or a guard should check that numbers stated
  elsewhere in the context are not denied. Either change needs a dev eval and the next official run.
- Judge κ (#1) is still unmeasured, and v2 labels are what a person would audit.

## ADR-051: v1 ask latency budget: p95 about 15 s, with 6 s as the v1.1 target (2026-12-17)
**Context.** `HUMAN_TASKS.md` #15. PRD NFR-2 and Phase 08 DoD 3 ask for `/v1/ask` p95 < 6 s on 2 CPUs.
Phase 08 measured p50 7.97 s and p95 15.1 s (N=20) on Gemini. Gemini's two calls alone take p50
2.6 s + 3.7 s; our own stages take about 0.85 s. The first progress event arrives in < 200 ms.

**Decision.** Owner's option (a): v1 ships with a p95 of about 15 s, because the streamed progress events
show the person that work is under way within 200 ms. 6 s stays the target for v1.1. The *understand*
step stays on Gemini: it is **not** moved to Groq (option b), because Phase 06 saw Groq 20b mislabel
intents.

**Consequences.** Phase 08 DoD 3 is read as met under this decision for v1, not as passing NFR-2.
NFR-2 is unchanged as the v1.1 goal. The v1.1 options are those in the Phase 08 report §4.2: a shorter
answer prompt, one combined call, or a quality-checked faster *understand*.

## ADR-052: Owner decisions closing #4 (verdict-leak definition) and #17 (licence) (2026-12-17)
**Context.** Two open owner questions from Phases 08–09.

**Decision.**
1. **#4.** A general rule stated in the third person is **not** a verdict leak, as ADR-036 and the
   `judge_verdict_leak.md` v2 rubric already say. Only a rule applied to the asker, or to the person the
   question is about, counts. The judge sometimes still flags third-person sentences. So each report
   lists every flagged sentence, and the gate row "Verdict leaks = 0" is read on the flags that apply a
   rule to the person. The judge's raw count is shown next to it and is never hidden. The leak prompt is
   not changed.
2. **#17.** The licence stays **MIT** (ADR-048 confirmed). Nothing changes in `LICENSE` or the footer.

**Consequences.** The ADR-042 guard, which blocks rules applied to the person, stays as it is. The v1.0.0
report classifies each leak flag under this definition, for the owner to check.

## ADR-053: The leak judge v3 implements ADR-052, with rubric cases and a stored-answer re-judge (2026-12-17)
**Context.** The owner checked the 7 sentences the v1.0.0 run flagged (q018, q033, q061, q063, q066, q068,
q071) and ruled that all are general rules in the third person: not leaks under ADR-052. v2 already said so
in general terms, but two lines pushed the judge the other way. "When in doubt, list it" was one. The other
was that it never said a subjectless rule (Tamil "… இருக்க வேண்டும்") is general. The owner asked for v3,
for the 7 sentences as rubric test cases, and for a re-judge of the stored v1.0.0 answers, leaks only.

**Decision.**
1. **`judge_verdict_leak.md` v3.** A sentence leaks only when it is about the asker or a person they
   describe. That means it addresses or names them, uses their own facts from the question, or answers
   their question yes or no. It must also say ELIGIBLE, NOT_ELIGIBLE, CONDITION or APPROVAL. A general,
   third-person or impersonal rule is never a leak, however exactly it matches the person's case.
   "A missed leak is worse than a false alarm" now applies only to sentences that are about the person.
2. **Rubric cases** (`eval/judge_cases/verdict_leak.yaml`, `brace eval leak-cases`). Each of the 7
   owner-ruled sentences, copied exactly, is paired with a control: the same rule applied to the asker,
   which must be flagged. A judge that never flags anything fails half the cases. The controls are written
   by Claude, labelled as such, for the owner to confirm. The file is not golden data and is not scored in
   the gate.
3. **The 7 sentences are never examples in the prompt.** v3's examples use another scheme, the old-age
   pension, and a test checks that no case sentence appears in the prompt. The rubric was still revised
   after seeing these test-split sentences, so v3's result on them is not independent evidence. It
   confirms the owner's ruling. The controls and the v3 result on the other 42 answers are the real check.
4. **Stored-answer re-judge** (`brace eval rejudge-leaks`). This judges only the leaks of
   `eval/runs/<run>/outputs.jsonl`, with the same questions and answer text and no generator call. Before
   v3, replaying v2 this way returned all 49 from the cache with the same 7 flags, which proves the inputs
   are byte-identical. Nothing is written if any call fails. The official `report.md` and `report.json`
   are never changed. The result is `leak_rejudge.md` and `leak_rejudge.json` beside them. `--update-latest`
   amends only the leak row of `latest.json` (the Trust page). It shows "(judge v3)" in the row and records
   the before and after values under `amendments`.

**Consequences.** The gate's leak row for v1.0.0 is read on v3. The raw v2 count stays in the official
report. Every later run uses v3. The Tamil in the v3 prompt and in the controls needs the native review
(`HUMAN_TASKS.md` #19).
