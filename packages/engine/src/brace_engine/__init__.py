"""BRACE eligibility engine.

Pure and deterministic: no I/O, no clock, no randomness, no environment reads. Rules are evaluated
with Kleene strong three-valued logic (TRUE / FALSE / UNKNOWN). The engine is the only component
allowed to produce an eligibility verdict.
Implemented in Phase 04 (see docs/04-ELIGIBILITY-ENGINE.md).
"""

__version__ = "0.0.0"

__all__ = ["__version__"]
