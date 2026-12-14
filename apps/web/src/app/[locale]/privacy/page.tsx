import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { PrivacyControls } from "@/components/PrivacyControls";
import { privacyLabels } from "@/components/SiteFooter";
import type { AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: AppLocale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale });
  return { title: `${t("Privacy.title")} · ${t("Meta.appName")}` };
}

const SECTIONS = [1, 2, 3, 4, 5, 6] as const;

/** Plain-language privacy notice (docs/09 §5), in the page language. */
export default async function PrivacyPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("Privacy");
  const tAll = await getTranslations();
  return (
    <div className="flex max-w-prose flex-col gap-5">
      <h1 className="text-3xl font-bold">{t("title")}</h1>
      <p className="text-lg">{t("intro")}</p>
      {SECTIONS.map((n) => (
        <section key={n} aria-labelledby={`p${n}`} className="flex flex-col gap-1">
          <h2 id={`p${n}`} className="text-xl font-bold">
            {t(`s${n}Title`)}
          </h2>
          <p>{t(`s${n}Body`)}</p>
        </section>
      ))}
      <div className="rounded-[var(--radius)] border border-border bg-surface p-4">
        <PrivacyControls labels={privacyLabels(tAll)} />
      </div>
    </div>
  );
}
