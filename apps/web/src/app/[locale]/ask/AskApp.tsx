"use client";

import dynamic from "next/dynamic";
import { useMemo, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { AbstainCard, type AbstainReason } from "@/components/AbstainCard";
import { DegradedBanner } from "@/components/DegradedBanner";
import { ErrorState } from "@/components/ErrorState";
import { FactField, type FieldValue } from "@/components/FactField";
import { FeedbackButtons } from "@/components/FeedbackButtons";
import { Icon } from "@/components/Icon";
import { ProgressStages } from "@/components/ProgressStages";
import { SchemeResultCard } from "@/components/SchemeResultCard";
import { SourceDrawer, type SourceRef } from "@/components/SourceDrawer";
import { MicButton, ReadAloudButton } from "@/components/Speech";
import type { AskResponse, Citation, Facts, FactValue } from "@/lib/api/client";
import { ask, useFacts, useMeta, type Lang, type Stage } from "@/lib/api/hooks";
import { describeFact } from "@/lib/facts";
import { KEYS, save, useStored } from "@/lib/storage";

// The markdown renderer (react-markdown + rehype-sanitize) is only needed once an answer arrives, so it
// stays out of the first load; submit() starts fetching it while the question is being answered.
const loadMarkdown = () => import("@/components/AnswerMarkdown");
const AnswerMarkdown = dynamic(() => loadMarkdown().then((m) => m.AnswerMarkdown));

const MAX = 1000;
type Saved = { facts?: Facts; asked?: string[]; declined?: string[] };
const EMPTY: Saved = {};
const NO_FACTS: Facts = {};

/** Q&A with citations, abstention cards and follow-ups (docs/07 §6 "Ask"). */
export function AskApp({ lang, schemeCount }: { lang: Lang; schemeCount: number }) {
  const t = useTranslations();
  const meta = useMeta();
  const defs = useFacts(lang);
  const [question, setQuestion] = useState("");
  const [asked, setAsked] = useState("");
  const stored = useStored<Saved>(KEYS.facts, EMPTY);
  const facts = stored.facts ?? NO_FACTS;
  const [stage, setStage] = useState<Stage | null>(null);
  const [res, setRes] = useState<AskResponse | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [inputError, setInputError] = useState<string | null>(null);
  const [source, setSource] = useState<SourceRef | null>(null);
  const [followups, setFollowups] = useState<
    Record<string, { value: FieldValue; factId: string; drop?: string }>
  >({});
  const abort = useRef<AbortController | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);

  const factDefs = useMemo(
    () => new Map((defs.data?.facts ?? []).map((f) => [f.fact_id, f])),
    [defs.data],
  );
  const label = (id: string) => factDefs.get(id)?.label ?? id;

  const keepFacts = (next: Facts) => save(KEYS.facts, { ...stored, facts: next });

  const submit = async (q: string, withFacts: Facts) => {
    const text = q.trim();
    if (!text) return setInputError(t("Ask.empty"));
    if (text.length > MAX) return setInputError(t("Ask.tooLong", { max: MAX }));
    setInputError(null);
    void loadMarkdown();
    abort.current?.abort();
    const ctl = new AbortController();
    abort.current = ctl;
    setAsked(text);
    setRes(null);
    setError(null);
    setFollowups({});
    setStage("understanding");
    try {
      const out = await ask(
        { question: text, lang, facts: withFacts, scheme_ids: null },
        { streaming: meta.data?.features.streaming ?? true, onStage: setStage, signal: ctl.signal },
      );
      setRes(out);
      requestAnimationFrame(() => resultRef.current?.focus());
    } catch (e) {
      if (!ctl.signal.aborted) setError(e);
    } finally {
      if (abort.current === ctl) setStage(null);
    }
  };

  const citations = res ? [...res.citations, ...res.sources_only] : [];
  const openCitation = (n: number, list: Citation[] = res?.citations ?? []) => {
    const c = list.find((x) => x.n === n);
    if (c)
      setSource({
        kind: "chunk",
        n,
        chunkId: c.chunk_id,
        snippet: c.snippet,
        title: c.title,
        page: c.page,
        url: c.url ?? null,
      });
  };

  const applyFollowups = () => {
    const next = { ...facts };
    for (const f of Object.values(followups)) {
      if (f.value === undefined) continue;
      next[f.factId] = f.value as FactValue;
      if (f.drop) delete next[f.drop];
    }
    keepFacts(next);
    void submit(asked, next);
  };

  const examples = ["example1", "example2", "example3"] as const;
  const reason = (
    res?.mode === "abstain" || res?.mode === "clarify" ? res.reason_code : null
  ) as AbstainReason | null;

  return (
    <div className="flex flex-col gap-6">
      <section className="flex flex-col gap-3">
        <h1 className="text-3xl font-bold">{t("Ask.title")}</h1>
        <p className="max-w-prose text-lg">{t("Ask.intro", { count: schemeCount })}</p>
        <form
          className="flex flex-col gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            void submit(question, facts);
          }}
        >
          <label htmlFor="question" className="font-semibold">
            {t("Ask.label")}
          </label>
          <textarea
            id="question"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            rows={3}
            maxLength={MAX + 200}
            placeholder={t("Ask.placeholder")}
            aria-invalid={inputError ? true : undefined}
            aria-describedby={inputError ? "question-err" : undefined}
            className="w-full rounded-[var(--radius-sm)] border-2 border-input bg-surface p-3 text-lg"
          />
          {inputError ? (
            <p id="question-err" role="alert" className="font-medium text-destructive">
              {inputError}
            </p>
          ) : null}
          <div className="flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={stage !== null}
              className="inline-flex min-h-12 items-center gap-2 rounded-[var(--radius-sm)] bg-primary px-6 text-lg font-semibold text-primary-foreground hover:bg-primary-hover disabled:opacity-60"
            >
              <Icon name="search" />
              {t("Ask.submit")}
            </button>
            <MicButton
              lang={lang}
              onText={(text) => setQuestion((q) => (q ? `${q} ${text}` : text))}
            />
          </div>
        </form>
        <div className="flex flex-col gap-2">
          <p className="font-medium">{t("Ask.examplesTitle")}</p>
          <ul className="flex flex-wrap gap-2">
            {examples.map((k) => (
              <li key={k}>
                <button
                  type="button"
                  onClick={() => {
                    setQuestion(t(`Ask.${k}`));
                    void submit(t(`Ask.${k}`), facts);
                  }}
                  className="min-h-11 rounded-full border border-primary bg-surface px-4 py-2 text-left text-primary hover:bg-primary-soft"
                >
                  {t(`Ask.${k}`)}
                </button>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {stage ? <ProgressStages current={stage} /> : null}
      {error ? <ErrorState error={error} onRetry={() => void submit(asked, facts)} /> : null}

      {res ? (
        <div
          ref={resultRef}
          tabIndex={-1}
          className="flex flex-col gap-5 focus:outline-none"
          aria-live="polite"
        >
          {res.reason_code === "SERVICE_DEGRADED" ? <DegradedBanner /> : null}

          {res.mode === "answer" ? (
            <section
              aria-labelledby="answer-title"
              className="flex flex-col gap-4 rounded-[var(--radius)] border border-border bg-surface p-5"
            >
              <h2 id="answer-title" className="text-xl font-bold">
                {t("Ask.answerTitle")}
              </h2>
              <AnswerMarkdown
                md={res.answer_md}
                known={(n) => res.citations.some((c) => c.n === n)}
                chipLabel={(n) => t("Ask.openCitation", { n })}
                onCite={(n) => openCitation(n)}
              />
              <p className="text-sm text-muted-foreground">{res.disclaimer}</p>
              <div className="flex flex-wrap gap-3">
                <ReadAloudButton text={res.answer_md} lang={res.lang} />
              </div>
              <FeedbackButtons
                traceId={res.trace_id}
                question={asked}
                canShare={meta.data?.features.share_question ?? false}
              />
            </section>
          ) : reason ? (
            <AbstainCard
              reason={reason}
              sources={res.sources_only}
              onSource={(c) => openCitation(c.n, res.sources_only)}
            >
              {res.mode === "clarify" ? null : (
                <p className="text-sm text-muted-foreground">{res.disclaimer}</p>
              )}
            </AbstainCard>
          ) : null}

          {res.notes.length ? (
            <section className="rounded-[var(--radius-sm)] bg-muted p-4">
              <h2 className="font-semibold">{t("Ask.notesTitle")}</h2>
              <ul className="mt-1 list-disc pl-6">
                {res.notes.map((n) => (
                  <li key={n}>{n}</li>
                ))}
              </ul>
            </section>
          ) : null}

          {Object.keys(res.proposed_facts).length ? (
            <section className="flex flex-col gap-2">
              <h2 className="text-lg font-bold">{t("Ask.proposedTitle")}</h2>
              <p>{t("Ask.proposedHint")}</p>
              <ul className="flex flex-wrap gap-2">
                {Object.entries(res.proposed_facts).map(([id, v]) => (
                  <li key={id}>
                    <button
                      type="button"
                      onClick={() => {
                        const next = { ...facts, [id]: v as FactValue };
                        keepFacts(next);
                        void submit(asked, next);
                      }}
                      className="inline-flex min-h-11 items-center gap-2 rounded-full border-2 border-primary bg-surface px-4 text-primary hover:bg-primary-soft"
                    >
                      <Icon name="plus" size={18} />
                      {t("Ask.useFact", {
                        label: `${label(id)}: ${describeFact(factDefs.get(id), v as FactValue, t)}`,
                      })}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          {res.followup_questions.length ? (
            <section
              aria-labelledby="followup-title"
              className="flex flex-col gap-4 rounded-[var(--radius)] border border-border bg-surface p-5"
            >
              <h2 id="followup-title" className="text-lg font-bold">
                {t("Ask.followupTitle")}
              </h2>
              {res.followup_questions.map((q) => {
                const def = factDefs.get(q.fact_id);
                return def ? (
                  <FactField
                    key={q.fact_id}
                    fact={def}
                    value={followups[q.fact_id]?.value}
                    onChange={(v, extra) =>
                      setFollowups((f) => ({
                        ...f,
                        [q.fact_id]: {
                          value: v,
                          factId: extra?.factId ?? q.fact_id,
                          drop: extra?.drop,
                        },
                      }))
                    }
                  />
                ) : null;
              })}
              <button
                type="button"
                onClick={applyFollowups}
                disabled={Object.values(followups).every((f) => f.value === undefined)}
                className="inline-flex min-h-12 items-center self-start rounded-[var(--radius-sm)] bg-primary px-6 font-semibold text-primary-foreground hover:bg-primary-hover disabled:opacity-60"
              >
                {t("Ask.update")}
              </button>
            </section>
          ) : null}

          {res.eligibility.length ? (
            <section aria-labelledby="elig-title" className="flex flex-col gap-3">
              <h2 id="elig-title" className="text-xl font-bold">
                {t("Ask.eligibilityTitle")}
              </h2>
              <p>{t("Verdict.framing")}</p>
              <div className="grid gap-3 md:grid-cols-2">
                {res.eligibility.map((r) => (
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
          ) : null}

          {Object.keys(facts).length ? (
            <section className="flex flex-col gap-2">
              <h2 className="text-lg font-bold">{t("Ask.factsUsed")}</h2>
              <ul className="flex flex-wrap gap-2">
                {Object.entries(facts).map(([id, v]) => (
                  <li
                    key={id}
                    className="inline-flex min-h-11 items-center gap-1 rounded-full border border-border bg-surface pl-4"
                  >
                    {label(id)}: {describeFact(factDefs.get(id), v, t)}
                    <button
                      type="button"
                      aria-label={t("Ask.removeFact", { label: label(id) })}
                      onClick={() => {
                        const next = { ...facts };
                        delete next[id];
                        keepFacts(next);
                      }}
                      className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-full hover:bg-muted"
                    >
                      <Icon name="x" size={18} />
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          {res.mode === "answer" && citations.length ? (
            <section aria-labelledby="sources-title" className="flex flex-col gap-2">
              <h2 id="sources-title" className="text-lg font-bold">
                {t("Ask.sourcesTitle")}
              </h2>
              <ol className="flex flex-col gap-2">
                {res.citations.map((c) => (
                  <li key={c.n}>
                    <button
                      type="button"
                      onClick={() => openCitation(c.n)}
                      className="flex min-h-11 w-full items-start gap-2 rounded-[var(--radius-sm)] border border-border bg-surface p-3 text-left hover:bg-muted"
                    >
                      <span className="font-bold text-primary">[{c.n}]</span>
                      <span>
                        {c.title} · {t("Common.page", { n: c.page })}
                      </span>
                    </button>
                  </li>
                ))}
              </ol>
            </section>
          ) : null}

          <button
            type="button"
            onClick={() => {
              setRes(null);
              setQuestion("");
              document.getElementById("question")?.focus();
            }}
            className="inline-flex min-h-11 items-center self-start rounded-[var(--radius-sm)] border-2 border-input bg-surface px-4 font-medium hover:bg-muted"
          >
            {t("Ask.newQuestion")}
          </button>
        </div>
      ) : null}
      <SourceDrawer source={source} lang={lang} onClose={() => setSource(null)} />
    </div>
  );
}
