import { createHash } from "node:crypto";

import { pin } from "./csp-hashes.mjs";

const sha = (s: string) => `'sha256-${createHash("sha256").update(s, "utf8").digest("base64")}'`;
const page = (body: string) =>
  `<!DOCTYPE html><html><head><meta charSet="utf-8"/><script src="/a.js" async=""></script></head><body>${body}</body></html>`;

describe("csp-hashes", () => {
  it("pins every inline script by hash and leaves external scripts to 'self'", () => {
    const { html, count } = pin(page("<script>self.a=1</script><script>self.b=2</script>"));
    expect(count).toBe(2);
    expect(html).toContain(
      `<meta charSet="utf-8"/><meta http-equiv="Content-Security-Policy" content="script-src 'self' ${sha("self.a=1")} ${sha("self.b=2")}"/>`,
    );
  });

  it("is idempotent: a second run replaces the policy instead of adding one", () => {
    const once = pin(page("<script>x()</script>")).html;
    const twice = pin(once).html;
    expect(twice).toBe(once);
    expect(twice.match(/Content-Security-Policy/g)).toHaveLength(1);
  });

  it("refuses a page without a charset tag to anchor the policy", () => {
    expect(() => pin("<html><head></head></html>")).toThrow(/charSet/);
  });
});
