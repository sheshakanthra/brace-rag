---
paths:
  - "eval/**"
  - "packages/evals/**"
---

# Golden set and evaluation integrity

Spec: `docs/06-EVALUATION.md`. The golden set must be **hand-written by humans**. That is a project
requirement and the reason the metrics mean anything.

- **Never write, rewrite, translate, paraphrase or "fix" questions** in `eval/golden/golden.yaml`. A hook
  blocks edits to that file. If you find a schema problem, report it with the item id and the exact fix, and
  let the human apply it.
- **You may build tooling:** the validator, the stats/coverage matrix, split generation, evidence
  *suggestions* written to `eval/golden/suggestions/<id>.yaml` (human accepts with
  `uv run nalam golden accept <id>`, a command you must not run), metrics, reports.
- **Never set `verified: true`** on any golden item or judge-audit label.
- **The test split is sacred.** Tune thresholds, k, prompts and models on the **dev** split only (split
  membership is computed from `eval/golden/split_config.yaml`, which is frozen after Phase 03). Run on `test`
  only for the official numbers in a phase report, and say so. Never pick a configuration because it scored
  better on test.
- **Metrics only count verified items.** Exclude `example: true` items and report how many were excluded.
- **Report honestly:** overall numbers plus breakdowns by language (ta / en / mixed), category and
  cross-lingual subset, with N for every cell. Never drop failing items. Show the 10 worst cases with traces.
- **Make it reproducible:** each report stores the git short SHA (read-only `git rev-parse --short HEAD`, or
  "uncommitted"), corpus hash, rules version, model ids, thresholds version and the LLM cache hit rate.
- LLM calls in evals go through the cache (`eval/cache/`, gitignored) so re-runs do not burn free-tier quota.
