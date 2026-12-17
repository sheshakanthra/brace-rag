"""The answer pipeline (docs/05-RAG-PIPELINE.md §7-11).

scrub -> understand -> (engine and retrieval, at the same time) -> abstention gate -> generate ->
guards -> outcome. Verdicts come only from the engine. An ``answer`` outcome can only be built from
a guard report that passed, and every other outcome carries a reason code and no model text.

Outcomes hold no user-facing templates: the API turns them into localized text.
"""

import asyncio
import hashlib
import json
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import Executor
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Literal, Protocol

from brace_engine.evaluator import SchemeResult, evaluate_rule, json_value
from brace_engine.facts import FactValue
from brace_engine.planner import Question, next_questions
from brace_rag.answer.conflicts import Conflict, edition, find_conflicts
from brace_rag.answer.generate import (
    GeneratedAnswer,
    answer_prompt,
    generate,
    retry_message,
    user_message,
)
from brace_rag.answer.grounding import Grounded, ground_facts, names_a_person
from brace_rag.answer.guards import GuardReport, Guards, cited, normalize_marks
from brace_rag.answer.numbers import Numbers, numbers_in
from brace_rag.answer.resolve import SchemeResolver
from brace_rag.answer.sources import Source, number_sources
from brace_rag.answer.understand import Lang, Understanding, understand, understand_prompt
from brace_rag.config import Lexicons, Thresholds
from brace_rag.corpus.manifest import Document
from brace_rag.llm import LLM, LLMError, load_prompt
from brace_rag.pii import Scrubbed, scrub
from brace_rag.retrieve.hybrid import RetrievalResult
from brace_rag.rulekit import Rulebook

Mode = Literal["answer", "clarify", "abstain"]
AskReason = Literal[
    "MISSING_FACTS",  # A1
    "RULE_UNCLEAR",  # A2
    "RULE_UNVERIFIED",  # A3
    "LOW_RETRIEVAL_CONFIDENCE",  # A4
    "UNGROUNDED_ANSWER",  # A5
    "OUT_OF_SCOPE",  # A6
    "CONFLICTING_SOURCES",  # A7
    "DECISION_REQUEST",  # A8
    "SERVICE_DEGRADED",  # D1
]
Stage = Literal["understanding", "retrieving", "checking_eligibility", "generating", "verifying"]
STAGES: tuple[Stage, ...] = (
    "understanding",
    "retrieving",
    "checking_eligibility",
    "generating",
    "verifying",
)
MAX_TARGET_SCHEMES = 4
CACHE_SIZE = 512
CACHE_TTL_S = 3600.0

Progress = Callable[[Stage], None]


class Retrieval(Protocol):
    """The part of :class:`brace_rag.retrieve.hybrid.Retriever` the pipeline needs."""

    def search(
        self,
        query: str,
        variants: Sequence[str | None] = (),
        scheme_ids: Sequence[str] = (),
        scheme_confidence: float = 0.0,
    ) -> RetrievalResult:
        """The best chunks for ``query``."""
        ...


class GuardBypassError(AssertionError):
    """Something tried to answer without passing the guards. Always a bug."""


@dataclass(frozen=True, slots=True)
class AskInput:
    """One question. ``facts`` are validated and confirmed by the user."""

    question: str
    as_of: date
    lang: Lang | None = None
    facts: Mapping[str, FactValue] = field(default_factory=dict)
    scheme_ids: tuple[str, ...] = ()


@dataclass(slots=True)
class Trace:
    """How an outcome came about. Safe to log: no question, fact, answer or source text."""

    intent: str = ""
    intent_was: str = ""  # the model's intent, when a rule replaced it (see _general_question)
    understood_by: str = ""
    input_lang: str = ""
    variants: int = 0
    targets: tuple[str, ...] = ()
    confidence: float | None = None
    guards: list[tuple[str, ...]] = field(default_factory=list)  # failed guards, per attempt
    guards_passed: bool = False
    models: list[str] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)
    cached: bool = False
    thin: tuple[str, ...] = ()  # named schemes the sources cover only thinly
    reached_tau: bool = False  # got as far as the A4 τ_retrieval check (calibration replays it)
    degraded: bool = False  # generation was down (also when a rule question fell back to clarify)


@dataclass(frozen=True, slots=True)
class RejectedDraft:
    """A generated answer the guards turned down, and why. Content: for eval reports only, never
    logged or sent to a user."""

    answer_md: str
    problems: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Outcome:
    """What to tell the user. ``answer_md`` is set only for ``mode == "answer"``."""

    mode: Mode
    reason: AskReason | None
    lang: Lang
    trace: Trace
    greeting: bool = False
    answer_md: str = ""
    citations: tuple[Source, ...] = ()
    sources_only: tuple[Source, ...] = ()
    results: tuple[SchemeResult, ...] = ()
    questions: tuple[Question, ...] = ()
    facts_used: Mapping[str, object] = field(default_factory=dict)
    proposed_facts: Mapping[str, object] = field(default_factory=dict)
    preferred: tuple[Source, ...] = ()  # newer documents that overruled older ones
    context: tuple[Source, ...] = ()  # every source the answer was written from (eval judge)
    rejected: tuple[RejectedDraft, ...] = ()  # drafts the guards refused (eval reports only)

    def __post_init__(self) -> None:
        if self.mode == "answer":
            if not self.trace.guards_passed or not self.answer_md or not self.citations:
                raise GuardBypassError("an answer must pass every guard and cite a source")
        elif self.answer_md or (self.reason is None and not self.greeting):
            raise GuardBypassError("a non-answer has a reason and no model text")


@dataclass(frozen=True, slots=True)
class Versions:
    """What the answers depend on (cache key, ``/v1/meta``)."""

    corpus: str
    rules: str
    thresholds: int
    prompts: Mapping[str, int]


def prompt_versions() -> dict[str, int]:
    """Versions of the prompts used at query time."""
    return {name: load_prompt(name).version for name in ("understand", "answer")}


class _AnswerCache:
    """In memory only, because outcomes contain the user's facts. Keys are hashes."""

    def __init__(self, clock: Callable[[], float]) -> None:
        self._items: OrderedDict[str, tuple[float, Outcome]] = OrderedDict()
        self._lock = threading.Lock()
        self._clock = clock

    def get(self, key: str) -> Outcome | None:
        with self._lock:
            found = self._items.get(key)
            if found is None or self._clock() - found[0] > CACHE_TTL_S:
                return None
            self._items.move_to_end(key)
            return found[1]

    def put(self, key: str, outcome: Outcome) -> None:
        with self._lock:
            self._items[key] = (self._clock(), outcome)
            self._items.move_to_end(key)
            while len(self._items) > CACHE_SIZE:
                self._items.popitem(last=False)


@dataclass(slots=True)
class _Run:
    """Working state of one question."""

    ask: AskInput
    question: Scrubbed
    trace: Trace
    u: Understanding
    lang: Lang
    grounded: Grounded
    facts: dict[str, object]
    targets: tuple[str, ...]
    sources: tuple[Source, ...] = ()
    results: tuple[SchemeResult, ...] = ()
    preferred: tuple[Source, ...] = ()
    thin_names: tuple[str, ...] = ()  # in the answer's language
    # The clarify a rule question falls back on when its answer does not pass (see _rule_first).
    fallback: Outcome | None = None
    rejected: list[RejectedDraft] = field(default_factory=list["RejectedDraft"])


class AnswerPipeline:
    """Build once, :meth:`ask` per question."""

    def __init__(
        self,
        *,
        book: Rulebook,
        docs: Mapping[str, Document],
        retriever: Retrieval,
        understand_llm: LLM,
        generate_llm: LLM,
        thresholds: Thresholds,
        lexicons: Lexicons,
        corpus_version: str,
        thin_schemes: frozenset[str] = frozenset(),
        executor: Executor | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """``thin_schemes``: schemes the corpus covers only thinly
        (:func:`brace_rag.answer.coverage.thin_in_corpus`)."""
        self._book = book
        self._docs = docs
        self._retriever = retriever
        self._qu = understand_llm
        self._gen = generate_llm
        self._cfg = thresholds
        self._lex = lexicons
        self._executor = executor
        self._clock = clock
        self._resolver = SchemeResolver(book.registry)
        self._names = {s.scheme_id: s.names for s in book.registry.schemes}
        self._thin = thin_schemes
        self._qu_prompt = understand_prompt(book.ruleset.facts)
        self._guards = Guards(
            lexicons.guards,
            self._resolver,
            thresholds.generation.max_answer_chars,
            instructions=(load_prompt("answer").text, self._qu_prompt.text),
        )
        self._gen_prompts = {
            lang: answer_prompt(lang, thresholds.generation) for lang in ("ta", "en")
        }
        self._cache = _AnswerCache(clock)
        self._search_lock = threading.Lock()  # fast tokenizers do not like two threads
        self.versions = Versions(
            corpus=corpus_version,
            rules=book.ruleset.version,
            thresholds=thresholds.version,
            prompts=prompt_versions(),
        )

    @property
    def models(self) -> dict[str, str]:
        """The first model of each chain."""
        return {"understand": self._qu.primary, "generate": self._gen.primary}

    # ------------------------------------------------------------------ entry point
    async def ask(self, ask: AskInput, progress: Progress = lambda _: None) -> Outcome:
        """Answer, ask for missing facts, or abstain with a reason. Never raises for LLM trouble."""
        start = self._clock()
        key = self._cache_key(ask)
        hit = self._cache.get(key)
        if hit is not None:
            return replace(hit, trace=replace(hit.trace, cached=True))
        outcome = await self._answer(ask, progress)
        outcome.trace.timings_ms["total"] = self._ms(start)
        fresh = outcome.reason != "SERVICE_DEGRADED" and not outcome.trace.degraded
        if fresh and outcome.trace.understood_by == "llm":
            self._cache.put(key, outcome)
        return outcome

    def _cache_key(self, ask: AskInput) -> str:
        blob = json.dumps(
            [
                " ".join(ask.question.split()).casefold(),
                ask.lang,
                sorted((k, json_value(v)) for k, v in ask.facts.items()),
                sorted(ask.scheme_ids),
                ask.as_of.isoformat(),
                self.versions.corpus,
                self.versions.rules,
            ],
            ensure_ascii=False,
        )
        return hashlib.sha256(blob.encode()).hexdigest()

    def _ms(self, start: float) -> float:
        return round((self._clock() - start) * 1000, 1)

    async def _thread[T](
        self, name: str, trace: Trace, fn: Callable[[], T], *, cpu: bool = True
    ) -> T:
        """Run blocking work off the event loop and time it. CPU work (embedding, retrieval, the
        engine, guards) goes to the inference executor; an LLM call (``cpu=False``) only waits on
        the network, so it goes to the loop's default pool and never queues behind another
        question's model work (ADR-046). Work still queued when its question is cancelled never
        starts, in either pool."""
        start = self._clock()
        executor = self._executor if cpu else None
        try:
            return await asyncio.get_running_loop().run_in_executor(executor, fn)
        finally:
            trace.timings_ms[name] = trace.timings_ms.get(name, 0.0) + self._ms(start)

    # ------------------------------------------------------------------ the stages
    async def _answer(self, ask: AskInput, progress: Progress) -> Outcome:
        progress("understanding")
        run = await self._understand(ask)
        early = self._gate_before_retrieval(run)
        if early is not None:
            return early

        progress("retrieving")
        progress("checking_eligibility")
        found, run.results = await asyncio.gather(
            self._thread("retrieve", run.trace, lambda: self._retrieve(run)),
            self._thread("engine", run.trace, lambda: self._evaluate(run)),
        )
        run.trace.variants = len(found.variants)
        run.trace.confidence = found.confidence
        run.sources = number_sources(found.final, self._docs)

        gated = await self._thread(
            "gate", run.trace, lambda: self._gate_before_generation(run, found)
        )
        if gated is not None:
            return run.fallback or gated

        progress("generating")
        outcome = await self._generate(run, progress)
        return outcome if outcome.mode == "answer" else (run.fallback or outcome)

    async def _understand(self, ask: AskInput) -> _Run:
        trace = Trace()
        question = scrub(ask.question)
        u = await self._thread(
            "understand",
            trace,
            lambda: understand(question, self._qu, self._qu_prompt, self._lex.intents),
            cpu=False,
        )
        confirmed = {k: json_value(v) for k, v in ask.facts.items()}
        grounded = ground_facts(
            question, u.proposed_facts, self._book.ruleset.facts, self._lex.facts, confirmed
        )
        if self._general_question(question, u, grounded, confirmed):
            trace.intent_was = u.intent
            u = u.model_copy(update={"intent": "scheme_info", "needs_eligibility": False})
        trace.intent, trace.understood_by, trace.input_lang = u.intent, u.source, u.lang
        targets = ask.scheme_ids or self._targets(question, u)
        trace.targets = targets
        return _Run(
            ask=ask,
            question=question,
            trace=trace,
            u=u,
            lang=ask.lang or u.answer_lang,
            grounded=grounded,
            facts={**grounded.accepted, **confirmed},
            targets=targets,
        )

    def _general_question(
        self,
        question: Scrubbed,
        u: Understanding,
        grounded: Grounded,
        confirmed: Mapping[str, object],
    ) -> bool:
        """An eligibility question that names nobody (no "I", no "my son") and states no fact is a
        general one ("what disability percentage do you need?"): the engine would have nothing to
        decide and could only ask for every fact of every scheme. Answer it from the documents."""
        return (
            u.needs_eligibility
            and not grounded.accepted
            and not confirmed
            and not names_a_person(question, self._lex.facts)
        )

    def _targets(self, question: str, u: Understanding) -> tuple[str, ...]:
        """Schemes the question names: every exact name in it or in its rewrites, else the closest
        fuzzy match, in the user's own words if possible."""
        texts = [t for t in (question, u.query_ta, u.query_en, *u.scheme_mentions) if t]
        exact = dict.fromkeys(i for t in texts for i in self._resolver.exact_ids(t))
        if exact:
            return tuple(exact)[:MAX_TARGET_SCHEMES]
        threshold = self._cfg.retrieval.scheme_filter_min_confidence
        for text in texts:
            ids, _ = self._resolver.confident_ids(text, threshold)
            if ids:
                return tuple(ids[:MAX_TARGET_SCHEMES])
        return ()

    def _retrieve(self, run: _Run) -> RetrievalResult:
        with self._search_lock:
            return self._retriever.search(
                run.question,
                variants=[run.u.query_en, run.u.query_ta],
                scheme_ids=run.targets,
                scheme_confidence=1.0 if run.targets else 0.0,
            )

    def _evaluate(self, run: _Run) -> tuple[SchemeResult, ...]:
        """Engine results when the person wants to know whether they qualify."""
        if not run.u.needs_eligibility:
            return ()
        ruleset = self._book.ruleset
        return tuple(
            evaluate_rule(rule, ruleset, run.facts, run.ask.as_of)
            for rule in ruleset.rules
            if rule.status != "retired" and (not run.targets or rule.scheme_id in run.targets)
        )

    # ------------------------------------------------------------------ abstention gates
    def _gate_before_retrieval(self, run: _Run) -> Outcome | None:
        u = run.u
        if u.intent == "greeting":
            return Outcome("clarify", None, run.lang, run.trace, greeting=True)
        if u.intent == "decision_request":  # A8
            return self._stop(run, "DECISION_REQUEST")
        sure = u.confidence >= self._cfg.abstention.out_of_scope_min_confidence
        if u.intent == "out_of_scope" and sure:  # A6
            return self._stop(run, "OUT_OF_SCOPE")
        return None

    def _gate_before_generation(self, run: _Run, found: RetrievalResult) -> Outcome | None:
        unknown_scheme = run.u.scheme_mentions and not run.targets
        if run.u.needs_eligibility:
            if unknown_scheme:  # a verdict on a scheme we have no rule for
                return self._stop(run, "LOW_RETRIEVAL_CONFIDENCE")
            undecided = self._undecided(run)
            if undecided is not None and not self._rule_first(run, undecided):
                return undecided
        run.trace.reached_tau = True
        if not run.sources or (found.confidence or 0.0) < self._cfg.abstention.tau_retrieval:  # A4
            return self._stop(run, "LOW_RETRIEVAL_CONFIDENCE")
        named = set(run.targets)
        if named and not any(named & set(s.scheme_ids) for s in run.sources):
            return self._stop(run, "LOW_RETRIEVAL_CONFIDENCE")
        return self._conflicts(run)

    def _undecided(self, run: _Run) -> Outcome | None:
        """A1-A3: None when the engine decided. With no scheme named, a "no" for one of many schemes
        is not yet an answer, so keep asking until one is a "yes" or nothing is left to ask."""
        verdicts = {r.verdict for r in run.results}
        if "ELIGIBLE" in verdicts or (run.targets and "NOT_ELIGIBLE" in verdicts):
            return None
        if verdicts == {"NOT_ELIGIBLE"}:
            return None
        codes = {r.reason_code for r in run.results}
        if "MISSING_FACTS" in codes:
            questions = next_questions(
                run.results,
                self._book.ruleset.facts,
                asked=run.facts.keys(),
                max_n=self._cfg.limits.max_next_questions,
            )
            if questions:
                return self._stop(run, "MISSING_FACTS", questions=questions)
        return self._stop(run, "RULE_UNCLEAR" if "RULE_UNCLEAR" in codes else "RULE_UNVERIFIED")

    @staticmethod
    def _rule_first(run: _Run, undecided: Outcome) -> bool:
        """A person asks what a rule says ("my friend is a transgender student, can she get it?",
        "can my adult son be a separate beneficiary?") and the engine still needs facts: answer
        with the rule from the documents and ask for the facts after it. The clarify is kept: if
        the answer does not pass every gate and guard, the person gets exactly that clarify. The
        answer never states a verdict (answer.md rules 9-10, the verdict-lock guard)."""
        if not run.u.asks_rule or undecided.reason != "MISSING_FACTS":
            return False
        run.fallback = undecided
        return True

    def _conflicts(self, run: _Run) -> Outcome | None:
        """A7; or, when one document is newer, drop what the older one says."""
        found = find_conflicts(run.sources, run.targets, run.u.intent, self._resolver)
        unsettled = [c for c in found if c.preferred is None]
        if unsettled:
            return self._stop(run, "CONFLICTING_SOURCES", sources=unsettled[0].sources)
        for conflict in found:
            self._prefer(run, conflict)
        return None

    @staticmethod
    def _prefer(run: _Run, conflict: Conflict) -> None:
        newest = conflict.preferred
        if newest is None:  # pragma: no cover - the caller checked
            return
        old = {s.chunk_id for s in conflict.sources if edition(s.doc_id) != edition(newest.doc_id)}
        run.sources = tuple(s for s in run.sources if s.chunk_id not in old)
        if newest not in run.preferred:
            run.preferred = (*run.preferred, newest)

    def _stop(
        self,
        run: _Run,
        reason: AskReason,
        *,
        questions: tuple[Question, ...] = (),
        sources: tuple[Source, ...] | None = None,
    ) -> Outcome:
        """An outcome without model text."""
        return Outcome(
            mode="clarify" if reason == "MISSING_FACTS" else "abstain",
            reason=reason,
            lang=run.lang,
            trace=run.trace,
            # A4 means the sources are not about the question: showing them would mislead.
            sources_only=()
            if reason == "LOW_RETRIEVAL_CONFIDENCE"
            else (run.sources if sources is None else sources),
            results=run.results,
            questions=questions,
            facts_used=run.facts,
            proposed_facts=run.grounded.suggested,
            rejected=tuple(run.rejected),
        )

    # ------------------------------------------------------------------ generation and guards
    def _mark_thin(self, run: _Run) -> None:
        """Which named schemes the corpus covers only thinly, and their names."""
        ids = tuple(t for t in run.targets if t in self._thin)
        run.trace.thin = ids
        names = [self._names[i] for i in ids if i in self._names]
        run.thin_names = tuple((n.ta or n.en) if run.lang == "ta" else n.en for n in names)

    async def _generate(self, run: _Run, progress: Progress) -> Outcome:
        cfg = self._cfg.generation
        prompt = self._gen_prompts[run.lang]
        self._mark_thin(run)
        base = user_message(
            run.question,
            run.sources,
            run.results,
            self._book.ruleset.facts,
            run.lang,
            thin=run.thin_names,
        )
        user = base
        for attempt in range(cfg.max_regenerations + 1):
            message = user
            try:
                done = await self._thread(
                    "generate",
                    run.trace,
                    lambda m=message: generate(self._gen, prompt, m, cfg.temperature),
                    cpu=False,
                )
            except LLMError:  # D1
                run.trace.degraded = True
                return self._stop(run, "SERVICE_DEGRADED")
            run.trace.models.append(f"{done.provider}:{done.model}")
            draft = done.value
            if draft.insufficient_context or not draft.answer_md.strip():  # A4
                return self._stop(run, "LOW_RETRIEVAL_CONFIDENCE")
            if attempt == 0:
                progress("verifying")
            report = await self._thread("guards", run.trace, lambda d=draft: self._check(run, d))
            run.trace.guards.append(report.failed)
            if report.passed:
                return self._passed(run, draft, report)
            run.rejected.append(RejectedDraft(draft.answer_md, tuple(report.messages())))
            user = retry_message(base, draft.answer_md, report.messages())
        return self._stop(run, "UNGROUNDED_ANSWER")  # A5

    def _check(self, run: _Run, draft: GeneratedAnswer) -> GuardReport:
        return self._guards.check(
            draft,
            sources=run.sources,
            results=run.results,
            # "People of 26 can get it" answers "I am 26, can I?": no echo of the person's numbers.
            question_numbers=Numbers() if run.results else numbers_in(run.question),
            lang=run.lang,
            thin=run.thin_names,
        )

    def _passed(self, run: _Run, draft: GeneratedAnswer, report: GuardReport) -> Outcome:
        run.trace.guards_passed = report.passed
        answer = normalize_marks(draft.answer_md)
        by_n = {s.n: s for s in run.sources}
        return Outcome(
            mode="answer",
            reason=None,
            lang=run.lang,
            trace=run.trace,
            answer_md=answer,
            citations=tuple(by_n[n] for n in sorted(cited(answer))),
            results=run.results,
            questions=() if run.fallback is None else run.fallback.questions,
            facts_used=run.facts,
            proposed_facts=run.grounded.suggested,
            preferred=run.preferred,
            context=run.sources,
            rejected=tuple(run.rejected),
        )
