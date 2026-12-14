import { fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { NextIntlClientProvider } from "next-intl";
import en from "../../messages/en.json";
import ta from "../../messages/ta.json";
import { filterRows, normalize } from "../app/[locale]/schemes/SchemeFilters";
import type { SchemeRow } from "../lib/content";
import { AbstainCard, type AbstainReason } from "./AbstainCard";
import { AnswerMarkdown, linkCitations } from "./AnswerMarkdown";
import { withCitations } from "./CitationChip";
import { isoDate } from "./FactField";
import { highlight } from "./SourceDrawer";
import { speakable } from "./Speech";
import { VerdictBadge } from "./VerdictBadge";

const wrap = (node: ReactNode, locale: "en" | "ta" = "en") =>
  render(
    <NextIntlClientProvider locale={locale} messages={locale === "en" ? en : ta}>
      {node}
    </NextIntlClientProvider>,
  );

describe("VerdictBadge", () => {
  it("shows icon + text from the engine verdict, never colour alone", () => {
    render(<VerdictBadge verdict="ELIGIBLE" label={en.Verdict.ELIGIBLE} />);
    const badge = screen.getByText(en.Verdict.ELIGIBLE);
    expect(badge).toHaveAttribute("data-verdict", "ELIGIBLE");
    expect(badge.querySelector("svg")).toHaveAttribute("aria-hidden", "true");
  });

  it("renders the long Tamil label whole", () => {
    render(<VerdictBadge verdict="NOT_ELIGIBLE" label={ta.Verdict.NOT_ELIGIBLE} />);
    expect(screen.getByText(ta.Verdict.NOT_ELIGIBLE)).toBeInTheDocument();
  });
});

describe("AbstainCard", () => {
  const reasons: AbstainReason[] = [
    "MISSING_FACTS",
    "RULE_UNCLEAR",
    "RULE_UNVERIFIED",
    "LOW_RETRIEVAL_CONFIDENCE",
    "UNGROUNDED_ANSWER",
    "OUT_OF_SCOPE",
    "CONFLICTING_SOURCES",
    "DECISION_REQUEST",
    "SERVICE_DEGRADED",
  ];

  it.each(reasons)("has a title, reason and next step for %s in both languages", (reason) => {
    for (const [locale, m] of [
      ["en", en],
      ["ta", ta],
    ] as const) {
      const { unmount } = wrap(
        <AbstainCard reason={reason} sources={[]} onSource={() => {}} />,
        locale,
      );
      expect(screen.getByRole("heading", { name: m.Abstain[reason].title })).toBeInTheDocument();
      expect(screen.getByText(m.Abstain[reason].body)).toBeInTheDocument();
      expect(screen.getByText(m.Abstain[reason].next)).toBeInTheDocument();
      unmount();
    }
  });

  it("lists sources-only results as buttons that open the drawer", () => {
    const onSource = vi.fn();
    const c = {
      n: 1,
      chunk_id: "abc",
      doc_id: "d",
      title: "Policy note",
      published_on: null,
      page: 3,
      section: "s",
      snippet: "quote",
      url: null,
    };
    wrap(<AbstainCard reason="SERVICE_DEGRADED" sources={[c]} onSource={onSource} />);
    fireEvent.click(screen.getByRole("button", { name: /Policy note/ }));
    expect(onSource).toHaveBeenCalledWith(c);
  });
});

describe("answers with citations", () => {
  it("turns only known [n] into chips", () => {
    expect(linkCitations("A [1]. B [7].", (n) => n === 1)).toBe("A [\\[1\\]](#cite-1). B [7].");
  });

  it("renders sanitized markdown with chips that open the source", () => {
    const onCite = vi.fn();
    render(
      <AnswerMarkdown
        md={
          'Pension of ₹1,200 a month [1]. <script>alert(1)</script><img src=x onerror="alert(1)">'
        }
        known={(n) => n === 1}
        chipLabel={(n) => `Open source ${n}`}
        onCite={onCite}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Open source 1" }));
    expect(onCite).toHaveBeenCalledWith(1);
    expect(document.querySelector("script")).toBeNull();
    expect(document.querySelector("img")).toBeNull();
  });

  it("splits engine reasons around [n]", () => {
    const parts = withCitations(
      "Age 64 meets: 60 or more [1] and [9]",
      (n) => n === 1,
      (n) => `<${n}>`,
    );
    expect(parts).toEqual(["Age 64 meets: 60 or more ", "<1>", " and [9]"]);
  });

  it("reads aloud without markers or markdown", () => {
    expect(speakable("**Pension** of ₹1,200 [1].\n\n- Age 60 [2]")).toBe(
      "Pension of ₹1,200 . - Age 60",
    );
  });

  it("highlights the cited snippet inside the chunk", () => {
    expect(highlight("one two three four", "two three…")).toEqual(["one ", "two three", " four"]);
    expect(highlight("one two", "missing")).toEqual(["one two", "", ""]);
  });
});

describe("date of birth", () => {
  const today = new Date(Date.UTC(2026, 11, 14));
  it("accepts real past dates only", () => {
    expect(isoDate(1960, 2, 29, today)).toBe("1960-02-29");
    expect(isoDate(1961, 2, 29, today)).toBeNull();
    expect(isoDate(2026, 4, 31, today)).toBeNull();
    expect(isoDate(2027, 1, 1, today)).toBeNull();
  });
});

describe("scheme directory search", () => {
  const rows: SchemeRow[] = [
    {
      id: "ignoaps",
      names: { en: "Old Age Pension", ta: "முதியோர் ஓய்வூதியம்" },
      level: "central_state",
      tags: ["elderly"],
      categories: ["pension"],
      benefit: null,
      haystack: "old age pension முதியோர் ஓய்வூதியம் ignoaps elderly pension",
    },
    {
      id: "pudhumai-penn",
      names: { en: "Pudhumai Penn", ta: "புதுமைப் பெண்" },
      level: "state",
      tags: ["girl_students"],
      categories: ["education"],
      benefit: null,
      haystack: "pudhumai penn புதுமைப் பெண் pudhumai penn girl_students education",
    },
  ];

  it("matches Tamil, English and Tanglish words", () => {
    expect(filterRows(rows, "ஓய்வூதியம்", "", "").map((r) => r.id)).toEqual(["ignoaps"]);
    expect(filterRows(rows, "Pension", "", "").map((r) => r.id)).toEqual(["ignoaps"]);
    expect(filterRows(rows, "pudhumai", "", "").map((r) => r.id)).toEqual(["pudhumai-penn"]);
  });

  it("filters by who it is for and level", () => {
    expect(filterRows(rows, "", "girl_students", "").map((r) => r.id)).toEqual(["pudhumai-penn"]);
    expect(filterRows(rows, "", "", "central_state").map((r) => r.id)).toEqual(["ignoaps"]);
  });

  it("normalizes punctuation and case", () => {
    expect(normalize("  Old-Age,  PENSION! ")).toBe("old age pension");
  });
});
