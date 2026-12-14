"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { useFeedback } from "@/lib/api/hooks";
import { Icon } from "./Icon";

/** Helpful / not helpful for one answer (POST /v1/feedback). One vote per answer. */
export function FeedbackButtons({ traceId }: { traceId: string }) {
  const t = useTranslations("Ask");
  const feedback = useFeedback();
  const [sent, setSent] = useState(false);

  const vote = (helpful: boolean) => {
    setSent(true);
    feedback.mutate({ trace_id: traceId, helpful });
  };

  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="font-medium">{t("feedbackPrompt")}</span>
      {sent ? (
        <p role="status" className="text-primary">
          {t("feedbackThanks")}
        </p>
      ) : (
        <>
          <button
            type="button"
            onClick={() => vote(true)}
            className="inline-flex min-h-11 items-center gap-2 rounded-[var(--radius-sm)] border-2 border-input bg-surface px-3 hover:bg-muted"
          >
            <Icon name="thumbUp" />
            {t("helpful")}
          </button>
          <button
            type="button"
            onClick={() => vote(false)}
            className="inline-flex min-h-11 items-center gap-2 rounded-[var(--radius-sm)] border-2 border-input bg-surface px-3 hover:bg-muted"
          >
            <Icon name="thumbDown" />
            {t("notHelpful")}
          </button>
        </>
      )}
    </div>
  );
}
