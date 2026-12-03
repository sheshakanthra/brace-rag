# CLAUDE.md — BRACE · Tamil + English welfare scheme finder

> Codename `brace`. BRACE = **B**ilingual **R**etrieval, **A**bstention & **C**ode-checked **E**ligibility.
> Renamed from "Nalam" in ADR-015; the repo folder may still be called `nalam-plan`.

## Mission
Help people in Tamil Nadu find the welfare schemes they qualify for, in Tamil or English, using only official
scheme documents. **Code decides eligibility, the LLM only explains it.** When anything is unclear, the
system abstains and says what is missing.

## Non-negotiables (if a task would break one, stop and ask)
1. **Verdicts come only from `packages/engine`.** LLM output never sets, changes, or reinterprets an
   eligibility verdict. The UI renders verdict badges from engine JSON, never from LLM prose.
2. **Abstain instead of guessing.** Abstain on missing facts, unclear or unverified rules, low retrieval
   confidence, failed grounding, out-of-scope questions and requests for a decision only a department can
   make. Every abstention gives a reason code and a useful next step.
3. **Grounded or nothing.** Every factual sentence shown to a user cites a source chunk `[n]`. Every number
   (₹, age, %, date, phone) must pass the numeric-grounding guard.
4. **Zero paid services.** No managed databases, no paid APIs, no subscriptions. Local-first: Qdrant OSS,
   SQLite, local models. LLMs only through the free tiers in `docs/03-TECH-STACK.md`, with an Ollama fallback.
5. **The human controls git.** Never run git or gh commands that change anything (init, add, commit, push,
   pull, fetch, branch, checkout, switch, merge, rebase, reset, restore, stash, tag, rm, mv, clean, config,
   remote add …), and never put git commands in Makefile targets or scripts. Read-only `git status`,
   `git diff`, `git log`, `git show` are fine. A hook enforces this.
6. **Humans own the truth.** Never write golden-set questions. Never mark a rule or golden item as verified.
   Never invent scheme facts (amounts, ages, income limits, dates, helplines). Every fact comes from the corpus
   with a citation. A hook blocks edits to `eval/golden/golden.yaml` and any `verified` flag.
7. **Bilingual parity.** Every user-facing string exists in `ta` and `en`. No hard-coded UI text.
8. **Privacy by default.** No PII in logs. Scrub PII before any LLM call. The eligibility wizard never calls
   an LLM.

## How you work: phase protocol
- The plan lives in `docs/`. Phases are `docs/phases/PHASE-XX-*.md`. Do **one phase at a time, in order**.
- **Start of phase:** read the phase file plus its "Read first" docs. Make a task list, then execute
  autonomously (LOCK IN). Ask only at a 🛑 DECISION marker or when truly blocked.
- **Blocked on a 🧑 human task?** Keep moving with fakes or fixtures and list the blocker in the report.
- **Deviation from the plan?** Allowed when it is clearly better. Append an ADR to `docs/DECISIONS.md` and
  mention it in the report.
- **End of phase:**
  1. Run `make check` and every Definition-of-Done (DoD) command in the phase file.
  2. Write `docs/reports/PHASE-XX-REPORT.md` from `docs/templates/PHASE_REPORT.md`.
  3. Print the **git command block** (format below) in chat.
  4. **STOP.** Wait until the human says `next` or `go phase NN`.
- Mark a DoD item ✅ only if you actually ran its command in this session and it passed. Paste the real
  result summary. Never fake or round up results.

## Git command block (print at the end of every phase)
Build it from read-only `git status --porcelain` and `git diff --stat`. If the folder is not a git repo yet,
put `git init -b main` first. Write **one command per line**, with no `&&` and no line continuations, so it
pastes into PowerShell, cmd, or bash:
```
git status
git add -A
git commit -m "<type>(<scope>): <summary, max 72 chars>" -m "<what changed and why, 1-3 lines>" -m "Phase XX report: docs/reports/PHASE-XX-REPORT.md"
git tag -a phase-XX -m "Phase XX complete: <title>"
git push -u origin main --follow-tags
```
- Use Conventional Commits types: `feat` `fix` `chore` `docs` `test` `refactor` `perf` `ci` `build`.
- Above the block, list **files that must not be committed** if any show up: `.env*` (except
  `.env.example`), files over 50 MB, model weights, `*.sqlite`, anything in `data/raw/` the human hasn't
  approved.
- Separately list every change under `rules/` and `eval/golden/`, so the human can review those diffs.
- If `git remote -v` shows no `origin`, put a commented hint before the push:
  `# git remote add origin https://github.com/<you>/brace.git`.

## Commands (Makefile; run inside WSL)
```
make setup         # uv sync + pnpm install + model pre-download
make up / down     # docker compose: qdrant (+ api with --profile full)
make dev-api       # uvicorn --reload   |  make dev-web   # next dev
make lint fmt typecheck test check   # check = lint + typecheck + test (py + web)
make corpus-fetch corpus-audit ingest index    # data pipeline
make search Q="..."  rules-validate  golden-validate  golden-stats
make eval-retrieval  eval-full  e2e  web-build  smoke URL=...
make deploy HOST=...  rollback  demo   # Phase 09 (deploy uses rsync + ssh, never git)
```

## Repo map
```
apps/api          FastAPI service (brace_api)
apps/web          Next.js static export, next-intl ta/en
packages/engine   eligibility engine: pure, deterministic, 3-valued (brace_engine)
packages/rag      corpus, ingest, index, retrieve, llm, answer pipeline (brace_rag)
packages/evals    golden set tooling and metrics (brace_evals)
packages/cli      `brace` CLI, Typer (brace_cli)
rules/            registry.yaml, facts.yaml, schemes/*.yaml (human-verified rules), tests/*.yaml
data/             manifest.yaml (committed); raw/ processed/ (gitignored); index/ (artifact)
eval/             golden/ (human-written), reports/, baselines/, judge_audit/
config/           thresholds.yaml and other versioned tunables (no secrets)
deploy/           prod compose, Caddyfile, scripts
docs/             plan, phases, reports, DECISIONS.md
```

## Where to look (read on demand, do not bulk-load)
| Topic | File |
|---|---|
| Product scope, personas, requirements | `docs/01-PRD.md` |
| Architecture, flows, repo layout | `docs/02-ARCHITECTURE.md` |
| Stack, versions, free-tier facts | `docs/03-TECH-STACK.md` |
| Eligibility engine and rule DSL | `docs/04-ELIGIBILITY-ENGINE.md` |
| Ingestion, retrieval, generation, guards | `docs/05-RAG-PIPELINE.md` |
| Golden set and metrics | `docs/06-EVALUATION.md` |
| Design brief (UI UX Pro Max) | `docs/07-UI-UX.md` |
| API contract | `docs/08-API-CONTRACT.md` |
| Security and privacy | `docs/09-SECURITY-PRIVACY.md` |
| Deploy and runbook | `docs/10-DEPLOYMENT.md` |
| Decisions log (append-only) | `docs/DECISIONS.md` |

## Code standards
- **Python 3.12**, uv workspace. ruff for lint and format; pyright (strict in `packages/engine`); pytest,
  hypothesis and pytest-cov. Type everything. Pydantic v2 at every boundary. No global mutable state. The
  engine has no I/O.
- **TypeScript strict.** ESLint, Prettier, Vitest, Playwright. TanStack Query for server state. No `any`.
- Every module ships with tests. Public functions get docstrings. Keep functions small.
- API errors use RFC 9457 `application/problem+json`. Version routes under `/v1`.
- Prompts live in versioned files under `packages/rag/src/brace_rag/prompts/`. After changing a prompt,
  re-run `make eval-retrieval`, plus `make eval-full` when generation changes.
- Pin dependency versions via lockfiles (`uv.lock`, `pnpm-lock.yaml`). Prefer the latest stable release at
  build time.

## Environment
- Windows host → develop **inside WSL2 Ubuntu**, with the repo in the WSL filesystem (`~/code/brace`), not
  `/mnt/c`.
- Docker Desktop uses the WSL2 backend. Ollama runs on the Windows host: containers reach it at
  `http://host.docker.internal:11434`. From WSL, use `localhost:11434` with mirrored networking or the
  host IP.
- Secrets live in `.env`. Never read, print, or commit it. Document every key in `.env.example`.
- Never install system packages with sudo without asking. Print the exact command for the human instead.
