import { expect, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import ta from "../messages/ta.json" with { type: "json" };

const catalogues = { ta, en } as const;

for (const [locale, messages] of Object.entries(catalogues)) {
  test(`/${locale}/ renders in ${locale} with the disclaimer`, async ({ page }) => {
    await page.goto(`/${locale}/`);
    await expect(page.locator("html")).toHaveAttribute("lang", locale);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(messages.Meta.appName);
    await expect(page.getByText(messages.Common.disclaimer)).toBeVisible();
  });
}

test("/ offers both languages", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "தமிழ்" })).toHaveAttribute("href", "/ta/");
  await expect(page.getByRole("link", { name: "English" })).toHaveAttribute("href", "/en/");
});
