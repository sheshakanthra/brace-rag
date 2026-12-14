"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { ErrorState } from "@/components/ErrorState";
import { FactField, type FieldValue } from "@/components/FactField";
import { Icon } from "@/components/Icon";
import { SchemeResultCard } from "@/components/SchemeResultCard";
import { SourceDrawer, type SourceRef } from "@/components/SourceDrawer";
import type { EvaluateResponse, FactOut, Facts, NextQuestion } from "@/lib/api/client";
import { useEvaluate, useFacts, type Lang } from "@/lib/api/hooks";
import { KEYS, save, useStored } from "@/lib/storage";
import { GROUP_ORDER, groupResults } from "@/lib/verdict";
import { describeFact } from "@/lib/facts";

type Saved = { facts: Facts; asked: string[]; declined: string[] };
type Phase = "intro" | "question" | "review" | "results";

const EMPTY: Saved = { facts: {}, asked: [], declined: [] };

/**
 * Eligibility wizard (docs/07 §6). One question per screen, ≤ 3 adaptive questions per round from the
 * engine's `next_questions`, skip always available, a review screen, then results grouped by verdict.
 * No LLM is ever called from here.
 */
export function CheckApp({ lang }: { lang: Lang }) {
  const t = useTranslations();
  const facts = useFacts(lang);
  const evaluate = useEvaluate();
  const stored = useStored<Partial<Saved>>(KEYS.facts, EMPTY);
  const saved: Saved = useMemo(
    () => ({
      facts: stored.facts ?? {},
      asked: stored.asked ?? [],
      declined: stored.declined ?? [],
    }),
    [stored],
  );
  const [phase, setPhase] = useState<Phase>("intro");
  const [queue, setQueue] = useState<NextQuestion[]>([]);
  const [idx, setIdx] = useState(0);
  const [history, setHistory] = useState<string[]>([]);
  const [value, setValue] = useState<FieldValue>(undefined);
  const [valueFact, setValueFact] = useState<{ factId: string; drop?: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<EvaluateResponse | null>(null);
  const [source, setSource] = useState<SourceRef | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    heading.current?.focus();
  }, [phase, idx]);

  const defs = useMemo(
    () => new Map((facts.data?.facts ?? []).map((f) => [f.fact_id, f])),
    [facts.data],
  );
  const label = (id: string) => defs.get(id)?.label ?? id;

  const persist = (next: Saved) => save(KEYS.facts, next);

  /** Ask the engine; returns the response (or null on error, which the error state shows). */
  const run = async (s: Saved): Promise<EvaluateResponse | null> => {
    try {
      const res = await evaluate.mutateAsync({
        facts: s.facts,
        lang,
        asked: s.asked,
        declined: s.declined,
        scheme_ids: null,
      });
      setResult(res);
      return res;
    } catch {
      return null;
    }
  };

  const nextRound = async (s: Saved) => {
    const res = await run(s);
    if (!res) return;
    const fresh = res.next_questions.filter(
      (q) => !s.asked.includes(q.fact_id) && !s.declined.includes(q.fact_id),
    );
    if (fresh.length === 0) {
      setPhase("review");
      return;
    }
    setQueue(fresh);
    setIdx(0);
    setPhase("question");
  };

  const current = phase === "question" ? queue[idx] : undefined;
  const def: FactOut | undefined = current ? defs.get(current.fact_id) : undefined;

  const advance = (s: Saved) => {
    setValue(undefined);
    setValueFact(null);
    setError(null);
    if (current) setHistory((h) => [...h, current.fact_id]);
    if (idx + 1 < queue.length) setIdx(idx + 1);
    else void nextRound(s);
  };

  const answer = () => {
    if (!current || !def) return;
    if (value === undefined || (Array.isArray(value) && value.length === 0)) {
      setError(t("Check.required"));
      return;
    }
    if (
      typeof value === "number" &&
      ((def.min != null && value < def.min) || (def.max != null && value > def.max))
    ) {
      setError(t("Check.outOfRange", { min: def.min ?? 0, max: def.max ?? 0 }));
      return;
    }
    const factId = valueFact?.factId ?? current.fact_id;
    const nextFacts = { ...saved.facts, [factId]: value };
    if (valueFact?.drop) delete nextFacts[valueFact.drop];
    const s: Saved = {
      facts: nextFacts,
      asked: [...new Set([...saved.asked, current.fact_id])],
      declined: saved.declined.filter((x) => x !== current.fact_id),
    };
    persist(s);
    advance(s);
  };

  const skip = () => {
    if (!current) return;
    const nextFacts = { ...saved.facts };
    delete nextFacts[current.fact_id];
    const s: Saved = {
      ...saved,
      facts: nextFacts,
      declined: [...new Set([...saved.declined, current.fact_id])],
    };
    persist(s);
    advance(s);
  };

  const back = () => {
    const prev = history.at(-1);
    if (!prev) {
      setPhase("intro");
      return;
    }
    setHistory((h) => h.slice(0, -1));
    const at = queue.findIndex((q) => q.fact_id === prev);
    if (at >= 0) setIdx(at);
    else {
      setQueue([
        {
          fact_id: prev,
          question: defs.get(prev)?.question ?? prev,
          why: defs.get(prev)?.why ?? "",
        },
      ]);
      setIdx(0);
    }
    setValue(undefined);
    setError(null);
  };

  const edit = (factId: string) => {
    const d = defs.get(factId === "date_of_birth" ? "age_years" : factId);
    if (!d) return;
    setQueue([{ fact_id: d.fact_id, question: d.question, why: d.why }]);
    setIdx(0);
    setValue(undefined);
    setPhase("question");
  };

  if (facts.isError) return <ErrorState onRetry={() => void facts.refetch()} error={facts.error} />;

  const answered = saved.asked.length + saved.declined.length;
  const total = Math.max(answered + 1, answered + (queue.length - idx));

  return (
    <div className="flex flex-col gap-6">
      {phase === "intro" ? (
        <section className="flex flex-col gap-4">
          <h1 ref={heading} tabIndex={-1} className="text-3xl font-bold">
            {t("Check.title")}
          </h1>
          <p className="max-w-prose text-lg">{t("Check.intro")}</p>
          <div className="flex flex-wrap gap-3">
            <PrimaryButton
              onClick={() => void nextRound(saved)}
              busy={evaluate.isPending || facts.isLoading}
            >
              {t("Check.start")}
            </PrimaryButton>
            {Object.keys(saved.facts).length ? (
              <SecondaryButton onClick={() => setPhase("review")}>
                {t("Check.reviewTitle")}
              </SecondaryButton>
            ) : null}
          </div>
        </section>
      ) : null}

      {evaluate.isError ? (
        <ErrorState error={evaluate.error} onRetry={() => void nextRound(saved)} />
      ) : null}

      {phase === "question" && current && def ? (
        <section className="flex flex-col gap-5" aria-labelledby="q-progress">
          <p
            id="q-progress"
            ref={heading as React.RefObject<HTMLParagraphElement & HTMLHeadingElement>}
            tabIndex={-1}
            className="font-semibold text-muted-foreground"
          >
            {t("Check.progress", { n: answered + 1, total })}
          </p>
          <FactField
            key={`${current.fact_id}-${idx}`}
            fact={def}
            value={value}
            error={error}
            onChange={(v, extra) => {
              setValue(v);
              setValueFact(extra ?? null);
              setError(null);
            }}
          />
          <details className="rounded-[var(--radius-sm)] bg-muted p-3">
            <summary className="inline-flex min-h-11 items-center gap-2 font-semibold">
              <Icon name="info" />
              {t("Check.why")}
            </summary>
            <p className="mt-1">{current.why || def.why}</p>
          </details>
          <div className="flex flex-wrap gap-3">
            <PrimaryButton onClick={answer} busy={evaluate.isPending}>
              {t("Check.next")}
            </PrimaryButton>
            <SecondaryButton onClick={skip}>{t("Check.skip")}</SecondaryButton>
            <SecondaryButton onClick={back}>
              <Icon name="chevronLeft" />
              {t("Check.back")}
            </SecondaryButton>
          </div>
          {answered > 0 ? (
            <button
              type="button"
              onClick={() => setPhase("review")}
              className="inline-flex min-h-11 items-center self-start font-medium text-primary underline underline-offset-4"
            >
              {t("Check.seeResults")}
            </button>
          ) : null}
        </section>
      ) : null}

      {phase === "review" ? (
        <section className="flex flex-col gap-4">
          <h1 ref={heading} tabIndex={-1} className="text-3xl font-bold">
            {t("Check.reviewTitle")}
          </h1>
          <p>{t("Check.reviewIntro")}</p>
          {Object.keys(saved.facts).length === 0 ? <p>{t("Check.noFacts")}</p> : null}
          <ul className="flex flex-col gap-2">
            {Object.entries(saved.facts).map(([id, v]) => (
              <li
                key={id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-sm)] border border-border bg-surface px-3 py-2"
              >
                <span>
                  <span className="font-semibold">{label(id)}: </span>
                  {describeFact(defs.get(id), v, t)}
                </span>
                <SecondaryButton onClick={() => edit(id)}>{t("Check.edit")}</SecondaryButton>
              </li>
            ))}
            {saved.declined.map((id) => (
              <li
                key={id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-sm)] border border-dashed border-border px-3 py-2"
              >
                <span>
                  <span className="font-semibold">{label(id)}: </span>
                  {t("Check.notAnswered")}
                </span>
                <SecondaryButton onClick={() => edit(id)}>{t("Check.edit")}</SecondaryButton>
              </li>
            ))}
          </ul>
          <div className="flex flex-wrap gap-3">
            <PrimaryButton
              busy={evaluate.isPending}
              onClick={async () => {
                if (await run(saved)) setPhase("results");
              }}
            >
              {t("Check.seeResults")}
            </PrimaryButton>
            <SecondaryButton onClick={() => void nextRound(saved)}>
              {t("Check.continue")}
            </SecondaryButton>
          </div>
        </section>
      ) : null}

      {phase === "results" && result ? (
        <section className="flex flex-col gap-5" aria-labelledby="results-title">
          <h1 id="results-title" ref={heading} tabIndex={-1} className="text-3xl font-bold">
            {t("Check.resultsTitle")}
          </h1>
          <p className="text-lg">{t("Verdict.framing")}</p>
          <ul className="grid grid-cols-3 gap-2" aria-label={t("Check.resultsTitle")}>
            {GROUP_ORDER.map((g) => (
              <li
                key={g}
                className="rounded-[var(--radius-sm)] border border-border bg-surface p-3 text-center"
              >
                <a
                  href={`#group-${g}`}
                  className="flex min-h-11 flex-col items-center justify-center"
                >
                  <span className="text-2xl font-bold">
                    {groupResults(result.results)[g].length}
                  </span>
                  <span className="text-sm">
                    {t(
                      `Check.group${g === "eligible" ? "Eligible" : g === "maybe" ? "Maybe" : "Not"}`,
                    )}
                  </span>
                </a>
              </li>
            ))}
          </ul>
          {result.next_questions.length ? (
            <SecondaryButton onClick={() => void nextRound(saved)}>
              {t("Check.moreQuestions", { count: result.next_questions.length })}
            </SecondaryButton>
          ) : null}
          {GROUP_ORDER.map((g) => {
            const items = groupResults(result.results)[g];
            const name =
              `Check.group${g === "eligible" ? "Eligible" : g === "maybe" ? "Maybe" : "Not"}` as const;
            return (
              <section
                key={g}
                id={`group-${g}`}
                aria-labelledby={`h-${g}`}
                className="flex flex-col gap-3"
              >
                <h2 id={`h-${g}`} className="text-2xl font-bold">
                  {t(name)}{" "}
                  <span className="text-lg font-normal text-muted-foreground">
                    ({t("Check.groupCount", { count: items.length })})
                  </span>
                </h2>
                {items.length === 0 ? <p>{t("Check.groupEmpty")}</p> : null}
                <div className="grid gap-3 md:grid-cols-2">
                  {items.map((r) => (
                    <SchemeResultCard
                      key={r.scheme_id}
                      result={r}
                      lang={lang}
                      factLabel={label}
                      onSource={setSource}
                    />
                  ))}
                </div>
              </section>
            );
          })}
          <p className="text-sm text-muted-foreground">{t("Check.asOf", { date: result.as_of })}</p>
          <SecondaryButton
            onClick={() => {
              persist(EMPTY);
              setResult(null);
              setHistory([]);
              setPhase("intro");
            }}
          >
            {t("Check.startOver")}
          </SecondaryButton>
        </section>
      ) : null}
      <SourceDrawer source={source} lang={lang} onClose={() => setSource(null)} />
    </div>
  );
}

function PrimaryButton({
  children,
  onClick,
  busy = false,
}: {
  children: React.ReactNode;
  onClick: () => void;
  busy?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={busy}
      aria-busy={busy || undefined}
      className="inline-flex min-h-12 items-center gap-2 rounded-[var(--radius-sm)] bg-primary px-6 py-2 text-lg font-semibold text-primary-foreground hover:bg-primary-hover disabled:opacity-60"
    >
      {children}
    </button>
  );
}

function SecondaryButton({
  children,
  onClick,
}: {
  children: React.ReactNode;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="inline-flex min-h-11 items-center gap-1 rounded-[var(--radius-sm)] border-2 border-input bg-surface px-4 py-2 font-medium hover:bg-muted"
    >
      {children}
    </button>
  );
}
