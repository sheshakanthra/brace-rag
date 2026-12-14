"use client";

import { useTranslations } from "next-intl";
import { ApiError } from "@/lib/api/client";
import { Icon } from "./Icon";

/** Error with a retry. Offline and rate-limit get their own plain message. Never used for abstention. */
export function ErrorState({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const t = useTranslations("Common");
  const e = error instanceof ApiError ? error : null;
  const message = e?.offline
    ? t("offline")
    : e?.status === 429
      ? t("rateLimited", { seconds: e.retryAfterS ?? 60 })
      : (e?.titleLocalized ?? t("error"));
  return (
    <div
      role="alert"
      className="flex flex-col gap-3 rounded-[var(--radius)] border-2 border-destructive bg-surface p-4"
    >
      <p className="flex items-start gap-2 font-medium text-destructive">
        <Icon name="alert" className="mt-0.5" />
        {message}
      </p>
      <button
        type="button"
        onClick={onRetry}
        className="inline-flex min-h-11 items-center self-start rounded-[var(--radius-sm)] border-2 border-input bg-surface px-4 font-medium hover:bg-muted"
      >
        {t("retry")}
      </button>
    </div>
  );
}
