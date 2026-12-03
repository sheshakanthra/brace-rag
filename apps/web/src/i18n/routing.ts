import { defineRouting } from "next-intl/routing";

export const locales = ["ta", "en"] as const;
export type AppLocale = (typeof locales)[number];

// Static export: no middleware, every URL carries its locale (/ta/..., /en/...).
// The root "/" is a bilingual language chooser, not a redirect.
export const routing = defineRouting({
  locales,
  defaultLocale: "ta",
  localePrefix: "always",
});
