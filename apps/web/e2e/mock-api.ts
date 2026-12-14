import type { Page, Route } from "@playwright/test";

/**
 * A mocked BRACE API for E2E runs (docs/08 shapes). The static export calls /api/v1/...; every route is
 * answered here, so no server, model or LLM is involved. The data is invented test fixture data, not
 * scheme facts: the UI only renders what the "engine" sends.
 */
type Lang = "ta" | "en";
const L = (lang: Lang, ta: string, en: string) => (lang === "ta" ? ta : en);

export const FACTS = (lang: Lang) => ({
  version: 1,
  facts: [
    {
      fact_id: "age_years",
      type: "integer",
      label: L(lang, "வயது", "Age"),
      question: L(lang, "உங்கள் வயது என்ன?", "How old are you?"),
      why: L(lang, "ஓய்வூதியங்களுக்கு வயது வரம்பு உண்டு.", "Pensions have an age limit."),
      sensitivity: "low",
      min: 0,
      max: 120,
      unit: "years",
    },
    {
      fact_id: "annual_family_income_inr",
      type: "money_inr",
      label: L(lang, "குடும்ப ஆண்டு வருமானம்", "Yearly family income"),
      question: L(lang, "உங்கள் குடும்ப வருமானம் என்ன?", "What is your family income?"),
      why: L(lang, "சில திட்டங்களுக்கு வருமான வரம்பு உண்டு.", "Some schemes have an income limit."),
      sensitivity: "medium",
      min: 0,
      max: 100000000,
      period: "annual",
    },
    {
      fact_id: "gender",
      type: "enum",
      label: L(lang, "பாலினம்", "Gender"),
      question: L(lang, "உங்கள் பாலினம் என்ன?", "What is your gender?"),
      why: L(lang, "சில திட்டங்கள் பெண்களுக்கானவை.", "Some schemes are for women."),
      sensitivity: "low",
      values: [
        { value: "female", label: L(lang, "பெண்", "Female") },
        { value: "male", label: L(lang, "ஆண்", "Male") },
      ],
    },
    {
      fact_id: "resident_of_tamil_nadu",
      type: "boolean",
      label: L(lang, "தமிழ்நாட்டில் வசிப்பவர்", "Lives in Tamil Nadu"),
      question: L(lang, "நீங்கள் தமிழ்நாட்டில் வசிக்கிறீர்களா?", "Do you live in Tamil Nadu?"),
      why: L(lang, "மாநிலத் திட்டங்களுக்குத் தேவை.", "State schemes need this."),
      sensitivity: "low",
    },
  ],
});

const ORDER = ["age_years", "annual_family_income_inr", "gender", "resident_of_tamil_nadu"];

const cite = {
  n: 1,
  doc_id: "fixture-doc",
  page: 4,
  quote: "Fixture quote for the age condition.",
  url: "https://example.org/fixture.pdf#page=4",
};

/** Engine stand-in: asks the next ≤ 3 unanswered facts; verdicts follow the answers. */
export function evaluate(body: {
  facts: Record<string, unknown>;
  asked: string[];
  declined: string[];
  lang: Lang;
}) {
  const { facts, declined, lang } = body;
  const missing = ORDER.filter(
    (f) =>
      !(f in facts) && !declined.includes(f) && !(f === "age_years" && "date_of_birth" in facts),
  );
  const defs = FACTS(lang).facts;
  const age = Number(facts.age_years ?? 0);
  const results = [
    {
      scheme_id: "fixture-pension",
      name: { en: "Fixture Old Age Pension", ta: "மாதிரி முதியோர் ஓய்வூதியம்" },
      verdict: age >= 60 ? "ELIGIBLE" : "age_years" in facts ? "NOT_ELIGIBLE" : "UNKNOWN",
      reason_code: age >= 60 ? null : "age_years" in facts ? "FAILED_CONDITIONS" : "MISSING_FACTS",
      reasons: [L(lang, `வயது ${age}: 60 அல்லது அதற்கு மேல் [1]`, `Age ${age} meets: 60 or more [1]`)],
      missing_facts: "age_years" in facts ? [] : ["age_years"],
      failed_conditions: [],
      cites: [cite],
      benefit: { text: L(lang, "மாதம் ₹1,000 (மாதிரி).", "₹1,000 a month (fixture)."), cite_n: 1 },
    },
    {
      scheme_id: "fixture-women",
      name: { en: "Fixture Women's Grant", ta: "மாதிரி மகளிர் உதவி" },
      verdict: "UNKNOWN",
      reason_code: "MISSING_FACTS",
      reasons: [],
      missing_facts: ["annual_family_income_inr"],
      failed_conditions: [],
      cites: [cite],
      benefit: null,
    },
    {
      scheme_id: "fixture-students",
      name: { en: "Fixture Student Aid", ta: "மாதிரி மாணவர் உதவி" },
      verdict: "NOT_ELIGIBLE",
      reason_code: "FAILED_CONDITIONS",
      reasons: [],
      missing_facts: [],
      failed_conditions: [],
      cites: [],
      benefit: null,
    },
  ];
  return {
    results,
    summary: { eligible: 0, maybe: 0, not_eligible: 0 },
    next_questions: missing.slice(0, 3).map((id) => ({
      fact_id: id,
      question: defs.find((d) => d.fact_id === id)!.question,
      why: L(lang, "1 திட்டத்துக்குத் தேவை", "Needed for 1 scheme"),
    })),
    facts_used: facts,
    as_of: "2026-12-14",
    rules_version: "fixture",
  };
}

const citation = {
  n: 1,
  chunk_id: "0123456789abcdef",
  doc_id: "fixture-doc",
  title: "Fixture policy note",
  published_on: "2026-03-01",
  page: 4,
  section: "eligibility",
  snippet: "Applicants aged 60 years and above",
  url: "https://example.org/fixture.pdf#page=4",
};

export const REASONS = [
  "MISSING_FACTS",
  "RULE_UNCLEAR",
  "RULE_UNVERIFIED",
  "LOW_RETRIEVAL_CONFIDENCE",
  "UNGROUNDED_ANSWER",
  "OUT_OF_SCOPE",
  "CONFLICTING_SOURCES",
  "DECISION_REQUEST",
  "SERVICE_DEGRADED",
] as const;

/**
 * Ask stand-in. It abstains with `forced` when given (screenshots keep a clean question), or with <CODE>
 * when the question contains "reason:<CODE>"; otherwise it answers.
 */
export function askResponse(
  body: {
    question: string;
    lang?: Lang;
    facts?: Record<string, unknown>;
  },
  forced?: string,
) {
  const lang: Lang = body.lang ?? "ta";
  const code = forced ?? /reason:([A-Z_]+)/.exec(body.question)?.[1];
  const base = {
    lang,
    citations: [] as (typeof citation)[],
    eligibility: [],
    facts_used: body.facts ?? {},
    proposed_facts: {},
    followup_questions: [] as { fact_id: string; question: string; why: string }[],
    sources_only: [] as (typeof citation)[],
    notes: [],
    covered_schemes: [],
    disclaimer: L(lang, "இது முடிவு அல்ல.", "This is not a decision."),
    trace_id: "fixture-trace-0001",
    versions: { corpus: "fixture", rules: "fixture", prompts: { answer: 6 }, thresholds: 3 },
  };
  if (code === "MISSING_FACTS")
    return {
      ...base,
      mode: "clarify",
      reason_code: code,
      answer_md: L(lang, "இன்னும் சில விவரங்கள் தேவை.", "I need a few more details."),
      followup_questions: [
        { fact_id: "age_years", question: FACTS(lang).facts[0]!.question, why: "" },
      ],
    };
  if (code)
    return {
      ...base,
      mode: "abstain",
      reason_code: code,
      answer_md: L(lang, "பதில் தர இயலவில்லை.", "No answer."),
      sources_only: code === "SERVICE_DEGRADED" || code === "UNGROUNDED_ANSWER" ? [citation] : [],
    };
  return {
    ...base,
    mode: "answer",
    reason_code: null,
    answer_md: L(
      lang,
      "60 வயது நிரம்பியவர்கள் விண்ணப்பிக்கலாம் [1].",
      "People aged **60 or more** can apply [1].",
    ),
    citations: [citation],
  };
}

function sse(body: object): string {
  const stages = ["understanding", "retrieving", "generating", "verifying"];
  return (
    stages
      .map((s) => `event: progress\ndata: ${JSON.stringify({ stage: s, message: s })}\n\n`)
      .join("") + `: ping\n\nevent: result\ndata: ${JSON.stringify(body)}\n\n`
  );
}

const json = (route: Route, body: unknown, status = 200) =>
  route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

/**
 * Install the mocked API on a page. `streaming: false` makes /v1/meta turn SSE off (JSON fallback);
 * `reason` makes every question abstain with that reason code.
 */
export async function mockApi(
  page: Page,
  opts: { streaming?: boolean; reason?: string } = {},
): Promise<{ feedback: unknown[] }> {
  const feedback: unknown[] = [];
  await page.route("**/api/v1/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const path = url.pathname.replace(/^\/api/, "");
    const body = req.postDataJSON?.() as never;
    if (path === "/v1/meta")
      return json(route, {
        corpus_version: "fixture",
        rules_version: "fixture",
        index: "fixture",
        models: { embed: "fixture" },
        thresholds_version: 3,
        features: { streaming: opts.streaming ?? true, voice: false },
      });
    if (path === "/v1/facts")
      return json(route, FACTS((url.searchParams.get("lang") as Lang) ?? "ta"));
    if (path === "/v1/eligibility/evaluate") return json(route, evaluate(body));
    if (path === "/v1/ask/stream")
      return route.fulfill({
        status: 200,
        contentType: "text/event-stream",
        body: sse(askResponse(body, opts.reason)),
      });
    if (path === "/v1/ask") return json(route, askResponse(body, opts.reason));
    if (path.startsWith("/v1/sources/"))
      return json(route, {
        chunk_id: citation.chunk_id,
        doc_id: "fixture-doc",
        title: { en: "Fixture policy note", ta: "மாதிரிக் கொள்கைக் குறிப்பு" },
        published_on: "2026-03-01",
        page_start: 4,
        page_end: 4,
        section: "eligibility",
        text: "Section 3. Applicants aged 60 years and above are eligible for the pension.",
        source_url: "https://example.org/fixture.pdf",
        page_url: "https://example.org/fixture.pdf#page=4",
      });
    if (path === "/v1/feedback") {
      feedback.push(body);
      return route.fulfill({ status: 204 });
    }
    return json(route, { title: "Not found", status: 404 }, 404);
  });
  return { feedback };
}
