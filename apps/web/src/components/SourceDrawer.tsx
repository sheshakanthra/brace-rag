"use client";

import { useEffect, useRef } from "react";
import { useTranslations } from "next-intl";
import { useSource } from "@/lib/api/hooks";
import { Icon } from "./Icon";

/** What the drawer shows: a chunk to fetch (answers) or a quote the engine already gave (verdicts). */
export type SourceRef =
  | {
      kind: "chunk";
      n: number;
      chunkId: string;
      snippet: string;
      title: string;
      page: number;
      url: string | null;
    }
  | { kind: "quote"; n: number; quote: string; page: number; url: string | null; title?: string };

/** Mark the first occurrence of `needle` (whitespace-insensitive start) inside `text`. */
export function highlight(text: string, needle: string): [string, string, string] {
  const probe = needle.replace(/…$/, "").trim().slice(0, 80);
  const at = probe ? text.indexOf(probe) : -1;
  if (at < 0) return [text, "", ""];
  const end = Math.min(text.length, at + needle.replace(/…$/, "").length);
  return [text.slice(0, at), text.slice(at, end), text.slice(end)];
}

/**
 * SourceDrawer: a native modal <dialog> (focus trap, Esc to close, focus returns to the chip). For an
 * answer citation it loads the chunk from /v1/sources/{id}; for an engine cite it shows the quote.
 */
export function SourceDrawer({
  source,
  lang,
  onClose,
}: {
  source: SourceRef | null;
  lang: string;
  onClose: () => void;
}) {
  const t = useTranslations("Source");
  const tc = useTranslations("Common");
  const ref = useRef<HTMLDialogElement>(null);
  const chunk = useSource(source?.kind === "chunk" ? source.chunkId : null);

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (source && !d.open) d.showModal?.();
    if (!source && d.open) d.close();
  }, [source]);

  const data = chunk.data;
  const title =
    source?.kind === "chunk"
      ? (lang === "ta" && data?.title.ta) || data?.title.en || source.title
      : source?.title;
  const page = data ? data.page_start : source?.page;
  const url = data?.page_url ?? source?.url ?? null;
  const quote = source?.kind === "chunk" ? source.snippet : (source?.quote ?? "");
  const parts = data ? highlight(data.text, source?.kind === "chunk" ? source.snippet : "") : null;

  return (
    <dialog
      ref={ref}
      onClose={onClose}
      aria-labelledby="source-title"
      className="m-0 ml-auto h-dvh max-h-dvh w-full max-w-lg overflow-y-auto bg-surface p-0 text-foreground shadow-xl sm:rounded-l-[var(--radius)]"
    >
      {source ? (
        <div className="flex flex-col gap-4 p-5">
          <div className="flex items-start justify-between gap-3">
            <h2 id="source-title" className="text-xl font-bold">
              {t("title")} [{source.n}]
            </h2>
            <button
              type="button"
              onClick={() => ref.current?.close()}
              className="inline-flex min-h-11 min-w-11 items-center justify-center gap-1 rounded-[var(--radius-sm)] border border-input px-3"
            >
              <Icon name="x" />
              {tc("close")}
            </button>
          </div>
          {title ? <p className="font-semibold">{title}</p> : null}
          <p className="text-muted-foreground">
            {page !== undefined ? t("pageOne", { n: page }) : null}
            {data?.published_on ? ` · ${t("published", { date: data.published_on })}` : null}
          </p>
          <section aria-labelledby="source-quote" className="flex flex-col gap-2">
            <h3 id="source-quote" className="font-semibold">
              {t("quote")}
            </h3>
            {chunk.isLoading ? (
              <p aria-busy="true">{tc("loading")}</p>
            ) : chunk.isError ? (
              <>
                <p role="alert">{t("notFound")}</p>
                <blockquote className="whitespace-pre-wrap border-l-4 border-accent bg-muted p-3">
                  {quote}
                </blockquote>
              </>
            ) : parts ? (
              <p className="whitespace-pre-wrap rounded-[var(--radius-sm)] bg-muted p-3">
                {parts[0]}
                {parts[1] ? (
                  <mark className="bg-primary-soft px-0.5 text-foreground">{parts[1]}</mark>
                ) : null}
                {parts[2]}
              </p>
            ) : (
              <blockquote className="whitespace-pre-wrap border-l-4 border-accent bg-muted p-3">
                {quote}
              </blockquote>
            )}
          </section>
          {url ? (
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-11 items-center gap-2 self-start rounded-[var(--radius-sm)] bg-primary px-4 py-2 font-semibold text-primary-foreground hover:bg-primary-hover"
            >
              <Icon name="external" />
              {page !== undefined ? t("openPdf", { n: page }) : t("openDoc")}
            </a>
          ) : null}
        </div>
      ) : null}
    </dialog>
  );
}
