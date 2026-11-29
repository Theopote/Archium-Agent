"""Delivery record ORM."""

from __future__ import annotations

import datetime
import uuid

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from archium.infrastructure.database.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    utc_now,
)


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

