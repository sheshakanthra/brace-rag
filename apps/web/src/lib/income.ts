/** Income entry helpers. The engine wants rupees per year; people often know a monthly figure. */
export type IncomePeriod = "monthly" | "annual";

/** Rupees per year from what the person typed. Returns null for anything that is not a whole number >= 0. */
export function toAnnual(raw: string, period: IncomePeriod): number | null {
  const digits = raw.replace(/[,\s₹]/g, "");
  if (!/^\d{1,12}$/.test(digits)) return null;
  const n = Number(digits);
  return period === "monthly" ? n * 12 : n;
}

/** Indian digit grouping: 120000 -> "1,20,000" (lakh / crore style). */
export function formatInr(n: number): string {
  return new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 }).format(n);
}
