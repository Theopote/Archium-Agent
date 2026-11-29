"""Shared helpers for visual workflow nodes."""

from __future__ import annotations

from archium.domain.slide import SlideSpec
from archium.domain.visual.deck_composition import DeckCompositionPlan
from archium.domain.visual.design_system import DesignSystem
from archium.workflow.visual_state import VisualWorkflowState


def composition_plan_from_state(state: VisualWorkflowState) -> DeckCompositionPlan | None:
    """Normalize deck composition plan from graph state or persisted snapshot."""
    plan = state.get("deck_composition_plan")
    if plan is None:
        return None
    if isinstance(plan, DeckCompositionPlan):
        return plan
    if isinstance(plan, dict):
        return DeckCompositionPlan.model_validate(plan)
    return None


def _auto_trim_slide_for_capacity(slide: SlideSpec) -> SlideSpec:
    """Light pre-layout trim so OVERLOAD does not abort a batch deck."""
    updated = slide.model_copy(deep=True)
    message = (updated.message or "").strip()
    if len(message) > 96:
        updated.message = message[:96].rstrip()
    points: list[str] = []
    for point in list(updated.key_points or [])[:2]:
        text = str(point).strip()
        if not text:
            continue
        points.append(text[:48])
    updated.key_points = points
    updated.version = int(updated.version or 1) + 1
    return updated


def effective_design_from_state(state: VisualWorkflowState) -> DesignSystem | None:
    """Use the same style-overlaid DesignSystem as candidate generation."""
    design = state.get("design_system")
    art = state.get("art_direction")
    if design is None or art is None or not art.style_preset_id:
        return design
    from archium.application.visual.style_overlay import apply_style_overlays

    return apply_style_overlays(design, art_direction=art).design_system
