"""Convert between ORM models and Pydantic domain models."""

from __future__ import annotations

from uuid import UUID

from archium.domain.asset import Asset
from archium.domain.citation import Citation
from archium.domain.concept_direction import ConceptDirection
from archium.domain.concept_visual_prompt import ConceptVisualPrompt
from archium.domain.cultural_narrative import (
    CULTURAL_NARRATIVE_LOGICAL_KEY,
    CulturalNarrativePlan,
)
from archium.domain.delivery_record import DeliveryRecord
from archium.domain.document import DocumentChunk, SourceDocument
from archium.domain.enums import (
    AssetType,
    ConceptDirectionStatus,
    DocumentType,
    ExplorationSessionStatus,
    PlanningSessionStatus,
    ProcessingStatus,
    ProjectOriginMode,
    ProjectStage,
    ProjectStatus,
    ProjectType,
    ReviewCategory,
    ReviewLayer,
    ReviewSeverity,
    ReviewStatus,
    RevisionEntityType,
    RevisionSource,
    WorkflowStatus,
)
from archium.domain.exploration_session import ExplorationSession
from archium.domain.intent.idea_seed import IdeaSeed
from archium.domain.memory import UserPreference
from archium.domain.organization import Organization
from archium.domain.outline_approval_record import OutlineApprovalRecord
from archium.domain.planning_session import PlanningSession
from archium.domain.presentation_manuscript import PresentationManuscript
from archium.domain.project import Project
from archium.domain.project_event import ProjectEvent
from archium.domain.project_knowledge import SourceCitation
from archium.domain.reasoning_artifact import (
    dump_reasoning_storage,
    parse_reasoning_storage,
)
from archium.domain.reference_style import (
    REFERENCE_STYLE_PROFILE_LOGICAL_KEY,
    ReferenceStyleProfile,
)
from archium.domain.renovation_issue import RENOVATION_ISSUE_MAP_LOGICAL_KEY, RenovationIssueMap
from archium.domain.review import ReviewIssue
from archium.domain.revision import EntityRevision
from archium.domain.slide import VisualRequirement
from archium.domain.spatial_design import DesignRule, SpatialIntent
from archium.domain.visual.layout_evidence_item import LayoutEvidenceItem
from archium.domain.visual.vision_generation import ArchitectureImageType, VisionStylePreset
from archium.domain.visual.visual_concept_brief import VisualConceptBrief
from archium.domain.visual_qa import VisualQAReport
from archium.domain.workflow import WorkflowRun
from archium.infrastructure.database.document_models import DocumentChunkORM, SourceDocumentORM
from archium.infrastructure.database.models import (
    AssetORM,
    ConceptDirectionORM,
    CulturalNarrativePlanORM,
    DeliveryRecordORM,
    ExplorationSessionORM,
    LLMTraceORM,
    OrganizationORM,
    OutlineApprovalRecordORM,
    PlanningSessionORM,
    PresentationManuscriptORM,
    ProjectEventORM,
    ProjectORM,
    ReferenceStyleProfileORM,
    RenovationIssueMapORM,
    ReviewIssueORM,
    SlideRevisionORM,
    UserPreferenceORM,
    VisualQAReportORM,
    WorkflowRunORM,
)
from archium.infrastructure.database.visual_models import VisualConceptBriefORM
from archium.infrastructure.llm.trace import LLMTrace


def citations_to_json(citations: list[Citation]) -> list[dict[str, object]]:
    return [c.model_dump(mode="json") for c in citations]


def citations_from_json(data: list[dict[str, object]]) -> list[Citation]:
    return [Citation.model_validate(item) for item in data]


def source_citations_to_json(citations: list[SourceCitation]) -> list[dict[str, object]]:
    return [c.model_dump(mode="json") for c in citations]


def source_citations_from_json(data: list[dict[str, object]]) -> list[SourceCitation]:
    return [SourceCitation.model_validate(item) for item in data]


def visual_requirements_to_json(items: list[VisualRequirement]) -> list[dict[str, object]]:
    return [item.model_dump(mode="json") for item in items]


def visual_requirements_from_json(data: list[dict[str, object]]) -> list[VisualRequirement]:
    return [VisualRequirement.model_validate(item) for item in data]


def evidence_items_to_json(items: list) -> list[dict[str, object]]:
    from archium.domain.visual.layout_evidence_item import LayoutEvidenceItem

    return [item.model_dump(mode="json") for item in items if isinstance(item, LayoutEvidenceItem)]


def evidence_items_from_json(data: list[dict[str, object]]) -> list[LayoutEvidenceItem]:
    from archium.domain.visual.layout_evidence_item import LayoutEvidenceItem

    return [LayoutEvidenceItem.model_validate(item) for item in data]


# ── Project ──────────────────────────────────────────────────


def project_to_domain(orm: ProjectORM) -> Project:
    from archium.domain.intent.intent_evolution import IntentEvolution
    from archium.domain.intent.knowledge_state import KnowledgeState
    from archium.domain.intent.knowledge_state_history import KnowledgeStateHistory

    knowledge = None
    raw_ks = getattr(orm, "knowledge_state_json", None)
    if isinstance(raw_ks, dict) and raw_ks:
        try:
            knowledge = KnowledgeState.model_validate(raw_ks)
        except Exception:
            knowledge = None

    history = KnowledgeStateHistory()
    raw_hist = getattr(orm, "knowledge_state_history_json", None)
    if isinstance(raw_hist, dict):
        try:
            history = KnowledgeStateHistory.model_validate(raw_hist)
        except Exception:
            history = KnowledgeStateHistory()
    elif isinstance(raw_hist, list):
        try:
            history = KnowledgeStateHistory.model_validate({"snapshots": raw_hist})
        except Exception:
            history = KnowledgeStateHistory()

    evolution = IntentEvolution()
    raw_ev = getattr(orm, "intent_evolution_json", None)
    if isinstance(raw_ev, dict):
        try:
            evolution = IntentEvolution.model_validate(raw_ev)
        except Exception:
            evolution = IntentEvolution()
    elif isinstance(raw_ev, list):
        try:
            evolution = IntentEvolution.model_validate({"events": raw_ev})
        except Exception:
            evolution = IntentEvolution()

    return Project(
        id=orm.id,
        name=orm.name,
        code=orm.code,
        description=orm.description,
        project_type=ProjectType(orm.project_type),
        stage=ProjectStage(orm.stage),
        location=orm.location,
        client=orm.client,
        status=ProjectStatus(orm.status),
        origin_mode=ProjectOriginMode(getattr(orm, "origin_mode", "existing_project")),
        organization_id=getattr(orm, "organization_id", None),
        knowledge_state=knowledge,
        knowledge_state_history=history,
        intent_evolution=evolution,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def project_to_orm(domain: Project, orm: ProjectORM | None = None) -> ProjectORM:
    target = orm or ProjectORM(id=domain.id)
    target.name = domain.name
    target.code = domain.code
    target.description = domain.description
    target.project_type = domain.project_type.value
    target.stage = domain.stage.value
    target.location = domain.location
    target.client = domain.client
    target.status = domain.status.value
    target.origin_mode = domain.origin_mode.value
    target.organization_id = domain.organization_id
    target.knowledge_state_json = (
        domain.knowledge_state.model_dump(mode="json") if domain.knowledge_state else None
    )
    target.knowledge_state_history_json = domain.knowledge_state_history.model_dump(
        mode="json"
    )
    target.intent_evolution_json = domain.intent_evolution.model_dump(mode="json")
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


def organization_to_domain(orm: OrganizationORM) -> Organization:
    return Organization(
        id=orm.id,
        name=orm.name,
        slug=orm.slug,
        display_name=orm.display_name or "",
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def organization_to_orm(
    domain: Organization,
    orm: OrganizationORM | None = None,
) -> OrganizationORM:
    target = orm or OrganizationORM(id=domain.id)
    target.name = domain.name.strip()
    slug = (domain.slug or "").strip() or None
    target.slug = slug[:80] if slug else None
    target.display_name = (domain.display_name or "").strip()[:300]
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── SourceDocument ───────────────────────────────────────────


def source_document_to_domain(orm: SourceDocumentORM) -> SourceDocument:
    return SourceDocument(
        id=orm.id,
        project_id=orm.project_id,
        filename=orm.filename,
        original_path=orm.original_path,
        stored_path=orm.stored_path,
        file_type=DocumentType(orm.file_type),
        file_hash=orm.file_hash,
        size_bytes=orm.size_bytes,
        page_count=orm.page_count,
        processing_status=ProcessingStatus(orm.processing_status),
        metadata=orm.metadata_json,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def source_document_to_orm(
    domain: SourceDocument, orm: SourceDocumentORM | None = None
) -> SourceDocumentORM:
    target = orm or SourceDocumentORM(id=domain.id)
    target.project_id = domain.project_id
    target.filename = domain.filename
    target.original_path = domain.original_path
    target.stored_path = domain.stored_path
    target.file_type = domain.file_type.value
    target.file_hash = domain.file_hash
    target.size_bytes = domain.size_bytes
    target.page_count = domain.page_count
    target.processing_status = domain.processing_status.value
    target.metadata_json = domain.metadata
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── DocumentChunk ────────────────────────────────────────────


def document_chunk_to_domain(orm: DocumentChunkORM) -> DocumentChunk:
    return DocumentChunk(
        id=orm.id,
        project_id=orm.project_id,
        document_id=orm.document_id,
        content=orm.content,
        page_number=orm.page_number,
        section_title=orm.section_title,
        content_type=orm.content_type,
        chunk_index=orm.chunk_index,
        metadata=orm.metadata_json,
    )


def document_chunk_to_orm(
    domain: DocumentChunk, orm: DocumentChunkORM | None = None
) -> DocumentChunkORM:
    target = orm or DocumentChunkORM(id=domain.id)
    target.project_id = domain.project_id
    target.document_id = domain.document_id
    target.content = domain.content
    target.page_number = domain.page_number
    target.section_title = domain.section_title
    target.content_type = domain.content_type
    target.chunk_index = domain.chunk_index
    target.metadata_json = domain.metadata
    return target


def presentation_manuscript_to_domain(orm: PresentationManuscriptORM) -> PresentationManuscript:
    payload = dict(orm.payload_json or {})
    payload.update(
        {
            "id": orm.id,
            "project_id": orm.project_id,
            "presentation_id": orm.presentation_id,
            "title": orm.title,
            "status": orm.status,
            "version": orm.version,
            "lineage_id": orm.lineage_id,
            "logical_key": orm.logical_key,
            "created_at": orm.created_at,
            "updated_at": orm.updated_at,
        }
    )
    return PresentationManuscript.model_validate(payload)


def presentation_manuscript_to_orm(
    domain: PresentationManuscript,
    orm: PresentationManuscriptORM | None = None,
) -> PresentationManuscriptORM:
    target = orm or PresentationManuscriptORM(id=domain.id)
    target.project_id = domain.project_id
    target.presentation_id = domain.presentation_id
    target.title = domain.title
    target.status = domain.status.value
    target.version = domain.version
    target.lineage_id = domain.lineage_id
    target.logical_key = domain.logical_key
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    payload = domain.model_dump(mode="json")
    for key in (
        "id",
        "project_id",
        "presentation_id",
        "title",
        "status",
        "version",
        "lineage_id",
        "logical_key",
        "created_at",
        "updated_at",
    ):
        payload.pop(key, None)
    target.payload_json = payload
    return target


    return target


# ── CulturalNarrativePlan ─────────────────────────────────────


def _cultural_narrative_payload_from_domain(plan: CulturalNarrativePlan) -> dict[str, object]:
    data = plan.model_dump(mode="json")
    for key in (
        "id",
        "project_id",
        "version",
        "approval_status",
        "lineage_id",
        "logical_key",
        "created_at",
        "updated_at",
    ):
        data.pop(key, None)
    return data


def cultural_narrative_plan_to_domain(orm: CulturalNarrativePlanORM) -> CulturalNarrativePlan:
    payload = dict(orm.payload_json or {})
    lineage_id = orm.lineage_id or orm.id
    logical_key = orm.logical_key or CULTURAL_NARRATIVE_LOGICAL_KEY
    return CulturalNarrativePlan.model_validate(
        {
            **payload,
            "id": orm.id,
            "project_id": orm.project_id,
            "version": orm.version,
            "approval_status": orm.approval_status,
            "lineage_id": lineage_id,
            "logical_key": logical_key,
            "created_at": orm.created_at,
            "updated_at": orm.updated_at,
        }
    )


def cultural_narrative_plan_to_orm(
    domain: CulturalNarrativePlan,
    orm: CulturalNarrativePlanORM | None = None,
) -> CulturalNarrativePlanORM:
    target = orm or CulturalNarrativePlanORM(id=domain.id)
    target.project_id = domain.project_id
    target.payload_json = _cultural_narrative_payload_from_domain(domain)
    target.version = domain.version
    target.approval_status = domain.approval_status.value
    target.lineage_id = domain.lineage_id
    target.logical_key = domain.logical_key
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── RenovationIssueMap ─────────────────────────────────────────


def _renovation_issue_map_payload_from_domain(plan: RenovationIssueMap) -> dict[str, object]:
    data = plan.model_dump(mode="json")
    for key in (
        "id",
        "project_id",
        "version",
        "approval_status",
        "lineage_id",
        "logical_key",
        "created_at",
        "updated_at",
    ):
        data.pop(key, None)
    return data


def renovation_issue_map_to_domain(orm: RenovationIssueMapORM) -> RenovationIssueMap:
    payload = dict(orm.payload_json or {})
    lineage_id = orm.lineage_id or orm.id
    logical_key = orm.logical_key or RENOVATION_ISSUE_MAP_LOGICAL_KEY
    return RenovationIssueMap.model_validate(
        {
            **payload,
            "id": orm.id,
            "project_id": orm.project_id,
            "version": orm.version,
            "approval_status": orm.approval_status,
            "lineage_id": lineage_id,
            "logical_key": logical_key,
            "created_at": orm.created_at,
            "updated_at": orm.updated_at,
        }
    )


def renovation_issue_map_to_orm(
    domain: RenovationIssueMap,
    orm: RenovationIssueMapORM | None = None,
) -> RenovationIssueMapORM:
    target = orm or RenovationIssueMapORM(id=domain.id)
    target.project_id = domain.project_id
    target.payload_json = _renovation_issue_map_payload_from_domain(domain)
    target.version = domain.version
    target.approval_status = domain.approval_status.value
    target.lineage_id = domain.lineage_id
    target.logical_key = domain.logical_key
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── ReferenceStyleProfile ──────────────────────────────────────


def _reference_style_profile_payload_from_domain(
    profile: ReferenceStyleProfile,
) -> dict[str, object]:
    data = profile.model_dump(mode="json")
    for key in (
        "id",
        "project_id",
        "version",
        "approval_status",
        "lineage_id",
        "logical_key",
        "created_at",
        "updated_at",
    ):
        data.pop(key, None)
    return data


def reference_style_profile_to_domain(orm: ReferenceStyleProfileORM) -> ReferenceStyleProfile:
    payload = dict(orm.payload_json or {})
    lineage_id = orm.lineage_id or orm.id
    logical_key = orm.logical_key or REFERENCE_STYLE_PROFILE_LOGICAL_KEY
    return ReferenceStyleProfile.model_validate(
        {
            **payload,
            "id": orm.id,
            "project_id": orm.project_id,
            "version": orm.version,
            "approval_status": orm.approval_status,
            "lineage_id": lineage_id,
            "logical_key": logical_key,
            "created_at": orm.created_at,
            "updated_at": orm.updated_at,
        }
    )


def reference_style_profile_to_orm(
    domain: ReferenceStyleProfile,
    orm: ReferenceStyleProfileORM | None = None,
) -> ReferenceStyleProfileORM:
    target = orm or ReferenceStyleProfileORM(id=domain.id)
    target.project_id = domain.project_id
    target.payload_json = _reference_style_profile_payload_from_domain(domain)
    target.version = domain.version
    target.approval_status = domain.approval_status.value
    target.lineage_id = domain.lineage_id
    target.logical_key = domain.logical_key
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── Asset ──────────────────────────────────────────────────────


def asset_to_domain(orm: AssetORM) -> Asset:
    return Asset(
        id=orm.id,
        project_id=orm.project_id,
        document_id=orm.document_id,
        filename=orm.filename,
        path=orm.path,
        asset_type=AssetType(orm.asset_type),
        width=orm.width,
        height=orm.height,
        page_number=orm.page_number,
        description=orm.description,
        tags=list(orm.tags_json),
        quality_score=orm.quality_score,
        metadata=orm.metadata_json,
    )


def asset_to_orm(domain: Asset, orm: AssetORM | None = None) -> AssetORM:
    target = orm or AssetORM(id=domain.id)
    target.project_id = domain.project_id
    target.document_id = domain.document_id
    target.filename = domain.filename
    target.path = domain.path
    target.asset_type = domain.asset_type.value
    target.width = domain.width
    target.height = domain.height
    target.page_number = domain.page_number
    target.description = domain.description
    target.tags_json = list(domain.tags)
    target.quality_score = domain.quality_score
    target.metadata_json = domain.metadata
    return target


# ── ReviewIssue ────────────────────────────────────────────────


def review_issue_to_domain(orm: ReviewIssueORM) -> ReviewIssue:
    return ReviewIssue(
        id=orm.id,
        presentation_id=orm.presentation_id,
        slide_id=orm.slide_id,
        reviewer_layer=ReviewLayer(getattr(orm, "reviewer_layer", ReviewLayer.CONTENT.value)),
        category=ReviewCategory(orm.category),
        severity=ReviewSeverity(orm.severity),
        rule_code=getattr(orm, "rule_code", "LEGACY.UNSPECIFIED"),
        title=orm.title,
        description=orm.description,
        suggestion=orm.suggestion,
        auto_fixable=orm.auto_fixable,
        status=ReviewStatus(orm.status),
        confidence=orm.confidence,
        detection_method=orm.detection_method,
        requires_confirmation=orm.requires_confirmation,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def review_issue_to_orm(domain: ReviewIssue, orm: ReviewIssueORM | None = None) -> ReviewIssueORM:
    target = orm or ReviewIssueORM(id=domain.id)
    target.presentation_id = domain.presentation_id
    target.slide_id = domain.slide_id
    target.reviewer_layer = domain.reviewer_layer.value
    target.category = domain.category.value
    target.severity = domain.severity.value
    target.rule_code = domain.rule_code
    target.title = domain.title
    target.description = domain.description
    target.suggestion = domain.suggestion
    target.auto_fixable = domain.auto_fixable
    target.status = domain.status.value
    target.confidence = domain.confidence
    target.detection_method = domain.detection_method
    target.requires_confirmation = domain.requires_confirmation
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


def visual_qa_report_to_domain(orm: VisualQAReportORM) -> VisualQAReport:
    payload = dict(orm.report_json)
    payload.setdefault("analyzer_version", orm.analyzer_version)
    payload.setdefault("file_hash", orm.file_hash)
    return VisualQAReport.model_validate(payload)


def visual_qa_report_to_orm(
    report: VisualQAReport,
    *,
    file_hash: str,
    analyzer_version: str,
    orm: VisualQAReportORM | None = None,
) -> VisualQAReportORM:
    target = orm or VisualQAReportORM()
    target.asset_id = report.asset_id
    target.file_hash = file_hash
    target.analyzer_version = analyzer_version
    target.report_json = report.model_dump(mode="json")
    return target


# ── UserPreference ─────────────────────────────────────────────


def user_preference_to_domain(orm: UserPreferenceORM) -> UserPreference:
    return UserPreference(
        id=orm.id,
        key=orm.key,
        value=orm.value_json,
        project_id=orm.project_id,
        description=orm.description,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def user_preference_to_orm(
    domain: UserPreference, orm: UserPreferenceORM | None = None
) -> UserPreferenceORM:
    target = orm or UserPreferenceORM(id=domain.id)
    target.key = domain.key
    target.value_json = domain.value
    target.project_id = domain.project_id
    target.description = domain.description
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── WorkflowRun ────────────────────────────────────────────────


def workflow_run_to_domain(orm: WorkflowRunORM) -> WorkflowRun:
    return WorkflowRun(
        id=orm.id,
        project_id=orm.project_id,
        presentation_id=orm.presentation_id,
        status=WorkflowStatus(orm.status),
        state=dict(orm.state_json),
        errors=list(orm.errors_json),
        output_files=list(orm.output_files_json),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def workflow_run_to_orm(domain: WorkflowRun, orm: WorkflowRunORM | None = None) -> WorkflowRunORM:
    target = orm or WorkflowRunORM(id=domain.id)
    target.project_id = domain.project_id
    target.presentation_id = domain.presentation_id
    target.status = domain.status.value
    target.state_json = dict(domain.state)
    target.errors_json = list(domain.errors)
    target.output_files_json = list(domain.output_files)
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


def planning_session_to_domain(orm: PlanningSessionORM) -> PlanningSession:
    return PlanningSession(
        id=orm.id,
        project_id=orm.project_id,
        status=PlanningSessionStatus(orm.status),
        current_mission_id=orm.current_mission_id,
        workflow_run_id=orm.workflow_run_id,
        presentation_id=orm.presentation_id,
        user_task_description=orm.user_task_description or "",
        origin_mode=ProjectOriginMode(getattr(orm, "origin_mode", "existing_project")),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def planning_session_to_orm(
    domain: PlanningSession,
    orm: PlanningSessionORM | None = None,
) -> PlanningSessionORM:
    target = orm or PlanningSessionORM(id=domain.id)
    target.project_id = domain.project_id
    target.status = domain.status.value
    target.current_mission_id = domain.current_mission_id
    target.workflow_run_id = domain.workflow_run_id
    target.presentation_id = domain.presentation_id
    target.user_task_description = domain.user_task_description
    target.origin_mode = domain.origin_mode.value
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


def entity_revision_to_domain(orm: SlideRevisionORM) -> EntityRevision:
    return EntityRevision(
        id=orm.id,
        entity_type=RevisionEntityType(orm.entity_type),
        entity_id=orm.entity_id,
        lineage_id=orm.lineage_id,
        presentation_id=orm.presentation_id,
        revision_number=orm.revision_number,
        change_source=RevisionSource(orm.change_source),
        snapshot=dict(orm.snapshot_json),
        note=orm.note,
        actor=orm.actor,
        created_at=orm.created_at,
    )


def entity_revision_to_orm(
    domain: EntityRevision,
    orm: SlideRevisionORM | None = None,
) -> SlideRevisionORM:
    target = orm or SlideRevisionORM(id=domain.id)
    target.entity_type = domain.entity_type.value
    target.entity_id = domain.entity_id
    target.lineage_id = domain.lineage_id
    target.presentation_id = domain.presentation_id
    target.revision_number = domain.revision_number
    target.change_source = domain.change_source.value
    target.snapshot_json = dict(domain.snapshot)
    target.note = domain.note
    target.actor = domain.actor
    if domain.created_at is not None:
        target.created_at = domain.created_at
    return target


slide_revision_to_domain = entity_revision_to_domain
slide_revision_to_orm = entity_revision_to_orm


def delivery_record_to_domain(orm: DeliveryRecordORM) -> DeliveryRecord:
    return DeliveryRecord(
        id=orm.id,
        project_id=orm.project_id,
        presentation_id=orm.presentation_id,
        revision_id=orm.revision_id,
        artifact_kind=orm.artifact_kind,
        derived_from_artifact_ids=[UUID(value) for value in orm.derived_from_artifact_ids_json],
        generator_version=orm.generator_version,
        font_manifest_hash=orm.font_manifest_hash,
        theme_version=orm.theme_version,
        export_policy=orm.export_policy,
        format=orm.format,
        file_uri=orm.file_uri,
        file_hash=orm.file_hash or "",
        qa_status=orm.qa_status or "unknown",
        round_trip_report_json=getattr(orm, "round_trip_report_json", None),
        exported_at=orm.exported_at,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def delivery_record_to_orm(
    domain: DeliveryRecord,
    orm: DeliveryRecordORM | None = None,
) -> DeliveryRecordORM:
    target = orm or DeliveryRecordORM(id=domain.id)
    target.project_id = domain.project_id
    target.presentation_id = domain.presentation_id
    target.revision_id = domain.revision_id
    target.artifact_kind = domain.artifact_kind
    target.derived_from_artifact_ids_json = [
        str(value) for value in domain.derived_from_artifact_ids
    ]
    target.generator_version = domain.generator_version
    target.font_manifest_hash = domain.font_manifest_hash
    target.theme_version = domain.theme_version
    target.export_policy = domain.export_policy
    target.format = domain.format
    target.file_uri = domain.file_uri
    target.file_hash = domain.file_hash
    target.qa_status = domain.qa_status
    target.round_trip_report_json = domain.round_trip_report_json
    target.exported_at = domain.exported_at
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target


def concept_direction_to_domain(orm: ConceptDirectionORM) -> ConceptDirection:
    visual_raw = getattr(orm, "visual_prompt_json", None)
    visual = None
    if isinstance(visual_raw, dict) and visual_raw:
        try:
            parsed = ConceptVisualPrompt.model_validate(visual_raw)
            if not parsed.is_empty():
                visual = parsed
        except Exception:
            visual = None
    rationale_raw = getattr(orm, "design_rationale_json", None)
    rationale = None
    reasoning = None
    if isinstance(rationale_raw, dict) and rationale_raw:
        rationale, reasoning = parse_reasoning_storage(
            rationale_raw,
            project_id=orm.project_id,
            direction_id=orm.id,
        )
    spatial_raw = getattr(orm, "spatial_intent_json", None)
    spatial = None
    if isinstance(spatial_raw, dict) and spatial_raw:
        try:
            parsed_spatial = SpatialIntent.model_validate(spatial_raw)
            if not parsed_spatial.is_empty():
                spatial = parsed_spatial
        except Exception as exc:
            from archium.logging import get_logger, log_best_effort

            log_best_effort(
                get_logger(__name__, operation="mappers"),
                "concept direction spatial_intent validate",
                exc,
            )
            spatial = None
    rules_raw = getattr(orm, "design_rules_json", None) or []
    rules: list[DesignRule] = []
    if isinstance(rules_raw, list):
        for item in rules_raw:
            if not isinstance(item, dict):
                continue
            try:
                rule = DesignRule.model_validate(item)
            except Exception as exc:
                from archium.logging import get_logger, log_best_effort

                log_best_effort(
                    get_logger(__name__, operation="mappers"),
                    "concept direction design_rule validate",
                    exc,
                )
                continue
            if not rule.is_empty():
                rules.append(rule)
    return ConceptDirection(
        id=orm.id,
        project_id=orm.project_id,
        exploration_session_id=orm.exploration_session_id,
        mission_id=orm.mission_id,
        title=orm.title,
        summary=orm.summary or "",
        theme=orm.theme or "",
        spatial_idea=orm.spatial_idea or "",
        spatial_strategy=getattr(orm, "spatial_strategy", None) or "",
        formal_language=getattr(orm, "formal_language", None) or "",
        material_strategy=getattr(orm, "material_strategy", None) or "",
        reference_dna=list(getattr(orm, "reference_dna_json", None) or []),
        reference_case_ids=list(getattr(orm, "reference_case_ids_json", None) or []),
        visual_prompt=visual,
        design_rationale=rationale,
        reasoning=reasoning,
        spatial_intent=spatial,
        design_rules=rules,
        experience_focus=orm.experience_focus or "",
        differentiator=orm.differentiator or "",
        open_questions=list(orm.open_questions_json or []),
        risks=list(orm.risks_json or []),
        status=ConceptDirectionStatus(orm.status),
        sort_order=orm.sort_order or 0,
        source=orm.source or "generated",
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def concept_direction_to_orm(
    domain: ConceptDirection,
    orm: ConceptDirectionORM | None = None,
) -> ConceptDirectionORM:
    target = orm or ConceptDirectionORM(id=domain.id)
    target.project_id = domain.project_id
    target.exploration_session_id = domain.exploration_session_id
    target.mission_id = domain.mission_id
    target.title = domain.title
    target.summary = domain.summary
    target.theme = domain.theme
    target.spatial_idea = domain.spatial_idea
    target.spatial_strategy = domain.spatial_strategy
    target.formal_language = domain.formal_language
    target.material_strategy = domain.material_strategy
    target.reference_dna_json = list(domain.reference_dna)
    target.reference_case_ids_json = list(domain.reference_case_ids)
    target.visual_prompt_json = (
        domain.visual_prompt.model_dump(mode="json")
        if domain.visual_prompt is not None and not domain.visual_prompt.is_empty()
        else None
    )
    target.design_rationale_json = dump_reasoning_storage(
        reasoning=domain.reasoning,
        design_rationale=domain.design_rationale,
    )
    target.spatial_intent_json = (
        domain.spatial_intent.model_dump(mode="json")
        if domain.spatial_intent is not None and not domain.spatial_intent.is_empty()
        else None
    )
    target.design_rules_json = [
        rule.model_dump(mode="json")
        for rule in domain.design_rules
        if not rule.is_empty()
    ]
    target.experience_focus = domain.experience_focus
    target.differentiator = domain.differentiator
    target.open_questions_json = list(domain.open_questions)
    target.risks_json = list(domain.risks)
    target.status = domain.status.value
    target.sort_order = domain.sort_order
    target.source = domain.source
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target


def exploration_session_to_domain(orm: ExplorationSessionORM) -> ExplorationSession:
    seed: IdeaSeed | None = None
    raw_json = getattr(orm, "idea_seed_json", None)
    if isinstance(raw_json, dict) and raw_json.get("raw_input"):
        seed = IdeaSeed.model_validate(raw_json)
    elif isinstance(raw_json, str) and raw_json.strip():
        import json

        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict) and parsed.get("raw_input"):
                seed = IdeaSeed.model_validate(parsed)
        except json.JSONDecodeError:
            seed = None
    if seed is None:
        seed = IdeaSeed.from_raw(orm.idea_text or "legacy", source="legacy_backfill")
    return ExplorationSession(
        id=orm.id,
        project_id=orm.project_id,
        idea_text=seed.raw_input,
        idea_seed=seed,
        status=ExplorationSessionStatus(orm.status),
        selected_direction_id=orm.selected_direction_id,
        mission_id=orm.mission_id,
        source=orm.source or "genesis",
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def exploration_session_to_orm(
    domain: ExplorationSession,
    orm: ExplorationSessionORM | None = None,
) -> ExplorationSessionORM:
    target = orm or ExplorationSessionORM(id=domain.id)
    seed = domain.idea_seed or IdeaSeed.from_raw(domain.idea_text)
    target.project_id = domain.project_id
    target.idea_text = seed.raw_input
    target.idea_seed_json = seed.model_dump(mode="json")
    target.status = domain.status.value
    target.selected_direction_id = domain.selected_direction_id
    target.mission_id = domain.mission_id
    target.source = domain.source
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target


def visual_concept_brief_to_domain(orm: VisualConceptBriefORM) -> VisualConceptBrief:
    style = orm.style_preset or VisionStylePreset.SOFT_ATMOSPHERE.value
    try:
        style_preset: VisionStylePreset | str = VisionStylePreset(style)
    except ValueError:
        style_preset = style
    return VisualConceptBrief(
        id=orm.id,
        project_id=orm.project_id,
        mission_id=orm.mission_id,
        concept_direction_id=orm.concept_direction_id,
        title=orm.title,
        composition_intent=orm.composition_intent or "",
        atmosphere=orm.atmosphere or "",
        diagram_intent=orm.diagram_intent or "",
        image_type=ArchitectureImageType(orm.image_type or "concept_sketch"),
        style_preset=style_preset,
        subject=orm.subject or "",
        elements=list(orm.elements_json or []),
        avoid=list(orm.avoid_json or []),
        compiled_prompt=orm.compiled_prompt or "",
        status=orm.status or "draft",
        asset_id=orm.asset_id,
        image_path=orm.image_path,
        error_message=orm.error_message,
        generated_at=orm.generated_at,
        extra_json=dict(orm.extra_json or {}),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def visual_concept_brief_to_orm(
    domain: VisualConceptBrief,
    orm: VisualConceptBriefORM | None = None,
) -> VisualConceptBriefORM:
    target = orm or VisualConceptBriefORM(id=domain.id)
    target.project_id = domain.project_id
    target.mission_id = domain.mission_id
    target.concept_direction_id = domain.concept_direction_id
    target.title = domain.title
    target.composition_intent = domain.composition_intent
    target.atmosphere = domain.atmosphere
    target.diagram_intent = domain.diagram_intent
    target.image_type = domain.image_type.value
    target.style_preset = (
        domain.style_preset.value
        if isinstance(domain.style_preset, VisionStylePreset)
        else str(domain.style_preset)
    )
    target.subject = domain.subject
    target.elements_json = list(domain.elements)
    target.avoid_json = list(domain.avoid)
    target.compiled_prompt = domain.compiled_prompt
    target.status = domain.status
    target.asset_id = domain.asset_id
    target.image_path = domain.image_path
    target.error_message = domain.error_message
    target.generated_at = domain.generated_at
    target.extra_json = dict(domain.extra_json)
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target


def outline_approval_record_to_domain(
    orm: OutlineApprovalRecordORM,
) -> OutlineApprovalRecord:
    return OutlineApprovalRecord(
        id=orm.id,
        outline_id=orm.outline_id,
        presentation_id=orm.presentation_id,
        project_id=orm.project_id,
        outline_revision=orm.outline_revision,
        outline_hash=orm.outline_hash,
        approved_by=orm.approved_by,
        approved_at=orm.approved_at,
        superseded_at=orm.superseded_at,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def outline_approval_record_to_orm(
    domain: OutlineApprovalRecord,
    orm: OutlineApprovalRecordORM | None = None,
) -> OutlineApprovalRecordORM:
    target = orm or OutlineApprovalRecordORM(id=domain.id)
    target.outline_id = domain.outline_id
    target.presentation_id = domain.presentation_id
    target.project_id = domain.project_id
    target.outline_revision = domain.outline_revision
    target.outline_hash = domain.outline_hash
    target.approved_by = domain.approved_by
    target.approved_at = domain.approved_at
    target.superseded_at = domain.superseded_at
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target


def project_event_to_domain(orm: ProjectEventORM) -> ProjectEvent:
    from archium.domain.project_event import (
        ProjectEvent,
        ProjectEventActor,
        ProjectEventType,
    )

    try:
        event_type = ProjectEventType(orm.event_type)
    except ValueError:
        event_type = ProjectEventType.OTHER
    try:
        actor = ProjectEventActor(orm.actor)
    except ValueError:
        actor = ProjectEventActor.SYSTEM
    return ProjectEvent(
        id=orm.id,
        project_id=orm.project_id,
        at=orm.at,
        actor=actor,
        event_type=event_type,
        summary=orm.summary,
        payload=dict(orm.payload_json or {}),
        dedupe_key=orm.dedupe_key or "",
        source=orm.source or "",
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def project_event_to_orm(
    domain: ProjectEvent,
    orm: ProjectEventORM | None = None,
) -> ProjectEventORM:
    from archium.infrastructure.database.models import ProjectEventORM

    target = orm or ProjectEventORM(id=domain.id)
    target.project_id = domain.project_id
    target.at = domain.at
    target.actor = domain.actor.value
    target.event_type = domain.event_type.value
    target.summary = domain.summary
    target.payload_json = dict(domain.payload or {})
    target.dedupe_key = domain.dedupe_key or ""
    target.source = domain.source or ""
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target


def llm_trace_to_orm(trace: LLMTrace) -> LLMTraceORM:
    from uuid import UUID, uuid4

    from archium.infrastructure.database.models import LLMTraceORM

    project_id = None
    if trace.project_id:
        try:
            project_id = UUID(str(trace.project_id))
        except ValueError:
            project_id = None
    return LLMTraceORM(
        id=uuid4(),
        request_id=trace.request_id[:40],
        project_id=project_id,
        provider=(trace.provider or "")[:80],
        model=(trace.model or "")[:120],
        capability=(trace.capability or None),
        model_role=(trace.model_role or None),
        prompt_version=(trace.prompt_version or None),
        prompt_tokens=trace.prompt_tokens,
        completion_tokens=trace.completion_tokens,
        total_tokens=trace.total_tokens,
        latency_ms=trace.latency_ms,
        success=bool(trace.success),
        error_type=trace.error_type,
        metadata_json={str(k): str(v) for k, v in (trace.metadata or {}).items()},
    )


def llm_trace_orm_to_dataclass(orm: LLMTraceORM) -> LLMTrace:
    from archium.infrastructure.llm.trace import LLMTrace

    return LLMTrace(
        request_id=orm.request_id,
        provider=orm.provider,
        model=orm.model,
        capability=orm.capability,
        model_role=orm.model_role,
        prompt_version=orm.prompt_version,
        project_id=str(orm.project_id) if orm.project_id else None,
        prompt_tokens=orm.prompt_tokens,
        completion_tokens=orm.completion_tokens,
        total_tokens=orm.total_tokens,
        latency_ms=orm.latency_ms,
        success=bool(orm.success),
        error_type=orm.error_type,
        metadata={str(k): str(v) for k, v in (orm.metadata_json or {}).items()},
    )

# Aggregate splits (compat re-exports)
from archium.infrastructure.database.access_mappers import (  # noqa: E402, F401
    project_invite_to_domain,
    project_invite_to_orm,
    project_member_to_domain,
    project_member_to_orm,
)
from archium.infrastructure.database.job_mappers import (  # noqa: E402, F401
    artifact_job_to_domain,
    artifact_job_to_orm,
    background_job_to_domain,
    background_job_to_orm,
)
from archium.infrastructure.database.knowledge_mappers import (  # noqa: E402, F401
    architecture_case_to_domain,
    architecture_case_to_orm,
    confirmed_knowledge_edge_to_domain,
    confirmed_knowledge_edge_to_orm,
    project_fact_to_domain,
    project_fact_to_orm,
    project_knowledge_item_to_domain,
    project_knowledge_item_to_orm,
)
from archium.infrastructure.database.presentation_mappers import (  # noqa: E402, F401
    chapter_to_domain,
    chapter_to_orm,
    outline_plan_to_domain,
    outline_plan_to_orm,
    presentation_brief_to_domain,
    presentation_brief_to_orm,
    presentation_to_domain,
    presentation_to_orm,
    slide_to_domain,
    slide_to_orm,
    storyline_to_domain,
    storyline_to_orm,
)
