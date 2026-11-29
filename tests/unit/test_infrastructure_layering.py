"""Guard: infrastructure must not import application / UI / Streamlit."""

from __future__ import annotations

import re
from pathlib import Path

_APPLICATION_IMPORT = re.compile(r"^\s*(?:from|import)\s+archium\.application\b")
_UI_IMPORT = re.compile(r"^\s*(?:from|import)\s+archium\.ui\b")
_STREAMLIT_IMPORT = re.compile(
    r"^\s*(?:from|import)\s+streamlit(?:\.|\b)|"
    r"^\s*(?:from|import)\s+streamlit\.runtime\b"
)


def _infra_root() -> Path:
    return Path(__file__).resolve().parents[2] / "archium" / "infrastructure"


def _collect_hits(pattern: re.Pattern[str]) -> list[str]:
    root = _infra_root()
    package_root = root.parent.parent
    hits: list[str] = []
    for path in root.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for match in pattern.finditer(text):
            line_no = text.count("\n", 0, match.start()) + 1
            hits.append(
                f"{path.relative_to(package_root)}:{line_no}: {match.group(0).strip()}"
            )
    return hits


def test_infrastructure_does_not_import_application() -> None:
    hits = _collect_hits(_APPLICATION_IMPORT)
    assert hits == [], (
        "infrastructure must not import archium.application "
        "(inject ports from application/workflow composition roots):\n"
        + "\n".join(hits)
    )


def test_infrastructure_does_not_import_ui() -> None:
    hits = _collect_hits(_UI_IMPORT)
    assert hits == [], "infrastructure must not import archium.ui:\n" + "\n".join(hits)


def test_infrastructure_does_not_import_streamlit() -> None:
    hits = _collect_hits(_STREAMLIT_IMPORT)
    assert hits == [], (
        "infrastructure must not import streamlit "
        "(use ContextVar hooks from bootstrap):\n" + "\n".join(hits)
    )
