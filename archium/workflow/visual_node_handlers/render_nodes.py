"""Render / critique / scene-repair / finalize nodes."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast
from uuid import UUID

from archium.domain.enums import (
    VisualWorkflowStep,
    WorkflowStatus,
)
from archium.domain.visual.layout import LayoutPlan
from archium.workflow.visual_node_handlers.base import VisualNodesBase
from archium.workflow.visual_node_handlers.helpers import (
    composition_plan_from_state,
    effective_design_from_state,
)
from archium.workflow.visual_state import VisualWorkflowState
from archium.workflow.visual_validation_routing import (
    format_blocking_warnings,
    reports_blocking_summary,
)


class RenderVisualNodes(VisualNodesBase):
    """Render, critique, scene repair, and finalize."""

    def render_presentation(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_RENDER.value
        if state.get("errors"):
            return {"current_step": step}
        try:
            design = effective_design_from_state(state)
            if design is None:
                return {"errors": ["DesignSystem missing"], "current_step": step}

            output_dir = Path(state.get("output_dir") or ".")
            output_dir.mkdir(parents=True, exist_ok=True)
            render_paths: list[str] = []
            warnings: list[str] = []
            slides = list(state.get("slides") or [])
            plans: list = []
            for plan_id in state.get("layout_plan_ids", []):
                plan = self._runtime.layout_plans.get(UUID(plan_id))
                if plan is not None:
                    plans.append(plan)

            reports = list(state.get("validation_reports") or [])
            blocking = reports_blocking_summary(reports)["has_blocking"]
            export_pptx = bool(state.get("export_pptx", False))
            if blocking and export_pptx:
                export_pptx = False
                warnings.extend(
                    [
                        "Blocked PPTX export: layout still has ERROR/CRITICAL issues.",
                        *format_blocking_warnings(reports),
                    ]
                )

            brief = state.get("brief")
            title = brief.title if brief is not None else "Archium Visual Composition"
            deck = self._runtime.pptxgen_renderer.build_layout_instruction_deck(
                title=title,
                plans=plans,
                design_system=design,
                slides=slides,
                project_id=UUID(state["project_id"]),
            )

            if state.get("export_layout_instructions", True):
                instructions_dir = output_dir / "layout_instructions"
                instructions_dir.mkdir(parents=True, exist_ok=True)
                for index, slide_payload in enumerate(deck.get("slides", []), start=1):
                    family = slide_payload.get("layout_family", "layout")
                    path = instructions_dir / f"slide_{index:02d}_{family}.json"
                    path.write_text(
                        json.dumps(slide_payload, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                    render_paths.append(str(path))

                deck_path = output_dir / "presentation.layout_instructions.json"
                deck_path.write_text(
                    json.dumps(deck, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                render_paths.append(str(deck_path))

                reports_path = output_dir / "validation_reports.json"
                reports_path.write_text(
                    json.dumps(reports, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                render_paths.append(str(reports_path))

            if export_pptx:
                validation_pptx = bool(
                    getattr(
                        self._runtime.settings,
                        "export_layout_plan_validation_pptx",
                        False,
                    )
                )
                if validation_pptx and plans:
                    from archium.domain.export_authority import (
                        VALIDATION_LAYOUT_PLAN_PPTX_FILENAME,
                    )

                    try:
                        deck_path, pptx_path = (
                            self._runtime.pptxgen_renderer.export_pptx_from_layout_instructions(
                                deck,
                                output_dir=output_dir,
                                pptx_name=VALIDATION_LAYOUT_PLAN_PPTX_FILENAME,
                            )
                        )
                        for path in (deck_path, pptx_path):
                            path_str = str(path)
                            if path_str not in render_paths:
                                render_paths.append(path_str)
                        warnings.append(
                            "Wrote non-formal LayoutPlan validation PPTX "
                            f"({VALIDATION_LAYOUT_PLAN_PPTX_FILENAME}); "
                            "formal delivery is RenderScene → presentation.pptx."
                        )
                    except Exception as pptx_exc:
                        logger.warning(
                            "LayoutPlan validation PPTX export failed (non-fatal): %s",
                            pptx_exc,
                        )
                        warnings.append(f"LayoutPlan validation PPTX export failed: {pptx_exc}")
                elif export_pptx and not plans:
                    warnings.append(
                        "Skipped formal PPTX export: no LayoutPlan available "
                        "(Scene export runs after compile/repair)."
                    )

            next_state: VisualWorkflowState = {
                "render_paths": render_paths,
                "warnings": warnings,
                "export_pptx": export_pptx,
                "current_step": step,
            }
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            logger.info("Render complete: %s artifacts", len(render_paths))
            return next_state
        except Exception as exc:
            logger.exception("render_presentation failed: %s", exc)
            return {"errors": [str(exc)], "current_step": step}

    def critique_visuals(self, state: VisualWorkflowState) -> VisualWorkflowState:
        """Visual Critic + optional VQ-007 bounded refinement + Deck QA.

        Critic diagnosis stays read-only. Refinement applies only allowlisted
        scene patches (capped rounds/actions) and never blocks PPTX export.
        """
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_CRITIQUE.value
        if state.get("errors"):
            return {"current_step": step}

        critic_on = bool(getattr(self._runtime.settings, "visual_critic_enabled", True))
        deck_on = bool(getattr(self._runtime.settings, "visual_deck_qa_enabled", True))
        refine_on = bool(
            getattr(self._runtime.settings, "visual_critic_refinement_enabled", True)
        )
        if not critic_on and not deck_on:
            return {
                "current_step": step,
                "visual_critic_reports": [],
                "deck_qa_report": None,
                "visual_critic_refinement_report": None,
            }

        try:
            plans = []
            for plan_id in state.get("layout_plan_ids", []):
                plan = self._runtime.layout_plans.get(UUID(plan_id))
                if plan is not None:
                    plans.append(plan)

            warnings: list[str] = []
            render_paths = list(state.get("render_paths") or [])
            payloads: list[dict] = []
            deck_payload: dict | None = None
            refinement_payload: dict | None = None
            output_dir = Path(state.get("output_dir") or ".")
            output_dir.mkdir(parents=True, exist_ok=True)

            if critic_on:
                image_paths = self._map_slide_preview_pngs(plans, state.get("render_paths") or [])
                reports = self._runtime.visual_critic_service.evaluate_deck(
                    plans,
                    image_paths=image_paths,
                )
                payloads = [report.model_dump(mode="json") for report in reports]
                for report in reports:
                    for finding in report.findings:
                        warnings.append(f"VisualCritic {finding.rule_code}: {finding.message}")
                report_path = output_dir / "visual_critic_reports.json"
                report_path.write_text(
                    json.dumps(payloads, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                render_paths.append(str(report_path))
                logger.info(
                    "Visual Critic complete: %s reports (%s findings, %s with images)",
                    len(payloads),
                    sum(len(r.findings) for r in reports),
                    sum(1 for r in reports if r.source_image),
                )

                if refine_on and plans:
                    refinement_payload = self._run_critic_refinement(
                        plans=plans,
                        image_paths=image_paths,
                        output_dir=output_dir,
                        warnings=warnings,
                        render_paths=render_paths,
                        presentation_id=(
                            UUID(str(state["presentation_id"]))
                            if state.get("presentation_id")
                            else None
                        ),
                    )

            if deck_on:
                art = state.get("art_direction")
                composition_plan = composition_plan_from_state(state)
                deck_report = self._runtime.deck_qa_service.evaluate(
                    plans,
                    slides=list(state.get("slides") or []),
                    design_system=state.get("design_system"),
                    palette_strategy=(art.palette_strategy if art is not None else None),
                    composition_plan=composition_plan,
                )
                deck_payload = deck_report.model_dump(mode="json")
                for deck_finding in deck_report.findings:
                    warnings.append(f"DeckQA {deck_finding.rule_code}: {deck_finding.message}")
                deck_path = output_dir / "deck_qa_report.json"
                deck_path.write_text(
                    json.dumps(deck_payload, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                render_paths.append(str(deck_path))
                logger.info(
                    "Deck QA complete: score=%s findings=%s",
                    deck_report.total_score,
                    len(deck_report.findings),
                )

            next_state: VisualWorkflowState = {
                "visual_critic_reports": payloads,
                "deck_qa_report": deck_payload,
                "visual_critic_refinement_report": refinement_payload,
                "render_paths": render_paths,
                "warnings": warnings,
                "current_step": step,
            }
            merged = cast(VisualWorkflowState, {**state, **next_state})
            self._persist(merged)
            return next_state
        except Exception as exc:
            # Soft-fail: critic / deck QA must never fail the workflow.
            logger.warning("critique_visuals failed (non-fatal): %s", exc)
            return {
                "current_step": step,
                "warnings": [f"Visual Critic / Deck QA skipped: {exc}"],
            }

    def _run_critic_refinement(
        self,
        *,
        plans: list[LayoutPlan],
        image_paths: dict[str, str | Path],
        output_dir: Path,
        warnings: list[str],
        render_paths: list[str],
        presentation_id: UUID | None,
    ) -> dict:
        """VQ-007: allowlisted critic→scene patch loop (soft-fail internally)."""
        from archium.application.artifact_policy_service import (
            ArtifactMutationOperation,
            save_render_scene,
        )

        settings = self._runtime.settings
        max_rounds = int(getattr(settings, "visual_critic_refinement_max_rounds", 1))
        max_actions = int(
            getattr(settings, "visual_critic_refinement_max_actions_per_page", 3)
        )
        scenes = []
        for plan in plans:
            scene = self._runtime.render_scenes.get_by_layout_plan(plan.id)
            if scene is None:
                listed = self._runtime.render_scenes.list_by_slide(plan.slide_id)
                scene = listed[0] if listed else None
            if scene is not None:
                scenes.append(scene)
        if not scenes:
            warnings.append("VQ-007 refinement skipped: no RenderScenes persisted yet.")
            return {"total_applied": 0, "pages_touched": 0, "notes": ["no_scenes"]}

        result = self._runtime.critic_refinement_service.refine_deck(
            scenes=scenes,
            plans=plans,
            image_paths=image_paths,
            max_rounds=max_rounds,
            max_actions_per_page=max_actions,
            presentation_id=presentation_id,
        )
        for page in result.page_results:
            if page.applied_count <= 0:
                continue
            save_render_scene(
                self._runtime.render_scenes,
                page.scene,
                operation=ArtifactMutationOperation.OVERWRITE_CANONICAL,
                entrypoint="visual_critic.refinement",
            )
        payload = result.model_dump(mode="json", exclude={"page_results"})
        payload["page_summaries"] = [
            {
                "slide_id": str(page.scene.slide_id),
                "applied_count": page.applied_count,
                "stopped_reason": page.stopped_reason,
                "actions": [
                    action.model_dump(mode="json")
                    for round_ in page.rounds
                    for action in round_.applied
                ],
            }
            for page in result.page_results
            if page.applied_count
        ]
        path = output_dir / "visual_critic_refinement_report.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        render_paths.append(str(path))
        if result.total_applied:
            warnings.append(
                f"VQ-007 refinement applied {result.total_applied} patch(es) "
                f"across {result.pages_touched} page(s)"
            )
        return payload

    def repair_render_scenes(self, state: VisualWorkflowState) -> VisualWorkflowState:
        """Compile RenderScenes from layout plans and run semantic repair loop."""
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_SCENE_REPAIR.value
        if state.get("errors"):
            return {"current_step": step}

        if not bool(getattr(self._runtime.settings, "scene_repair_enabled", True)):
            return {
                "current_step": step,
                "scene_repair_report": None,
                "warnings": ["Scene repair skipped: scene_repair_enabled=false"],
            }

        design = effective_design_from_state(state)
        slides = list(state.get("slides") or [])
        if design is None or not slides:
            return {
                "current_step": step,
                "warnings": ["Scene repair skipped: missing design system or slides."],
            }

        plans: list[LayoutPlan] = []
        for plan_id in state.get("layout_plan_ids", []):
            plan = self._runtime.layout_plans.get(UUID(plan_id))
            if plan is not None:
                plans.append(plan)
        if not plans:
            return {
                "current_step": step,
                "warnings": ["Scene repair skipped: no layout plans."],
            }

        output_dir = Path(state.get("output_dir") or ".")
        output_dir.mkdir(parents=True, exist_ok=True)
        max_rounds = int(getattr(self._runtime.settings, "scene_repair_max_rounds", 2))
        brief = state.get("brief")
        title = brief.title if brief is not None else "Archium Visual Composition"

        try:
            result = self._runtime.scene_repair_workflow_service.repair_and_persist(
                presentation_id=UUID(state["presentation_id"]),
                project_id=UUID(state["project_id"]),
                slides=slides,
                plans=plans,
                design_system=design,
                output_dir=output_dir,
                max_rounds=max_rounds,
                export_scene_pptx=bool(state.get("export_pptx", False)),
                deck_title=title,
            )
        except Exception as exc:  # noqa: BLE001 — soft-fail like critique
            logger.warning("repair_render_scenes failed (non-fatal): %s", exc)
            return {
                "current_step": step,
                "warnings": [f"Scene repair skipped: {exc}"],
            }

        warnings: list[str] = list(result.warnings)
        render_paths = list(state.get("render_paths") or [])
        render_paths.extend(result.scene_paths)
        formal_pptx_path: str | None = None
        if result.scene_pptx_path:
            formal_pptx_path = result.scene_pptx_path
            render_paths.append(formal_pptx_path)
            if bool(getattr(self._runtime.settings, "visual_pptx_screenshots_enabled", True)):
                from archium.infrastructure.renderers.pptx_screenshot import (
                    export_pptx_slide_pngs,
                )

                preview_dir = output_dir / "slide_previews"
                pngs = export_pptx_slide_pngs(Path(formal_pptx_path), preview_dir)
                if pngs:
                    for png in pngs:
                        render_paths.append(str(png))
                else:
                    warnings.append(
                        "PPTX screenshots skipped (LibreOffice/pdftoppm unavailable or failed)."
                    )

        report = {
            "scene_count": len(result.scenes),
            "repair_actions": result.repair_actions,
            "repair_rounds": result.repair_rounds,
            "remaining_issue_count": result.remaining_issue_count,
            "scene_paths": result.scene_paths,
            "formal_pptx_path": formal_pptx_path,
            "scene_pptx_path": formal_pptx_path,
        }
        if not result.scenes and plans:
            warnings.append(f"Scene repair produced 0 scenes from {len(plans)} layout plan(s)")
        if result.repair_actions:
            warnings.append(
                f"Scene repair applied {result.repair_actions} patch(es) "
                f"in {result.repair_rounds} round(s)"
            )
        if result.remaining_issue_count:
            warnings.append(f"Scene repair left {result.remaining_issue_count} repairable issue(s)")

        report_path = output_dir / "scene_repair_report.json"
        report_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        render_paths.append(str(report_path))

        next_state: VisualWorkflowState = {
            "scene_repair_report": report,
            "render_paths": render_paths,
            "warnings": warnings,
            "current_step": step,
        }
        if formal_pptx_path is not None:
            next_state["formal_pptx_path"] = formal_pptx_path
            next_state["scene_pptx_path"] = formal_pptx_path
        merged = cast(VisualWorkflowState, {**state, **next_state})
        self._persist(merged)
        logger.info(
            "Scene repair complete: scenes=%s actions=%s rounds=%s",
            len(result.scenes),
            result.repair_actions,
            result.repair_rounds,
        )
        return merged

    @staticmethod
    def _map_slide_preview_pngs(
        plans: list[LayoutPlan], render_paths: list[str]
    ) -> dict[str, str | Path]:
        """Map layout_plan_id → slide preview PNG from formal Scene PPTX export."""
        previews = sorted(
            [
                Path(raw)
                for raw in render_paths
                if str(raw).lower().endswith(".png")
                and "slide_preview" in str(raw).replace("\\", "/").lower()
                and Path(raw).is_file()
            ],
            key=lambda path: path.name,
        )
        if not previews:
            # Fallback: any slide_XX.png under render_paths.
            previews = sorted(
                [
                    Path(raw)
                    for raw in render_paths
                    if Path(raw).name.lower().startswith("slide_")
                    and Path(raw).suffix.lower() == ".png"
                    and Path(raw).is_file()
                ],
                key=lambda path: path.name,
            )
        mapping: dict[str, str | Path] = {}
        for plan, png in zip(plans, previews, strict=False):
            mapping[str(plan.id)] = png
            mapping[str(plan.slide_id)] = png
        return mapping

    def finalize(self, state: VisualWorkflowState) -> VisualWorkflowState:
        logger = self._logger(state)
        step = VisualWorkflowStep.VISUAL_FINALIZE.value
        errors = list(state.get("errors", []))
        status = WorkflowStatus.FAILED if errors else WorkflowStatus.COMPLETED
        next_state: VisualWorkflowState = {
            "current_step": step,
            "review_gate": None,
        }
        merged = cast(VisualWorkflowState, {**state, **next_state})
        self._persist(merged, status=status)
        logger.info("Visual workflow finalized with status=%s", status.value)
        return next_state
