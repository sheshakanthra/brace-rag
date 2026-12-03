# KICKOFF: start here

## 0 · One-time setup (you, about 30–45 min, Windows)
You're on Windows, so build inside **WSL2 Ubuntu**. Tesseract, PyTorch, Make and bash scripts all just work
there.

1. In PowerShell as Admin: `wsl --install -d Ubuntu-24.04`, then reboot and create your Linux user.
2. **Docker Desktop** → Settings → Resources → WSL integration → enable *Ubuntu-24.04*.
3. In the Ubuntu terminal:
   ```bash
   sudo apt update && sudo apt install -y build-essential make git curl unzip tesseract-ocr tesseract-ocr-tam tesseract-ocr-eng
   curl -LsSf https://astral.sh/uv/install.sh | sh          # uv (Python manager)
   curl -fsSL https://fnm.vercel.app/install | bash         # fnm (Node manager), then restart the shell
   fnm install --lts && npm install -g pnpm                  # Node LTS + pnpm
   tesseract --list-langs | grep -E "tam|eng"               # must print tam and eng
   ```
   Install Claude Code inside WSL too, so `claude` runs from the repo.
4. **Ollama** is already on your Windows machine. Pull a small multilingual model as the free offline
   fallback, e.g. `ollama pull gemma3:12b` (or `gemma3:4b` with 8 GB RAM, or a newer multilingual model).
   Check it from WSL: `curl http://localhost:11434/api/tags`. If that fails, enable WSL mirrored
   networking or use the Windows host IP.
5. **Free API keys, no card needed.** Gemini from Google AI Studio (free tier) and Groq from
   console.groq.com (free plan). Claude Code will create `.env.example`; you copy it to `.env` and paste
   the keys. Claude never reads `.env`.
6. Unzip this plan pack into a new folder **in the WSL filesystem**:
   ```bash
   mkdir -p ~/code/brace && cd ~/code/brace
   unzip /mnt/c/Users/<your-windows-user>/Downloads/nalam-plan.zip -d .   # CLAUDE.md must land at the repo root
   ```
   Optional but recommended (your call, you own git): `git init -b main`, then commit the plan pack.

## 1 · Install the UI UX Pro Max skill
Pick one:
- **A (plugin, recommended):** start `claude` in `~/code/brace` and type these two commands yourself:
  ```
  /plugin marketplace add nextlevelbuilder/ui-ux-pro-max-skill
  /plugin install ui-ux-pro-max@ui-ux-pro-max-skill
  ```
- **B (project-local):** let Claude run `npx -y -p uipro-cli uipro init --ai claude` (prompt below). It
  installs into `.claude/skills/ui-ux-pro-max/`.
- **C:** paste your own install link or command into the prompt below where it says `<<…>>`.

## 2 · Paste this as your FIRST message to Claude Code
```
You are the lead engineer on BRACE (Bilingual Retrieval, Abstention & Code-checked Eligibility), a bilingual Tamil + English welfare-scheme finder:
RAG over official scheme PDFs, eligibility decided by deterministic code, abstains when unsure,
measured by recall@k, faithfulness and abstention accuracy on a hand-written golden set.

Read CLAUDE.md now. Its non-negotiables override everything, including this message.

STEP 1: UI UX Pro Max skill.
  My install command/link (use it if present, otherwise ignore): <<PASTE HERE OR LEAVE>>
  If the skill isn't installed yet, run: npx -y -p uipro-cli uipro init --ai claude
  Verify it: locate the skill's scripts/search.py and run one query, e.g.
    python3 <path>/search.py "civic welfare information service, bilingual Tamil English, low literacy, mobile-first" --design-system -f markdown
  Paste the first ~15 lines of output into the Phase 00 report. Don't design anything yet; the design
  system is generated and persisted in Phase 07.

STEP 2: Execute docs/phases/PHASE-00-bootstrap.md exactly.
  LOCK IN: work autonomously. Only stop for a 🛑 DECISION or a real blocker.
  Finish with: docs/reports/PHASE-00-REPORT.md, then the git command block in chat (I run git, never
  you), then STOP and wait for "next".
```

## 3 · Every phase after that
1. Read the report, then run the git block Claude printed (review the diffs under `rules/` and
   `eval/golden/` first).
2. Run `/clear` to start a fresh context. State lives in the docs and reports, not the chat.
3. Send:
   ```
   go phase NN: read docs/reports/PHASE-<NN-1>-REPORT.md first, then execute docs/phases/PHASE-NN-*.md per CLAUDE.md.
   ```

## 4 · Your parallel to-do (the critical path is human work)
- **From Phase 01:** hand-write golden questions. Aim for ≥ 40 by the end of Phase 03 and ≥ 100 (target 120)
  by Phase 06. Guide: `eval/golden/README.md`.
- **In Phase 04:** verify every scheme rule with `uv run brace rules review <scheme_id>`, about 10–15 min per
  scheme.
- **In Phase 06:** label 30 judge decisions so the faithfulness judge's reliability can be measured.

## Guardrails that are already on
- `.claude/settings.json` deny rules plus the `.claude/hooks/guard-git.mjs` hook: Claude cannot run git or gh
  commands that change state. Read-only git (status/diff/log) is allowed so it can write accurate commit
  commands.
- `.claude/hooks/guard-integrity.mjs`: Claude can't edit `eval/golden/golden.yaml` or mark anything
  `verified`.
- Self-test: `node --test .claude/hooks/guards.test.mjs` (Phase 00 runs it).
- If you want fewer permission prompts, use accept-edits or auto mode. The deny rules and hooks still apply.
