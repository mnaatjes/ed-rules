---
title: "RFC 0001: Deterministic AST Package Rule Scanner & Deriver Tool"
tags: ["rfc", "ed-rules", "tools", "ast", "scanner", "hitl"]
created_at: "2026-12-23"
last_updated_at: "2026-12-23"
status: "draft"
---

# RFC 0001: Deterministic AST Package Rule Scanner & Deriver Tool

## 1. Context & Problem Statement

Adopting `ed-rules` across existing `ed-*` packages (`ed-connector`, `ed-state-client`, `ed-transport`) requires a systematic, repeatable way to:

1. Derive candidate `RuleTable` rules (conditions, `reason` strings, and lambda arguments) from existing conditional logic.
2. Identify exact `evaluate_rules(...)` invocation points (`core/use_cases/` and `adapters/driving/`).

Manual inspection is slow and inconsistent; runtime execution is unnecessary and has side-effects.

## 2. Placement & Output Boundary

* **Tool Location:** `tools/scan_package.py` in `ed-rules` (dev-only tool, **excluded** from `src/ed_rules/` runtime wheel).
* **Generated Output:** Written to `stdout` or `.local/rules_scan_<pkg>.md` (gitignored) in the target repository—never auto-committed to `src/`.
* **Dependencies:** Python stdlib `ast` only (`INV-RUL-HEX-01` compliant).

## 3. Scanner Mechanics

`tools/scan_package.py <target-repo-path>` parses `src/<pkg>/**/*.py` via `ast.parse` (zero imports/execution):

| Target | AST Signal | Derived Output |
| :--- | :--- | :--- |
| **Candidate `RuleTable` rules** | `ast.If` guards in `core/domain/` and `core/use_cases/` (especially guards that raise `DomainError`, return early, or branch on DTO fields). | `(rule_id, reason, when_lambda, ctx_args)` + `RuleTableBuilder` skeleton. |
| **`evaluate_rules(...)` call sites** | Public functions/methods in `core/use_cases/` and `adapters/driving/` containing decision branches. | `(file, function_name, line, layer)` checklist. |

## 4. Human-in-the-Loop (HitL) Workflow

An AST scanner cannot distinguish a **business policy** (`if order.total > 100 and user.is_vip`) from a **defensive null-check** (`if payload is None: raise ValueError`). Therefore:

1. Run `uv run python tools/scan_package.py /path/to/<ed-pkg> --out /path/to/<ed-pkg>/.local/rules_scan.md`.
2. Developer reviews the generated **Markdown checklist** (`[ ] keep`, `file:line`, `condition`, `suggested_id`, `suggested_reason`), keeps/renames real business policies, and discards defensive guards.
3. Developer copies the approved `RuleTableBuilder` block into `<ed-pkg>/core/domain/policies.py` and wires `evaluate_rules(...)` at the listed call sites.
