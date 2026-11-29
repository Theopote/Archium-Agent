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


class VisualWorkflowRuntime:
    """Dependencies for visual composition workflow nodes."""

    def __init__(
        self,
        session: Session,
        *,
        settings: Settings,
        llm: LLMProvider | None = None,
        pptxgen_renderer: PptxGenPresentationRenderer | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.llm = llm
        self.projects = ProjectRepository(session)
        self.presentations = PresentationRepository(session)
        self.workflow_runs = WorkflowRunRepository(session)
        self.design_systems = DesignSystemRepository(session)
        self.art_directions = ArtDirectionRepository(session)
        self.layout_plans = LayoutPlanRepository(session)
        self.art_direction_service = ArtDirectionService(session, llm=llm)
        self.visual_intent_service = VisualIntentService(session, llm=llm)
        self.vision_image_service = VisionImageGenerationService(session, settings=settings)
        self.layout_planning_service = LayoutPlanningService(session, llm=llm, settings=settings)
        self.layout_validation_service = LayoutValidationService()
        self.layout_repair_service = LayoutRepairService()
        self.visual_critic_service = VisualCriticService(
            llm=llm,
            llm_enabled=bool(getattr(settings, "visual_critic_llm_enabled", False)),
            llm_model=getattr(settings, "visual_critic_llm_model", None),
        )
        self.critic_refinement_service = CriticRefinementService(
            critic=self.visual_critic_service,
        )
        self.render_scenes = RenderSceneRepository(session)
        self.deck_qa_service = DeckQAService()
        self.deck_composition_service = EnhancedDeckCompositionService()
        self.scene_repair_workflow_service = VisualSceneRepairWorkflowService(
            session,
            settings=settings,
            scene_repair=SceneRepairService(),
        )
        self.pptxgen_renderer = pptxgen_renderer or create_pptxgen_renderer(
            settings, session=session
        )
