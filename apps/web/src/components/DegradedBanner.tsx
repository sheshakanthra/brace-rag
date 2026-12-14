"use client";

import { useTranslations } from "next-intl";
import { Icon } from "./Icon";

/** Sources-only mode: the LLM chain is down but documents can still be shown. */
export function DegradedBanner() {
  const t = useTranslations("Common");
  return (
    <div
      role="status"
      className="flex items-start gap-2 rounded-[var(--radius)] border border-maybe-border bg-maybe-bg px-4 py-3 text-maybe"
    >
      <Icon name="alert" className="mt-0.5" />
      <p>{t("degraded")}</p>
    </div>
  );
}
