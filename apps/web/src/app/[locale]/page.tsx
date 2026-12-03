import { getTranslations, setRequestLocale } from "next-intl/server";
import { Disclaimer } from "@/components/Disclaimer";
import { routing, type AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: AppLocale }> };

export default async function HomePage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations();
  const other = routing.locales.find((l) => l !== locale) ?? routing.defaultLocale;

  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-6 p-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold">{t("Meta.appName")}</h1>
        <a
          href={`/${other}/`}
          hrefLang={other}
          lang={other}
          className="inline-flex min-h-11 items-center rounded-md border px-4 py-2 underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2"
        >
          {t("Common.switchLocale")}
        </a>
      </header>
      <p>{t("Home.tagline")}</p>
      <p className="text-sm">{t("Home.status")}</p>
      <footer className="border-t pt-4">
        <Disclaimer lang={locale} text={t("Common.disclaimer")} />
      </footer>
    </main>
  );
}
