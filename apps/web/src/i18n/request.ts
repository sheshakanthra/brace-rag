import { hasLocale } from "next-intl";
import { getRequestConfig } from "next-intl/server";
import { loadMessages } from "./messages";
import { routing } from "./routing";

export default getRequestConfig(async ({ locale, requestLocale }) => {
  // An explicit locale (getTranslations({locale})) wins over the [locale] segment.
  // TODO(Phase 07): migrate requestLocale to next/root-params (next-intl deprecation).
  const requested = locale ?? (await requestLocale);
  const resolved = hasLocale(routing.locales, requested) ? requested : routing.defaultLocale;
  return { locale: resolved, messages: await loadMessages(resolved) };
});
