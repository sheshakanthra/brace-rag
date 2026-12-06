"""Rule DSL: ``rules/schemes/<scheme_id>.yaml`` (docs/04-ELIGIBILITY-ENGINE.md §3). Pure models."""

from collections.abc import Iterator
from datetime import date
from typing import Annotated, Any, Literal, Self, cast

from pydantic import (
    BaseModel,
    ConfigDict,
    Discriminator,
    Field,
    Strict,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
    Tag,
    model_validator,
)

from brace_engine.facts import KEBAB_ID, Bilingual, Period

Op = Literal[
    "eq",
    "ne",
    "in",
    "not_in",
    "lt",
    "lte",
    "gt",
    "gte",
    "between",
    "is_true",
    "is_false",
    "contains_any",
    "contains_all",
]
Status = Literal["draft", "verified", "retired"]
Scalar = StrictBool | StrictInt | StrictFloat | Annotated[date, Strict()] | StrictStr

NODE_KINDS: tuple[str, ...] = ("all", "any", "not", "cond", "unclear")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Cite(_Strict):
    """The exact source text behind a node: document, 1-based PDF page, verbatim quote."""

    doc_id: str = Field(pattern=KEBAB_ID)
    page: int = Field(ge=1)
    quote: str = Field(min_length=3)


class Cond(_Strict):
    """One testable condition on one fact."""

    fact: str
    op: Op
    value: Scalar | tuple[Scalar, ...] | None = None
    period: Period | None = Field(
        default=None, description="Required on money facts: the period the value refers to"
    )


class CondNode(_Strict):
    """A condition and the sentence it comes from."""

    cond: Cond
    cite: Cite


class Unclear(_Strict):
    """Something the source leaves open. Always UNKNOWN, so the engine abstains."""

    about: Bilingual
    cite: Cite | None = Field(
        default=None, description="Where the gap shows; null only when no source text exists"
    )


class UnclearNode(_Strict):
    """See :class:`Unclear`."""

    unclear: Unclear


class AllNode(_Strict):
    """Every child must hold."""

    all: tuple["Node", ...] = Field(min_length=1)


class AnyNode(_Strict):
    """At least one child must hold."""

    any: tuple["Node", ...] = Field(min_length=1)


class NotNode(_Strict):
    """The child must not hold."""

    not_: "Node" = Field(alias="not")


def _node_kind(value: Any) -> str | None:
    """Which node this is. Exactly one kind key must be present; anything else is an error."""
    if isinstance(value, dict):
        data = cast("dict[object, object]", value)
        kinds = [k for k in NODE_KINDS if k in data]
        return kinds[0] if len(kinds) == 1 else None
    models = (AllNode, AnyNode, NotNode, CondNode, UnclearNode)
    return next(
        (kind for kind, m in zip(NODE_KINDS, models, strict=True) if isinstance(value, m)), None
    )


type Node = Annotated[
    Annotated[AllNode, Tag("all")]
    | Annotated[AnyNode, Tag("any")]
    | Annotated[NotNode, Tag("not")]
    | Annotated[CondNode, Tag("cond")]
    | Annotated[UnclearNode, Tag("unclear")],
    Discriminator(_node_kind),
]


class DisplayItem(_Strict):
    """One cited, bilingual line on a scheme page."""

    en: str = Field(min_length=1)
    ta: str = Field(min_length=1)
    cite: Cite


class Display(_Strict):
    """Cited scheme-page content, human-verified together with the rule."""

    benefit: DisplayItem | None = None
    documents: tuple[DisplayItem, ...] = ()
    how_to_apply: DisplayItem | None = None

    def items(self) -> tuple[tuple[str, DisplayItem], ...]:
        """Every present item with its path."""
        out: list[tuple[str, DisplayItem]] = []
        if self.benefit is not None:
            out.append(("display.benefit", self.benefit))
        out += [(f"display.documents[{i}]", d) for i, d in enumerate(self.documents)]
        if self.how_to_apply is not None:
            out.append(("display.how_to_apply", self.how_to_apply))
        return tuple(out)


class SchemeRule(_Strict):
    """Schema of one rule file. Only a human sets ``status: verified`` (``brace rules review``)."""

    scheme_id: str = Field(pattern=KEBAB_ID)
    version: int = Field(ge=1)
    status: Status
    age_as_of: Literal["application_date"] | date = "application_date"
    effective_from: date | None = None
    eligibility: Node
    exclusions: Node | None = None
    display: Display = Display()
    open_questions: tuple[str, ...] = Field(
        default=(), description="For the reviewer: what the drafter could not settle"
    )
    verified_by: str | None = None
    verified_on: date | None = None
    review_notes: str | None = None

    @model_validator(mode="after")
    def _stamp(self) -> Self:
        if self.status == "verified" and not (self.verified_by and self.verified_on):
            raise ValueError("a verified rule needs verified_by and verified_on")
        return self

    def leaves(self) -> Iterator[tuple[str, CondNode | UnclearNode]]:
        """Every ``cond`` and ``unclear`` node with its path, in file order."""
        yield from _leaves("eligibility", self.eligibility)
        if self.exclusions is not None:
            yield from _leaves("exclusions", self.exclusions)

    def cites(self) -> Iterator[tuple[str, Cite | None]]:
        """Every node and display item with its citation."""
        for path, leaf in self.leaves():
            yield path, leaf.cite if isinstance(leaf, CondNode) else leaf.unclear.cite
        for path, item in self.display.items():
            yield path, item.cite


def children(node: Node) -> tuple[tuple[str, Node], ...]:
    """Path suffix and node for each direct child (empty for leaves)."""
    if isinstance(node, AllNode):
        return tuple((f".all[{i}]", c) for i, c in enumerate(node.all))
    if isinstance(node, AnyNode):
        return tuple((f".any[{i}]", c) for i, c in enumerate(node.any))
    if isinstance(node, NotNode):
        return ((".not", node.not_),)
    return ()


def _leaves(path: str, node: Node) -> Iterator[tuple[str, CondNode | UnclearNode]]:
    if isinstance(node, CondNode | UnclearNode):
        yield path, node
    for suffix, child in children(node):
        yield from _leaves(path + suffix, child)
