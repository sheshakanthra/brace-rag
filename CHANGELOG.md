# Changelog

All notable changes to BRACE. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/). Before v1.0.0, the project was built in
numbered phases, each tagged `phase-NN`. Design decisions are numbered ADRs in
[`docs/DECISIONS.md`](docs/DECISIONS.md), and each phase has a report in `docs/reports/`.

## [1.0.1] – planned
- **Fix:** answers that say a document "does not state" an amount a retrieved source gives. This is 4 of
  v1.0.0's 5 contradicted claims; the contradiction rate is 0.055 against the 0.02 target (ADR-050).
- **Fix:** "my family" questions are understood as eligibility questions and ask for the facts (q077,
  v1.0.0's one harmful answer).

## [1.0.0] – unreleased
Not tagged yet. The final test-split evaluation is done (`eval/reports/v1.0.0/`, 2026-12-17). The tag
waits only for the owner's commit. The first live deploy is the owner's (`docs/RUNBOOK.md`). The full list
is in `docs/reports/PHASE-09-REPORT.md`.

### Release evaluation and owner decisions (2026-12-17)
- **Final evaluation:** the official test-split run is in `eval/reports/v1.0.0/` and on the Trust page.
  Every required gate row passes except judge κ, which is not measured yet. The recommended
  contradiction-rate row misses (0.055 vs 0.02).
- **Verdict-leak judge v3** (ADR-053, 2026-12-18) implements ADR-052: only a verdict applied to the asker
  or to a person they describe is a leak. It passes 14 of 14 rubric cases (`eval/judge_cases/`,
  `brace eval leak-cases`). Re-judging only the leaks of the stored v1.0.0 answers
  (`brace eval rejudge-leaks`) moved the row from 7 of 49 (v2) to 0 of 49. The Trust page shows the
  v3 row, and the official report keeps v2.
- **Changed:** the faithfulness judge prompt v2 checks "the document does not state …" claims against
  every source (ADR-050).
- **Decided:**
  - v1 accepts an ask p95 of about 15 s, with 6 s as the v1.1 target (ADR-051).
  - A general rule stated in the third person is not a verdict leak (ADR-052).
  - The licence stays MIT (ADR-048, ADR-052).

### Phase 09: Ship
- **Deploy:**
  - `make deploy` copies the tree over SSH with rsync, or tar when rsync is missing; never git. It builds
    on the VM, always recreates the API, and keeps the previous image as `brace-api:prev`.
  - Also added: `make rollback`, `make smoke`, and `make demo` / `make demo-down` (Cloudflare quick
    tunnel, streaming off).
- **Index sync:** at start-up the API loads `data/index` into Qdrant when the `chunks` alias points
  elsewhere, then swaps the alias. A first deploy or a new index needs no manual step.
- **Operations:**
  - `deploy/.env.example` documents every server key.
  - `deploy/scripts/duckdns.sh` keeps the DuckDNS name pointed at the VM.
  - An uptime workflow pings `/api/readyz` every 30 minutes.
- **Docs:** `docs/RUNBOOK.md` covers the Oracle A1 VM, ports in the VCN and the host, Docker, DuckDNS,
  deploys, rollback, backups, incident switches and key rotation. Also added `CONTRIBUTING.md`,
  `SECURITY.md`, this changelog, `docs/DEMO_SCRIPT.md` and the MIT `LICENSE` (ADR-048).
- **Fixed:** Linux torch now comes from the PyTorch CPU index on aarch64 too (ADR-049). PyPI's
  aarch64 wheel had pulled 18 CUDA packages and triton into the arm64 image.
- **Changed:** free-tier facts re-checked on 2026-12-16 (`docs/03-TECH-STACK.md` §2).

### Phase 08: Hardening
- **Production stack:**
  - Caddy, API and Qdrant, each read-only and non-root, with pinned images and capabilities dropped.
  - The API is limited to 2 CPU and 12 GB.
  - Caddy sets strict security headers and writes no access logs.
- **Abuse limits:**
  - Per-IP rate limits (429 with `Retry-After`).
  - Daily LLM budgets per provider; when they run out, the app degrades to sources-only.
  - An in-flight cap (503), a 30 s ask timeout (504) and a 16 KB body limit.
- **Verdict lock** (ADR-042): an answer that states a verdict not from the engine is replaced.
- **Prompt injection:** a 23-case Tamil/English/Tanglish suite. A live run had 0 invariant failures.
- **Privacy:** retention jobs (feedback after 90 days, optional question text). PII scrubber tests in
  both languages.
- **CSP:** inline scripts are pinned by hash in a per-page meta policy.
- **Performance** (ADR-046): one inference worker for model work, with LLM calls kept off it. In k6,
  0 of 3149 requests failed and evaluate p95 was 34 ms.
- **Search outage:** when Qdrant is down, ask returns 503 `service-unavailable` with `Retry-After`. The
  wizard keeps working.
- **Backup and restore:** `deploy/scripts/backup.sh` and `restore.sh`, with checksums and an integrity
  check. Restore was drilled.
- **Evaluated and kept off:** an ONNX int8 reranker (ADR-047).

### Phase 07: Bilingual frontend (`phase-07`, 2026-12-14)
- Static Next.js export in Tamil and English: home, eligibility wizard, cited Q&A with abstain cards,
  scheme directory with 22 scheme pages per language, printable checklist, source viewer, Trust page and
  privacy page.
- Accessibility checked with axe in Playwright. Lighthouse budgets on a simulated mid-range phone.

### Phase 06: Evaluation (`phase-06`, 2026-12-14)
- Scored evaluation:
  - claim-level faithfulness judge from a different model family;
  - 3-class abstention accuracy, harmful-answer rate and verdict-leak judge;
  - Tamil vs English gap.
- Golden errata are scored separately. Judge-agreement tooling added.
- First official test-split run. Its numbers are on the Trust page and in the README.

### Phase 05: Grounded answers, guards and abstention (`phase-05`, 2026-12-08)
- `/v1/ask` and `/v1/ask/stream`: query understanding, hybrid retrieval, answers with `[n]` citations.
- Guards: numeric grounding, citation coverage, thin-scheme handling and PII scrubbing.
- Abstention with a reason code and a next step.
- LLM chains (Gemini, then Groq, then Ollama) with fast failover and a cache.
- Tanglish hit@5 rose from 0.455 to 0.955 (N = 22).

### Phase 04: Eligibility engine (`phase-04`, 2026-12-07)
- Pure, deterministic, 3-valued engine (ELIGIBLE / NOT_ELIGIBLE / UNKNOWN with a reason code).
- YAML rule DSL with page quotes.
- 22 draft rules with 148 scenario cases.
- Human-only `brace rules review`. Eligibility endpoints.

### Phase 03: Retrieval (`phase-03`, 2026-12-04)
- bge-m3 dense + sparse hybrid search on Qdrant, with RRF fusion and bge-reranker-v2-m3.
- Retrieval confidence score.
- Exportable index artifact with blue/green alias swaps.
- recall@k harness and CI gate.

### Phase 02: Tamil-aware ingestion (`phase-02`, 2026-12-03)
- Extraction with OCR fallback for legacy-font Tamil PDFs, reconciled with the text layer.
- Section-tagged bilingual chunking.

### Phase 01: Corpus and registries (`phase-01`, 2026-12-03)
- Pinned corpus manifest of official TN Policy Notes (Tamil and English) and PM-KISAN guidelines.
- Polite fetcher and corpus audit.
- Scheme registry (22 schemes) and facts registry.
- Golden-set tooling.

### Phase 00: Bootstrap (`phase-00`, 2026-12-03)
- uv workspace (API, engine, rag, evals, CLI), Next.js with next-intl, Docker Compose, CI and
  repository guardrails.
- The project was renamed from Nalam to BRACE (ADR-015).
