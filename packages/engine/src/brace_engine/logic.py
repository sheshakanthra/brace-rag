"""Kleene strong three-valued logic (docs/04-ELIGIBILITY-ENGINE.md §4)."""

from collections.abc import Iterable
from enum import StrEnum


class Tri(StrEnum):
    """TRUE, FALSE or UNKNOWN. Compare with ``is``; it refuses to act as a Python boolean."""

    T = "T"
    F = "F"
    U = "U"

    def __bool__(self) -> bool:
        raise TypeError("a three-valued result has no truth value; compare with `is Tri.T`")


def tri(value: bool) -> Tri:
    """Lift a Python boolean."""
    return Tri.T if value else Tri.F


def not3(a: Tri) -> Tri:
    """Kleene NOT: U stays U."""
    if a is Tri.U:
        return Tri.U
    return Tri.F if a is Tri.T else Tri.T


def all3(values: Iterable[Tri]) -> Tri:
    """Kleene AND: any F gives F, else any U gives U, else T (empty: T)."""
    out = Tri.T
    for v in values:
        if v is Tri.F:
            return Tri.F
        if v is Tri.U:
            out = Tri.U
    return out


def any3(values: Iterable[Tri]) -> Tri:
    """Kleene OR: any T gives T, else any U gives U, else F (empty: F)."""
    out = Tri.F
    for v in values:
        if v is Tri.T:
            return Tri.T
        if v is Tri.U:
            out = Tri.U
    return out
