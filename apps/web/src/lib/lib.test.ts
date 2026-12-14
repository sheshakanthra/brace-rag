import type { SchemeResult } from "./api/client";
import { SseParser } from "./api/sse";
import { formatInr, toAnnual } from "./income";
import { clearAll, isRemembered, KEYS, load, save, setRemembered } from "./storage";
import { groupResults, localName, verdictGroup } from "./verdict";

const result = (scheme_id: string, verdict: SchemeResult["verdict"]): SchemeResult => ({
  scheme_id,
  name: { en: scheme_id, ta: null },
  verdict,
  reason_code: null,
  reasons: [],
  missing_facts: [],
  failed_conditions: [],
  cites: [],
  benefit: null,
});

describe("verdict mapping", () => {
  it("maps every engine verdict to one group", () => {
    expect(verdictGroup("ELIGIBLE")).toBe("eligible");
    expect(verdictGroup("UNKNOWN")).toBe("maybe");
    expect(verdictGroup("NOT_ELIGIBLE")).toBe("not");
  });

  it("refuses a verdict the engine never sends", () => {
    expect(() => verdictGroup("YES" as SchemeResult["verdict"])).toThrow(/unknown verdict/);
  });

  it("groups results and keeps the engine order inside a group", () => {
    const g = groupResults([
      result("a", "UNKNOWN"),
      result("b", "ELIGIBLE"),
      result("c", "UNKNOWN"),
      result("d", "NOT_ELIGIBLE"),
    ]);
    expect(g.eligible.map((r) => r.scheme_id)).toEqual(["b"]);
    expect(g.maybe.map((r) => r.scheme_id)).toEqual(["a", "c"]);
    expect(g.not.map((r) => r.scheme_id)).toEqual(["d"]);
  });

  it("falls back to the English name when Tamil is missing", () => {
    expect(localName({ en: "Pension", ta: null }, "ta")).toBe("Pension");
    expect(localName({ en: "Pension", ta: "ஓய்வூதியம்" }, "ta")).toBe("ஓய்வூதியம்");
    expect(localName({ en: "Pension", ta: "ஓய்வூதியம்" }, "en")).toBe("Pension");
  });
});

describe("income conversion", () => {
  it("multiplies a monthly figure by 12", () => {
    expect(toAnnual("10000", "monthly")).toBe(120000);
    expect(toAnnual("10,000", "monthly")).toBe(120000);
    expect(toAnnual("₹ 1,20,000", "annual")).toBe(120000);
  });

  it("rejects anything that is not a whole number", () => {
    for (const raw of ["", "abc", "-5", "12.5", "1e5"]) expect(toAnnual(raw, "annual")).toBeNull();
  });

  it("formats rupees with Indian digit grouping", () => {
    expect(formatInr(120000)).toBe("1,20,000");
    expect(formatInr(10000000)).toBe("1,00,00,000");
  });
});

describe("SSE parser", () => {
  it("parses named events across arbitrary chunk boundaries and drops comments", () => {
    const p = new SseParser();
    const stream =
      'event: progress\ndata: {"stage":"understanding"}\n\n: ping\n\nevent: result\ndata: {"mode":"answer"}\n\n';
    const events = [];
    for (let i = 0; i < stream.length; i += 7) events.push(...p.push(stream.slice(i, i + 7)));
    expect(events).toEqual([
      { event: "progress", data: '{"stage":"understanding"}' },
      { event: "result", data: '{"mode":"answer"}' },
    ]);
  });

  it("accepts CRLF, joins multi-line data and flushes a final event without a blank line", () => {
    const p = new SseParser();
    expect(p.push("event: x\r\ndata: a\r\ndata: b\r\n\r\n")).toEqual([
      { event: "x", data: "a\nb" },
    ]);
    expect(p.push("data: tail")).toEqual([]);
    expect(p.end()).toEqual([{ event: "message", data: "tail" }]);
  });

  it("keeps Tamil text intact", () => {
    const p = new SseParser();
    expect(p.push('event: progress\ndata: {"message":"புரிந்துகொள்கிறேன்…"}\n\n')[0]?.data).toContain(
      "புரிந்துகொள்கிறேன்",
    );
  });
});

describe("storage (privacy by default)", () => {
  beforeEach(() => {
    sessionStorage.clear();
    localStorage.clear();
  });

  it("uses sessionStorage until the person opts in", () => {
    save(KEYS.facts, { facts: { age_years: 64 } });
    expect(sessionStorage.getItem("brace:facts")).not.toBeNull();
    expect(localStorage.getItem("brace:facts")).toBeNull();
    expect(isRemembered()).toBe(false);
  });

  it("moves data to localStorage on opt-in and back on opt-out", () => {
    save(KEYS.checklist, ["ignoaps"]);
    setRemembered(true);
    expect(localStorage.getItem("brace:checklist")).toBe('["ignoaps"]');
    expect(sessionStorage.getItem("brace:checklist")).toBeNull();
    expect(load(KEYS.checklist, [])).toEqual(["ignoaps"]);
    setRemembered(false);
    expect(sessionStorage.getItem("brace:checklist")).toBe('["ignoaps"]');
    expect(localStorage.getItem("brace:checklist")).toBeNull();
  });

  it("clears every BRACE key in both stores and nothing else", () => {
    localStorage.setItem("other-app", "keep");
    save(KEYS.facts, { facts: {} });
    setRemembered(true);
    save(KEYS.checklist, ["x"]);
    clearAll();
    expect(Object.keys(localStorage)).toEqual(["other-app"]);
    expect(Object.keys(sessionStorage)).toEqual([]);
  });

  it("returns the fallback for unreadable data", () => {
    sessionStorage.setItem("brace:facts", "{broken");
    expect(load(KEYS.facts, "fallback")).toBe("fallback");
  });
});
