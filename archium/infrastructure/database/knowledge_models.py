"""Project knowledge ORM — facts, knowledge items, architecture cases, graph edges."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Index, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from archium.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from archium.infrastructure.database.models import ProjectORM


class ProjectFactORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "project_facts"
    __table_args__ = (UniqueConstraint("project_id", "key", name="uq_fact_project_key"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    key: Mapped[str] = mapped_column(String(200), nullable=False)
    label: Mapped[str] = mapped_column(String(500), nullable=False)
    value_json: Mapped[object] = mapped_column("value", JSON, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(50))
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="general")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    verification_status: Mapped[str] = mapped_column(String(30), nullable=False, default="extracted")
    conflict_group: Mapped[str | None] = mapped_column(String(100))
    alternate_values_json: Mapped[list[object]] = mapped_column(
        "alternate_values", JSON, default=list
    )
    source_citations_json: Mapped[list[dict[str, object]]] = mapped_column(
        "source_citations", JSON, default=list
    )

    project: Mapped[ProjectORM] = relationship(back_populates="facts")


class ProjectKnowledgeItemORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "project_knowledge_items"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    origin: Mapped[str] = mapped_column(String(40), nullable=False)
    reliability: Mapped[str] = mapped_column(String(40), nullable=False)
    source_citations_json: Mapped[list[dict[str, object]]] = mapped_column(
        "source_citations", JSON, default=list
    )
    applies_to_current_project: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    requires_user_confirmation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    conflict_group: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="general")
    linked_fact_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    design_knowledge_json: Mapped[dict[str, object] | None] = mapped_column(
        "design_knowledge", JSON, nullable=True
    )

    project: Mapped[ProjectORM] = relationship(back_populates="knowledge_items")


class ArchitectureCaseORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Project-scoped writable architecture case (seeds stay in code)."""

    __tablename__ = "architecture_cases"
    __table_args__ = (
        UniqueConstraint("project_id", "slug", name="uq_architecture_cases_project_slug"),
        Index("ix_architecture_cases_project_id", "project_id"),
        Index("ix_architecture_cases_status", "status"),
        Index("ix_architecture_cases_source_knowledge_item_id", "source_knowledge_item_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    source_knowledge_item_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_knowledge_items.id", ondelete="SET NULL"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    architect: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    location: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    year: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    building_type: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    context: Mapped[str] = mapped_column(Text, nullable=False, default="")
    design_problem: Mapped[str] = mapped_column(Text, nullable=False, default="")
    strategy: Mapped[str] = mapped_column(Text, nullable=False, default="")
    spatial_logic: Mapped[str] = mapped_column(Text, nullable=False, default="")
    material_language: Mapped[str] = mapped_column(Text, nullable=False, default="")
    atmosphere: Mapped[str] = mapped_column(Text, nullable=False, default="")
    transferable_principles_json: Mapped[list[str]] = mapped_column(
        "transferable_principles", JSON, nullable=False, default=list
    )
    risks_json: Mapped[list[str]] = mapped_column("risks", JSON, nullable=False, default=list)
    tags_json: Mapped[list[str]] = mapped_column("tags", JSON, nullable=False, default=list)


class KnowledgeGraphEdgeORM(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Confirmed (durable) knowledge-graph edges — Phase C."""

    __tablename__ = "knowledge_graph_edges"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "relation",
            "source_ref",
            "target_ref",
            name="uq_knowledge_graph_edges_project_rel_endpoints",
        ),
        Index("ix_knowledge_graph_edges_project_id", "project_id"),
        Index("ix_knowledge_graph_edges_status", "status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    relation: Mapped[str] = mapped_column(String(40), nullable=False)
    source_ref: Mapped[str] = mapped_column(String(120), nullable=False)
    target_ref: Mapped[str] = mapped_column(String(120), nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    evidence: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="user")
    knowledge_item_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_knowledge_items.id", ondelete="SET NULL"),
        nullable=True,
    )

