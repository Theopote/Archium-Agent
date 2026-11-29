"""Studio command executor — dispatch facade over command mixins."""

from __future__ import annotations

from archium.application.visual.asset_binding_validator import AssetBindingValidator
from archium.application.visual.scene_repair_service import SceneRepairService
from archium.application.visual.studio_commands.asset_commands import AssetStudioCommands
from archium.application.visual.studio_commands.geometry_commands import GeometryStudioCommands
from archium.application.visual.studio_commands.overflow_commands import OverflowStudioCommands
from archium.application.visual.studio_commands.structure_commands import StructureStudioCommands
from archium.application.visual.studio_commands.text_commands import TextStudioCommands
from archium.application.visual.studio_commands.types import (
    CommandExecutionResult,
    StudioExecutionContext,
    _issue,
)
from archium.domain.visual.page_quality import IssueSeverity
from archium.domain.visual.render_scene import RenderScene, compute_scene_hash
from archium.domain.visual.studio_command import (
    AlignNodesCommand,
    ApplySilhouetteMaskCommand,
    ConnectNodesCommand,
    CreateFreeformCommand,
    DeleteNodeCommand,
    DuplicateNodesCommand,
    FixOverflowCommand,
    GroupNodesCommand,
    IncreaseDrawingReadabilityCommand,
    MoveNodeCommand,
    MoveNodesCommand,
    ReorderNodeCommand,
    ReplaceAssetCommand,
    ReplaceDrawingCommand,
    ResizeNodeCommand,
    RewriteTextCommand,
    SetGradientFillCommand,
    SetNodeLockCommand,
    SetNodeVisibilityCommand,
    SetTextRunsCommand,
    StudioCommand,
    UngroupNodesCommand,
    UpdateNodeStyleCommand,
)


class StudioCommandExecutor(
    TextStudioCommands,
    OverflowStudioCommands,
    AssetStudioCommands,
    GeometryStudioCommands,
    StructureStudioCommands,
):
    """Apply structured Studio commands and return candidate scenes."""

    def __init__(
        self,
        *,
        scene_repair: SceneRepairService | None = None,
        asset_validator: AssetBindingValidator | None = None,
    ) -> None:
        self._scene_repair = scene_repair or SceneRepairService()
        self._asset_validator = asset_validator or AssetBindingValidator()

    def execute(
        self,
        scene: RenderScene,
        command: StudioCommand,
        context: StudioExecutionContext,
    ) -> CommandExecutionResult:
        base_hash = compute_scene_hash(scene)
        if isinstance(command, RewriteTextCommand):
            return self._execute_rewrite_text(scene, command, base_hash)
        if isinstance(command, FixOverflowCommand):
            return self._execute_fix_overflow(scene, command, context, base_hash)
        if isinstance(command, ReplaceAssetCommand):
            return self._execute_replace_asset(scene, command, context, base_hash)
        if isinstance(command, ReplaceDrawingCommand):
            return self._execute_replace_drawing(scene, command, context, base_hash)
        if isinstance(command, IncreaseDrawingReadabilityCommand):
            return self._execute_increase_drawing_readability(scene, command, base_hash)
        if isinstance(command, MoveNodeCommand):
            return self._execute_move_node(scene, command, base_hash)
        if isinstance(command, MoveNodesCommand):
            return self._execute_move_nodes(scene, command, base_hash)
        if isinstance(command, ResizeNodeCommand):
            return self._execute_resize_node(scene, command, base_hash)
        if isinstance(command, DeleteNodeCommand):
            return self._execute_delete_node(scene, command, base_hash)
        if isinstance(command, DuplicateNodesCommand):
            return self._execute_duplicate_nodes(scene, command, base_hash)
        if isinstance(command, SetNodeLockCommand):
            return self._execute_set_node_lock(scene, command, base_hash)
        if isinstance(command, SetNodeVisibilityCommand):
            return self._execute_set_node_visibility(scene, command, base_hash)
        if isinstance(command, AlignNodesCommand):
            return self._execute_align_nodes(scene, command, base_hash)
        if isinstance(command, ReorderNodeCommand):
            return self._execute_reorder_node(scene, command, base_hash)
        if isinstance(command, UpdateNodeStyleCommand):
            return self._execute_update_node_style(scene, command, base_hash)
        if isinstance(command, SetTextRunsCommand):
            return self._execute_set_text_runs(scene, command, base_hash)
        if isinstance(command, SetGradientFillCommand):
            return self._execute_set_gradient_fill(scene, command, base_hash)
        if isinstance(command, ConnectNodesCommand):
            return self._execute_connect_nodes(scene, command, base_hash)
        if isinstance(command, CreateFreeformCommand):
            return self._execute_create_freeform(scene, command, base_hash)
        if isinstance(command, ApplySilhouetteMaskCommand):
            return self._execute_apply_silhouette_mask(scene, command, base_hash)
        if isinstance(command, GroupNodesCommand):
            return self._execute_group_nodes(scene, command, base_hash)
        if isinstance(command, UngroupNodesCommand):
            return self._execute_ungroup_nodes(scene, command, base_hash)
        return CommandExecutionResult(
            success=False,
            base_scene_hash=base_hash,
            issues=(
                _issue(
                    code="STUDIO.COMMAND_UNSUPPORTED",
                    message=f"unsupported command type: {command.command_type}",
                    severity=IssueSeverity.BLOCKER,
                ),
            ),
        )
