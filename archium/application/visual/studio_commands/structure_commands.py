"""Connector / freeform / silhouette / group handlers."""

from __future__ import annotations

from archium.application.visual.studio_commands.types import (
    CommandExecutionResult,
    _issue,
    _locked_result,
    _node_not_found,
    node_geometry_locked,
)
from archium.domain.visual.render_scene import (
    BaseRenderNode,
    ConnectorEndpoint,
    ConnectorNode,
    FreeformNode,
    GroupNode,
    ImageNode,
    RenderScene,
    compute_group_bounds,
    freeform_preset_points,
    refresh_connector_geometry,
    refresh_freeform_geometry,
    silhouette_overlay_frame,
)
from archium.domain.visual.studio_command import (
    ApplySilhouetteMaskCommand,
    ConnectNodesCommand,
    CreateFreeformCommand,
    GroupNodesCommand,
    ScenePatchAction,
    UngroupNodesCommand,
    build_patch_action,
)


class StructureStudioCommands:
    """Connector / freeform / silhouette / group handlers."""

    def _execute_connect_nodes(
        self,
        scene: RenderScene,
        command: ConnectNodesCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        from uuid import uuid4

        if command.start_node_id == command.end_node_id:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.CONNECTOR_SAME_ENDPOINT",
                        message="connect_nodes requires two distinct nodes",
                        evidence=[command.start_node_id],
                    ),
                ),
            )
        start = scene.node_by_id(command.start_node_id)
        end = scene.node_by_id(command.end_node_id)
        if start is None:
            return _node_not_found(base_hash, command.start_node_id)
        if end is None:
            return _node_not_found(base_hash, command.end_node_id)
        if isinstance(start, ConnectorNode) or isinstance(end, ConnectorNode):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.CONNECTOR_TARGET_CONNECTOR",
                        message="cannot connect to another connector",
                        evidence=[command.start_node_id, command.end_node_id],
                    ),
                ),
            )

        explicit = (command.connector_id or "").strip()
        connector_id = explicit or f"cxn_{uuid4().hex[:10]}"
        if scene.node_by_id(connector_id) is not None:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.CONNECTOR_ID_COLLISION",
                        message=f"connector id already exists: {connector_id}",
                        evidence=[connector_id],
                    ),
                ),
            )

        patched = scene.model_copy(deep=True)
        max_z = max((node.z_index for node in patched.nodes), default=0)
        connector = ConnectorNode(
            id=connector_id,
            x=0.05,
            y=0.05,
            width=0.05,
            height=0.05,
            z_index=max_z + 1,
            start=ConnectorEndpoint(
                node_id=command.start_node_id,
                anchor=command.start_anchor,
            ),
            end=ConnectorEndpoint(
                node_id=command.end_node_id,
                anchor=command.end_anchor,
            ),
            routing=command.routing,
            stroke_color=command.stroke_color,
            stroke_width=command.stroke_width,
            arrow_start=command.arrow_start,
            arrow_end=command.arrow_end,
            label=command.label,
            semantic_role="connector",
            source_layout_element_id=connector_id,
        )
        patched.nodes = list(patched.nodes) + [connector]
        if not refresh_connector_geometry(patched, connector):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.CONNECTOR_UNRESOLVED",
                        message="could not resolve connector endpoints",
                        evidence=[command.start_node_id, command.end_node_id],
                    ),
                ),
            )
        # Re-assign after geometry refresh so validation sees final bbox.
        patched.nodes = [n for n in patched.nodes if n.id != connector_id] + [connector]
        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=connector_id,
            action_type="insert_node",
            property_name="nodes",
            before_value=None,
            after_value=connector_id,
            after_payload=connector.model_dump(mode="json"),
            reason=command.reason or "connect nodes",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_create_freeform(
        self,
        scene: RenderScene,
        command: CreateFreeformCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        from uuid import uuid4

        explicit = (command.freeform_id or "").strip()
        freeform_id = explicit or f"ff_{uuid4().hex[:10]}"
        if scene.node_by_id(freeform_id) is not None:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.FREEFORM_ID_COLLISION",
                        message=f"freeform id already exists: {freeform_id}",
                        evidence=[freeform_id],
                    ),
                ),
            )

        points = freeform_preset_points(
            command.preset,
            x=command.x,
            y=command.y,
            width=command.width,
            height=command.height,
        )
        patched = scene.model_copy(deep=True)
        max_z = max((node.z_index for node in patched.nodes), default=0)
        freeform = FreeformNode(
            id=freeform_id,
            x=command.x,
            y=command.y,
            width=command.width,
            height=command.height,
            z_index=max_z + 1,
            points=points,
            closed=command.closed,
            fill_color=command.fill_color,
            stroke_color=command.stroke_color,
            stroke_width=command.stroke_width,
            semantic_role="annotation",
            source_layout_element_id=freeform_id,
        )
        refresh_freeform_geometry(freeform)
        patched.nodes = list(patched.nodes) + [freeform]
        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=freeform_id,
            action_type="insert_node",
            property_name="nodes",
            before_value=None,
            after_value=freeform_id,
            after_payload=freeform.model_dump(mode="json"),
            reason=command.reason or f"create freeform ({command.preset})",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_apply_silhouette_mask(
        self,
        scene: RenderScene,
        command: ApplySilhouetteMaskCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if not isinstance(node, ImageNode):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.SILHOUETTE_NOT_IMAGE",
                        message=f"node `{command.node_id}` is not an ImageNode",
                        evidence=[command.node_id],
                    ),
                ),
            )

        explicit = (command.freeform_id or "").strip()
        freeform_id = explicit or f"{command.node_id}__silhouette"[:100]

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert isinstance(target, ImageNode)
        actions: list[ScenePatchAction] = []
        before_mask = target.image_mask
        target.image_mask = "silhouette"
        actions.append(
            build_patch_action(
                scene,
                base_scene_hash=base_hash,
                command_id=command.command_id,
                node_id=command.node_id,
                action_type="set_image_mask",
                property_name="image_mask",
                before_value=before_mask,
                after_value="silhouette",
                reason=command.reason or "apply silhouette mask",
            )
        )

        # Drop prior silhouette overlay for this image if present.
        patched.nodes = [n for n in patched.nodes if n.id != freeform_id]
        fx, fy, fw, fh, points = silhouette_overlay_frame(
            image_x=target.x,
            image_y=target.y,
            image_width=target.width,
            image_height=target.height,
            preset=command.preset,
        )
        max_z = max((n.z_index for n in patched.nodes), default=target.z_index)
        freeform = FreeformNode(
            id=freeform_id,
            x=fx,
            y=fy,
            width=fw,
            height=fh,
            z_index=max(max_z, target.z_index) + 1,
            points=points,
            closed=True,
            fill_color=None,
            stroke_color="#FFFFFF",
            stroke_width=1.5,
            semantic_role="annotation",
            source_layout_element_id=freeform_id,
        )
        refresh_freeform_geometry(freeform)
        patched.nodes = list(patched.nodes) + [freeform]
        actions.append(
            build_patch_action(
                scene,
                base_scene_hash=base_hash,
                command_id=command.command_id,
                node_id=freeform_id,
                action_type="insert_node",
                property_name="nodes",
                before_value=None,
                after_value=freeform_id,
                after_payload=freeform.model_dump(mode="json"),
                reason=command.reason or "silhouette freeform overlay",
            )
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=tuple(actions),
        )

    def _execute_group_nodes(
        self,
        scene: RenderScene,
        command: GroupNodesCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        from uuid import uuid4

        unique_ids = list(dict.fromkeys(command.node_ids))
        if len(unique_ids) < 2:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.GROUP_TOO_FEW",
                        message="group_nodes requires at least two distinct nodes",
                        evidence=list(command.node_ids),
                    ),
                ),
            )

        members: list[BaseRenderNode] = []
        for node_id in unique_ids:
            node = scene.node_by_id(node_id)
            if node is None:
                return _node_not_found(base_hash, node_id)
            if isinstance(node, GroupNode):
                return CommandExecutionResult(
                    success=False,
                    base_scene_hash=base_hash,
                    issues=(
                        _issue(
                            code="STUDIO.GROUP_NEST_GROUP",
                            message=(
                                "V1 group_nodes does not accept GroupNode targets; "
                                "select leaf nodes only"
                            ),
                            evidence=[node_id],
                        ),
                    ),
                )
            if node_geometry_locked(node):
                return _locked_result(
                    base_hash=base_hash,
                    command_type="group_nodes",
                    node_id=node_id,
                    lock_kind="geometry",
                )
            members.append(node)

        explicit = (command.group_id or "").strip()
        group_id = explicit or f"group_{uuid4().hex[:10]}"
        if scene.node_by_id(group_id) is not None:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.GROUP_ID_COLLISION",
                        message=f"group id already exists: {group_id}",
                        evidence=[group_id],
                    ),
                ),
            )

        patched = scene.model_copy(deep=True)
        actions: list[ScenePatchAction] = []

        # Detach from any prior group membership.
        for node_id in unique_ids:
            child = patched.node_by_id(node_id)
            assert child is not None
            if not child.group_id:
                continue
            old_group = patched.node_by_id(child.group_id)
            if isinstance(old_group, GroupNode):
                old_group.children = [cid for cid in old_group.children if cid != node_id]
                if not old_group.children:
                    actions.append(
                        build_patch_action(
                            scene,
                            base_scene_hash=base_hash,
                            command_id=command.command_id,
                            node_id=old_group.id,
                            action_type="remove_node",
                            property_name="nodes",
                            before_value=old_group.id,
                            after_value=None,
                            before_payload=old_group.model_dump(mode="json"),
                            reason=command.reason or "remove empty prior group",
                        )
                    )
                    patched.nodes = [n for n in patched.nodes if n.id != old_group.id]
            before_gid: str | None = child.group_id
            child.group_id = None
            actions.append(
                build_patch_action(
                    scene,
                    base_scene_hash=base_hash,
                    command_id=command.command_id,
                    node_id=node_id,
                    action_type="set_group_id",
                    property_name="group_id",
                    before_value=before_gid,
                    after_value=None,
                    reason=command.reason or "detach before regroup",
                )
            )

        live_members = [patched.node_by_id(nid) for nid in unique_ids]
        resolved = [m for m in live_members if m is not None]
        x, y, width, height = compute_group_bounds(resolved)
        max_z = max((node.z_index for node in patched.nodes), default=0)
        # Link children before inserting GroupNode so RenderScene validation passes.
        for node_id in unique_ids:
            child = patched.node_by_id(node_id)
            assert child is not None
            before_gid = child.group_id
            child.group_id = group_id
            actions.append(
                build_patch_action(
                    scene,
                    base_scene_hash=base_hash,
                    command_id=command.command_id,
                    node_id=node_id,
                    action_type="set_group_id",
                    property_name="group_id",
                    before_value=before_gid,
                    after_value=group_id,
                    reason=command.reason or "join group",
                )
            )
        group = GroupNode(
            id=group_id,
            x=x,
            y=y,
            width=width,
            height=height,
            z_index=max_z + 1,
            children=list(unique_ids),
            semantic_role="group",
            source_layout_element_id=group_id,
        )
        patched.nodes = list(patched.nodes) + [group]
        actions.append(
            build_patch_action(
                scene,
                base_scene_hash=base_hash,
                command_id=command.command_id,
                node_id=group_id,
                action_type="insert_node",
                property_name="nodes",
                before_value=None,
                after_value=group_id,
                after_payload=group.model_dump(mode="json"),
                reason=command.reason or "create group",
            )
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=tuple(actions),
        )

    def _execute_ungroup_nodes(
        self,
        scene: RenderScene,
        command: UngroupNodesCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        group = scene.node_by_id(command.group_id)
        if group is None:
            return _node_not_found(base_hash, command.group_id)
        if not isinstance(group, GroupNode):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.UNGROUP_NOT_GROUP",
                        message=f"node `{command.group_id}` is not a GroupNode",
                        evidence=[command.group_id],
                    ),
                ),
            )
        if node_geometry_locked(group):
            return _locked_result(
                base_hash=base_hash,
                command_type="ungroup_nodes",
                node_id=command.group_id,
                lock_kind="geometry",
            )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.group_id)
        assert isinstance(target, GroupNode)
        actions: list[ScenePatchAction] = []
        for child_id in list(target.children):
            child = patched.node_by_id(child_id)
            if child is None:
                continue
            if node_geometry_locked(child):
                return _locked_result(
                    base_hash=base_hash,
                    command_type="ungroup_nodes",
                    node_id=child_id,
                    lock_kind="geometry",
                )
            before_gid = child.group_id
            child.group_id = None
            actions.append(
                build_patch_action(
                    scene,
                    base_scene_hash=base_hash,
                    command_id=command.command_id,
                    node_id=child_id,
                    action_type="set_group_id",
                    property_name="group_id",
                    before_value=before_gid,
                    after_value=None,
                    reason=command.reason or "leave group",
                )
            )
        actions.append(
            build_patch_action(
                scene,
                base_scene_hash=base_hash,
                command_id=command.command_id,
                node_id=command.group_id,
                action_type="remove_node",
                property_name="nodes",
                before_value=command.group_id,
                after_value=None,
                before_payload=target.model_dump(mode="json"),
                reason=command.reason or "remove group",
            )
        )
        patched.nodes = [node for node in patched.nodes if node.id != command.group_id]
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=tuple(actions),
        )

