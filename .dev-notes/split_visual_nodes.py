"""One-shot splitter: workflow/visual_nodes.py -> visual_node_handlers package."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "archium/workflow/visual_nodes.py"
OUT = ROOT / "archium/workflow/visual_node_handlers"

text = SRC.read_text(encoding="utf-8")
lines = text.splitlines(True)


def slice_lines(start: int, end: int) -> str:
    return "".join(lines[start - 1 : end])


OUT.mkdir(parents=True, exist_ok=True)

# --- helpers.py ---
helpers = '''\
"""Shared helpers for visual workflow nodes."""

from __future__ import annotations

from archium.domain.slide import SlideSpec
from archium.domain.visual.deck_composition import DeckCompositionPlan
from archium.domain.visual.design_system import DesignSystem
from archium.workflow.visual_state import VisualWorkflowState


''' + slice_lines(82, 119)

(OUT / "helpers.py").write_text(helpers, encoding="utf-8")

# --- runtime.py ---
runtime = '''\
"""Visual workflow runtime dependencies."""

from __future__ import annotations

from sqlalchemy.orm import Session

from archium.application.pptxgen_renderer_factory import create_pptxgen_renderer
from archium.application.visual.art_direction_service import ArtDirectionService
from archium.application.visual.critic_refinement_service import CriticRefinementService
from archium.application.visual.deck_qa_service import DeckQAService
from archium.application.visual.enhanced_deck_composition_service import (
    EnhancedDeckCompositionService,
)
from archium.application.visual.layout_planning_service import LayoutPlanningService
from archium.application.visual.layout_repair_service import LayoutRepairService
from archium.application.visual.layout_validation_service import LayoutValidationService
from archium.application.visual.scene_repair_service import SceneRepairService
from archium.application.visual.vision import VisionImageGenerationService
from archium.application.visual.visual_critic_service import VisualCriticService
from archium.application.visual.visual_intent_service import VisualIntentService
from archium.application.visual.visual_scene_repair_workflow_service import (
    VisualSceneRepairWorkflowService,
)
from archium.config.settings import Settings
from archium.infrastructure.database.repositories import (
    PresentationRepository,
    ProjectRepository,
    WorkflowRunRepository,
)
from archium.infrastructure.database.visual_repositories import (
    ArtDirectionRepository,
    DesignSystemRepository,
    LayoutPlanRepository,
    RenderSceneRepository,
)
from archium.infrastructure.llm.base import LLMProvider
from archium.infrastructure.renderers.pptxgen_renderer import PptxGenPresentationRenderer


''' + slice_lines(122, 166)

(OUT / "runtime.py").write_text(runtime, encoding="utf-8")

# Shared mixin base pieces for nodes
COMMON_IMPORTS = '''\
"""{doc}"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast
from uuid import UUID

from langgraph.types import interrupt

from archium.application.visual.asset_reference import (
    AssetReferenceContext,
    build_asset_reference_context,
    content_refs_from_plan,
)
from archium.application.visual.layout_locked import preserve_locked_elements
from archium.application.visual.layout_planning_service import (
    capacity_blocker_messages,
    format_layout_decision_warnings,
)
from archium.application.workflow_checkpoint import commit_workflow_checkpoint, finalize_run_state
from archium.domain.enums import (
    ApprovalStatus,
    VisualWorkflowStep,
    WorkflowStatus,
)
from archium.domain.slide import SlideSpec
from archium.domain.slide_design_brief import SlideDesignBrief
from archium.domain.visual.deck_composition import (
    DeckCompositionPlan,
    SlideCompositionDirective,
)
from archium.domain.visual.design_system import DesignSystem
from archium.domain.visual.enums import LayoutValidationStatus
from archium.domain.visual.layout import LayoutPlan
from archium.domain.visual.preferences import VisualPreferences
from archium.domain.visual.validation import LayoutValidationReport
from archium.infrastructure.database.visual_repositories import VisualIntentRepository
from archium.logging import ArchiumLogAdapter, get_logger
from archium.workflow.visual_node_handlers.helpers import (
    _auto_trim_slide_for_capacity,
    composition_plan_from_state,
    effective_design_from_state,
)
from archium.workflow.visual_node_handlers.runtime import VisualWorkflowRuntime
from archium.workflow.visual_serialization import snapshot_visual_state
from archium.workflow.visual_state import VisualWorkflowState
from archium.workflow.visual_validation_routing import (
    format_blocking_warnings,
    report_has_blocking_issues,
    reports_blocking_summary,
)

'''

# base_nodes: __init__, _logger, _persist, _asset_context
base = COMMON_IMPORTS.format(doc="Shared VisualWorkflowNodes base helpers.") + (
    "class VisualNodesBase:\n"
    '    """Shared helpers for visual workflow node mixins."""\n\n'
    + slice_lines(172, 218)
)
(OUT / "base.py").write_text(base, encoding="utf-8")

# context: load through deck composition (220-612) + _load_design_briefs
context = COMMON_IMPORTS.format(doc="Context / art-direction / intent / deck composition nodes.") + (
    "class ContextVisualNodes:\n"
    '    """Load context, design system, art direction, intents, deck plan."""\n\n'
    + slice_lines(220, 612)
)
(OUT / "context_nodes.py").write_text(context, encoding="utf-8")

# layout: 613-1238
layout = COMMON_IMPORTS.format(doc="Layout candidate / select / validate / repair nodes.") + (
    "class LayoutVisualNodes:\n"
    '    """Layout planning, validation, repair, and review gates."""\n\n'
    + slice_lines(613, 1238)
)
(OUT / "layout_nodes.py").write_text(layout, encoding="utf-8")

# render: 1239-end
render = COMMON_IMPORTS.format(doc="Render / critique / scene-repair / finalize nodes.") + (
    "class RenderVisualNodes:\n"
    '    """Render, critique, scene repair, and finalize."""\n\n'
    + slice_lines(1239, 1729)
)
(OUT / "render_nodes.py").write_text(render, encoding="utf-8")

# nodes facade class
nodes = '''\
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
'''
(OUT / "nodes.py").write_text(nodes, encoding="utf-8")

init = '''\
"""Visual workflow node handlers package."""

from archium.workflow.visual_node_handlers.helpers import (
    composition_plan_from_state,
    effective_design_from_state,
)
from archium.workflow.visual_node_handlers.nodes import VisualWorkflowNodes
from archium.workflow.visual_node_handlers.runtime import VisualWorkflowRuntime

__all__ = [
    "VisualWorkflowNodes",
    "VisualWorkflowRuntime",
    "composition_plan_from_state",
    "effective_design_from_state",
]
'''
(OUT / "__init__.py").write_text(init, encoding="utf-8")

shim = '''\
"""LangGraph nodes for the visual composition workflow.

Implementation lives in ``archium.workflow.visual_node_handlers``; this module
re-exports the public surface for existing imports.
"""

from __future__ import annotations

from archium.workflow.visual_node_handlers import (
    VisualWorkflowNodes,
    VisualWorkflowRuntime,
    composition_plan_from_state,
    effective_design_from_state,
)

__all__ = [
    "VisualWorkflowNodes",
    "VisualWorkflowRuntime",
    "composition_plan_from_state",
    "effective_design_from_state",
]
'''
SRC.write_text(shim, encoding="utf-8")
print("done")
for p in sorted(OUT.glob("*.py")):
    print(p.name, sum(1 for _ in p.open(encoding="utf-8")))
print("shim", sum(1 for _ in SRC.open(encoding="utf-8")))
