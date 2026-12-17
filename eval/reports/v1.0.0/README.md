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

Files: `report.md` (gate and every metric), `report.json` (machine-readable, exported to the site),
`answers.md` (every answer), `worst_cases.md` (error analysis).
