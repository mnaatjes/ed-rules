"""Driven port for observing evaluated Decision outcomes."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ed_rules.core.domain.models import Decision
from ed_rules.core.ports.base import DrivenPort


@runtime_checkable
class DecisionObserverPort(DrivenPort, Protocol):
    """Port implemented by observability adapters (e.g. ed-monitor)."""

    def on_decision(self, decision: Decision) -> None: ...
