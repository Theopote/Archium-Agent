"""Asset / drawing Studio command handlers."""

from __future__ import annotations

from uuid import UUID

from archium.application.visual.asset_binding_validator import AssetBindingValidator
from archium.application.visual.drawing_readability_service import increase_drawing_readability
from archium.application.visual.studio_commands.types import (
    CommandExecutionResult,
    StudioExecutionContext,
    _issue,
    _locked_result,
    _node_not_found,
    node_asset_locked,
    node_geometry_locked,
)
from archium.domain.studio_errors import StudioAssetReferenceError
from archium.domain.visual.page_quality import IssueCategory, IssueSeverity, QualityIssue
from archium.domain.visual.render_scene import (
    DrawingNode,
    ImageNode,
    RenderScene,
    SceneAssetReference,
)
from archium.domain.visual.studio_command import (
    IncreaseDrawingReadabilityCommand,
    ReplaceAssetCommand,
    ReplaceDrawingCommand,
    build_patch_action,
)


class AssetStudioCommands:
    """Asset / drawing Studio command handlers."""

    _asset_validator: AssetBindingValidator

    def _execute_replace_asset(
        self,
        scene: RenderScene,
        command: ReplaceAssetCommand,
        context: StudioExecutionContext,
        base_hash: str,
    ) -> CommandExecutionResult:
        origin_issue = _validate_asset_origin(
            command.asset_origin,
            forbidden=context.forbidden_asset_origins,
        )
        if origin_issue is not None:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(origin_issue,),
            )

        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if not isinstance(node, ImageNode):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.NODE_NOT_IMAGE",
                        message=f"node `{command.node_id}` is not an image node",
                        evidence=[command.node_id],
                    ),
                ),
            )
        if node_asset_locked(node):
            return _locked_result(
                base_hash=base_hash,
                command_type="replace_asset",
                node_id=command.node_id,
                lock_kind="asset",
            )

        binding_issue = self._validate_asset_binding(
            context=context,
            asset_id=command.asset_id,
            storage_uri=command.storage_uri,
            asset_origin=command.asset_origin,
            expected_kind="image",
        )
        if binding_issue is not None:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(binding_issue,),
            )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert isinstance(target, ImageNode)
        before_payload = _image_asset_payload(node)
        before_uri = target.storage_uri or target.asset_path
        uri = command.storage_uri.strip()
        target.asset_id = command.asset_id
        target.storage_uri = uri
        target.asset_path = uri
        target.asset_origin = command.asset_origin
        target.asset_unresolved = False
        _upsert_asset_manifest(
            patched,
            asset_id=command.asset_id,
            storage_uri=uri,
            origin=command.asset_origin,
        )

        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="replace_asset",
            property_name="storage_uri",
            before_value=before_uri or None,
            after_value=uri,
            after_asset_id=command.asset_id,
            before_payload=before_payload,
            after_payload=_image_asset_payload(
                target,
                asset_id=command.asset_id,
                storage_uri=uri,
                asset_origin=command.asset_origin,
            ),
            reason=command.reason or "replace image asset",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_replace_drawing(
        self,
        scene: RenderScene,
        command: ReplaceDrawingCommand,
        context: StudioExecutionContext,
        base_hash: str,
    ) -> CommandExecutionResult:
        origin_issue = _validate_asset_origin(
            "project_upload",
            forbidden=context.forbidden_asset_origins,
        )
        if origin_issue is not None:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(origin_issue,),
            )

        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if not isinstance(node, DrawingNode):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.NODE_NOT_DRAWING",
                        message=f"node `{command.node_id}` is not a drawing node",
                        evidence=[command.node_id],
                    ),
                ),
            )
        if node_asset_locked(node):
            return _locked_result(
                base_hash=base_hash,
                command_type="replace_drawing",
                node_id=command.node_id,
                lock_kind="asset",
            )

        binding_issue = self._validate_asset_binding(
            context=context,
            asset_id=command.asset_id,
            storage_uri=command.storage_uri,
            asset_origin="project_upload",
            expected_kind="drawing",
        )
        if binding_issue is not None:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(binding_issue,),
            )

        patched = scene.model_copy(deep=True)
        target = patched.node_by_id(command.node_id)
        assert isinstance(target, DrawingNode)
        before_payload = _drawing_asset_payload(node)
        before_uri = target.storage_uri or target.asset_path
        uri = command.storage_uri.strip()
        target.asset_id = command.asset_id
        target.storage_uri = uri
        target.asset_path = uri
        target.fit_mode = "contain"
        target.preserve_aspect_ratio = command.preserve_aspect_ratio
        target.preserve_annotations = command.preserve_annotations
        target.asset_unresolved = False
        if command.drawing_type is not None:
            target.drawing_type = command.drawing_type
        _upsert_asset_manifest(
            patched,
            asset_id=command.asset_id,
            storage_uri=uri,
            origin="project_upload",
        )

        action = build_patch_action(
            scene,
            base_scene_hash=base_hash,
            command_id=command.command_id,
            node_id=command.node_id,
            action_type="replace_drawing",
            property_name="storage_uri",
            before_value=before_uri or None,
            after_value=uri,
            after_asset_id=command.asset_id,
            before_payload=before_payload,
            after_payload=_drawing_asset_payload(
                target,
                asset_id=command.asset_id,
                storage_uri=uri,
                drawing_type=command.drawing_type or node.drawing_type,
                fit_mode="contain",
                preserve_aspect_ratio=command.preserve_aspect_ratio,
                preserve_annotations=command.preserve_annotations,
            ),
            reason=command.reason or "replace drawing asset",
        )
        return CommandExecutionResult(
            success=True,
            base_scene_hash=base_hash,
            candidate_scene=patched,
            applied_actions=(action,),
        )

    def _execute_increase_drawing_readability(
        self,
        scene: RenderScene,
        command: IncreaseDrawingReadabilityCommand,
        base_hash: str,
    ) -> CommandExecutionResult:
        node = scene.node_by_id(command.node_id)
        if node is None:
            return _node_not_found(base_hash, command.node_id)
        if not isinstance(node, DrawingNode):
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.NODE_NOT_DRAWING",
                        message=f"node `{command.node_id}` is not a drawing node",
                        evidence=[command.node_id],
                        category=IssueCategory.ARCHITECTURAL,
                    ),
                ),
            )
        if node_geometry_locked(node):
            return _locked_result(
                base_hash=base_hash,
                command_type="increase_drawing_readability",
                node_id=command.node_id,
                lock_kind="geometry",
            )
        if command.forbid_cover_crop and node.fit_mode == "cover":
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.DRAWING_COVER_FORBIDDEN",
                        message="drawing must not use cover fit mode",
                        severity=IssueSeverity.BLOCKER,
                        category=IssueCategory.ARCHITECTURAL,
                        evidence=[command.node_id],
                    ),
                ),
            )

        try:
            result = increase_drawing_readability(scene, command, base_scene_hash=base_hash)
        except ValueError as exc:
            return CommandExecutionResult(
                success=False,
                base_scene_hash=base_hash,
                issues=(
                    _issue(
                        code="STUDIO.COMMAND_INVALID",
                        message=str(exc),
                        evidence=[command.node_id],
                    ),
                ),
            )

        if not result.actions:
            return CommandExecutionResult(
                success=True,
                base_scene_hash=base_hash,
                candidate_scene=result.scene,
            )

        return CommandExecutionResult(
            success=result.area_ratio_after + 1e-6 >= command.target_min_area_ratio
            or result.area_ratio_after > result.area_ratio_before,
            base_scene_hash=base_hash,
            candidate_scene=result.scene,
            applied_actions=result.actions,
        )

    def _validate_asset_binding(
        self,
        *,
        context: StudioExecutionContext,
        asset_id: UUID,
        storage_uri: str,
        asset_origin: str,
        expected_kind: str,
    ) -> QualityIssue | None:
        if not context.validate_asset_bindings:
            return None
        require_resolvable = (
            context.project_id is not None or context.asset_resolve_context is not None
        )
        try:
            self._asset_validator.validate(
                asset_id=asset_id,
                storage_uri=storage_uri,
                asset_origin=asset_origin,
                expected_kind=expected_kind,  # type: ignore[arg-type]
                project_id=context.project_id,
                require_resolvable=require_resolvable,
                resolve_context=context.asset_resolve_context,
            )
        except StudioAssetReferenceError as exc:
            return _issue(
                code=exc.code,
                message=str(exc),
                severity=IssueSeverity.BLOCKER,
                category=IssueCategory.ARCHITECTURAL,
                evidence=[str(asset_id), storage_uri.strip()],
            )
        return None



def _validate_asset_origin(
    origin: str,
    *,
    forbidden: frozenset[str],
) -> QualityIssue | None:
    if origin in forbidden:
        return _issue(
            code="STUDIO.FORBIDDEN_ASSET_ORIGIN",
            message=f"asset origin `{origin}` is not allowed on project slides",
            severity=IssueSeverity.BLOCKER,
            category=IssueCategory.ARCHITECTURAL,
            evidence=[origin],
        )
    return None


def _upsert_asset_manifest(
    scene: RenderScene,
    *,
    asset_id: UUID,
    storage_uri: str,
    origin: str,
) -> None:
    uri = storage_uri.strip()
    for ref in scene.asset_manifest:
        if ref.asset_id == asset_id or ref.storage_uri == uri:
            ref.storage_uri = uri
            ref.asset_path = uri
            ref.origin = origin
            ref.asset_id = asset_id
            return
    scene.asset_manifest.append(
        SceneAssetReference(
            asset_id=asset_id,
            storage_uri=uri,
            asset_path=uri,
            origin=origin,
        )
    )

def _image_asset_payload(
    node: ImageNode,
    *,
    asset_id: UUID | None = None,
    storage_uri: str | None = None,
    asset_origin: str | None = None,
) -> dict[str, str]:
    resolved_id = asset_id if asset_id is not None else node.asset_id
    uri = (storage_uri if storage_uri is not None else node.storage_uri or node.asset_path).strip()
    origin = asset_origin if asset_origin is not None else node.asset_origin
    payload: dict[str, str] = {
        "storage_uri": uri,
        "asset_origin": origin,
    }
    if resolved_id is not None:
        payload["asset_id"] = str(resolved_id)
    return payload


def _drawing_asset_payload(
    node: DrawingNode,
    *,
    asset_id: UUID | None = None,
    storage_uri: str | None = None,
    drawing_type: str | None = None,
    fit_mode: str | None = None,
    preserve_aspect_ratio: bool | None = None,
    preserve_annotations: bool | None = None,
) -> dict[str, str | bool]:
    resolved_id = asset_id if asset_id is not None else node.asset_id
    uri = (storage_uri if storage_uri is not None else node.storage_uri or node.asset_path).strip()
    payload: dict[str, str | bool] = {
        "storage_uri": uri,
        "drawing_type": drawing_type if drawing_type is not None else node.drawing_type,
        "fit_mode": fit_mode if fit_mode is not None else node.fit_mode,
        "preserve_aspect_ratio": (
            preserve_aspect_ratio
            if preserve_aspect_ratio is not None
            else node.preserve_aspect_ratio
        ),
        "preserve_annotations": (
            preserve_annotations
            if preserve_annotations is not None
            else node.preserve_annotations
        ),
        "asset_origin": "project_upload",
    }
    if resolved_id is not None:
        payload["asset_id"] = str(resolved_id)
    return payload

