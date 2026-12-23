"""Unit tests for tools/scan_package.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[2] / "tools"
sys.path.insert(0, str(TOOLS_DIR))

from scan_package import (  # type: ignore[import-not-found]  # noqa: E402
    TargetSpec,
    scan_package_dir,
    write_scan_outputs,
)


def test_scan_package_dir_and_outputs(tmp_path: Path) -> None:
    pkg_src = tmp_path / "src" / "ed_demo"
    uc_dir = pkg_src / "core" / "use_cases"
    uc_dir.mkdir(parents=True)
    (uc_dir / "process.py").write_text(
        "def process_order(order):\n"
        "    if order.total > 100:\n"
        "        return 'vip'\n"
        "    return 'std'\n",
        encoding="utf-8",
    )

    candidates = scan_package_dir(pkg_src)
    assert len(candidates) == 1
    c = candidates[0]
    assert c.function_name == "process_order"
    assert c.line == 2
    assert c.insert_evaluate_at_line == 2
    assert c.layer == "core.use_cases"
    assert c.condition == "order.total > 100"

    target = TargetSpec(
        name="ed-demo", repo="https://example.com/ed-demo.git", ref="v0.1.0", package="ed_demo"
    )
    md_path, json_path = write_scan_outputs(target, candidates, tmp_path / "out")

    md_text = md_path.read_text(encoding="utf-8")
    assert 'RuleTableBuilder("ed_demo")' in md_text
    assert "core/use_cases/process.py:2" in md_text

    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data["target"] == "ed-demo"
    assert data["mappings"][0]["line"] == 2
