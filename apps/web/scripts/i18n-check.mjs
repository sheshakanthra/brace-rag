#!/usr/bin/env node
// Bilingual parity check (CLAUDE.md non-negotiable 7): messages/ta.json and messages/en.json must have
// exactly the same keys, and no value may be empty. Exit 1 with a readable list of problems otherwise.
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

/** Flatten nested messages into dotted keys: {"a": {"b": "x"}} -> {"a.b": "x"}. */
export function flatten(obj, prefix = "") {
  const out = {};
  for (const [key, value] of Object.entries(obj)) {
    const full = prefix ? `${prefix}.${key}` : key;
    if (value !== null && typeof value === "object" && !Array.isArray(value)) {
      Object.assign(out, flatten(value, full));
    } else {
      out[full] = value;
    }
  }
  return out;
}

/** Return a list of human-readable problems; empty when the catalogues are in parity. */
export function compareCatalogues(catalogues) {
  const problems = [];
  const flat = Object.fromEntries(Object.entries(catalogues).map(([l, m]) => [l, flatten(m)]));
  const allKeys = new Set(Object.values(flat).flatMap((m) => Object.keys(m)));
  for (const key of [...allKeys].sort()) {
    for (const [locale, messages] of Object.entries(flat)) {
      if (!(key in messages)) {
        problems.push(`[${locale}] missing key: ${key}`);
      } else if (typeof messages[key] !== "string") {
        problems.push(`[${locale}] not a string: ${key}`);
      } else if (messages[key].trim() === "") {
        problems.push(`[${locale}] empty value: ${key}`);
      }
    }
  }
  return problems;
}

function main() {
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
  const load = (locale) =>
    JSON.parse(readFileSync(path.join(root, "messages", `${locale}.json`), "utf8"));
  const catalogues = { ta: load("ta"), en: load("en") };
  const problems = compareCatalogues(catalogues);
  if (problems.length > 0) {
    console.error(`i18n:check failed with ${problems.length} problem(s):`);
    for (const p of problems) console.error(`  ${p}`);
    process.exit(1);
  }
  const n = Object.keys(flatten(catalogues.en)).length;
  console.log(`i18n:check OK: ${n} keys, ta/en in parity, no empty values.`);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  main();
}
