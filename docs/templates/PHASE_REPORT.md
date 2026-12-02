# Phase XX Report: <title>

| Field | Value |
|---|---|
| Status | ✅ Complete / ⚠️ Partial (see Blockers) / ❌ Blocked |
| Date | YYYY-MM-DD |
| Commit base | `<git rev-parse --short HEAD>` or "uncommitted" |
| Corpus / rules / thresholds version | `<hash>` / `<version>` / `<version>` |

## 1. Summary
Three lines max: what now exists that didn't before, and how to see it working.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| | | |

## 3. Definition of Done: evidence
Every DoD item from the phase file, each with the **actual command run** and a short **real output** excerpt.
| DoD item | Command | Result |
|---|---|---|
| | | ✅ / ❌ |

## 4. Quality
- Tests: `<passed>/<total>`, coverage `<x%>` (engine `<y%>`)
- Lint / types: ruff ✅, pyright ✅ (`<n>` errors), eslint ✅, tsc ✅
- Metrics (if applicable): table with **N per cell**, compared to the previous report (Δ)

## 5. Decisions & deviations
ADR ids added to `docs/DECISIONS.md`, each with a one-line rationale.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|

## 7. 🧑 Human actions needed
Concrete, numbered, with exact commands or files, e.g. "Verify 6 rules: `uv run nalam rules review <id>`".

## 8. Changes needing human review
- Under `rules/`: …
- Under `eval/golden/` (tooling only; Claude never edits `golden.yaml`): …
- Anything that must NOT be committed: …

## 9. Next phase readiness
- [ ] Inputs the next phase needs are present
- [ ] Blockers for the next phase: …

## 10. Git: run these yourself
```
git status
git add -A
git commit -m "<type>(<scope>): <summary>" -m "<details>" -m "Phase XX report: docs/reports/PHASE-XX-REPORT.md"
git tag -a phase-XX -m "Phase XX complete: <title>"
git push -u origin main --follow-tags
```
