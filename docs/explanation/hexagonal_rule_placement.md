---
title: "Explanation: Hexagonal Rule Placement in ed-* Packages"
tags: ["explanation", "ed-rules", "hexagonal"]
created_at: "2026-12-23"
last_updated_at: "2026-12-23"
---

# Explanation: Hexagonal Rule Placement in `ed-*` Packages

1. **Declare `RuleTable`s in `core/domain/policies.py` (`INV-RUL-HEX-02`):**
   `policies.py` holds pure data and synchronous predicates. It never imports `DecisionObserver` or `ed-monitor`.
2. **Invoke `evaluate_rules(...)` at Decision Boundaries:**
   Use cases (`core/use_cases/`) or driving adapters (`adapters/driving/`) call `evaluate_rules(ctx, RULES, observer=observer)` when a business decision is needed.
3. **Why this separation matters:**
   Leaf `ed-*` packages can unit-test `policies.py` and `evaluate_rules(...)` with zero monitoring setup, while `ed-app` injects `ed-monitor`'s `DecisionObserverAdapter` at startup.
