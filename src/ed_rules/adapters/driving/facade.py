"""Driving facade for ed-rules."""

from ed_rules.core.domain.exceptions import RuleValidationError
from ed_rules.core.domain.models import Decision, Rule, RuleTable, RuleTableBuilder
from ed_rules.core.ports.driven.observer_port import DecisionObserverPort
from ed_rules.core.use_cases.evaluate_rules import evaluate_rules

DecisionObserver = DecisionObserverPort

__all__ = [
    "Decision",
    "DecisionObserver",
    "DecisionObserverPort",
    "Rule",
    "RuleTable",
    "RuleTableBuilder",
    "RuleValidationError",
    "evaluate_rules",
]
