"""Eligibility service: the loaded rules, and engine results as API models.

Verdicts come only from ``brace_engine``. Nothing here calls an LLM, and a scheme whose rule is not
human-verified exposes no rule text, benefit or verdict (docs/04 §4).
"""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import cache
from importlib.resources import files
from pathlib import Path

import structlog
import yaml
from pydantic import ValidationError

from brace_api.errors import Lang
from brace_api.schemas import (
    Benefit,
    CiteOut,
    EvaluateResponse,
    EvaluationSummary,
    FactOption,
    FactOut,
    FactsResponse,
    FailedCondition,
    LocalizedName,
    NextQuestion,
    RuleNode,
    RuleOut,
    SchemeDetail,
    SchemeDisplay,
    SchemeDocument,
    SchemeListItem,
    SchemeResultOut,
    TextWithCite,
)
from brace_api.settings import Settings
from brace_engine.evaluator import SchemeResult, evaluate_rule, json_value
from brace_engine.facts import Bilingual, FactValue
from brace_engine.planner import Question, next_questions
from brace_engine.render import UNVERIFIED, RenderedNode, condition_text, render_rule
from brace_engine.rules import Cite, DisplayItem, SchemeRule
from brace_rag.config import load_thresholds
from brace_rag.corpus.manifest import Document, load_manifest
from brace_rag.corpus.registry import Scheme
from brace_rag.rulekit import Rulebook, RulebookError, load_rulebook
from brace_rag.yamlio import YamlFileError

IST = timezone(timedelta(hours=5, minutes=30), "IST")

log = structlog.get_logger("brace.eligibility")


@dataclass(frozen=True, slots=True)
class EligibilityService:
    """Rules, documents and limits, loaded once at startup."""

    book: Rulebook
    docs: Mapping[str, Document]
    max_questions: int
    thresholds_version: int


def load_service(settings: Settings) -> EligibilityService | None:
    """Load rules, manifest and thresholds. None (and an error log) if any is broken: the routes
    then answer 503 instead of guessing."""
    try:
        thresholds = load_thresholds(Path(settings.thresholds_path))
        return EligibilityService(
            book=load_rulebook(Path(settings.rules_dir)),
            docs=load_manifest(Path(settings.manifest_path)).by_id(),
            max_questions=thresholds.limits.max_next_questions,
            thresholds_version=thresholds.version,
        )
    except (RulebookError, YamlFileError, ValidationError, OSError) as exc:
        log.error("rules_not_loaded", exc_type=type(exc).__name__, error=str(exc)[:500])
        return None


def today_ist() -> date:
    """Today's date in India."""
    return datetime.now(IST).date()


@cache
def texts(lang: Lang) -> dict[str, str]:
    """Load ``templates/eligibility.<lang>.yaml``."""
    data: dict[str, str] = yaml.safe_load(
        files("brace_api").joinpath(f"templates/eligibility.{lang}.yaml").read_text("utf-8")
    )
    return data


def pick(text: Bilingual, lang: Lang) -> str:
    """The text in the requested language."""
    return text.ta if lang == "ta" else text.en


class CiteList:
    """Numbers citations ``[1]``, ``[2]`` … in order of first use, without duplicates."""

    def __init__(self, docs: Mapping[str, Document]) -> None:
        self._docs = docs
        self._cites: list[Cite] = []

    def add(self, cite: Cite) -> int:
        """The number of ``cite``, adding it if it is new."""
        if cite not in self._cites:
            self._cites.append(cite)
        return self._cites.index(cite) + 1

    def mark(self, text: str, cite: Cite | None) -> str:
        """``text`` followed by its citation number."""
        return text if cite is None else f"{text} [{self.add(cite)}]"

    def out(self) -> list[CiteOut]:
        """The numbered list, with page links."""
        return [
            CiteOut(n=n, doc_id=c.doc_id, page=c.page, quote=c.quote, url=self._url(c))
            for n, c in enumerate(self._cites, start=1)
        ]

    def _url(self, cite: Cite) -> str | None:
        doc = self._docs.get(cite.doc_id)
        return None if doc is None else f"{doc.source_url}#page={cite.page}"


# --------------------------------------------------------------------------- facts
def facts_response(service: EligibilityService, lang: Lang) -> FactsResponse:
    """Every fact the wizard can ask about."""
    registry = service.book.ruleset.facts
    return FactsResponse(
        version=registry.version,
        facts=[
            FactOut(
                fact_id=fact_id,
                type=f.type,
                label=pick(f.label, lang),
                question=pick(f.ask, lang),
                why=pick(f.why, lang),
                sensitivity=f.sensitivity,
                min=f.min,
                max=f.max,
                unit=f.unit,
                period=f.period,
                values=None
                if f.values is None or f.labels is None
                else [FactOption(value=v, label=pick(f.labels[v], lang)) for v in f.values],
            )
            for fact_id, f in registry.facts.items()
        ],
    )


# --------------------------------------------------------------------------- evaluate
def result_out(
    service: EligibilityService, r: SchemeResult, rule: SchemeRule, lang: Lang
) -> SchemeResultOut:
    """One engine result as the API shows it. ``[n]`` in its texts points into its ``cites``."""
    cites = CiteList(service.docs)
    if r.decisive:
        pairs = zip(r.reasons, r.decisive, strict=True)
        reasons = [cites.mark(pick(text, lang), leaf.cite) for text, leaf in pairs]
    else:
        reasons = [pick(text, lang) for text in r.reasons]
    registry = service.book.ruleset.facts
    failed = [
        FailedCondition(
            fact_id=leaf.cond.fact,
            text=pick(condition_text(leaf.cond, registry), lang),
            cite_n=None if leaf.cite is None else cites.add(leaf.cite),
        )
        for leaf in r.failed_conditions
        if leaf.cond is not None
    ]
    benefit = rule.display.benefit if rule.status == "verified" else None
    return SchemeResultOut(
        scheme_id=r.scheme_id,
        name=scheme_name(service, r.scheme_id),
        verdict=r.verdict,
        reason_code=r.reason_code,
        reasons=reasons,
        missing_facts=list(r.missing_facts),
        failed_conditions=failed,
        benefit=None
        if benefit is None
        else Benefit(
            text=benefit.ta if lang == "ta" else benefit.en, cite_n=cites.add(benefit.cite)
        ),
        cites=cites.out(),
    )


def scheme_name(service: EligibilityService, scheme_id: str) -> LocalizedName:
    """The scheme's name in both languages."""
    s = next(s for s in service.book.registry.schemes if s.scheme_id == scheme_id)
    return LocalizedName(en=s.names.en, ta=s.names.ta)


def _why(n: int, lang: Lang) -> str:
    return texts(lang)["needed_one" if n == 1 else "needed_many"].format(n=n)


def question_out(service: EligibilityService, q: Question, lang: Lang) -> NextQuestion:
    """A fact to ask for, localized."""
    fact = service.book.ruleset.facts.facts[q.fact_id]
    return NextQuestion(
        fact_id=q.fact_id, question=pick(fact.ask, lang), why=_why(len(q.scheme_ids), lang)
    )


def evaluate(
    service: EligibilityService,
    facts: Mapping[str, FactValue],
    *,
    scheme_ids: Collection[str] | None,
    as_of: date,
    lang: Lang,
    asked: Collection[str],
    declined: Collection[str],
) -> EvaluateResponse:
    """Run the engine and build the response. ``facts`` are already validated."""
    ruleset = service.book.ruleset
    rules = [r for r in ruleset.rules if scheme_ids is None or r.scheme_id in scheme_ids]
    results = [evaluate_rule(rule, ruleset, facts, as_of) for rule in rules]
    verdicts = [r.verdict for r in results]
    questions = next_questions(
        results, ruleset.facts, asked=asked, declined=declined, max_n=service.max_questions
    )
    return EvaluateResponse(
        results=[
            result_out(service, r, rule, lang) for r, rule in zip(results, rules, strict=True)
        ],
        summary=EvaluationSummary(
            eligible=verdicts.count("ELIGIBLE"),
            maybe=verdicts.count("UNKNOWN"),
            not_eligible=verdicts.count("NOT_ELIGIBLE"),
        ),
        next_questions=[question_out(service, q, lang) for q in questions],
        facts_used={k: json_value(v) for k, v in facts.items()},
        as_of=as_of,
        rules_version=ruleset.version,
    )


# --------------------------------------------------------------------------- schemes
def list_item(service: EligibilityService, s: Scheme) -> SchemeListItem:
    """One row of the scheme directory."""
    rule = service.book.ruleset.get(s.scheme_id)
    return SchemeListItem(
        scheme_id=s.scheme_id,
        name=LocalizedName(en=s.names.en, ta=s.names.ta),
        department=LocalizedName(en=s.department.en, ta=s.department.ta),
        level=s.level,
        categories=list(s.categories),
        tags=list(s.beneficiary_tags),
        scheme_status=s.scheme_status,
        rule_verified=rule is not None and rule.status == "verified",
    )


def _node(node: RenderedNode, cites: CiteList, lang: Lang) -> RuleNode:
    return RuleNode(
        kind=node.kind,
        text=pick(node.text, lang),
        cite_n=None if node.cite is None else cites.add(node.cite),
        children=[_node(child, cites, lang) for child in node.children],
    )


def _item(item: DisplayItem | None, cites: CiteList, lang: Lang) -> TextWithCite | None:
    if item is None:
        return None
    return TextWithCite(text=item.ta if lang == "ta" else item.en, cite_n=cites.add(item.cite))


def scheme_detail(service: EligibilityService, s: Scheme, lang: Lang) -> SchemeDetail:
    """A scheme page: rendered rule and cited display fields, only if the rule is verified."""
    ruleset = service.book.ruleset
    rule = ruleset.get(s.scheme_id)
    cites = CiteList(service.docs)
    rule_out: RuleOut | None = None
    display: SchemeDisplay | None = None
    if rule is not None and rule.status == "verified":
        rendered = render_rule(rule, ruleset.facts)
        rule_out = RuleOut(
            version=rule.version,
            verified_on=rule.verified_on,
            eligibility=_node(rendered.eligibility, cites, lang),
            exclusions=None
            if rendered.exclusions is None
            else _node(rendered.exclusions, cites, lang),
        )
        d = rule.display
        display = SchemeDisplay(
            benefit=_item(d.benefit, cites, lang),
            documents=[t for item in d.documents if (t := _item(item, cites, lang)) is not None],
            how_to_apply=_item(d.how_to_apply, cites, lang),
        )
    return SchemeDetail(
        **list_item(service, s).model_dump(),
        rule=rule_out,
        display=display,
        notice=None if rule_out is not None else pick(UNVERIFIED, lang),
        cites=cites.out(),
        documents=[
            SchemeDocument(
                doc_id=doc.doc_id,
                title=LocalizedName(en=doc.title.en, ta=doc.title.ta),
                lang=doc.lang,
                url=doc.source_url,
            )
            for doc_id in s.doc_ids
            if (doc := service.docs.get(doc_id)) is not None
        ],
        rules_version=ruleset.version,
    )
