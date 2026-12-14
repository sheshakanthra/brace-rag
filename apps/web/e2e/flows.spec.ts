import { expect, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import ta from "../messages/ta.json" with { type: "json" };
import { FACTS, mockApi, REASONS } from "./mock-api";

const catalogues = { ta, en } as const;

for (const [locale, m] of Object.entries(catalogues) as [keyof typeof catalogues, typeof en][]) {
  test(`wizard happy path in ${locale}`, async ({ page }) => {
    await mockApi(page);
    await page.goto(`/${locale}/check/`);
    await page.getByRole("button", { name: m.Check.start }).click();

    await expect(page.getByText(FACTS(locale).facts[0]!.question)).toBeVisible();
    await expect(
      page.getByText(m.Check.progress.replace("{n}", "1").replace("{total}", "3")),
    ).toBeVisible();
    await page.getByLabel(m.Check.age.years).fill("64");
    await page.getByRole("button", { name: m.Check.next, exact: true }).click();

    await expect(page.getByText(FACTS(locale).facts[1]!.question)).toBeVisible();
    await page.getByRole("radio", { name: m.Check.income.monthly }).check();
    await page.getByLabel(m.Check.income.label).fill("5000");
    await expect(page.getByText(/60,000/)).toBeVisible(); // live conversion: ₹5,000 a month = ₹60,000 a year
    await page.getByRole("checkbox", { name: m.Check.income.confirm }).check();
    await page.getByRole("button", { name: m.Check.next, exact: true }).click();

    await page.getByRole("radio", { name: FACTS(locale).facts[2]!.values![0]!.label }).check();
    await page.getByRole("button", { name: m.Check.next, exact: true }).click();

    await expect(page.getByText(FACTS(locale).facts[3]!.question)).toBeVisible();
    await page.getByRole("button", { name: m.Check.skip }).click();

    await expect(page.getByRole("heading", { name: m.Check.reviewTitle })).toBeVisible();
    await expect(page.getByText(m.Check.notAnswered)).toBeVisible();
    await page.getByRole("button", { name: m.Check.seeResults }).click();

    await expect(page.getByRole("heading", { name: m.Check.resultsTitle })).toBeVisible();
    const eligible = page.locator("#group-eligible");
    await expect(eligible.locator('[data-verdict="ELIGIBLE"]')).toHaveText(m.Verdict.ELIGIBLE);
    await expect(page.locator("#group-maybe [data-verdict=UNKNOWN]")).toHaveCount(1);
    await expect(page.locator("#group-not [data-verdict=NOT_ELIGIBLE]")).toHaveCount(1);
    await expect(page.getByText(m.Common.resultDisclaimer).first()).toBeVisible();

    // "Why?" reasons carry [n] chips that open the source quote.
    await eligible.getByText(m.Check.whyTitle).click();
    await eligible
      .getByRole("button", { name: m.Ask.openCitation.replace("{n}", "1") })
      .last()
      .click();
    await expect(page.getByRole("dialog")).toContainText("Fixture quote for the age condition.");
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toBeHidden();
  });
}

test("ask → answer with citations, source drawer and feedback", async ({ page }) => {
  const api = await mockApi(page);
  await page.goto("/en/ask/");
  await page.getByLabel(en.Ask.label).fill("Who can get the pension?");
  await page.getByRole("button", { name: en.Ask.submit, exact: true }).click();
  await expect(page.getByRole("heading", { name: en.Ask.answerTitle })).toBeVisible();
  await expect(page.locator("strong", { hasText: "60 or more" })).toBeVisible();

  await page.getByRole("button", { name: en.Ask.openCitation.replace("{n}", "1") }).click();
  const drawer = page.getByRole("dialog");
  await expect(drawer).toContainText("Fixture policy note");
  await expect(drawer.locator("mark")).toHaveText("Applicants aged 60 years and above");
  await expect(
    drawer.getByRole("link", { name: en.Source.openPdf.replace("{n}", "4") }),
  ).toHaveAttribute("href", /#page=4$/);
  await drawer.getByRole("button", { name: en.Common.close }).click();
  await expect(drawer).toBeHidden();

  await page.getByRole("button", { name: en.Ask.helpful }).click();
  await expect(page.getByText(en.Ask.feedbackThanks)).toBeVisible();
  expect(api.feedback).toEqual([{ trace_id: "fixture-trace-0001", helpful: true }]);
});

test("ask works without streaming (JSON fallback from /v1/meta)", async ({ page }) => {
  await mockApi(page, { streaming: false });
  await page.goto("/ta/ask/");
  await page.getByLabel(ta.Ask.label).fill("ஓய்வூதியம் யாருக்கு?");
  await page.getByRole("button", { name: ta.Ask.submit, exact: true }).click();
  await expect(page.getByRole("heading", { name: ta.Ask.answerTitle })).toBeVisible();
});

for (const reason of REASONS) {
  test(`ask → AbstainCard for ${reason}`, async ({ page }) => {
    await mockApi(page);
    await page.goto("/en/ask/");
    await page.getByLabel(en.Ask.label).fill(`question reason:${reason}`);
    await page.getByRole("button", { name: en.Ask.submit, exact: true }).click();
    const card = page.locator(`[data-reason="${reason}"]`);
    await expect(card.getByRole("heading", { name: en.Abstain[reason].title })).toBeVisible();
    await expect(card).toContainText(en.Abstain[reason].next);
    if (reason === "MISSING_FACTS")
      await expect(page.getByRole("heading", { name: en.Ask.followupTitle })).toBeVisible();
    if (reason === "SERVICE_DEGRADED")
      await expect(page.getByText(en.Common.degraded)).toBeVisible();
  });
}

test("language switch keeps the page and the choice", async ({ page }) => {
  await page.goto("/en/schemes/");
  await page.getByRole("link", { name: en.Common.switchLocale }).click();
  await expect(page).toHaveURL(/\/ta\/schemes\/$/);
  await expect(page.locator("html")).toHaveAttribute("lang", "ta");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(ta.Schemes.title);
});

test("checklist: add from a scheme page, print view, clear my data", async ({ page }) => {
  await page.goto("/en/schemes/ignoaps/");
  await page.getByRole("button", { name: en.Scheme.addChecklist }).click();
  await expect(page.getByRole("button", { name: en.Scheme.inChecklist })).toHaveAttribute(
    "aria-pressed",
    "true",
  );

  await page.goto("/en/checklist/");
  await expect(
    page.getByRole("heading", { name: /Indira Gandhi National Old Age Pension/ }),
  ).toBeVisible();
  await page.emulateMedia({ media: "print" });
  await expect(page.getByRole("navigation")).toBeHidden();
  await expect(page.getByRole("button", { name: en.Checklist.print })).toBeHidden();
  await expect(page.getByText(en.Checklist.printedFooter)).toBeVisible();
  await page.emulateMedia({ media: "screen" });

  await page.getByRole("button", { name: en.Privacy.clear }).click();
  await expect(page.getByText(en.Privacy.cleared)).toBeVisible();
  await expect(page.getByText(en.Checklist.empty)).toBeVisible();
});

test("wizard answers stay in sessionStorage unless remembered", async ({ page }) => {
  await mockApi(page);
  await page.goto("/en/check/");
  await page.getByRole("button", { name: en.Check.start }).click();
  await page.getByLabel(en.Check.age.years).fill("70");
  await page.getByRole("button", { name: en.Check.next, exact: true }).click();
  await expect(page.getByText(FACTS("en").facts[1]!.question)).toBeVisible();
  const stores = await page.evaluate(() => ({
    s: sessionStorage.getItem("brace:facts"),
    l: localStorage.getItem("brace:facts"),
  }));
  expect(stores.s).toContain("70");
  expect(stores.l).toBeNull();
  await page.getByRole("checkbox", { name: en.Privacy.remember }).check();
  expect(await page.evaluate(() => localStorage.getItem("brace:facts"))).toContain("70");
});
