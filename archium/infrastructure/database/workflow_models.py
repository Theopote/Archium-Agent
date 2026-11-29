"""Workflow / planning / exploration / concept-direction ORM."""

from __future__ import annotations

import uuid

from sqlalchemy import JSON, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from archium.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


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

