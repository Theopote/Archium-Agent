"""Shared types, lock helpers, and result builders for Studio commands."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from archium.application.visual.asset_path_resolver import AssetPathResolveContext
from archium.domain.visual.page_quality import (
    IssueCategory,
    IssueSeverity,
    QualityIssue,
    QualityIssueSource,
)
from archium.domain.visual.reference_slide import REFERENCE_TEMPLATE_ASSET_ORIGIN
from archium.domain.visual.render_scene import BaseRenderNode, RenderScene
from archium.domain.visual.studio_command import ScenePatchAction


@dataclass(frozen=True)
class StudioExecutionContext:
    """Runtime context for command execution."""

    presentation_id: UUID
    slide_order: int = 0
    project_id: UUID | None = None
    asset_resolve_context: AssetPathResolveContext | None = None
    validate_asset_bindings: bool = True
    forbidden_asset_origins: frozenset[str] = field(
        default_factory=lambda: frozenset({REFERENCE_TEMPLATE_ASSET_ORIGIN})
    )


@dataclass(frozen=True)
class CommandExecutionResult:
    """Output of applying a StudioCommand to a base RenderScene."""

    success: bool
    base_scene_hash: str
    candidate_scene: RenderScene | None = None
    applied_actions: tuple[ScenePatchAction, ...] = ()
    skipped_actions: tuple[str, ...] = ()
    issues: tuple[QualityIssue, ...] = ()


_CONTENT_LOCK_SCOPES = frozenset({"content", "all"})
_ASSET_LOCK_SCOPES = frozenset({"asset", "all"})
_GEOMETRY_LOCK_SCOPES = frozenset({"position", "size", "all"})


def node_content_locked(node: BaseRenderNode) -> bool:
    """Return True when text content on a render node must not be mutated."""
    return _node_has_lock_scope(node, _CONTENT_LOCK_SCOPES)


def node_asset_locked(node: BaseRenderNode) -> bool:
    """Return True when asset binding on a render node must not be mutated."""
    return _node_has_lock_scope(node, _ASSET_LOCK_SCOPES)


def node_geometry_locked(node: BaseRenderNode) -> bool:
    """Return True when node position/size must not be mutated."""
    return _node_has_lock_scope(node, _GEOMETRY_LOCK_SCOPES)


def _node_has_lock_scope(node: BaseRenderNode, scopes: frozenset[str]) -> bool:
    if node.locked:
        return True
    return bool(scopes & set(node.lock_scopes))



def _node_not_found(base_hash: str, node_id: str) -> CommandExecutionResult:
    return CommandExecutionResult(
        success=False,
        base_scene_hash=base_hash,
        issues=(
            _issue(
                code="STUDIO.NODE_NOT_FOUND",
                message=f"node `{node_id}` not found",
                evidence=[node_id],
            ),
        ),
    )


def _locked_result(
    *,
    base_hash: str,
    command_type: str,
    node_id: str,
    lock_kind: str,
) -> CommandExecutionResult:
    return CommandExecutionResult(
        success=False,
        base_scene_hash=base_hash,
        skipped_actions=(f"{command_type}:{node_id}:locked",),
        issues=(
            _issue(
                code="STUDIO.NODE_LOCKED",
                message=f"node `{node_id}` is locked for {lock_kind} edits",
                evidence=[node_id],
            ),
        ),
    )


def _issue(
    *,
    code: str,
    message: str,
    severity: IssueSeverity = IssueSeverity.MAJOR,
    category: IssueCategory = IssueCategory.DELIVERY_EDITABILITY,
    evidence: list[str] | None = None,
) -> QualityIssue:
    return QualityIssue(
        code=code,
        severity=severity,
        category=category,
        message=message,
        evidence=evidence or [],
        source=QualityIssueSource.AUTO,
    )
