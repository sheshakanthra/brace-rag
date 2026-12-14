"use client";

import { KEYS, save, useStored } from "@/lib/storage";
import { Icon } from "./Icon";

const NONE: string[] = [];

/** The checklist (scheme ids) as React state, kept in sync with storage. */
export function useChecklist(): string[] {
  const v = useStored<unknown>(KEYS.checklist, NONE);
  return Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : NONE;
}

/** Replace the checklist. */
export function writeChecklist(ids: string[]): void {
  save(KEYS.checklist, [...new Set(ids)]);
}

/** "Add to checklist" toggle button (aria-pressed). */
export function ChecklistToggle({
  schemeId,
  addLabel,
  addedLabel,
}: {
  schemeId: string;
  addLabel: string;
  addedLabel: string;
}) {
  const ids = useChecklist();
  const on = ids.includes(schemeId);
  return (
    <button
      type="button"
      aria-pressed={on}
      onClick={() => writeChecklist(on ? ids.filter((x) => x !== schemeId) : [...ids, schemeId])}
      className={`inline-flex min-h-11 items-center gap-2 rounded-[var(--radius-sm)] border px-3 font-medium ${
        on
          ? "border-primary bg-primary-soft text-primary"
          : "border-input bg-surface text-foreground hover:bg-muted"
      }`}
    >
      <Icon name={on ? "check" : "plus"} />
      {on ? addedLabel : addLabel}
    </button>
  );
}
