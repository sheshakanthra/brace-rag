"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { useChecklist, writeChecklist } from "@/components/ChecklistToggle";
import { useClientValue } from "@/lib/useClient";
import { Icon } from "@/components/Icon";

export type ChecklistItem = {
  id: string;
  names: { en: string; ta: string };
  documents: string[];
  howToApply: string | null;
  sources: string[];
};

/** The chosen schemes with documents (☐ boxes) and where to apply; prints on A4 with no chrome. */
export function ChecklistView({ items, lang }: { items: ChecklistItem[]; lang: string }) {
  const t = useTranslations();
  const ids = useChecklist();
  const hydrated = useClientValue(() => true, false);

  if (!hydrated) return <p aria-busy="true">{t("Common.loading")}</p>;
  const chosen = items.filter((i) => ids.includes(i.id));

  if (chosen.length === 0)
    return (
      <div className="flex flex-col gap-3">
        <p>{t("Checklist.empty")}</p>
        <Link
          href={`/${lang}/schemes/`}
          className="inline-flex min-h-11 items-center self-start font-medium text-primary underline underline-offset-4"
        >
          {t("Checklist.browse")}
        </Link>
      </div>
    );

  return (
    <div className="flex flex-col gap-4">
      <button
        type="button"
        onClick={() => window.print()}
        className="no-print inline-flex min-h-12 items-center gap-2 self-start rounded-[var(--radius-sm)] bg-primary px-5 font-semibold text-primary-foreground hover:bg-primary-hover"
      >
        <Icon name="printer" />
        {t("Checklist.print")}
      </button>
      <ol className="flex flex-col gap-4">
        {chosen.map((i) => (
          <li
            key={i.id}
            className="break-inside-avoid rounded-[var(--radius)] border border-border bg-surface p-4 print:border-black"
          >
            <h2 className="text-xl font-bold">
              <span lang="ta" className="block">
                {i.names.ta}
              </span>
              <span lang="en" className="block font-semibold">
                {i.names.en}
              </span>
            </h2>
            <h3 className="mt-3 font-semibold">{t("Checklist.documents")}</h3>
            {i.documents.length ? (
              <ul className="flex flex-col gap-1">
                {i.documents.map((d) => (
                  <li key={d}>
                    <span aria-hidden="true">☐ </span>
                    {d}
                  </li>
                ))}
              </ul>
            ) : (
              <p>☐ {t("Check.bringNone")}</p>
            )}
            <h3 className="mt-3 font-semibold">{t("Checklist.where")}</h3>
            <p>{i.howToApply ?? t("Scheme.howToApplyNone")}</p>
            <ul className="mt-2 text-sm text-muted-foreground">
              {i.sources.map((s) => (
                <li key={s}>{t("Checklist.sourceDate", { title: s })}</li>
              ))}
            </ul>
            <button
              type="button"
              onClick={() => {
                writeChecklist(ids.filter((x) => x !== i.id));
              }}
              className="no-print mt-3 inline-flex min-h-11 items-center gap-2 rounded-[var(--radius-sm)] border-2 border-input bg-surface px-3 font-medium hover:bg-muted"
            >
              <Icon name="trash" />
              {t("Checklist.remove", { name: lang === "ta" ? i.names.ta : i.names.en })}
            </button>
          </li>
        ))}
      </ol>
      <p className="print-only text-sm">{t("Checklist.printedFooter")}</p>
    </div>
  );
}
