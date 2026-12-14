"use client";

import { useTranslations } from "next-intl";
import type { Stage } from "@/lib/api/hooks";
import { Icon } from "./Icon";

export const STAGES: readonly Stage[] = [
  "understanding",
  "retrieving",
  "checking_eligibility",
  "generating",
  "verifying",
];

/** Progress of a question: stages so far, the current one announced politely to screen readers. */
export function ProgressStages({ current }: { current: Stage }) {
  const t = useTranslations("Ask");
  const at = STAGES.indexOf(current);
  return (
    <div className="flex flex-col gap-2 rounded-[var(--radius)] border border-border bg-surface p-4">
      <p role="status" aria-live="polite" className="text-lg font-semibold text-primary">
        {t(`stage${current}`)}
      </p>
      <ol className="flex flex-col gap-1" aria-hidden="true">
        {STAGES.map((s, i) => (
          <li
            key={s}
            className={`flex items-center gap-2 ${i > at ? "text-muted-foreground" : ""}`}
          >
            {i < at ? (
              <Icon name="check" size={18} className="text-eligible" />
            ) : i === at ? (
              <span className="size-[18px] animate-pulse rounded-full bg-primary" />
            ) : (
              <span className="size-[18px] rounded-full border-2 border-border" />
            )}
            {t(`stage${s}`)}
          </li>
        ))}
      </ol>
    </div>
  );
}
