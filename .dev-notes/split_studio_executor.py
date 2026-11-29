"""One-shot splitter: studio_command_executor.py -> studio_commands package."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "archium/application/visual/studio_command_executor.py"
OUT = ROOT / "archium/application/visual/studio_commands"

lines = SRC.read_text(encoding="utf-8").splitlines(True)


def slice_lines(start: int, end: int) -> str:
    """1-indexed inclusive."""
    return "".join(lines[start - 1 : end])


TYPES = '''\
"""Shared types and lock helpers for Studio command execution."""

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

'''

# Keep original type/lock block (lines 92-143) but drop trailing blank before class
types_body = slice_lines(92, 143)
# helpers from bottom (issue + result helpers used broadly)
helpers_shared = slice_lines(2097, 2147) + slice_lines(2323, 2338)

TYPES_FILE = (
    '"""Shared types, lock helpers, and result builders for Studio commands."""\n\n'
    "from __future__ import annotations\n\n"
    "from dataclasses import dataclass, field\n"
    "from uuid import UUID\n\n"
    "from archium.application.visual.asset_path_resolver import AssetPathResolveContext\n"
    "from archium.domain.visual.page_quality import (\n"
    "    IssueCategory,\n"
    "    IssueSeverity,\n"
    "    QualityIssue,\n"
    "    QualityIssueSource,\n"
    ")\n"
    "from archium.domain.visual.reference_slide import REFERENCE_TEMPLATE_ASSET_ORIGIN\n"
    "from archium.domain.visual.render_scene import BaseRenderNode, RenderScene\n"
    "from archium.domain.visual.studio_command import ScenePatchAction\n\n"
    + types_body
    + "\n"
    + helpers_shared
)

# Asset helpers
asset_helpers = slice_lines(2132, 2171) + slice_lines(2271, 2321)
# Overflow helpers
overflow_helpers = slice_lines(2173, 2269)
# Clone helper
clone_helper = slice_lines(2062, 2095)

COMMON_HEADER = '''\
"""{doc}"""

from __future__ import annotations

from typing import cast
from uuid import UUID

from archium.application.visual.asset_binding_validator import AssetBindingValidator
from archium.application.visual.asset_path_resolver import AssetPathResolveContext
from archium.application.visual.drawing_readability_service import increase_drawing_readability
from archium.application.visual.scene_geometry import (
    _Box,
    align_nodes,
    geometry_token,
    page_box,
    reorder_node_z_index,
)
from archium.application.visual.scene_repair_service import SceneRepairService
from archium.application.visual.scene_semantic_qa_service import run_scene_semantic_qa
from archium.application.visual.studio_commands.types import (
    CommandExecutionResult,
    StudioExecutionContext,
    _CONTENT_LOCK_SCOPES,
    _GEOMETRY_LOCK_SCOPES,
    _ASSET_LOCK_SCOPES,
    _issue,
    _locked_result,
    _node_not_found,
    node_asset_locked,
    node_content_locked,
    node_geometry_locked,
)
from archium.domain.slide_semantic_qa import SlideSemanticFinding
from archium.domain.studio_errors import StudioAssetReferenceError
from archium.domain.visual.page_quality import IssueSeverity
from archium.domain.visual.reference_slide import REFERENCE_TEMPLATE_ASSET_ORIGIN
from archium.domain.visual.render_scene import (
    BaseRenderNode,
    ConnectorEndpoint,
    ConnectorNode,
    DrawingNode,
    FreeformNode,
    GradientFill,
    GroupNode,
    ImageNode,
    RenderNode,
    RenderScene,
    SceneAssetReference,
    ShapeNode,
    TextNode,
    TextRun,
    bottom_fade_gradient,
    compute_group_bounds,
    compute_scene_hash,
    freeform_preset_points,
    group_children,
    move_freeform_to,
    refresh_connector_geometry,
    refresh_connectors_for_nodes,
    refresh_freeform_geometry,
    remap_freeform_points_to_bbox,
    replace_text_node_content,
    resize_freeform_to,
    set_text_node_runs,
    silhouette_overlay_frame,
    translate_freeform_points,
)
from archium.domain.visual.scene_qa import SceneSemanticCheckCode
from archium.domain.visual.scene_repair import SceneRepairAction, SceneRepairApplyMode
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
    ScenePatchAction,
    SetGradientFillCommand,
    SetNodeLockCommand,
    SetNodeVisibilityCommand,
    SetTextRunsCommand,
    StudioCommand,
    UngroupNodesCommand,
    UpdateNodeStyleCommand,
    build_patch_action,
)

'''

# Simpler approach: write modules by extracting exact method text with minimal imports
# and use ruff autofix later. Build mixin classes from method slices.

MIXINS = {
    "text_commands.py": {
        "doc": "Text / style / lock Studio command handlers.",
        "class": "TextStudioCommands",
        "methods": [(219, 287), (1140, 1341), (1342, 1435), (1436, 1504)],
        "extra_helpers": "",
    },
    "overflow_commands.py": {
        "doc": "Fix-overflow Studio command handlers.",
        "class": "OverflowStudioCommands",
        "methods": [(288, 358), (2027, 2061)],  # validate binding used by assets too - keep on assets
        "extra_helpers": overflow_helpers,
    },
    "asset_commands.py": {
        "doc": "Asset / drawing Studio command handlers.",
        "class": "AssetStudioCommands",
        "methods": [(359, 637), (2027, 2061)],
        "extra_helpers": asset_helpers,
    },
    "geometry_commands.py": {
        "doc": "Move / resize / align / reorder / delete / duplicate handlers.",
        "class": "GeometryStudioCommands",
        "methods": [(638, 1139), (1216, 1248)],
        "extra_helpers": clone_helper,
    },
    "structure_commands.py": {
        "doc": "Connector / freeform / silhouette / group handlers.",
        "class": "StructureStudioCommands",
        "methods": [(1505, 2026)],
        "extra_helpers": "",
    },
}

# Fix overflow_commands - don't include validate_binding there
MIXINS["overflow_commands.py"]["methods"] = [(288, 358)]


def indent_block(text: str, spaces: int = 4) -> str:
    pad = " " * spaces
    out = []
    for line in text.splitlines(True):
        if line.strip():
            out.append(pad + line if not line.startswith(" ") else line)
        else:
            out.append(line)
    return "".join(out)


def make_mixin(filename: str, spec: dict) -> str:
    methods = "".join(slice_lines(a, b) for a, b in spec["methods"])
    # methods already include 4-space indent from class body
    body = f'class {spec["class"]}:\n    """{spec["doc"]}"""\n\n'
    # Dedent? No - keep as class methods with existing indent
    # Current methods start with "    def" - good for class body if we don't add extra indent
    # But we need them inside the class - they already have 4-space indent from original file
    body = f'class {spec["class"]}:\n    """{spec["doc"]}"""\n\n' + methods
    if spec["extra_helpers"]:
        # helpers are module-level (no indent) in original - keep module level after class
        body = body + "\n" + spec["extra_helpers"]
    header = f'"""{spec["doc"]}"""\n\nfrom __future__ import annotations\n\n'
    # Use star-ish imports via a shared _imports pattern - put full COMMON imports
    return COMMON_HEADER.format(doc=spec["doc"]) + body


OUT.mkdir(parents=True, exist_ok=True)

# Write types carefully from original
types_content = (
    '"""Shared types, lock helpers, and result builders for Studio commands."""\n\n'
    "from __future__ import annotations\n\n"
    "from dataclasses import dataclass, field\n"
    "from uuid import UUID\n\n"
    "from archium.application.visual.asset_path_resolver import AssetPathResolveContext\n"
    "from archium.domain.visual.page_quality import (\n"
    "    IssueCategory,\n"
    "    IssueSeverity,\n"
    "    QualityIssue,\n"
    "    QualityIssueSource,\n"
    ")\n"
    "from archium.domain.visual.reference_slide import REFERENCE_TEMPLATE_ASSET_ORIGIN\n"
    "from archium.domain.visual.render_scene import BaseRenderNode\n"
    "from archium.domain.visual.studio_command import ScenePatchAction\n\n"
)
# Original lines 92-143 include StudioExecutionContext through _node_has_lock_scope
types_content += slice_lines(92, 143)
types_content += "\n" + slice_lines(2097, 2130)  # _node_not_found, _locked_result
types_content += "\n" + slice_lines(2323, 2338)  # _issue
(OUT / "types.py").write_text(types_content, encoding="utf-8")
print("wrote types.py", len(types_content.splitlines()))

for filename, spec in MIXINS.items():
    content = make_mixin(filename, spec)
    (OUT / filename).write_text(content, encoding="utf-8")
    print("wrote", filename, len(content.splitlines()))

# executor facade
executor = '''\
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

''' + slice_lines(156, 217)

(OUT / "executor.py").write_text(executor, encoding="utf-8")
print("wrote executor.py", len(executor.splitlines()))

init = '''\
"""Studio command execution package."""

from archium.application.visual.studio_commands.executor import StudioCommandExecutor
from archium.application.visual.studio_commands.types import (
    CommandExecutionResult,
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
'''
(OUT / "__init__.py").write_text(init, encoding="utf-8")

# Compat shim
shim = '''\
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
'''
SRC.write_text(shim, encoding="utf-8")
print("wrote shim studio_command_executor.py")
print("done")
