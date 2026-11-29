"""Visual composition ORM — design system, intent, layout, scene, template, comments."""

from __future__ import annotations

import datetime
import uuid

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from archium.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class DesignSystemORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "design_systems"
    __table_args__ = (
        Index("ix_design_systems_name", "name"),
        Index("ix_design_systems_approval_status", "approval_status"),
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, default="approved")
    source_type: Mapped[str] = mapped_column(String(30), nullable=False, default="builtin")
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)


class ArtDirectionORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "art_directions"
    __table_args__ = (
        Index("ix_art_directions_project_id", "project_id"),
        Index("ix_art_directions_presentation_id", "presentation_id"),
        Index("ix_art_directions_approval_status", "approval_status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    presentation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="SET NULL"), nullable=True
    )
    deliverable_id: Mapped[str | None] = mapped_column(String(200))
    design_system_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    template_usage_brief_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    template_usage_brief_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)


class VisualIntentORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "visual_intents"
    __table_args__ = (
        Index("ix_visual_intents_slide_id", "slide_id"),
        Index("ix_visual_intents_presentation_id", "presentation_id"),
    )

    slide_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("slides.id", ondelete="CASCADE"), nullable=False
    )
    presentation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="SET NULL"), nullable=True
    )
    art_direction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)


class LayoutPlanORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "layout_plans"
    __table_args__ = (
        Index("ix_layout_plans_slide_id", "slide_id"),
        Index("ix_layout_plans_visual_intent_id", "visual_intent_id"),
        Index("ix_layout_plans_layout_family", "layout_family"),
    )

    slide_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("slides.id", ondelete="CASCADE"), nullable=False
    )
    design_system_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    visual_intent_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    layout_family: Mapped[str] = mapped_column(String(50), nullable=False)
    layout_variant: Mapped[str] = mapped_column(String(80), nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    validation_status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)


class RenderSceneORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "render_scenes"
    __table_args__ = (
        Index("ix_render_scenes_slide_id", "slide_id"),
        Index("ix_render_scenes_layout_plan_id", "layout_plan_id"),
    )

    slide_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("slides.id", ondelete="CASCADE"), nullable=False
    )
    layout_plan_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    scene_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)


class SceneChangeProposalORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "scene_change_proposals"
    __table_args__ = (
        Index("ix_scene_change_proposals_slide_id", "slide_id"),
        Index("ix_scene_change_proposals_presentation_id", "presentation_id"),
        Index("ix_scene_change_proposals_status", "status"),
    )

    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("presentations.id", ondelete="CASCADE"),
        nullable=False,
    )
    slide_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("slides.id", ondelete="CASCADE"), nullable=False
    )
    base_revision_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    base_scene_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("render_scenes.id", ondelete="CASCADE"),
        nullable=False,
    )
    proposed_scene_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("render_scenes.id", ondelete="CASCADE"),
        nullable=False,
    )
    base_scene_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ready")
    decided_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)


class ArchitecturalTemplateORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "architectural_templates"
    __table_args__ = (
        Index("ix_architectural_templates_project_id", "project_id"),
        Index("ix_architectural_templates_status", "status"),
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    design_system_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source_pptx_path: Mapped[str] = mapped_column(String(1000), nullable=False, default="")
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)


class VisualConceptBriefORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "visual_concept_briefs"
    __table_args__ = (
        Index("ix_visual_concept_briefs_project_id", "project_id"),
        Index("ix_visual_concept_briefs_mission_id", "mission_id"),
        Index("ix_visual_concept_briefs_direction_id", "concept_direction_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    mission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_missions.id", ondelete="CASCADE"),
        nullable=True,
    )
    concept_direction_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("concept_directions.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    composition_intent: Mapped[str] = mapped_column(Text, nullable=False, default="")
    atmosphere: Mapped[str] = mapped_column(Text, nullable=False, default="")
    diagram_intent: Mapped[str] = mapped_column(Text, nullable=False, default="")
    image_type: Mapped[str] = mapped_column(String(50), nullable=False, default="concept_sketch")
    style_preset: Mapped[str] = mapped_column(String(80), nullable=False, default="soft_atmosphere")
    subject: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    elements_json: Mapped[list[str]] = mapped_column("elements", JSON, nullable=False, default=list)
    avoid_json: Mapped[list[str]] = mapped_column("avoid", JSON, nullable=False, default=list)
    compiled_prompt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    asset_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    image_path: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    extra_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)


class ElementCommentORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "element_comments"
    __table_args__ = (
        Index("ix_element_comments_slide_id", "slide_id"),
        Index("ix_element_comments_presentation_id", "presentation_id"),
        Index("ix_element_comments_status", "status"),
        Index("ix_element_comments_proposal_id", "proposal_id"),
        Index("ix_element_comments_scene_revision_id", "scene_revision_id"),
    )

    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("presentations.id", ondelete="CASCADE"),
        nullable=False,
    )
    slide_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("slides.id", ondelete="CASCADE"), nullable=False
    )
    node_id: Mapped[str] = mapped_column(String(200), nullable=False)
    layout_element_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    scope: Mapped[str] = mapped_column(String(40), nullable=False, default="node")
    scope_node_ids_json: Mapped[list[str]] = mapped_column(
        "scope_node_ids", JSON, nullable=False, default=list
    )
    region_bbox_json: Mapped[dict[str, float] | None] = mapped_column(
        "region_bbox", JSON, nullable=True
    )
    scene_revision_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    scene_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    node_snapshot_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    proposal_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    created_by: Mapped[str] = mapped_column(String(200), nullable=False, default="user")


class ThemeChangeProposalORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "theme_change_proposals"
    __table_args__ = (
        Index("ix_theme_change_proposals_presentation_id", "presentation_id"),
        Index("ix_theme_change_proposals_status", "status"),
    )

    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("presentations.id", ondelete="CASCADE"),
        nullable=False,
    )
    art_direction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    base_design_system_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("design_systems.id", ondelete="CASCADE"),
        nullable=False,
    )
    proposed_design_system_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("design_systems.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ready")
    decided_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)


class TemplateUsageBriefORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Immutable versioned TemplateUsageBrief rows (re-induction creates a new id)."""

    __tablename__ = "template_usage_briefs"
    __table_args__ = (
        Index("ix_template_usage_briefs_template_id", "template_id"),
        Index("ix_template_usage_briefs_project_id", "project_id"),
    )

    template_id: Mapped[str] = mapped_column(String(80), nullable=False)
    template_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    payload_json: Mapped[dict[str, object]] = mapped_column("payload", JSON, nullable=False)

