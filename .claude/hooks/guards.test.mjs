// Run: node --test .claude/hooks/guards.test.mjs   (Phase 00 runs this to prove the guardrails work)
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { analyze } from "./guard-git.mjs";
import { decide } from "./guard-integrity.mjs";

const BLOCK = [
  "git commit -m 'x'",
  "git add -A",
  "git push origin main",
  "git -C . push origin main",
  "git -c core.fsmonitor=evil status",
  "cd apps && git commit -am wip",
  "uv run pytest && git add . && git commit -m done",
  "bash -c \"git push\"",
  "sh -lc 'git tag v1'",
  "echo \"$(git stash)\"",
  "FOO=1 git reset --hard",
  "sudo git checkout -b x",
  "timeout 10 git pull",
  "find . -name '*.py' -exec git add {} ;",
  "find . -name '*.py' -exec git add {} \\;",
  "git branch feature-x",
  "git init -b main",
  "git config user.name bot",
  "gh pr create --fill",
  "/usr/bin/git commit -m x",
  "git remote add origin https://example.com/x.git",
  // Redirections must not hide or neutralize a state-changing command.
  "git commit -m x 2>&1",
  "git push origin main > /dev/null 2>&1",
  "git >out.txt commit -m x",
  "2>/dev/null git add -A",
  "git add . < /dev/null",
  "git commit -F - <<< 'msg'",
  "git commit -F - <<EOF",
  "git remote -v 2>&1 && git push",
  "git remote add origin x 2>&1",
  "git status &> s.txt; git reset --hard",
  "git status >& s.txt; git stash",
  "diff <(git log) <(git stash)",
  "cat >(git commit -m x)",
];
const ALLOW = [
  "git status",
  "git status --porcelain",
  "git diff --stat",
  "git log --oneline -5",
  "git show HEAD --stat",
  "git rev-parse --abbrev-ref HEAD",
  "git remote -v",
  "git --version",
  "uv run pytest -q",
  "make check",
  "pnpm --dir apps/web build",
  "grep -rn 'commit' docs/",
  "echo done",
  // Redirections on read-only git (Phase 00 false positive: `git remote -v 2>&1` was blocked).
  "git remote -v 2>&1",
  "git remote -v 2>&1 | head -5",
  "git status --porcelain > status.txt",
  "git status --porcelain >> status.txt",
  "git diff --stat 2>/dev/null",
  "git log --oneline -5 </dev/null",
  "git log --oneline &> log.txt",
  "git branch --show-current 2>&1",
  "git remote -v >&2",
  "git diff --stat 1>out.txt 2>err.txt",
  "git rev-parse --short HEAD 2>&-",
  "git show HEAD:README.md > /tmp/readme.md 2>&1",
];

for (const cmd of BLOCK) test(`blocks: ${cmd}`, () => assert.ok(analyze(cmd), cmd));
for (const cmd of ALLOW) test(`allows: ${cmd}`, () => assert.equal(analyze(cmd), null, cmd));

test("integrity guard", () => {
  const dir = mkdtempSync(path.join(tmpdir(), "brace-"));
  mkdirSync(path.join(dir, "rules/schemes"), { recursive: true });
  const verified = path.join(dir, "rules/schemes/x.yaml");
  writeFileSync(verified, "scheme_id: x\nstatus: verified\nverified_by: Human\n");
  const draft = path.join(dir, "rules/schemes/y.yaml");
  writeFileSync(draft, "scheme_id: y\nstatus: draft\nverified_by: null\n");
  const d = (tool_name, tool_input) => decide({ tool_name, tool_input }, dir);

  assert.ok(d("Write", { file_path: path.join(dir, "eval/golden/golden.yaml"), content: "- id: q1" }));
  assert.ok(d("Edit", { file_path: draft, old_string: "status: draft", new_string: "status: verified" }));
  assert.ok(d("Edit", { file_path: draft, old_string: "verified_by: null", new_string: "verified_by: Claude" }));
  assert.ok(d("Edit", { file_path: verified, old_string: "scheme_id: x", new_string: "scheme_id: z" }));
  assert.equal(d("Edit", { file_path: verified, old_string: "status: verified", new_string: "status: draft" }), null);
  assert.equal(d("Edit", { file_path: draft, old_string: "scheme_id: y", new_string: "scheme_id: y2" }), null);
  assert.equal(d("Write", { file_path: path.join(dir, "rules/schemes/new.yaml"), content: "status: draft\nverified_by: null\n" }), null);
  assert.equal(d("Write", { file_path: path.join(dir, "eval/golden/golden.template.yaml"), content: "items: []" }), null);
  assert.equal(d("Write", { file_path: path.join(dir, "apps/api/main.py"), content: "status: verified" }), null);
});

test("settings deny the human-only CLI commands (BRACE rename, ADR-015)", () => {
  const settingsPath = new URL("../settings.json", import.meta.url);
  const { permissions } = JSON.parse(readFileSync(settingsPath, "utf8"));
  for (const rule of [
    "Bash(uv run brace rules review *)",
    "Bash(brace rules review *)",
    "Bash(uv run brace golden accept *)",
    "Bash(brace golden accept *)",
  ]) {
    assert.ok(permissions.deny.includes(rule), `missing deny rule: ${rule}`);
  }
  const stale = [...permissions.allow, ...permissions.deny].filter((r) => /nalam/i.test(r));
  assert.deepEqual(stale, [], "pre-rename `nalam` rules left in settings.json");
  assert.ok(!permissions.allow.some((r) => /rules review|golden accept/.test(r)), "human-only command allowed");
});
