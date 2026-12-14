#!/usr/bin/env node
// After `next build` (static export): give every segment-prefetch file a second, dotted name.
// Next 16's client prefetches `<route>/__next.$d$locale.check.__PAGE__.txt`, but the export writes
// `<route>/__next.$d$locale/check/__PAGE__.txt`. A plain static server (serve-out.mjs, Caddy) then
// answers 404 for every link in view. Copying each nested file to its dotted name fixes that for any
// server. Idempotent; prints how many aliases it wrote.
import { copyFileSync, existsSync, readdirSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const out = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "out");

/** Every file under `dir`, as paths relative to `dir`. */
function files(dir) {
  return readdirSync(dir).flatMap((name) => {
    const full = path.join(dir, name);
    return statSync(full).isDirectory() ? files(full).map((f) => path.join(name, f)) : [name];
  });
}

/** In each route folder, alias `__next.<a>/<b>/<c>.txt` as `__next.<a>.<b>.<c>.txt`. */
function alias(dir) {
  let n = 0;
  for (const name of readdirSync(dir)) {
    const full = path.join(dir, name);
    if (!statSync(full).isDirectory()) continue;
    if (name.startsWith("__next.")) {
      for (const rel of files(full)) {
        if (!rel.endsWith(".txt")) continue;
        const dotted = path.join(dir, `${name}.${rel.split(path.sep).join(".")}`);
        if (!existsSync(dotted)) {
          copyFileSync(path.join(full, rel), dotted);
          n += 1;
        }
      }
    } else {
      n += alias(full);
    }
  }
  return n;
}

if (!existsSync(out)) {
  console.error("segment-aliases: out/ not found; run next build first");
  process.exit(1);
}
console.log(`segment-aliases: ${alias(out)} prefetch aliases written in out/`);
