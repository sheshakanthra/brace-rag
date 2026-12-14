import path from "node:path";
import { test, type Page } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import ta from "../messages/ta.json" with { type: "json" };
import { mockApi } from "./mock-api";

/**
 * Phase 07 DoD screenshots (docs/07 §10): 6 pages x 4 devices x 2 locales → docs/reports/screenshots/.
 * Run on purpose only: `pnpm run screenshots` (or SCREENSHOTS=1 with playwright test).
 * The specimen (07.1) needs a build with NEXT_PUBLIC_SPECIMEN=1 and `SPECIMEN=1`.
 * Answer and result pages use the mocked API (invented fixture data), so no real verdicts are shown.
 */
const OUT = path.resolve(import.meta.dirname, "..", "..", "..", "docs", "reports", "screenshots");
const SIZES = [
  [360, 640],
  [390, 844],
  [768, 1024],
  [1280, 800],
] as const;
const M = { ta, en } as const;

type Step = (page: Page, m: typeof en) => Promise<void>;
const PAGES: [string, string, Step][] = [
  ["home", "", async () => {}],
  [
    "check-results",
    "check/",
    async (page, m) => {
      await page.getByRole("button", { name: m.Check.start }).click();
      await page.getByLabel(m.Check.age.years).fill("66");
      await page.getByRole("button", { name: m.Check.next, exact: true }).click();
      await page.getByRole("button", { name: m.Check.seeResults }).click();
      await page.getByRole("button", { name: m.Check.seeResults }).click();
      await page.getByRole("heading", { name: m.Check.resultsTitle }).waitFor();
    },
  ],
  [
    "ask-answer",
    "ask/",
    async (page, m) => {
      await page.getByLabel(m.Ask.label).fill(m.Ask.example1);
      await page.getByRole("button", { name: m.Ask.submit, exact: true }).click();
      await page.getByRole("heading", { name: m.Ask.answerTitle }).waitFor();
    },
  ],
  [
    "ask-abstain",
    "ask/",
    async (page, m) => {
      await page.getByLabel(m.Ask.label).fill(m.Ask.example2);
      await page.getByRole("button", { name: m.Ask.submit, exact: true }).click();
      await page.getByRole("heading", { name: m.Abstain.RULE_UNCLEAR.title }).waitFor();
    },
  ],
  ["scheme-detail", "schemes/ignoaps/", async () => {}],
  ["trust", "about/", async () => {}],
];

test.describe("screenshots", () => {
  const wanted =
    Boolean(process.env.SCREENSHOTS) || process.env.npm_lifecycle_event === "screenshots";
  test.skip(!wanted, "run `pnpm run screenshots` to write docs/reports/screenshots/");
  // Four viewports per test, each a full page load and flow: give it room on a slow machine.
  test.describe.configure({ timeout: 180_000 });

  for (const locale of ["ta", "en"] as const) {
    for (const [name, route, step] of PAGES) {
      test(`${locale} ${name}`, async ({ page }) => {
        // The abstain shot gets its reason from the mock, so the question on screen stays a real one.
        await mockApi(page, name === "ask-abstain" ? { reason: "RULE_UNCLEAR" } : {});
        for (const [w, h] of SIZES) {
          await page.setViewportSize({ width: w, height: h });
          await page.goto(`/${locale}/${route}`);
          // Each viewport starts fresh: the wizard would otherwise resume the saved session.
          await page.evaluate(() => {
            sessionStorage.clear();
            localStorage.clear();
          });
          await page.reload();
          await step(page, M[locale]);
          await page.evaluate(() => document.fonts.ready);
          await page.screenshot({
            path: path.join(OUT, `${locale}-${name}-${w}x${h}.jpg`),
            fullPage: true,
            type: "jpeg",
            quality: 70,
          });
        }
      });
    }
  }

  test("specimen", async ({ page }) => {
    test.skip(!process.env.SPECIMEN, "needs a NEXT_PUBLIC_SPECIMEN=1 build");
    for (const [w, h] of [
      [1280, 800],
      [360, 640],
    ] as const) {
      await page.setViewportSize({ width: w, height: h });
      await page.goto("/ta/_specimen/");
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({
        path: path.join(OUT, `specimen-${w}x${h}.jpg`),
        fullPage: true,
        type: "jpeg",
        quality: 75,
      });
    }
  });
});
