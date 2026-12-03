# PHASE 00 · Bootstrap
**Goal:** a monorepo that installs, lints, type-checks, tests and builds green, with guardrails proven
working.
**Effort:** S · **Depends on:** KICKOFF done
**Read first:** `CLAUDE.md`, `docs/02-ARCHITECTURE.md` §5–6, `docs/03-TECH-STACK.md` §1
**Outputs:** a skeleton repo, `docs/reports/ENVIRONMENT.md`, `docs/reports/PHASE-00-REPORT.md`

## Tasks
- [ ] **00.1 Environment check.** Write `docs/reports/ENVIRONMENT.md` with:
  - OS (`/etc/os-release`), `nproc`, `free -h`, GPU (`nvidia-smi` if present);
  - versions of python3, uv, node, pnpm, docker and `docker compose`, make;
  - `tesseract --version` and `--list-langs` (must include `tam` and `eng`);
  - whether Ollama is reachable (`curl -s localhost:11434/api/tags`, plus a note about
    `host.docker.internal` from containers).

  For anything missing, write the exact install command for the human. **Do not run sudo.**
- [ ] **00.2 UI UX Pro Max:** confirm it is installed and paste the verification query output (per
  KICKOFF STEP 1).
- [ ] **00.3 Guardrail self-test:**
  - `node --test .claude/hooks/guards.test.mjs` passes.
  - Live probe: run `git -C . commit --dry-run -m probe`. It must be **BLOCKED** by the hook. Paste the
    message. It's a dry run, so it is harmless even if the guard failed.
- [ ] **00.4 uv workspace:**
  - Root `pyproject.toml` with `[tool.uv.workspace] members = ["apps/api", "packages/*"]`.
  - Members use `src/` layout:
    - `apps/api` → `brace_api`
    - `packages/engine` → `brace_engine` (pydantic only)
    - `packages/rag` → `brace_rag`, with an **optional extra `ingest`** (pymupdf, pytesseract, open-tamil,
      pillow)
    - `packages/evals` → `brace_evals`
    - `packages/cli` → `brace_cli`, a Typer app; its script entry is `brace`, and it depends on
      `brace_rag[ingest]` and the others
  - Torch CPU wheels via:
    ```toml
    [[tool.uv.index]]
    name = "pytorch-cpu"
    url = "https://download.pytorch.org/whl/cpu"
    explicit = true
    [tool.uv.sources]
    torch = [{ index = "pytorch-cpu", marker = "platform_machine == 'x86_64'" }]
    ```
- [ ] **00.5 Tooling:**
  - ruff (line-length 100, sensible rule set), pyright (strict for `packages/engine`), pytest config
    (`slow` marker; `-m "not slow"` by default), coverage config.
  - `.editorconfig`, `.gitattributes` (`* text=auto eol=lf`, binaries marked).
  - `.gitignore`: `.env*` except `.env.example`, `.venv`, caches, `node_modules`, `.next`, `out`,
    `data/raw/`, `data/processed/`, `eval/cache/`, `eval/runs/`, `var/`, `*.sqlite*`, `.cache/`.
- [ ] **00.6 Makefile** with every target listed in `CLAUDE.md`. Targets for later phases print
  `"TODO: Phase NN"` and exit 0. `make check` = py lint + types + tests + web lint + typecheck + i18n check
  + unit tests. **No git commands in any Makefile target or script.**
- [ ] **00.7 Config files:**
  - `.env.example` documenting every key: APP_ENV, API_*, CORS_ORIGINS, QDRANT_URL/PATH/alias, EMBED/RERANK
    model, HF_HOME, QU/GEN/JUDGE/DRAFT_CHAIN, GEMINI_API_KEY, GROQ_API_KEY, OLLAMA_BASE_URL, LLM_ENABLED,
    budgets, rate limits, STREAMING_ENABLED, STORE_QUESTION_TEXT, SQLITE_PATH, LOG_LEVEL, REVIEWER_NAME,
    NEXT_PUBLIC_API_BASE.
  - `config/thresholds.yaml` (defaults from `05` §14), `config/sections.yaml` (stub),
    `config/fact_lexicon.yaml` (stub).
- [ ] **00.8 Docker:** `docker-compose.yml` with a pinned `qdrant` (volume + healthcheck) and an `api`
  service under profile `full`. `apps/api/Dockerfile` (multi-stage, non-root, no `ingest` extra).
- [ ] **00.9 FastAPI skeleton:**
  - App factory; `pydantic-settings`; structlog JSON with a `trace_id` middleware (`X-Trace-Id`);
    problem+json error handler; CORS from env.
  - `/healthz`, `/readyz` (qdrant ping when configured), and a `/v1/meta` stub with version fields set to
    `"dev"`.
  - Tests with httpx `AsyncClient`.
- [ ] **00.10 CLI skeleton:** `uv run brace --help` shows the groups `corpus`, `ingest`, `index`,
  `search`, `rules`, `golden`, `eval`, `export`, each with stub subcommands.
- [ ] **00.11 Web skeleton (`apps/web`, pnpm):**
  - Next.js (TS strict, App Router, `src/`, ESLint) with Tailwind v4.
  - `next.config.ts`: `output: 'export'`, `trailingSlash: true`, `images.unoptimized: true`.
  - next-intl with `src/app/[locale]` (`ta`, `en`), `generateStaticParams`, `setRequestLocale`; a root
    `/` bilingual language chooser.
  - `next/font`: Noto Sans Tamil + Noto Sans. `messages/{ta,en}.json`.
  - `pnpm run i18n:check`: key parity and no empty values.
  - Vitest + Testing Library (1 test). Playwright config serving `out/` (1 smoke test per locale).
  - Minimal placeholder styling only. Real design comes in Phase 07.
- [ ] **00.12 CI:** `.github/workflows/ci.yml` with uv and pnpm caches and jobs `python` and `web`. No
  deploy steps.
- [ ] **00.13 Skeleton tests:** one smoke test per Python package so `make check` exercises everything.

## 🧑 Human (parallel)
Create the Gemini and Groq keys and copy `.env.example` → `.env`. Optionally `git init -b main` and
commit the plan pack.

## Definition of Done (run each one and paste the real output summary in the report)
| # | Check | Command |
|---|---|---|
| 1 | Guard tests pass | `node --test .claude/hooks/guards.test.mjs` |
| 2 | Live git probe is blocked | attempt `git -C . commit --dry-run -m probe` → "BLOCKED by .claude/hooks/guard-git.mjs" |
| 3 | Everything green | `make check` |
| 4 | Qdrant up | `docker compose up -d qdrant` then `curl -fsS localhost:6333/readyz` |
| 5 | API up | `make dev-api` (background) then `curl -fsS localhost:8000/healthz` |
| 6 | Static build per locale | `pnpm --dir apps/web build` → `apps/web/out/ta/index.html` and `out/en/index.html` exist |
| 7 | CLI wired | `uv run brace --help` |
| 8 | Docs | `docs/reports/ENVIRONMENT.md` exists; UI UX Pro Max output pasted in report |

## Out of scope
Real features, design work, data download.

## Report and git
Write `docs/reports/PHASE-00-REPORT.md`. Suggested commit:
`chore(repo): bootstrap monorepo, tooling, guardrails and CI`. If the folder isn't a git repo yet, start
the block with `git init -b main`. Print the git block (CLAUDE.md format), then **STOP**.
