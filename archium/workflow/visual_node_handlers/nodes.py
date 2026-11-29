"""VisualWorkflowNodes — composed mixins for the visual LangGraph."""

from __future__ import annotations

from archium.workflow.visual_node_handlers.base import VisualNodesBase
from archium.workflow.visual_node_handlers.context_nodes import ContextVisualNodes
from archium.workflow.visual_node_handlers.layout_nodes import LayoutVisualNodes
from archium.workflow.visual_node_handlers.render_nodes import RenderVisualNodes
from archium.workflow.visual_node_handlers.runtime import VisualWorkflowRuntime


class VisualWorkflowNodes(
    ContextVisualNodes,
    LayoutVisualNodes,
    RenderVisualNodes,
    VisualNodesBase,
):
    """Node implementations for ArtDirection → Layout → Render."""

    def __init__(self, runtime: VisualWorkflowRuntime) -> None:
        self._runtime = runtime
