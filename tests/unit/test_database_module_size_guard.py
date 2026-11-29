"""Guard: keep database god-files from regrowing after aggregate splits."""

from __future__ import annotations

from pathlib import Path

_DB = Path(__file__).resolve().parents[2] / "archium" / "infrastructure" / "database"

# Soft ceilings — ratchet down as more aggregates are extracted.
_MAX_LINES = {
    "repositories.py": 1500,
    "mappers.py": 1300,
    "models.py": 700,
}

# Extracted aggregates must stay present (prevent accidental merge-back).
_REQUIRED_SPLIT_MODULES = (
    "access_models.py",
    "access_repositories.py",
    "access_mappers.py",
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
    "presentation_models.py",
    "presentation_repositories.py",
    "presentation_mappers.py",
    "visual_models.py",
    "visual_repositories.py",
    "visual_mappers.py",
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
        ProjectMemberRepository as AccessMember,
    )
    from archium.infrastructure.database.job_repositories import (
        ArtifactJobRepository as JobArtifact,
        BackgroundJobRepository as JobBackground,
    )
    from archium.infrastructure.database.knowledge_repositories import (
        FactRepository as KnowledgeFact,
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
    from sqlalchemy.orm import configure_mappers

    from archium.infrastructure.database import (
        access_models,
        document_models,
        job_models,
        knowledge_models,
        mission_models,
        presentation_models,
        visual_models,
    )
    from archium.infrastructure.database.models import (
        ArtifactJobORM,
        BackgroundJobORM,
        DesignSystemORM,
        DocumentChunkORM,
        PresentationORM,
        ProjectFactORM,
        ProjectMemberORM,
        ProjectMissionORM,
        SourceDocumentORM,
        VisualConceptBriefORM,
        VisualIntentORM,
    )

    assert PresentationORM is presentation_models.PresentationORM
    assert ProjectMissionORM is mission_models.ProjectMissionORM
    assert ProjectFactORM is knowledge_models.ProjectFactORM
    assert ProjectMemberORM is access_models.ProjectMemberORM
    assert ArtifactJobORM is job_models.ArtifactJobORM
    assert BackgroundJobORM is job_models.BackgroundJobORM
    assert DesignSystemORM is visual_models.DesignSystemORM
    assert VisualIntentORM is visual_models.VisualIntentORM
    assert VisualConceptBriefORM is visual_models.VisualConceptBriefORM
    assert SourceDocumentORM is document_models.SourceDocumentORM
    assert DocumentChunkORM is document_models.DocumentChunkORM
    configure_mappers()
    assert DesignSystemORM.__tablename__ == "design_systems"
    assert SourceDocumentORM.__tablename__ == "source_documents"
