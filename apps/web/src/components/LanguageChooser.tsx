import type { AppLocale } from "@/i18n/routing";

export type ChooserOption = {
  locale: AppLocale;
  /** Language name in its own script, e.g. "தமிழ்". */
  label: string;
  /** Heading in that language. */
  heading: string;
  /** Tagline in that language. */
  tagline: string;
};

/**
 * Bilingual language chooser for "/". Each option is written in its own language and marked with
 * `lang`, so screen readers pronounce it correctly. Plain <a> links: "/" and "/[locale]" are separate
 * root layouts, so this is a full navigation anyway.
 */
export function LanguageChooser({ options }: { options: readonly ChooserOption[] }) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2">
      {options.map((o) => (
        <li key={o.locale} lang={o.locale} className="rounded-lg border p-4">
          <p className="mb-1 font-semibold">{o.heading}</p>
          <p className="mb-3">{o.tagline}</p>
          <a
            href={`/${o.locale}/`}
            hrefLang={o.locale}
            className="inline-flex min-h-11 min-w-11 items-center rounded-md border px-4 py-2 font-semibold underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2"
          >
            {o.label}
          </a>
        </li>
      ))}
    </ul>
  );
}
