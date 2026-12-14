"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { useTranslations } from "next-intl";
import { Icon } from "@/components/Icon";
import type { SchemeRow } from "@/lib/content";

/** Lower-case, strip punctuation; Tamil letters are kept as typed. */
export function normalize(s: string): string {
  return s
    .toLowerCase()
    .replace(/[^\p{L}\p{M}\p{N}\s]/gu, " ")
    .replace(/\s+/g, " ")
    .trim();
}

/** Rows whose search text has every word of the query, filtered by tag and level. */
export function filterRows(rows: SchemeRow[], q: string, tag: string, level: string): SchemeRow[] {
  const words = normalize(q).split(" ").filter(Boolean);
  return rows.filter(
    (r) =>
      (tag === "" || r.tags.includes(tag)) &&
      (level === "" || r.level === level) &&
      words.every((w) => normalize(r.haystack).includes(w)),
  );
}

/** Directory search (TA/EN/Tanglish words in names, tags and ids) with who-it's-for and level filters. */
export function SchemeFilters({
  rows,
  lang,
  tags,
}: {
  rows: SchemeRow[];
  lang: string;
  tags: string[];
}) {
  const t = useTranslations("Schemes");
  const [q, setQ] = useState("");
  const [tag, setTag] = useState("");
  const [level, setLevel] = useState("");
  const shown = useMemo(() => filterRows(rows, q, tag, level), [rows, q, tag, level]);
  const other = lang === "ta" ? "en" : "ta";
  const control =
    "min-h-12 w-full rounded-[var(--radius-sm)] border-2 border-input bg-surface px-3 text-lg";

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-3 md:grid-cols-3">
        <label className="flex flex-col gap-1 font-medium md:col-span-3">
          {t("searchLabel")}
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder={t("searchPlaceholder")}
            className={control}
          />
        </label>
        <label className="flex flex-col gap-1 font-medium">
          {t("whoLabel")}
          <select value={tag} onChange={(e) => setTag(e.target.value)} className={control}>
            <option value="">{t("any")}</option>
            {tags.map((x) => (
              <option key={x} value={x}>
                {t(`tag.${x}`)}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 font-medium">
          {t("levelLabel")}
          <select value={level} onChange={(e) => setLevel(e.target.value)} className={control}>
            <option value="">{t("anyLevel")}</option>
            {(["state", "central", "central_state"] as const).map((x) => (
              <option key={x} value={x}>
                {t(`level.${x}`)}
              </option>
            ))}
          </select>
        </label>
        <div className="flex items-end">
          <button
            type="button"
            onClick={() => {
              setQ("");
              setTag("");
              setLevel("");
            }}
            className="inline-flex min-h-12 items-center rounded-[var(--radius-sm)] border-2 border-input bg-surface px-4 font-medium hover:bg-muted"
          >
            {t("clear")}
          </button>
        </div>
      </div>
      <p role="status" aria-live="polite" className="font-semibold">
        {t("shown", { count: shown.length })}
      </p>
      <ul className="grid gap-3 md:grid-cols-2">
        {shown.map((r) => (
          <li key={r.id}>
            <Link
              href={`/${lang}/schemes/${r.id}/`}
              className="flex h-full flex-col gap-2 rounded-[var(--radius)] border border-border bg-surface p-4 hover:border-primary"
            >
              <span className="text-lg font-bold text-primary">
                {lang === "ta" ? r.names.ta : r.names.en}
              </span>
              <span lang={other} className="text-muted-foreground">
                {other === "ta" ? r.names.ta : r.names.en}
              </span>
              <span className="text-sm">{t(`level.${r.level}`)}</span>
              {r.benefit ? (
                <span>
                  <span className="font-semibold">{t("benefit")}: </span>
                  {r.benefit}
                </span>
              ) : null}
              <span className="mt-auto inline-flex items-center gap-1 font-medium text-primary">
                {t("open")}
                <Icon name="chevronRight" size={18} />
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
