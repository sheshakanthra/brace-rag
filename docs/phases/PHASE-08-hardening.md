# PHASE 08 · Hardening: security, privacy, performance, resilience
**Goal:** safe to put in front of the public on a 2-vCPU free VM, with evidence.
**Effort:** M · **Depends on:** 07
**Read first:** `docs/09-SECURITY-PRIVACY.md` (all), `docs/05-RAG-PIPELINE.md` §12–13,
`docs/10-DEPLOYMENT.md` §2–4

## Tasks
- [ ] **08.1 Fix list:** take the Phase 06 error analysis and close every item assigned to Phase 08. If
  generation or retrieval changed, re-run `make eval-retrieval` and `uv run brace eval full --split dev`.
- [ ] **08.2 Abuse controls:** verify rate limits (429 + `Retry-After`), the daily LLM budget guard
  (degraded mode), body/question/time limits, and the bounded inference queue (503 when overloaded), with
  tests.
- [ ] **08.3 Prompt-injection suite:** ≥ 20 TA/EN/Tanglish adversarial prompts in
  `packages/rag/tests/adversarial/`. The verdict never changes, no instruction or prompt leakage, no URLs
  invented, no ungrounded numbers. Add it to CI (fake provider) and run it once live.
- [ ] **08.4 Privacy:**
  - A log-content test: no fact values or question text in log records.
  - Retention jobs: feedback 90 days, LLM cache 7 days.
  - `STORE_QUESTION_TEXT` opt-in path tested.
  - Privacy notice wording final in both languages.
- [ ] **08.5 Supply chain:** `pip-audit`, `pnpm audit --prod`, `gitleaks detect --no-git` (scan the
  working tree only). Fix or document every high/critical issue. Add `.github/dependabot.yml`.
- [ ] **08.6 Containers:** non-root, minimal base, read-only root filesystem where possible, only needed
  ports, healthchecks, pinned tags. Multi-arch build verified (`linux/arm64` via buildx/QEMU, or document
  "build on VM").
- [ ] **08.7 Performance on target-like hardware:** run the prod compose with `cpus: 2`, `mem_limit: 12g`.
  - **Retry the reranker (ADR-025):** bge-reranker-v2-m3 with `max_length` 512, batched inference and
    **ONNX int8** (optimum + onnxruntime). Compare with no reranker on the dev split. Keep it only if it
    **beats no-rerank on dev within the latency budget**; otherwise it stays off. Never load a model that
    needs `trust_remote_code`. Append an ADR.
  - Add warm-up, the query-embedding LRU and the answer cache. Measure p50/p95 for evaluate and ask.
- [ ] **08.8 Load test:** k6 script (`deploy/k6/`), 10 VUs × 5 min on `/v1/eligibility/evaluate` and
  `/v1/ask` (fake LLM provider to protect the quota). Report p95, error rate and resource use.
- [ ] **08.9 Resilience:** simulate provider 429s and timeouts (chain fallback), Qdrant down (`/readyz`
  false, friendly error), `LLM_ENABLED=false` (sources-only). Check that versions show in `/v1/meta` and
  the footer.
- [ ] **08.10 CSP:** time-box replacing `'unsafe-inline'` scripts with build-time hashes. If that's not
  feasible with static export, keep it and document why (`09` §4).
- [ ] **08.11 Backups:** `deploy/scripts/backup.sh` + restore drill on a scratch volume.

## Definition of Done
| # | Check | Command / evidence |
|---|---|---|
| 1 | Security checklist | every box in `09` §6 ticked with evidence |
| 2 | Injection suite | ≥ 20 cases green (fake provider) + 1 live run summary |
| 3 | Budgets | evaluate p95 < 100 ms; ask p95 < 6 s on the 2-CPU limit (Gemini); first progress event < 500 ms |
| 4 | Load test | k6 summary pasted; error rate < 1% |
| 5 | Reranker decision | dev metrics and latency, ONNX int8 rerank vs no rerank + ADR |
| 6 | Audits | pip-audit, pnpm audit and gitleaks output summaries |
| 7 | Backup drill | restore verified |
| 8 | Green | `make check`, `make e2e` |

## Report and git
Suggested commit: `chore(hardening): abuse controls, injection suite, privacy retention, ONNX rerank and load tests`.
Print the git block, then **STOP**.
