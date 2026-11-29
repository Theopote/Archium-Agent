"""SQLAlchemy ORM models — core tenant/project + compat re-exports.

Aggregate ORM classes live in dedicated ``*_models`` modules; this module keeps
Organization/Project and re-exports everything so ``import models`` still
registers the full metadata (Alembic / session bootstrap).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from archium.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from archium.infrastructure.database.asset_models import AssetORM
    from archium.infrastructure.database.document_models import SourceDocumentORM
    from archium.infrastructure.database.knowledge_models import (
        ProjectFactORM,
        ProjectKnowledgeItemORM,
    )
    from archium.infrastructure.database.mission_models import ProjectMissionORM
    from archium.infrastructure.database.presentation_models import PresentationORM
    from archium.infrastructure.database.project_style_models import (
        CulturalNarrativePlanORM,
        ReferenceStyleProfileORM,
        RenovationIssueMapORM,
    )


class OrganizationORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Thin tenant / firm root (DOM-032)."""

    __tablename__ = "organizations"
    __table_args__ = (
        Index("ix_organizations_slug", "slug", unique=True),
    )

    name: Mapped[str] = mapped_column(String(300), nullable=False)
    slug: Mapped[str | None] = mapped_column(String(80), nullable=True)
    display_name: Mapped[str] = mapped_column(String(300), nullable=False, default="")

    projects: Mapped[list[ProjectORM]] = relationship(back_populates="organization")


class ProjectORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(500), nullable=False)
    code: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    project_type: Mapped[str] = mapped_column(String(50), nullable=False, default="other")
    stage: Mapped[str] = mapped_column(String(50), nullable=False, default="concept")
    location: Mapped[str | None] = mapped_column(String(500))
    client: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active")
    origin_mode: Mapped[str] = mapped_column(
        String(50), nullable=False, default="existing_project"
    )
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    knowledge_state_json: Mapped[dict[str, object] | None] = mapped_column(
        "knowledge_state", JSON, nullable=True
    )
    knowledge_state_history_json: Mapped[dict[str, object] | None] = mapped_column(
        "knowledge_state_history", JSON, nullable=True
    )
    intent_evolution_json: Mapped[dict[str, object] | None] = mapped_column(
        "intent_evolution", JSON, nullable=True
    )
    current_cultural_narrative_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    current_renovation_issue_map_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    current_reference_style_profile_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))

    organization: Mapped[OrganizationORM | None] = relationship(back_populates="projects")
    documents: Mapped[list[SourceDocumentORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    presentations: Mapped[list[PresentationORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    facts: Mapped[list[ProjectFactORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    knowledge_items: Mapped[list[ProjectKnowledgeItemORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    assets: Mapped[list[AssetORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    missions: Mapped[list[ProjectMissionORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    cultural_narratives: Mapped[list[CulturalNarrativePlanORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    renovation_issue_maps: Mapped[list[RenovationIssueMapORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    reference_style_profiles: Mapped[list[ReferenceStyleProfileORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )


# Aggregate splits (compat re-exports - prefer importing from dedicated modules)
from archium.infrastructure.database.access_models import (  # noqa: E402, F401
    ProjectInviteORM,
    ProjectMemberORM,
)
from archium.infrastructure.database.asset_models import (  # noqa: E402, F401
    AssetORM,
    CitationORM,
    VisualQAReportORM,
)
from archium.infrastructure.database.delivery_models import (  # noqa: E402, F401
    DeliveryRecordORM,
)
from archium.infrastructure.database.document_models import (  # noqa: E402, F401
    DocumentChunkORM,
    SourceDocumentORM,
)
from archium.infrastructure.database.job_models import (  # noqa: E402, F401
    ArtifactJobORM,
    BackgroundJobORM,
)
from archium.infrastructure.database.knowledge_models import (  # noqa: E402, F401
    ArchitectureCaseORM,
    KnowledgeGraphEdgeORM,
    ProjectFactORM,
    ProjectKnowledgeItemORM,
)
from archium.infrastructure.database.mission_models import (  # noqa: E402, F401
    ClarifyingQuestionORM,
    DeliverablePlanORM,
    DesignQuestionORM,
    KnowledgeGapORM,
    ProjectAssumptionORM,
    ProjectMissionORM,
    WorkstreamORM,
)
from archium.infrastructure.database.ops_models import (  # noqa: E402, F401
    LLMTraceORM,
    ProjectEventORM,
    UserPreferenceORM,
)
from archium.infrastructure.database.presentation_models import (  # noqa: E402, F401
    ChapterORM,
    OutlineApprovalRecordORM,
    OutlinePlanORM,
    PresentationBriefORM,
    PresentationManuscriptORM,
    PresentationORM,
    SlideORM,
    StorylineORM,
)
from archium.infrastructure.database.project_style_models import (  # noqa: E402, F401
    CulturalNarrativePlanORM,
    ReferenceStyleProfileORM,
    RenovationIssueMapORM,
)
from archium.infrastructure.database.review_models import (  # noqa: E402, F401
    EntityRevisionORM,
    ReviewIssueORM,
    SlideRevisionORM,
)
from archium.infrastructure.database.visual_models import (  # noqa: E402, F401
    ArchitecturalTemplateORM,
    ArtDirectionORM,
    DesignSystemORM,
    ElementCommentORM,
    LayoutPlanORM,
    RenderSceneORM,
    SceneChangeProposalORM,
    TemplateUsageBriefORM,
    ThemeChangeProposalORM,
    VisualConceptBriefORM,
    VisualIntentORM,
)
from archium.infrastructure.database.workflow_models import (  # noqa: E402, F401
    ConceptDirectionORM,
    ExplorationSessionORM,
    PlanningSessionORM,
    WorkflowRunORM,
)
