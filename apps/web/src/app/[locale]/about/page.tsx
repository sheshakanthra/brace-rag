import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Icon } from "@/components/Icon";
import type { AppLocale } from "@/i18n/routing";
import { rulesVersion, schemes } from "@/lib/content";
import { loadEvalLatest, METRIC_KEYS } from "@/lib/trust";

type Props = { params: Promise<{ locale: AppLocale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale });
  return { title: `${t("About.title")} · ${t("Meta.appName")}` };
}

/** Trust page: held-out test numbers vs targets (only from a real official run), method, limits, versions. */
export default async function AboutPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("About");
  const latest = await loadEvalLatest();
  const section = "flex flex-col gap-2 rounded-[var(--radius)] border border-border bg-surface p-5";

  return (
    <div className="flex flex-col gap-5">
      <h1 className="text-3xl font-bold">{t("title")}</h1>
      <p className="max-w-prose text-lg">{t("intro")}</p>

      <section className={section} aria-labelledby="metrics">
        <h2 id="metrics" className="text-xl font-bold">
          {t("metricsTitle")}
        </h2>
        {latest ? (
          <>
            <p>
              {t("metricsIntro", {
                n: latest.n.scored,
                run: latest.run_id,
                date: latest.provenance.date ?? latest.run_id.slice(0, 10),
              })}
            </p>
            {/* Scrolls sideways on narrow phones: focusable so keyboard users can scroll it (WCAG 2.1.1). */}
            <div
              className="overflow-x-auto rounded-[var(--radius-sm)]"
              tabIndex={0}
              role="region"
              aria-labelledby="metrics"
            >
              <table className="w-full border-collapse text-left">
                <thead>
                  <tr className="border-b-2 border-border">
                    <th scope="col" className="py-2 pr-3">
                      {t("colMetric")}
                    </th>
                    <th scope="col" className="py-2 pr-3">
                      {t("colTarget")}
                    </th>
                    <th scope="col" className="py-2 pr-3">
                      {t("colResult")}
                    </th>
                    <th scope="col" className="py-2">
                      {t("colStatus")}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {latest.gate.map((g) => (
                    <tr key={g.metric} className="border-b border-border align-top">
                      <th scope="row" className="py-2 pr-3 font-normal">
                        {METRIC_KEYS[g.metric] ? t(`metric.${METRIC_KEYS[g.metric]}`) : g.metric}
                      </th>
                      <td className="py-2 pr-3 tabular-nums">{g.target}</td>
                      <td className="py-2 pr-3 tabular-nums">{g.shown || "–"}</td>
                      <td className="py-2">
                        {g.passed === null ? (
                          <span>{t("notMeasured")}</span>
                        ) : g.passed ? (
                          <span className="inline-flex items-center gap-1 text-eligible">
                            <Icon name="checkCircle" size={18} />
                            {t("pass")}
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-not">
                            <Icon name="xCircle" size={18} />
                            {t("fail")}
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : (
          <p role="note">{t("notYet")}</p>
        )}
      </section>

      <section className={section} aria-labelledby="method">
        <h2 id="method" className="text-xl font-bold">
          {t("methodTitle")}
        </h2>
        <ul className="flex list-disc flex-col gap-2 pl-6">
          <li>{t("method1")}</li>
          <li>{t("method2")}</li>
          <li>{t("method3")}</li>
        </ul>
      </section>

      <section className={section} aria-labelledby="golden">
        <h2 id="golden" className="text-xl font-bold">
          {t("goldenTitle")}
        </h2>
        <p>{t("golden")}</p>
      </section>

      <section className={section} aria-labelledby="limits">
        <h2 id="limits" className="text-xl font-bold">
          {t("limitsTitle")}
        </h2>
        <ul className="flex list-disc flex-col gap-2 pl-6">
          <li>{t("limit1", { count: schemes.length })}</li>
          <li>{t("limit2")}</li>
          <li>{t("limit3")}</li>
        </ul>
      </section>

      <section className={section} aria-labelledby="versions">
        <h2 id="versions" className="text-xl font-bold">
          {t("versionsTitle")}
        </h2>
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
          <dt className="font-semibold">{t("rules")}</dt>
          <dd className="font-mono">{rulesVersion}</dd>
          {latest ? (
            <>
              <dt className="font-semibold">{t("run")}</dt>
              <dd className="font-mono">{latest.run_id}</dd>
            </>
          ) : null}
        </dl>
      </section>
    </div>
  );
}
