"""Guard: keep database god-files from regrowing after aggregate splits."""

from __future__ import annotations

from pathlib import Path

_DB = Path(__file__).resolve().parents[2] / "archium" / "infrastructure" / "database"

# Soft ceilings — ratchet down as more aggregates are extracted.
_MAX_LINES = {
    "repositories.py": 1500,
    "mappers.py": 1300,
    "models.py": 250,
}

# Extracted aggregates must stay present (prevent accidental merge-back).
_REQUIRED_SPLIT_MODULES = (
    "access_models.py",
    "access_repositories.py",
    "access_mappers.py",
    "asset_models.py",
    "delivery_models.py",
    "document_models.py",
    "job_models.py",
    "job_repositories.py",
    "job_mappers.py",
    "knowledge_models.py",
    "knowledge_repositories.py",
    "knowledge_mappers.py",
    "mission_models.py",
    "mission_repositories.py",
    "mission_mappers.py",
    "ops_models.py",
    "presentation_models.py",
    "presentation_repositories.py",
    "presentation_mappers.py",
    "project_style_models.py",
    "review_models.py",
    "visual_models.py",
    "visual_repositories.py",
    "visual_mappers.py",
    "workflow_models.py",
)


def test_database_god_files_under_line_ceiling() -> None:
    for name, ceiling in _MAX_LINES.items():
        path = _DB / name
        lines = len(path.read_text(encoding="utf-8").splitlines())
        assert lines <= ceiling, f"{name} has {lines} lines (ceiling {ceiling})"


def test_database_aggregate_split_modules_exist() -> None:
    missing = [name for name in _REQUIRED_SPLIT_MODULES if not (_DB / name).is_file()]
    assert missing == [], f"missing aggregate DB modules: {missing}"


def test_split_repos_exported_from_compat_path() -> None:
    from archium.infrastructure.database.access_repositories import (
        ProjectInviteRepository as AccessInvite,
    )
    from archium.infrastructure.database.access_repositories import (
        ProjectMemberRepository as AccessMember,
    )
    from archium.infrastructure.database.job_repositories import (
        ArtifactJobRepository as JobArtifact,
    )
    from archium.infrastructure.database.job_repositories import (
        BackgroundJobRepository as JobBackground,
    )
    from archium.infrastructure.database.knowledge_repositories import (
        FactRepository as KnowledgeFact,
    )
    from archium.infrastructure.database.knowledge_repositories import (
        ProjectKnowledgeRepository as KnowledgeItems,
    )
    from archium.infrastructure.database.presentation_repositories import (
        PresentationRepository as PresentationRepo,
    )
    from archium.infrastructure.database.repositories import (
        ArtifactJobRepository,
        BackgroundJobRepository,
        FactRepository,
        PresentationRepository,
        ProjectInviteRepository,
        ProjectKnowledgeRepository,
        ProjectMemberRepository,
    )

    assert ProjectMemberRepository is AccessMember
    assert ProjectInviteRepository is AccessInvite
    assert BackgroundJobRepository is JobBackground
    assert ArtifactJobRepository is JobArtifact
    assert FactRepository is KnowledgeFact
    assert ProjectKnowledgeRepository is KnowledgeItems
    assert PresentationRepository is PresentationRepo


def test_split_orm_models_exported_from_compat_path() -> None:
    from archium.infrastructure.database import (
        asset_models,
        delivery_models,
        document_models,
        ops_models,
        presentation_models,
        project_style_models,
        review_models,
        visual_models,
        workflow_models,
    )
    from archium.infrastructure.database.models import (
        AssetORM,
        DeliveryRecordORM,
        DesignSystemORM,
        EntityRevisionORM,
        OrganizationORM,
        PresentationManuscriptORM,
        PresentationORM,
        ProjectORM,
        SourceDocumentORM,
        UserPreferenceORM,
        WorkflowRunORM,
    )
    from sqlalchemy.orm import configure_mappers

    assert OrganizationORM.__tablename__ == "organizations"
    assert ProjectORM.__tablename__ == "projects"
    assert PresentationORM is presentation_models.PresentationORM
    assert PresentationManuscriptORM is presentation_models.PresentationManuscriptORM
    assert DesignSystemORM is visual_models.DesignSystemORM
    assert SourceDocumentORM is document_models.SourceDocumentORM
    assert AssetORM is asset_models.AssetORM
    assert EntityRevisionORM is review_models.EntityRevisionORM
    assert WorkflowRunORM is workflow_models.WorkflowRunORM
    assert DeliveryRecordORM is delivery_models.DeliveryRecordORM
    assert UserPreferenceORM is ops_models.UserPreferenceORM
    assert (
        project_style_models.CulturalNarrativePlanORM.__tablename__
        == "cultural_narrative_plans"
    )
    configure_mappers()
    from archium.infrastructure.database.base import Base

    assert len(Base.metadata.tables) >= 50
