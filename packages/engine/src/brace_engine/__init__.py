"""BRACE eligibility engine.

Pure and deterministic: no I/O, no clock, no randomness, no environment reads. Rules are evaluated
with Kleene strong three-valued logic (TRUE / FALSE / UNKNOWN). The engine is the only component
allowed to produce an eligibility verdict (docs/04-ELIGIBILITY-ENGINE.md).

Files are read by the callers (``brace_rag.rulekit``), which pass parsed data in (ADR-017, ADR-026).
"""

from brace_engine.evaluator import Leaf, SchemeResult, evaluate_all, evaluate_rule
from brace_engine.facts import FactsRegistry, parse_facts, validate_facts
from brace_engine.planner import Question, next_questions
from brace_engine.render import render_rule
from brace_engine.rules import SchemeRule
from brace_engine.ruleset import RuleSchemaError, RuleSet, build_ruleset, parse_rule

__version__ = "0.0.0"

__all__ = [
    "FactsRegistry",
    "Leaf",
    "Question",
    "RuleSchemaError",
    "RuleSet",
    "SchemeResult",
    "SchemeRule",
    "__version__",
    "build_ruleset",
    "evaluate_all",
    "evaluate_rule",
    "next_questions",
    "parse_facts",
    "parse_rule",
    "render_rule",
    "validate_facts",
]
