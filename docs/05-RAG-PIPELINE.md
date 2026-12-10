# 05 · RAG Pipeline (`packages/rag`)

## 1. Overview
**Offline:** manifest → fetch → extract (+ Tamil repair / OCR) → normalize → structure → chunk → embed →
index artifact → Qdrant.
**Online:** question → PII scrub → query understanding → (engine ‖ retrieval) → abstention gate → generate
→ guards → response.
Every stage is a pure-ish function with typed inputs and outputs, a unit test, and a CLI entry point for
debugging.

## 2. Corpus and manifest: `data/manifest.yaml`
```yaml
version: 1
documents:
  - doc_id: example-go-2025            # kebab-case, stable forever
    scheme_ids: [example-elderly-assistance]
    title: {en: "G.O. … (example)", ta: "அரசாணை … (உதாரணம்)"}
    lang: ta                             # ta | en | bi
    doc_type: go                         # guidelines | go | policy_note | faq | form | notification | brochure
    source_url: https://example.gov.in/file.pdf
    landing_url: https://example.gov.in/page
    publisher: "Department of …"
    published_on: 2025-03-14             # from the document itself; null if unknown
    retrieved_on: 2026-12-03
    sha256: null                         # filled by `brace corpus fetch`
    pages: null
    status: active                       # active | superseded
    supersedes: []
```
Good bilingual sources: department **Policy Notes** (usually published in both Tamil and English), scheme
guidelines, G.O.s (அரசாணை), and the official PDFs linked from scheme portals' "sources/references"
sections. Only official government sources go in the corpus.

## 3. Extraction and Tamil text repair (`ingest/extract.py`, `ingest/tamil.py`, `ingest/ocr.py`)
**Primary:** PyMuPDF (`ingest` extra only). Use `page.get_text("dict", sort=True)` for blocks, spans,
font size and flags, and `page.find_tables()` for tables. Remove repeated header and footer lines (lines
on more than 60% of pages).

**Per-page detectors**
| Detector | Signal | Default threshold | Action |
|---|---|---|---|
| `tamil_ratio` | Tamil letters (U+0B80–U+0BFF) / all letters on a page expected to be Tamil | < 0.30 | suspect legacy encoding |
| `invalid_seq_rate` | dependent vowel signs (U+0BBE–U+0BCD) with no preceding consonant, per 100 Tamil chars | > 0.5 | reorder repair → recheck → else OCR |
| `legacy_font` | font names from known legacy families (e.g. Bamini, TSCu_*, Vanavil) in `page.get_fonts()` | any match | try `open-tamil` converters, keep the best by validity |
| `empty_text` | < 50 chars on a page that has images | — | OCR |
| `garbage` | share of U+FFFD / control chars | > 1% | OCR |

**Repair chain, in order, re-checking after each step:**
1. **Pre-base vowel reorder.** Some PDFs store `ெ ே ை` (U+0BC6–U+0BC8) *before* the consonant (visual
   order). Swap only where the sign is **not** preceded by a consonant:
   `(?<![க-ஹ])([ெ-ை])([க-ஹ])` → `\2\1`, then NFC (this recomposes ொ / ோ).
   Valid text never matches this pattern, so the step is a no-op on healthy pages.
2. **Legacy encoding conversion** (`open-tamil`): try the candidate encodings and score each output by
   *validity* (share of well-formed Tamil syllables). Accept if validity ≥ 0.95.
3. **OCR fallback:** render at 300 DPI (`page.get_pixmap(dpi=300)`, grayscale), Tesseract `-l tam+eng`
   (default page segmentation). Record mean confidence from `image_to_data`. If confidence < 70, flag the
   page for human review.

Each page records `extraction_method ∈ {text, text+reorder, legacy_converted, ocr}`, `quality` (0–1) and
`tamil_ratio`. Outputs: `data/processed/<doc_id>.pages.jsonl`.

## 4. Normalization (`ingest/normalize.py`)
- Unicode **NFC**. Remove stray ZWJ/ZWNJ (U+200D/U+200C) outside valid conjunct contexts. Collapse
  whitespace and fix hyphenation across line breaks (English only).
- Tamil digits ௦–௯ (U+0BE6–U+0BEF) → 0–9 in `numbers[]` (display text keeps the original).
- Currency: `Rs.`, `Rs`, `INR`, `ரூ.`, `ரூபாய்` → `₹` in the numbers index.
- **Number extraction** for the grounding guard: Indian grouping (`1,20,000`), decimals, `%`, ranges,
  and number words: lakh / லட்சம் (×10⁵), crore / கோடி (×10⁷), thousand / ஆயிரம் (×10³), including
  forms like `1.2 lakh` and `1.2 லட்சம்`. Store canonical values in `chunk.numbers[]`.

## 5. Structure and chunking (`ingest/structure.py`, `ingest/chunk.py`)
**Headings:** font size ≥ body + 1.5pt or bold + short line → heading. Build `heading_path[]`.
**Section classifier:** a deterministic bilingual lexicon on the heading plus the first 200 chars. Keep the
lexicon in `config/sections.yaml`, check accuracy against a 50-chunk labeled sample, and report it.
| Section | English cues | Tamil cues |
|---|---|---|
| eligibility | eligibility, eligible, who can apply, criteria | தகுதி, தகுதிகள், தகுதி வரம்பு, யார் விண்ணப்பிக்கலாம் |
| benefits | benefit, assistance, amount, financial aid | பயன்கள், நன்மைகள், உதவித்தொகை, நிதியுதவி |
| documents | documents required, enclosures | தேவையான ஆவணங்கள், ஆவணங்கள், இணைப்புகள் |
| process | how to apply, procedure, application | விண்ணப்பிக்கும் முறை, விண்ணப்பம், நடைமுறை |
| contact | contact, helpline, office | தொடர்புக்கு, உதவி எண், அலுவலகம் |

**Chunker:**
- Token counts come from the bge-m3 tokenizer. Target 350–500 tokens, hard max 700, 60-token overlap
  inside a section.
- Never split a list item or table row. A table larger than the max is split by rows, repeating the
  header row.
- **Row tables** (ADR-036, `ingest/rowtables.py`, `config/ingest.yaml` `chunk.row_tables`): on the
  configured pages, every table row is a chunk of its own with the header repeated. A table broken by a
  page end is stitched back together, and a table extracted as plain text is split at its serial numbers.
  Used for scheme tables (one scheme per row), where a multi-row chunk dilutes every row.
- `embed_text` = contextual header + text. The header looks like
  `[திட்டம்/Scheme: {ta} / {en} | Section: {section} | {doc title} | p.{page}]`. `text` (display) has no
  header.
- `chunk_id = sha1(doc_id | page_start | normalized_text)[:16]`, so ids are deterministic.
- Output: `data/processed/chunks.jsonl`, plus `docs/reports/INGESTION_SAMPLES.md` with 5 random chunks per
  document for a human to eyeball.

## 6. Indexing (`index/embed.py`, `index/qdrant_store.py`, `index/artifact.py`)
- **Model:** `BGEM3FlagModel("BAAI/bge-m3", use_fp16=<gpu>)`, `encode(..., return_dense=True,
  return_sparse=True)`. Convert `lexical_weights` keys to `int` indices for the sparse vectors.
- **Collection:** `chunks_<corpus_version>_<model>` with alias **`chunks`**.
  - Named vectors: `dense` (1024, Cosine) and sparse `sparse`.
  - Payload indexes: `scheme_ids`, `section`, `lang`, `doc_id`, `doc_status`.
- **Artifact:** `brace index export` writes `data/index/{chunks.parquet,meta.json}` (payload + float16
  dense + sparse indices and values). `brace index load` rebuilds the collection from it.
  **Production never runs ingestion.**
- **Dual mode:** `QDRANT_URL` set → server; otherwise `QDRANT_PATH` → embedded local mode (tests/CI).
  Same code path.
- **Reindex is blue/green:** build the new collection, run smoke queries, swap the alias, keep the old
  collection for one release.

## 7. Query understanding and retrieval (`answer/understand.py`, `answer/resolve.py`, `retrieve/`)
**Query understanding** (fast LLM, JSON, PII-scrubbed input). Output schema:
```json
{"lang": "ta|en|mixed", "script": "tamil|latin|mixed",
 "intent": "scheme_info|eligibility|documents|application_process|benefit_amount|comparison|out_of_scope|decision_request|greeting",
 "scheme_mentions": ["…"], "proposed_facts": {"age_years": 62},
 "query_en": "…", "query_ta": "…", "needs_eligibility": true, "confidence": 0.0}
```
**Heuristic fallback** (LLM down): script detection from Unicode ranges, intent from a bilingual keyword
lexicon, variants = original only, no facts.
Romanized Tamil (Tanglish) is normalized by query understanding into `query_ta` (Tamil script) and
`query_en`.

**Fact grounding (auto-accept rule, deterministic):** `proposed_facts` reach the engine automatically only
when they are grounded in the user's own words:
- numeric values must appear verbatim in the question after number normalization ("62", "40,000",
  "40 ஆயிரம்");
- enum and boolean values must match the bilingual lexicon in `config/fact_lexicon.yaml` (e.g. widow /
  விதவை / கைம்பெண் / kaimpen → `marital_status: widowed`).

Anything else becomes a suggestion chip the user must tap to confirm. Every response lists `facts_used`,
and the UI shows them with an edit control.

**Scheme resolver:** an alias index over names and aliases (TA, EN, Tanglish spellings) with rapidfuzz.
It returns `scheme_ids` and a confidence.

**Hybrid multi-variant retrieval:** one Qdrant call fuses every variant × {dense, sparse} with RRF:
```python
from qdrant_client import models as qm
prefetch = []
for text in variants:                                  # original, query_en, query_ta (deduplicated)
    dense, sparse = embedder.encode_query(text)        # LRU-cached
    prefetch += [
        qm.Prefetch(query=dense, using="dense", limit=cfg.prefetch_dense, filter=flt),
        qm.Prefetch(query=qm.SparseVector(indices=sparse.indices, values=sparse.values),
                    using="sparse", limit=cfg.prefetch_sparse, filter=flt),
    ]
points = client.query_points("chunks", prefetch=prefetch,
                             query=qm.FusionQuery(fusion=qm.Fusion.RRF),
                             limit=cfg.fused_k, with_payload=True).points
```
- **Filter `flt`:** `doc_status = active` always. Add `scheme_ids ∈ resolved` when resolver confidence
  ≥ 0.9 and 1–2 schemes were resolved. If that returns fewer than 3 points, retry without the scheme
  filter.
- **Rerank: none at query time (ADR-025).** The fused order is the final order. `--rerank` on `brace search`
  and `brace eval` runs bge-reranker-v2-m3 (and the section boost) for offline experiments. Phase 08 retries
  it. Models that need `trust_remote_code` are never loaded.
- **Diversity:** at most 3 chunks per document in the final `k` (default 6).
- **Confidence:** `conf` is the best dense cosine among the results (calibrated in Phase 06), compared
  against `τ_retrieval` (§8 A4).

## 8. Abstention policy (reason codes)
| Code | Trigger (deterministic) | Stage | `mode` | User gets |
|---|---|---|---|---|
| **A1 `MISSING_FACTS`** | Target scheme(s) UNKNOWN with `missing_facts` and the question is about eligibility | pre-gen | `clarify` | ≤ 3 next-best questions + why they matter |
| **A2 `RULE_UNCLEAR`** | Verdict UNKNOWN because an `unclear` node is decisive | engine | `abstain` (for that verdict) | the ambiguous cited text + where to ask (office/helpline **from corpus**) |
| **A3 `RULE_UNVERIFIED`** | Rule not human-verified | engine | `abstain` (for that verdict) | "rules for this scheme are still being checked" + sources |
| **A4 `LOW_RETRIEVAL_CONFIDENCE`** | `conf < τ_retrieval`, a named scheme has no chunk in the top-k, or the model sets `insufficient_context` | pre- or post-gen | `abstain` | "not in the official documents I have" + list of covered schemes |
| **A5 `UNGROUNDED_ANSWER`** | Guards fail after 1 regeneration | post-gen | `abstain` | sources-only view (top sources with titles/pages) |
| **A6 `OUT_OF_SCOPE`** | intent `out_of_scope` with confidence ≥ 0.7 | pre-gen | `abstain` | scope message + examples of what it can do |
| **A7 `CONFLICTING_SOURCES`** | Same field, different values, same or unknown dates (§11) | pre-gen | `abstain` (for that field) | both sources shown side by side |
| **A8 `DECISION_REQUEST`** | intent `decision_request` (approval odds, guarantees, application status, legal advice) | pre-gen | `abstain` | the department decides + official channel |
| D1 `SERVICE_DEGRADED` | LLM chain unavailable or budget exhausted | any | `abstain` | sources-only view; the wizard still works |

Abstention messages are **bilingual templates** (`apps/api/.../templates/abstain.{en,ta}.yaml`), not LLM
text. Examples:
- ta (A4): "மன்னிக்கவும், இதற்கான தகவல் என்னிடம் உள்ள அதிகாரப்பூர்வ ஆவணங்களில் இல்லை."
- ta (A1): "உங்கள் தகுதியைச் சரிபார்க்க இன்னும் சில விவரங்கள் தேவை:"

A response can mix modes per scheme: `mode` is the overall mode, and `eligibility[]` carries per-scheme
verdicts and reasons.

## 9. Generation (`answer/generate.py`, `prompts/answer.md`)
**Input to the LLM:** target language; the question; numbered sources `[1]…[k]` (doc title, date, page,
section, text); and `[E]`, a compact JSON of engine results (scheme, verdict, reason_code, missing facts,
failed conditions). **No raw user facts** beyond what the engine summary needs.
**Output JSON:**
```json
{"answer_md": "… [1] … [3]", "citations": [1, 3], "verdict_mentions": [], "insufficient_context": false}
```
**Prompt rules:**
- Use only the sources. Cite `[n]` after every sentence.
- Never state a verdict; the UI shows the engine's (ADR-029). Explain what the sources require.
- If the sources are insufficient, set `insufficient_context: true` instead of answering.
- Write in plain language (≈ grade 6), short sentences, bullets for documents and steps.
- Amounts in ₹ with Indian grouping; keep official scheme names as written in the source.
- In Tamil, use simple standard written Tamil, not word-for-word translations of English legalese.
- Never promise approval and never mention agents or fees not in the sources.
- No URLs except the source links provided.

**Language policy:** answer in the UI language, or in the detected language if none is set. Romanized
Tamil input gets a Tamil-script answer by default.

## 10. Guards (`answer/guards.py`): all deterministic code
All five work sentence by sentence (ADR-029).
1. **Citations:** every sentence and bullet has ≥ 1 `[n]` and all `n ∈ 1..k`. The response's citation list
   comes from these markers.
2. **Numeric grounding:** every number (₹, ages, %, dates, years, phone numbers, number words) must be in a
   source that the same sentence cites. A plain number from the question may be repeated, but not as money
   or a percentage and not in an eligibility answer.
3. **Verdict lock:** any `verdict_mentions` must equal the engine verdicts. The text is also scanned with the
   bilingual patterns in `config/guard_lexicon.yaml`. A sentence that tells the reader whether they qualify
   fails unless it matches the engine. In an eligibility answer a bare "yes" or "ஆம்" counts too.
4. **Language:** for `ta`, Tamil letters ≥ 60% of letters (names and numbers excepted). For `en`, Tamil
   ≤ 10%.
5. **Scope/safety:** no URLs outside the source metadata, no instructions involving payments to
   intermediaries, length ≤ `max_answer_chars`.

On failure: **one** regeneration with the guard errors appended. If it fails again → **A5** fallback. All
guard outcomes go into the trace.

## 11. Conflicts and freshness (`answer/conflicts.py`)
- Superseded documents (`status: superseded`) are excluded from retrieval but kept for audit.
- **Field extraction** (regex + lexicon): benefit amount, age limits and income limits near the section cue
  words in TA/EN.
- Different values for the same scheme and field across documents:
  - different `published_on` → prefer the newer one and say "as per <doc> dated <date>";
  - equal or unknown dates → **A7** for that field.
- Every answer shows the source date. The footer shows the corpus last-updated date.

## 12. LLM provider layer (`llm/`)
- `LLMClient.complete_json(task, messages, schema)` where `task ∈ {understand, generate, judge,
  draft_rules}`. Each task has its own chain from env: `QU_CHAIN`, `GEN_CHAIN`, `JUDGE_CHAIN`,
  `DRAFT_CHAIN` (e.g. `gemini:<model>,groq:<model>,ollama:<model>`).
- Providers are OpenAI-compatible endpoints:
  - Gemini `https://generativelanguage.googleapis.com/v1beta/openai/`
  - Groq `https://api.groq.com/openai/v1`
  - Ollama `http://127.0.0.1:11434/v1` (`host.docker.internal` from containers)
  - `fake` (fixtures) for tests
- **Resilience:**
  - Exponential backoff with jitter on 429/5xx/timeouts, max 2 tries per provider, honouring
    `Retry-After`.
  - Circuit breaker: 60 s cool-down after 3 consecutive failures.
  - Daily budget counters per provider in SQLite (reset at the provider's reset time; Gemini resets at
    midnight Pacific). When a budget is exhausted, skip that provider.
- **JSON:** use the provider's JSON mode where supported → Pydantic validation → one repair attempt →
  error.
- **Cache:** SQLite `llm_cache`, key = sha256(provider | model | prompt_name@version | messages | schema |
  params). No TTL for eval; prod keys include corpus/rules versions. The API does not cache `understand`
  replies, so paraphrased questions stay off disk.
- **PII scrub before every call:**
  - Aadhaar-like 12 digits (4-4-4 groups allowed) and Indian mobile numbers (optional +91/0, 10 digits
    starting 6–9).
  - Email, PAN (`[A-Z]{5}[0-9]{4}[A-Z]`), and 9–18 digit runs not preceded by ₹ or Rs.
  - Replace each with typed placeholders, and unit-test on Tamil and English text.
- **Logs** record provider, model, task, prompt version, latency, token counts and cache hits. Never
  content.

## 13. Performance
- Warm up models at startup; `/readyz` is true only after warm-up and the index has loaded.
- Query-embedding LRU (2,048 entries). Answer cache keyed as in `02-ARCHITECTURE.md` §8.
- Run eligibility evaluation and retrieval concurrently (`asyncio.gather`). Inference runs in a bounded
  thread pool.
- Phase 08: reranker → ONNX int8 (optimum + onnxruntime) if p95 is over budget; cap `fused_k` at 20 when
  CPU-bound.

## 14. `config/thresholds.yaml` (versioned; calibrated values replace the defaults in Phase 06)
```yaml
version: 1
retrieval: {prefetch_dense: 40, prefetch_sparse: 40, fused_k: 30, final_k: 6, max_chunks_per_doc: 3,
            section_boost: 0.05, scheme_filter_min_confidence: 0.9}
abstention: {tau_retrieval: 0.30, out_of_scope_min_confidence: 0.7}
generation: {temperature: 0.1, max_regenerations: 1, max_answer_chars: {ta: 1200, en: 900}}
limits: {question_max_chars: 1000, max_next_questions: 3}
```
