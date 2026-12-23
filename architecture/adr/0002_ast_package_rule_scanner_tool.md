---
title: "ADR 0002: Deterministic AST Package Rule Scanner Tool (ed-rules)"
tags: ["adr", "ed-rules", "tools", "ast", "scanner", "hitl"]
created_at: "2026-12-23"
last_updated_at: "2026-12-23"
status: "accepted"
---

# ADR 0002: Deterministic AST Package Rule Scanner Tool (`ed-rules`)

* **Status:** Accepted
* **Date:** 2026-12-23
* **Deciders:** `@mnaatjes`
* **Reference:** `architecture/rfcs/0001_package_rule_scanner_deriver_tool.md`

## 1. Context and Problem Statement

Adopting `ed-rules` across `ed-*` packages requires a deterministic, repeatable way to derive candidate `RuleTable` rules and `evaluate_rules(...)` call sites without brittle relative paths, circular dependencies, or runtime side-effects.

## 2. Decision Drivers

1. **Zero Circular Dependencies:** `ed-rules` must never depend on downstream `ed-*` packages (`INV-RUL-HEX-01`).
2. **No Brittle Relative Paths:** Target resolution must work deterministically by pinned Git URL + tag/ref.
3. **HitL Governance:** Defensive null-checks must be filtered from real business policies before committing `RuleTable`s.

## 3. Considered Options

1. **Relative filesystem paths (`../ed-connector`)** — Brittle across workspaces and CI.
2. **Add target packages to `ed-rules` `pyproject.toml`** — Creates circular dependencies and violates `INV-RUL-HEX-01`.
3. **Pinned Git URL + tag/ref shallow-cloned to `.local/vendor/<pkg>/<ref>` (Chosen)** — Deterministic, version-pinned, zero dependency pollution.

## 4. Decision Outcome

1. **Tool Location & CLI:** `tools/scan_package.py` (stdlib `ast` only, excluded from `src/ed_rules/` wheel) with CLI flags (`--target <name>`, `--all`, `--interactive` for HitL approval, progress indicators).
2. **Separate YAML Registry (`tools/targets.yaml`):** Target packages (`name`, `repo` URL, `ref` tag) are declared in `tools/targets.yaml`—not `pyproject.toml`—and shallow-cloned into `.local/vendor/<pkg>/<ref>` (gitignored).
3. **Versioned Scan Output & Rule-to-Line Mapping:** Writes HitL Markdown checklists, `RuleTableBuilder` skeletons, and a 1-to-1 **Rule-to-Line Mapping** (`rule_id` -> `file:line`, `function_name`, `evaluate_rules(...)` insertion line) to `.local/scans/<pkg>/<version>/rules_scan.md` and `mapping.json`.
4. **Runtime Ownership:** Approved `RuleTable`s (`policies.py`) live inside each target `ed-*` package, never inside `ed-rules`.

## 5. Validation & Touchpoints

* `ruff check .`, `mypy tools/`, and unit tests on fixture ASTs.
