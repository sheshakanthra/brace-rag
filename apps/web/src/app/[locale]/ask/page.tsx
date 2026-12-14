import type { Metadata } from "next";
import { NextIntlClientProvider } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { QueryProvider } from "@/components/QueryProvider";
import type { AppLocale } from "@/i18n/routing";
import { schemes } from "@/lib/content";
import { AskApp } from "./AskApp";

type Props = { params: Promise<{ locale: AppLocale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale });
  return { title: `${t("Ask.title")} · ${t("Meta.appName")}` };
}

export default async function AskPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <NextIntlClientProvider>
      <QueryProvider>
        <AskApp lang={locale} schemeCount={schemes.length} />
      </QueryProvider>
    </NextIntlClientProvider>
  );
}
