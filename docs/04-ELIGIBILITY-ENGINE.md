# 04 · Eligibility Engine (`packages/engine`)

> Eligibility is decided here and nowhere else. Pure Python, no I/O, deterministic, 3-valued.

## 1. Guarantees
1. **Determinism:** the same `(rules, facts, as_of)` gives a byte-identical result (including trace order).
2. **Honest uncertainty:** a missing fact or an ambiguous rule gives **UNKNOWN**, never a guess.
3. **Explainability:** every verdict carries a trace, the decisive conditions, citations and missing facts.
4. **Monotonicity:** adding facts never flips ELIGIBLE ↔ NOT_ELIGIBLE. It can only turn UNKNOWN into a
   verdict.
5. **Gated by humans:** only `status: verified` rules produce ELIGIBLE or NOT_ELIGIBLE.

## 2. Facts registry: `rules/facts.yaml`
Facts are typed questions about the user. They're derived from what the corpus's eligibility sections
actually reference (Phase 01 drafts v0; Phase 04 finalizes).
```yaml
version: 1
facts:
  date_of_birth:
    type: date
    sensitivity: medium
    ask: {en: "What is your date of birth?", ta: "உங்கள் பிறந்த தேதி என்ன?"}
  age_years:
    type: integer
    min: 0
    max: 120
    unit: years
    derive_from: date_of_birth        # computed at the rule's age_as_of when DOB is known
    sensitivity: low
    ask: {en: "How old are you (in years)?", ta: "உங்கள் வயது என்ன (ஆண்டுகளில்)?"}
  gender:
    type: enum
    values: [female, male, transgender]
    labels:
      female: {en: "Female", ta: "பெண்"}
      male: {en: "Male", ta: "ஆண்"}
      transgender: {en: "Transgender", ta: "திருநர்"}
    sensitivity: medium
    ask: {en: "What is your gender?", ta: "உங்கள் பாலினம் என்ன?"}
  annual_family_income_inr:
    type: money_inr
    period: annual                    # UI converts monthly × 12 with explicit confirmation
    min: 0
    sensitivity: high
    ask: {en: "What is your family's total income per year (₹)?", ta: "உங்கள் குடும்பத்தின் ஆண்டு மொத்த வருமானம் எவ்வளவு (₹)?"}
  resident_of_tamil_nadu:
    type: boolean
    sensitivity: low
    ask: {en: "Do you live in Tamil Nadu?", ta: "நீங்கள் தமிழ்நாட்டில் வசிக்கிறீர்களா?"}
  disability_percent:
    type: integer
    min: 0
    max: 100
    sensitivity: high
    ask: {en: "If you have a disability certificate, what percentage does it show?", ta: "உங்களிடம் மாற்றுத்திறனாளி சான்றிதழ் இருந்தால், அதில் குறிப்பிட்டுள்ள சதவீதம் என்ன?"}
```
Typical facts to add (derive them from the corpus, don't guess): `marital_status`, `community` (TN list
vs central list; **never infer one from the other**), `ration_card_type`, `is_income_tax_payer`,
`district`, `occupations` (enum_set), `land_holding_acres`, `student_level`, `is_govt_employee`,
`children_count`, `is_pregnant_or_lactating`. **Every enum's values and labels must be checked against
official sources.** A Tamil speaker reviews all `ta` strings.

**Types:** `boolean`, `integer`, `decimal`, `money_inr` (integer rupees + period), `date`, `enum`,
`enum_set`. API input is validated against the registry (422 on a type or domain error), so the evaluator
only ever sees valid values or *absent* values.
**Sensitivity:** `low | medium | high` drives question ordering (ask low first) and logging (never logged).

## 3. Rule DSL: `rules/schemes/<scheme_id>.yaml`
```yaml
# ILLUSTRATIVE ONLY: invented values, not a real scheme rule.
scheme_id: example-elderly-assistance
version: 3
status: draft                       # draft | verified | retired   (only the human sets verified)
age_as_of: application_date         # or a fixed ISO date when the document says "as on 1st January"
effective_from: 2025-04-01
eligibility:
  all:
    - cond: {fact: resident_of_tamil_nadu, op: is_true}
      cite: {doc_id: example-go-2025, page: 2, quote: "residents of Tamil Nadu"}
    - cond: {fact: age_years, op: gte, value: 60}
      cite: {doc_id: example-go-2025, page: 2, quote: "aged 60 years and above"}
    - any:
        - cond: {fact: annual_family_income_inr, op: lte, value: 100000, period: annual}
          cite: {doc_id: example-go-2025, page: 3, quote: "annual family income does not exceed Rs.1,00,000"}
        - cond: {fact: ration_card_type, op: in, value: [phh_aay]}
          cite: {doc_id: example-go-2025, page: 3, quote: "AAY card holders"}
    - unclear:
        about: {en: "'Destitute' is not defined in the document", ta: "'ஆதரவற்றோர்' என்பதற்கு ஆவணத்தில் வரையறை இல்லை"}
        cite: {doc_id: example-go-2025, page: 3, quote: "destitute persons"}
exclusions:
  any:
    - cond: {fact: is_income_tax_payer, op: is_true}
      cite: {doc_id: example-go-2025, page: 4, quote: "income tax assessees are not eligible"}
display:                            # shown on scheme pages; every item cited; human-verified with the rule
  benefit: {en: "…", ta: "…", cite: {doc_id: example-go-2025, page: 2, quote: "…"}}
  documents: [{en: "…", ta: "…", cite: {…}}]
  how_to_apply: {en: "…", ta: "…", cite: {…}}
verified_by: null
verified_on: null
review_notes: null
```
**Node types:** `all` (list), `any` (list), `not` (node), `cond`, `unclear`.
**Operators**
| op | Fact types | Value | Meaning when the fact is present |
|---|---|---|---|
| `eq`, `ne` | scalar | scalar | equality |
| `in`, `not_in` | enum, integer | list | membership |
| `lt`, `lte`, `gt`, `gte` | integer, decimal, money_inr, date | scalar | comparison (money compared exactly with `Fraction` after period conversion) |
| `between` | integer, decimal, money_inr, date | `[lo, hi]` | inclusive range |
| `is_true`, `is_false` | boolean | — | truth test |
| `contains_any`, `contains_all` | enum_set | list | set intersection / subset |
A `cond` on an **absent** fact evaluates to **UNKNOWN**. There is deliberately no "fact provided" operator.
Model such cases as explicit boolean facts (e.g. `has_disability_certificate`).

## 4. Semantics: Kleene strong three-valued logic
| AND | T | U | F |   | OR | T | U | F |   | NOT | |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **T** | T | U | F | | **T** | T | T | T | | T | F |
| **U** | U | U | F | | **U** | T | U | U | | U | U |
| **F** | F | F | F | | **F** | T | U | F | | F | T |

`unclear` is always **U**. The scheme value is `eligibility AND NOT(exclusions)`.
| Value | Verdict | reason_code |
|---|---|---|
| rule `status ≠ verified` | UNKNOWN | `RULE_UNVERIFIED` (A3) |
| T | **ELIGIBLE** | — |
| F | **NOT_ELIGIBLE** | `FAILED_CONDITIONS` (decisive F leaves, or T exclusions) |
| U with missing facts | **UNKNOWN** | `MISSING_FACTS` (A1), so ask |
| U with no missing facts (only `unclear` decisive) | **UNKNOWN** | `RULE_UNCLEAR` (A2), so abstain on the verdict |

**Decisive leaves / missing facts:** each node returns `(value, decisive_leaves, missing_facts)`:
- `all` = F: decisive = union of the F children, missing = ∅ (already decided).
- `all` = U: missing = union over the U children.
- `any` = T: decisive = the T children. `any` = U: missing = union over the U children.
- `not`: flips the value and keeps the leaves.

Children are evaluated without short-circuiting so traces are complete, but missing facts are collected
only from **undecided** subtrees.

**Ages.** If `date_of_birth` is known, the engine computes `age_years` exactly at `age_as_of`. If only
`age_years` is given and `age_as_of` is a fixed date different from `as_of`, then a comparison within ±1
year of the threshold yields **U**, with `date_of_birth` as the missing fact. This avoids off-by-one
verdicts.
**Money.** Facts are annual integer rupees. A `period: monthly` cond compares `Fraction(annual, 12)` with
the value exactly.

## 5. Result shape
```json
{
  "scheme_id": "example-elderly-assistance",
  "verdict": "UNKNOWN",
  "reason_code": "MISSING_FACTS",
  "missing_facts": ["annual_family_income_inr", "ration_card_type"],
  "failed_conditions": [],
  "decisive": [{"path": "eligibility.all[1]", "fact": "age_years", "op": "gte", "value": 60, "user_value": 64, "result": "T",
                "cite": {"doc_id": "example-go-2025", "page": 2, "quote": "aged 60 years and above"}}],
  "reasons": {"en": ["Age 64 meets: 60 or above"], "ta": ["வயது 64: 60 அல்லது அதற்கு மேல் என்ற நிபந்தனை பூர்த்தியாகிறது"]},
  "rule_version": 3,
  "rules_version": "a1b2c3d4e5f6"
}
```

## 6. Next-best question (`planner.py`)
```
score(f) = Σ over UNKNOWN(MISSING_FACTS) results r with f ∈ missing(r):  1 / |missing(r)|
rank     = sort by (-score, sensitivity_rank[f], registry_order[f]); skip already-asked or declined facts
return     top max_n (default 3)
```
Facts that complete a scheme on their own rank highest, and low-sensitivity questions come first. A user
can decline any question. The declined fact stays absent, so the affected schemes stay "Maybe".

## 7. Rendering (deterministic bilingual templates)
Rules are rendered into readable text for scheme pages and reasons, using per-operator templates and fact
labels:
| op | en | ta |
|---|---|---|
| gte | "{fact} is {value} or more" | "{fact} {value} அல்லது அதற்கு மேல்" |
| lte | "{fact} is {value} or less" | "{fact} {value} அல்லது அதற்குக் குறைவு" |
| in | "{fact} is one of: {values}" | "{fact}: {values} இவற்றில் ஒன்று" |
| is_true | "{fact}: yes" | "{fact}: ஆம்" |
| unclear | "Not clearly defined in the source: {about}" | "ஆவணத்தில் தெளிவாக இல்லை: {about}" |
Numbers are formatted with `en-IN` grouping (₹1,00,000). A Tamil reviewer approves the templates in
Phase 04.

## 8. Rule lifecycle
```mermaid
stateDiagram-v2
    [*] --> draft: brace rules draft
    draft --> draft: edits (validator must pass)
    draft --> verified: human runs brace rules review
    verified --> draft: any logic change, explicit demotion
    verified --> retired: scheme closed or superseded
    retired --> [*]
```
- **Draft** (`uv run brace rules draft <scheme_id>`): an LLM reads the scheme's eligibility, benefits,
  documents and process chunks and emits YAML with a `cite` on every node. The validator rejects any quote
  not found on the cited page (rapidfuzz `partial_ratio ≥ 95` on normalized text). Anything uncertain
  becomes an `unclear` node, never a guess.
- **Validate** (`uv run brace rules validate`): schema, facts exist, op/type compatibility, values in
  domain, cites resolvable, every active scheme has a rule file, scenario tests pass.
- **Review** (`uv run brace rules review <scheme_id>`, **human only**, deny-listed for Claude): a Rich TUI
  shows each condition next to its quote and the surrounding page text (TA and EN). Actions: accept / edit
  (opens `$EDITOR`) / mark unclear / skip. If everything is accepted, it stamps `status: verified`,
  `verified_by: $REVIEWER_NAME`, `verified_on: <today>` and runs the scenario tests.
- **Change a verified rule:** demote to `draft` first (the hook enforces this), then re-review.

## 9. Tests
- **Unit:** every operator × type × present/absent; `unclear`; nesting; exclusions; ages (DOB vs
  age_years, fixed `age_as_of`); monthly vs annual money.
- **Properties (Hypothesis):** commutativity, associativity, De Morgan, identity/annihilator, double
  negation; **information monotonicity** (a determined verdict never changes under consistent fact
  extension); determinism; no exceptions on any valid fact assignment; supplying all `missing_facts` gives
  a verdict unless `unclear` is decisive.
- **Scenarios** (`rules/tests/<scheme_id>.yaml`): ≥ 3 per scheme including boundaries. `origin: human`
  cases are written or confirmed by the reviewer. Claude may add `origin: generated` boundary cases
  (value−1, value, value+1) that are marked `needs_review: true` until the reviewer confirms them.
```yaml
scheme_id: example-elderly-assistance
as_of: 2026-12-01
cases:
  - name: boundary age 60, low income, everything else known
    facts: {resident_of_tamil_nadu: true, age_years: 60, annual_family_income_inr: 90000, is_income_tax_payer: false}
    expect: UNKNOWN
    expect_reason: RULE_UNCLEAR       # the illustrative 'unclear' node blocks certainty
    origin: human
```
- **Coverage:** ≥ 95% for the package, 100% lines and branches for `evaluator.py`.

## 10. Interfaces
```python
from brace_engine import evaluate_all, next_questions
from brace_rag.rulekit import load_rulebook       # the engine does no file I/O (ADR-026)
ruleset = load_rulebook(Path("rules")).ruleset    # validates; raises RulebookError at load only
results = evaluate_all(ruleset, facts, as_of=date(2026, 12, 2))   # only verified rules can be decisive
questions = next_questions(results, ruleset.facts, asked=set(), declined=set(), max_n=3)
```
HTTP: `GET /v1/facts`, `POST /v1/eligibility/evaluate`, `GET /v1/schemes`, `GET /v1/schemes/{id}` (see
`08-API-CONTRACT.md`).
**Performance:** evaluating all schemes takes < 5 ms in-process; the endpoint p95 is < 100 ms.
