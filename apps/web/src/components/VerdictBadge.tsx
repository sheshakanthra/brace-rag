import type { Verdict } from "@/lib/api/client";
import { verdictGroup } from "@/lib/verdict";
import { Icon, type IconName } from "./Icon";

const STYLE: Record<ReturnType<typeof verdictGroup>, { icon: IconName; cls: string }> = {
  eligible: { icon: "checkCircle", cls: "border-eligible-border bg-eligible-bg text-eligible" },
  maybe: { icon: "help", cls: "border-maybe-border bg-maybe-bg text-maybe" },
  not: { icon: "xCircle", cls: "border-not-border bg-not-bg text-not" },
};

/**
 * Verdict badge: icon + text, driven only by the engine's `verdict` field (never by LLM prose).
 * `label` is the localized verdict text (Verdict.<VERDICT> in messages).
 */
export function VerdictBadge({ verdict, label }: { verdict: Verdict; label: string }) {
  const { icon, cls } = STYLE[verdictGroup(verdict)];
  return (
    <span
      data-verdict={verdict}
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-semibold ${cls}`}
    >
      <Icon name={icon} size={18} />
      {label}
    </span>
  );
}
