"""Review issue and entity revision ORM."""

from __future__ import annotations

import datetime
import uuid
from typing import TYPE_CHECKING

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
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from archium.infrastructure.database.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    utc_now,
)

if TYPE_CHECKING:
    from archium.infrastructure.database.presentation_models import PresentationORM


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

    presentation: Mapped[PresentationORM] = relationship(back_populates="review_issues")


EntityRevisionORM = SlideRevisionORM

