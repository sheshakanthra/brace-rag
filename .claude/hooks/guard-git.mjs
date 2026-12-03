#!/usr/bin/env node
// PreToolUse guard for the Bash tool.
// Policy: the HUMAN controls git. Claude may run read-only git only (status/diff/log/show/...).
// Any git command that changes state, any `git -c ...` (can execute programs), and any `gh` command
// is blocked with exit code 2. stderr is shown to Claude as the reason.
// Defense in depth with the deny rules in .claude/settings.json (which miss forms like `git -C . push`).
import { readFileSync } from "node:fs";

const READ_ONLY = new Set([
  "status", "diff", "log", "show", "blame", "rev-parse", "ls-files", "ls-tree", "cat-file",
  "describe", "shortlog", "grep", "check-ignore", "version", "help", "whatchanged",
]);
const BRANCH_LIST_FLAGS = new Set([
  "--show-current", "--list", "-l", "-a", "--all", "-r", "--remotes", "-v", "-vv", "--no-color",
]);
const WRAPPERS = new Set([
  "sudo", "env", "time", "nice", "nohup", "command", "exec", "builtin", "timeout", "xargs", "stdbuf",
  "watch", "then", "do", "else", "elif", "if", "while", "until", "!",
]);
const SHELLS = new Set(["bash", "sh", "zsh", "dash", "ksh", "fish"]);

// Redirection operators, longest first. `>&` / `<&` may carry an inline fd target (`2>&1`, `>&-`).
const REDIR_OPS = ["&>>", "<<<", "<<-", "&>", ">>", ">|", ">&", "<&", "<<", "<>", ">", "<"];

// Tokens: {type: "word"}, {type: "sep"} (ends a simple command) and {type: "redir"} (a redirection,
// e.g. `2>&1`, `> out.txt`, `<<EOF`). Redirections are not argv in bash, so analyze() skips them; the word
// right after a redirection without an inline target is its target and is dropped too.
function tokenize(s) {
  const tokens = [];
  let cur = "";
  let has = false;
  let quoted = false;
  let inS = false;
  let inD = false;
  const push = () => {
    if (has) tokens.push({ type: "word", value: cur });
    cur = "";
    has = false;
    quoted = false;
  };
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (inS) { if (c === "'") inS = false; else cur += c; continue; }
    if (inD) {
      if (c === "\\" && i + 1 < s.length) { cur += s[++i]; continue; }
      if (c === '"') inD = false; else cur += c;
      continue;
    }
    if (c === "'") { inS = true; has = true; quoted = true; continue; }
    if (c === '"') { inD = true; has = true; quoted = true; continue; }
    if (c === "\\" && i + 1 < s.length) { cur += s[++i]; has = true; quoted = true; continue; }
    // Redirection (but not process substitution `<(...)` / `>(...)`, which must still be analyzed).
    const op = REDIR_OPS.find((o) => s.startsWith(o, i));
    if (op && s[i + op.length] !== "(") {
      if (has && !quoted && /^\d+$/.test(cur)) { cur = ""; has = false; } // fd prefix: `2>`
      else push();
      i += op.length;
      let inline = false;
      if (op === ">&" || op === "<&") {
        const m = /^(\d+-?|-)/.exec(s.slice(i));
        if (m) { i += m[0].length; inline = true; }
      }
      tokens.push({ type: "redir", value: op, needsTarget: !inline });
      i--;
      continue;
    }
    const two = s.slice(i, i + 2);
    if (["&&", "||", "$(", "|&", ";;"].includes(two)) { push(); tokens.push({ type: "sep", value: two }); i++; continue; }
    if (";|&\n()`{}".includes(c)) { push(); tokens.push({ type: "sep", value: c }); continue; }
    if (/\s/.test(c)) { push(); continue; }
    cur += c;
    has = true;
  }
  push();
  // Fold each redirection's target word into the redirection token.
  const out = [];
  for (let i = 0; i < tokens.length; i++) {
    const t = tokens[i];
    if (t.type === "redir" && t.needsTarget && tokens[i + 1]?.type === "word") i++;
    out.push(t.type === "redir" ? { type: "redir", value: t.value } : t);
  }
  return out;
}

function base(word) {
  return word.split(/[\\/]/).pop().replace(/\.exe$/i, "").toLowerCase();
}

// Returns a reason string if the git invocation must be blocked, otherwise null.
function checkGit(args) {
  let i = 0;
  while (i < args.length) {
    const a = args[i];
    if (a === "-c" || a.startsWith("--config-env")) {
      return "`git -c` / `--config-env` can run arbitrary programs";
    }
    if (["-C", "--git-dir", "--work-tree", "--namespace"].includes(a)) { i += 2; continue; }
    if (a.startsWith("-")) { i++; continue; }
    break;
  }
  const sub = args[i];
  const rest = args.slice(i + 1);
  if (sub === undefined) return null; // bare `git`, `git --version`, `git --help`
  if (READ_ONLY.has(sub)) return null;
  const ok = (() => {
    switch (sub) {
      case "branch": return rest.every((r) => BRANCH_LIST_FLAGS.has(r));
      case "tag": return rest.every((r) => ["-l", "--list"].includes(r) || /^-n\d*$/.test(r));
      case "remote": return rest.length === 0 || rest.every((r) => r === "-v" || r === "--verbose") || ["show", "get-url"].includes(rest[0]);
      case "stash": return ["list", "show"].includes(rest[0]);
      case "config": return ["--get", "--get-all", "--get-regexp", "--list", "-l", "get", "list"].includes(rest[0]);
      case "worktree": return rest[0] === "list";
      case "submodule": return rest[0] === "status";
      default: return false;
    }
  })();
  return ok ? null : `\`git ${sub}\` changes repository state`;
}

function analyze(command, depth = 0) {
  if (depth > 4 || !command) return null;
  // Command substitutions hide commands inside quotes: analyze them separately.
  for (const m of command.matchAll(/\$\(([^()]*)\)|`([^`]*)`/g)) {
    const r = analyze(m[1] ?? m[2], depth + 1);
    if (r) return r;
  }
  const tokens = tokenize(command);
  let atCmd = true;
  for (let i = 0; i < tokens.length; i++) {
    const t = tokens[i];
    if (t.type === "sep") { atCmd = true; continue; }
    if (!atCmd) continue;
    let j = i;
    while (j < tokens.length && tokens[j].type !== "sep") {
      if (tokens[j].type === "redir") { j++; continue; } // leading `2>/dev/null git ...`
      const w = tokens[j].value;
      if (/^[A-Za-z_][A-Za-z0-9_]*=/.test(w)) { j++; continue; } // VAR=value prefix
      if (WRAPPERS.has(base(w))) {
        j++;
        while (j < tokens.length && tokens[j].type === "word" && (tokens[j].value.startsWith("-") || /^\d+(\.\d+)?[smhd]?$/.test(tokens[j].value))) j++;
        continue;
      }
      break;
    }
    atCmd = false;
    if (j >= tokens.length || tokens[j].type !== "word") { i = j - 1; continue; }
    const prog = base(tokens[j].value);
    const args = [];
    let k = j + 1;
    for (; k < tokens.length && tokens[k].type !== "sep"; k++) {
      if (tokens[k].type === "word") args.push(tokens[k].value);
    }
    // `find ... -exec git commit ... \;` (and -execdir / -ok)
    const ei = args.findIndex((a, idx) => ["-exec", "-execdir", "-ok", "-okdir"].includes(a) && base(args[idx + 1] ?? "") === "git");
    if (ei >= 0) {
      const gitArgs = [];
      for (let m = ei + 2; m < args.length && ![";", "+"].includes(args[m]); m++) gitArgs.push(args[m]);
      const r = checkGit(gitArgs);
      if (r) return r;
    }
    if (prog === "git") {
      const r = checkGit(args);
      if (r) return r;
    } else if (prog === "gh" || prog === "hub") {
      return `\`${prog}\` (GitHub CLI) is human-only in this project`;
    } else if (SHELLS.has(prog)) {
      const ci = args.findIndex((a) => /^-[a-zA-Z]*c[a-zA-Z]*$/.test(a));
      if (ci >= 0 && args[ci + 1]) {
        const r = analyze(args[ci + 1], depth + 1);
        if (r) return r;
      }
    } else if (prog === "eval") {
      const r = analyze(args.join(" "), depth + 1);
      if (r) return r;
    }
    i = k - 1;
  }
  return null;
}

export { analyze };

const isMain = process.argv[1] && import.meta.url.endsWith(process.argv[1].split(/[\\/]/).pop());
if (isMain) {
  let input;
  try {
    input = JSON.parse(readFileSync(0, "utf8"));
  } catch {
    process.stderr.write("guard-git: could not parse hook input; allowing.\n");
    process.exit(0);
  }
  const command = input?.tool_input?.command ?? "";
  const reason = analyze(command);
  if (reason) {
    process.stderr.write(
      `BLOCKED by .claude/hooks/guard-git.mjs: ${reason}.\n` +
      "Git is controlled by the human in this project. Do NOT retry another way.\n" +
      "Put the command in the phase report's git command block instead (see CLAUDE.md).\n" +
      "Allowed: read-only git (status, diff, log, show, rev-parse, ls-files, remote -v).\n" +
      "If this was a false positive (e.g. searching text that contains a git command), rephrase the search.\n",
    );
    process.exit(2);
  }
  process.exit(0);
}
