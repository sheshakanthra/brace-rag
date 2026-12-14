import Link from "next/link";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Icon, type IconName } from "@/components/Icon";
import type { AppLocale } from "@/i18n/routing";
import { schemes } from "@/lib/content";

type Props = { params: Promise<{ locale: AppLocale }> };

export default async function HomePage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("Home");

  const ctas: { href: string; title: string; hint: string; icon: IconName; primary: boolean }[] = [
    {
      href: "check",
      title: t("ctaCheck"),
      hint: t("ctaCheckHint"),
      icon: "clipboard",
      primary: true,
    },
    { href: "ask", title: t("ctaAsk"), hint: t("ctaAskHint"), icon: "message", primary: false },
  ];
  const steps = [1, 2, 3] as const;
  const trust: { key: "trust1" | "trust2" | "trust3"; icon: IconName }[] = [
    { key: "trust1", icon: "file" },
    { key: "trust2", icon: "shield" },
    { key: "trust3", icon: "checkCircle" },
  ];

  return (
    <div className="flex flex-col gap-10">
      <section aria-labelledby="home-title" className="flex flex-col gap-4">
        <h1
          id="home-title"
          className="text-3xl font-bold leading-tight text-foreground sm:text-4xl"
        >
          {t("tagline")}
        </h1>
        <p className="max-w-prose text-lg text-muted-foreground">{t("lead")}</p>
        <ul className="grid gap-4 sm:grid-cols-2">
          {ctas.map((c) => (
            <li key={c.href}>
              <Link
                href={`/${locale}/${c.href}/`}
                className={`flex min-h-24 items-start gap-4 rounded-[var(--radius)] border-2 p-5 transition-colors ${
                  c.primary
                    ? "border-primary bg-primary text-primary-foreground hover:bg-primary-hover"
                    : "border-primary bg-surface text-primary hover:bg-primary-soft"
                }`}
              >
                <Icon name={c.icon} size={32} />
                <span className="flex flex-col gap-1">
                  <span className="text-xl font-bold">{c.title}</span>
                  <span className={c.primary ? "text-primary-foreground" : "text-foreground"}>
                    {c.hint}
                  </span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
        <Link
          href={`/${locale}/schemes/`}
          className="inline-flex min-h-11 items-center gap-1 self-start font-medium text-primary underline underline-offset-4"
        >
          {t("ctaSchemes", { count: schemes.length })}
          <Icon name="chevronRight" size={18} />
        </Link>
      </section>

      <section aria-labelledby="how-title" className="flex flex-col gap-4">
        <h2 id="how-title" className="text-2xl font-bold">
          {t("howTitle")}
        </h2>
        <ol className="grid gap-4 sm:grid-cols-3">
          {steps.map((n) => (
            <li
              key={n}
              className="flex gap-3 rounded-[var(--radius)] border border-border bg-surface p-4"
            >
              <span
                aria-hidden="true"
                className="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary-soft font-bold text-primary"
              >
                {n}
              </span>
              <span className="flex flex-col gap-1">
                <span className="font-semibold">{t(`step${n}Title`)}</span>
                <span className="text-muted-foreground">{t(`step${n}Body`)}</span>
              </span>
            </li>
          ))}
        </ol>
      </section>

      <section
        aria-labelledby="trust-title"
        className="flex flex-col gap-3 rounded-[var(--radius)] bg-primary-soft p-5"
      >
        <h2 id="trust-title" className="text-xl font-bold text-primary">
          {t("trustTitle")}
        </h2>
        <ul className="flex flex-col gap-2">
          {trust.map(({ key, icon }) => (
            <li key={key} className="flex items-start gap-2">
              <Icon name={icon} className="mt-1 text-primary" />
              <span>{t(key)}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
