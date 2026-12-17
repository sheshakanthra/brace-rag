# Contributing to BRACE

Thank you for helping. BRACE gives people information about money they may be entitled to, so the rules
for contributions are stricter than usual. One idea runs through all of them: **people own the facts.**
Code decides eligibility, a model may only explain it, and every fact traces back to an official
document page that a person has checked.

- [Ground rules](#ground-rules)
- [Development setup](#development-setup)
- [Code changes](#code-changes)
- [Workflow 1: add or change an eligibility rule](#workflow-1-add-or-change-an-eligibility-rule)
- [Workflow 2: write golden questions](#workflow-2-write-golden-questions)
- [Workflow 3: Tamil copy](#workflow-3-tamil-copy)
- [Adding a scheme or a document](#adding-a-scheme-or-a-document)

## Ground rules
1. **Verdicts come only from `packages/engine`.** A change that lets model output set, soften or
   reinterpret an eligibility verdict will not be merged.
2. **Abstain instead of guessing.** When a rule is unclear or a fact is missing, the system says so and
   gives a next step. A new answer path needs an abstention path too.
3. **Every fact has a source.** Amounts, ages, income limits, dates and helplines come from the corpus
   with a page citation. Do not add facts from memory, news or unofficial sites.
4. **Only people mark things verified.** No AI tool may write golden questions or set `verified` on a rule
   or golden item. The review commands refuse to run without a person at a terminal.
5. **Tamil and English together.** Every user-facing string exists in both `ta` and `en`
   (`make web-i18n` checks this).
6. **No paid services, no PII in logs.** See `docs/09-SECURITY-PRIVACY.md`.

## Development setup
Follow [Getting started](README.md#getting-started). On Windows, work inside WSL2 Ubuntu with the repo
on the WSL filesystem. Copy `.env.example` to `.env`. LLM keys are optional: without them the wizard
works fully and ask runs in sources-only mode.

## Code changes
- Python 3.12, typed throughout. ruff, pyright (strict in `packages/engine`) and pytest. Pydantic v2 at
  every boundary. The engine does no I/O.
- TypeScript strict, with no `any`. ESLint, Prettier, Vitest and Playwright.
- Every module ships with tests. Public functions get docstrings.
- API errors use RFC 9457 `application/problem+json`, and routes live under `/v1`.
- Prompts are versioned files in `packages/rag/src/brace_rag/prompts/`. If you change one, run
  `make eval-retrieval`, plus `make eval-full` when generation changes. Put the numbers in the pull
  request.
- A design change that departs from `docs/` needs an entry in `docs/DECISIONS.md` (append-only ADRs).

Before opening a pull request:
```bash
make check        # ruff, pyright, pytest, eslint, prettier, tsc, i18n parity, vitest
make e2e          # Playwright + axe on the static build (for web changes)
```
Use Conventional Commits (`feat(engine): …`, `fix(web): …`, `docs: …`).

## Workflow 1: add or change an eligibility rule
Rules are YAML files in `rules/schemes/<scheme_id>.yaml`, written in the DSL described in
`docs/04-ELIGIBILITY-ENGINE.md`. Each condition quotes the official page it comes from. A rule serves
verdicts only when a person has marked it `verified`. Until then the engine answers `UNKNOWN` with the
reason `RULE_UNVERIFIED`.

1. **Find the source.** The document must be listed in `data/manifest.yaml` and ingested (`make ingest`).
   Note the 1-based PDF page.
2. **Draft.** Write the YAML by hand, or start from a model draft:
   ```bash
   uv run brace rules draft <scheme_id>        # always status: draft; quotes are checked against the page
   ```
   Facts a rule may test are defined in `rules/facts.yaml`. A new fact needs a definition there and a
   wizard question in both languages.
3. **Scenarios.** Add cases to `rules/tests/<scheme_id>.yaml`: at least one ELIGIBLE, one NOT_ELIGIBLE
   and one UNKNOWN (missing fact), including the boundaries (age 59 / 60 / 61, income at the limit).
4. **Validate:**
   ```bash
   make rules-validate                          # schema, facts, values, quotes on page, scenarios
   uv run brace rules render                    # docs/reports/RULES_RENDERED.md in English and Tamil
   ```
5. **Review (a person, not a tool).** Set `REVIEWER_NAME` in your `.env`, then:
   ```bash
   uv run brace rules review <scheme_id>
   ```
   It shows each condition next to its source page. For each one you can accept it, edit the file, mark
   it unclear, or skip it. Only when every condition is accepted is the rule marked verified, with your
   name and the date. Read the
   source page yourself. Do not accept a condition because it looks plausible.
6. **Where the document is unclear** (for example "destitute" with no definition), do not invent a
   threshold. Encode the condition as `unclear` so the engine abstains with `RULE_UNCLEAR` and points to
   the department.
7. Open a pull request with the rule diff, the rendered text and the scenario results. A second person
   checks the quotes before merging.

## Workflow 2: write golden questions
The golden set (`eval/golden/golden.yaml`) is how BRACE is measured. Its numbers mean something only
because people write and check it. The full guide is [`eval/golden/README.md`](eval/golden/README.md),
and the spec is `docs/06-EVALUATION.md`.

1. Write the question as a real user would: Tamil script, English or Tanglish, including vague or
   misspelt ones. Record the expected behaviour (`answer`, `clarify` or `abstain`), the scheme ids, any
   profile facts and the gold quote with document and page.
2. Validate and check coverage:
   ```bash
   uv run brace golden validate
   uv run brace golden stats                    # eval/golden/STATS.md: gaps by scheme, language, category
   ```
3. Review each new item against its source page (a person, at a terminal):
   ```bash
   uv run brace golden review
   ```
4. **Never tune on test.** Each item's dev/test split is a hash of its id. Look only at dev results
   while improving the system. The test split runs once per release.
5. Found a wrong golden item? Do not quietly change it. Add it to `eval/golden/errata.yaml` with the
   correction and the reason. It is then scored separately until the golden set is fixed.

## Workflow 3: Tamil copy
UI strings live in `apps/web/messages/ta.json` and `en.json`, and API error text in
`apps/api/src/brace_api/templates/errors.{ta,en}.yaml`. Native-speaker review of Tamil is especially
welcome. Keep it plain and polite (the `நீங்கள்` register), at a reading level that suits older
readers. Scheme names follow the Tamil editions of the official documents.

## Adding a scheme or a document
1. Add the document to `data/manifest.yaml`: an official URL, edition date and language. Then run
   `make corpus-fetch corpus-audit ingest index`.
2. Add the scheme to `rules/registry.yaml`: names in both languages from the documents, aliases,
   department and doc ids.
3. Write the rule (Workflow 1) and some golden items (Workflow 2).
4. Run `make eval-retrieval` and compare it with `eval/baselines/`. A drop in recall is a blocker.

Only official sources are accepted: Government of Tamil Nadu and Government of India sites and
documents. No news articles, aggregator sites or agents' pages.
