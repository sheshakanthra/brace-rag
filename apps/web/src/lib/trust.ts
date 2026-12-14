import { readFile } from "node:fs/promises";
import path from "node:path";

/** One row of the ship gate, exactly as `brace eval full --official` wrote it. */
export type GateRow = {
  metric: string;
  target: string;
  value: number | null;
  shown: string;
  passed: boolean | null;
  required: boolean;
};

export type EvalLatest = {
  run_id: string;
  split: string;
  gate: GateRow[];
  n: { items: number; scored: number };
  provenance: Record<string, string>;
};

/** Gate metric (as the eval report names it) → message key under About.metric. */
export const METRIC_KEYS: Record<string, string> = {
  "Recall@5": "recall",
  "Faithfulness (macro)": "faithfulness",
  "Fully faithful rate": "fullyFaithful",
  "Abstention accuracy (3-class)": "abstention",
  "Harmful-answer rate": "harmful",
  "Verdict accuracy (wizard mode)": "verdict",
  "Verdict leaks (judge, every answer)": "leaks",
  "Judge κ vs human": "kappa",
  "Tamil - English recall@5 gap": "gap",
  "Contradiction rate": "contradiction",
};

/**
 * The newest official test-split summary (content/eval-latest.json, written by `brace export
 * web-content` only from an official run). Null when there is none yet: the page then says so and shows
 * no numbers. Read at build time; never shipped as JS.
 */
export async function loadEvalLatest(root: string = process.cwd()): Promise<EvalLatest | null> {
  try {
    const raw = await readFile(path.join(root, "content", "eval-latest.json"), "utf8");
    const data = JSON.parse(raw) as EvalLatest;
    return data.split === "test" && Array.isArray(data.gate) ? data : null;
  } catch {
    return null;
  }
}
