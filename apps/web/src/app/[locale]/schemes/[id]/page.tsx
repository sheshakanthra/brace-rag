import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { ChecklistToggle } from "@/components/ChecklistToggle";
import { Icon } from "@/components/Icon";
import { routing, type AppLocale } from "@/i18n/routing";
import {
  pick,
  schemeById,
  schemes,
  type CitedLine,
  type ContentCite,
  type RuleNode,
} from "@/lib/content";

type Props = { params: Promise<{ locale: AppLocale; id: string }> };

export const dynamicParams = false;

export function generateStaticParams() {
  return routing.locales.flatMap((locale) => schemes.map((s) => ({ locale, id: s.id })));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, id } = await params;
  const s = schemeById(id);
  const t = await getTranslations({ locale });
  return { title: s ? `${pick(s.names, locale)} · ${t("Meta.appName")}` : t("Meta.title") };
}

/** Static scheme page from content/schemes.json: benefit, rendered rules, documents, how to apply, sources. */
export default async function SchemePage({ params }: Props) {
  const { locale, id } = await params;
  setRequestLocale(locale);
  const s = schemeById(id);
  if (!s) notFound();
  const t = await getTranslations();
  const other = locale === "ta" ? "en" : "ta";

  const Cite = ({ cite }: { cite: ContentCite | null }) =>
    cite ? (
      <a
        href={cite.url ?? undefined}
        target="_blank"
        rel="noopener noreferrer"
        title={cite.quote}
        className="ml-1 inline-flex min-h-11 items-center gap-1 text-sm font-medium text-primary underline underline-offset-2"
      >
        {t("Scheme.citeLabel", { page: cite.page })}
        <Icon name="external" size={14} />
      </a>
    ) : null;

  const Line = ({ line }: { line: CitedLine }) => (
    <p>
      {pick(line, locale)}
      <Cite cite={line.cite} />
    </p>
  );

  const Node = ({ node }: { node: RuleNode }) =>
    node.kind === "cond" || node.kind === "unclear" ? (
      <li>
        {pick(node.text, locale)}
        <Cite cite={node.cite} />
      </li>
    ) : (
      <li>
        <span className="font-semibold">{pick(node.text, locale)}</span>
        <ul className="mt-1 flex list-disc flex-col gap-1 pl-6">
          {node.children.map((c, i) => (
            <Node key={i} node={c} />
          ))}
        </ul>
      </li>
    );

  const section = "flex flex-col gap-2 rounded-[var(--radius)] border border-border bg-surface p-5";
  return (
    <article className="flex flex-col gap-5">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold leading-tight">{pick(s.names, locale)}</h1>
        <p lang={other} className="text-lg text-muted-foreground">
          {pick(s.names, other)}
        </p>
        <p>
          <span className="font-semibold">{t("Scheme.department")}: </span>
          {pick(s.department, locale)} · {t(`Schemes.level.${s.level}`)}
        </p>
        <div className="flex flex-wrap gap-2">
          <Link
            href={`/${locale}/check/`}
            className="inline-flex min-h-12 items-center rounded-[var(--radius-sm)] bg-primary px-5 font-semibold text-primary-foreground hover:bg-primary-hover"
          >
            {t("Scheme.checkCta")}
          </Link>
          <ChecklistToggle
            schemeId={s.id}
            addLabel={t("Scheme.addChecklist")}
            addedLabel={t("Scheme.inChecklist")}
          />
        </div>
      </header>

      {!s.rule || s.rule.status !== "verified" ? (
        <p
          role="note"
          className="rounded-[var(--radius)] border-2 border-maybe-border bg-maybe-bg p-4 text-maybe"
        >
          {t("Scheme.unverified")}
        </p>
      ) : (
        <>
          {s.rule.benefit ? (
            <section className={section} aria-labelledby="benefit">
              <h2 id="benefit" className="text-xl font-bold">
                {t("Scheme.benefit")}
              </h2>
              <Line line={s.rule.benefit} />
            </section>
          ) : null}
          <section className={section} aria-labelledby="elig">
            <h2 id="elig" className="text-xl font-bold">
              {t("Scheme.eligibility")}
            </h2>
            <ul className="flex list-disc flex-col gap-1 pl-6">
              <Node node={s.rule.eligibility} />
            </ul>
          </section>
          {s.rule.exclusions ? (
            <section className={section} aria-labelledby="excl">
              <h2 id="excl" className="text-xl font-bold">
                {t("Scheme.exclusions")}
              </h2>
              <ul className="flex list-disc flex-col gap-1 pl-6">
                <Node node={s.rule.exclusions} />
              </ul>
            </section>
          ) : null}
          <section className={section} aria-labelledby="docs">
            <h2 id="docs" className="text-xl font-bold">
              {t("Scheme.documents")}
            </h2>
            {s.rule.documents.length ? (
              s.rule.documents.map((d, i) => <Line key={i} line={d} />)
            ) : (
              <p>{t("Scheme.documentsNone")}</p>
            )}
          </section>
          <section className={section} aria-labelledby="apply">
            <h2 id="apply" className="text-xl font-bold">
              {t("Scheme.howToApply")}
            </h2>
            {s.rule.how_to_apply ? (
              <Line line={s.rule.how_to_apply} />
            ) : (
              <p>{t("Scheme.howToApplyNone")}</p>
            )}
          </section>
          <p className="text-sm text-muted-foreground">
            {t("Scheme.ruleVersion", { version: s.rule.version })}
          </p>
        </>
      )}

      <section className={section} aria-labelledby="sources">
        <h2 id="sources" className="text-xl font-bold">
          {t("Scheme.sources")}
        </h2>
        <ul className="flex flex-col gap-1">
          {s.sources.map((src) => (
            <li key={src.doc_id}>
              <a
                href={src.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-11 items-center gap-2 text-primary underline underline-offset-4"
              >
                <Icon name="file" />
                {pick(src.title, locale)}
              </a>
            </li>
          ))}
        </ul>
      </section>
      <p role="note" className="font-medium">
        {t("Common.resultDisclaimer")}
      </p>
    </article>
  );
}
