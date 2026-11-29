"""Text / style / lock Studio command handlers."""

from __future__ import annotations

from archium.application.visual.scene_geometry import (
    reorder_node_z_index,
)
from archium.application.visual.studio_commands.types import (
    CommandExecutionResult,
    _issue,
    _node_not_found,
    node_content_locked,
)
from archium.domain.visual.render_scene import (
    GradientFill,
    ImageNode,
    RenderScene,
    ShapeNode,
    TextNode,
    TextRun,
    bottom_fade_gradient,
    replace_text_node_content,
    set_text_node_runs,
)
from archium.domain.visual.studio_command import (
    ReorderNodeCommand,
    RewriteTextCommand,
    SetGradientFillCommand,
    SetNodeLockCommand,
    SetNodeVisibilityCommand,
    SetTextRunsCommand,
    UpdateNodeStyleCommand,
    build_patch_action,
)


class TextStudioCommands:
    """Text / style / lock Studio command handlers."""

    def _execute_rewrite_text(
        self,
        scene: RenderScene,
        command: RewriteTextCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.NODE_NOT_FOUND",
                        message=f"node `{command.node_id}` not found",
                        evidence=[command.node_id],
                    ),
                ),
            )
        if not isinstance(node, TextNode):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.NODE_NOT_TEXT",
                        message=f"node `{command.node_id}` is not a text node",
                        evidence=[command.node_id],
                    ),
                ),
            )
        if node_content_locked(node):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                skipped_actions=(f"rewrite_text:{command.node_id}:locked",),
                issues=(
                    _issue(
                        code="STUDIO.NODE_LOCKED",
                        message=f"node `{command.node_id}` is locked for content edits",
                        evidence=[command.node_id],
                    ),
                ),
            )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert isinstance(target, TextNode)
        before_text = target.text
        replace_text_node_content(target, command.new_text)

        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="rewrite_text",
            property_name="text",
            before_value=before_text,
            after_value=command.new_text,
            reason=command.reason or "rewrite text content",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_set_node_lock(
        self,
        scene: RenderScene,
        command: SetNodeLockCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert target is not None

        before_locked = target.locked
        before_scopes = ",".join(target.lock_scopes)
        target.locked = command.locked
        target.lock_scopes = list(command.lock_scopes)

        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="set_node_lock",
            property_name="lock",
            before_value=f"{before_locked}:{before_scopes}",
            after_value=f"{target.locked}:{','.join(target.lock_scopes)}",
            before_payload={"locked": before_locked, "lock_scopes": list(node.lock_scopes)},
            after_payload={"locked": target.locked, "lock_scopes": list(target.lock_scopes)},
            reason=command.reason or ("lock node" if command.locked else "unlock node"),
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_set_node_visibility(
        self,
        scene: RenderScene,
        command: SetNodeVisibilityCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert target is not None

        before_visible = target.visible
        target.visible = command.visible

        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="set_node_visibility",
            property_name="visible",
            before_value=str(before_visible).lower(),
            after_value=str(target.visible).lower(),
            before_payload={"visible": before_visible},
            after_payload={"visible": target.visible},
            reason=command.reason or ("show node" if command.visible else "hide node"),
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_reorder_node(
        self,
        scene: RenderScene,
        command: ReorderNodeCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert target is not None
        before_z = str(target.z_index)
        target.z_index = reorder_node_z_index(patched, target, command.direction)
        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="reorder_node",
            property_name="z_index",
            before_value=before_z,
            after_value=str(target.z_index),
            reason=command.reason or f"reorder {command.direction}",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_update_node_style(
        self,
        scene: RenderScene,
        command: UpdateNodeStyleCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if command.color is None and command.font_size is None and command.fill_color is None:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.STYLE_EMPTY",
                        message="update_node_style requires color, font_size, or fill_color",
                        evidence=[command.node_id],
                    ),
                ),
            )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert target is not None
        before: dict[str, object] = {}
        after: dict[str, object] = {}

        if isinstance(target, TextNode):
            if command.color is not None:
                before["color"] = target.color
                target.color = command.color
                after["color"] = target.color
                for run in target.runs:
                    run.color = command.color
            if command.font_size is not None:
                before["font_size"] = target.font_size
                target.font_size = command.font_size
                after["font_size"] = target.font_size
                for run in target.runs:
                    run.font_size = command.font_size
        elif isinstance(target, ShapeNode):
            if command.fill_color is not None or command.color is not None:
                fill = command.fill_color or command.color
                before["fill_color"] = target.fill_color
                target.fill_color = fill
                after["fill_color"] = target.fill_color
        else:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.STYLE_UNSUPPORTED_NODE",
                        message=f"node `{command.node_id}` does not support style updates",
                        evidence=[command.node_id],
                    ),
                ),
            )

        if not after:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.STYLE_NO_CHANGE",
                        message=f"no applicable style fields for node `{command.node_id}`",
                        evidence=[command.node_id],
                    ),
                ),
            )

        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="update_node_style",
            property_name="style",
            before_value=str(before),
            after_value=str(after),
            before_payload=before,
            after_payload=after,
            reason=command.reason or "update node style",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_set_text_runs(
        self,
        scene: RenderScene,
        command: SetTextRunsCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if not isinstance(node, TextNode):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.TEXT_RUNS_NOT_TEXT",
                        message=f"node `{command.node_id}` is not a TextNode",
                        evidence=[command.node_id],
                    ),
                ),
            )
        if node_content_locked(node):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.CONTENT_LOCKED",
                        message=f"node `{command.node_id}` content is locked",
                        evidence=[command.node_id],
                    ),
                ),
                skipped_actions=(f"set_text_runs:{command.node_id}:locked",),
            )

        try:
            parsed = [TextRun.model_validate(item) for item in command.runs]
        except Exception as exc:  # noqa: BLE001 — surface as studio issue
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.TEXT_RUNS_INVALID",
                        message=f"invalid text runs: {exc}",
                        evidence=[command.node_id],
                    ),
                ),
            )
        if not any(run.text for run in parsed):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.TEXT_RUNS_EMPTY",
                        message="set_text_runs requires at least one non-empty run text",
                        evidence=[command.node_id],
                    ),
                ),
            )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert isinstance(target, TextNode)
        before_payload = {
            "text": target.text,
            "runs": [run.model_dump(mode="json") for run in target.runs],
        }
        set_text_node_runs(target, parsed)
        after_payload = {
            "text": target.text,
            "runs": [run.model_dump(mode="json") for run in target.runs],
        }
        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="set_text_runs",
            property_name="runs",
            before_value=before_payload["text"],
            after_value=after_payload["text"],
            before_payload=before_payload,
            after_payload=after_payload,
            reason=command.reason or "set text runs",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_set_gradient_fill(
        self,
        scene: RenderScene,
        command: SetGradientFillCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if not isinstance(node, (ShapeNode, ImageNode)):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.GRADIENT_UNSUPPORTED_NODE",
                        message=f"node `{command.node_id}` does not support gradient fill",
                        evidence=[command.node_id],
                    ),
                ),
            )

        next_fill: GradientFill | None = None
        if command.bottom_fade and command.fill is None:
            next_fill = bottom_fade_gradient()
        elif command.fill is not None:
            try:
                next_fill = GradientFill.model_validate(command.fill)
            except Exception as exc:  # noqa: BLE001
                return CommandExecutionResult(
                    success=False,
                    base_scene_hash=base_hash,
                    issues=(
                        _issue(
                            code="STUDIO.GRADIENT_INVALID",
                            message=f"invalid gradient fill: {exc}",
                            evidence=[command.node_id],
                        ),
                    ),
                )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert isinstance(target, (ShapeNode, ImageNode))
        before_payload = target.fill.model_dump(mode="json") if target.fill else None
        target.fill = next_fill
        if isinstance(target, ImageNode) and next_fill is not None and not target.image_mask:
            target.image_mask = "gradient_fade"
        after_payload = next_fill.model_dump(mode="json") if next_fill else None
        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="set_gradient_fill",
            property_name="fill",
            before_value=str(before_payload),
            after_value=str(after_payload),
            before_payload=before_payload or {},
            after_payload=after_payload or {},
            reason=command.reason or "set gradient fill",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

