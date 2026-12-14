# Human tasks: BRACE

A running checklist of work that only a person may do: judging, verifying, reviewing Tamil, owning
infrastructure. Claude Code never does these items and does not wait for them; it carries on with
everything else. Tick an item when it is done and note the date.

Last updated: 2026-12-14 (Phase 06 finish / Phase 07).

| # | Task | Why | Where / exact command | Time | Blocks | Status |
|---|---|---|---|---|---|---|
| 1 | **Label the judge-audit sample** | The ship gate needs judge κ vs human ≥ 0.60. Only a person may label. If the judge's "supported" calls hold everywhere, κ is undefined and raw agreement is reported. | Copy `eval/judge_audit/sample-2026-12-09.csv` to `labels-2026-12-09.csv` and fill `human_label` (see `eval/judge_audit/README.md`). Then: `uv run brace eval judge-agreement eval/judge_audit/labels-2026-12-09.csv` | 45 min | Gate row "Judge κ" (Phase 06/09) | ⬜ |
| 2 | **Fix the 7 golden errata in `golden.yaml`** | The headline metrics exclude q047, q055, q056 (dev) and the 4 test items in `eval/golden/errata.yaml`. Fixing them in the golden set brings them back into scoring. | Edit `eval/golden/golden.yaml` using the corrections in `errata.yaml`, then delete those entries from `errata.yaml`. Run `uv run brace golden validate` | 30 min | Nothing (the errata are scored apart) | ⬜ |
| 3 | **Write 5 more cross-lingual golden items** (15 / 20) | Phase 06 DoD 1 wants ≥ 20 cross-lingual items. Claude may not write golden questions. | `eval/golden/golden.yaml`. Suggestions in `docs/reports/PHASE-06-REPORT.md` §6b (nfbs, tn-unmarried-women-pension, fishing-ban-relief/magalir-urimai-thittam, cmchis documents, pm-kisan) | 1 h | Nothing | ⬜ |
| 4 | **Decide: is a general rule given for "can my X get it?" a verdict leak?** | q019 / q028 were flagged by the v1 leak judge; v2 (ADR-036) says general conditions are not a leak. Confirm the rule. | Read q019/q028 in the official `answers.md` (path in the Phase 06 report §Ship gate) | 10 min | Nothing | ⬜ |
| 5 | **Review all Tamil copy** | Bilingual parity is a non-negotiable; Tamil strings were written by Claude and need a native reader. | `apps/web/messages/ta.json` (311 keys); Tamil rule text in `apps/web/content/schemes.json` comes from verified rules | 1.5 h | Public launch (Phase 09) | ⬜ |
| 6 | **Try the app on a real low-end Android phone** | Phase 07 🧑: Lighthouse simulates a mid-range phone; a real device shows font, tap and keyboard problems. | `cd apps/web && pnpm build && node scripts/serve-out.mjs`, then open `http://<pc-ip>:4173/ta/` on the phone (the server listens on 127.0.0.1; use `PORT` + a LAN-bound proxy or the deployed site after Phase 09). Note what feels awkward. | 30 min | Nothing | ⬜ |
| 7 | **Check the palette and Tamil font rendering by eye** | Contrast is measured (`design-system/OVERRIDES.md`), but taste and Tamil glyph rendering need a person. | `docs/reports/screenshots/` (Phase 07) | 10 min | Nothing | ⬜ |
| 8 | **Oracle Always Free account + A1 VM** (2 OCPU / 12 GB) | Hosting for v1 (no paid services). Account creation needs your identity and card check. | Follow `docs/RUNBOOK.md` (written in Phase 09) | 1 h | Phase 09 live deploy | ⬜ |
| 9 | **Create the DuckDNS subdomain** (D5 decided: DuckDNS) | Free domain for TLS via Caddy. | duckdns.org → sign in → add `<name>`, point it at the VM's public IP; put the name and token in `deploy/.env` on the server | 10 min | Phase 09 live deploy | ⬜ |
| 10 | **Copy `deploy/.env` to the server, deploy, smoke** | Secrets never pass through Claude. | `make deploy HOST=ubuntu@<ip>` then `make smoke URL=https://<name>.duckdns.org` | 30 min | Phase 09 DoD 1 | ⬜ |
| 11 | **Commit, tag and push each phase** | Git belongs to you. | The git block at the end of each phase report | 2 min each | - | ⬜ |
