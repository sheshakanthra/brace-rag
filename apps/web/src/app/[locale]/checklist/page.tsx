import type { Metadata } from "next";
import { NextIntlClientProvider } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { AppLocale } from "@/i18n/routing";
import { pick, schemes } from "@/lib/content";
import { ChecklistView, type ChecklistItem } from "./ChecklistView";

type Props = { params: Promise<{ locale: AppLocale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale });
  return { title: `${t("Checklist.title")} · ${t("Meta.appName")}` };
}

export default async function ChecklistPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("Checklist");
  const items: ChecklistItem[] = schemes.map((s) => ({
    id: s.id,
    names: s.names,
    documents: (s.rule?.documents ?? []).map((d) => pick(d, locale)),
    howToApply: s.rule?.how_to_apply ? pick(s.rule.how_to_apply, locale) : null,
    sources: s.sources.map((src) => pick(src.title, locale)),
  }));
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-3xl font-bold">{t("title")}</h1>
      <p className="no-print max-w-prose text-lg">{t("intro")}</p>
      <NextIntlClientProvider>
        <ChecklistView items={items} lang={locale} />
      </NextIntlClientProvider>
    </div>
  );
}
