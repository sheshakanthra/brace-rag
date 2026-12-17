// Phase 08.8 load test: 10 virtual users for 5 minutes against the prod stack (Caddy → API).
//   5 VUs on POST /v1/eligibility/evaluate (the wizard: engine only, no LLM)
//   5 VUs on POST /v1/ask (understand + retrieve + generate) with the API's LLM chains set to the
//     no-network `loadtest:<ms>` provider, so no free-tier quota is spent.
// Five ask VUs stay under the API's 8 questions in flight, so a 503 here is a real failure.
// All VUs share one client IP, so the run raises the per-IP rate limits (deploy/k6/README.md).
//
// Run (Docker, no install):  see deploy/k6/README.md
import http from "k6/http";
import { check, sleep } from "k6";

const BASE = __ENV.BASE_URL || "http://127.0.0.1:8088/api";
const DURATION = __ENV.DURATION || "5m";
const RUN = __ENV.RUN_ID || String(Date.now()); // unique per run (init code runs per VU: also fine)
const JSON_HEADERS = { headers: { "Content-Type": "application/json" } };

// Generic, invented profiles and questions: no real person's data.
const PROFILES = [
  { age_years: 67, gender: "female", marital_status: "widowed", resident_of_tamil_nadu: true },
  { age_years: 45, annual_family_income_inr: 90000, community: "mbc" },
  { age_years: 19, gender: "female", resident_of_tamil_nadu: true },
  { age_years: 72, is_pensioner: false, is_destitute: true },
];
const QUESTIONS = [
  { question: "How much is the old age pension each month?", lang: "en" },
  { question: "முதியோர் ஓய்வூதியத்திற்கு எப்படி விண்ணப்பிப்பது?", lang: "ta" },
  { question: "Which documents are needed for the widow pension?", lang: "en" },
  { question: "pudhumai penn scheme la evlo panam kidaikkum?", lang: "en" },
];

export const options = {
  scenarios: {
    evaluate: {
      executor: "constant-vus",
      vus: 5,
      duration: DURATION,
      exec: "evaluate",
      tags: { endpoint: "evaluate" },
    },
    ask: {
      executor: "constant-vus",
      vus: 5,
      duration: DURATION,
      exec: "ask",
      tags: { endpoint: "ask" },
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.01"],
    "http_req_duration{endpoint:evaluate}": ["p(95)<100"],
    // Reported, not gated (the 6 s ask budget is measured on Gemini, first_event.py). The bound is
    // ASK_TIMEOUT_S: anything slower would have been a 504.
    "http_req_duration{endpoint:ask}": ["p(95)<30000"],
  },
  summaryTrendStats: ["avg", "med", "p(90)", "p(95)", "max"],
};

export function evaluate() {
  const facts = PROFILES[(__VU + __ITER) % PROFILES.length];
  const res = http.post(
    `${BASE}/v1/eligibility/evaluate`,
    JSON.stringify({ facts, lang: __ITER % 2 ? "ta" : "en" }),
    JSON_HEADERS,
  );
  check(res, { "evaluate 200": (r) => r.status === 200 });
  sleep(0.5);
}

export function ask() {
  const q = QUESTIONS[(__VU + __ITER) % QUESTIONS.length];
  // A per-run, per-iteration suffix keeps the answer cache and the LLM cache (which outlive a run
  // in the app-var volume) from serving any request.
  const body = { ...q, question: `${q.question} (${RUN}-${__VU}-${__ITER})` };
  const res = http.post(`${BASE}/v1/ask`, JSON.stringify(body), {
    ...JSON_HEADERS,
    timeout: "40s",
  });
  check(res, {
    "ask 200": (r) => r.status === 200,
    "ask has a mode": (r) => r.status === 200 && ["answer", "abstain"].includes(r.json("mode")),
  });
  sleep(1);
}
