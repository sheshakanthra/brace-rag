import Link from "next/link";
import { getTranslations } from "next-intl/server";
import type { AppLocale } from "@/i18n/routing";
import { rulesVersion } from "@/lib/content";
import { Disclaimer } from "./Disclaimer";
import { PrivacyControls, type PrivacyLabels } from "./PrivacyControls";

/** The privacy control labels, translated on the server. */
export function privacyLabels(t: (key: `Privacy.${keyof PrivacyLabels}`) => string): PrivacyLabels {
  return {
    remember: t("Privacy.remember"),
    rememberHelp: t("Privacy.rememberHelp"),
    clear: t("Privacy.clear"),
    cleared: t("Privacy.cleared"),
  };
}

/** The footer of every page: the unofficial notice first, then links and privacy controls. */
export async function SiteFooter({ locale }: { locale: AppLocale }) {
  const t = await getTranslations();
  return (
    <footer className="mt-12 border-t border-border bg-muted">
      <div className="mx-auto flex max-w-5xl flex-col gap-4 px-4 py-6">
        <Disclaimer lang={locale} text={t("Common.disclaimer")} />
        <div className="no-print flex flex-col gap-4">
          <ul className="flex flex-wrap gap-x-4 gap-y-1">
            {(["about", "privacy", "schemes"] as const).map((key) => (
              <li key={key}>
                <Link
                  href={`/${locale}/${key}/`}
                  className="inline-flex min-h-11 items-center text-primary underline underline-offset-4"
                >
                  {t(`Nav.${key}`)}
                </Link>
              </li>
            ))}
          </ul>
          <PrivacyControls labels={privacyLabels(t)} />
          <p className="text-sm text-muted-foreground">
            {t("Footer.builtFrom")} {t("Footer.noLogos")} {t("Footer.license")}{" "}
            {/* The rules these static pages were built from; /v1/meta serves the API's versions. */}
            <span data-testid="rules-version">
              {t("Footer.version", { version: rulesVersion })}
            </span>
          </p>
        </div>
      </div>
    </footer>
  );
}
