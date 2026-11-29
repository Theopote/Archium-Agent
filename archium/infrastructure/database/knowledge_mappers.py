"""ORM ↔ domain mappers for project knowledge space.

Facts, knowledge items, architecture cases, and confirmed graph edges.
"""

from __future__ import annotations

from archium.domain.citation import Citation
from archium.domain.enums import (
    ArchitectureCaseStatus,
    InformationOrigin,
    InformationReliability,
    KnowledgeItemStatus,
    VerificationStatus,
)
from archium.domain.fact import FactValue, ProjectFact
from archium.domain.knowledge_graph import (
    ConfirmedEdgeSource,
    ConfirmedEdgeStatus,
    ConfirmedKnowledgeEdge,
    KnowledgeRelationKind,
)
from archium.domain.project_architecture_case import ProjectArchitectureCase
from archium.domain.project_knowledge import ProjectKnowledgeItem, SourceCitation
from archium.infrastructure.database.knowledge_models import (
    ArchitectureCaseORM,
    KnowledgeGraphEdgeORM,
    ProjectFactORM,
    ProjectKnowledgeItemORM,
)


def _citations_to_json(citations: list[Citation]) -> list[dict[str, object]]:
    return [c.model_dump(mode="json") for c in citations]


def _citations_from_json(data: list[dict[str, object]]) -> list[Citation]:
    return [Citation.model_validate(item) for item in data]


def _source_citations_to_json(citations: list[SourceCitation]) -> list[dict[str, object]]:
    return [c.model_dump(mode="json") for c in citations]


def _source_citations_from_json(data: list[dict[str, object]]) -> list[SourceCitation]:
    return [SourceCitation.model_validate(item) for item in data]


# ── ProjectFact ────────────────────────────────────────────────


def project_fact_to_domain(orm: ProjectFactORM) -> ProjectFact:
    value: FactValue = orm.value_json  # type: ignore[assignment]
    alternates = list(orm.alternate_values_json or [])
    return ProjectFact(
        id=orm.id,
        project_id=orm.project_id,
        key=orm.key,
        label=orm.label,
        value=value,
        unit=orm.unit,
        category=orm.category,
        confidence=orm.confidence,
        verification_status=VerificationStatus(orm.verification_status),
        conflict_group=orm.conflict_group,
        alternate_values=alternates,  # type: ignore[arg-type]
        source_citations=_citations_from_json(orm.source_citations_json),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def project_fact_to_orm(domain: ProjectFact, orm: ProjectFactORM | None = None) -> ProjectFactORM:
    target = orm or ProjectFactORM(id=domain.id)
    target.project_id = domain.project_id
    target.key = domain.key
    target.label = domain.label
    target.value_json = domain.value
    target.unit = domain.unit
    target.category = domain.category
    target.confidence = domain.confidence
    target.verification_status = domain.verification_status.value
    target.conflict_group = domain.conflict_group
    target.alternate_values_json = list(domain.alternate_values)
    target.source_citations_json = _citations_to_json(domain.source_citations)
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── ProjectKnowledgeItem ───────────────────────────────────────


def project_knowledge_item_to_domain(orm: ProjectKnowledgeItemORM) -> ProjectKnowledgeItem:
    from archium.domain.design_knowledge import DesignKnowledge

    design_knowledge = None
    raw = getattr(orm, "design_knowledge_json", None)
    if isinstance(raw, dict) and raw:
        try:
            design_knowledge = DesignKnowledge.model_validate(raw)
        except Exception:  # noqa: BLE001 — tolerate legacy/partial JSON
            design_knowledge = None
    return ProjectKnowledgeItem(
        id=orm.id,
        project_id=orm.project_id,
        statement=orm.statement,
        origin=InformationOrigin(orm.origin),
        reliability=InformationReliability(orm.reliability),
        source_citations=_source_citations_from_json(orm.source_citations_json),
        applies_to_current_project=orm.applies_to_current_project,
        requires_user_confirmation=orm.requires_user_confirmation,
        conflict_group=orm.conflict_group,
        status=KnowledgeItemStatus(orm.status),
        category=orm.category,
        linked_fact_id=orm.linked_fact_id,
        design_knowledge=design_knowledge,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def project_knowledge_item_to_orm(
    domain: ProjectKnowledgeItem,
    orm: ProjectKnowledgeItemORM | None = None,
) -> ProjectKnowledgeItemORM:
    target = orm or ProjectKnowledgeItemORM(id=domain.id)
    target.project_id = domain.project_id
    target.statement = domain.statement
    target.origin = domain.origin.value
    target.reliability = domain.reliability.value
    target.source_citations_json = _source_citations_to_json(domain.source_citations)
    target.applies_to_current_project = domain.applies_to_current_project
    target.requires_user_confirmation = domain.requires_user_confirmation
    target.conflict_group = domain.conflict_group
    target.status = domain.status.value
    target.category = domain.category
    target.linked_fact_id = domain.linked_fact_id
    if domain.design_knowledge is not None:
        target.design_knowledge_json = domain.design_knowledge.model_dump(mode="json")
    else:
        target.design_knowledge_json = None
    target.created_at = domain.created_at
    target.updated_at = domain.updated_at
    return target


# ── Presentation ───────────────────────────────────────────────


def architecture_case_to_domain(orm: ArchitectureCaseORM) -> ProjectArchitectureCase:
    return ProjectArchitectureCase(
        id=orm.id,
        project_id=orm.project_id,
        slug=orm.slug,
        status=ArchitectureCaseStatus(orm.status),
        source_knowledge_item_id=orm.source_knowledge_item_id,
        name=orm.name,
        architect=orm.architect or "",
        location=orm.location or "",
        year=orm.year or "",
        building_type=orm.building_type or "",
        context=orm.context or "",
        design_problem=orm.design_problem or "",
        strategy=orm.strategy or "",
        spatial_logic=orm.spatial_logic or "",
        material_language=orm.material_language or "",
        atmosphere=orm.atmosphere or "",
        transferable_principles=list(orm.transferable_principles_json or []),
        risks=list(orm.risks_json or []),
        tags=list(orm.tags_json or []),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def architecture_case_to_orm(
    domain: ProjectArchitectureCase,
    orm: ArchitectureCaseORM | None = None,
) -> ArchitectureCaseORM:
    target = orm or ArchitectureCaseORM(id=domain.id)
    target.project_id = domain.project_id
    target.slug = domain.slug
    target.status = domain.status.value
    target.source_knowledge_item_id = domain.source_knowledge_item_id
    target.name = domain.name
    target.architect = domain.architect
    target.location = domain.location
    target.year = domain.year
    target.building_type = domain.building_type
    target.context = domain.context
    target.design_problem = domain.design_problem
    target.strategy = domain.strategy
    target.spatial_logic = domain.spatial_logic
    target.material_language = domain.material_language
    target.atmosphere = domain.atmosphere
    target.transferable_principles_json = list(domain.transferable_principles)
    target.risks_json = list(domain.risks)
    target.tags_json = list(domain.tags)
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target


def confirmed_knowledge_edge_to_domain(
    orm: KnowledgeGraphEdgeORM,
) -> ConfirmedKnowledgeEdge:
    return ConfirmedKnowledgeEdge(
        id=orm.id,
        project_id=orm.project_id,
        relation=KnowledgeRelationKind(orm.relation),
        source_ref=orm.source_ref,
        target_ref=orm.target_ref,
        weight=float(orm.weight or 1.0),
        evidence=orm.evidence or "",
        status=ConfirmedEdgeStatus(orm.status),
        source=ConfirmedEdgeSource(orm.source),
        knowledge_item_id=orm.knowledge_item_id,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def confirmed_knowledge_edge_to_orm(
    domain: ConfirmedKnowledgeEdge,
    orm: KnowledgeGraphEdgeORM | None = None,
) -> KnowledgeGraphEdgeORM:
    target = orm or KnowledgeGraphEdgeORM(id=domain.id)
    target.project_id = domain.project_id
    target.relation = domain.relation.value
    target.source_ref = domain.source_ref
    target.target_ref = domain.target_ref
    target.weight = domain.weight
    target.evidence = domain.evidence
    target.status = domain.status.value
    target.source = domain.source.value
    target.knowledge_item_id = domain.knowledge_item_id
    if domain.created_at is not None:
        target.created_at = domain.created_at
    if domain.updated_at is not None:
        target.updated_at = domain.updated_at
    return target

