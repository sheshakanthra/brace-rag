import { expect, test, type Page } from "@playwright/test";
import { mockApi } from "./mock-api";

/**
 * Phase 08.10: every page carries a meta policy that pins its inline scripts by hash
 * (scripts/csp-hashes.mjs). The pages must still hydrate with no CSP violation, and an inline
 * script that was not in the build is blocked.
 */
const PAGES = ["", "check", "ask", "schemes", "schemes/ignoaps", "checklist", "about", "privacy"];

/** Collect CSP violations the page reports, from the first byte on. */
async function watchViolations(page: Page): Promise<() => Promise<string[]>> {
  await page.addInitScript(() => {
    const seen: string[] = [];
    (window as unknown as { __csp: string[] }).__csp = seen;
    document.addEventListener("securitypolicyviolation", (e) =>
      seen.push(`${e.violatedDirective} ${e.blockedURI}`),
    );
  });
  return () => page.evaluate(() => (window as unknown as { __csp: string[] }).__csp);
}

for (const locale of ["ta", "en"] as const) {
  for (const p of PAGES) {
    test(`hash CSP /${locale}/${p}`, async ({ page }) => {
      await mockApi(page);
      const violations = await watchViolations(page);
      await page.goto(`/${locale}/${p ? `${p}/` : ""}`);
      await page.waitForLoadState("networkidle");
      const policy = await page
        .locator('meta[http-equiv="Content-Security-Policy"]')
        .getAttribute("content");
      expect(policy).toMatch(/^script-src 'self'( 'sha256-[A-Za-z0-9+/=]+')+$/);
      // Next's client sets window.next once its bootstrap (and the hashed inline payload) has run.
      await page.waitForFunction(() => "next" in window);
      expect(await violations()).toEqual([]);
    });
  }
}

test("an inline script that is not in the build is blocked", async ({ page }) => {
  await mockApi(page);
  const violations = await watchViolations(page);
  await page.goto("/en/");
  await page.waitForLoadState("networkidle");
  await page.evaluate(() => {
    const s = document.createElement("script");
    s.textContent = "window.__injected = true";
    document.head.appendChild(s);
  });
  expect(await page.evaluate(() => "__injected" in window)).toBe(false);
  expect((await violations()).join("\n")).toContain("script-src");
});
