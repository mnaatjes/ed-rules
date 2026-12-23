"""Unit tests for ed-rules domain models, builder, and evaluator."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, dataclass

import pytest

from ed_rules import (
    Decision,
    Rule,
    RuleTable,
    RuleTableBuilder,
    RuleValidationError,
    evaluate_rules,
)


class _FakeObserver:
    def __init__(self) -> None:
        self.decisions: list[Decision] = []

    def on_decision(self, decision: Decision) -> None:
        self.decisions.append(decision)


@dataclass(frozen=True)
class _Order:
    total: float
    is_vip: bool


class _FailingObserver:
    def on_decision(self, decision: Decision) -> None:
        raise RuntimeError("observer boom")


def test_builder_and_evaluate_rules() -> None:
    table = (
        RuleTableBuilder("ed_connector")
        .rule("vip_discount", "order_gt_100", lambda o: o.total > 100 and o.is_vip)
        .rule("disabled_rule", "never_runs", lambda o: True, enabled=False)
        .build()
    )
    observer = _FakeObserver()
    decisions = evaluate_rules(_Order(total=150, is_vip=True), table, observer=observer)

    assert len(decisions) == 1
    assert decisions[0] == Decision(
        policy="ed_connector.vip_discount", matched=True, reason="order_gt_100"
    )
    assert observer.decisions == decisions


def test_observer_failure_is_isolated() -> None:
    table = RuleTableBuilder("ed_connector").rule("always", "ok", lambda _: True).build()
    decisions = evaluate_rules(object(), table, observer=_FailingObserver())
    assert len(decisions) == 1
    assert decisions[0].matched is True


def test_namespace_and_id_invariants() -> None:
    with pytest.raises(RuleValidationError, match="INV-RUL-NS-01"):
        RuleTableBuilder("Invalid-Name")
    with pytest.raises(RuleValidationError, match="INV-RUL-ID-01"):
        RuleTableBuilder("ed_connector").rule("dup", "r1", lambda _: True).rule(
            "dup", "r2", lambda _: False
        )
    with pytest.raises(RuleValidationError, match="INV-RUL-ID-01"):
        Rule(id=" ", reason="r", when=lambda _: True)


def test_async_predicate_rejected() -> None:
    async def _bad(ctx: object) -> bool:
        return True

    with pytest.raises(RuleValidationError, match="INV-RUL-FN-01"):
        RuleTableBuilder("ed_connector").rule("bad", "async", _bad)  # type: ignore[arg-type]


def test_immutability() -> None:
    table: RuleTable = RuleTableBuilder("ed_connector").rule("r1", "ok", lambda _: True).build()
    d = Decision(policy="ed_connector.r1", matched=True, reason="ok")
    with pytest.raises(FrozenInstanceError):
        table.namespace = "other"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        d.matched = False  # type: ignore[misc]
