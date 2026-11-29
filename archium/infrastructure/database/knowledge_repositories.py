"""Project knowledge persistence — facts, items, cases, graph edges."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from archium.domain.enums import ArchitectureCaseStatus
from archium.domain.fact import ProjectFact
from archium.domain.knowledge_graph import (
    ConfirmedEdgeStatus,
    ConfirmedKnowledgeEdge,
    KnowledgeRelationKind,
)
from archium.domain.project_architecture_case import ProjectArchitectureCase
from archium.domain.project_knowledge import ProjectKnowledgeItem
from archium.exceptions import RepositoryError
from archium.infrastructure.database import knowledge_mappers as mappers
from archium.infrastructure.database.knowledge_models import (
    ArchitectureCaseORM,
    KnowledgeGraphEdgeORM,
    ProjectFactORM,
    ProjectKnowledgeItemORM,
)


def _handle_error(action: str, exc: Exception) -> None:
    raise RepositoryError(f"Database {action} failed: {exc}") from exc


class FactRepository:
    """CRUD operations for project facts."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, fact: ProjectFact) -> ProjectFact:
        try:
            orm = mappers.project_fact_to_orm(fact)
            self._session.add(orm)
            self._session.flush()
            return mappers.project_fact_to_domain(orm)
        except IntegrityError as exc:
            raise RepositoryError(f"Duplicate fact key '{fact.key}' for this project") from exc
        except SQLAlchemyError as exc:
            _handle_error("create fact", exc)
            raise

    def get_by_id(self, fact_id: UUID) -> ProjectFact | None:
        orm = self._session.get(ProjectFactORM, fact_id)
        return mappers.project_fact_to_domain(orm) if orm else None

    def list_by_project(self, project_id: UUID) -> list[ProjectFact]:
        stmt = (
            select(ProjectFactORM)
            .where(ProjectFactORM.project_id == project_id)
            .order_by(ProjectFactORM.key)
        )
        return [mappers.project_fact_to_domain(row) for row in self._session.scalars(stmt)]

    def get_by_project_key(self, project_id: UUID, key: str) -> ProjectFact | None:
        normalized = key.strip().lower().replace(" ", "_")
        stmt = select(ProjectFactORM).where(
            ProjectFactORM.project_id == project_id,
            ProjectFactORM.key == normalized,
        )
        orm = self._session.scalar(stmt)
        return mappers.project_fact_to_domain(orm) if orm else None

    def update(self, fact: ProjectFact) -> ProjectFact:
        try:
            orm = self._session.get(ProjectFactORM, fact.id)
            if orm is None:
                raise RepositoryError(f"Fact {fact.id} not found")
            mappers.project_fact_to_orm(fact, orm)
            self._session.flush()
            return mappers.project_fact_to_domain(orm)
        except RepositoryError:
            raise
        except SQLAlchemyError as exc:
            _handle_error("update fact", exc)
            raise

    def delete(self, fact_id: UUID) -> bool:
        try:
            orm = self._session.get(ProjectFactORM, fact_id)
            if orm is None:
                return False
            self._session.delete(orm)
            self._session.flush()
            return True
        except SQLAlchemyError as exc:
            _handle_error("delete fact", exc)
            raise


class ProjectKnowledgeRepository:
    """CRUD operations for project knowledge items."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, item: ProjectKnowledgeItem) -> ProjectKnowledgeItem:
        try:
            orm = mappers.project_knowledge_item_to_orm(item)
            self._session.add(orm)
            self._session.flush()
            return mappers.project_knowledge_item_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("create knowledge item", exc)
            raise

    def get_by_id(self, item_id: UUID) -> ProjectKnowledgeItem | None:
        orm = self._session.get(ProjectKnowledgeItemORM, item_id)
        return mappers.project_knowledge_item_to_domain(orm) if orm else None

    def list_by_project(self, project_id: UUID) -> list[ProjectKnowledgeItem]:
        stmt = (
            select(ProjectKnowledgeItemORM)
            .where(ProjectKnowledgeItemORM.project_id == project_id)
            .order_by(ProjectKnowledgeItemORM.created_at.desc())
        )
        return [mappers.project_knowledge_item_to_domain(row) for row in self._session.scalars(stmt)]

    def update(self, item: ProjectKnowledgeItem) -> ProjectKnowledgeItem:
        try:
            orm = self._session.get(ProjectKnowledgeItemORM, item.id)
            if orm is None:
                raise RepositoryError(f"Knowledge item {item.id} not found")
            mappers.project_knowledge_item_to_orm(item, orm)
            self._session.flush()
            return mappers.project_knowledge_item_to_domain(orm)
        except RepositoryError:
            raise
        except SQLAlchemyError as exc:
            _handle_error("update knowledge item", exc)
            raise

    def delete(self, item_id: UUID) -> bool:
        try:
            orm = self._session.get(ProjectKnowledgeItemORM, item_id)
            if orm is None:
                return False
            self._session.delete(orm)
            self._session.flush()
            return True
        except SQLAlchemyError as exc:
            _handle_error("delete knowledge item", exc)
            raise


class ArchitectureCaseRepository:
    """CRUD for project-scoped ArchitectureCase rows."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, case: ProjectArchitectureCase) -> ProjectArchitectureCase:
        try:
            orm = mappers.architecture_case_to_orm(case)
            self._session.add(orm)
            self._session.flush()
            return mappers.architecture_case_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("create architecture case", exc)
            raise

    def get_by_id(self, case_id: UUID) -> ProjectArchitectureCase | None:
        orm = self._session.get(ArchitectureCaseORM, case_id)
        return mappers.architecture_case_to_domain(orm) if orm else None

    def get_by_slug(
        self, project_id: UUID, slug: str
    ) -> ProjectArchitectureCase | None:
        stmt = select(ArchitectureCaseORM).where(
            ArchitectureCaseORM.project_id == project_id,
            ArchitectureCaseORM.slug == slug,
        )
        orm = self._session.scalars(stmt).first()
        return mappers.architecture_case_to_domain(orm) if orm else None

    def list_by_project(
        self,
        project_id: UUID,
        *,
        statuses: list[ArchitectureCaseStatus] | None = None,
    ) -> list[ProjectArchitectureCase]:
        stmt = select(ArchitectureCaseORM).where(
            ArchitectureCaseORM.project_id == project_id
        )
        if statuses:
            stmt = stmt.where(
                ArchitectureCaseORM.status.in_([status.value for status in statuses])
            )
        stmt = stmt.order_by(ArchitectureCaseORM.updated_at.desc())
        return [
            mappers.architecture_case_to_domain(row)
            for row in self._session.scalars(stmt)
        ]

    def update(self, case: ProjectArchitectureCase) -> ProjectArchitectureCase:
        try:
            orm = self._session.get(ArchitectureCaseORM, case.id)
            if orm is None:
                raise RepositoryError(f"Architecture case {case.id} not found")
            mappers.architecture_case_to_orm(case, orm)
            self._session.flush()
            return mappers.architecture_case_to_domain(orm)
        except RepositoryError:
            raise
        except SQLAlchemyError as exc:
            _handle_error("update architecture case", exc)
            raise

    def delete(self, case_id: UUID) -> bool:
        try:
            orm = self._session.get(ArchitectureCaseORM, case_id)
            if orm is None:
                return False
            self._session.delete(orm)
            self._session.flush()
            return True
        except SQLAlchemyError as exc:
            _handle_error("delete architecture case", exc)
            raise


class KnowledgeGraphEdgeRepository:
    """CRUD for confirmed knowledge-graph edges."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, edge: ConfirmedKnowledgeEdge) -> ConfirmedKnowledgeEdge:
        try:
            orm = mappers.confirmed_knowledge_edge_to_orm(edge)
            self._session.add(orm)
            self._session.flush()
            return mappers.confirmed_knowledge_edge_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("create knowledge graph edge", exc)
            raise

    def get_by_id(self, edge_id: UUID) -> ConfirmedKnowledgeEdge | None:
        orm = self._session.get(KnowledgeGraphEdgeORM, edge_id)
        return mappers.confirmed_knowledge_edge_to_domain(orm) if orm else None

    def get_by_endpoints(
        self,
        project_id: UUID,
        *,
        relation: KnowledgeRelationKind,
        source_ref: str,
        target_ref: str,
    ) -> ConfirmedKnowledgeEdge | None:
        stmt = select(KnowledgeGraphEdgeORM).where(
            KnowledgeGraphEdgeORM.project_id == project_id,
            KnowledgeGraphEdgeORM.relation == relation.value,
            KnowledgeGraphEdgeORM.source_ref == source_ref,
            KnowledgeGraphEdgeORM.target_ref == target_ref,
        )
        orm = self._session.scalars(stmt).first()
        return mappers.confirmed_knowledge_edge_to_domain(orm) if orm else None

    def list_by_project(
        self,
        project_id: UUID,
        *,
        active_only: bool = True,
    ) -> list[ConfirmedKnowledgeEdge]:
        stmt = select(KnowledgeGraphEdgeORM).where(
            KnowledgeGraphEdgeORM.project_id == project_id
        )
        if active_only:
            stmt = stmt.where(
                KnowledgeGraphEdgeORM.status == ConfirmedEdgeStatus.ACTIVE.value
            )
        stmt = stmt.order_by(KnowledgeGraphEdgeORM.updated_at.desc())
        return [
            mappers.confirmed_knowledge_edge_to_domain(row)
            for row in self._session.scalars(stmt)
        ]

    def update(self, edge: ConfirmedKnowledgeEdge) -> ConfirmedKnowledgeEdge:
        try:
            orm = self._session.get(KnowledgeGraphEdgeORM, edge.id)
            if orm is None:
                raise RepositoryError(f"Knowledge graph edge {edge.id} not found")
            mappers.confirmed_knowledge_edge_to_orm(edge, orm)
            self._session.flush()
            return mappers.confirmed_knowledge_edge_to_domain(orm)
        except RepositoryError:
            raise
        except SQLAlchemyError as exc:
            _handle_error("update knowledge graph edge", exc)
            raise

