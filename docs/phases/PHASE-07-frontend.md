# PHASE 07 · Bilingual frontend (UI UX Pro Max)
**Goal:** a production-quality, accessible, fast Tamil + English web app: wizard, ask, scheme directory,
checklist, and a Trust page backed by real eval numbers.
**Effort:** L · **Depends on:** 04 (eligibility API), 05 (ask API), 06 (eval-latest.json, schemes.json)
**Read first:** `docs/07-UI-UX.md` (all), `.claude/rules/frontend.md`, `docs/08-API-CONTRACT.md`, the UI UX
Pro Max `SKILL.md`

## Tasks
- [ ] **07.1 Design system:**
  - Run UI UX Pro Max exactly as in `07` §2 (`--design-system --persist -p "Nalam"`), plus domain lookups
    for typography (Tamil coverage), colour, and UX for forms/wizards/chat.
  - Write `design-system/OVERRIDES.md` (hard constraints in `07` §3 win).
  - Map tokens to `src/styles/tokens.css`, the Tailwind v4 `@theme`, and the shadcn/ui theme.
  - Render a Tamil + English specimen page (`/[locale]/_specimen`, dev only) and screenshot it.
- [ ] **07.2 API client:**
  - `uv run nalam export openapi` → `apps/api/openapi.json`; `pnpm run gen:api` →
    `src/lib/api/types.gen.ts`.
  - TanStack Query hooks.
  - SSE client with JSON fallback, driven by `features.streaming` from `/v1/meta` at runtime.
- [ ] **07.3 i18n:** all strings in `messages/{ta,en}.json` (native Tamil copy, not literal translation).
  `pnpm run i18n:check` plus an ESLint rule or check that blocks hard-coded JSX text. `lang` attributes
  set.
- [ ] **07.4 Pages** (`07` §5): language chooser, home, check (wizard + results), ask, schemes, scheme
  detail (static from `content/schemes.json` with `generateStaticParams`), checklist (print CSS), about /
  Trust (from `content/eval-latest.json`), privacy (both languages, `09` §5).
- [ ] **07.5 Components** (`07` §7) with every state: loading, empty, error, **abstain**, degraded,
  offline. Verdict badges come from engine fields only. Answers are sanitized markdown. Citation chips open
  the SourceDrawer, which calls `/v1/sources/{id}`.
- [ ] **07.6 Wizard specifics:** one question per screen on mobile; skip/"I don't know"; "why we ask";
  income monthly/annual conversion with confirmation; DOB as 3 selects; review screen; ≤ 3 adaptive
  questions per round from `next_questions`.
- [ ] **07.7 Privacy UX:** `sessionStorage` by default, a "Remember on this device" opt-in, and "Clear my
  data". No trackers.
- [ ] **07.8 Progressive enhancement (time-box):** voice input (Web Speech API, `ta-IN`/`en-IN`) and
  read-aloud (`speechSynthesis`). Hidden when unsupported, and never required.
- [ ] **07.9 Tests:**
  - Vitest for components and utilities (verdict mapping, income conversion, SSE parser).
  - Playwright E2E against a mocked API (MSW or route mocks):
    - wizard happy path in TA and EN; ask → answer with citations;
    - ask → each AbstainCard type; source drawer; language persistence; checklist print view; clear data;
    - **axe on every page in both locales: 0 serious/critical**.
- [ ] **07.10 Performance:** check bundle size (first-load JS ≤ 180 KB gzip on `/[locale]`). Run
  Lighthouse mobile on home, check, ask and scheme detail, and paste the scores.
- [ ] **07.11 Screenshots:** 360×640, 390×844, 768×1024 and 1280×800 for home, check results, ask answer,
  ask abstain, scheme detail and Trust, in both locales → `docs/reports/screenshots/`.

## 🧑 Human
Review all Tamil copy (`messages/ta.json`, templates). Try the app on a real low-end Android phone and
note what's awkward.

## Definition of Done
| # | Check | Command / evidence |
|---|---|---|
| 1 | Design system | persisted files + `OVERRIDES.md` + specimen screenshot |
| 2 | i18n | `pnpm --dir apps/web run i18n:check` and the hard-coded-text check pass |
| 3 | Unit | `pnpm --dir apps/web test` green |
| 4 | E2E + a11y | `make e2e` green; axe 0 serious/critical in both locales |
| 5 | Performance | Lighthouse mobile scores meet `07` §9; bundle size reported |
| 6 | Screenshots | saved for every device × page × locale listed |
| 7 | Static build | `pnpm --dir apps/web build` → `out/` with every locale route and scheme page |
| 8 | Green | `make check` |

## Report and git
Suggested commit: `feat(web): bilingual Next.js app with eligibility wizard, cited Q&A, directory and Trust page`.
Embed 4 key screenshots in the report. Print the git block, then **STOP**.
