"""ORM ↔ domain mappers for presentation deck artifacts.

Presentation, Brief, Storyline/Chapter, OutlinePlan, and SlideSpec.
"""

from __future__ import annotations

from uuid import UUID

from archium.domain.enums import (
    ApprovalStatus,
    DeckDeliveryStatus,
    OutlineAudienceMode,
    PresentationStatus,
    PresentationType,
    SlideDeliveryStatus,
    SlideStatus,
    SlideType,
)
from archium.domain.narrative_arc import NarrativeArc
from archium.domain.outline import OUTLINE_LOGICAL_KEY, OutlinePlan, OutlineSection
from archium.domain.presentation import (
    BRIEF_LOGICAL_KEY,
    STORYLINE_LOGICAL_KEY,
    Chapter,
    Presentation,
    PresentationBrief,
    Storyline,
)
from archium.domain.project_knowledge import SourceCitation
from archium.domain.slide import SlideSpec, VisualRequirement, build_slide_logical_key
from archium.domain.slide_asset_binding import SlideAssetBinding
from archium.domain.slide_design_brief import SlideDesignBrief
from archium.domain.slide_intent import SlideIntent
from archium.domain.visual.layout_evidence_item import LayoutEvidenceItem
from archium.domain.visual.visual_grammar import coerce_page_archetype
from archium.infrastructure.database.presentation_models import (
    ChapterORM,
    OutlinePlanORM,
    PresentationBriefORM,
    PresentationORM,
    SlideORM,
    StorylineORM,
)


def visual_requirements_to_json(items: list[VisualRequirement]) -> list[dict[str, object]]:
    return [item.model_dump(mode="json") for item in items]


def visual_requirements_from_json(data: list[dict[str, object]]) -> list[VisualRequirement]:
    return [VisualRequirement.model_validate(item) for item in data]


def evidence_items_to_json(items: list) -> list[dict[str, object]]:
    return [
        item.model_dump(mode="json")
        for item in items
        if isinstance(item, LayoutEvidenceItem)
    ]


def evidence_items_from_json(data: list[dict[str, object]]) -> list[LayoutEvidenceItem]:
    return [LayoutEvidenceItem.model_validate(item) for item in data]


def source_citations_to_json(citations: list[SourceCitation]) -> list[dict[str, object]]:
    return [c.model_dump(mode="json") for c in citations]


def source_citations_from_json(data: list[dict[str, object]]) -> list[SourceCitation]:
    return [SourceCitation.model_validate(item) for item in data]


def presentation_to_domain(orm: PresentationORM) -> Presentation:
    raw_delivery = getattr(orm, "delivery_status", None) or "ready"
    try:
        delivery_status = DeckDeliveryStatus(raw_delivery)
    except ValueError:
        delivery_status = DeckDeliveryStatus.READY
    return Presentation(
        id=orm.id,
        project_id=orm.project_id,
        title=orm.title,
        status=PresentationStatus(orm.status),
        delivery_status=delivery_status,
        description=orm.description,
        current_brief_id=orm.current_brief_id,
        current_storyline_id=orm.current_storyline_id,
        current_outline_id=orm.current_outline_id,
        mission_id=getattr(orm, "mission_id", None),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def presentation_to_orm(
    domain: Presentation, orm: PresentationORM | None = None
) -> PresentationORM:
    target = orm or PresentationORM(id=domain.id)
    target.project_id = domain.project_id
    target.title = domain.title
    target.status = domain.status.value
    target.delivery_status = domain.delivery_status.value
    target.description = domain.description
    target.current_brief_id = domain.current_brief_id
    target.current_storyline_id = domain.current_storyline_id
    target.current_outline_id = domain.current_outline_id
    target.mission_id = domain.mission_id
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── PresentationBrief ──────────────────────────────────────────


def presentation_brief_to_domain(orm: PresentationBriefORM) -> PresentationBrief:
    from archium.domain.presentation_intent import PresentationIntent

    lineage_id = orm.lineage_id or orm.id
    logical_key = orm.logical_key or BRIEF_LOGICAL_KEY
    intent_raw = getattr(orm, "presentation_intent_json", None)
    intent = None
    if isinstance(intent_raw, dict):
        try:
            intent = PresentationIntent.model_validate(intent_raw)
        except Exception:
            intent = None
    return PresentationBrief(
        id=orm.id,
        project_id=orm.project_id,
        presentation_id=orm.presentation_id,
        lineage_id=lineage_id,
        logical_key=logical_key,
        title=orm.title,
        presentation_type=PresentationType(orm.presentation_type),
        audience=orm.audience,
        purpose=orm.purpose,
        duration_minutes=orm.duration_minutes,
        target_slide_count=orm.target_slide_count,
        core_message=orm.core_message,
        decisions_required=list(orm.decisions_required_json),
        audience_concerns=list(orm.audience_concerns_json),
        tone=orm.tone,
        required_sections=list(orm.required_sections_json),
        excluded_topics=list(orm.excluded_topics_json),
        language=orm.language,
        version=orm.version,
        approval_status=ApprovalStatus(orm.approval_status),
        presentation_intent=intent,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def presentation_brief_to_orm(
    domain: PresentationBrief, orm: PresentationBriefORM | None = None
) -> PresentationBriefORM:
    target = orm or PresentationBriefORM(id=domain.id)
    target.project_id = domain.project_id
    target.presentation_id = domain.presentation_id
    target.title = domain.title
    target.presentation_type = domain.presentation_type.value
    target.audience = domain.audience
    target.purpose = domain.purpose
    target.duration_minutes = domain.duration_minutes
    target.target_slide_count = domain.target_slide_count
    target.core_message = domain.core_message
    target.decisions_required_json = list(domain.decisions_required)
    target.audience_concerns_json = list(domain.audience_concerns)
    target.tone = domain.tone
    target.required_sections_json = list(domain.required_sections)
    target.excluded_topics_json = list(domain.excluded_topics)
    target.language = domain.language
    target.version = domain.version
    target.approval_status = domain.approval_status.value
    target.lineage_id = domain.lineage_id
    target.logical_key = domain.logical_key
    target.presentation_intent_json = (
        domain.presentation_intent.model_dump(mode="json")
        if domain.presentation_intent is not None
        and not domain.presentation_intent.is_empty()
        else None
    )
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── Storyline & Chapter ────────────────────────────────────────


def chapter_to_domain(orm: ChapterORM) -> Chapter:
    return Chapter(
        id=orm.chapter_key,
        title=orm.title,
        purpose=orm.purpose,
        key_message=orm.key_message,
        order=orm.order,
        estimated_slide_count=orm.estimated_slide_count,
    )


def chapter_to_orm(domain: Chapter, storyline_id: UUID, orm: ChapterORM | None = None) -> ChapterORM:
    target = orm or ChapterORM()
    target.storyline_id = storyline_id
    target.chapter_key = domain.id
    target.title = domain.title
    target.purpose = domain.purpose
    target.key_message = domain.key_message
    target.order = domain.order
    target.estimated_slide_count = domain.estimated_slide_count
    return target


def storyline_to_domain(orm: StorylineORM) -> Storyline:
    lineage_id = orm.lineage_id or orm.id
    logical_key = orm.logical_key or STORYLINE_LOGICAL_KEY
    arc_payload = getattr(orm, "narrative_arc_json", None)
    narrative_arc = NarrativeArc.model_validate(arc_payload) if arc_payload else None
    return Storyline(
        id=orm.id,
        presentation_id=orm.presentation_id,
        lineage_id=lineage_id,
        logical_key=logical_key,
        thesis=orm.thesis,
        narrative_pattern=orm.narrative_pattern,
        narrative_arc=narrative_arc,
        chapters=[chapter_to_domain(ch) for ch in orm.chapters],
        version=orm.version,
        approval_status=ApprovalStatus(orm.approval_status),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def storyline_to_orm(domain: Storyline, orm: StorylineORM | None = None) -> StorylineORM:
    target = orm or StorylineORM(id=domain.id)
    target.presentation_id = domain.presentation_id
    target.thesis = domain.thesis
    target.narrative_pattern = domain.narrative_pattern
    target.narrative_arc_json = (
        domain.narrative_arc.model_dump(mode="json") if domain.narrative_arc else None
    )
    target.version = domain.version
    target.approval_status = domain.approval_status.value
    target.lineage_id = domain.lineage_id
    target.logical_key = domain.logical_key
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    target.chapters = [chapter_to_orm(ch, domain.id) for ch in domain.chapters]
    return target


# ── OutlinePlan ────────────────────────────────────────────────


def _outline_sections_to_json(sections: list[OutlineSection]) -> list[dict[str, object]]:
    return [section.model_dump(mode="json") for section in sections]


def _outline_sections_from_json(data: list[dict[str, object]]) -> list[OutlineSection]:
    return [OutlineSection.model_validate(item) for item in data]


def _page_intents_to_json(intents: list[SlideIntent]) -> list[dict[str, object]]:
    return [intent.model_dump(mode="json") for intent in intents]


def _page_intents_from_json(data: list[dict[str, object]] | None) -> list[SlideIntent]:
    if not data:
        return []
    return [SlideIntent.model_validate(item) for item in data]


def _page_asset_bindings_to_json(bindings: list[SlideAssetBinding]) -> list[dict[str, object]]:
    return [binding.model_dump(mode="json") for binding in bindings]


def _page_asset_bindings_from_json(
    data: list[dict[str, object]] | None,
) -> list[SlideAssetBinding]:
    if not data:
        return []
    return [SlideAssetBinding.model_validate(item) for item in data]


def _page_design_briefs_to_json(briefs: list[SlideDesignBrief]) -> list[dict[str, object]]:
    return [brief.model_dump(mode="json") for brief in briefs]


def _page_design_briefs_from_json(
    data: list[dict[str, object]] | None,
) -> list[SlideDesignBrief]:
    if not data:
        return []
    return [SlideDesignBrief.model_validate(item) for item in data]


def outline_plan_to_domain(orm: OutlinePlanORM) -> OutlinePlan:
    lineage_id = orm.lineage_id or orm.id
    logical_key = orm.logical_key or OUTLINE_LOGICAL_KEY
    return OutlinePlan(
        id=orm.id,
        presentation_id=orm.presentation_id,
        manuscript_id=getattr(orm, "manuscript_id", None),
        lineage_id=lineage_id,
        logical_key=logical_key,
        title=orm.title,
        thesis=orm.thesis,
        audience=orm.audience,
        purpose=orm.purpose,
        target_slide_count=orm.target_slide_count,
        audience_mode=OutlineAudienceMode(orm.audience_mode),
        sections=_outline_sections_from_json(orm.sections_json),
        page_intents=_page_intents_from_json(getattr(orm, "page_intents_json", None)),
        page_asset_bindings=_page_asset_bindings_from_json(
            getattr(orm, "page_asset_bindings_json", None)
        ),
        page_design_briefs=_page_design_briefs_from_json(
            getattr(orm, "page_design_briefs_json", None)
        ),
        version=orm.version,
        approval_status=ApprovalStatus(orm.approval_status),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def outline_plan_to_orm(domain: OutlinePlan, orm: OutlinePlanORM | None = None) -> OutlinePlanORM:
    target = orm or OutlinePlanORM(id=domain.id)
    target.presentation_id = domain.presentation_id
    target.manuscript_id = domain.manuscript_id
    target.title = domain.title
    target.thesis = domain.thesis
    target.audience = domain.audience
    target.purpose = domain.purpose
    target.target_slide_count = domain.target_slide_count
    target.audience_mode = domain.audience_mode.value
    target.sections_json = _outline_sections_to_json(domain.sections)
    target.page_intents_json = _page_intents_to_json(domain.page_intents)
    target.page_asset_bindings_json = _page_asset_bindings_to_json(domain.page_asset_bindings)
    target.page_design_briefs_json = _page_design_briefs_to_json(domain.page_design_briefs)
    target.version = domain.version
    target.approval_status = domain.approval_status.value
    target.lineage_id = domain.lineage_id
    target.logical_key = domain.logical_key
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── SlideSpec ──────────────────────────────────────────────────


def slide_to_domain(orm: SlideORM) -> SlideSpec:
    from archium.domain.slide_role import VisualStrategy, coerce_slide_role

    lineage_id = orm.lineage_id or orm.id
    logical_key = orm.logical_key or build_slide_logical_key(orm.chapter_id, orm.order)
    raw_delivery = getattr(orm, "delivery_status", None) or "ready"
    try:
        delivery_status = SlideDeliveryStatus(raw_delivery)
    except ValueError:
        delivery_status = SlideDeliveryStatus.READY
    strategy_raw = getattr(orm, "visual_strategy_json", None)
    strategy = None
    if isinstance(strategy_raw, dict):
        try:
            strategy = VisualStrategy.model_validate(strategy_raw)
        except Exception:
            strategy = None
    return SlideSpec(
        id=orm.id,
        presentation_id=orm.presentation_id,
        lineage_id=lineage_id,
        logical_key=logical_key,
        chapter_id=orm.chapter_id,
        order=orm.order,
        title=orm.title,
        message=orm.message,
        slide_type=SlideType(orm.slide_type),
        layout_id=orm.layout_id,
        key_points=list(orm.key_points_json),
        evidence_items=evidence_items_from_json(
            list(getattr(orm, "evidence_items_json", None) or [])
        ),
        visual_requirements=visual_requirements_from_json(orm.visual_requirements_json),
        source_citations=source_citations_from_json(orm.source_citations_json),
        speaker_notes=orm.speaker_notes,
        status=SlideStatus(orm.status),
        delivery_status=delivery_status,
        delivery_detail=getattr(orm, "delivery_detail", None),
        version=orm.version,
        visual_intent_id=getattr(orm, "visual_intent_id", None),
        layout_plan_id=getattr(orm, "layout_plan_id", None),
        page_archetype=coerce_page_archetype(getattr(orm, "page_archetype", None)),
        required_evidence_slots=list(
            getattr(orm, "required_evidence_slots_json", None) or []
        ),
        slide_role=coerce_slide_role(getattr(orm, "slide_role", None)),
        visual_strategy=strategy,
    )


def slide_to_orm(domain: SlideSpec, orm: SlideORM | None = None) -> SlideORM:
    target = orm or SlideORM(id=domain.id)
    target.presentation_id = domain.presentation_id
    target.chapter_id = domain.chapter_id
    target.order = domain.order
    target.title = domain.title
    target.message = domain.message
    target.slide_type = domain.slide_type.value
    target.layout_id = domain.layout_id
    target.key_points_json = list(domain.key_points)
    target.evidence_items_json = evidence_items_to_json(domain.evidence_items)
    target.visual_requirements_json = visual_requirements_to_json(domain.visual_requirements)
    target.source_citations_json = source_citations_to_json(domain.source_citations)
    target.speaker_notes = domain.speaker_notes
    target.status = domain.status.value
    target.delivery_status = domain.delivery_status.value
    target.delivery_detail = domain.delivery_detail
    target.version = domain.version
    target.lineage_id = domain.lineage_id
    target.logical_key = domain.logical_key or build_slide_logical_key(domain.chapter_id, domain.order)
    target.visual_intent_id = domain.visual_intent_id
    target.layout_plan_id = domain.layout_plan_id
    target.page_archetype = (
        domain.page_archetype.value if domain.page_archetype is not None else None
    )
    target.required_evidence_slots_json = list(domain.required_evidence_slots)
    target.slide_role = domain.slide_role.value if domain.slide_role is not None else None
    target.visual_strategy_json = (
        domain.visual_strategy.model_dump(mode="json")
        if domain.visual_strategy is not None and not domain.visual_strategy.is_empty()
        else None
    )
    return target

