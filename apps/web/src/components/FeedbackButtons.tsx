"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { useFeedback } from "@/lib/api/hooks";
import { Icon } from "./Icon";

/**
 * Helpful / not helpful for one answer (POST /v1/feedback). One vote per answer. When the server
 * allows it (`features.share_question`), the person may also share their question; it is sent only
 * if they tick the box, which starts unticked, and the server stores it with personal details removed.
 */
export function FeedbackButtons({
  traceId,
  question,
  canShare = false,
}: {
  traceId: string;
  question?: string;
  canShare?: boolean;
}) {
  const t = useTranslations("Ask");
  const feedback = useFeedback();
  const [sent, setSent] = useState(false);
  const [share, setShare] = useState(false);
  const offer = canShare && Boolean(question);

  const vote = (helpful: boolean) => {
    setSent(true);
    feedback.mutate({
      trace_id: traceId,
      helpful,
      ...(offer && share ? { question } : {}),
    });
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
          {offer ? (
            <label className="flex w-full items-start gap-2 text-sm text-muted-foreground">
              <input
                type="checkbox"
                checked={share}
                onChange={(e) => setShare(e.target.checked)}
                className="mt-1 size-5 accent-[var(--primary)]"
              />
              {t("shareQuestion")}
            </label>
          ) : null}
        </>
      )}
    </div>
  );
}
