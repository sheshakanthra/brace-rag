import type { SchemeResult, Verdict } from "./api/client";

/** The three result groups, in display order. Driven only by the engine's `verdict` field. */
export type VerdictGroup = "eligible" | "maybe" | "not";

const GROUP: Record<Verdict, VerdictGroup> = {
  ELIGIBLE: "eligible",
  UNKNOWN: "maybe",
  NOT_ELIGIBLE: "not",
};

export const GROUP_ORDER: readonly VerdictGroup[] = ["eligible", "maybe", "not"];

/** Map an engine verdict to its group. Any value the engine does not send is a programming error. */
export function verdictGroup(verdict: Verdict): VerdictGroup {
  const group = GROUP[verdict];
  if (!group) throw new Error(`unknown verdict ${String(verdict)}`);
  return group;
}

/** Split engine results into the three groups, keeping the engine's order inside each. */
export function groupResults(
  results: readonly SchemeResult[],
): Record<VerdictGroup, SchemeResult[]> {
  const out: Record<VerdictGroup, SchemeResult[]> = { eligible: [], maybe: [], not: [] };
  for (const r of results) out[verdictGroup(r.verdict)].push(r);
  return out;
}

/** The scheme name in the page language, falling back to English when Tamil is missing. */
export function localName(name: { en: string; ta?: string | null }, lang: string): string {
  return lang === "ta" && name.ta ? name.ta : name.en;
}
