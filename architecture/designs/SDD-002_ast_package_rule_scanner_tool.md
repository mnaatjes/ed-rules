---
title: "SDD-002: Deterministic AST Package Rule Scanner Tool (ed-rules)"
status: "draft"
authors: ["@mnaatjes"]
reviewers: ["Systems Engineering Team"]
created_at: "2026-12-23"
last_updated_at: "2026-12-23"
related_adrs: ["architecture/adr/0002_ast_package_rule_scanner_tool.md"]
related_rfcs: ["architecture/rfcs/0001_package_rule_scanner_deriver_tool.md"]
---

# SDD-002: Deterministic AST Package Rule Scanner Tool (`ed-rules`)

## 1. Executive Summary & Justification

This SDD specifies `tools/scan_package.py` and `tools/targets.yaml` in `ed-rules`: a dev-only, stdlib-`ast` static analyzer that clones pinned target `ed-*` repositories into `.local/vendor/`, extracts candidate `RuleTable` rules and `evaluate_rules(...)` call sites, and outputs versioned HitL Markdown checklists plus machine-readable `mapping.json` files under `.local/scans/`.

* **Why not relative paths or `pyproject.toml` dependencies?** Relative paths break across workspaces/CI, and adding downstream `ed-*` packages to `ed-rules` `pyproject.toml` creates circular dependencies and violates `INV-RUL-HEX-01`.

## 2. Structural & Dynamic Models

### 2.1 Structural Model

```mermaid
flowchart LR
    REG["tools/targets.yaml (Pinned name, repo, ref)"] --> CLI["tools/scan_package.py (CLI + Progress + HitL)"]
    CLI -->|"git clone --depth 1 --branch ref"| VENDOR[".local/vendor/<pkg>/<ref>/"]
    VENDOR -->|"ast.parse (core/domain, core/use_cases, adapters/driving)"| AST["AST Rule & Call-Site Extractor"]
    AST --> OUT_MD[".local/scans/<pkg>/<ref>/rules_scan.md"]
    AST --> OUT_JSON[".local/scans/<pkg>/<ref>/mapping.json"]
```

### 2.2 Dynamic Flow (Clone, Scan, Rule-to-Line Mapping & HitL)

```mermaid
sequenceDiagram
    participant Dev as Developer / CI
    participant CLI as tools/scan_package.py
    participant Git as git (shallow clone)
    participant AST as ast.parse Scanner
    participant Out as .local/scans/<pkg>/<ref>/

    Dev->>CLI: --target ed-connector [--interactive]
    CLI->>Git: Clone repo@ref to .local/vendor/ed-connector/<ref>
    CLI->>AST: Walk src/<pkg>/**/*.py
    AST-->>CLI: Candidate rules + exact lineno + function_name
    opt --interactive
        CLI->>Dev: Prompt [k]eep / [s]kip / [r]ename per candidate
    end
    CLI->>Out: Write rules_scan.md + mapping.json
```

## 3. Detailed Component Specifications

1. **Registry (`tools/targets.yaml`):**
   * Declares list of targets: `name`, `repo` (HTTPS Git URL), `ref` (tag/branch/commit), and `package` (Python package dir under `src/`).
2. **CLI (`tools/scan_package.py`):**
   * Flags: `--target <name>`, `--all`, `--registry <path>` (default `tools/targets.yaml`), `--interactive` (HitL prompt to keep/skip/rename candidate rules), `--no-fetch` (scan already-cloned `.local/vendor/`).
   * Prints step progress (`[1/3] Fetching ...`, `[2/3] Scanning N files ...`, `[3/3] Wrote ...`).
3. **Rule-to-Line Mapping (`mapping.json` & `rules_scan.md`):**
   * Each candidate maps 1-to-1: `{"rule_id", "reason", "condition", "ctx_args", "file", "line", "function_name", "layer", "insert_evaluate_at_line", "approved"}`.
   * `rules_scan.md` includes a HitL checklist table, the `Rule-to-Line Mapping` table, and a ready-to-paste `RuleTableBuilder` Python block.

## 4. Phased Implementation & Verification Sequencing

1. **Milestone 1:** Create `tools/targets.yaml` and `tools/scan_package.py` (stdlib-only AST scanner + `Rule-to-Line` extractor + `mapping.json` / `rules_scan.md` writer + `--interactive` HitL).
2. **Milestone 2:** Add unit tests (`tests/unit/test_scan_package.py`) using synthetic fixture files (verifying `ast.If` extraction, `lineno` accuracy, `mapping.json` schema, and HitL filtering).
3. **Milestone 3:** Run `ruff check .`, `mypy src/ tests/unit/ tools/`, and `pytest`.
