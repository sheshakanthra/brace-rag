/**
 * Static content exported by `brace export web-content` (apps/web/content/schemes.json). Imported at
 * build time by server components only, so it never adds to the client bundle.
 */
import data from "../../content/schemes.json";

export type Bi = { en: string; ta: string };
export type ContentCite = { doc_id: string; page: number; quote: string; url: string | null };
export type RuleNode = {
  kind: "all" | "any" | "not" | "cond" | "unclear";
  text: Bi;
  cite: ContentCite | null;
  children: RuleNode[];
};
export type CitedLine = Bi & { cite: ContentCite | null };
export type SchemeContent = {
  id: string;
  names: Bi;
  level: "state" | "central" | "central_state";
  department: Bi;
  categories: string[];
  beneficiary_tags: string[];
  scheme_status: string;
  rule: {
    status: string;
    version: number;
    eligibility: RuleNode;
    exclusions: RuleNode | null;
    benefit: CitedLine | null;
    documents: CitedLine[];
    how_to_apply: CitedLine | null;
  } | null;
  sources: { doc_id: string; title: Bi; url: string; published_on: string | null }[];
};

const content = data as unknown as { rules_version: string; schemes: SchemeContent[] };

export const schemes: readonly SchemeContent[] = content.schemes;
export const rulesVersion: string = content.rules_version;

/** One scheme by id, or undefined. */
export function schemeById(id: string): SchemeContent | undefined {
  return schemes.find((s) => s.id === id);
}

/** The value of a bilingual text in the page language. */
export function pick(bi: Bi, lang: string): string {
  return lang === "ta" ? bi.ta : bi.en;
}

/** What the directory and checklist need on the client: small, serializable rows. */
export type SchemeRow = {
  id: string;
  names: Bi;
  level: SchemeContent["level"];
  tags: string[];
  categories: string[];
  benefit: string | null;
  /** Lower-cased search text: both names, the id, tags and categories. */
  haystack: string;
};

/** Rows for client components, in the page language. */
export function schemeRows(lang: string): SchemeRow[] {
  return schemes.map((s) => ({
    id: s.id,
    names: s.names,
    level: s.level,
    tags: s.beneficiary_tags,
    categories: s.categories,
    benefit: s.rule?.benefit ? pick(s.rule.benefit, lang) : null,
    haystack: [
      s.names.en,
      s.names.ta,
      s.id.replace(/-/g, " "),
      ...s.beneficiary_tags,
      ...s.categories,
    ]
      .join(" ")
      .toLowerCase(),
  }));
}
