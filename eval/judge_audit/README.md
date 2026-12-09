# Judge audit (docs/06-EVALUATION.md §5.2)

The faithfulness judge is an LLM, so a human checks a sample of its labels.

1. Claude runs `uv run brace eval judge-sample --n 30`. It writes `sample-<date>.csv`: claims from the
   newest dev run, stratified by judge label × language, with the answer and every source the answer was
   written from.
2. **You (human only)** copy it to `labels-<date>.csv` (same date) and fill `human_label` in each row with
   `supported`, `unsupported` or `contradicted`. Judge the claim against the `sources` column only, not
   against what you know about the scheme. Do not look at `judge_label` first if you can avoid it. Claude
   never writes or edits a `labels-*.csv` file.
3. `uv run brace eval judge-agreement eval/judge_audit/labels-<date>.csv` writes `agreement-<date>.md`:
   raw agreement and Cohen's κ (supported vs not). κ ≥ 0.60 accepts the judge. Below that, the judge
   model or prompt changes and the audit is repeated (both results are reported).

`brace eval full` picks up the newest labels file for the "Judge κ vs human" ship-gate row.
