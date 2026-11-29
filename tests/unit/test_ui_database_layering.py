"""Guard: UI must not import infrastructure database repositories/session."""

from __future__ import annotations

import re
from pathlib import Path

# Direct DB repository / session imports belong behind Application API / bootstrap.
_FORBIDDEN_DB = re.compile(
    r"^\s*(?:from|import)\s+archium\.infrastructure\.database\."
    r"(?:repositories|visual_repositories|session|models|mappers)\b"
)


def test_ui_does_not_import_infrastructure_database() -> None:
    root = Path(__file__).resolve().parents[2] / "archium" / "ui"
    package_root = root.parent.parent
    hits: list[str] = []
    for path in root.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for match in _FORBIDDEN_DB.finditer(text):
            line_no = text.count("\n", 0, match.start()) + 1
            hits.append(
                f"{path.relative_to(package_root)}:{line_no}: {match.group(0).strip()}"
            )
    assert hits == [], (
        "UI must use Application API / archium.bootstrap for DB access:\n"
        + "\n".join(hits)
    )
