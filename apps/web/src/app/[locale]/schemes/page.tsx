import type { Metadata } from "next";
import { NextIntlClientProvider } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { AppLocale } from "@/i18n/routing";
import { schemeRows, schemes } from "@/lib/content";
import { SchemeFilters } from "./SchemeFilters";

type Props = { params: Promise<{ locale: AppLocale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale });
  return {
    title: `${t("Schemes.title")} · ${t("Meta.appName")}`,
    description: t("Schemes.intro", { count: schemes.length }),
  };
}

export default async function SchemesPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("Schemes");
  const tags = [...new Set(schemes.flatMap((s) => s.beneficiary_tags))].sort();
  return (
    <div className="flex flex-col gap-5">
      <h1 className="text-3xl font-bold">{t("title")}</h1>
      <p className="max-w-prose text-lg">{t("intro", { count: schemes.length })}</p>
      <NextIntlClientProvider>
        <SchemeFilters rows={schemeRows(locale)} lang={locale} tags={tags} />
      </NextIntlClientProvider>
    </div>
  );
}
