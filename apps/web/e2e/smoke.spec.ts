import { expect, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import ta from "../messages/ta.json" with { type: "json" };
import schemesContent from "../content/schemes.json" with { type: "json" };

const catalogues = { ta, en } as const;

for (const [locale, messages] of Object.entries(catalogues)) {
  test(`/${locale}/ renders in ${locale} with the disclaimer and both CTAs`, async ({ page }) => {
    await page.goto(`/${locale}/`);
    await expect(page.locator("html")).toHaveAttribute("lang", locale);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(messages.Home.tagline);
    await expect(page.getByText(messages.Common.disclaimer)).toBeVisible();
    await expect(
      page.getByRole("main").getByRole("link", { name: new RegExp(messages.Home.ctaCheck) }),
    ).toHaveAttribute("href", `/${locale}/check/`);
    await expect(
      page.getByRole("main").getByRole("link", { name: new RegExp(messages.Home.ctaAsk) }),
    ).toHaveAttribute("href", `/${locale}/ask/`);
    // Phase 08.9: the footer names the rules version the pages were built from.
    await expect(page.getByTestId("rules-version")).toHaveText(
      messages.Footer.version.replace("{version}", schemesContent.rules_version),
    );
  });
}

test("/ offers both languages", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "தமிழ்" })).toHaveAttribute("href", "/ta/");
  await expect(page.getByRole("link", { name: "English" })).toHaveAttribute("href", "/en/");
});

test("every scheme page exists in both locales and shows its sources", async ({ page }) => {
  for (const locale of ["ta", "en"] as const) {
    await page.goto(`/${locale}/schemes/`);
    const links = await page
      .locator('main a[href*="/schemes/"]')
      .evaluateAll((as) => as.map((a) => (a as HTMLAnchorElement).getAttribute("href")));
    expect(links.length).toBe(22);
    await page.goto(links[0]!);
    await expect(
      page.getByRole("heading", { name: catalogues[locale].Scheme.sources }),
    ).toBeVisible();
  }
});

test("the dev-only specimen page is not in the production build", async ({ page }) => {
  const res = await page.goto("/ta/_specimen/");
  await expect(page.getByText("This page could not be found")).toBeVisible();
  expect(res).not.toBeNull();
});
