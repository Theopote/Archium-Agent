"""ORM ↔ domain mappers for artifact and background jobs."""

from __future__ import annotations

from archium.domain.artifact_job import ArtifactJob
from archium.domain.background_job import BackgroundJob
from archium.domain.enums import ArtifactJobStatus, DeliverableType
from archium.infrastructure.database.models import ArtifactJobORM, BackgroundJobORM


def artifact_job_to_domain(orm: ArtifactJobORM) -> ArtifactJob:
    return ArtifactJob(
        id=orm.id,
        project_id=orm.project_id,
        mission_id=orm.mission_id,
        deliverable_id=orm.deliverable_id,
        deliverable_title=orm.deliverable_title or "",
        deliverable_type=DeliverableType(orm.deliverable_type),
        request_kind=orm.request_kind or "other",
        status=ArtifactJobStatus(orm.status),
        message=orm.message or "",
        warnings=list(orm.warnings_json or []),
        plan_json=dict(orm.plan_json or {}),
        title=orm.title or "",
        payload_json=dict(orm.payload_json or {}),
        markdown=orm.markdown or "",
        json_path=orm.json_path,
        markdown_path=orm.markdown_path,
        docx_path=orm.docx_path,
        error_message=orm.error_message,
        started_at=orm.started_at,
        completed_at=orm.completed_at,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def artifact_job_to_orm(
    domain: ArtifactJob,
    orm: ArtifactJobORM | None = None,
) -> ArtifactJobORM:
    target = orm or ArtifactJobORM(id=domain.id)
    target.project_id = domain.project_id
    target.mission_id = domain.mission_id
    target.deliverable_id = domain.deliverable_id
    target.deliverable_title = domain.deliverable_title
    target.deliverable_type = domain.deliverable_type.value
    target.request_kind = domain.request_kind
    target.status = domain.status.value
    target.message = domain.message
    target.warnings_json = list(domain.warnings)
    target.plan_json = dict(domain.plan_json)
    target.title = domain.title
    target.payload_json = dict(domain.payload_json)
    target.markdown = domain.markdown
    target.json_path = domain.json_path
    target.markdown_path = domain.markdown_path
    target.docx_path = domain.docx_path
    target.error_message = domain.error_message
    target.started_at = domain.started_at
    target.completed_at = domain.completed_at
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target


def background_job_to_domain(orm: BackgroundJobORM) -> BackgroundJob:
    from archium.domain.background_job import (
        BackgroundJob,
        BackgroundJobKind,
        BackgroundJobStatus,
    )

    try:
        kind = BackgroundJobKind(orm.kind)
    except ValueError:
        kind = BackgroundJobKind.GENERIC
    try:
        status = BackgroundJobStatus(orm.status)
    except ValueError:
        status = BackgroundJobStatus.QUEUED
    return BackgroundJob(
        id=orm.id,
        project_id=orm.project_id,
        kind=kind,
        status=status,
        label=orm.label or "",
        progress_pct=int(orm.progress_pct or 0),
        message=orm.message or "",
        payload=dict(orm.payload_json or {}),
        result=dict(orm.result_json or {}),
        error_message=orm.error_message,
        started_at=orm.started_at,
        completed_at=orm.completed_at,
        attempts=int(orm.attempts or 0),
        idempotency_key=getattr(orm, "idempotency_key", None),
        cancel_requested=bool(getattr(orm, "cancel_requested", False)),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def background_job_to_orm(
    domain: BackgroundJob,
    orm: BackgroundJobORM | None = None,
) -> BackgroundJobORM:
    from archium.infrastructure.database.models import BackgroundJobORM

    target = orm or BackgroundJobORM(id=domain.id)
    target.project_id = domain.project_id
    target.kind = domain.kind.value
    target.status = domain.status.value
    target.label = (domain.label or "")[:300]
    target.progress_pct = int(domain.progress_pct or 0)
    target.message = (domain.message or "")[:500]
    target.payload_json = dict(domain.payload or {})
    target.result_json = dict(domain.result or {})
    target.error_message = domain.error_message
    target.started_at = domain.started_at
    target.completed_at = domain.completed_at
    target.attempts = int(domain.attempts or 0)
    target.idempotency_key = (domain.idempotency_key or None)
    if target.idempotency_key is not None:
        target.idempotency_key = target.idempotency_key[:200]
    target.cancel_requested = bool(domain.cancel_requested)
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target

