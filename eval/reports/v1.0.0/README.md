# v1.0.0 official evaluation

A copy of the official test-split run `2026-12-17-ef56e88-test`, the one run for the v1.0.0 release
(`eval/reports/latest.json` and the site's Trust page show the same run).

- Command: `uv run brace eval full --split test --official --stop-if-dry gemini`, on a fresh Gemini quota
  (2026-12-17, after the Pacific-midnight reset).
- Every answer came from `gemini:gemini-3.5-flash-lite`, and every judging call went to
  `groq:openai/gpt-oss-120b`. No answer fell back to another model.
- Prompts: understand v5, answer v7, judge_faithfulness **v2** (ADR-050), judge_verdict_leak v2.
- 77 items: 73 scored, plus 4 golden errata (q049, q058, q060, q072) scored apart in `report.md`.
- How to read the verdict-leak row (ADR-052) and the contradicted claims: `docs/reports/PHASE-09-REPORT.md` §3c.

Files: `report.md` (gate and every metric), `report.json` (machine-readable), `answers.md` (every
answer), `worst_cases.md` (error analysis). These four are the official record, as the run wrote them.

## Verdict-leak re-judge (2026-12-18, ADR-053)
`leak_rejudge.md` / `.json` hold the leak judgements made again with `judge_verdict_leak` **v3**
(ADR-052's definition) on the same 49 stored answers. Only the leak judgements changed; no answer was
regenerated. Result: **7 of 49 flagged (v2) → 0 of 49 (v3)**, every answer checked.
- Command: `JUDGE_CHAIN=groq:openai/gpt-oss-120b uv run brace eval rejudge-leaks --run
  2026-12-17-ef56e88-test --out eval/reports/v1.0.0`. It ran 06:05–06:11 UTC, after
  `brace eval leak-cases` passed 14 of 14 (`eval/judge_cases/verdict_leak.yaml`).
- 44 of the 49 judgements were new Groq calls. For the other 5 (q018, q033, q063, q066, q068), the whole
  answer is the one sentence the official run flagged, so the input matched a rubric case and came from the
  cache. The `--update-latest` pass then re-read all 49 from the cache, which is why `leak_rejudge.md`
  says "49 cached".
- `eval/reports/latest.json` and the Trust page show the v3 leak row "0 of 49 (judge v3)", and the change
  is listed under `amendments`. `report.json` here keeps the v2 row ("7 of 49").
