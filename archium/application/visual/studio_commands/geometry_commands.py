"""Move / resize / align / reorder / delete / duplicate handlers."""

from __future__ import annotations

from typing import cast

from archium.application.visual.scene_geometry import (
    _Box,
    align_nodes,
    geometry_token,
    page_box,
    reorder_node_z_index,
)
from archium.application.visual.studio_commands.types import (
    CommandExecutionResult,
    _issue,
    _locked_result,
    _node_not_found,
    node_geometry_locked,
)
from archium.domain.visual.page_quality import IssueSeverity
from archium.domain.visual.render_scene import (
    BaseRenderNode,
    FreeformNode,
    GroupNode,
    RenderNode,
    RenderScene,
    group_children,
    move_freeform_to,
    refresh_connectors_for_nodes,
    remap_freeform_points_to_bbox,
    resize_freeform_to,
    translate_freeform_points,
)
from archium.domain.visual.studio_command import (
    AlignNodesCommand,
    DeleteNodeCommand,
    DuplicateNodesCommand,
    MoveNodeCommand,
    MoveNodesCommand,
    ReorderNodeCommand,
    ResizeNodeCommand,
    ScenePatchAction,
    build_patch_action,
)


class GeometryStudioCommands:
    """Move / resize / align / reorder / delete / duplicate handlers."""

    def _execute_move_node(
        self,
        scene: RenderScene,
        command: MoveNodeCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if node_geometry_locked(node):
            return _locked_result(
                base_hash=base_hash,
                command_type="move_node",
                node_id=command.node_id,
                lock_kind="geometry",
            )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert target is not None
        before_token = geometry_token(target)
        dx = command.x - target.x
        dy = command.y - target.y
        if isinstance(target, FreeformNode):
            move_freeform_to(target, x=command.x, y=command.y)
        else:
            target.x = command.x
            target.y = command.y
        actions: list[ScenePatchAction] = [
            build_patch_action(
                scene,
                base_scene_hash=base_hash,
                command_id=command.command_id,
                node_id=command.node_id,
                action_type="move_node",
                property_name="geometry",
                before_value=before_token,
                after_value=geometry_token(target),
                reason=command.reason or "move node",
            )
        ]
        if isinstance(target, GroupNode) and (dx != 0 or dy != 0):
            for child in group_children(patched, target):
                if node_geometry_locked(child):
                    return _locked_result(
                        base_hash=base_hash,
                        command_type="move_node",
                        node_id=child.id,
                        lock_kind="geometry",
                    )
                child_before = geometry_token(child)
                if isinstance(child, FreeformNode):
                    translate_freeform_points(child, dx=dx, dy=dy)
                else:
                    child.x += dx
                    child.y += dy
                actions.append(
                    build_patch_action(
                        scene,
                        base_scene_hash=base_hash,
                        command_id=command.command_id,
                        node_id=child.id,
                        action_type="move_node",
                        property_name="geometry",
                        before_value=child_before,
                        after_value=geometry_token(child),
                        reason=command.reason or "move group child",
                    )
                )
        moved_ids = {command.node_id}
        if isinstance(target, GroupNode):
            moved_ids.update(child.id for child in group_children(patched, target))
        for connector_id in refresh_connectors_for_nodes(patched, moved_ids):
            connector = patched.node_by_id(connector_id)
            if connector is None:
                continue
            actions.append(
                build_patch_action(
                    scene,
                    base_scene_hash=base_hash,
                    command_id=command.command_id,
                    node_id=connector_id,
                    action_type="refresh_connector",
                    property_name="geometry",
                    before_value=None,
                    after_value=geometry_token(connector),
                    reason=command.reason or "refresh connector after move",
                )
            )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=tuple(actions),
        )

    def _execute_move_nodes(
        self,
        scene: RenderScene,
        command: MoveNodesCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        patched = scene.model_copy(deep=True)
        actions: list[ScenePatchAction] = []
        moved_ids: set[str] = set()
        for move in command.moves:
            node = patched.node_by_id(move.node_id)
            if node is None:
                return _node_not_found(base_hash, move.node_id)
            if node_geometry_locked(node):
                return _locked_result(
                    base_hash=base_hash,
                    command_type="move_nodes",
                    node_id=move.node_id,
                    lock_kind="geometry",
                )
            before_token = geometry_token(node)
            if isinstance(node, FreeformNode):
                move_freeform_to(node, x=move.x, y=move.y)
            else:
                node.x = move.x
                node.y = move.y
            moved_ids.add(move.node_id)
            actions.append(
                build_patch_action(
                    scene,
                    base_scene_hash=base_hash,
                    command_id=command.command_id,
                    node_id=move.node_id,
                    action_type="move_nodes",
                    property_name="geometry",
                    before_value=before_token,
                    after_value=geometry_token(node),
                    reason=command.reason or "move nodes",
                )
            )
        for connector_id in refresh_connectors_for_nodes(patched, moved_ids):
            connector = patched.node_by_id(connector_id)
            if connector is None:
                continue
            actions.append(
                build_patch_action(
                    scene,
                    base_scene_hash=base_hash,
                    command_id=command.command_id,
                    node_id=connector_id,
                    action_type="refresh_connector",
                    property_name="geometry",
                    before_value=None,
                    after_value=geometry_token(connector),
                    reason=command.reason or "refresh connector after move",
                )
            )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=tuple(actions),
        )

    def _execute_resize_node(
        self,
        scene: RenderScene,
        command: ResizeNodeCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if node_geometry_locked(node):
            return _locked_result(
                base_hash=base_hash,
                command_type="resize_node",
                node_id=command.node_id,
                lock_kind="geometry",
            )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert target is not None
        before_token = geometry_token(target)
        width = command.width
        height = command.height
        if command.preserve_aspect_ratio and target.width > 0 and target.height > 0:
            aspect = target.width / target.height
            if width / max(height, 1e-6) > aspect:
                width = height * aspect
            else:
                height = width / aspect

        actions: list[ScenePatchAction] = []
        if isinstance(target, GroupNode):
            # V1: uniform scale only — use the dominant axis scale factor.
            old_w = max(target.width, 1e-6)
            old_h = max(target.height, 1e-6)
            scale = min(width / old_w, height / old_h)
            origin_x = target.x
            origin_y = target.y
            for child in group_children(patched, target):
                if node_geometry_locked(child):
                    return _locked_result(
                        base_hash=base_hash,
                        command_type="resize_node",
                        node_id=child.id,
                        lock_kind="geometry",
                    )
                child_before = geometry_token(child)
                if isinstance(child, FreeformNode):
                    rel_x = child.x - origin_x
                    rel_y = child.y - origin_y
                    resize_freeform_to(
                        child,
                        x=command.x + rel_x * scale,
                        y=command.y + rel_y * scale,
                        width=max(child.width * scale, 0.05),
                        height=max(child.height * scale, 0.05),
                    )
                else:
                    rel_x = child.x - origin_x
                    rel_y = child.y - origin_y
                    child.x = command.x + rel_x * scale
                    child.y = command.y + rel_y * scale
                    child.width = max(child.width * scale, 0.05)
                    child.height = max(child.height * scale, 0.05)
                actions.append(
                    build_patch_action(
                        scene,
                        base_scene_hash=base_hash,
                        command_id=command.command_id,
                        node_id=child.id,
                        action_type="resize_node",
                        property_name="geometry",
                        before_value=child_before,
                        after_value=geometry_token(child),
                        reason=command.reason or "resize group child",
                    )
                )
            target.x = command.x
            target.y = command.y
            target.width = max(old_w * scale, 0.05)
            target.height = max(old_h * scale, 0.05)
        elif isinstance(target, FreeformNode):
            resize_freeform_to(
                target,
                x=command.x,
                y=command.y,
                width=width,
                height=height,
            )
        else:
            target.x = command.x
            target.y = command.y
            target.width = width
            target.height = height

        actions.insert(
            0,
            build_patch_action(
                scene,
                base_scene_hash=base_hash,
                command_id=command.command_id,
                node_id=command.node_id,
                action_type="resize_node",
                property_name="geometry",
                before_value=before_token,
                after_value=geometry_token(target),
                reason=command.reason or "resize node",
            ),
        )
        resized_ids = {command.node_id}
        if isinstance(target, GroupNode):
            resized_ids.update(child.id for child in group_children(patched, target))
        for connector_id in refresh_connectors_for_nodes(patched, resized_ids):
            connector = patched.node_by_id(connector_id)
            if connector is None:
                continue
            actions.append(
                build_patch_action(
                    scene,
                    base_scene_hash=base_hash,
                    command_id=command.command_id,
                    node_id=connector_id,
                    action_type="refresh_connector",
                    property_name="geometry",
                    before_value=None,
                    after_value=geometry_token(connector),
                    reason=command.reason or "refresh connector after resize",
                )
            )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=tuple(actions),
        )

    def _execute_delete_node(
        self,
        scene: RenderScene,
        command: DeleteNodeCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if node_geometry_locked(node):
            return _locked_result(
                base_hash=base_hash,
                command_type="delete_node",
                node_id=command.node_id,
                lock_kind="geometry",
            )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert target is not None
        before_visible = str(target.visible)
        target.visible = False
        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="delete_node",
            property_name="visible",
            before_value=before_visible,
            after_value="false",
            reason=command.reason or "delete node",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_duplicate_nodes(
        self,
        scene: RenderScene,
        command: DuplicateNodesCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        from uuid import uuid4

        patched = scene.model_copy(deep=True)
        actions: list[ScenePatchAction] = []
        max_z = max((node.z_index for node in patched.nodes), default=0)
        explicit_ids = list(command.new_node_ids)
        for index, node_id in enumerate(command.node_ids):
            source = patched.node_by_id(node_id)
            if source is None:
                return _node_not_found(base_hash, node_id)
            if node_geometry_locked(source):
                return _locked_result(
                    base_hash=base_hash,
                    command_type="duplicate_nodes",
                    node_id=node_id,
                    lock_kind="geometry",
                )
            if index < len(explicit_ids) and explicit_ids[index].strip():
                new_id = explicit_ids[index].strip()
            else:
                new_id = f"{source.id}__dup_{uuid4().hex[:8]}"
            if len(new_id) > 100:
                new_id = f"dup_{uuid4().hex[:12]}"
            if patched.node_by_id(new_id) is not None:
                return CommandExecutionResult(
                    success=False,
                    base_scene_hash=base_hash,
                    issues=(
                        _issue(
                            code="STUDIO.DUPLICATE_ID_COLLISION",
                            message=f"duplicate node id already exists: {new_id}",
                            severity=IssueSeverity.BLOCKER,
                        ),
                    ),
                )
            max_z += 1
            cloned = _clone_render_node(
                source,
                new_id=new_id,
                offset_x=command.offset_x,
                offset_y=command.offset_y,
                z_index=max_z,
                page_width=scene.page_width,
                page_height=scene.page_height,
            )
            patched.nodes = list(patched.nodes) + [cloned]
            actions.append(
                build_patch_action(
                    scene,
                    base_scene_hash=base_hash,
                    command_id=command.command_id,
                    node_id=new_id,
                    action_type="insert_node",
                    property_name="nodes",
                    before_value=None,
                    after_value=new_id,
                    after_payload=cloned.model_dump(mode="json"),
                    reason=command.reason or f"duplicate {node_id}",
                )
            )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=tuple(actions),
        )

    def _execute_align_nodes(
        self,
        scene: RenderScene,
        command: AlignNodesCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        patched = scene.model_copy(deep=True)
        nodes = [patched.node_by_id(node_id) for node_id in command.node_ids]
        resolved = [node for node in nodes if node is not None]
        if not resolved:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.NODE_NOT_FOUND",
                        message="no alignable nodes found",
                        evidence=list(command.node_ids),
                    ),
                ),
            )

        locked = [node.id for node in resolved if node_geometry_locked(node)]
        if locked:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                skipped_actions=tuple(f"align_nodes:{node_id}:locked" for node_id in locked),
                issues=(
                    _issue(
                        code="STUDIO.NODE_LOCKED",
                        message="one or more nodes are locked for geometry edits",
                        evidence=locked,
                    ),
                ),
            )

        before_tokens = {node.id: geometry_token(node) for node in resolved}
        before_bboxes = {
            node.id: (node.x, node.y, node.width, node.height)
            for node in resolved
            if isinstance(node, FreeformNode)
        }
        align_reference: BaseRenderNode | _Box | None = None
        if command.reference_node_id:
            align_reference = patched.node_by_id(command.reference_node_id)
        elif len(resolved) == 1:
            align_reference = page_box(patched.page_width, patched.page_height)
        updates = align_nodes(
            cast(list[BaseRenderNode], resolved),
            command.alignment,
            reference=align_reference,
        )
        if not updates:
            return CommandExecutionResult(
                success=True,
                base_scene_hash=base_hash,
                candidate_scene=patched,
            )

        actions: list[ScenePatchAction] = []
        for node_id, after_token in updates.items():
            node = patched.node_by_id(node_id)
            if isinstance(node, FreeformNode) and node_id in before_bboxes:
                old_x, old_y, old_w, old_h = before_bboxes[node_id]
                remap_freeform_points_to_bbox(
                    node,
                    old_x=old_x,
                    old_y=old_y,
                    old_width=old_w,
                    old_height=old_h,
                )
                after_token = geometry_token(node)
            actions.append(
                build_patch_action(
                    scene,
                    base_scene_hash=base_hash,
                    command_id=command.command_id,
                    node_id=node_id,
                    action_type="align_nodes",
                    property_name="geometry",
                    before_value=before_tokens[node_id],
                    after_value=after_token,
                    reason=command.reason or f"align {command.alignment}",
                )
            )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=tuple(actions),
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


def _clone_render_node(
    source: RenderNode,
    *,
    new_id: str,
    offset_x: float,
    offset_y: float,
    z_index: int,
    page_width: float,
    page_height: float,
) -> RenderNode:
    """Deep-clone a node with new identity, unlocked, offset within page bounds."""
    cloned = source.model_copy(deep=True)
    updates: dict[str, object] = {
        "id": new_id,
        "source_layout_element_id": new_id,
        "z_index": z_index,
        "locked": False,
        "lock_scopes": [],
        "visible": True,
    }
    width = max(float(source.width), 0.05)
    height = max(float(source.height), 0.05)
    max_x = max(page_width - width, 0.0)
    max_y = max(page_height - height, 0.0)
    updates["x"] = min(max(float(source.x) + offset_x, 0.0), max_x)
    updates["y"] = min(max(float(source.y) + offset_y, 0.0), max_y)
    cloned = cloned.model_copy(update=updates)
    if isinstance(cloned, FreeformNode):
        dx = float(cloned.x) - float(source.x)
        dy = float(cloned.y) - float(source.y)
        # model_copy kept source absolute points; shift to the new bbox origin.
        translate_freeform_points(cloned, dx=dx, dy=dy)
    return cloned

