"""Unified knowledge reference — scored hit across Project Knowledge Space."""

from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from pydantic import Field

from archium.domain._base import DomainModel
from archium.domain.architectural_chunk import ArchitecturalChunkType


class KnowledgeSourceKind(StrEnum):
    FACT = "fact"
    DOCUMENT_CHUNK = "document_chunk"
    KNOWLEDGE_ITEM = "knowledge_item"
    ARCHITECTURE_CASE = "architecture_case"
    GRAPH_NODE = "graph_node"
    MULTIMODAL_ASSET = "multimodal_asset"


class KnowledgeUsage(StrEnum):
    EVIDENCE = "evidence"
    DESIGN_JUDGMENT = "design_judgment"
    ILLUSTRATIVE = "illustrative"
    BACKGROUND = "background"


class KnowledgeReference(DomainModel):
    """One retrieval hit with credibility dimensions (not cosine alone)."""

    source_kind: KnowledgeSourceKind
    source_id: str = Field(min_length=1, max_length=80)
    content: str = Field(min_length=1, max_length=4000)
    title: str = ""
    similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    authority: float = Field(default=0.5, ge=0.0, le=1.0)
    transferability: float = Field(default=0.5, ge=0.0, le=1.0)
    relevance: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Fused score: similarity × authority × transferability blend.",
    )
    usage: KnowledgeUsage = KnowledgeUsage.BACKGROUND
    architectural_type: ArchitecturalChunkType | None = None
    project_id: UUID | None = None
    extra: dict[str, object] = Field(default_factory=dict)

    def to_prompt_line(self) -> str:
        label = self.title.strip() or self.source_kind.value
        scores = (
            f"sim={self.similarity:.2f} auth={self.authority:.2f} "
            f"xfer={self.transferability:.2f} rel={self.relevance:.2f}"
        )
        type_bit = (
            f" · {self.architectural_type.value}"
            if self.architectural_type is not None
            else ""
        )
        snippet = self.content.strip().replace("\n", " ")[:280]
        return f"- [{self.source_kind.value}/{self.usage.value}{type_bit}] {label} ({scores}): {snippet}"


def _clamp_relevance(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def rank_relevance(
    *,
    similarity: float,
    authority: float,
    transferability: float,
    usage: KnowledgeUsage | None = None,
    has_citations: bool = False,
) -> float:
    """Deeper credibility-aware blend than linear similarity alone."""
    sim = _clamp_relevance(similarity)
    auth = _clamp_relevance(authority)
    xfer = _clamp_relevance(transferability)
    if has_citations:
        auth = min(1.0, auth + 0.05)

    score = (0.45 * sim) + (0.30 * auth) + (0.25 * xfer)

    if auth < 0.35:
        score *= 0.55
    elif auth < 0.5:
        score *= 0.82

    if usage == KnowledgeUsage.EVIDENCE and auth < 0.55:
        score *= 0.72
    if usage == KnowledgeUsage.ILLUSTRATIVE:
        score = min(1.0, score + 0.02)

    if xfer >= 0.8 and sim >= 0.45:
        score = min(1.0, score + 0.06)

    if xfer < 0.4:
        score = min(score, 0.45)

    return _clamp_relevance(score)


def fuse_relevance(
    *,
    similarity: float,
    authority: float,
    transferability: float,
    usage: KnowledgeUsage | None = None,
    has_citations: bool = False,
) -> float:
    """Blend retrieval similarity with credibility dimensions."""
    return rank_relevance(
        similarity=similarity,
        authority=authority,
        transferability=transferability,
        usage=usage,
        has_citations=has_citations,
    )
