---
paths:
  - "packages/engine/**"
  - "rules/**"
---

# Eligibility engine and rules: hard rules

Spec: `docs/04-ELIGIBILITY-ENGINE.md`. These rules apply whenever you touch the engine or rule files.

- **Pure and deterministic.** No I/O, network, clock, randomness or environment reads inside
  `brace_engine.evaluator`. `as_of` dates are passed in. Same input, same output, byte for byte.
- **Three-valued (Kleene strong) logic** with TRUE, FALSE and UNKNOWN. A missing fact is UNKNOWN, never
  FALSE. An `unclear` node is always UNKNOWN. Never "default" a missing fact.
- **The evaluator never raises on user data.** Bad or missing facts lead to UNKNOWN plus a reason. Only
  schema errors in rule files raise, and only at load time.
- **Every `cond` has a `cite`** (doc_id, page, quote). The rule validator checks that the quote appears on
  that page (fuzzy ≥ 95) and rejects the rule otherwise.
- **Never set `status: verified`, `verified_by` or `verified_on`.** Only the human does this through
  `uv run brace rules review <scheme_id>`. A hook blocks you. Write drafts as `status: draft`.
- **Changing a verified rule:** first make a separate edit `status: verified → draft`, then make the change,
  and list the scheme in the phase report as "needs re-verification".
- **Unverified rules are never used for verdicts.** For a scheme whose rule is not verified, the engine
  returns UNKNOWN with reason `RULE_UNVERIFIED`.
- **Unit discipline:** money is integer rupees, with the period declared (annual or monthly). Ages are whole
  years as of the scheme's `age_as_of`. Never compare monthly with annual figures without converting.
- **Tests are mandatory:** one per operator, Hypothesis properties (Kleene laws, information monotonicity,
  determinism), and scenario files `rules/tests/<scheme_id>.yaml`. Keep coverage on `packages/engine` at
  ≥ 95% (100% for `evaluator.py`).
- **Explanations are templates.** Reasons and readable rule text come from bilingual templates in code,
  never from an LLM.
