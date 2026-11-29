"""Gather project materials evidence for Context Intelligence assessment."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from archium.application._helpers import _format_fact_line
from archium.application.knowledge_gap_detection import (
    KnowledgeGapEntry,
    detect_knowledge_gaps,
    resolve_required_fact_keys,
)
from archium.application.unit_of_work import SessionLike, session_of
from archium.domain.enums import KnowledgeItemStatus, VerificationStatus
from archium.domain.fact import ProjectFact
from archium.domain.project_knowledge import ProjectKnowledgeItem
from archium.infrastructure.database.knowledge_repositories import (
    FactRepository,
    ProjectKnowledgeRepository,
)
from archium.infrastructure.database.repositories import DocumentRepository


def _project_name(session: SessionLike, project_id: UUID) -> str:
    session = session_of(session)
    from archium.infrastructure.database.repositories import ProjectRepository

    project = ProjectRepository(session).get_by_id(project_id)
    return project.name if project is not None else ""


def _project_description(session: SessionLike, project_id: UUID) -> str:
    session = session_of(session)
    from archium.infrastructure.database.repositories import ProjectRepository

    project = ProjectRepository(session).get_by_id(project_id)
    if project is None or not project.description:
        return ""
    return project.description


def _project_lightweight(session: SessionLike, project_id: UUID) -> bool:
    session = session_of(session)
    from archium.infrastructure.database.repositories import ProjectRepository

    project = ProjectRepository(session).get_by_id(project_id)
    if project is None:
        return False
    return project.origin_mode.skips_default_clarification


@dataclass(frozen=True)
class ContextMaterialsPack:
    """Lightweight materials signal for KnowledgeState assessment (not IntentEvidence)."""

    document_count: int = 0
    document_summaries: str = ""
    fact_lines: str = ""
    confirmed_fact_count: int = 0
    extracted_fact_count: int = 0
    pending_fact_count: int = 0
    conflict_fact_count: int = 0
    chunk_excerpts: str = ""
    gap_lines: str = ""
    blocking_gap_count: int = 0
    knowledge_lines: str = ""
    knowledge_item_count: int = 0
    indexed_facts: tuple[ProjectFact, ...] = ()
    indexed_knowledge_items: tuple[ProjectKnowledgeItem, ...] = ()
    indexed_gaps: tuple[KnowledgeGapEntry, ...] = ()
    # Topic 05 / APP-018 — typed multimodal intake signals
    site_photo_count: int = 0
    drawing_count: int = 0
    diagram_count: int = 0
    reference_asset_count: int = 0
    cad_bim_count: int = 0
    visual_input_sources: tuple[str, ...] = ()

    @property
    def has_evidence(self) -> bool:
        return (
            self.document_count > 0
            or self.confirmed_fact_count > 0
            or self.extracted_fact_count > 0
            or self.knowledge_item_count > 0
            or bool(self.fact_lines.strip())
            or bool(self.knowledge_lines.strip())
            or bool(self.chunk_excerpts.strip())
            or self.site_photo_count > 0
            or self.drawing_count > 0
            or self.diagram_count > 0
            or self.cad_bim_count > 0
        )


# KN-012 legacy alias — prefer ContextMaterialsPack in new code.
ProjectEvidencePack = ContextMaterialsPack


def gather_project_evidence(
    session: SessionLike,
    project_id: UUID,
    *,
    max_documents: int = 12,
    max_fact_lines: int = 14,
    max_chunks: int = 5,
    chunk_chars: int = 160,
    max_gaps: int = 8,
    max_knowledge_lines: int = 10,
) -> ContextMaterialsPack:
    """Collect filenames, facts, knowledge items, chunks, and gaps for CI."""
    session = session_of(session)
    documents = DocumentRepository(session).list_by_project(project_id)
    doc_lines = [
        f"- {doc.filename}"
        for doc in documents[:max_documents]
        if getattr(doc, "filename", None)
    ]

    facts = FactRepository(session).list_by_project(project_id)
    fact_lines, confirmed, extracted, pending, conflicts = _format_facts(
        facts, limit=max_fact_lines
    )

    knowledge_items = ProjectKnowledgeRepository(session).list_by_project(project_id)
    knowledge_lines, knowledge_count = _format_knowledge_items(
        knowledge_items, limit=max_knowledge_lines
    )

    chunks = DocumentRepository(session).list_chunks_by_project(project_id)
    chunk_lines = _format_chunks(chunks, limit=max_chunks, max_chars=chunk_chars)

    project_name = _project_name(session, project_id)
    gap_report = detect_knowledge_gaps(
        project_id,
        facts=facts,
        knowledge_items=knowledge_items,
        required_fact_keys=resolve_required_fact_keys(
            facts=facts,
            project_name=project_name,
            project_description=_project_description(session, project_id),
            lightweight=_project_lightweight(session, project_id),
        ),
        lightweight_mode=_project_lightweight(session, project_id),
        project_name=project_name,
    )
    ordered_gaps = sorted(
        gap_report.gaps,
        key=lambda gap: (0 if gap.blocking else 1, gap.category, gap.description),
    )
    gap_lines = [
        f"- [{'阻断' if gap.blocking else '提示'}] {gap.description}"
        for gap in ordered_gaps[:max_gaps]
    ]
    blocking = sum(1 for gap in gap_report.gaps if gap.blocking)

    from archium.application.visual_evidence_service import build_visual_evidence_pack

    visual = build_visual_evidence_pack(session, project_id)

    return ContextMaterialsPack(
        document_count=len(documents),
        document_summaries="\n".join(doc_lines),
        fact_lines="\n".join(fact_lines),
        confirmed_fact_count=confirmed,
        extracted_fact_count=extracted,
        pending_fact_count=pending,
        conflict_fact_count=conflicts,
        chunk_excerpts="\n".join(chunk_lines),
        gap_lines="\n".join(gap_lines),
        blocking_gap_count=blocking,
        knowledge_lines="\n".join(knowledge_lines),
        knowledge_item_count=knowledge_count,
        indexed_facts=tuple(facts),
        indexed_knowledge_items=tuple(knowledge_items),
        indexed_gaps=tuple(ordered_gaps),
        site_photo_count=visual.site_photo_count,
        drawing_count=visual.drawing_count,
        diagram_count=visual.diagram_count,
        reference_asset_count=visual.reference_count,
        cad_bim_count=visual.cad_bim_count,
        visual_input_sources=tuple(visual.input_source_lines()),
    )


def build_verified_constraints_block(
    session: SessionLike,
    project_id: UUID,
    *,
    max_lines: int = 6,
    max_chars: int = 400,
) -> str:
    """Short hard-constraint block for exploration direction prompts."""
    session = session_of(session)
    facts = FactRepository(session).list_by_project(project_id)
    preferred = [
        fact
        for fact in facts
        if fact.verification_status != VerificationStatus.REJECTED
        and (
            fact.is_confirmed
            or fact.verification_status
            in {VerificationStatus.EXTRACTED, VerificationStatus.INFERRED}
        )
    ]
    preferred.sort(
        key=lambda fact: (
            0 if fact.is_confirmed else 1,
            0 if fact.verification_status != VerificationStatus.INFERRED else 1,
            fact.key,
        )
    )
    lines: list[str] = []
    total = 0
    for fact in preferred:
        if len(lines) >= max_lines:
            break
        line = _format_fact_line(fact)
        if total + len(line) + 1 > max_chars:
            break
        lines.append(line)
        total += len(line) + 1
    return "\n".join(lines)


def _format_facts(
    facts: list[ProjectFact],
    *,
    limit: int,
) -> tuple[list[str], int, int, int, int]:
    active = [
        fact
        for fact in facts
        if fact.verification_status != VerificationStatus.REJECTED
    ]
    confirmed = sum(1 for fact in active if fact.is_confirmed)
    extracted = sum(
        1
        for fact in active
        if fact.verification_status == VerificationStatus.EXTRACTED
        and not fact.is_confirmed
    )
    pending = sum(
        1
        for fact in active
        if not fact.is_confirmed
        and fact.verification_status
        not in {VerificationStatus.CONFLICTED, VerificationStatus.REJECTED}
    )
    conflicts = sum(
        1 for fact in active if fact.verification_status == VerificationStatus.CONFLICTED
    )

    ranked = sorted(
        active,
        key=lambda fact: (
            0 if fact.is_confirmed else 1,
            0 if fact.verification_status == VerificationStatus.CONFLICTED else 1,
            0 if fact.verification_status == VerificationStatus.EXTRACTED else 1,
            fact.key,
        ),
    )
    lines = [_format_fact_line(fact) for fact in ranked[:limit]]
    return lines, confirmed, extracted, pending, conflicts


def _format_knowledge_items(
    items: list[ProjectKnowledgeItem],
    *,
    limit: int,
) -> tuple[list[str], int]:
    active = [
        item
        for item in items
        if item.status != KnowledgeItemStatus.REJECTED and not item.is_reference_only
    ]
    ranked = sorted(
        active,
        key=lambda item: (
            0 if item.is_confirmed else 1,
            0 if item.source_citations else 1,
            item.category,
            str(item.id),
        ),
    )
    lines: list[str] = []
    for item in ranked[:limit]:
        status = "已确认" if item.is_confirmed else item.status.value
        origin = item.origin.value
        cite = "有引用" if item.source_citations else "无引用"
        statement = " ".join((item.statement or "").split())
        if len(statement) > 140:
            statement = statement[:137] + "…"
        lines.append(f"- [{status}/{origin}/{cite}] {statement}")
    return lines, len(active)


def _format_chunks(chunks: list, *, limit: int, max_chars: int) -> list[str]:
    lines: list[str] = []
    for chunk in chunks:
        if len(lines) >= limit:
            break
        content = " ".join(str(getattr(chunk, "content", "") or "").split())
        if not content:
            continue
        excerpt = content[:max_chars].rstrip()
        if len(content) > max_chars:
            excerpt += "…"
        page = getattr(chunk, "page_number", None)
        section = getattr(chunk, "section_title", None) or ""
        loc = f"p.{page}" if page else "摘录"
        if section:
            loc = f"{loc}/{section}"
        lines.append(f"- [{loc}] {excerpt}")
    return lines
