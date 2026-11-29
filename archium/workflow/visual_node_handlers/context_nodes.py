"""Context / art-direction / intent / deck composition nodes."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast
from uuid import UUID

from langgraph.types import interrupt

from archium.domain.enums import (
    ApprovalStatus,
    VisualWorkflowStep,
    WorkflowStatus,
)
from archium.domain.slide_design_brief import SlideDesignBrief
from archium.domain.visual.preferences import VisualPreferences
from archium.domain.visual.visual_intent import VisualIntent
from archium.infrastructure.database.visual_repositories import VisualIntentRepository
from archium.workflow.visual_node_handlers.base import VisualNodesBase
from archium.workflow.visual_state import VisualWorkflowState


class ContextVisualNodes(VisualNodesBase):
    """Load context, design system, art direction, intents, deck plan."""

    def load_presentation_context(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_LOAD_CONTEXT.value
        try:
            project_id = UUID(state["project_id"])
            presentation_id = UUID(state["presentation_id"])
            project = self._runtime.projects.get_by_id(project_id)
            if project is None:
                return {
                    "errors": [f"Project {project_id} not found"],
                    "current_step": step,
                }
            presentation = self._runtime.presentations.get_presentation(presentation_id)
            if presentation is None:
                return {
                    "errors": [f"Presentation {presentation_id} not found"],
                    "current_step": step,
                }
            if presentation.project_id != project_id:
                return {
                    "errors": ["Presentation does not belong to the given project"],
                    "current_step": step,
                }

            slides = self._runtime.presentations.list_slides(presentation_id)
            if not slides:
                return {
                    "errors": ["Presentation has no slides to compose"],
                    "current_step": step,
                }

            brief = None
            if presentation.current_brief_id is not None:
                brief = self._runtime.presentations.get_brief(presentation.current_brief_id)
            storyline = None
            if presentation.current_storyline_id is not None:
                storyline = self._runtime.presentations.get_storyline(
                    presentation.current_storyline_id
                )

            warnings: list[str] = []
            if brief is None:
                warnings.append("No PresentationBrief found; art direction will use defaults.")
            if storyline is None:
                warnings.append("No Storyline found; pacing context will be limited.")

            output_dir = (
                self._runtime.settings.output_path
                / "visual-composition"
                / str(presentation_id)
                / str(state["workflow_run_id"])
            )
            output_dir.mkdir(parents=True, exist_ok=True)

            next_state: VisualWorkflowState = {
                "presentation": presentation,
                "brief": brief,
                "storyline": storyline,
                "slides": slides,
                "slide_ids": [str(slide.id) for slide in slides],
                "output_dir": str(output_dir),
                "warnings": warnings,
                "current_step": step,
            }
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info(
                "Loaded presentation context: %s slides for %s",
                len(slides),
                presentation_id,
            )
            return next_state
        except Exception as exc:
            logger.exception("load_presentation_context failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def load_or_create_design_system(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_LOAD_DESIGN_SYSTEM.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            design_system_id = state.get("design_system_id")
            design = None
            if design_system_id:
                design = self._runtime.design_systems.get(UUID(design_system_id))
            if design is None:
                from archium.domain.visual.defaults import default_presentation_design_system

                design = self._runtime.design_systems.save(default_presentation_design_system())

            # Apply settings thresholds onto a working copy used for this run.
            thresholds = design.thresholds.model_copy(
                update={
                    "min_body_font_pt": self._runtime.settings.layout_min_body_font_pt,
                    "min_caption_font_pt": self._runtime.settings.layout_min_caption_font_pt,
                    "min_source_font_pt": self._runtime.settings.layout_min_source_font_pt,
                    "min_hero_area_ratio": self._runtime.settings.layout_min_hero_area_ratio,
                    "min_whitespace_ratio": self._runtime.settings.layout_min_whitespace_ratio,
                    "max_whitespace_ratio": self._runtime.settings.layout_max_whitespace_ratio,
                }
            )
            design = design.model_copy(update={"thresholds": thresholds})
            design = self._runtime.design_systems.save(design)

            next_state: VisualWorkflowState = {
                "design_system": design,
                "design_system_id": str(design.id),
                "current_step": step,
            }
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info("DesignSystem ready: %s", design.name)
            return next_state
        except Exception as exc:
            logger.exception("load_or_create_design_system failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def generate_art_direction(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_GENERATE_ART_DIRECTION.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            preferences = state.get("preferences") or VisualPreferences()
            design_system_id = UUID(state["design_system_id"])
            from archium.infrastructure.database.repositories import ProjectRepository

            profiles = ProjectRepository(self._runtime.session).list_reference_style_profiles(
                UUID(state["project_id"])
            )
            reference_style_profile = profiles[0] if profiles else None
            art = self._runtime.art_direction_service.generate(
                project_id=UUID(state["project_id"]),
                presentation_id=UUID(state["presentation_id"]),
                design_system_id=design_system_id,
                user_preferences=preferences,
                brief=state.get("brief"),
                storyline=state.get("storyline"),
                reference_style_profile=reference_style_profile,
                use_llm=bool(state.get("use_llm", False)),
            )
            if not state.get("require_art_direction_review", True):
                art = self._runtime.art_direction_service.approve(art.id)

            next_state: VisualWorkflowState = {
                "art_direction": art,
                "art_direction_id": str(art.id),
                "current_step": step,
            }
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info("ArtDirection generated: %s", art.concept_name)
            return next_state
        except Exception as exc:
            logger.exception("generate_art_direction failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def await_art_direction_approval(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_AWAIT_ART_DIRECTION_APPROVAL.value
        if state.get("errors"):
            return {"current_step": step}

        art_direction_id = state.get("art_direction_id")
        if art_direction_id is None:
            return {
                "errors": ["Missing art_direction_id before approval gate"],
                "current_step": step,
            }

        art = self._runtime.art_directions.get(UUID(art_direction_id))
        if art is not None and art.approval_status == ApprovalStatus.APPROVED:
            next_state: VisualWorkflowState = {
                "art_direction": art,
                "review_gate": None,
                "current_step": step,
            }
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged, status=WorkflowStatus.RUNNING)
            logger.info("ArtDirection already approved; continuing")
            return next_state

        pause_state: VisualWorkflowState = {
            "current_step": step,
            "review_gate": "art_direction",
        }
        merged_pause = cast(VisualWorkflowState, {**state, **pause_state})
        self._persist(merged_pause, status=WorkflowStatus.AWAITING_REVIEW)
        logger.info("Paused for art direction approval")

        interrupt({"gate": "art_direction", "step": step})

        # After resume — reload approval status.
        art = self._runtime.art_directions.get(UUID(art_direction_id))
        if art is None or art.approval_status != ApprovalStatus.APPROVED:
            return {
                "errors": ["ArtDirection was not approved after review"],
                "current_step": step,
                "review_gate": "art_direction",
            }

        resume_state: VisualWorkflowState = {
            "art_direction": art,
            "review_gate": None,
            "current_step": step,
        }
        merged_resume = cast(VisualWorkflowState, {**state, **resume_state})
        self._persist(merged_resume, status=WorkflowStatus.RUNNING)
        logger.info("Resumed after art direction approval")
        return resume_state

    def generate_visual_intents(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_GENERATE_INTENTS.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            slides = list(state.get("slides") or [])
            art = state.get("art_direction")
            briefs_by_slide_id, briefs_by_order = self._load_design_briefs(
                UUID(str(state["presentation_id"]))
            )
            project_id = UUID(str(state["project_id"]))
            from archium.application.mission_context_bridge import (
                resolve_project_mission,
                resolve_selected_concept_direction,
            )

            mission = resolve_project_mission(
                self._runtime.session,
                project_id,
                presentation_id=UUID(str(state["presentation_id"])),
            )
            concept_direction = (
                resolve_selected_concept_direction(self._runtime.session, mission.id)
                if mission is not None
                else None
            )
            intent_ids: list[str] = []
            updated_slides = []
            fulfill_warnings: list[str] = []
            for index, slide in enumerate(slides):
                previous = slides[index - 1] if index > 0 else None
                nxt = slides[index + 1] if index + 1 < len(slides) else None
                brief = briefs_by_slide_id.get(slide.id) or briefs_by_order.get(slide.order)
                intent = self._runtime.visual_intent_service.generate_for_slide(
                    slide,
                    art_direction=art,
                    previous_slide=previous,
                    next_slide=nxt,
                    design_brief=brief,
                    use_llm=bool(state.get("use_llm", False)),
                )
                intent, image_warnings = (
                    self._runtime.vision_image_service.fulfill_intent_image_request(
                        intent,
                        project_id=project_id,
                        slide_title=slide.title or "",
                        slide_message=slide.message or "",
                        page_archetype=(
                            intent.page_archetype.value
                            if intent.page_archetype is not None
                            else (
                                slide.page_archetype.value
                                if slide.page_archetype is not None
                                else ""
                            )
                        ),
                        direction=concept_direction,
                    )
                )
                for item in image_warnings:
                    fulfill_warnings.append(f"slide {slide.order}: {item}")
                slide.visual_intent_id = intent.id
                self._runtime.presentations.save_slide(slide)
                intent_ids.append(str(intent.id))
                updated_slides.append(slide)

            next_state: VisualWorkflowState = {
                "slides": updated_slides,
                "visual_intent_ids": intent_ids,
                "current_step": step,
            }
            if fulfill_warnings:
                next_state["warnings"] = fulfill_warnings
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info("Generated %s visual intents", len(intent_ids))
            return next_state
        except Exception as exc:
            logger.exception("generate_visual_intents failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def _load_design_briefs(
        self, presentation_id: UUID
    ) -> tuple[dict[UUID, SlideDesignBrief], dict[int, SlideDesignBrief]]:
        by_slide: dict[UUID, SlideDesignBrief] = {}
        by_order: dict[int, SlideDesignBrief] = {}
        presentation = self._runtime.presentations.get_presentation(presentation_id)
        if presentation is None or presentation.current_outline_id is None:
            return by_slide, by_order
        outline = self._runtime.presentations.get_outline(presentation.current_outline_id)
        if outline is None:
            return by_slide, by_order
        usable = {ApprovalStatus.APPROVED, ApprovalStatus.PENDING}
        for brief in outline.page_design_briefs:
            if brief.status not in usable:
                continue
            if brief.slide_id is not None:
                by_slide[brief.slide_id] = brief
            by_order[brief.page_order] = brief
        return by_slide, by_order

    def generate_deck_composition_plan(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_GENERATE_DECK_COMPOSITION.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            slides = sorted(list(state.get("slides") or []), key=lambda item: item.order)
            art = state.get("art_direction")
            art_id = state.get("art_direction_id")
            if art is None or art_id is None:
                return {"errors": ["ArtDirection missing"], "current_step": step}

            intents: list[VisualIntent] = []
            for slide in slides:
                if slide.visual_intent_id is None:
                    return {
                        "errors": [f"Slide {slide.id} is missing visual_intent_id"],
                        "current_step": step,
                    }
                intent = VisualIntentRepository(self._runtime.session).get(slide.visual_intent_id)
                if intent is None:
                    return {
                        "errors": [f"VisualIntent {slide.visual_intent_id} not found"],
                        "current_step": step,
                    }
                intents.append(intent)

            plan = self._runtime.deck_composition_service.plan(
                presentation_id=UUID(str(state["presentation_id"])),
                art_direction_id=UUID(art_id),
                slides=slides,
                visual_intents=intents,
                art_direction=art,
                auto_approve=True,
            )

            # VQ-006: stamp pacing + color rhythm onto PageDirection for scene compile.
            from archium.application.visual.deck_rhythm import stamp_deck_rhythm_onto_intents

            design = None
            design_id = state.get("design_system_id")
            if design_id:
                design = self._runtime.design_systems.get(UUID(str(design_id)))
            stamped = stamp_deck_rhythm_onto_intents(
                deck_plan=plan,
                intents=intents,
                design_system=design,
            )
            intent_repo = VisualIntentRepository(self._runtime.session)
            for intent in stamped:
                intent_repo.save(intent)

            output_dir = Path(state.get("output_dir") or ".")
            output_dir.mkdir(parents=True, exist_ok=True)
            plan_path = output_dir / "deck_composition_plan.json"
            plan_path.write_text(
                json.dumps(plan.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

            next_state: VisualWorkflowState = {
                "deck_composition_plan_id": str(plan.id),
                "deck_composition_plan": plan,
                "current_step": step,
            }
            render_paths = list(state.get("render_paths") or [])
            render_paths.append(str(plan_path))
            next_state["render_paths"] = render_paths
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info(
                "Generated deck composition plan with %s slide directives",
                len(plan.slide_directives),
            )
            return next_state
        except Exception as exc:
            logger.exception("generate_deck_composition_plan failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

