import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import { mockApi } from "./mock-api";

/** Every page, both locales: axe with WCAG 2.2 A/AA tags, zero serious or critical violations. */
const PAGES = [
  "",
  "check",
  "ask",
  "schemes",
  "schemes/ignoaps",
  "schemes/pudhumai-penn",
  "checklist",
  "about",
  "privacy",
];

async function seriousViolations(page: Page) {
  const r = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  return r.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map(
      (v) =>
        `${v.id} (${v.impact}): ${v.nodes
          .map((n) => n.target.join(" "))
          .slice(0, 3)
          .join(" | ")}`,
    );
}

for (const locale of ["ta", "en"] as const) {
  for (const p of PAGES) {
    test(`axe /${locale}/${p}`, async ({ page }) => {
      await mockApi(page);
      await page.goto(`/${locale}/${p ? `${p}/` : ""}`);
      await page.waitForLoadState("networkidle");
      expect(await seriousViolations(page)).toEqual([]);
    });
  }
}

test("axe on the chooser", async ({ page }) => {
  await page.goto("/");
  expect(await seriousViolations(page)).toEqual([]);
});

test("axe on wizard question, results, answer and abstain states", async ({ page }) => {
  // Six axe scans across two full flows: the default 30 s is too tight when the whole suite runs at once.
  test.setTimeout(90_000);
  await mockApi(page);
  await page.goto("/en/check/");
  await page.getByRole("button", { name: en.Check.start }).click();
  await page.getByLabel(en.Check.age.years).waitFor();
  expect(await seriousViolations(page)).toEqual([]);
  await page.getByLabel(en.Check.age.years).fill("66");
  await page.getByRole("button", { name: en.Check.next, exact: true }).click();
  await page.getByRole("button", { name: en.Check.seeResults }).click();
  await page.getByRole("heading", { name: en.Check.reviewTitle }).waitFor();
  expect(await seriousViolations(page)).toEqual([]);
  await page.getByRole("button", { name: en.Check.seeResults }).click();
  await page.getByRole("heading", { name: en.Check.resultsTitle }).waitFor();
  expect(await seriousViolations(page)).toEqual([]);

  await page.goto("/en/ask/");
  await page.getByLabel(en.Ask.label).fill("Who can apply?");
  await page.getByRole("button", { name: en.Ask.submit, exact: true }).click();
  await page.getByRole("heading", { name: en.Ask.answerTitle }).waitFor();
  expect(await seriousViolations(page)).toEqual([]);
  await page.getByRole("button", { name: en.Ask.openCitation.replace("{n}", "1") }).click();
  await page.getByRole("dialog").locator("mark").waitFor();
  expect(await seriousViolations(page)).toEqual([]);
  await page.keyboard.press("Escape");

  await page.getByLabel(en.Ask.label).fill("x reason:MISSING_FACTS");
  await page.getByRole("button", { name: en.Ask.submit, exact: true }).click();
  await page.getByRole("heading", { name: en.Abstain.MISSING_FACTS.title }).waitFor();
  expect(await seriousViolations(page)).toEqual([]);
});

test("keyboard: skip link moves focus to main content", async ({ page }) => {
  await page.goto("/en/");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: en.Common.skipToContent })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#main")).toBeFocused();
});
