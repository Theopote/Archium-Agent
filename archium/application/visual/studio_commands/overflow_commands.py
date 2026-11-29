"""Fix-overflow Studio command handlers."""

from __future__ import annotations

from uuid import UUID

from archium.application.visual.scene_repair_service import SceneRepairService
from archium.application.visual.scene_semantic_qa_service import run_scene_semantic_qa
from archium.application.visual.studio_commands.types import (
    CommandExecutionResult,
    StudioExecutionContext,
    _issue,
    node_content_locked,
)
from archium.domain.slide_semantic_qa import SlideSemanticFinding
from archium.domain.visual.render_scene import (
    DrawingNode,
    ImageNode,
    RenderScene,
    TextNode,
)
from archium.domain.visual.scene_qa import SceneSemanticCheckCode
from archium.domain.visual.scene_repair import SceneRepairAction, SceneRepairApplyMode
from archium.domain.visual.studio_command import (
    FixOverflowCommand,
    ScenePatchAction,
    build_patch_action,
)


class OverflowStudioCommands:
    """Fix-overflow Studio command handlers."""

    _scene_repair: SceneRepairService

    def _execute_fix_overflow(
        self,
        scene: RenderScene,
        command: FixOverflowCommand,
        context: StudioExecutionContext,
        base_hash: str,
    ) -> CommandExecutionResult:
        qa_report = run_scene_semantic_qa(
            context.presentation_id,
            [scene],
            slide_orders={scene.slide_id: context.slide_order},
        )
        overflow_findings = [
            finding
            for finding in qa_report.findings
            if finding.check_code == SceneSemanticCheckCode.TEXT_OVERFLOW
        ]

        target_ids = _resolve_target_node_ids(command)
        if target_ids:
            overflow_findings = [
                finding
                for finding in overflow_findings
                if any(node_id in target_ids for node_id in (finding.evidence_refs or []))
            ]

        if not overflow_findings:
            return CommandExecutionResult(
                success=True,
                base_scene_hash=base_hash,
                candidate_scene=scene.model_copy(deep=True),
            )

        repairable, skipped = _partition_locked_overflow(scene, overflow_findings)
        if not repairable:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                skipped_actions=tuple(skipped),
                issues=(
                    _issue(
                        code="STUDIO.NODE_LOCKED",
                        message="all overflow nodes are locked for content edits",
                        evidence=list(target_ids) if target_ids else [],
                    ),
                ),
            )

        repair_result = self._scene_repair.repair_scene(
            scene,
            repairable,
            apply_mode=SceneRepairApplyMode.ALL_REPAIRABLE,
        )
        applied = [
            _patch_from_repair_action(
                action,
                base_scene=scene,
                repaired_scene=repair_result.scene,
                base_scene_hash=base_hash,
                command_id=command.command_id,
            )
            for action in repair_result.actions
        ]
        return CommandExecutionResult(
            success=bool(applied) or not repairable,
            base_scene_hash=base_hash,
            candidate_scene=repair_result.scene,
            applied_actions=tuple(applied),
            skipped_actions=tuple(skipped),
        )


def _resolve_target_node_ids(command: FixOverflowCommand) -> set[str]:
    if command.node_ids:
        return set(command.node_ids)
    if command.target_node_ids:
        return set(command.target_node_ids)
    return set()


def _partition_locked_overflow(
    scene: RenderScene,
    findings: list[SlideSemanticFinding],
) -> tuple[list[SlideSemanticFinding], list[str]]:
    repairable: list[SlideSemanticFinding] = []
    skipped: list[str] = []
    for finding in findings:
        locked_nodes = [
            node_id
            for node_id in (finding.evidence_refs or [])
            if _is_locked_text_node(scene, node_id)
        ]
        if locked_nodes and len(locked_nodes) == len(finding.evidence_refs or []):
            for node_id in locked_nodes:
                skipped.append(f"fix_overflow:{node_id}:locked")
            continue
        repairable.append(finding)
    return repairable, skipped


def _is_locked_text_node(scene: RenderScene, node_id: str) -> bool:
    node = scene.node_by_id(node_id)
    if not isinstance(node, TextNode):
        return False
    return node_content_locked(node)


def _patch_from_repair_action(
    action: SceneRepairAction,
    *,
    base_scene: RenderScene,
    repaired_scene: RenderScene,
    base_scene_hash: str,
    command_id: UUID | None = None,
) -> ScenePatchAction:
    before_node = base_scene.node_by_id(action.node_id)
    after_node = repaired_scene.node_by_id(action.node_id)
    before_value: str | None = None
    after_value: str | None = None
    before_payload: dict[str, object] = {}
    after_payload: dict[str, object] = {}

    if action.action_type == "shorten_text":
        if isinstance(before_node, TextNode):
            before_value = before_node.text
        if isinstance(after_node, TextNode):
            after_value = after_node.text
    elif action.action_type == "set_overflow_shrink":
        if isinstance(before_node, TextNode):
            before_value = before_node.overflow_policy
        after_value = "shrink"
    elif action.action_type == "bump_font_size":
        if isinstance(before_node, TextNode):
            before_value = str(before_node.font_size)
        if isinstance(after_node, TextNode):
            after_value = str(after_node.font_size)
    elif action.action_type == "set_fit_mode_contain":
        if isinstance(before_node, (DrawingNode, ImageNode)):
            before_value = before_node.fit_mode
        after_value = "contain"
    else:
        after_value = action.reason

    return build_patch_action(
        repaired_scene,
        base_scene_hash=base_scene_hash,
        command_id=command_id,
        node_id=action.node_id,
        action_type=action.action_type,
        property_name=_property_for_repair_action(action.action_type),
        before_value=before_value,
        after_value=after_value,
        before_payload=before_payload,
        after_payload=after_payload,
        reason=action.reason,
    )


def _property_for_repair_action(action_type: str) -> str:
    if action_type == "shorten_text":
        return "text"
    if action_type == "set_overflow_shrink":
        return "overflow_policy"
    if action_type == "bump_font_size":
        return "font_size"
    if action_type == "set_fit_mode_contain":
        return "fit_mode"
    return ""

