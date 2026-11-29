"""Project access persistence — members and invite codes."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from archium.domain.access import ProjectInvite, ProjectMember
from archium.exceptions import RepositoryError
from archium.infrastructure.database import access_mappers as mappers
from archium.infrastructure.database.access_models import ProjectInviteORM, ProjectMemberORM


def _handle_error(action: str, exc: Exception) -> None:
    raise RepositoryError(f"Database {action} failed: {exc}") from exc


class ProjectMemberRepository:
    """Project membership / RBAC persistence."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, member: ProjectMember) -> ProjectMember:
        try:
            orm = mappers.project_member_to_orm(member)
            self._session.add(orm)
            self._session.flush()
            return mappers.project_member_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("create project member", exc)
            raise

    def update(self, member: ProjectMember) -> ProjectMember:
        try:
            orm = self._session.get(ProjectMemberORM, member.id)
            if orm is None:
                raise RepositoryError(f"ProjectMember {member.id} not found")
            mappers.project_member_to_orm(member, orm)
            self._session.flush()
            return mappers.project_member_to_domain(orm)
        except RepositoryError:
            raise
        except SQLAlchemyError as exc:
            _handle_error("update project member", exc)
            raise

    def get_by_project_actor(
        self, project_id: UUID, actor_id: str
    ) -> ProjectMember | None:
        stmt = (
            select(ProjectMemberORM)
            .where(
                ProjectMemberORM.project_id == project_id,
                ProjectMemberORM.actor_id == actor_id,
            )
            .limit(1)
        )
        orm = self._session.scalars(stmt).first()
        return mappers.project_member_to_domain(orm) if orm else None

    def list_for_project(self, project_id: UUID) -> list[ProjectMember]:
        stmt = (
            select(ProjectMemberORM)
            .where(ProjectMemberORM.project_id == project_id)
            .order_by(ProjectMemberORM.created_at.asc())
        )
        return [mappers.project_member_to_domain(row) for row in self._session.scalars(stmt)]

    def list_project_ids_for_actor(self, actor_id: str) -> list[UUID]:
        stmt = (
            select(ProjectMemberORM.project_id)
            .where(ProjectMemberORM.actor_id == actor_id)
            .order_by(ProjectMemberORM.updated_at.desc())
        )
        return list(self._session.scalars(stmt).all())

    def delete(self, member_id: UUID) -> bool:
        try:
            orm = self._session.get(ProjectMemberORM, member_id)
            if orm is None:
                return False
            self._session.delete(orm)
            self._session.flush()
            return True
        except SQLAlchemyError as exc:
            _handle_error("delete project member", exc)
            raise


class ProjectInviteRepository:
    """Project invite code persistence."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, invite: ProjectInvite) -> ProjectInvite:
        try:
            orm = mappers.project_invite_to_orm(invite)
            self._session.add(orm)
            self._session.flush()
            return mappers.project_invite_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("create project invite", exc)
            raise

    def update(self, invite: ProjectInvite) -> ProjectInvite:
        try:
            orm = self._session.get(ProjectInviteORM, invite.id)
            if orm is None:
                raise RepositoryError(f"ProjectInvite {invite.id} not found")
            mappers.project_invite_to_orm(invite, orm)
            self._session.flush()
            return mappers.project_invite_to_domain(orm)
        except RepositoryError:
            raise
        except SQLAlchemyError as exc:
            _handle_error("update project invite", exc)
            raise

    def get_by_id(self, invite_id: UUID) -> ProjectInvite | None:
        orm = self._session.get(ProjectInviteORM, invite_id)
        return mappers.project_invite_to_domain(orm) if orm else None

    def get_by_code(self, code: str) -> ProjectInvite | None:
        key = (code or "").strip().upper()
        if not key:
            return None
        stmt = select(ProjectInviteORM).where(ProjectInviteORM.code == key).limit(1)
        orm = self._session.scalars(stmt).first()
        return mappers.project_invite_to_domain(orm) if orm else None

    def list_for_project(self, project_id: UUID, *, limit: int = 20) -> list[ProjectInvite]:
        stmt = (
            select(ProjectInviteORM)
            .where(ProjectInviteORM.project_id == project_id)
            .order_by(ProjectInviteORM.created_at.desc())
            .limit(limit)
        )
        return [mappers.project_invite_to_domain(row) for row in self._session.scalars(stmt)]

