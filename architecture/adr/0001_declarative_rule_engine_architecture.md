---
title: "ADR 0001: Declarative Rule Engine Architecture (ed-rules)"
tags: ["adr", "architecture", "ed-rules", "rule-engine", "hexagonal", "invariants"]
created_at: "2026-12-23"
last_updated_at: "2026-12-23"
status: "accepted"
---

# ADR 0001: Declarative Rule Engine Architecture (`ed-rules`)

* **Status:** Accepted
* **Date:** 2026-12-23
* **Deciders:** `@mnaatjes`
* **Upstream Reference:** `ed-integration-smoke` ADR 0033 & RFC 0013

## 1. Context and Problem Statement

Leaf `ed-*` packages (such as `ed-connector`) need a deterministic, testable way to evaluate package-local business rules and surface why a rule matched or missed, without coupling business logic to monitoring or I/O backends.

## 2. Decision Drivers

1. **Zero Monitoring Coupling:** Leaf `ed-*` packages must evaluate rules even when `ed-monitor` is absent or disabled.
2. **Pure CPU & Synchronous:** Rule evaluation must never perform network/disk I/O or await coroutines.
3. **Common Observability Contract:** Rule outcomes must map cleanly to `ed-monitor`'s `MetricRecord` via an injected `DecisionObserver` port.

## 3. Considered Options

1. **Inline `if/else` branches per package** — Scatters policy logic and hides decision reasons.
2. **Bundle `ed-rules` inside a shared `ed-producers` package with `ed-probes`** — Forces leaf packages to transitively pull in monitoring dependencies.
3. **Standalone pure-CPU `ed-rules` package with `DecisionObserver` port (Chosen)** — Keeps leaf packages decoupled from monitoring while exposing a clean observation hook.

## 4. Decision Outcome

`ed-rules` is implemented as a standalone, stdlib-only hexagonal package:

* **Core Domain (`core/domain/`):** Immutable `Decision(policy, matched, reason)`, `Rule`, `RuleTable`, and `RuleTableBuilder`.
* **Core Port (`core/ports/`):** `DecisionObserver.on_decision(decision: Decision) -> None`.
* **Use Case (`core/use_cases/`):** `evaluate_rules(ctx, table, observer=None) -> list[Decision]`.

### Data-Model, Builder, and Consuming Package Placement

* **`Decision` Data-Model:** Immutable `@dataclass(frozen=True, slots=True)` with `policy: str` (`"<namespace>.<rule_id>"`), `matched: bool`, and `reason: str`.
* **`RuleTableBuilder`:** Fluent builder validating `INV-RUL-NS-01`, `INV-RUL-ID-01`, and `INV-RUL-FN-01` at build time:
  ```python
  RULES = (
      RuleTableBuilder("ed_connector")
      .rule("vip_discount", "order_gt_100", lambda ctx: ctx.total > 100 and ctx.is_vip)
      .rule("bulk_discount", "qty_gte_10", lambda ctx: ctx.item_count >= 10)
      .build()
  )
  ```
* **Consuming `ed-*` Package Placement:** Package-local `RuleTable`s are declared in `core/domain/policies.py` (`INV-RUL-HEX-02`). Use cases or driving adapters call `evaluate_rules(ctx, RULES, observer=observer)` at decision points—`policies.py` never imports or calls `DecisionObserver` directly.

### Enforced Invariants

| ID | Rule |
| :--- | :--- |
| **`INV-RUL-NS-01`** | `namespace` must be a non-empty snake_case identifier. |
| **`INV-RUL-ID-01`** | Rule `id`s must be unique within a `RuleTable`. |
| **`INV-RUL-FN-01`** | Predicates (`when`) must be synchronous, pure callables (no coroutines, no I/O). |
| **`INV-RUL-IMM-01`** | `RuleTable` and `Decision` are immutable after construction. |
| **`INV-RUL-HEX-01`** | Core `ed-rules` never imports `ed-monitor` or any I/O library. |
| **`INV-RUL-HEX-02`** | Package-local rules live in `core/domain/policies.py` and never call observers directly. |
| **`INV-RUL-TOG-01`** | Disabled rules are skipped cleanly without emitting `Decision`s. |
| **`INV-RUL-TOG-02`** | Observer failures never crash `evaluate_rules(...)`. |

## 5. Validation & Touchpoints

* **Downstream Consumer:** `ed-monitor` implements a `DecisionObserver` adapter converting `Decision` -> `MetricRecord(kind="decision", name=decision.policy, value=decision.matched, detail=decision.reason)`.
* **Verification:** `ruff check .`, `mypy src/`, and `pytest` (including `tests/architecture/test_boundaries.py`).
