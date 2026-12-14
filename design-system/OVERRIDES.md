# BRACE design system: overrides

The UI UX Pro Max design system was generated on 2026-12-14 with the exact query from
`docs/07-UI-UX.md` §2 and persisted to `design-system/brace/MASTER.md`:

```
python <skill>/scripts/search.py "civic welfare information service, bilingual Tamil English, low literacy older users and helpers, mobile-first Android, trustworthy warm calm, accessible" --design-system --persist -p "BRACE"
```

Domain lookups run afterwards: `--domain color "government public service trustworthy teal calm"`,
`--domain typography "tamil indic multilingual noto"`, `--domain ux "form wizard multi-step chat loading"`.

The hard constraints in `docs/07-UI-UX.md` §3 win over the generated suggestions. This file records
every place where they did, and why. Tokens live in `apps/web/src/styles/tokens.css`.

## Kept from MASTER.md
- **Style "Accessible & Ethical":** high contrast, large text, visible 3 px focus rings, skip link,
  44 x 44 px targets, reduced motion. This is the right style for older readers on cheap phones.
- **Anti-patterns:** no playful design, no purple/pink "AI" gradients.
- **UX lookups:** a step indicator for the wizard, visible labels (never placeholder-only), loading
  feedback within 300 ms (progress stages), errors next to the field.

## Overridden
| Generated | Used instead | Why |
|---|---|---|
| Primary `#DC2626` red, secondary `#F87171`, accent `#A16207` gold, background `#FEF2F2` pink | Deep teal `#0E5A61` primary, warm paper `#FBF8F3` background, ink `#1B2530` text, one clay accent `#9A4A1F` | §3: a neutral civic palette (deep blue or teal + warm neutrals, one accent) and **no colours tied to Tamil Nadu political parties**. Red, red + black, red + yellow/gold and saffron + green are all party colours in Tamil Nadu. Teal, warm neutrals and a brown clay accent are not. |
| Verdict colours not specified | Eligible green `#14532D` on `#DCFCE7`; Maybe deep blue `#1E3A8A` on `#E0E7FF`; Not eligible slate `#374151` on `#EEF0F3` | Maybe avoids amber/yellow (a party colour, and it reads as a warning). Not eligible is a calm neutral, not an alarming red: the person is told what the rules say, not scolded. Each badge always has an icon and text (§3: colour never stands alone). |
| Roboto for headings and body | Noto Sans Tamil + Noto Sans, self-hosted with `next/font` | §3: Roboto has no Tamil glyphs. Noto Sans Tamil is OFL, covers Tamil fully and pairs with Noto Sans by design. |
| Body 16 px for every language | English 16 px; Tamil at least 17 px, line-height 1.7, no letter-spacing, no all-caps | §3 Tamil typography. Tamil conjuncts and vowel signs need the extra size and line height. |
| Google Fonts `@import` | `next/font/google` at build time, subset, `display: swap` | §9: no third-party requests at runtime. |
| "Bento Grid Showcase" landing pattern, floating action button | One column on mobile: two large CTAs, "how it works" in three steps, a trust strip | The audience reads slowly; a grid of many cards adds scanning cost. A FAB hides the primary action behind an icon. |
| "Glass" card backgrounds | Flat white cards with a 1 px warm border | §3: no glassmorphism (low-end GPUs). |
| Dark mode "full" | Light only in v1 | Not required by `07`; every pair below is measured for light mode only. Recorded so nobody assumes dark mode was checked. |
| shadcn/ui components themed from tokens | Token names follow shadcn's (`--background`, `--foreground`, `--primary`, `--muted`, `--border`, `--ring`), but components are hand-written with native elements (`<dialog>`, `<details>`, radio groups) | ADR-040: the first-load JS budget (180 KB gzip) and the Radix runtime. shadcn components can still be dropped in later and will pick up the theme. |

## Measured contrast (WCAG 2.x ratio, light mode)
Computed with the relative-luminance formula on 2026-12-14.

| Pair | Ratio | Needs |
|---|---|---|
| Text `#1B2530` on background `#FBF8F3` | 14.64 | 4.5 |
| Muted text `#4A5662` on background | 7.08 | 4.5 |
| Muted text on muted surface `#F3EEE6` | 6.50 | 4.5 |
| White on primary `#0E5A61` | 7.91 | 4.5 |
| Primary as text on background | 7.47 | 4.5 |
| Primary on primary-soft `#E3F1F1` | 6.83 | 4.5 |
| Accent `#9A4A1F` on background | 5.88 | 4.5 |
| Focus ring `#1F4E9C` on background | 7.54 | 3 |
| Eligible badge | 8.30 | 4.5 |
| Maybe badge | 8.41 | 4.5 |
| Not-eligible badge | 9.03 | 4.5 |
| Error `#B42318` on background | 6.21 | 4.5 |
| Input border `#8C8375` on background | 3.53 | 3 (UI) |

## 🧑 To review
- A Tamil speaker should confirm the palette carries no party association we missed (HUMAN_TASKS.md).
