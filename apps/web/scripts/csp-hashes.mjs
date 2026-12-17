#!/usr/bin/env node
// After `next build` (static export): pin each page's inline scripts by hash (Phase 08.10).
// The export writes a few inline <script> blocks per page (the RSC payload pushes). A static server
// cannot add a nonce, so this script puts a per-page policy in a <meta http-equiv> tag:
//   script-src 'self' 'sha256-…' …
// Caddy's header policy still says script-src 'self' 'unsafe-inline'. The browser enforces both
// policies, so an inline script runs only if its hash is in the page's meta policy: injected inline
// script is blocked even though the header alone would allow it. Idempotent; prints a summary.
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const out = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "out");
const MARK = '<meta http-equiv="Content-Security-Policy"';
const INLINE = /<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g;
const HEAD = /<meta charSet="utf-8"\/>/;

/** Every .html file under `dir`. */
function pages(dir) {
  return readdirSync(dir).flatMap((name) => {
    const full = path.join(dir, name);
    if (statSync(full).isDirectory()) return pages(full);
    return name.endsWith(".html") ? [full] : [];
  });
}

/** The page with a meta policy naming the hash of every inline script; throws if it has no charset tag. */
export function pin(html) {
  const clean = html.replace(/<meta http-equiv="Content-Security-Policy"[^>]*>/, "");
  const hashes = [...clean.matchAll(INLINE)].map(
    (m) => `'sha256-${createHash("sha256").update(m[1], "utf8").digest("base64")}'`,
  );
  const policy = ["'self'", ...new Set(hashes)].join(" ");
  if (!HEAD.test(clean)) throw new Error("no <meta charSet> to anchor the policy");
  return {
    html: clean.replace(HEAD, (tag) => `${tag}${MARK} content="script-src ${policy}"/>`),
    count: hashes.length,
  };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  let files = 0;
  let scripts = 0;
  for (const file of pages(out)) {
    const { html, count } = pin(readFileSync(file, "utf8"));
    writeFileSync(file, html);
    files += 1;
    scripts += count;
  }
  console.log(`csp-hashes: ${scripts} inline scripts pinned in ${files} pages`);
}
