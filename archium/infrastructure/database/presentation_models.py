"""Presentation deck ORM models — presentation / brief / storyline / slide / outline."""

from __future__ import annotations

import datetime
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from archium.infrastructure.database.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    utc_now,
)

if TYPE_CHECKING:
    from archium.infrastructure.database.models import ProjectORM
    from archium.infrastructure.database.review_models import ReviewIssueORM


class PresentationORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "presentations"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    delivery_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="ready"
    )
    description: Mapped[str | None] = mapped_column(Text)
    current_brief_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    current_storyline_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    current_outline_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    mission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_missions.id", ondelete="SET NULL"),
        nullable=True,
    )

    project: Mapped[ProjectORM] = relationship(back_populates="presentations")
    briefs: Mapped[list[PresentationBriefORM]] = relationship(
        back_populates="presentation",
        cascade="all, delete-orphan",
    )
    storylines: Mapped[list[StorylineORM]] = relationship(
        back_populates="presentation",
        cascade="all, delete-orphan",
    )
    outlines: Mapped[list[OutlinePlanORM]] = relationship(
        back_populates="presentation",
        cascade="all, delete-orphan",
    )
    slides: Mapped[list[SlideORM]] = relationship(
        back_populates="presentation",
        cascade="all, delete-orphan",
    )
    review_issues: Mapped[list[ReviewIssueORM]] = relationship(
        back_populates="presentation",
        cascade="all, delete-orphan",
    )


class PresentationBriefORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "presentation_briefs"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    presentation_type: Mapped[str] = mapped_column(String(50), nullable=False, default="other")
    audience: Mapped[str] = mapped_column(String(500), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    target_slide_count: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    core_message: Mapped[str] = mapped_column(Text, nullable=False)
    decisions_required_json: Mapped[list[str]] = mapped_column("decisions_required", JSON, default=list)
    audience_concerns_json: Mapped[list[str]] = mapped_column("audience_concerns", JSON, default=list)
    tone: Mapped[str] = mapped_column(String(100), nullable=False, default="professional")
    required_sections_json: Mapped[list[str]] = mapped_column("required_sections", JSON, default=list)
    excluded_topics_json: Mapped[list[str]] = mapped_column("excluded_topics", JSON, default=list)
    language: Mapped[str] = mapped_column(String(20), nullable=False, default="zh-CN")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    lineage_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    logical_key: Mapped[str] = mapped_column(String(200), nullable=False, default="presentation-brief")
    presentation_intent_json: Mapped[dict[str, object] | None] = mapped_column(
        "presentation_intent", JSON, nullable=True
    )

    presentation: Mapped[PresentationORM] = relationship(back_populates="briefs")


class StorylineORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "storylines"

    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="CASCADE"), nullable=False
    )
    thesis: Mapped[str] = mapped_column(Text, nullable=False)
    narrative_pattern: Mapped[str] = mapped_column(String(100), nullable=False, default="problem_solution")
    narrative_arc_json: Mapped[dict[str, object] | None] = mapped_column(
        "narrative_arc", JSON, nullable=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    lineage_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    logical_key: Mapped[str] = mapped_column(String(200), nullable=False, default="presentation-storyline")

    presentation: Mapped[PresentationORM] = relationship(back_populates="storylines")
    chapters: Mapped[list[ChapterORM]] = relationship(
        back_populates="storyline", order_by="ChapterORM.order"
    )


class ChapterORM(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "chapters"

    storyline_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("storylines.id", ondelete="CASCADE"), nullable=False
    )
    chapter_key: Mapped[str] = mapped_column("chapter_id", String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    key_message: Mapped[str] = mapped_column(Text, nullable=False)
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_slide_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    storyline: Mapped[StorylineORM] = relationship(back_populates="chapters")


class OutlinePlanORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "outline_plans"

    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="CASCADE"), nullable=False
    )
    manuscript_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    thesis: Mapped[str] = mapped_column(Text, nullable=False)
    audience: Mapped[str] = mapped_column(String(500), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    target_slide_count: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    audience_mode: Mapped[str] = mapped_column(String(40), nullable=False, default="government")
    sections_json: Mapped[list[dict[str, object]]] = mapped_column("sections", JSON, default=list)
    page_intents_json: Mapped[list[dict[str, object]]] = mapped_column(
        "page_intents", JSON, default=list
    )
    page_asset_bindings_json: Mapped[list[dict[str, object]]] = mapped_column(
        "page_asset_bindings", JSON, default=list
    )
    page_design_briefs_json: Mapped[list[dict[str, object]]] = mapped_column(
        "page_design_briefs", JSON, default=list
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    lineage_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    logical_key: Mapped[str] = mapped_column(String(200), nullable=False, default="presentation-outline")

    presentation: Mapped[PresentationORM] = relationship(back_populates="outlines")


class SlideORM(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "slides"

    presentation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("presentations.id", ondelete="CASCADE"), nullable=False
    )
    chapter_id: Mapped[str] = mapped_column(String(100), nullable=False)
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    slide_type: Mapped[str] = mapped_column(String(30), nullable=False, default="content")
    layout_id: Mapped[str] = mapped_column(String(100), nullable=False, default="default")
    key_points_json: Mapped[list[str]] = mapped_column("key_points", JSON, default=list)
    visual_requirements_json: Mapped[list[dict[str, object]]] = mapped_column(
        "visual_requirements", JSON, default=list
    )
    source_citations_json: Mapped[list[dict[str, object]]] = mapped_column(
        "source_citations", JSON, default=list
    )
    speaker_notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="planned")
    delivery_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="ready"
    )
    delivery_detail: Mapped[str | None] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    lineage_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    logical_key: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    visual_intent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    layout_plan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    page_archetype: Mapped[str | None] = mapped_column(String(50), nullable=True)
    required_evidence_slots_json: Mapped[list[str]] = mapped_column(
        "required_evidence_slots", JSON, default=list
    )
    evidence_items_json: Mapped[list[dict[str, object]]] = mapped_column(
        "evidence_items", JSON, default=list
    )
    slide_role: Mapped[str | None] = mapped_column(String(40), nullable=True)
    visual_strategy_json: Mapped[dict[str, object] | None] = mapped_column(
        "visual_strategy", JSON, nullable=True
    )

    presentation: Mapped[PresentationORM] = relationship(back_populates="slides")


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

