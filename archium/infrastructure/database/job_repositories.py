"""Job queue persistence — artifact jobs and durable background jobs."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from archium.domain.artifact_job import ArtifactJob
from archium.domain.background_job import BackgroundJob, BackgroundJobStatus
from archium.exceptions import RepositoryError
from archium.infrastructure.database import job_mappers as mappers
from archium.infrastructure.database.job_models import ArtifactJobORM, BackgroundJobORM


def _handle_error(action: str, exc: Exception) -> None:
    raise RepositoryError(f"Database {action} failed: {exc}") from exc


class ArtifactJobRepository:
    """CRUD for non-presentation artifact generation jobs."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, job: ArtifactJob) -> ArtifactJob:
        try:
            orm = mappers.artifact_job_to_orm(job)
            self._session.add(orm)
            self._session.flush()
            return mappers.artifact_job_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("create artifact job", exc)
            raise

    def update(self, job: ArtifactJob) -> ArtifactJob:
        try:
            orm = self._session.get(ArtifactJobORM, job.id)
            if orm is None:
                raise RepositoryError(f"Artifact job {job.id} not found")
            mappers.artifact_job_to_orm(job, orm)
            self._session.flush()
            return mappers.artifact_job_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("update artifact job", exc)
            raise

    def get(self, job_id: UUID) -> ArtifactJob | None:
        orm = self._session.get(ArtifactJobORM, job_id)
        if orm is None:
            return None
        return mappers.artifact_job_to_domain(orm)

    def list_by_mission(self, mission_id: UUID, *, limit: int = 50) -> list[ArtifactJob]:
        stmt = (
            select(ArtifactJobORM)
            .where(ArtifactJobORM.mission_id == mission_id)
            .order_by(ArtifactJobORM.created_at.desc())
            .limit(limit)
        )
        return [mappers.artifact_job_to_domain(row) for row in self._session.scalars(stmt)]

    def list_by_project(self, project_id: UUID, *, limit: int = 50) -> list[ArtifactJob]:
        stmt = (
            select(ArtifactJobORM)
            .where(ArtifactJobORM.project_id == project_id)
            .order_by(ArtifactJobORM.created_at.desc())
            .limit(limit)
        )
        return [mappers.artifact_job_to_domain(row) for row in self._session.scalars(stmt)]


class BackgroundJobRepository:
    """Durable background job queue."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, job: BackgroundJob) -> BackgroundJob:
        try:
            orm = mappers.background_job_to_orm(job)
            self._session.add(orm)
            self._session.flush()
            return mappers.background_job_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("create background job", exc)
            raise

    def update(self, job: BackgroundJob) -> BackgroundJob:
        try:
            orm = self._session.get(BackgroundJobORM, job.id)
            if orm is None:
                raise RepositoryError(f"BackgroundJob {job.id} not found")
            mappers.background_job_to_orm(job, orm)
            self._session.flush()
            return mappers.background_job_to_domain(orm)
        except RepositoryError:
            raise
        except SQLAlchemyError as exc:
            _handle_error("update background job", exc)
            raise

    def get_by_id(self, job_id: UUID) -> BackgroundJob | None:
        orm = self._session.get(BackgroundJobORM, job_id)
        return mappers.background_job_to_domain(orm) if orm else None

    def get_by_idempotency_key(
        self,
        project_id: UUID,
        idempotency_key: str,
    ) -> BackgroundJob | None:
        key = idempotency_key.strip()
        if not key:
            return None
        stmt = (
            select(BackgroundJobORM)
            .where(BackgroundJobORM.project_id == project_id)
            .where(BackgroundJobORM.idempotency_key == key)
            .limit(1)
        )
        orm = self._session.scalars(stmt).first()
        return mappers.background_job_to_domain(orm) if orm else None

    def claim_next(self) -> BackgroundJob | None:
        """Atomically claim the oldest queued job that is not cancel-requested."""
        try:
            stmt = (
                select(BackgroundJobORM)
                .where(BackgroundJobORM.status == BackgroundJobStatus.QUEUED.value)
                .where(BackgroundJobORM.cancel_requested.is_(False))
                .order_by(BackgroundJobORM.created_at.asc())
                .limit(1)
            )
            orm = self._session.scalars(stmt).first()
            if orm is None:
                return None
            job = mappers.background_job_to_domain(orm)
            if job.cancel_requested:
                job.mark_cancelled(message=job.message or "cancelled before claim")
                return self.update(job)
            job.mark_running(message=job.message or "running")
            return self.update(job)
        except SQLAlchemyError as exc:
            _handle_error("claim background job", exc)
            raise

    def list_for_project(
        self,
        project_id: UUID,
        *,
        limit: int = 24,
        status: BackgroundJobStatus | None = None,
    ) -> list[BackgroundJob]:
        stmt = (
            select(BackgroundJobORM)
            .where(BackgroundJobORM.project_id == project_id)
            .order_by(BackgroundJobORM.created_at.desc())
            .limit(limit)
        )
        if status is not None:
            stmt = stmt.where(BackgroundJobORM.status == status.value)
        return [mappers.background_job_to_domain(row) for row in self._session.scalars(stmt)]

