#!/usr/bin/env node
// First-load JS per page of the static export (docs/07 §9 budget: ≤ 180 KB gzip on /[locale]).
// Sums the gzip size of every <script src> a page's HTML loads. Run after `pnpm build`.
// Usage: node scripts/bundle-size.mjs [--budget 180] [page ...]   (pages default to the key routes)
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const out = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "out");
const args = process.argv.slice(2);
const budgetAt = args.indexOf("--budget");
const budget = budgetAt >= 0 ? Number(args[budgetAt + 1]) : 180;
const pages = args.filter((a, i) => !a.startsWith("--") && (budgetAt < 0 || i !== budgetAt + 1));
const routes = pages.length
  ? pages
  : [
      "ta",
      "en",
      "ta/check",
      "ta/ask",
      "ta/schemes",
      "ta/schemes/ignoaps",
      "ta/about",
      "ta/checklist",
    ];

/** gzip KB of the JS a page loads. */
export function firstLoadKb(route) {
  const html = readFileSync(path.join(out, route, "index.html"), "utf8");
  const srcs = [...new Set([...html.matchAll(/<script[^>]+src="([^"]+\.js)"/g)].map((m) => m[1]))];
  const bytes = srcs.reduce(
    (sum, src) => sum + gzipSync(readFileSync(path.join(out, src.replace(/^\//, "")))).length,
    0,
  );
  return { kb: bytes / 1024, files: srcs.length };
}

let failed = false;
console.log(`first-load JS (gzip), budget ${budget} KB on /[locale]`);
for (const route of routes) {
  const { kb, files } = firstLoadKb(route);
  const home = route === "ta" || route === "en";
  const over = home && kb > budget;
  failed ||= over;
  console.log(`${over ? "OVER" : "  ok"}  /${route}/  ${kb.toFixed(1)} KB  (${files} files)`);
}
process.exit(failed ? 1 : 0);
