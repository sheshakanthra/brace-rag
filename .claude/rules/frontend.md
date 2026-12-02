---
paths:
  - "apps/web/**"
---

# Frontend rules (apps/web)

Brief: `docs/07-UI-UX.md`. Design tokens come from the UI UX Pro Max design system persisted in Phase 07
(`design-system/`). Read it before writing UI.

- **No hard-coded user-facing strings.** Everything goes through next-intl (`messages/ta.json` and
  `messages/en.json`). `pnpm run i18n:check` must pass: same keys in both files, no empty values.
- **Tamil typography:** set `lang="ta"` on Tamil content, base font size ≥ 17px for Tamil, line-height
  ≥ 1.6, never fixed-width buttons or truncated Tamil labels. Test every component with the longer Tamil
  string.
- **Render verdicts from data.** The Eligible / Maybe / Not eligible badges are driven by the engine's
  `verdict` field. Never parse LLM prose to decide a badge.
- **Render answers safely:** `react-markdown` + `rehype-sanitize`, no raw HTML, citations as `[n]` chips
  that open the SourceDrawer.
- **Abstention is a first-class state** with its own component (`AbstainCard`) showing the reason and the
  next step. It is not an error toast.
- **Accessibility, WCAG 2.2 AA:** keyboard path for every flow, visible focus, targets ≥ 44px,
  contrast ≥ 4.5:1, `prefers-reduced-motion`, and axe checks in Playwright with zero serious or critical
  violations.
- **Never use government emblems, state seals or department logos.** Keep the "Unofficial, information
  only" notice visible in the footer and on every result.
- **Static export** (`output: 'export'`): no server actions, no middleware, no API routes. Data comes from
  FastAPI via `NEXT_PUBLIC_API_BASE`.
- **Privacy:** wizard answers stay in `sessionStorage` unless the user opts into "Remember on this device"
  (`localStorage`). Provide a "Clear my data" button. No third-party trackers, and fonts are self-hosted via
  next/font.
- **Performance:** first-load JS ≤ 180 KB gzip on `/[locale]`, Lighthouse mobile Performance ≥ 90 and
  Accessibility ≥ 95.
