"""Pipeline outcomes as API models: templates, citations and engine results (docs/08).

Text a user reads is either a guarded answer, engine output, or a template from
``templates/abstain.<lang>.yaml``.
"""

from collections.abc import Iterable
from functools import cache
from importlib.resources import files

import yaml

from brace_api.eligibility import EligibilityService, question_out, result_out, scheme_name
from brace_api.errors import Lang
from brace_api.runtime import AskRuntime
from brace_api.schemas import AskResponse, AskVersions, Citation, CoveredScheme
from brace_rag.answer.pipeline import Outcome, Stage
from brace_rag.answer.sources import Source

SNIPPET_CHARS = 280
MAX_SOURCES_ONLY = 3
NEEDS_SCHEME_LIST = ("LOW_RETRIEVAL_CONFIDENCE", "OUT_OF_SCOPE")


@cache
def templates(lang: Lang) -> dict[str, str]:
    """Load ``templates/abstain.<lang>.yaml``."""
    data: dict[str, str] = yaml.safe_load(
        files("brace_api").joinpath(f"templates/abstain.{lang}.yaml").read_text("utf-8")
    )
    return data


def stage_message(stage: Stage, lang: Lang) -> str:
    """What the progress line says."""
    return templates(lang)[f"stage_{stage}"]


def _title(source: Source, lang: Lang) -> str:
    if source.doc is None:
        return source.doc_id
    return (source.doc.title.ta if lang == "ta" else None) or source.doc.title.en


def _citation(source: Source, lang: Lang) -> Citation:
    text = " ".join(source.text.split())
    short = text if len(text) <= SNIPPET_CHARS else text[:SNIPPET_CHARS].rsplit(" ", 1)[0] + "…"
    return Citation(
        n=source.n,
        chunk_id=source.chunk_id,
        doc_id=source.doc_id,
        title=_title(source, lang),
        published_on=source.published_on,
        page=source.page_start,
        section=source.section,
        snippet=short,
        url=source.page_url,
    )


def _department(service: EligibilityService, scheme_ids: Iterable[str], lang: Lang) -> str:
    """The one department behind the schemes asked about, else a general phrase."""
    wanted = set(scheme_ids)
    names = {
        (s.department.ta if lang == "ta" else None) or s.department.en
        for s in service.book.registry.schemes
        if s.scheme_id in wanted
    }
    return names.pop() if len(names) == 1 else templates(lang)["department_fallback"]


def _text(outcome: Outcome, service: EligibilityService) -> str:
    """The message: the guarded answer, or a template."""
    if outcome.mode == "answer":
        return outcome.answer_md
    key = "greeting" if outcome.greeting else str(outcome.reason)
    department = _department(service, outcome.trace.targets, outcome.lang)
    return templates(outcome.lang)[key].replace("{department}", department)


def to_response(
    outcome: Outcome, service: EligibilityService, runtime: AskRuntime, trace_id: str
) -> AskResponse:
    """Build the response."""
    lang = outcome.lang
    rules = {r.scheme_id: r for r in service.book.ruleset.rules}
    versions = runtime.pipeline.versions
    newer = templates(lang)["newer_source"]
    return AskResponse(
        mode=outcome.mode,
        reason_code=outcome.reason,
        lang=lang,
        answer_md=_text(outcome, service),
        citations=[_citation(s, lang) for s in outcome.citations],
        eligibility=[result_out(service, r, rules[r.scheme_id], lang) for r in outcome.results],
        facts_used=dict(outcome.facts_used),
        proposed_facts=dict(outcome.proposed_facts),
        followup_questions=[question_out(service, q, lang) for q in outcome.questions],
        sources_only=[_citation(s, lang) for s in outcome.sources_only[:MAX_SOURCES_ONLY]],
        notes=[
            newer.replace("{title}", _title(s, lang)).replace("{date}", str(s.published_on))
            for s in outcome.preferred
        ],
        covered_schemes=[
            CoveredScheme(scheme_id=s.scheme_id, name=scheme_name(service, s.scheme_id))
            for s in service.book.registry.schemes
        ]
        if outcome.reason in NEEDS_SCHEME_LIST
        else [],
        disclaimer=templates(lang)["disclaimer"],
        trace_id=trace_id,
        versions=AskVersions(
            corpus=versions.corpus,
            rules=versions.rules,
            prompts=dict(versions.prompts),
            thresholds=versions.thresholds,
        ),
    )
