---
title: "SDD-001: Declarative Rule Engine Implementation (ed-rules)"
status: "draft"
authors: ["@mnaatjes"]
reviewers: ["Systems Engineering Team"]
created_at: "2026-12-23"
last_updated_at: "2026-12-23"
related_adrs: ["architecture/adr/0001_declarative_rule_engine_architecture.md"]
related_rfcs: []
---

# SDD-001: Declarative Rule Engine Implementation (`ed-rules`)

## 1. Executive Summary & Justification

This SDD specifies the complete implementation of `ed-rules` as a pure-CPU, zero-I/O, stdlib-only hexagonal rule engine (`Decision`, `Rule`, `RuleTable`, `RuleTableBuilder`, `DecisionObserverPort`, and `evaluate_rules`).

* **Why not inline `if/else`?** Inline conditionals scatter policy logic and hide why a branch fired. `ed-rules` isolates pure business predicates in `core/domain/policies.py` and optionally emits `Decision` outcomes to `ed-monitor`'s `DecisionObserverAdapter`.

## 2. Structural & Dynamic Models

### 2.1 Structural Model (Hexagonal Layout)

```mermaid
flowchart TB
    subgraph Driving["adapters/driving/"]
        FAC["facade.py (evaluate_rules, RuleTableBuilder exports)"]
    end

    subgraph Core["core/"]
        DOM["domain/models.py (Decision, Rule, RuleTable, RuleTableBuilder + INV-RUL-*)"]
        EXC["domain/exceptions.py (DomainError, RuleValidationError)"]
        PORT["ports/driven/observer_port.py (DecisionObserverPort)"]
        SVC["use_cases/evaluate_rules.py (evaluate_rules)"]
        SVC --> DOM
        SVC --> PORT
        DOM --> EXC
    end

    FAC --> SVC
    FAC --> DOM
```

### 2.2 Dynamic Flow (`evaluate_rules` & Fault-Isolated Observation)

```mermaid
sequenceDiagram
    participant App as Consuming ed-* Use Case / Adapter
    participant Eval as evaluate_rules(ctx, table, observer)
    participant Rule as Rule (in RuleTable)
    participant Obs as DecisionObserverPort (e.g. ed-monitor)

    App->>Eval: evaluate_rules(ctx, RULES, observer=obs)
    loop Each Rule in table.rules
        alt not rule.enabled
            Eval->>Eval: Skip (INV-RUL-TOG-01)
        else rule.enabled
            Eval->>Rule: bool(rule.when(ctx))
            Rule-->>Eval: matched
            Eval->>Eval: Decision(policy=f"{table.namespace}.{rule.id}", matched, reason)
            opt observer is not None
                Eval->>Obs: on_decision(decision) (try/except, INV-RUL-TOG-02)
            end
        end
    end
    Eval-->>App: list[Decision]
```

## 3. Detailed Component Specifications

### 3.1 Domain Models & Invariants (`src/ed_rules/core/domain/`)

* **`RuleValidationError(DomainError, ValueError)`** in `exceptions.py`.
* **`Decision` (`@dataclass(frozen=True, slots=True)`):** `policy: str`, `matched: bool`, `reason: str` (`INV-RUL-IMM-01`).
* **`Rule` (`@dataclass(frozen=True, slots=True)`):** `id: str`, `reason: str`, `when: Callable[[Any], bool]`, `enabled: bool = True`.
  * Enforces `INV-RUL-ID-01` (non-empty `id`), `INV-RUL-FN-01` (`callable(when)` and `not inspect.iscoroutinefunction(when)` and `not inspect.isasyncgenfunction(when)`).
* **`RuleTable` (`@dataclass(frozen=True, slots=True)`):** `namespace: str`, `rules: tuple[Rule, ...]`.
  * Enforces `INV-RUL-NS-01` (`^[a-z][a-z0-9_]*$`), `INV-RUL-ID-01` (unique rule `id`s within `rules`).
* **`RuleTableBuilder`:** Fluent `.rule(id, reason, when, *, enabled=True)` and `.build() -> RuleTable`.

### 3.2 Port & Use Case (`core/ports/driven/observer_port.py`, `core/use_cases/evaluate_rules.py`)

* **`DecisionObserverPort(DrivenPort, Protocol)`** (`DecisionObserver` alias in `__init__.py`): `on_decision(decision: Decision) -> None`.
* **`evaluate_rules(ctx: Any, table: RuleTable, *, observer: DecisionObserverPort | None = None) -> list[Decision]`:**
  * Skips disabled rules (`INV-RUL-TOG-01`).
  * Wraps `observer.on_decision(decision)` in `try/except Exception: pass` (`INV-RUL-TOG-02`).

### 3.3 Consuming `ed-*` Package Placement (`INV-RUL-HEX-02`)

* Declare `RuleTable`s in `<package>/core/domain/policies.py` (pure data + predicates only).
* Call `evaluate_rules(ctx, RULES, observer=observer)` in `<package>/core/use_cases/` or `<package>/adapters/driving/`.

### 3.4 Diataxis Documentation (`docs/`)

* `docs/tutorials/quickstart.md` — Writing your first `RuleTable` and wiring `ed-monitor`'s `DecisionObserverAdapter`.
* `docs/how-to/build_rule_tables.md` — Using `RuleTableBuilder`, toggling rules (`enabled=False`), and handling `RuleValidationError`.
* `docs/reference/builder_and_invariants.md` — Valid/invalid fields for `RuleTableBuilder`, `RuleTable`, `Decision`, and `INV-RUL-*`.
* `docs/explanation/hexagonal_rule_placement.md` — Why `RuleTable`s belong in `core/domain/policies.py` and `evaluate_rules(...)` at decision points.

## 4. Phased Implementation & Testing Sequencing

1. **Milestone 1 (Domain & Port):** Implement `exceptions.py`, `models.py` (`Decision`, `Rule`, `RuleTable`, `RuleTableBuilder`), `observer_port.py` (`DecisionObserverPort`), and `tests/doubles/fake_decision_observer.py`.
2. **Milestone 2 (Evaluator, Facade & Tests):** Implement `evaluate_rules`, `facade.py`, `__init__.py`, AST stdlib-only test (`INV-RUL-HEX-01`), and unit tests for all `INV-RUL-*` invariants.
3. **Milestone 3 (CI Split & Diataxis Docs):** Split `.github/workflows/ci.yml` into `Hexagonal Architecture Gates` and `ed-rules Behavior & Logic Gates`, author all 4 Diataxis docs, and verify with `lint-imports`, `ruff`, `mypy`, and `pytest`.
