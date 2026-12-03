---
paths:
  - "packages/rag/**"
  - "data/**"
  - "config/**"
---

# RAG pipeline rules

Spec: `docs/05-RAG-PIPELINE.md`.

- **Tamil text fidelity comes first.** Never "clean" Tamil by stripping combining marks. Normalize to NFC.
  Run the invalid-sequence detector before and after every repair step. Each page records its
  `extraction_method` (`text` | `text+reorder` | `legacy_converted` | `ocr`) and `quality` score.
- **Chunk IDs are deterministic:** `sha1(doc_id|page_start|normalized_text)[:16]`. Never use random UUIDs
  for chunks.
- **Embedding text ≠ display text.** The contextual header (`[திட்டம்/Scheme | Section | Doc | p.N]`) is
  added only to the text that gets embedded.
- **Prompts are files.** They live in `prompts/*.md`, are versioned (`prompt_version` in front-matter), and
  every LLM call logs its prompt name and version. Changing a prompt means re-running eval.
- **LLM calls go only through `brace_rag.llm`:** provider chain, cache, PII scrub, JSON validation, retries.
  No direct SDK calls elsewhere.
- **No unguarded output.** Every generated answer passes the citation, numeric-grounding, verdict-lock and
  language guards. If a guard fails twice, the user gets the "sources only" fallback. Never return raw
  model text.
- **Thresholds are data.** `config/thresholds.yaml` holds τ_retrieval, k, rerank cutoffs and limits.
  Calibrate them on the dev split only (Phase 06).
- **Don't commit large artifacts:** `data/raw/` and `data/processed/` are gitignored. `data/index/` is
  committed only if it is under 50 MB per file (vectors as float16).
- **Downloader etiquette:** identify the User-Agent, pause ≥ 2 s between requests, retry with backoff.
  Never bypass logins, CAPTCHAs or robots rules. If a document can't be fetched, add it to
  `data/raw/MANUAL_DOWNLOADS.md` for the human.
