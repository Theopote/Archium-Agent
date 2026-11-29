"""Layout candidate / select / validate / repair nodes."""

from __future__ import annotations

from typing import cast
from uuid import UUID

from langgraph.types import interrupt

from archium.application.visual.layout_locked import preserve_locked_elements
from archium.application.visual.layout_planning_service import (
    capacity_blocker_messages,
    format_layout_decision_warnings,
)
from archium.domain.enums import (
    VisualWorkflowStep,
    WorkflowStatus,
)
from archium.domain.slide import SlideSpec
from archium.domain.visual.deck_composition import (
    SlideCompositionDirective,
)
from archium.domain.visual.design_system import DesignSystem
from archium.domain.visual.enums import LayoutValidationStatus
from archium.domain.visual.layout import LayoutPlan
from archium.domain.visual.validation import LayoutValidationReport
from archium.workflow.visual_node_handlers.base import VisualNodesBase
from archium.workflow.visual_node_handlers.helpers import (
    _auto_trim_slide_for_capacity,
    composition_plan_from_state,
    effective_design_from_state,
)
from archium.workflow.visual_state import VisualWorkflowState
from archium.workflow.visual_validation_routing import (
    format_blocking_warnings,
    report_has_blocking_issues,
    reports_blocking_summary,
)


class LayoutVisualNodes(VisualNodesBase):
    """Layout planning, validation, repair, and review gates."""

    def generate_layout_candidates(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_GENERATE_LAYOUT_CANDIDATES.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            slides = sorted(list(state.get("slides") or []), key=lambda item: item.order)
            art_id = state.get("art_direction_id")
            design_id = UUID(state["design_system_id"])
            candidate_count = int(state.get("candidate_count", 3))
            composition_plan = composition_plan_from_state(state)
            by_slide: dict[str, list[str]] = {}
            decision_warnings: list[str] = []
            updated_slides: list = []
            # First-pass generation has no layout_plan_id yet — track families here so
            # candidate_count=1 decks cannot wallpaper the same family for dozens of pages.
            recent_candidate_plans: list = []

            for slide in slides:
                if slide.visual_intent_id is None:
                    return {
                        "errors": [f"Slide {slide.id} is missing visual_intent_id"],
                        "current_step": step,
                    }
                directive = (
                    composition_plan.directive_for_slide(slide.id)
                    if composition_plan is not None
                    else None
                )
                # Use in-run deck rhythm only. Stale slide.layout_plan_id from a prior
                # workflow run can carry generator-locked hero geometry (e.g. hybrid_canvas)
                # into freshly generated HERO candidates and fail dominance validation.
                previous_plan = (
                    recent_candidate_plans[-1] if recent_candidate_plans else None
                )

                def _generate(
                    *,
                    allow_overloaded: bool = False,
                    prev: LayoutPlan | None = previous_plan,
                    _slide: SlideSpec = slide,
                    _directive: SlideCompositionDirective | None = directive,
                    _recent_candidate_plans: list[LayoutPlan] = recent_candidate_plans,
                ) -> list[tuple[LayoutPlan, LayoutValidationReport]]:
                    visual_intent_id = _slide.visual_intent_id
                    if visual_intent_id is None:
                        raise ValueError(f"Slide {_slide.id} is missing visual_intent_id")
                    return self._runtime.layout_planning_service.generate_candidates(
                        slide=_slide,
                        visual_intent_id=visual_intent_id,
                        art_direction_id=UUID(art_id) if art_id else None,
                        design_system_id=design_id,
                        candidate_count=candidate_count,
                        project_id=(
                            UUID(str(state["project_id"])) if state.get("project_id") else None
                        ),
                        deck_directive=_directive,
                        previous_layout_plan=prev,
                        recent_layout_plans=_recent_candidate_plans,
                        allow_overloaded_candidates=allow_overloaded,
                    )

                candidates = _generate()
                drained = self._runtime.layout_planning_service.drain_warnings()
                decision_warnings.extend(format_layout_decision_warnings(drained))
                blockers = capacity_blocker_messages(drained)
                if blockers:
                    # Batch decks: auto-trim once, then allow sparse candidates so one
                    # overloaded page cannot abort the remaining hundred.
                    slide = _auto_trim_slide_for_capacity(slide)
                    slide = self._runtime.presentations.save_slide(slide)
                    decision_warnings.append(
                        f"CAPACITY.AUTO_ADAPTED slide={slide.id} "
                        f"key_points={len(slide.key_points)} message_len={len(slide.message)}"
                    )
                    candidates = _generate(allow_overloaded=True)
                    drained = self._runtime.layout_planning_service.drain_warnings()
                    decision_warnings.extend(format_layout_decision_warnings(drained))
                    blockers = capacity_blocker_messages(drained)
                    # Candidates emitted under OVERLOAD_PROCEEDED — only IMPOSSIBLE
                    # remains a hard stop for this slide.
                    if candidates:
                        blockers = [msg for msg in blockers if "IMPOSSIBLE" in msg]
                    if blockers:
                        return {
                            "errors": blockers,
                            "warnings": list(dict.fromkeys(decision_warnings)),
                            "current_step": step,
                        }
                ids: list[str] = []
                for plan, _report in candidates:
                    saved = self._runtime.layout_plans.save(plan)
                    ids.append(str(saved.id))
                    if (
                        (not recent_candidate_plans or recent_candidate_plans[-1].id != saved.id)
                        and plan is candidates[0][0]
                    ):
                        # Keep the first candidate as the rhythm seed for the next slide.
                        recent_candidate_plans.append(saved)
                        recent_candidate_plans = recent_candidate_plans[-3:]
                by_slide[str(slide.id)] = ids
                updated_slides.append(slide)

            next_state: VisualWorkflowState = {
                "candidate_plan_ids_by_slide": by_slide,
                "slides": updated_slides,
                "current_step": step,
            }
            if decision_warnings:
                # Dedupe while preserving order (same LLM outage across slides).
                next_state["warnings"] = list(dict.fromkeys(decision_warnings))
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info("Generated layout candidates for %s slides", len(by_slide))
            return next_state
        except Exception as exc:
            logger.exception("generate_layout_candidates failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def select_layouts(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_SELECT_LAYOUTS.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            design = effective_design_from_state(state)
            if design is None:
                return {"errors": ["DesignSystem missing"], "current_step": step}

            by_slide = dict(state.get("candidate_plan_ids_by_slide") or {})
            composition_plan = composition_plan_from_state(state)
            selected_ids: list[str] = []
            updated_slides = []
            previous_plan: LayoutPlan | None = None
            recent_plans: list[LayoutPlan] = []
            art_id = state.get("art_direction_id")
            candidate_count = int(state.get("candidate_count", 3))
            for slide in sorted(list(state.get("slides") or []), key=lambda item: item.order):
                candidate_ids = by_slide.get(str(slide.id), [])
                pairs = []
                for plan_id in candidate_ids:
                    plan = self._runtime.layout_plans.get(UUID(plan_id))
                    if plan is None:
                        continue
                    drawing = False
                    # Prefer family-based drawing flag from plan content types.
                    drawing = any(el.content_type.value == "drawing" for el in plan.elements)
                    report = self._runtime.layout_validation_service.validate(
                        plan,
                        design,
                        require_source=True,
                        drawing_hero=drawing or plan.layout_family.value == "drawing_focus",
                        asset_context=self._asset_context_for_plan(state, plan),
                    )
                    pairs.append((plan, report))
                if not pairs:
                    return {
                        "errors": [f"No layout candidates for slide {slide.id}"],
                        "current_step": step,
                    }
                directive = (
                    composition_plan.directive_for_slide(slide.id)
                    if composition_plan is not None
                    else None
                )
                art = state.get("art_direction")
                project_id = UUID(str(state["project_id"])) if state.get("project_id") else None
                style_preference = self._runtime.layout_planning_service.resolve_style_preference(
                    project_id=project_id,
                    art_direction=art,
                )
                if previous_plan is not None:
                    if slide.visual_intent_id is None:
                        return {
                            "errors": [f"Slide {slide.id} is missing visual_intent_id"],
                            "current_step": step,
                        }
                    prev_key = (
                        previous_plan.layout_family.value
                        if hasattr(previous_plan.layout_family, "value")
                        else str(previous_plan.layout_family)
                    )
                    streak = 0
                    for recent in reversed(recent_plans):
                        recent_key = (
                            recent.layout_family.value
                            if hasattr(recent.layout_family, "value")
                            else str(recent.layout_family)
                        )
                        if recent_key == prev_key:
                            streak += 1
                        else:
                            break
                    family_keys = {
                        (
                            plan.layout_family.value
                            if hasattr(plan.layout_family, "value")
                            else str(plan.layout_family)
                        )
                        for plan, _report in pairs
                    }
                    # Selection-time safety net: generate phase sometimes emits a
                    # mono-family pool; without an alternate, Deck QA hits ERROR at 3+.
                    if streak >= 2 and family_keys == {prev_key}:
                        emergency = self._runtime.layout_planning_service.generate_candidates(
                            slide=slide,
                            visual_intent_id=slide.visual_intent_id,
                            art_direction_id=UUID(art_id) if art_id else None,
                            design_system_id=design.id,
                            candidate_count=max(2, candidate_count),
                            project_id=project_id,
                            deck_directive=directive,
                            previous_layout_plan=previous_plan,
                            recent_layout_plans=recent_plans,
                            style_preference=style_preference,
                        )
                        for plan, report in emergency:
                            key = (
                                plan.layout_family.value
                                if hasattr(plan.layout_family, "value")
                                else str(plan.layout_family)
                            )
                            if key == prev_key:
                                continue
                            saved_alt = self._runtime.layout_plans.save(plan)
                            pairs.append((saved_alt, report))
                            by_slide.setdefault(str(slide.id), []).append(str(saved_alt.id))
                best = self._runtime.layout_planning_service.select_best_for_deck(
                    pairs,
                    deck_directive=directive,
                    previous_layout_plan=previous_plan,
                    recent_layout_plans=recent_plans,
                    style_preference=style_preference,
                )
                saved = self._runtime.layout_plans.save(best)
                previous_plan = saved
                recent_plans.append(saved)
                recent_plans = recent_plans[-3:]
                slide.layout_plan_id = saved.id
                self._runtime.presentations.save_slide(slide)
                selected_ids.append(str(saved.id))
                updated_slides.append(slide)

            next_state: VisualWorkflowState = {
                "slides": updated_slides,
                "layout_plan_ids": selected_ids,
                "current_step": step,
            }
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info("Selected %s layout plans", len(selected_ids))
            return next_state
        except Exception as exc:
            logger.exception("select_layouts failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def validate_layouts(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_VALIDATE_LAYOUTS.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            design = effective_design_from_state(state)
            if design is None:
                return {"errors": ["DesignSystem missing"], "current_step": step}

            reports: list[dict] = []
            for plan_id in state.get("layout_plan_ids", []):
                plan = self._runtime.layout_plans.get(UUID(plan_id))
                if plan is None:
                    reports.append(
                        {
                            "layout_plan_id": plan_id,
                            "valid": False,
                            "score": 0.0,
                            "issues": [
                                {
                                    "rule_code": "LAYOUT.MISSING_PLAN",
                                    "severity": "critical",
                                    "message": "Layout plan not found",
                                }
                            ],
                        }
                    )
                    continue
                drawing = plan.layout_family.value == "drawing_focus" or any(
                    el.content_type.value == "drawing" for el in plan.elements
                )
                report = self._runtime.layout_validation_service.validate(
                    plan,
                    design,
                    require_source=True,
                    drawing_hero=drawing,
                    asset_context=self._asset_context_for_plan(state, plan),
                )
                plan.validation_status = (
                    LayoutValidationStatus.VALID if report.valid else LayoutValidationStatus.INVALID
                )
                self._runtime.layout_plans.save(plan)
                payload = report.model_dump(mode="json")
                payload["layout_plan_id"] = plan_id
                payload["slide_id"] = str(plan.slide_id)
                reports.append(payload)

            next_state: VisualWorkflowState = {
                "validation_reports": reports,
                "current_step": step,
            }
            summary = reports_blocking_summary(reports)
            if summary["warning_only"]:
                next_state["warnings"] = [
                    "Layout validation produced warnings only; proceeding to render."
                ]
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            invalid = sum(1 for item in reports if not item.get("valid", False))
            logger.info(
                "Validated layouts: %s invalid of %s (blocking=%s)",
                invalid,
                len(reports),
                summary["blocking_count"],
            )
            return next_state
        except Exception as exc:
            logger.exception("validate_layouts failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def repair_layouts(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_REPAIR_LAYOUTS.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            design = effective_design_from_state(state)
            if design is None:
                return {"errors": ["DesignSystem missing"], "current_step": step}

            reports_by_id = {
                str(item.get("layout_plan_id")): item
                for item in state.get("validation_reports", [])
            }
            updated_ids: list[str] = []
            repair_diffs: list[dict] = []
            for plan_id in state.get("layout_plan_ids", []):
                plan = self._runtime.layout_plans.get(UUID(plan_id))
                if plan is None:
                    continue
                raw = reports_by_id.get(plan_id)
                if raw is None or not report_has_blocking_issues(raw):
                    updated_ids.append(plan_id)
                    continue
                from archium.domain.visual.validation import LayoutValidationReport

                filtered = {
                    key: value
                    for key, value in raw.items()
                    if key not in {"layout_plan_id", "slide_id", "valid"}
                }
                report = LayoutValidationReport.model_validate(filtered)
                capacity = None
                try:
                    from archium.application.visual.slide_capacity_service import (
                        SlideCapacityService,
                    )
                    from archium.infrastructure.database.repositories import (
                        PresentationRepository,
                    )
                    from archium.infrastructure.database.visual_repositories import (
                        VisualIntentRepository,
                    )

                    slide = PresentationRepository(self._runtime.session).get_slide(plan.slide_id)
                    if slide is not None and design is not None:
                        intent = VisualIntentRepository(self._runtime.session).get(
                            plan.visual_intent_id
                        )
                        capacity = SlideCapacityService().estimate(
                            slide,
                            design,
                            visual_intent=intent,
                        )
                except Exception:
                    capacity = None
                result = self._runtime.layout_repair_service.repair(
                    plan,
                    report,
                    design,
                    capacity_budget=capacity,
                )
                saved = self._runtime.layout_plans.save(result.plan)
                updated_ids.append(str(saved.id))
                round_index = int(state.get("repair_round", 0)) + 1
                repair_diffs.append(
                    {
                        "round": round_index,
                        **result.to_log_dict(),
                    }
                )
                if not result.reading_order_preserved:
                    logger.warning(
                        "Repair changed reading_order for plan %s (round %s)",
                        plan_id,
                        round_index,
                    )
                logger.info(
                    "Repair diffs for plan %s: %s field changes across %s elements",
                    plan_id,
                    sum(len(d.changed_fields) for d in result.diffs),
                    len(result.diffs),
                )

            next_state: VisualWorkflowState = {
                "layout_plan_ids": updated_ids,
                "repair_round": int(state.get("repair_round", 0)) + 1,
                "repair_diffs": repair_diffs,
                "current_step": step,
            }
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info("Repaired layouts (round %s)", next_state["repair_round"])
            return next_state
        except Exception as exc:
            logger.exception("repair_layouts failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def apply_safe_fallback(self, state: VisualWorkflowState) -> VisualWorkflowState:
        """Replace still-blocking plans with the next valid candidate when possible."""
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_APPLY_SAFE_FALLBACK.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            design = effective_design_from_state(state)
            if design is None:
                return {"errors": ["DesignSystem missing"], "current_step": step}

            reports = list(state.get("validation_reports") or [])
            by_slide_candidates = dict(state.get("candidate_plan_ids_by_slide") or {})
            slides = list(state.get("slides") or [])
            selected_ids: list[str] = []
            warnings: list[str] = []
            updated_slides = []

            reports_by_slide = {
                str(item.get("slide_id")): item for item in reports if item.get("slide_id")
            }

            for slide in slides:
                slide_key = str(slide.id)
                current_id = str(slide.layout_plan_id) if slide.layout_plan_id else None
                report = reports_by_slide.get(slide_key)
                if report is None or not report_has_blocking_issues(report):
                    if current_id:
                        selected_ids.append(current_id)
                    updated_slides.append(slide)
                    continue

                replacement = self._pick_safe_candidate(
                    current_id=current_id,
                    candidate_ids=by_slide_candidates.get(slide_key, []),
                    design=design,
                    state=state,
                )
                if replacement is None:
                    warnings.append(
                        f"No safe fallback candidate for slide {slide_key[:8]}…; "
                        "keeping current plan for layout review."
                    )
                    if current_id:
                        selected_ids.append(current_id)
                    updated_slides.append(slide)
                    continue

                slide.layout_plan_id = replacement.id
                self._runtime.presentations.save_slide(slide)
                selected_ids.append(str(replacement.id))
                updated_slides.append(slide)
                warnings.append(
                    f"Applied safe fallback layout {replacement.layout_family.value} "
                    f"for slide {slide_key[:8]}…"
                )

            next_state: VisualWorkflowState = {
                "slides": updated_slides or slides,
                "layout_plan_ids": selected_ids,
                "fallback_applied": True,
                "warnings": warnings,
                "current_step": step,
            }
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info("Safe fallback applied for %s slides", len(warnings))
            return next_state
        except Exception as exc:
            logger.exception("apply_safe_fallback failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def _pick_safe_candidate(
        self,
        *,
        current_id: str | None,
        candidate_ids: list[str],
        design: object,
        state: VisualWorkflowState,
    ) -> LayoutPlan | None:

        assert isinstance(design, DesignSystem)
        current_plan = self._runtime.layout_plans.get(UUID(current_id)) if current_id else None
        for plan_id in candidate_ids:
            if plan_id == current_id:
                continue
            plan = self._runtime.layout_plans.get(UUID(plan_id))
            if plan is None:
                continue
            drawing = plan.layout_family.value == "drawing_focus" or any(
                el.content_type.value == "drawing" for el in plan.elements
            )
            report = self._runtime.layout_validation_service.validate(
                plan,
                design,
                require_source=True,
                drawing_hero=drawing,
                asset_context=self._asset_context_for_plan(state, plan),
            )
            if report.valid or not any(
                issue.severity.value in {"critical", "error"} for issue in report.issues
            ):
                merged = preserve_locked_elements(plan, current_plan)
                merged.validation_status = (
                    LayoutValidationStatus.VALID if report.valid else LayoutValidationStatus.INVALID
                )
                return self._runtime.layout_plans.save(merged)
        return None

    def await_layout_review(self, state: VisualWorkflowState) -> VisualWorkflowState:
        """Pause when ERROR/CRITICAL issues remain after repair + fallback."""
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_AWAIT_LAYOUT_REVIEW.value
        if state.get("errors"):
            return {"current_step": step}

        reports = list(state.get("validation_reports") or [])
        summary = reports_blocking_summary(reports)
        blocking_notes = format_blocking_warnings(reports)

        pause_state: VisualWorkflowState = {
            "current_step": step,
            "review_gate": "layout_review",
            "warnings": [
                "Layout validation still has ERROR/CRITICAL issues after repair "
                "and safe fallback; paused for user review. PPTX export is blocked."
            ]
            + blocking_notes,
        }
        merged_pause = cast(VisualWorkflowState, {**state, **pause_state})
        self._persist(merged_pause, status=WorkflowStatus.AWAITING_REVIEW)
        logger.info(
            "Paused for layout review (%s blocking plans)",
            summary["blocking_count"],
        )

        decision = interrupt(
            {
                "gate": "layout_review",
                "step": step,
                "blocking_count": summary["blocking_count"],
                "blocking_plan_ids": summary["blocking_plan_ids"],
            }
        )

        # After resume: never silently export invalid PPTX.
        allow_invalid = False
        if isinstance(decision, dict):
            allow_invalid = bool(decision.get("allow_invalid_layout_export", False))

        design = effective_design_from_state(state)
        if design is not None:
            # Re-validate in case the user fixed plans in the UI before continuing.
            refreshed_reports: list[dict] = []
            for plan_id in state.get("layout_plan_ids", []):
                plan = self._runtime.layout_plans.get(UUID(plan_id))
                if plan is None:
                    continue
                drawing = plan.layout_family.value == "drawing_focus" or any(
                    el.content_type.value == "drawing" for el in plan.elements
                )
                report = self._runtime.layout_validation_service.validate(
                    plan,
                    design,
                    require_source=True,
                    drawing_hero=drawing,
                    asset_context=self._asset_context_for_plan(state, plan),
                )
                payload = report.model_dump(mode="json")
                payload["layout_plan_id"] = plan_id
                payload["slide_id"] = str(plan.slide_id)
                refreshed_reports.append(payload)
            reports = refreshed_reports or reports

        still_blocking = reports_blocking_summary(reports)["has_blocking"]
        resume_warnings = list(state.get("warnings") or [])
        export_pptx = bool(state.get("export_pptx", False))
        if still_blocking:
            export_pptx = False
            resume_warnings.append(
                "PPTX export disabled: ERROR/CRITICAL layout issues remain after review."
            )
            if allow_invalid:
                resume_warnings.append(
                    "User acknowledged invalid layouts; continuing with instructions only."
                )

        resume_state: VisualWorkflowState = {
            "validation_reports": reports,
            "review_gate": None,
            "export_pptx": export_pptx,
            "allow_invalid_layout_export": allow_invalid and still_blocking,
            "warnings": resume_warnings,
            "current_step": step,
        }
        merged_resume = cast(VisualWorkflowState, {**state, **resume_state})
        self._persist(merged_resume, status=WorkflowStatus.RUNNING)
        logger.info("Resumed after layout review (still_blocking=%s)", still_blocking)
        return resume_state

