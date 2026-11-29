"""SQLAlchemy ORM models — separate from Pydantic domain models."""

from __future__ import annotations

import datetime
import uuid

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from archium.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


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
    documents: Mapped[list["SourceDocumentORM"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    presentations: Mapped[list["PresentationORM"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    facts: Mapped[list["ProjectFactORM"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    knowledge_items: Mapped[list["ProjectKnowledgeItemORM"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    assets: Mapped[list[AssetORM]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    missions: Mapped[list["ProjectMissionORM"]] = relationship(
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


class PresentationManuscriptORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "presentation_manuscripts"
    __table_args__ = (
        Index("ix_presentation_manuscripts_project_id", "project_id"),
        Index("ix_presentation_manuscripts_presentation_id", "presentation_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    presentation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    lineage_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    logical_key: Mapped[str] = mapped_column(
        String(200), nullable=False, default="presentation-manuscript"
    )
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)


class CulturalNarrativePlanORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "cultural_narrative_plans"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, default=dict)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    lineage_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    logical_key: Mapped[str] = mapped_column(
        String(200), nullable=False, default="project-cultural-narrative"
    )

    project: Mapped[ProjectORM] = relationship(back_populates="cultural_narratives")


class RenovationIssueMapORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "renovation_issue_maps"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, default=dict)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    lineage_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    logical_key: Mapped[str] = mapped_column(
        String(200), nullable=False, default="project-renovation-issue-map"
    )

    project: Mapped[ProjectORM] = relationship(back_populates="renovation_issue_maps")


class ReferenceStyleProfileORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reference_style_profiles"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, default=dict)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    lineage_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    logical_key: Mapped[str] = mapped_column(
        String(200), nullable=False, default="project-reference-style-profile"
    )

    project: Mapped[ProjectORM] = relationship(back_populates="reference_style_profiles")


class SlideRevisionORM(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "entity_revisions"

    entity_type: Mapped[str] = mapped_column(String(40), nullable=False, default="slide")
    entity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    lineage_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    presentation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("presentations.id", ondelete="CASCADE"),
        nullable=True,
    )
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False)
    change_source: Mapped[str] = mapped_column(String(40), nullable=False)
    snapshot_json: Mapped[dict[str, object]] = mapped_column("snapshot", JSON, nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    actor: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


EntityRevisionORM = SlideRevisionORM


class AssetORM(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "assets"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("source_documents.id", ondelete="SET NULL")
    )
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    path: Mapped[str] = mapped_column(Text, nullable=False)
    asset_type: Mapped[str] = mapped_column(String(30), nullable=False, default="other")
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    page_number: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text)
    tags_json: Mapped[list[str]] = mapped_column("tags", JSON, default=list)
    quality_score: Mapped[float | None] = mapped_column(Float)
    metadata_json: Mapped[dict[str, object]] = mapped_column("metadata", JSON, default=dict)

    project: Mapped[ProjectORM] = relationship(back_populates="assets")


class CitationORM(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "citations"

    document_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    document_name: Mapped[str] = mapped_column(String(500), nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer)
    chunk_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    quote: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    fact_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("project_facts.id", ondelete="CASCADE")
    )
    slide_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("slides.id", ondelete="CASCADE")
    )


class ReviewIssueORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "review_issues"
    __table_args__ = (
        Index("ix_review_issues_rule_code", "rule_code"),
        Index("ix_review_issues_presentation_rule_code", "presentation_id", "rule_code"),
    )

    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="CASCADE"), nullable=False
    )
    slide_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    reviewer_layer: Mapped[str] = mapped_column(String(30), nullable=False, default="content")
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(30), nullable=False)
    rule_code: Mapped[str] = mapped_column(String(100), nullable=False, default="LEGACY.UNSPECIFIED")
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    suggestion: Mapped[str | None] = mapped_column(Text)
    auto_fixable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="open")
    confidence: Mapped[float | None] = mapped_column(Float)
    detection_method: Mapped[str | None] = mapped_column(String(100))
    requires_confirmation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    presentation: Mapped["PresentationORM"] = relationship(back_populates="review_issues")


class VisualQAReportORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "visual_qa_reports"
    __table_args__ = (
        UniqueConstraint(
            "asset_id",
            "file_hash",
            "analyzer_version",
            name="uq_visual_qa_asset_hash_version",
        ),
    )

    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False
    )
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    analyzer_version: Mapped[str] = mapped_column(String(32), nullable=False)
    report_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)


class WorkflowRunORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "workflow_runs"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    presentation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="CASCADE"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="running")
    state_json: Mapped[dict[str, object]] = mapped_column("state", JSON, default=dict)
    errors_json: Mapped[list[str]] = mapped_column("errors", JSON, default=list)
    output_files_json: Mapped[list[str]] = mapped_column("output_files", JSON, default=list)


class PlanningSessionORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "planning_sessions"
    __table_args__ = (
        Index("ix_planning_sessions_project_id", "project_id"),
        Index("ix_planning_sessions_workflow_run_id", "workflow_run_id"),
        Index("ix_planning_sessions_status", "status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    current_mission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_missions.id", ondelete="SET NULL"),
        nullable=True,
    )
    workflow_run_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workflow_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    presentation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("presentations.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_task_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    origin_mode: Mapped[str] = mapped_column(
        String(50), nullable=False, default="existing_project"
    )


class UserPreferenceORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "user_preferences"
    __table_args__ = (UniqueConstraint("key", "project_id", name="uq_pref_key_project"),)

    key: Mapped[str] = mapped_column(String(200), nullable=False)
    value_json: Mapped[object] = mapped_column("value", JSON, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE")
    )
    description: Mapped[str | None] = mapped_column(Text)


class DeliveryRecordORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "delivery_records"
    __table_args__ = (
        Index("ix_delivery_records_project_id", "project_id"),
        Index("ix_delivery_records_presentation_id", "presentation_id"),
        Index("ix_delivery_records_exported_at", "exported_at"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="CASCADE"), nullable=False
    )
    revision_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    artifact_kind: Mapped[str] = mapped_column(String(50), nullable=False, default="pptx")
    derived_from_artifact_ids_json: Mapped[list[str]] = mapped_column(
        "derived_from_artifact_ids", JSON, nullable=False, default=list
    )
    generator_version: Mapped[str] = mapped_column(
        String(100), nullable=False, default="archium-unknown"
    )
    font_manifest_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    theme_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    export_policy: Mapped[str | None] = mapped_column(String(100), nullable=True)
    format: Mapped[str] = mapped_column(String(40), nullable=False)
    file_uri: Mapped[str] = mapped_column(String(2000), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    qa_status: Mapped[str] = mapped_column(String(40), nullable=False, default="unknown")
    round_trip_report_json: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    exported_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

class ExplorationSessionORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "exploration_sessions"
    __table_args__ = (
        Index("ix_exploration_sessions_project_id", "project_id"),
        Index("ix_exploration_sessions_status", "status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    idea_text: Mapped[str] = mapped_column(Text, nullable=False)
    idea_seed_json: Mapped[dict[str, object] | None] = mapped_column(
        "idea_seed", JSON, nullable=True
    )
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="exploring")
    selected_direction_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    mission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_missions.id", ondelete="SET NULL"),
        nullable=True,
    )
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="genesis")


class ConceptDirectionORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "concept_directions"
    __table_args__ = (
        Index("ix_concept_directions_project_id", "project_id"),
        Index("ix_concept_directions_mission_id", "mission_id"),
        Index("ix_concept_directions_exploration_session_id", "exploration_session_id"),
        Index("ix_concept_directions_status", "status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    exploration_session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("exploration_sessions.id", ondelete="CASCADE"),
        nullable=True,
    )
    mission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_missions.id", ondelete="CASCADE"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    theme: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    spatial_idea: Mapped[str] = mapped_column(Text, nullable=False, default="")
    spatial_strategy: Mapped[str] = mapped_column(Text, nullable=False, default="")
    formal_language: Mapped[str] = mapped_column(Text, nullable=False, default="")
    material_strategy: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reference_dna_json: Mapped[list[str]] = mapped_column(
        "reference_dna", JSON, nullable=False, default=list
    )
    reference_case_ids_json: Mapped[list[str]] = mapped_column(
        "reference_case_ids", JSON, nullable=False, default=list
    )
    visual_prompt_json: Mapped[dict[str, object] | None] = mapped_column(
        "visual_prompt", JSON, nullable=True
    )
    design_rationale_json: Mapped[dict[str, object] | None] = mapped_column(
        "design_rationale", JSON, nullable=True
    )
    spatial_intent_json: Mapped[dict[str, object] | None] = mapped_column(
        "spatial_intent", JSON, nullable=True
    )
    design_rules_json: Mapped[list[dict[str, object]]] = mapped_column(
        "design_rules", JSON, nullable=False, default=list
    )
    experience_focus: Mapped[str] = mapped_column(Text, nullable=False, default="")
    differentiator: Mapped[str] = mapped_column(Text, nullable=False, default="")
    open_questions_json: Mapped[list[str]] = mapped_column(
        "open_questions", JSON, nullable=False, default=list
    )
    risks_json: Mapped[list[str]] = mapped_column("risks", JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="generated")


class OutlineApprovalRecordORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "outline_approval_records"
    __table_args__ = (
        Index("ix_outline_approval_records_outline_id", "outline_id"),
        Index("ix_outline_approval_records_presentation_id", "presentation_id"),
        Index("ix_outline_approval_records_approved_at", "approved_at"),
    )

    outline_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("outline_plans.id", ondelete="CASCADE"), nullable=False
    )
    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    outline_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    outline_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    approved_by: Mapped[str] = mapped_column(String(200), nullable=False)
    approved_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    superseded_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

class ProjectEventORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Append-only project design-memory log (projections + explicit emits)."""

    __tablename__ = "project_events"
    __table_args__ = (
        Index("ix_project_events_project_id_at", "project_id", "at"),
        Index("ix_project_events_event_type", "event_type"),
        UniqueConstraint("project_id", "dedupe_key", name="uq_project_events_dedupe"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    actor: Mapped[str] = mapped_column(String(40), nullable=False, default="system")
    event_type: Mapped[str] = mapped_column(String(60), nullable=False, default="other")
    summary: Mapped[str] = mapped_column(String(800), nullable=False)
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False, default=dict)
    dedupe_key: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    source: Mapped[str] = mapped_column(String(80), nullable=False, default="")


class LLMTraceORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted LLM call audit (never stores prompts or API keys)."""

    __tablename__ = "llm_traces"
    __table_args__ = (
        Index("ix_llm_traces_project_id_created", "project_id", "created_at"),
        Index("ix_llm_traces_request_id", "request_id"),
        Index("ix_llm_traces_capability", "capability"),
    )

    request_id: Mapped[str] = mapped_column(String(40), nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    provider: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    model: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    capability: Mapped[str | None] = mapped_column(String(80), nullable=True)
    model_role: Mapped[str | None] = mapped_column(String(80), nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String(80), nullable=True)
    prompt_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completion_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    error_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    metadata_json: Mapped[dict[str, object]] = mapped_column(
        "metadata", JSON, nullable=False, default=dict
    )


# Aggregate splits (compat re-exports - prefer importing from dedicated modules)
from archium.infrastructure.database.presentation_models import (  # noqa: E402
    ChapterORM,
    OutlinePlanORM,
    PresentationBriefORM,
    PresentationORM,
    SlideORM,
    StorylineORM,
)
from archium.infrastructure.database.mission_models import (  # noqa: E402
    ClarifyingQuestionORM,
    DeliverablePlanORM,
    DesignQuestionORM,
    KnowledgeGapORM,
    ProjectAssumptionORM,
    ProjectMissionORM,
    WorkstreamORM,
)
from archium.infrastructure.database.knowledge_models import (  # noqa: E402
    ArchitectureCaseORM,
    KnowledgeGraphEdgeORM,
    ProjectFactORM,
    ProjectKnowledgeItemORM,
)
from archium.infrastructure.database.access_models import (  # noqa: E402
    ProjectInviteORM,
    ProjectMemberORM,
)
from archium.infrastructure.database.job_models import (  # noqa: E402
    ArtifactJobORM,
    BackgroundJobORM,
)
from archium.infrastructure.database.visual_models import (  # noqa: E402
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
from archium.infrastructure.database.document_models import (  # noqa: E402
    DocumentChunkORM,
    SourceDocumentORM,
)
