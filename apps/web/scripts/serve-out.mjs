#!/usr/bin/env node
// Minimal static server for the `out/` export (Playwright smoke tests). No dependencies.
// Mirrors Caddy for trailingSlash exports: /ta/ -> out/ta/index.html, and gzips text like Caddy's
// `encode` so Lighthouse measures realistic transfer sizes. Local use only.
import { createReadStream, existsSync, statSync } from "node:fs";
import { createServer } from "node:http";
import path from "node:path";
import { createGzip } from "node:zlib";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "out");
const port = Number(process.env.PORT ?? 4173);
const types = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
  ".txt": "text/plain; charset=utf-8",
};

function resolveFile(urlPath) {
  const decoded = decodeURIComponent(urlPath.split("?")[0] ?? "/");
  const target = path.resolve(root, `.${decoded}`);
  if (target !== root && !target.startsWith(root + path.sep)) return null; // no path traversal
  if (existsSync(target) && statSync(target).isDirectory()) {
    const index = path.join(target, "index.html");
    return existsSync(index) ? index : null;
  }
  return existsSync(target) ? target : null;
}

createServer((req, res) => {
  const file = resolveFile(req.url ?? "/");
  if (!file) {
    const notFound = path.join(root, "404.html");
    res.writeHead(404, { "content-type": types[".html"] });
    if (existsSync(notFound)) createReadStream(notFound).pipe(res);
    else res.end("Not found");
    return;
  }
  const type = types[path.extname(file)] ?? "application/octet-stream";
  const compress =
    /\bgzip\b/.test(String(req.headers["accept-encoding"] ?? "")) &&
    /^(text\/|application\/json|image\/svg)/.test(type);
  res.writeHead(200, {
    "content-type": type,
    vary: "accept-encoding",
    ...(compress ? { "content-encoding": "gzip" } : {}),
  });
  const body = createReadStream(file);
  if (compress) body.pipe(createGzip()).pipe(res);
  else body.pipe(res);
}).listen(port, "127.0.0.1", () => {
  console.log(`serving ${root} on http://127.0.0.1:${port}`);
});
