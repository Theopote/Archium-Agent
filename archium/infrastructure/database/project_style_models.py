"""Project style plans — cultural narrative, renovation map, reference style."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from archium.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from archium.infrastructure.database.models import ProjectORM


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

