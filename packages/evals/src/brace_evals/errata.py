"""Golden items known to be wrong (``eval/golden/errata.yaml``, human-maintained).

``golden.yaml`` is human-written and Claude never edits it. When an audit finds an item whose
expectation is wrong, the human lists it here. Eval runs then score it separately as a *golden
error* against the corrected expectation, and leave it out of every headline metric.
"""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

from brace_evals.golden import ITEM_ID, Behavior, ReasonCode, Verdict


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Erratum(_Strict):
    """One wrong item and what it should have expected."""

    id: str = Field(pattern=ITEM_ID)
    golden_says: str = Field(min_length=1)
    correct_behavior: Behavior
    correct_reason: ReasonCode | None = None
    correct_verdicts: dict[str, Verdict] = Field(default_factory=dict)
    why: str = Field(min_length=1)


class Errata(_Strict):
    """``eval/golden/errata.yaml``."""

    version: int = Field(ge=1)
    errata: list[Erratum] = Field(default_factory=list)

    @property
    def by_id(self) -> dict[str, Erratum]:
        """Errata keyed by item id."""
        return {e.id: e for e in self.errata}


def load_errata(path: Path) -> Errata:
    """The errata file, or an empty list when there is none."""
    if not path.exists():
        return Errata(version=1)
    return Errata.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
