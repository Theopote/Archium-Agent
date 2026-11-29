"""BackgroundJobWorker — process_once cancel cooperation."""

from __future__ import annotations

import pytest
from archium.application.api.session import api_from_session
from archium.application.background_job_worker import BackgroundJobWorker
from archium.domain.background_job import BackgroundJobKind, BackgroundJobStatus
from archium.domain.project import Project
from archium.infrastructure.database.base import Base
from archium.infrastructure.database.repositories import ProjectRepository
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    import archium.infrastructure.database.models  # noqa: F401

    Base.metadata.create_all(engine)
    session = Session(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_worker_honors_cancel_after_dispatch(db_session: Session, monkeypatch) -> None:
    project = ProjectRepository(db_session).create(Project(name="Cancel Worker", description=""))
    api = api_from_session(db_session)
    api.jobs.create(project.id, BackgroundJobKind.GENERIC, label="dispatch-cancel")
    worker = BackgroundJobWorker(db_session)

    def _cancel_during_dispatch(job):
        api.jobs.cancel(job.id, message="user cancel")
        return {"ack": True}

    monkeypatch.setattr(worker, "_dispatch", _cancel_during_dispatch)
    out = worker.process_once()
    assert out is not None
    assert out.status == BackgroundJobStatus.CANCELLED


def test_resolve_document_path_rejects_cross_project_absolute(
    db_session: Session, tmp_path
) -> None:
    from archium.config.settings import Settings

    storage = tmp_path / "projects"
    project_a = ProjectRepository(db_session).create(Project(name="A", description=""))
    project_b = ProjectRepository(db_session).create(Project(name="B", description=""))
    other_file = storage / str(project_b.id) / "secret.pdf"
    other_file.parent.mkdir(parents=True)
    other_file.write_bytes(b"%PDF")

    settings = Settings(_env_file=None, project_storage_path=storage)
    worker = BackgroundJobWorker(db_session, settings=settings)
    job = api_from_session(db_session).jobs.create(
        project_a.id,
        BackgroundJobKind.DOCUMENT_ANALYZE,
        label="path-check",
        payload={"path": str(other_file.resolve())},
    )
    with pytest.raises(ValueError, match="outside project storage"):
        worker._resolve_document_path(job, str(other_file.resolve()))


def test_resolve_document_path_allows_same_project_absolute(
    db_session: Session, tmp_path
) -> None:
    from archium.config.settings import Settings

    storage = tmp_path / "projects"
    project = ProjectRepository(db_session).create(Project(name="A", description=""))
    doc = storage / str(project.id) / "ok.pdf"
    doc.parent.mkdir(parents=True)
    doc.write_bytes(b"%PDF")

    settings = Settings(_env_file=None, project_storage_path=storage)
    worker = BackgroundJobWorker(db_session, settings=settings)
    job = api_from_session(db_session).jobs.create(
        project.id,
        BackgroundJobKind.DOCUMENT_ANALYZE,
        label="path-ok",
        payload={"path": str(doc.resolve())},
    )
    assert worker._resolve_document_path(job, str(doc.resolve())) == doc.resolve()
