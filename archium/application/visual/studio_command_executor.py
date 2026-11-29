"""Execute StudioCommand mutations against RenderScene (candidate scene output).

Implementation lives in ``archium.application.visual.studio_commands``; this
module re-exports the public surface for existing imports.
"""

from __future__ import annotations

from archium.application.visual.studio_commands import (
    CommandExecutionResult,
    StudioCommandExecutor,
    StudioExecutionContext,
    node_asset_locked,
    node_content_locked,
    node_geometry_locked,
)

__all__ = [
    "CommandExecutionResult",
    "StudioCommandExecutor",
    "StudioExecutionContext",
    "node_asset_locked",
    "node_content_locked",
    "node_geometry_locked",
]
