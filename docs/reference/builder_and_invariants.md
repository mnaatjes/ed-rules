---
title: "Reference: RuleTableBuilder and Invariants"
tags: ["reference", "ed-rules", "invariants"]
created_at: "2026-12-23"
last_updated_at: "2026-12-23"
---

# Reference: `RuleTableBuilder` and Invariants

## 1. Valid vs. Invalid Fields

| Field | Valid | Invalid (Raises `RuleValidationError`) |
| :--- | :--- | :--- |
| **`namespace`** | Non-empty `snake_case` (`^[a-z][a-z0-9_]*$`) | Empty, spaces, hyphens, uppercase (`"My-Pkg"`) |
| **`rule_id`** | Non-empty unique string within `RuleTable` | Empty/whitespace, duplicate `id` |
| **`reason`** | Non-empty string | Empty/whitespace |
| **`when`** | Synchronous `Callable[[Any], bool]` | Non-callable, `async def` coroutine |

## 2. Invariants (`INV-RUL-*`)

| ID | Rule |
| :--- | :--- |
| **`INV-RUL-NS-01`** | `namespace` must match `^[a-z][a-z0-9_]*$`. |
| **`INV-RUL-ID-01`** | Rule `id`s must be unique within a `RuleTable`. |
| **`INV-RUL-FN-01`** | `when` must be synchronous and pure. |
| **`INV-RUL-IMM-01`** | `RuleTable` and `Decision` are immutable. |
| **`INV-RUL-HEX-01`** | Core `ed-rules` imports stdlib only. |
| **`INV-RUL-HEX-02`** | Package-local rules live in `core/domain/policies.py`. |
| **`INV-RUL-TOG-01`** | Disabled rules are skipped cleanly. |
| **`INV-RUL-TOG-02`** | Observer failures never crash `evaluate_rules(...)`. |
