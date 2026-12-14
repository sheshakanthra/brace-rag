# Phase 07 Report: Bilingual frontend

| Field | Value |
|---|---|
| Status | ✅ **Complete, with one DoD row not met on this machine: Lighthouse mobile Performance** (§4.2). Every other row passes. |
| Date | 2026-12-14 |
| Commit base | `f6dae3b` + uncommitted (Phase 06 finish + Phase 07) |
| Corpus / rules / thresholds version | `chunks_3629fdf9_bge-m3` / registry v1 (`b611a085b8a1` on the site) / v3 |

## 1. Summary
- **What exists now:** a static Tamil + English web app (Next.js 16 export). It has:
  - home and the language chooser;
  - the eligibility wizard;
  - cited Q&A with abstain cards;
  - a scheme directory and 22 scheme pages per language;
  - a printable checklist;
  - a privacy page;
  - a Trust page showing the official Phase 06 test numbers, including the failing verdict-leak row.
- **Rules it follows:** verdict badges come only from the engine's `verdict` field. Answers are
  sanitized markdown with `[n]` chips that open the source. There is no hard-coded UI text (a lint rule
  enforces it).
- **How to see it:** `make e2e` runs every flow against a mocked API in both locales on mobile and
  desktop. The screenshots are in `docs/reports/screenshots/`.

## 2. Delivered
| Area | Files / modules | Notes |
|---|---|---|
| Design system (07.1) | `design-system/brace/MASTER.md` (UI UX Pro Max `--design-system --persist -p "BRACE"`), `design-system/OVERRIDES.md`, `src/styles/tokens.css`, `src/app/globals.css` (`@theme`) | The generated MASTER suggested red/gold, Roboto and a bento grid. OVERRIDES replaces these with the `07` §3 constraints: teal `#0E5A61` on paper `#FBF8F3`, Noto Sans Tamil + Noto Sans, light mode only. Every colour pair is measured ≥ AA (table in OVERRIDES). Domain lookups: color, typography, ux. The specimen page `/[locale]/_specimen` returns 404 unless the build sets `NEXT_PUBLIC_SPECIMEN=1` |
| API client (07.2) | `brace export openapi` → `apps/api/openapi.json` (11 paths) + drift test; `pnpm run gen:api` → `src/lib/api/types.gen.ts`; `src/lib/api/{client,sse,hooks}.ts` | RFC 9457 errors become `ApiError` (offline = status 0). The SSE parser handles CRLF, multi-line data and comments. `ask()` streams from `/v1/ask/stream` and falls back to `/v1/ask` on a 404 or a broken stream. `features.streaming` from `/v1/meta` decides at runtime |
| i18n (07.3) | `messages/{ta,en}.json` (311 keys), ESLint `react/jsx-no-literals`, `src/i18n/request.ts` | `i18n:check` checks parity. The lint rule fails on any JSX text literal; a probe file proved it fires. `lang` is set on every other-language fragment. The locale is read through `next/root-params`, so the deprecated `requestLocale` (a Phase 07 TODO) is gone |
| Pages (07.4) | `src/app/(chooser)`, `src/app/[locale]/{page, check, ask, schemes, schemes/[id], checklist, about, privacy, _specimen}` | Scheme pages are static from `content/schemes.json` (`generateStaticParams`, 22 per locale). The Trust page reads `content/eval-latest.json` (test split only, otherwise "not yet measured"). The checklist has print CSS: A4, ☐ boxes, no navigation |
| Components (07.5) | `src/components/` (21 files) | VerdictBadge (engine `verdict` only, icon + text); AbstainCard (9 reasons, each with next steps); AnswerMarkdown (react-markdown + rehype-sanitize, `[n]` → CitationChip); SourceDrawer (native `<dialog>`, `/v1/sources/{id}`, quote highlight); SchemeResultCard; ProgressStages (`aria-live`); FactField; ErrorState; DegradedBanner; OfflineBanner; FeedbackButtons; ChecklistToggle; PrivacyControls; Speech; SiteHeader / SiteFooter; LanguageSwitch; Icon (inline SVG, no icon font) |
| Wizard (07.6) | `check/CheckApp.tsx`, `FactField.tsx` | One question per screen; Skip / I don't know; "why we ask"; income monthly or annual, with conversion and confirmation; age or date of birth as 3 selects; review screen; ≤ 3 questions per round from `next_questions`. No LLM |
| Privacy UX (07.7) | `src/lib/storage.ts`, `PrivacyControls.tsx` | `sessionStorage` by default. "Remember on this device" moves the data to `localStorage`. "Clear my data" empties both. No trackers; `next/font` self-hosts the fonts |
| Voice (07.8) | `Speech.tsx` | Web Speech mic (`ta-IN` / `en-IN`) and read-aloud. Hidden when the browser lacks them; never required |
| Tests (07.9) | `src/lib/lib.test.ts`, `src/components/components.test.tsx`, `e2e/{smoke,flows,a11y,screenshots}.spec.ts`, `e2e/mock-api.ts` | See §3 |
| Performance (07.10) | `scripts/bundle-size.mjs` (`pnpm run size`), `scripts/segment-aliases.mjs`, `scripts/serve-out.mjs` (gzip), `src/app/icon.svg`, lazy markdown on Ask | ADR-041 |
| Screenshots (07.11) | `docs/reports/screenshots/`: 48 page shots + 2 specimen (JPEG q70, 6.3 MB) | `pnpm --dir apps/web run screenshots` |

## 3. Definition of Done: evidence
| # | Check | Command | Result |
|---|---|---|---|
| 1 | Design system | `python <skill>/scripts/search.py "<07 §2 query>" --design-system --persist -p "BRACE" -f markdown`, plus `--domain color / typography / ux` | ✅ `design-system/brace/MASTER.md`, `design-system/OVERRIDES.md`, `src/styles/tokens.css`. Specimen screenshots: `screenshots/specimen-360x640.jpg` and `specimen-1280x800.jpg` |
| 2 | i18n | `pnpm --dir apps/web run i18n:check`; `pnpm --dir apps/web run lint` | ✅ `i18n:check OK: 311 keys, ta/en in parity, no empty values.` ESLint is clean with `react/jsx-no-literals` on `src/**/*.tsx` |
| 3 | Unit | `pnpm --dir apps/web test` | ✅ `Test Files 4 passed (4)`, `Tests 39 passed (39)` |
| 4 | E2E + a11y | `make e2e` | ✅ `next build && node scripts/segment-aliases.mjs` → `84 passed (2.0m)`, `26 skipped` (opt-in screenshot specs), `EXIT=0`, on mobile-chromium and desktop-chromium. Axe: 0 serious/critical everywhere it runs (list below) |
| 5 | Performance | `pnpm run size`; Lighthouse 12.8.2 mobile, 3 runs per page | ⚠️ Bundle ✅: `/ta/` and `/en/` 176.6 KB gzip, under 180. Lighthouse: Accessibility 100 and SEO 100 on every page. Best Practices 100 on static pages and 96 on check and ask (no API behind the local server). **Performance median 76–88 against the target of 90 ❌** on this machine (§4.2) |
| 6 | Screenshots | `pnpm --dir apps/web run screenshots` | ✅ `12 passed` → 48 files (6 pages × 4 sizes × 2 locales) + 2 specimen shots (`SPECIMEN=1` against a `NEXT_PUBLIC_SPECIMEN=1` build), all taken on the final build |
| 7 | Static build | `pnpm --dir apps/web build` | ✅ `segment-aliases: 62 prefetch aliases written in out/`; 63 `index.html` files, with both locales and 22 scheme pages each. `/ta/_specimen/` renders "This page could not be found" |
| 8 | Green | `make check` | ✅ `EXIT=0`: ruff `All checks passed!`, pyright `0 errors`, pytest `1144 passed, 1 skipped` (needs a Qdrant server), coverage `93%`, ESLint, Prettier `All matched files use Prettier code style!`, tsc, `i18n:check OK: 311 keys`, Vitest `39 passed (39)` |

**What the Playwright suite covers** (projects `mobile-chromium` on Pixel 7 and `desktop-chromium`, against
route mocks):
- **Smoke:** the chooser offers both languages; every scheme page exists in both locales and shows its
  sources; the specimen is absent from the production build.
- **Flows:**
  - the wizard happy path in Tamil and English;
  - ask → answer with citations → SourceDrawer → feedback;
  - the JSON fallback when streaming is off;
  - all 9 AbstainCard reasons;
  - the language switch keeping the page;
  - checklist add, print view and clear;
  - sessionStorage by default and localStorage after opting in.
- **Axe**, 0 serious or critical violations allowed:
  - 9 pages × 2 locales, and the chooser;
  - the wizard question, review and results states;
  - an answer, the open SourceDrawer and an abstain card;
  - the skip link moving focus to `#main`.

**Key screenshots** (all 50 are in `docs/reports/screenshots/`):

| Wizard results, Tamil, 390×844 | Abstain card, English, 390×844 |
|---|---|
| ![Wizard results in Tamil on a 390×844 phone](screenshots/ta-check-results-390x844.jpg) | ![The rule-unclear abstain card in English on a 390×844 phone](screenshots/en-ask-abstain-390x844.jpg) |

| Cited answer, Tamil, 390×844 | Trust page, English, 1280×800 |
|---|---|
| ![A cited answer in Tamil with its source list](screenshots/ta-ask-answer-390x844.jpg) | ![The Trust page with the official test-split results](screenshots/en-trust-1280x800.jpg) |

## 4. Quality
- **Tests:** Python 1144 passed, 1 skipped, coverage 93% (`make check`). Web: Vitest 39 / 39 and Playwright 84 passed, 26 skipped (`make e2e`).
- **Lint / types:** ruff ✅, pyright 0 errors, ESLint ✅ (including no-literals), Prettier ✅, tsc ✅.

### 4.1 First-load JS (gzip, `pnpm run size`)
| route | KB | note |
|---|---|---|
| `/ta/`, `/en/` | 176.6 | budget ≤ 180 (`07` §9 applies it to `/[locale]`) ✅ |
| `/ta/about/` | 176.6 | |
| `/ta/schemes/ignoaps/` | 177.1 | |
| `/ta/schemes/` | 190.0 | |
| `/ta/checklist/` | 190.1 | |
| `/ta/check/` | 208.0 | TanStack Query + next-intl client |
| `/ta/ask/` | 211.0 | was 245.8 before the markdown renderer was lazy-loaded (ADR-041) |

The first build measured 188.9 KB on `/[locale]`. The cause was next-intl's client provider in the root
layout. It is now scoped to the four interactive pages, and shadcn/Radix is not used (ADR-040).

### 4.2 Lighthouse mobile
Lighthouse 12.8.2: default mobile emulation, simulated slow 4G and 4× CPU. Three runs per page against
`scripts/serve-out.mjs` (gzip). Each row shows the median run. Raw JSON is in `var/logs/lighthouse-07/`
(gitignored).

| page | Performance (3 runs) | A11y | Best Pr. | SEO | LCP | TBT | CLS | host benchmark index |
|---|---|---|---|---|---|---|---|---|
| `/ta/` | **79** (79 / 80 / 74) | 100 | 100 | 100 | 3.2 s | 570 ms | 0 | 645–1250 |
| `/en/` | **88** (89 / 83 / 88) | 100 | 100 | 100 | 2.8 s | 320 ms | 0 | 900–949 |
| `/ta/check/` | **80** (61 / 83 / 80) | 100 | 96 | 100 | 3.6 s | 430 ms | 0.036 | 873–990 |
| `/ta/ask/` | **76** (77 / 76 / 52) | 100 | 96 | 100 | 3.9 s | 470 ms | 0.011 | 339–1006 |
| `/ta/schemes/bc-mbc-scholarships/` | **86** (86 / 73 / 87) | 100 | 100 | 100 | 3.2 s | 330 ms | 0.001 | 978–1048 |

**Targets (`07` §9):**
- Accessibility, Best Practices and SEO ≥ 95: met.
- Performance ≥ 90: **not met** in these runs.
- LCP < 2.5 s: not met.

**Why I don't take these scores as the app's real score:**
- **The host was busy.** Memory compression was at 2.5 GB, the Docker WSL VM was running, and Defender
  scanned each fresh build. Lighthouse's CPU benchmark of this machine ranged from 339 to 2152 during the
  day.
- **The score tracks that benchmark.** On one earlier build of `/ta/`, three runs scored 78, 96 and 89 at
  benchmark indices 1029, 1899 and 2132. Main-thread time is mostly React hydration of the page's RSC
  payload; Lighthouse multiplies it by 4.

**What was fixed (ADR-041), found from these runs:**
- 404s on segment prefetches: post-build aliases.
- ₹ pulling about 260 KB of extra font files: Tamil first in the font stack.
- A missing favicon.
- The Ask page's eager markdown renderer: now lazy-loaded.

**What decides the target:**
- Phase 08.7 measures on target-like hardware.
- Phase 09 runs PageSpeed Insights (free) on the live URL; that is the number the release checklist uses.

Remaining ideas, if those runs still miss 90: a smaller RSC payload on scheme pages (the hover quotes
alone are about 13 KB of HTML + payload), and keeping TanStack Query off the wizard's first screen.

## 5. Decisions & deviations
- **ADR-040:** components are hand-written on shadcn token names, without the shadcn/Radix runtime. The
  reason is the 180 KB first-load budget. The next-intl client provider is scoped to the interactive
  pages.
- **ADR-041:** fixes to how the static export is served (segment-prefetch aliases, Tamil-first font
  stack for ₹, favicon, gzip in the local server). Fonts stay `display: swap`, as `07` §9 says:
  `optional` was tried and reverted.
- **Locale through `next/root-params`:** this is the migration next-intl asks for, so it gets no ADR.
- **`e2e/screenshots.spec.ts` is opt-in** (`pnpm run screenshots`): it writes into `docs/`, so it does
  not run in `make e2e` (26 tests skipped there).
- **The Trust page shows the failing verdict-leak row** ("Below target") and "Not measured" for judge
  agreement. Nothing is rounded up.

## 6. Known issues / tech debt
| Issue | Impact | Planned fix (phase) |
|---|---|---|
| Lighthouse Performance < 90 locally; LCP 2.8–3.9 s | Unknown on real phones until measured on the live URL | 08.7 target-like run; 09 PageSpeed Insights; ideas in §4.2 |
| LLM prose can still restate a verdict (Phase 06: 8 of 45 answers) | The badge is always the engine's, but the prose may repeat it | 08.1 (prompt rule + guard patterns) |
| Tamil UI copy was written by Claude | It may read as translated, not native | 🧑 `HUMAN_TASKS.md` #5 |
| Voice input depends on the browser's `ta-IN` support | Hidden where unsupported | none (progressive enhancement) |
| Local trial of Ask / Check needs the API at the same origin (`/api`) | `serve-out.mjs` serves only static files | 09: Caddy serves both under one domain |

## 7. 🧑 Human actions needed
The full list, with commands and times, is in `docs/reports/HUMAN_TASKS.md`. For this phase:
1. **Review all Tamil copy** in `apps/web/messages/ta.json` (311 keys), about 1.5 h (#5).
2. **Try the app on a real low-end Android phone** and note what feels awkward, about 30 min (#6).
3. **Look at the screenshots** in `docs/reports/screenshots/` for palette and Tamil rendering, about
   10 min (#7).

## 8. Changes needing human review
- **Under `rules/` and `eval/golden/`:** no changes in this phase.
- **Generated, do not hand-edit:**
  - `apps/api/openapi.json` (`brace export openapi`) and `src/lib/api/types.gen.ts` (`pnpm run gen:api`);
  - `design-system/brace/MASTER.md` (the skill);
  - `apps/web/content/*.json` (`brace export web-content`).
- **Must NOT be committed:** nothing in the change set. These are all gitignored: `apps/web/{out,.next,test-results}/`,
  `var/`, `eval/{cache,runs}/`. There is no `.env` or large file; the screenshots total 6.3 MB.

## 9. Next phase readiness
- [x] Static export, typed API client and e2e harness for the Phase 08 resilience checks (`/readyz`,
  degraded and sources-only states are already rendered)
- [x] Fix list for 08.1: Phase 06 §6 and §6d (verdict leaks first)
- [ ] Blockers: none. Human tasks run in parallel

## 10. Git: run these yourself
There are two commits, in this order.
- **Phase 06's commit** adds its paths explicitly.
- `docs/DECISIONS.md` goes with Phase 06 because ADR-039 belongs to it. The file also holds ADR-040/041,
  and splitting it would need interactive staging.

**Phase 06** (finish):
```
git status
git add eval/reports/2026-12-14-f6dae3b-test eval/reports/2026-12-14-f6dae3b-dev-smoke eval/reports/latest.json eval/baselines/retrieval.json apps/web/content/eval-latest.json docs/reports/PHASE-06-REPORT.md docs/reports/HUMAN_TASKS.md docs/DECISIONS.md
git commit -m "feat(eval): official test-split run, baselines and Trust page data" -m "Official test split run once (ADR-039): 8 of 10 required gate rows pass; verdict leaks 8/45 fail and go to Phase 08; judge kappa waits for human labels. Exports eval-latest.json and the test retrieval baseline." -m "Phase 06 report: docs/reports/PHASE-06-REPORT.md"
git tag -a phase-06 -m "Phase 06 complete: evaluation"
git push -u origin main --follow-tags
```

**Phase 07:**
```
git status
git add -A
git commit -m "feat(web): bilingual app: wizard, cited Q&A, directory, Trust page" -m "Next.js static export in ta/en: eligibility wizard, cited Q&A with abstain cards, 22 scheme pages, checklist, Trust page; typed API client; axe-clean e2e on mobile and desktop (ADR-040, ADR-041)." -m "Phase 07 report: docs/reports/PHASE-07-REPORT.md"
git tag -a phase-07 -m "Phase 07 complete: bilingual frontend"
git push -u origin main --follow-tags
```
