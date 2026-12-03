# Phase 00 Report: Bootstrap

> **Rename note (2026-12-03):** the project was renamed Nalam → BRACE after this report was written
> (ADR-015, `docs/reports/RENAME-BRACE-REPORT.md`). The evidence below is kept as it was run: read `nalam*` as
> `brace*` (e.g. `nalam_api` → `brace_api`, `uv run nalam` → `uv run brace`).

| Field | Value |
|---|---|
| Status | ⚠️ Partial: all work done and verified; DoD #3 ran the `make check` recipe commands directly because GNU make is not installed yet (see Blockers) |
| Date | 2026-12-02 |
| Commit base | `5a696e9` (changes uncommitted) |
| Corpus / rules / thresholds version | n/a (Phase 01) / n/a (Phase 04) / `config/thresholds.yaml` version 1 |

## 1. Summary
The repo is now a working monorepo: a uv workspace (API, engine, rag, evals, CLI), a Next.js 16 static
export with next-intl `ta`/`en`, Docker Compose with a pinned Qdrant, CI, and proven guardrails. All gates
pass: 62 Python tests (97% coverage), 4 unit + 6 Playwright web tests, 35 guard tests. See it with
`make check` (after installing make), `make dev-api` → `http://127.0.0.1:8000/docs`, `make web-build`.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| Environment | `docs/reports/ENVIRONMENT.md` | Native Windows (ADR-013); install commands for what's missing |
| uv workspace | `pyproject.toml`, `.python-version`, `uv.lock`, `packages/{engine,rag,evals,cli}`, `apps/api` | `src/` layout, `uv_build` backend; `nalam-rag[ingest]` extra (pymupdf, pytesseract, open-tamil, pillow); PyTorch CPU index (explicit) |
| Tooling | `[tool.ruff]`, `[tool.pyright]` (strict on `packages/engine`), `[tool.pytest]` (`slow` marker, `-m "not slow"`), `[tool.coverage]`, `.editorconfig`, `.gitattributes`, `.gitignore`, `.dockerignore` | ruff excludes `*.md` (see §6) |
| Makefile | `Makefile` | Every CLAUDE.md target; later-phase targets print `TODO: Phase NN` and exit 0; `py-check`/`web-check` halves used by CI; no git anywhere |
| Config | `.env.example`, `config/thresholds.yaml` (05 §14 defaults), `config/sections.yaml` (05 §5 lexicon), `config/fact_lexicon.yaml` (stub) | `nalam_rag.config.Thresholds` validates the thresholds file (extra keys rejected, frozen) |
| Docker | `docker-compose.yml`, `apps/api/Dockerfile` | `qdrant/qdrant:v1.20.3` + volume + healthcheck (bash `/dev/tcp`, the image has no curl); `api` under profile `full`; multi-stage, non-root (uid 10001), no `ingest` extra |
| API | `apps/api/src/nalam_api/{main,settings,log,trace,errors,schemas}.py`, `routes/{health,meta}.py`, `templates/errors.{en,ta}.yaml` | App factory; pydantic-settings; structlog JSON; pure-ASGI `TraceMiddleware` (ULID `X-Trace-Id`, route-template-only access log); RFC 9457 problem+json with `title_localized`; CORS from env; `/healthz`, `/readyz` (Qdrant ping), `/v1/meta` (all versions `"dev"`) |
| CLI | `packages/cli/src/nalam_cli/main.py` | Groups `corpus ingest index rules golden eval export` + `search` command, every stub tagged with its phase; forces UTF-8 stdio (Windows) |
| Web | `apps/web/**` | Next 16.4.6 (App Router, `src/`, TS strict, ESLint), Tailwind v4, `output: 'export'` + `trailingSlash` + `images.unoptimized`; next-intl `[locale]` with `generateStaticParams` + `setRequestLocale`; bilingual chooser at `/` (own root layout); Noto Sans + Noto Sans Tamil via `next/font`; `messages/{ta,en}.json`; `i18n:check`; Vitest + Testing Library; Playwright against `out/` |
| CI | `.github/workflows/ci.yml` | Jobs `python` (`make py-check`) and `web` (`make web-check`, build, Playwright); uv + pnpm caches; no deploy |
| Decisions | `docs/DECISIONS.md` | ADR-013, ADR-014 |

## 3. Definition of Done: evidence
| # | DoD item | Command | Result |
|---|---|---|---|
| 1 | Guard tests pass | `node --test .claude/hooks/guards.test.mjs` | ✅ `tests 35 · pass 35 · fail 0` |
| 2 | Live git probe blocked | `git -C . commit --dry-run -m probe` | ✅ `BLOCKED by .claude/hooks/guard-git.mjs: \`git commit\` changes repository state.` |
| 3 | Everything green | `make check` | ⚠️ **make is not installed.** Ran every recipe command of `check` (`py-check` + `web-check`) in order, fail-fast, exit 0: ruff `All checks passed!` + format OK · pyright `0 errors, 0 warnings` · pytest `62 passed`, coverage `97%` · eslint clean · prettier `All matched files use Prettier code style!` · tsc clean · `i18n:check OK: 10 keys, ta/en in parity, no empty values.` · vitest `Tests 4 passed (4)`. Becomes ✅ when you run `make check` after installing make |
| 4 | Qdrant up | `docker compose up -d qdrant` then `curl -fsS localhost:6333/readyz` | ✅ `all shards are ready` (version `1.20.3`); container healthcheck `healthy` |
| 5 | API up | `make dev-api` recipe (background) then `curl -fsS 127.0.0.1:8000/healthz` | ✅ `HTTP/1.1 200 OK`, `{"status":"ok"}`, `x-trace-id: 01M8VV1SNDH15NNHKBVRZJWPGG`. Also `/readyz` → `{"status":"ready","checks":{"qdrant":"ok"}}` against the real Qdrant. Ran the recipe command (`uv run uvicorn --factory nalam_api.main:create_app --reload --no-access-log --host 127.0.0.1 --port 8000`) since make is missing. Used `127.0.0.1`: `localhost:8000` on this machine reaches a different app (see §6) |
| 6 | Static build per locale | `pnpm --dir apps/web build` | ✅ Routes `/` (static), `/ta`, `/en` (SSG); `out/ta/index.html` (`<html lang="ta"`) and `out/en/index.html` (`<html lang="en"`) exist |
| 7 | CLI wired | `uv run nalam --help` | ✅ Lists `search version corpus ingest index rules golden eval export`; stubs exit 0, e.g. `TODO: Phase 01: \`nalam corpus fetch\` is not implemented yet.` |
| 8 | Docs | ENVIRONMENT.md + UI UX Pro Max output | ✅ `docs/reports/ENVIRONMENT.md`; skill output below |

**Extra verification (beyond DoD):** Playwright `6 passed` (`/ta/`, `/en/`, `/` × mobile + desktop
Chromium) · `docker compose --profile full build api` OK, image 240 MB, runs as `uid=10001(app)`,
`import pymupdf` → `ModuleNotFoundError` (AGPL kept out of prod) · container → `host.docker.internal:11434`
→ HTTP 200 · Fonts self-hosted (0 Google URLs in built HTML).

### 00.2 UI UX Pro Max verification
Installed as plugin `ui-ux-pro-max@ui-ux-pro-max-skill`; the session loads skill v2.15.0
(`~/.claude/plugins/cache/ui-ux-pro-max-skill/ui-ux-pro-max/2.15.0/.claude/skills/ui-ux-pro-max/scripts/search.py`).
Note: `installed_plugins.json` still lists 2.6.2; both versions are in the cache. Query (exit 0, 67 lines):
`python search.py "civic welfare information service, bilingual Tamil English, low literacy, mobile-first" --design-system -f markdown`
```
## Design System: CIVIC WELFARE INFORMATION SERVICE, BILINGUAL TAMIL ENGLISH, LOW LITERACY, MOBILE-FIRST

### Pattern
- **Name:** Enterprise Gateway
- **Conversion Focus:** Path selection (I am a...). Mega menu navigation. Trust signals prominent. Provide pause/stop for video and rotating logos; stop on focus and reduced motion. Logo carousel controls must be keyboard operable; pause moving media offscreen/hidden and render a static final state under reduced motion.
- **CTA Placement:** Contact Sales (Primary) + Login (Secondary)
- **Color Strategy:** Corporate: Navy/Grey. High integrity. Conservative accents.
- **Sections:** Hero (Video/Mission) > Solutions by Industry > Solutions by Role > Client Logos > Contact Sales

### Style
- **Name:** Accessible & Ethical
- **Mode Support:** Light supported | Dark supported
- **Keywords:** Accessible, inclusive interface, high contrast, large text (16px+), keyboard navigation, screen reader friendly, accessibility standards aware, focus state, semantic
- **Best For:** Government, healthcare, education, inclusive products, large audience, legal compliance, public
```
No design work was done (Phase 07). Observation for Phase 07: the generic "Enterprise Gateway / Contact
Sales" pattern does not fit a citizen service, while the "Accessible & Ethical" style does; the 07 brief's
hard constraints override pattern suggestions.

## 4. Quality
- Tests: Python **62/62** (coverage **97%**; engine 100%, trivially, since it's a skeleton), web unit
  **4/4**, Playwright **6/6**, guards **35/35**.
- Lint / types: ruff ✅, pyright ✅ (0 errors; strict on `packages/engine`), eslint ✅, prettier ✅, tsc ✅.
- Locked versions: Python 3.12.13, fastapi 0.165.0, pydantic 2.14.4, structlog 26.1.0, typer 0.29.3,
  uvicorn 0.55.0, pymupdf 2.2; next 16.4.6, react 19.3.1, next-intl 4.16.2, tailwindcss 4.3.5,
  vitest 5.1.2, @playwright/test 1.65.1, eslint 9.39.5, typescript 6.0.3; Qdrant 1.20.3.
- Bugs found and fixed while verifying: (1) the access log dropped router prefixes (`/meta` instead of
  `/v1/meta`) with FastAPI 0.165's included routers, now fixed by `route_template()` and covered by a
  test with a parametrized route; (2) `nalam --help` crashed on Windows pipes (cp1252 vs Tamil), now fixed
  by forcing UTF-8 stdio, with a test.
- Metrics: n/a in Phase 00.

## 5. Decisions & deviations
- **ADR-013** Native Windows instead of WSL2 (supersedes ADR-012 here): bash Makefile run via Git Bash,
  uv-managed Python 3.12, `127.0.0.1` for local URLs, UTF-8 CLI stdio, torch marker note.
- **ADR-014** ESLint 9 + TypeScript 6.0 pins (peer limits of `eslint-config-next`/typescript-eslint);
  standalone pnpm project in `apps/web`; hand-written app instead of create-next-app.
- Minor, no ADR: `search` is a top-level command (`nalam search "<q>" --explain`), matching Phase 03's
  documented signature, rather than a group with subcommands. The CLI also has a `version` command.
- pnpm 12 picked `next@16.4.6` although 16.5.0 is tagged latest, apparently because of its default
  minimum-release-age policy. Left as is.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|
| GNU make not installed | `make …` doesn't run yet; DoD #3 proven via recipe commands | 🧑 install (§7), then `make check` |
| Tesseract `tam` pack missing (only `script/Tamil`) | Tamil OCR in Phase 02 | 🧑 install (§7) before Phase 02 |
| **Git guard false positives** (not edited: hooks are human-owned guardrails). (a) `git remote -v 2>&1` blocked: the tokenizer passes `2>` to `checkGit` as an argument. (b) A heredoc whose *prose* contained a backticked `git init` was blocked: backtick spans are analyzed as command substitution even inside quoted text | Spurious blocks; workaround is rephrasing | 🧑 your call. Suggested fix: drop redirection tokens (`/^\d*[<>]/`) before `checkGit`, and skip heredoc bodies. Both forms should become ALLOW cases in `guards.test.mjs` |
| `ruff format` also rewrites Python code fences in Markdown | It silently reformatted snippets in `docs/04` and `docs/05` during this phase | Fixed: reverted both hunks exactly (no diff remains); `*.md` excluded from ruff |
| First-load JS for `/ta/` is **185 KB gzip** vs the 180 KB budget, with only the Next/React runtime | Budget pressure before any features | Phase 07/08: measure with the official tooling, trim client JS |
| Port 8000 also published by another Docker/WSL app (`com.docker.backend.exe`, `wslrelay.exe`) on `0.0.0.0`/`[::1]` | `localhost:8000` hits that app, not Nalam | Use `127.0.0.1:8000` (`.env.example` does), stop the other app, or `make dev-api API_PORT=8010` |
| next-intl `requestLocale` is deprecated in favour of `next/root-params` | Works today; will warn/break later | Phase 07 |
| ESLint 9 pinned (deprecated upstream) | None now | Revisit in Phase 07 (ADR-014) |
| Tamil UI strings and error titles were drafted by Claude | Wording may be unnatural | Native-speaker review in Phase 07 copy pass |
| Host RAM: 16 GB with ~2 GB free at check time | Embedding runs (Phase 02/03) may swap | Close heavy apps during indexing |
| Ollama has only `qwen2.5:3b-instruct` | Weak Tamil fallback | Optional `ollama pull gemma3:4b` |
| CI workflow never executed (no remote yet) | Action majors (checkout v7, setup-uv v10, setup-node v7, pnpm/action-setup v6, upload-artifact v7) taken from GitHub's latest releases, unproven here | First push runs it |
| uvicorn's own access log would print query strings (possible PII) | Privacy | Mitigated: `--no-access-log` in `make dev-api` and the Dockerfile; `TraceMiddleware` logs route templates only (tested) |

## 7. 🧑 Human actions needed
1. **Install GNU make** (no admin): `winget install --id ezwinports.make -e`. Open a new **Git Bash** in the
   repo and run `make check`. It should print the same all-green result.
2. **Install the Tamil OCR model** (admin PowerShell, needed before Phase 02):
   `Invoke-WebRequest -Uri "https://github.com/tesseract-ocr/tessdata/raw/main/tam.traineddata" -OutFile "C:\Program Files\Tesseract-OCR\tessdata\tam.traineddata"`,
   then `tesseract --list-langs` must list `tam`.
3. **Create the free API keys** (Gemini AI Studio, Groq console) and create your env file:
   `Copy-Item .env.example .env` (PowerShell) or `cp .env.example .env` (Git Bash). Paste the keys.
   Claude never reads `.env`.
4. **Decide on the git-guard false positives** (§6): fix `guard-git.mjs` yourself or tell me to propose a
   patch for your review.
5. *(Optional)* `ollama pull gemma3:4b`; free port 8000 or keep using `127.0.0.1:8000`.
6. Start writing golden questions from Phase 01 (KICKOFF §4).

## 8. Changes needing human review
- Under `rules/`: none.
- Under `eval/golden/`: none.
- Plan docs: `docs/DECISIONS.md` (ADR-013, ADR-014 appended). `docs/04-ELIGIBILITY-ENGINE.md` and
  `docs/05-RAG-PIPELINE.md` were reformatted by ruff mid-phase and then restored; `git diff` shows no
  change to them.
- Tamil text to review: `apps/web/messages/ta.json`, `apps/api/src/nalam_api/templates/errors.ta.yaml`.
- Must NOT be committed: nothing found. `git status` shows no `.env*` (except `.env.example`), no
  `*.sqlite`, no `data/raw/`, no file > 5 MB. `.venv/`, `node_modules/`, `.next/`, `out/` and the
  Playwright reports are gitignored.

## 9. Next phase readiness
- [x] Inputs Phase 01 needs are present: CLI groups `corpus`/`golden`, config, Pydantic-at-boundaries
  pattern, CI.
- [ ] Blockers for Phase 01: none hard. Make (§7.1) is needed to run `make` targets. Tesseract `tam` (§7.2)
  is needed by Phase 02.

## 10. Git: run these yourself
The folder is already a git repo (HEAD `5a696e9`) with no `origin` remote.
```
git status
git add -A
git commit -m "chore(repo): bootstrap monorepo, tooling, guardrails and CI" -m "uv workspace (api, engine, rag, evals, cli), Next.js static export with next-intl ta/en, compose + pinned Qdrant, Makefile, CI. ADR-013 native Windows, ADR-014 web pins." -m "Phase 00 report: docs/reports/PHASE-00-REPORT.md"
git tag -a phase-00 -m "Phase 00 complete: Bootstrap"
# git remote add origin https://github.com/<you>/nalam.git
git push -u origin main --follow-tags
```
