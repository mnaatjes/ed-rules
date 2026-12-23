"""AST test enforcing INV-RUL-HEX-01 (stdlib-only, zero ed-monitor or I/O imports)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "ed_rules"
ALLOWED_STDLIB = sys.stdlib_module_names | {"ed_rules", "__future__"}


def _top_level_imports(py_file: Path) -> set[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module is not None:
            imports.add(node.module.split(".")[0])
    return imports


def test_ed_rules_is_stdlib_only() -> None:
    violations: list[str] = []
    for py_file in sorted(SRC_ROOT.rglob("*.py")):
        disallowed = sorted(_top_level_imports(py_file) - ALLOWED_STDLIB)
        if disallowed:
            violations.append(f"{py_file.relative_to(SRC_ROOT)}: {disallowed}")

    assert not violations, f"INV-RUL-HEX-01 violated: {violations}"
