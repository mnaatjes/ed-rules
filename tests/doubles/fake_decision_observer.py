"""In-memory test double for DecisionObserverPort."""

from __future__ import annotations

from ed_rules.core.domain.models import Decision
from ed_rules.core.ports.driven.observer_port import DecisionObserverPort


class FakeDecisionObserverAdapter(DecisionObserverPort):
    """In-memory test double recording Decision instances."""

    def __init__(self) -> None:
        self.decisions: list[Decision] = []

    def on_decision(self, decision: Decision) -> None:
        self.decisions.append(decision)
