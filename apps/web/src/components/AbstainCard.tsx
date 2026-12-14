"use client";

import type { ReactNode } from "react";
import { useTranslations } from "next-intl";
import type { Citation } from "@/lib/api/client";
import { Icon, type IconName } from "./Icon";

export type AbstainReason =
  | "MISSING_FACTS"
  | "RULE_UNCLEAR"
  | "RULE_UNVERIFIED"
  | "LOW_RETRIEVAL_CONFIDENCE"
  | "UNGROUNDED_ANSWER"
  | "OUT_OF_SCOPE"
  | "CONFLICTING_SOURCES"
  | "DECISION_REQUEST"
  | "SERVICE_DEGRADED";

const ICON: Record<AbstainReason, IconName> = {
  MISSING_FACTS: "clipboard",
  RULE_UNCLEAR: "help",
  RULE_UNVERIFIED: "shield",
  LOW_RETRIEVAL_CONFIDENCE: "search",
  UNGROUNDED_ANSWER: "alert",
  OUT_OF_SCOPE: "info",
  CONFLICTING_SOURCES: "file",
  DECISION_REQUEST: "building",
  SERVICE_DEGRADED: "wifiOff",
};

/**
 * Abstention is a first-class answer, not an error: an icon, a plain title, why, and what to do next
 * (answer these questions / ask the office / read these sources). One card per reason code.
 */
export function AbstainCard({
  reason,
  sources,
  onSource,
  children,
}: {
  reason: AbstainReason;
  sources: Citation[];
  onSource: (c: Citation) => void;
  children?: ReactNode;
}) {
  const t = useTranslations("Abstain");
  const officeReasons: AbstainReason[] = [
    "RULE_UNCLEAR",
    "RULE_UNVERIFIED",
    "UNGROUNDED_ANSWER",
    "CONFLICTING_SOURCES",
    "DECISION_REQUEST",
  ];
  return (
    <section
      data-reason={reason}
      aria-labelledby="abstain-title"
      className="flex flex-col gap-3 rounded-[var(--radius)] border-2 border-maybe-border bg-maybe-bg p-5 text-foreground"
    >
      <h2 id="abstain-title" className="flex items-start gap-2 text-xl font-bold text-maybe">
        <Icon name={ICON[reason]} size={26} />
        {t(`${reason}.title`)}
      </h2>
      <p>{t(`${reason}.body`)}</p>
      <div className="rounded-[var(--radius-sm)] bg-surface p-3">
        <h3 className="font-semibold">{t("nextSteps")}</h3>
        <ul className="mt-1 flex list-disc flex-col gap-1 pl-6">
          <li>{t(`${reason}.next`)}</li>
          {officeReasons.includes(reason) ? <li>{t("office")}</li> : null}
          {reason === "LOW_RETRIEVAL_CONFIDENCE" ? <li>{t("rephrase")}</li> : null}
        </ul>
      </div>
      {children}
      {sources.length ? (
        <div className="flex flex-col gap-2">
          <h3 className="font-semibold">{t("sourcesOnly")}</h3>
          <ul className="flex flex-col gap-2">
            {sources.map((c) => (
              <li key={c.chunk_id}>
                <button
                  type="button"
                  onClick={() => onSource(c)}
                  className="flex min-h-11 w-full items-start gap-2 rounded-[var(--radius-sm)] border border-border bg-surface p-3 text-left hover:bg-muted"
                >
                  <Icon name="file" className="mt-1 text-primary" />
                  <span>
                    <span className="font-semibold">
                      [{c.n}] {c.title}
                    </span>
                    <span className="block text-muted-foreground">{c.snippet}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}
