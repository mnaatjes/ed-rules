"""Deterministic AST package rule scanner and Rule-to-Line mapper for ed-* packages."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = REPO_ROOT / "tools" / "targets.yaml"


@dataclass
class TargetSpec:
    """Target repository entry from tools/targets.yaml."""

    name: str
    repo: str
    ref: str
    package: str


@dataclass
class RuleCandidate:
    """Derived rule candidate with 1-to-1 Rule-to-Line mapping."""

    rule_id: str
    reason: str
    condition: str
    ctx_args: list[str]
    file: str
    line: int
    function_name: str
    layer: str
    insert_evaluate_at_line: int
    approved: bool = True


def load_registry(path: Path) -> list[TargetSpec]:
    """Load target specifications from YAML registry."""
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return [
        TargetSpec(
            name=item["name"],
            repo=item["repo"],
            ref=item["ref"],
            package=item["package"],
        )
        for item in data.get("targets", [])
    ]


def fetch_target(target: TargetSpec, vendor_root: Path) -> Path:
    """Shallow-clone target@ref into .local/vendor/<pkg>/<ref> if not present."""
    dest = vendor_root / target.name / target.ref
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "clone", "--depth", "1", "--branch", target.ref, target.repo, str(dest)],
        check=True,
    )
    return dest


def _detect_layer(rel_path: str) -> str:
    if "core/domain" in rel_path:
        return "core.domain"
    if "core/use_cases" in rel_path:
        return "core.use_cases"
    if "adapters/driving" in rel_path:
        return "adapters.driving"
    return "other"


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:40] or "rule"


def _extract_reason(if_node: ast.If, fn_name: str) -> str:
    for stmt in if_node.body:
        if isinstance(stmt, ast.Raise) and isinstance(stmt.exc, ast.Call):
            if stmt.exc.args and isinstance(stmt.exc.args[0], ast.Constant):
                return _slugify(str(stmt.exc.args[0].value))
            if isinstance(stmt.exc.func, ast.Name):
                return _slugify(stmt.exc.func.id)
        if isinstance(stmt, ast.Return):
            return f"{_slugify(fn_name)}_early_return"
    return f"{_slugify(fn_name)}_branch"


def scan_package_dir(pkg_src_dir: Path) -> list[RuleCandidate]:
    """Scan all Python files under `pkg_src_dir` and extract RuleCandidates."""
    candidates: list[RuleCandidate] = []
    seen_ids: dict[str, int] = {}

    for py_file in sorted(pkg_src_dir.rglob("*.py")):
        rel = py_file.relative_to(pkg_src_dir).as_posix()
        layer = _detect_layer(rel)
        if layer == "other":
            continue
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            fn_args = [a.arg for a in node.args.args if a.arg not in {"self", "cls"}]
            for child in ast.walk(node):
                if not isinstance(child, ast.If):
                    continue
                cond = ast.unparse(child.test)
                base_id = _slugify(f"{node.name}_{cond}")
                count = seen_ids.get(base_id, 0) + 1
                seen_ids[base_id] = count
                rule_id = base_id if count == 1 else f"{base_id}_{count}"
                candidates.append(
                    RuleCandidate(
                        rule_id=rule_id,
                        reason=_extract_reason(child, node.name),
                        condition=cond,
                        ctx_args=fn_args,
                        file=rel,
                        line=child.lineno,
                        function_name=node.name,
                        layer=layer,
                        insert_evaluate_at_line=node.lineno + 1,
                    )
                )
    return candidates


def run_interactive_hitl(candidates: list[RuleCandidate]) -> list[RuleCandidate]:
    """Prompt user to keep, skip, or rename each candidate rule."""
    for idx, cand in enumerate(candidates, start=1):
        print(f"\n[{idx}/{len(candidates)}] {cand.file}:{cand.line} ({cand.function_name})")
        print(f"  condition: {cand.condition}")
        print(f"  rule_id:   {cand.rule_id}  reason: {cand.reason}")
        choice = input("  [k]eep / [s]kip / [r]ename? (default k): ").strip().lower()
        if choice == "s":
            cand.approved = False
        elif choice == "r":
            new_id = input(f"  new rule_id ({cand.rule_id}): ").strip()
            new_reason = input(f"  new reason ({cand.reason}): ").strip()
            if new_id:
                cand.rule_id = new_id
            if new_reason:
                cand.reason = new_reason
    return candidates


def render_markdown(target: TargetSpec, candidates: list[RuleCandidate]) -> str:
    """Render HitL Markdown checklist, Rule-to-Line mapping, and RuleTableBuilder snippet."""
    approved = [c for c in candidates if c.approved]
    lines = [
        f"# Rule Scan Report: `{target.name}` (`{target.ref}`)",
        "",
        "## 1. HitL Candidate Checklist",
        "",
        "| Keep | `rule_id` | `reason` | Condition | Source (`file:line`) |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for c in candidates:
        mark = "x" if c.approved else " "
        lines.append(
            f"| [{mark}] | `{c.rule_id}` | `{c.reason}` | `{c.condition}` | `{c.file}:{c.line}` |"
        )

    lines.extend(
        [
            "",
            "## 2. Rule-to-Line Mapping (`evaluate_rules(...)` Sites)",
            "",
            "| `rule_id` | Layer | Function | Guard Line | Insert `evaluate_rules` Line |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for c in approved:
        lines.append(
            f"| `{c.rule_id}` | `{c.layer}` | `{c.function_name}` | "
            f"`{c.file}:{c.line}` | `{c.file}:{c.insert_evaluate_at_line}` |"
        )

    ns = target.package
    lines.extend(
        [
            "",
            "## 3. Draft `RuleTableBuilder` (`core/domain/policies.py`)",
            "",
            "```python",
            "from ed_rules import RuleTableBuilder",
            "",
            "RULES = (",
            f'    RuleTableBuilder("{ns}")',
        ]
    )
    for c in approved:
        lines.append(f'    .rule("{c.rule_id}", "{c.reason}", lambda ctx: {c.condition})')
    lines.extend(["    .build()", ")", "```", ""])
    return "\n".join(lines)


def write_scan_outputs(
    target: TargetSpec,
    candidates: list[RuleCandidate],
    out_dir: Path,
) -> tuple[Path, Path]:
    """Write rules_scan.md and mapping.json to `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / "rules_scan.md"
    json_path = out_dir / "mapping.json"
    md_path.write_text(render_markdown(target, candidates), encoding="utf-8")
    payload: dict[str, Any] = {
        "target": target.name,
        "ref": target.ref,
        "package": target.package,
        "mappings": [asdict(c) for c in candidates],
    }
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return md_path, json_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic AST rule scanner for ed-* packages")
    parser.add_argument("--target", help="Target name from tools/targets.yaml")
    parser.add_argument("--all", action="store_true", help="Scan all targets in registry")
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--interactive", action="store_true", help="Run HitL approval prompts")
    parser.add_argument("--no-fetch", action="store_true", help="Skip git clone if already fetched")
    args = parser.parse_args(argv)

    targets = load_registry(args.registry)
    if args.target:
        targets = [t for t in targets if t.name == args.target]
    elif not args.all:
        parser.error("Specify --target <name> or --all")

    if not targets:
        print("No matching targets found.", file=sys.stderr)
        return 1

    vendor_root = REPO_ROOT / ".local" / "vendor"
    scans_root = REPO_ROOT / ".local" / "scans"

    for t in targets:
        print(f"[1/3] Fetching {t.name}@{t.ref}...")
        repo_dir = vendor_root / t.name / t.ref if args.no_fetch else fetch_target(t, vendor_root)
        src_dir = repo_dir / "src" / t.package
        print(f"[2/3] Scanning {src_dir}...")
        candidates = scan_package_dir(src_dir)
        if args.interactive and candidates:
            candidates = run_interactive_hitl(candidates)
        out_dir = scans_root / t.name / t.ref
        md_path, json_path = write_scan_outputs(t, candidates, out_dir)
        print(f"[3/3] Wrote {md_path} and {json_path} ({len(candidates)} candidate(s))")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
