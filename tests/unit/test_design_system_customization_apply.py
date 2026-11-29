"""Custom design system apply/import no longer returns silent placeholders."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from archium.application.design_quality_assessment import ColorHarmonyEvaluator
from archium.application.design_system_customization import (
    CustomColorScheme,
    CustomDesignSystem,
    DesignSystemCustomizationService,
)
from archium.application.design_system_integration import DesignSystemIntegrationService
from archium.domain.design_system import ColorShade, create_default_design_system
from archium.infrastructure.database.base import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    import archium.infrastructure.database.models  # noqa: F401

    Base.metadata.create_all(engine)
    session = Session(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_apply_to_design_system_overrides_primary_color() -> None:
    custom = CustomDesignSystem(
        name="Site Brand",
        colors=CustomColorScheme(primary="#112233"),
    )
    applied = custom.apply_to_design_system(create_default_design_system())
    assert applied.name == "Site Brand"
    assert applied.color_palette.primary[ColorShade._500].hex_value == "#112233"


def test_get_design_system_for_project_uses_custom_apply(db_session: Session) -> None:
    project_id = uuid4()
    service = DesignSystemCustomizationService(db_session)
    custom = CustomDesignSystem(
        name="Project Brand",
        colors=CustomColorScheme(accent="#ABCDEF"),
    )
    service.create_custom_system(project_id, "Project Brand", custom)
    resolved = service.get_design_system_for_project(project_id)
    assert resolved.name == "Project Brand"
    assert resolved.color_palette.accent[ColorShade._500].hex_value == "#ABCDEF"


def test_import_custom_design_system_from_json(tmp_path: Path, db_session: Session) -> None:
    path = tmp_path / "ds.json"
    path.write_text(
        '{"name":"Imported","colors":{"primary":"#010203"},'
        '"typography":{},"spacing":{},"layout":{}}',
        encoding="utf-8",
    )
    service = DesignSystemIntegrationService(db_session)
    imported = service.import_custom_design_system(uuid4(), path)
    assert imported.name == "Imported"
    assert imported.color_palette.primary[ColorShade._500].hex_value == "#010203"


def test_contrast_check_prefers_high_contrast_pairs() -> None:
    evaluator = ColorHarmonyEvaluator()
    high = evaluator._check_contrast(["#000000", "#FFFFFF"])
    low = evaluator._check_contrast(["#777777", "#888888"])
    assert high > low
    assert high >= 70.0
