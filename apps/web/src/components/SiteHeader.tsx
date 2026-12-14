import Link from "next/link";
import { getTranslations } from "next-intl/server";
import { routing, type AppLocale } from "@/i18n/routing";
import { LanguageSwitch } from "./LanguageSwitch";

const NAV = ["check", "ask", "schemes", "checklist"] as const;

/** Skip link, app name, primary navigation and the language switch. No emblems or seals. */
export async function SiteHeader({ locale }: { locale: AppLocale }) {
  const t = await getTranslations();
  const other = routing.locales.find((l) => l !== locale) ?? routing.defaultLocale;
  return (
    <header className="no-print border-b border-border bg-surface">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-[var(--radius-sm)] focus:bg-primary focus:px-4 focus:py-3 focus:text-primary-foreground"
      >
        {t("Common.skipToContent")}
      </a>
      <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <Link
          href={`/${locale}/`}
          className="flex min-h-11 items-center gap-2 text-xl font-bold text-primary"
        >
          <span aria-hidden="true" className="inline-block size-3 rounded-full bg-accent" />
          {t("Meta.appName")}
          <span className="rounded-full border border-border px-2 text-xs font-medium text-muted-foreground">
            {t("Common.unofficialBadge")}
          </span>
        </Link>
        <LanguageSwitch locale={locale} other={other} label={t("Common.switchLocale")} />
      </div>
      <nav aria-label={t("Nav.label")} className="mx-auto max-w-5xl px-2 pb-2">
        <ul className="flex flex-wrap gap-1">
          {NAV.map((key) => (
            <li key={key}>
              <Link
                href={`/${locale}/${key}/`}
                className="inline-flex min-h-11 items-center rounded-[var(--radius-sm)] px-3 py-2 font-medium text-foreground underline-offset-4 hover:bg-muted hover:underline"
              >
                {t(`Nav.${key}`)}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </header>
  );
}
