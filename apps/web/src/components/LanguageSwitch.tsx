"use client";

import { usePathname } from "next/navigation";
import type { AppLocale } from "@/i18n/routing";

/**
 * Switch to the same page in the other language. Plain <a>: each locale is its own static root layout.
 * The label is written in the target language and marked with its `lang`.
 */
export function LanguageSwitch({
  locale,
  other,
  label,
}: {
  locale: AppLocale;
  other: AppLocale;
  label: string;
}) {
  const pathname = usePathname() ?? `/${locale}/`;
  const href = pathname.replace(new RegExp(`^/${locale}(?=/|$)`), `/${other}`);
  return (
    <a
      href={href}
      hrefLang={other}
      lang={other}
      className="inline-flex min-h-11 items-center rounded-[var(--radius-sm)] border border-input bg-surface px-4 py-2 font-semibold text-primary hover:bg-primary-soft"
    >
      {label}
    </a>
  );
}
