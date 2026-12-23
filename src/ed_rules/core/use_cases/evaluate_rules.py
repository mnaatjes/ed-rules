"""Use case for evaluating a RuleTable against a context object."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ed_rules.core.domain.models import Decision, RuleTable

if TYPE_CHECKING:
    from ed_rules.core.ports.driven.observer_port import DecisionObserverPort


def evaluate_rules(
    ctx: Any,
    table: RuleTable,
    *,
    observer: DecisionObserverPort | None = None,
) -> list[Decision]:
    """Evaluate all enabled rules in `table` against `ctx`."""
    decisions: list[Decision] = []
    for rule in table.rules:
        if not rule.enabled:
            continue
        matched = bool(rule.when(ctx))
        decision = Decision(
            policy=f"{table.namespace}.{rule.id}",
            matched=matched,
            reason=rule.reason,
        )
        decisions.append(decision)
        if observer is not None:
            try:
                observer.on_decision(decision)
            except Exception:
                pass
    return decisions
