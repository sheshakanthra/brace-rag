import type { FactOut, FactValue } from "./api/client";
import { formatInr } from "./income";

type T = (key: "Check.yes" | "Check.no") => string;

/** A fact value as the person would say it: "Yes", the enum label, "₹1,20,000", "2 years". */
export function describeFact(def: FactOut | undefined, value: FactValue, t: T): string {
  if (typeof value === "boolean") return value ? t("Check.yes") : t("Check.no");
  const labelOf = (v: string) => def?.values?.find((o) => o.value === v)?.label ?? v;
  if (Array.isArray(value)) return value.map(labelOf).join(", ");
  if (typeof value === "number") {
    if (def?.type === "money_inr") return `₹${formatInr(value)}`;
    return def?.unit ? `${value} ${def.unit}` : String(value);
  }
  return def?.values ? labelOf(value) : value;
}
