"""Shared VisualWorkflowNodes base helpers."""

from __future__ import annotations

from uuid import UUID

from archium.application.visual.asset_reference import (
    AssetReferenceContext,
    build_asset_reference_context,
    content_refs_from_plan,
)
from archium.application.workflow_checkpoint import commit_workflow_checkpoint, finalize_run_state
from archium.domain.enums import (
    WorkflowStatus,
)
from archium.domain.visual.layout import LayoutPlan
from archium.logging import ArchiumLogAdapter, get_logger
from archium.workflow.visual_node_handlers.runtime import VisualWorkflowRuntime
from archium.workflow.visual_serialization import snapshot_visual_state
from archium.workflow.visual_state import VisualWorkflowState


class VisualNodesBase:
    """Shared helpers for visual workflow node mixins."""

    def __init__(self, runtime: VisualWorkflowRuntime) -> None:
        self._runtime = runtime

    def _logger(self, state: VisualWorkflowState) -> ArchiumLogAdapter:
        return get_logger(
            __name__,
            operation="visual_workflow",
            workflow_run_id=state.get("workflow_run_id", "-"),
        )

    def _persist(
        self,
        state: VisualWorkflowState,
        *,
        status: WorkflowStatus | None = None,
    ) -> None:
        workflow_run_id = state.get("workflow_run_id")
        if workflow_run_id is None:
            return
        run = self._runtime.workflow_runs.get_by_id(UUID(workflow_run_id))
        if run is None:
            return
        finalize_run_state(run, snapshot_visual_state(state))
        run.errors = list(state.get("errors", []))
        output_files = list(run.output_files)
        for path in state.get("render_paths", []):
            if path and path not in output_files:
                output_files.append(path)
        run.output_files = output_files
        if status is not None:
            run.status = status
        run.touch()
        self._runtime.workflow_runs.update(run)
        commit_workflow_checkpoint(self._runtime.session, self._runtime.settings)

    def _asset_context_for_plan(
        self, state: VisualWorkflowState, plan: LayoutPlan
    ) -> AssetReferenceContext | None:
        project_id_raw = state.get("project_id")
        if not project_id_raw:
            return None
        return build_asset_reference_context(
            self._runtime.session,
            project_id=UUID(str(project_id_raw)),
            content_refs=content_refs_from_plan(plan),
            settings=self._runtime.settings,
        )
