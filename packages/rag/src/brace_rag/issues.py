"""Validation findings shared by the ``brace ... validate`` commands."""

from dataclasses import dataclass
from typing import Literal

from pydantic import ValidationError

Level = Literal["error", "warning"]


@dataclass(frozen=True, slots=True)
class Issue:
    """One validation finding. ``where`` locates it (file, item id, field)."""

    level: Level
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.level.upper():7} {self.where}: {self.message}"


def error(where: str, message: str) -> Issue:
    """Build an error-level issue."""
    return Issue("error", where, message)


def warning(where: str, message: str) -> Issue:
    """Build a warning-level issue."""
    return Issue("warning", where, message)


def has_errors(issues: list[Issue]) -> bool:
    """True if any issue is an error."""
    return any(i.level == "error" for i in issues)


def from_validation_error(where: str, exc: ValidationError) -> list[Issue]:
    """Turn a Pydantic ``ValidationError`` into one error issue per failing field."""
    out: list[Issue] = []
    for err in exc.errors():
        loc = ".".join(str(p) for p in err["loc"])
        out.append(error(f"{where}{'.' + loc if loc else ''}", err["msg"]))
    return out
