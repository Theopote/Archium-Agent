"""Hygiene: infrastructure must not silently swallow broad exceptions."""

from __future__ import annotations

import ast
from pathlib import Path


def _broad_silent_hits(root: Path) -> list[str]:
    package_root = root.parent.parent
    hits: list[str] = []
    for path in root.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.ExceptHandler):
                continue
            is_broad = node.type is None or (
                isinstance(node.type, ast.Name) and node.type.id == "Exception"
            )
            if not is_broad:
                continue
            meaningful = False
            silent_kind: str | None = None
            for stmt in node.body:
                if isinstance(stmt, ast.Pass):
                    silent_kind = silent_kind or "pass"
                elif isinstance(stmt, ast.Continue):
                    silent_kind = silent_kind or "continue"
                elif isinstance(stmt, ast.Expr) and isinstance(
                    getattr(stmt, "value", None), ast.Constant
                ):
                    continue
                else:
                    meaningful = True
            if silent_kind and not meaningful:
                rel = path.relative_to(package_root).as_posix()
                hits.append(f"{rel}:{node.lineno}:{silent_kind}")
    return hits


def test_infrastructure_has_no_broad_silent_exception_pass() -> None:
    """except Exception: pass/continue must log via log_best_effort (or similar)."""
    root = Path(__file__).resolve().parents[2] / "archium" / "infrastructure"
    hits = _broad_silent_hits(root)
    assert hits == [], (
        "broad silent except in infrastructure (use log_best_effort):\n"
        + "\n".join(hits)
    )
