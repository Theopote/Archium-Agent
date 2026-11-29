"""Presentation deck persistence — presentation / brief / storyline / slide / outline."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from archium.domain.outline import OutlinePlan
from archium.domain.presentation import Presentation, PresentationBrief, Storyline
from archium.domain.slide import SlideSpec, build_slide_logical_key
from archium.exceptions import RepositoryError
from archium.infrastructure.database import presentation_mappers as mappers
from archium.infrastructure.database.presentation_models import (
    OutlinePlanORM,
    PresentationBriefORM,
    PresentationORM,
    SlideORM,
    StorylineORM,
)


def _handle_error(action: str, exc: Exception) -> None:
    raise RepositoryError(f"Database {action} failed: {exc}") from exc


class PresentationRepository:
    """CRUD operations for presentations and related artifacts."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create_presentation(self, presentation: Presentation) -> Presentation:
        try:
            orm = mappers.presentation_to_orm(presentation)
            self._session.add(orm)
            self._session.flush()
            return mappers.presentation_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("create presentation", exc)
            raise

    def get_presentation(self, presentation_id: UUID) -> Presentation | None:
        orm = self._session.get(PresentationORM, presentation_id)
        return mappers.presentation_to_domain(orm) if orm else None

    def list_by_project(self, project_id: UUID) -> list[Presentation]:
        stmt = (
            select(PresentationORM)
            .where(PresentationORM.project_id == project_id)
            .order_by(PresentationORM.updated_at.desc())
        )
        return [mappers.presentation_to_domain(row) for row in self._session.scalars(stmt)]

    def count_by_project(self, project_id: UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(PresentationORM)
            .where(PresentationORM.project_id == project_id)
        )
        return int(self._session.scalar(stmt) or 0)

    def update_presentation(self, presentation: Presentation) -> Presentation:
        try:
            orm = self._session.get(PresentationORM, presentation.id)
            if orm is None:
                raise RepositoryError(f"Presentation {presentation.id} not found")
            mappers.presentation_to_orm(presentation, orm)
            self._session.flush()
            return mappers.presentation_to_domain(orm)
        except RepositoryError:
            raise
        except SQLAlchemyError as exc:
            _handle_error("update presentation", exc)
            raise

    def save_brief(self, brief: PresentationBrief) -> PresentationBrief:
        try:
            orm = self._session.get(PresentationBriefORM, brief.id)
            if orm is None:
                orm = mappers.presentation_brief_to_orm(brief)
                self._session.add(orm)
            else:
                mappers.presentation_brief_to_orm(brief, orm)
            self._session.flush()
            return mappers.presentation_brief_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("save brief", exc)
            raise

    def get_brief(self, brief_id: UUID) -> PresentationBrief | None:
        orm = self._session.get(PresentationBriefORM, brief_id)
        return mappers.presentation_brief_to_domain(orm) if orm else None

    def list_briefs(self, presentation_id: UUID) -> list[PresentationBrief]:
        stmt = (
            select(PresentationBriefORM)
            .where(PresentationBriefORM.presentation_id == presentation_id)
            .order_by(PresentationBriefORM.version.desc())
        )
        return [mappers.presentation_brief_to_domain(row) for row in self._session.scalars(stmt)]

    def save_storyline(self, storyline: Storyline) -> Storyline:
        try:
            orm = self._session.get(StorylineORM, storyline.id)
            if orm is None:
                orm = mappers.storyline_to_orm(storyline)
                self._session.add(orm)
            else:
                for chapter in list(orm.chapters):
                    self._session.delete(chapter)
                mappers.storyline_to_orm(storyline, orm)
            self._session.flush()
            self._session.refresh(orm)
            return mappers.storyline_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("save storyline", exc)
            raise

    def get_storyline(self, storyline_id: UUID) -> Storyline | None:
        orm = self._session.get(StorylineORM, storyline_id)
        return mappers.storyline_to_domain(orm) if orm else None

    def get_slide(self, slide_id: UUID) -> SlideSpec | None:
        orm = self._session.get(SlideORM, slide_id)
        return mappers.slide_to_domain(orm) if orm else None

    def save_slide(self, slide: SlideSpec) -> SlideSpec:
        try:
            orm = self._session.get(SlideORM, slide.id)
            if orm is None:
                orm = mappers.slide_to_orm(slide)
                self._session.add(orm)
            else:
                mappers.slide_to_orm(slide, orm)
            self._session.flush()
            return mappers.slide_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("save slide", exc)
            raise

    def list_slides(self, presentation_id: UUID) -> list[SlideSpec]:
        stmt = (
            select(SlideORM)
            .where(SlideORM.presentation_id == presentation_id)
            .order_by(SlideORM.order)
        )
        return [mappers.slide_to_domain(row) for row in self._session.scalars(stmt)]

    def list_storylines(self, presentation_id: UUID) -> list[Storyline]:
        stmt = (
            select(StorylineORM)
            .where(StorylineORM.presentation_id == presentation_id)
            .order_by(StorylineORM.version.desc())
        )
        return [mappers.storyline_to_domain(row) for row in self._session.scalars(stmt)]

    def save_outline(self, outline: OutlinePlan) -> OutlinePlan:
        try:
            orm = self._session.get(OutlinePlanORM, outline.id)
            if orm is None:
                orm = mappers.outline_plan_to_orm(outline)
                self._session.add(orm)
            else:
                mappers.outline_plan_to_orm(outline, orm)
            self._session.flush()
            return mappers.outline_plan_to_domain(orm)
        except SQLAlchemyError as exc:
            _handle_error("save outline", exc)
            raise

    def get_outline(self, outline_id: UUID) -> OutlinePlan | None:
        orm = self._session.get(OutlinePlanORM, outline_id)
        return mappers.outline_plan_to_domain(orm) if orm else None

    def list_outlines(self, presentation_id: UUID) -> list[OutlinePlan]:
        stmt = (
            select(OutlinePlanORM)
            .where(OutlinePlanORM.presentation_id == presentation_id)
            .order_by(OutlinePlanORM.version.desc())
        )
        return [mappers.outline_plan_to_domain(row) for row in self._session.scalars(stmt)]

    def delete_slide(self, slide_id: UUID) -> None:
        """Delete one slide and renumber remaining slides in the presentation."""
        try:
            orm = self._session.get(SlideORM, slide_id)
            if orm is None:
                return
            presentation_id = orm.presentation_id
            deleted_order = orm.order
            self._session.delete(orm)
            self._session.flush()
            remaining = self.list_slides(presentation_id)
            for slide in remaining:
                if slide.order > deleted_order:
                    updated = slide.model_copy(
                        update={
                            "order": slide.order - 1,
                            "logical_key": build_slide_logical_key(
                                slide.chapter_id,
                                slide.order - 1,
                            ),
                        }
                    )
                    self.save_slide(updated)
        except SQLAlchemyError as exc:
            _handle_error("delete slide", exc)
            raise

    def delete_slides_for_presentation(self, presentation_id: UUID) -> int:
        try:
            stmt = select(SlideORM).where(SlideORM.presentation_id == presentation_id)
            rows = list(self._session.scalars(stmt))
            for row in rows:
                self._session.delete(row)
            self._session.flush()
            return len(rows)
        except SQLAlchemyError as exc:
            _handle_error("delete slides", exc)
            raise

