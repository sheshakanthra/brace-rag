#!/usr/bin/env node
// PreToolUse guard for Write / Edit / MultiEdit.
// Policy: humans own the ground truth.
//  1. eval/golden/golden.yaml (hand-written questions) and eval/judge_audit/*labels* are human-only files.
//  2. Claude never introduces a "verified" marker (status: verified, verified: true, verified_by/on: <value>)
//     in rules/ or eval/.
//  3. A rule file that is already `status: verified` can only be changed after an explicit demotion edit
//     (status: verified -> draft), which the human then re-verifies with `uv run nalam rules review <id>`.
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";

const VERIFIED_MARKER =
  /(^|\n)[ \t-]*(status[ \t]*:[ \t]*["']?verified\b|verified[ \t]*:[ \t]*["']?(true|yes)\b|verified_(by|on)[ \t]*:[ \t]*(?!null\b|~|""|''|\n|$)\S)/i;
const IS_VERIFIED_FILE = /^[ \t]*status[ \t]*:[ \t]*["']?verified\b/m;

function toRel(filePath, projectDir) {
  const abs = path.isAbsolute(filePath) ? filePath : path.resolve(projectDir, filePath);
  return { abs, rel: path.relative(projectDir, abs).split(path.sep).join("/") };
}

function decide(input, projectDir) {
  const tool = input?.tool_name ?? "";
  const ti = input?.tool_input ?? {};
  const filePath = ti.file_path ?? ti.notebook_path ?? "";
  if (!filePath) return null;
  const { abs, rel } = toRel(filePath, projectDir);

  if (/^eval\/golden\/golden\.ya?ml$/.test(rel) || /^eval\/judge_audit\/.*labels.*$/.test(rel)) {
    return `${rel} is written by the human only (hand-written golden set / human labels). Build tooling around it instead: validators, stats, suggestion files in eval/golden/suggestions/.`;
  }

  const newTexts = [ti.content, ti.new_string, ...(Array.isArray(ti.edits) ? ti.edits.map((e) => e?.new_string) : [])]
    .filter((t) => typeof t === "string");
  const oldTexts = [ti.old_string, ...(Array.isArray(ti.edits) ? ti.edits.map((e) => e?.old_string) : [])]
    .filter((t) => typeof t === "string");

  if (/^(rules|eval)\//.test(rel) && newTexts.some((t) => VERIFIED_MARKER.test(t))) {
    return `only the human reviewer can mark items verified (found a verified marker in your edit to ${rel}). Leave status: draft; the human runs \`uv run nalam rules review <scheme_id>\` in their own terminal.`;
  }

  if (/^rules\/schemes\/[^/]+\.ya?ml$/.test(rel) && existsSync(abs)) {
    let current = "";
    try { current = readFileSync(abs, "utf8"); } catch { current = ""; }
    if (IS_VERIFIED_FILE.test(current)) {
      const demotes =
        oldTexts.some((t) => /status[ \t]*:[ \t]*["']?verified/i.test(t)) &&
        newTexts.some((t) => /status[ \t]*:[ \t]*["']?draft/i.test(t));
      const rewritesAsDraft = tool === "Write" && newTexts.some((t) => /^[ \t]*status[ \t]*:[ \t]*["']?draft\b/m.test(t));
      if (!demotes && !rewritesAsDraft) {
        return `${rel} is human-verified. To change it, first make a separate edit that sets status: verified -> draft (it then needs re-verification), and list it in the phase report.`;
      }
    }
  }
  return null;
}

export { decide };

const isMain = process.argv[1] && import.meta.url.endsWith(process.argv[1].split(/[\\/]/).pop());
if (isMain) {
  let input;
  try {
    input = JSON.parse(readFileSync(0, "utf8"));
  } catch {
    process.stderr.write("guard-integrity: could not parse hook input; allowing.\n");
    process.exit(0);
  }
  const projectDir = process.env.CLAUDE_PROJECT_DIR || input?.cwd || process.cwd();
  const reason = decide(input, projectDir);
  if (reason) {
    process.stderr.write(`BLOCKED by .claude/hooks/guard-integrity.mjs: ${reason}\n`);
    process.exit(2);
  }
  process.exit(0);
}
