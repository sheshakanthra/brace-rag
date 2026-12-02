# 07 · UI/UX Brief (input for UI UX Pro Max, Phase 07)

## 1. Design goals
**Trust · Clarity · Warmth · Speed.** The UI must work for a 67-year-old reading slowly in Tamil on a
cheap Android phone, and for an e-Sevai operator helping 20 people a day.
**Never look official:** no emblems, seals, government logos or "gov" styling.

## 2. Using UI UX Pro Max (how Claude runs it in Phase 07)
1. Read the skill's `SKILL.md` first, for the exact flags and the stack guidance for Next.js + Tailwind +
   shadcn.
2. Generate and **persist** the design system:
   ```bash
   python3 <skill>/scripts/search.py "civic welfare information service, bilingual Tamil English, low literacy older users and helpers, mobile-first Android, trustworthy warm calm, accessible" --design-system --persist -p "Nalam"
   ```
3. Run domain lookups as needed: style, color, typography (must cover Tamil), UX guidelines for forms,
   wizards and chat, and small charts for the Trust page.
4. Write `design-system/OVERRIDES.md`, which records where **project constraints (§3) beat the skill's
   suggestions**, and why.
5. Map tokens to CSS variables in `apps/web/src/styles/tokens.css` and to the Tailwind v4 `@theme`, then
   theme shadcn/ui from them.

## 3. Hard constraints (these win over any generated suggestion)
- **Tamil typography:**
  - A font with full Tamil coverage (default **Noto Sans Tamil** paired with Noto Sans or Inter; another
    pairing is fine if it covers Tamil, is OFL and passes the specimen test).
  - Tamil body ≥ 17px (English 16px), line-height ≥ 1.6, no letter-spacing on Tamil, no all-caps.
  - `lang="ta"` on Tamil nodes.
  - Specimen test: render the longest Tamil strings (verdict labels, buttons) at 360px width with no
    clipping or truncation.
- **Colour:** a neutral civic palette (deep blue or teal + warm neutrals, one accent). **Avoid
  combinations associated with political parties in Tamil Nadu**; check before locking the palette.
  Verdict colours never stand alone: always icon + text.
- **No heavy effects:** no glassmorphism, no parallax, no autoplay. Low-end GPUs and data costs matter.
- **No dark patterns:** no fake urgency or nagging. Sensitive questions are optional and explain why they
  are asked.
- **Disclaimer visible:** footer on every page, and a line on every result card.

## 4. Voice and copy
- Plain, warm, respectful. Short sentences, address the user directly, explain any jargon once.
- **Verdict labels** (from engine data only):
  | Verdict | English | தமிழ் |
  |---|---|---|
  | ELIGIBLE | Eligible as per the rules | விதிகளின்படி தகுதி உள்ளது |
  | UNKNOWN | Maybe: need a few details | மேலும் விவரம் தேவை |
  | NOT_ELIGIBLE | Not eligible as per the rules | விதிகளின்படி தகுதி இல்லை |
- **Result framing:** "Based on the details you gave…" / "நீங்கள் கொடுத்த விவரங்களின்படி…". The
  department makes the final decision.
- **Progress stages** (ask):
  | English | தமிழ் |
  |---|---|
  | Understanding… | புரிந்துகொள்கிறேன்… |
  | Searching documents… | ஆவணங்களில் தேடுகிறேன்… |
  | Checking eligibility… | தகுதியைச் சரிபார்க்கிறேன்… |
  | Verifying the answer… | பதிலைச் சரிபார்க்கிறேன்… |
- **Tamil copy** is written natively, not translated word for word, and reviewed by a Tamil speaker
  (🧑 Phase 07).

## 5. Information architecture
```
/                      bilingual language chooser (remembers choice)
/[locale]              home: two big CTAs (Check eligibility · Ask a question), how it works, trust strip
/[locale]/check        eligibility wizard → results (Eligible / Maybe / Not eligible)
/[locale]/ask          Q&A with citations, abstention cards, follow-ups
/[locale]/schemes      directory: search (TA/EN/Tanglish), filters (who it's for, central/state)
/[locale]/schemes/[id] scheme detail: benefit, eligibility (rendered rules), documents, how to apply, sources
/[locale]/checklist    printable checklist of chosen schemes + documents + where to apply
/[locale]/about        Trust: metrics vs targets, methodology, golden set story, limitations, versions
/[locale]/privacy      plain-language privacy notice
```

## 6. Key flows
**Wizard (`/check`)**
- One question per screen on mobile, with a progress hint ("3 of about 6").
- Back, and **"Skip / I don't know"** are always available. A skipped fact stays unknown and the scheme
  stays Maybe.
- Questions come from `next_questions` (adaptive, ≤ 3 per round). Each question has a one-line "why we
  ask".
- **Income:** a monthly/annual toggle with a live conversion ("₹10,000 per month = ₹1,20,000 per year")
  and a confirmation.
- **Age:** age, or date of birth as three large selects (day / month / year). No tiny calendar pickers.
- **Review screen:** all facts as editable chips, then the results.
- **Results:** three groups with counts. Each card shows the verdict badge (icon + text), the scheme name
  in TA and EN, one-line benefit, "Why?" (reasons with `[n]`), "What to bring", and "Add to checklist".

**Ask (`/ask`)**
- Composer with example placeholders, suggested question chips, and a mic button (only if the Web Speech
  API is supported).
- Progress stages (SSE, or a single JSON fallback).
- Answer card: sanitized markdown with `[n]` chips, `facts_used` chips (editable), per-scheme verdict
  badges from engine data, follow-up chips, 👍/👎, "Read aloud" (if supported).
- **AbstainCard** per reason code (A1–A8, D1): icon, plain title, what's missing or why, and next steps
  (answer these questions / official office / sources-only list).
- **SourceDrawer:** title (TA/EN), date, page, highlighted quote, "Open official PDF (page N)".

## 7. Component inventory
`LanguageSwitch`, `DisclaimerBar`, `VerdictBadge`, `SchemeCard`, `ReasonList`, `CitationChip`,
`SourceDrawer`, `WizardStep`, `FactChip`, `IncomeInput`, `DobInput`, `ResultGroups`, `AskComposer`,
`ProgressStages`, `AnswerCard`, `AbstainCard`, `FollowupChips`, `FeedbackButtons`, `ChecklistView`
(print CSS), `SchemeFilters`, `TrustMetrics`, `DegradedBanner`, `OfflineBanner`, `ClearDataButton`,
`ReadAloudButton`, `MicButton`.
**States** for every data component: loading (skeleton or progress stages), empty, error (retry), abstain
(not an error), degraded (sources-only), offline.

## 8. Accessibility (WCAG 2.2 AA): DoD in Phase 07
- Full keyboard path; visible focus ring; skip link; logical headings; landmarks.
- Contrast ≥ 4.5:1 (text) and 3:1 (UI). Touch targets ≥ 44×44px. Text scales to 200% without loss.
- `prefers-reduced-motion`. No information conveyed by colour alone.
- Screen reader: verdict badges announce text; progress stages use `aria-live="polite"`.
- Playwright + axe on every page in both locales: 0 serious or critical violations.

## 9. Performance budgets
- First-load JS ≤ 180 KB gzip on `/[locale]`; LCP < 2.5 s on Moto-G-class over 4G (Lighthouse mobile).
- Lighthouse mobile: Performance ≥ 90, Accessibility ≥ 95, Best Practices ≥ 95, SEO ≥ 95 (static pages).
- Fonts are self-hosted via `next/font`, subset, `display: swap`. No third-party scripts.

## 10. Devices and screenshots
Test at 360×640 (Android), 390×844 (iPhone), 768×1024 (tablet) and 1280×800 (desktop). Save screenshots
for each locale and key page in `docs/reports/screenshots/` (Phase 07 DoD).

## 11. Print (checklist)
Use A4 portrait, black-on-white, scheme name in both languages, the document list with ☐ boxes, where to
apply, and source dates. The disclaimer goes in the footer. No navigation chrome.
