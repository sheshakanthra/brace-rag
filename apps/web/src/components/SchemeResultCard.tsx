"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import type { SchemeResult } from "@/lib/api/client";
import { localName } from "@/lib/verdict";
import { CitationChip, withCitations } from "./CitationChip";
import { ChecklistToggle } from "./ChecklistToggle";
import type { SourceRef } from "./SourceDrawer";
import { VerdictBadge } from "./VerdictBadge";

/**
 * One scheme's engine result: badge (from `verdict`), names in both languages, benefit, "Why?" with
 * `[n]` chips into the result's own cites, missing details, and "Add to checklist".
 */
export function SchemeResultCard({
  result,
  lang,
  factLabel,
  onSource,
}: {
  result: SchemeResult;
  lang: string;
  factLabel: (factId: string) => string;
  onSource: (s: SourceRef) => void;
}) {
  const t = useTranslations();
  const other = lang === "ta" ? "en" : "ta";
  const otherName = other === "ta" ? result.name.ta : result.name.en;
  const open = (n: number) => {
    const c = result.cites.find((x) => x.n === n);
    if (c) onSource({ kind: "quote", n, quote: c.quote, page: c.page, url: c.url });
  };
  const known = (n: number) => result.cites.some((c) => c.n === n);
  const chip = (n: number, key: string) => (
    <CitationChip key={key} n={n} label={t("Ask.openCitation", { n })} onOpen={open} />
  );

  return (
    <article className="flex flex-col gap-3 rounded-[var(--radius)] border border-border bg-surface p-4">
      <VerdictBadge verdict={result.verdict} label={t(`Verdict.${result.verdict}`)} />
      <h3 className="text-lg font-bold leading-snug">
        {localName(result.name, lang)}
        {otherName ? (
          <span lang={other} className="block text-base font-normal text-muted-foreground">
            {otherName}
          </span>
        ) : null}
      </h3>
      {result.benefit ? (
        <p>
          <span className="font-semibold">{t("Check.benefit")}: </span>
          {withCitations(`${result.benefit.text} [${result.benefit.cite_n}]`, known, chip)}
        </p>
      ) : null}
      {result.reasons.length ? (
        <details className="group">
          <summary className="inline-flex min-h-11 items-center font-semibold text-primary underline underline-offset-4">
            {t("Check.whyTitle")}
          </summary>
          <ul className="mt-2 flex list-disc flex-col gap-1 pl-6">
            {result.reasons.map((r) => (
              <li key={r}>{withCitations(r, known, chip)}</li>
            ))}
          </ul>
        </details>
      ) : null}
      {result.missing_facts.length ? (
        <p>
          <span className="font-semibold">{t("Check.missing")}: </span>
          {result.missing_facts.map(factLabel).join(", ")}
        </p>
      ) : null}
      <p className="text-sm text-muted-foreground">{t("Common.resultDisclaimer")}</p>
      <div className="flex flex-wrap gap-2">
        <ChecklistToggle
          schemeId={result.scheme_id}
          addLabel={t("Check.addChecklist")}
          addedLabel={t("Check.inChecklist")}
        />
        <Link
          href={`/${lang}/schemes/${result.scheme_id}/`}
          className="inline-flex min-h-11 items-center rounded-[var(--radius-sm)] px-3 font-medium text-primary underline underline-offset-4"
        >
          {t("Check.viewScheme")}
        </Link>
      </div>
    </article>
  );
}
