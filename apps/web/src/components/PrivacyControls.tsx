"use client";

import { useState } from "react";
import { clearAll, setRemembered, useRemembered } from "@/lib/storage";
import { Icon } from "./Icon";

export type PrivacyLabels = {
  remember: string;
  rememberHelp: string;
  clear: string;
  cleared: string;
};

/**
 * "Remember on this device" (off by default) and "Clear my data" (docs/07 §6, 07.7). Labels come from
 * the server so static pages need no client-side i18n runtime.
 */
export function PrivacyControls({ labels }: { labels: PrivacyLabels }) {
  const t = (k: keyof PrivacyLabels) => labels[k];
  const remember = useRemembered();
  const [cleared, setCleared] = useState(false);

  return (
    <div className="flex flex-col gap-2">
      <label className="flex min-h-11 cursor-pointer items-start gap-3">
        <input
          type="checkbox"
          className="mt-1 size-5 accent-[var(--primary)]"
          checked={remember}
          onChange={(e) => {
            setRemembered(e.target.checked);
            setCleared(false);
          }}
        />
        <span>
          <span className="font-medium">{t("remember")}</span>
          <span className="block text-sm text-muted-foreground">{t("rememberHelp")}</span>
        </span>
      </label>
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={() => {
            clearAll();
            setCleared(true);
          }}
          className="inline-flex min-h-11 items-center gap-2 rounded-[var(--radius-sm)] border border-destructive px-4 py-2 font-medium text-destructive hover:bg-muted"
        >
          <Icon name="trash" />
          {t("clear")}
        </button>
        <p role="status" aria-live="polite" className="text-sm">
          {cleared ? t("cleared") : ""}
        </p>
      </div>
    </div>
  );
}
