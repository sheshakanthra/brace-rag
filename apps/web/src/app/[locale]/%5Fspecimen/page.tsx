import { notFound } from "next/navigation";
import { createTranslator } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { VerdictBadge } from "@/components/VerdictBadge";
import { loadMessages } from "@/i18n/messages";
import { locales, type AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: AppLocale }> };

/** Built only when NEXT_PUBLIC_SPECIMEN=1 (screenshots, 07.1); production builds get a 404 here. */
const ENABLED = process.env.NEXT_PUBLIC_SPECIMEN === "1";

const BUTTONS = [
  "Check.skip",
  "Check.seeResults",
  "Check.addChecklist",
  "Ask.followupTitle",
  "Nav.about",
] as const;
const VERDICTS = ["ELIGIBLE", "UNKNOWN", "NOT_ELIGIBLE"] as const;

/** Type specimen (docs/07 §3): the longest Tamil and English labels inside a 360 px frame. */
export default async function SpecimenPage({ params }: Props) {
  if (!ENABLED) notFound();
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("Specimen");
  const catalogues = await Promise.all(
    locales.map(
      async (l) => [l, createTranslator({ locale: l, messages: await loadMessages(l) })] as const,
    ),
  );
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-3xl font-bold">{t("title")}</h1>
      <p>{t("note")}</p>
      <div className="flex flex-wrap gap-6">
        {catalogues.map(([l, tr]) => (
          <section
            key={l}
            lang={l}
            data-testid={`specimen-${l}`}
            className="flex w-[360px] flex-col gap-3 border-2 border-dashed border-border p-3"
          >
            <h2 className="text-2xl font-bold">{tr("Home.tagline")}</h2>
            <p>{tr("Home.lead")}</p>
            {VERDICTS.map((v) => (
              <VerdictBadge key={v} verdict={v} label={tr(`Verdict.${v}`)} />
            ))}
            {BUTTONS.map((k) => (
              <button
                key={k}
                type="button"
                className="min-h-11 rounded-[var(--radius-sm)] border-2 border-input bg-surface px-4 py-2 text-left font-medium"
              >
                {tr(k)}
              </button>
            ))}
          </section>
        ))}
      </div>
    </div>
  );
}
