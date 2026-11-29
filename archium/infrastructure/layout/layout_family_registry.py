"""LayoutFamily registry — content affinities, variants, required roles."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from archium.domain.visual.enums import LayoutElementRole, LayoutFamily, VisualContentType

_DRAWING_TYPES = {
    VisualContentType.SITE_PLAN,
    VisualContentType.FLOOR_PLAN,
    VisualContentType.SECTION,
    VisualContentType.ELEVATION,
}


@dataclass(frozen=True)
class LayoutFamilyDefinition:
    family: LayoutFamily
    supported_content_types: frozenset[VisualContentType]
    min_assets: int
    max_assets: int
    supported_variants: tuple[str, ...]
    default_variant: str
    required_roles: tuple[LayoutElementRole, ...]
    optional_roles: tuple[LayoutElementRole, ...] = ()
    implemented: bool = True
    description: str = ""


def _def(
    family: LayoutFamily,
    *,
    content: set[VisualContentType],
    min_assets: int,
    max_assets: int,
    variants: tuple[str, ...],
    default: str,
    required: tuple[LayoutElementRole, ...],
    optional: tuple[LayoutElementRole, ...] = (),
    implemented: bool = True,
    description: str = "",
) -> LayoutFamilyDefinition:
    return LayoutFamilyDefinition(
        family=family,
        supported_content_types=frozenset(content),
        min_assets=min_assets,
        max_assets=max_assets,
        supported_variants=variants,
        default_variant=default,
        required_roles=required,
        optional_roles=optional,
        implemented=implemented,
        description=description,
    )


_REGISTRY: dict[LayoutFamily, LayoutFamilyDefinition] = {
    LayoutFamily.HERO: _def(
        LayoutFamily.HERO,
        content={
            VisualContentType.HERO_IMAGE,
            VisualContentType.PHOTO_EVIDENCE,
            VisualContentType.MIXED,
        },
        min_assets=1,
        max_assets=2,
        variants=("full_bleed", "split", "overlay"),
        default="full_bleed",
        required=(
            LayoutElementRole.TITLE,
            LayoutElementRole.HERO_VISUAL,
        ),
        optional=(
            LayoutElementRole.SUBTITLE,
            LayoutElementRole.LEAD_STATEMENT,
            LayoutElementRole.SOURCE,
            LayoutElementRole.CAPTION,
        ),
        description="Dominant image with restrained supporting text.",
    ),
    LayoutFamily.EVIDENCE_BOARD: _def(
        LayoutFamily.EVIDENCE_BOARD,
        content={VisualContentType.PHOTO_EVIDENCE, VisualContentType.MIXED},
        min_assets=2,
        max_assets=3,
        variants=(
            "hierarchical",
            "photo_grid",
            "numbered_grid",
            "journey_with_photos",
            "diagnosis_split",
        ),
        default="hierarchical",
        required=(
            LayoutElementRole.TITLE,
            LayoutElementRole.SUPPORTING_VISUAL,
            LayoutElementRole.LEAD_STATEMENT,
        ),
        optional=(
            LayoutElementRole.CAPTION,
            LayoutElementRole.ANNOTATION,
            LayoutElementRole.SOURCE,
            LayoutElementRole.BODY_TEXT,
        ),
        description="Multiple evidence photos with numbered correspondence.",
    ),
    LayoutFamily.DRAWING_FOCUS: _def(
        LayoutFamily.DRAWING_FOCUS,
        content=_DRAWING_TYPES | {VisualContentType.MIXED},
        min_assets=1,
        max_assets=4,
        variants=(
            "full_canvas",
            "drawing_with_metrics",
            "drawing_with_details",
            "drawing_with_annotations",
        ),
        default="drawing_with_metrics",
        required=(
            LayoutElementRole.TITLE,
            LayoutElementRole.HERO_VISUAL,
            LayoutElementRole.CAPTION,
            LayoutElementRole.SOURCE,
        ),
        optional=(
            LayoutElementRole.METRIC,
            LayoutElementRole.BODY_TEXT,
            LayoutElementRole.ANNOTATION,
        ),
        description="Technical drawing as hero; contain fit; no decorative crop.",
    ),
    LayoutFamily.COMPARATIVE_MATRIX: _def(
        LayoutFamily.COMPARATIVE_MATRIX,
        content={VisualContentType.COMPARISON, VisualContentType.MIXED},
        min_assets=2,
        max_assets=6,
        variants=("equal_columns", "matrix_with_insight", "before_after"),
        default="matrix_with_insight",
        required=(
            LayoutElementRole.TITLE,
            LayoutElementRole.SUPPORTING_VISUAL,
            LayoutElementRole.BODY_TEXT,
        ),
        optional=(
            LayoutElementRole.LEAD_STATEMENT,
            LayoutElementRole.CAPTION,
            LayoutElementRole.SOURCE,
        ),
        description="Equal-weight case comparison with aligned dimensions.",
    ),
    LayoutFamily.PROCESS_NARRATIVE: _def(
        LayoutFamily.PROCESS_NARRATIVE,
        content={VisualContentType.PROCESS, VisualContentType.MIXED},
        min_assets=0,
        max_assets=6,
        variants=("timeline", "steps_horizontal"),
        default="timeline",
        required=(LayoutElementRole.TITLE, LayoutElementRole.BODY_TEXT),
        optional=(
            LayoutElementRole.LEAD_STATEMENT,
            LayoutElementRole.SUPPORTING_VISUAL,
            LayoutElementRole.CAPTION,
            LayoutElementRole.DECORATION,
            LayoutElementRole.SOURCE,
        ),
        implemented=True,
        description="Process / timeline narrative with ordered steps.",
    ),
    LayoutFamily.ANALYTICAL_DIAGRAM: _def(
        LayoutFamily.ANALYTICAL_DIAGRAM,
        content={VisualContentType.ANALYTICAL_DIAGRAM, VisualContentType.MIXED},
        min_assets=0,
        max_assets=3,
        variants=("diagram_focus", "diagram_with_callouts"),
        default="diagram_focus",
        required=(LayoutElementRole.TITLE, LayoutElementRole.HERO_VISUAL),
        optional=(
            LayoutElementRole.ANNOTATION,
            LayoutElementRole.CAPTION,
            LayoutElementRole.SOURCE,
        ),
        implemented=True,
        description="Analytical diagram focus with optional callouts.",
    ),
    LayoutFamily.METRIC_DASHBOARD: _def(
        LayoutFamily.METRIC_DASHBOARD,
        content={VisualContentType.METRICS, VisualContentType.MIXED},
        min_assets=0,
        max_assets=2,
        variants=("metric_cards", "metric_with_chart"),
        default="metric_cards",
        required=(LayoutElementRole.TITLE, LayoutElementRole.METRIC),
        optional=(
            LayoutElementRole.LEAD_STATEMENT,
            LayoutElementRole.BODY_TEXT,
            LayoutElementRole.SOURCE,
        ),
        implemented=True,
        description="Metric dashboard with equal-weight cards.",
    ),
    LayoutFamily.STRATEGY_CARDS: _def(
        LayoutFamily.STRATEGY_CARDS,
        content={VisualContentType.TEXT_ARGUMENT, VisualContentType.MIXED},
        min_assets=0,
        max_assets=3,
        variants=("three_cards", "four_cards", "cards_with_lead", "strategy_concept"),
        default="three_cards",
        required=(LayoutElementRole.TITLE, LayoutElementRole.BODY_TEXT),
        optional=(
            LayoutElementRole.LEAD_STATEMENT,
            LayoutElementRole.SUPPORTING_VISUAL,
            LayoutElementRole.SOURCE,
        ),
        description="Strategy / principle cards with clear hierarchy.",
    ),
    LayoutFamily.TEXTUAL_ARGUMENT: _def(
        LayoutFamily.TEXTUAL_ARGUMENT,
        content={VisualContentType.TEXT_ARGUMENT, VisualContentType.MIXED},
        min_assets=0,
        max_assets=1,
        variants=("lead_and_points", "quote_argument", "two_column_text", "monument", "section_opener"),
        default="lead_and_points",
        required=(
            LayoutElementRole.TITLE,
            LayoutElementRole.LEAD_STATEMENT,
        ),
        optional=(
            LayoutElementRole.BODY_TEXT,
            LayoutElementRole.SOURCE,
            LayoutElementRole.SUPPORTING_VISUAL,
            LayoutElementRole.CAPTION,
            LayoutElementRole.DECORATION,
        ),
        description="Text-led argument with controlled density.",
    ),
    LayoutFamily.HYBRID_CANVAS: _def(
        LayoutFamily.HYBRID_CANVAS,
        content={
            VisualContentType.MIXED,
            VisualContentType.SITE_PLAN,
            VisualContentType.PHOTO_EVIDENCE,
            VisualContentType.TEXT_ARGUMENT,
        },
        min_assets=0,
        max_assets=6,
        variants=("freeform", "site_context", "narrative_opening"),
        default="freeform",
        required=(LayoutElementRole.TITLE, LayoutElementRole.HERO_VISUAL),
        optional=(
            LayoutElementRole.LEAD_STATEMENT,
            LayoutElementRole.BODY_TEXT,
            LayoutElementRole.SUPPORTING_VISUAL,
            LayoutElementRole.METRIC,
            LayoutElementRole.CAPTION,
            LayoutElementRole.SOURCE,
        ),
        implemented=True,
        description="Hybrid split canvas (deterministic, not freeform LLM coords).",
    ),
}


class LayoutFamilyRegistry:
    """Register and query LayoutFamily definitions."""

    def __init__(
        self, definitions: dict[LayoutFamily, LayoutFamilyDefinition] | None = None
    ) -> None:
        self._definitions = dict(definitions or _REGISTRY)

    def get(self, family: LayoutFamily) -> LayoutFamilyDefinition:
        try:
            return self._definitions[family]
        except KeyError as exc:
            raise KeyError(f"unknown layout family: {family}") from exc

    def all(self) -> list[LayoutFamilyDefinition]:
        return list(self._definitions.values())

    def implemented(self) -> list[LayoutFamilyDefinition]:
        return [item for item in self._definitions.values() if item.implemented]

    def candidates_for(
        self,
        content_type: VisualContentType,
        *,
        asset_count: int,
        preferred: list[LayoutFamily] | None = None,
        implemented_only: bool = True,
    ) -> list[LayoutFamilyDefinition]:
        """Return ranked family definitions compatible with content + asset count."""
        pool = self.implemented() if implemented_only else self.all()
        compatible = [
            item
            for item in pool
            if content_type in item.supported_content_types
            and item.min_assets <= asset_count <= item.max_assets
            and not (asset_count == 0 and LayoutElementRole.HERO_VISUAL in item.required_roles)
        ]
        if not compatible:
            # If the requested content cannot be rendered with available media,
            # fall back to a genuinely asset-free family instead of creating an
            # empty hero/drawing placeholder.
            compatible = [
                item
                for item in pool
                if item.min_assets == 0 and LayoutElementRole.HERO_VISUAL not in item.required_roles
            ]
        if not compatible:
            compatible = list(pool)

        preferred = preferred or []
        preferred_set = set(preferred)

        def sort_key(item: LayoutFamilyDefinition) -> tuple[int, int, str]:
            pref_rank = preferred.index(item.family) if item.family in preferred_set else 99
            asset_fit = 0 if item.min_assets <= asset_count <= item.max_assets else 1
            return (pref_rank, asset_fit, item.family.value)

        return sorted(compatible, key=sort_key)

    def resolve_variant(self, family: LayoutFamily, variant: str | None) -> str:
        definition = self.get(family)
        if variant and variant in definition.supported_variants:
            return variant
        return definition.default_variant

    def candidates_for_composition(
        self,
        *,
        page_type: str | None,
        composition_strategy: Any,
        asset_count: int,
        preferred: list[LayoutFamily] | None = None,
    ) -> list[LayoutFamilyDefinition]:
        """Select families matching PageType + CompositionStrategy (v0.3 architecture).

        This is the new composition-driven path that separates content (PageType)
        from visual expression (CompositionStrategy). Falls back to content-type
        matching when structured composition is not available.

        Args:
            page_type: PageType enum value (e.g., "strategy", "evidence")
            composition_strategy: CompositionStrategy object with design judgment
            asset_count: Number of bound assets
            preferred: Optional explicit family preferences

        Returns:
            Ranked list of compatible LayoutFamilyDefinitions
        """
        from archium.domain.visual.composition_strategy import (
            CompositionStrategy,
            ImageRole,
        )
        from archium.domain.visual.page_type import (
            PAGE_TYPE_TO_LAYOUT_FAMILY_HINTS,
            PageType,
        )

        # If we don't have structured composition, fall back to content-type matching
        if not isinstance(composition_strategy, CompositionStrategy):
            # Use page_type hints if available
            if page_type:
                try:
                    page_enum = PageType(page_type)
                    hints = PAGE_TYPE_TO_LAYOUT_FAMILY_HINTS.get(page_enum, [])
                    if hints:
                        family_hints = [LayoutFamily(h) for h in hints]
                        return self.candidates_for(
                            VisualContentType.MIXED,
                            asset_count=asset_count,
                            preferred=family_hints,
                        )
                except (ValueError, KeyError):
                    pass
            # Final fallback to generic matching
            return self.candidates_for(
                VisualContentType.MIXED,
                asset_count=asset_count,
                preferred=preferred,
            )

        # New path: composition-driven selection
        strategy: CompositionStrategy = composition_strategy

        # 1. Hero-dominated composition → HERO family
        if strategy.is_hero_dominated():
            hero_def = self.get(LayoutFamily.HERO)
            if hero_def.min_assets <= asset_count <= hero_def.max_assets:
                return [hero_def]

        # 2. Technical diagram → DRAWING_FOCUS or ANALYTICAL_DIAGRAM
        if strategy.is_technical_diagram():
            if strategy.drawing_priority >= 0.7:
                return [self.get(LayoutFamily.DRAWING_FOCUS)]
            return [self.get(LayoutFamily.ANALYTICAL_DIAGRAM)]

        # 3. Image role-based selection
        if strategy.image_role == ImageRole.EVIDENCE:
            if asset_count >= 2:
                return [
                    self.get(LayoutFamily.EVIDENCE_BOARD),
                    self.get(LayoutFamily.COMPARATIVE_MATRIX),
                ]
            return [self.get(LayoutFamily.ANALYTICAL_DIAGRAM)]

        if strategy.image_role == ImageRole.ABSENT:
            return [
                self.get(LayoutFamily.TEXTUAL_ARGUMENT),
                self.get(LayoutFamily.STRATEGY_CARDS),
            ]

        # 4. Editorial style → balanced families
        if strategy.is_editorial_style():
            if asset_count >= 1:
                return [
                    self.get(LayoutFamily.HYBRID_CANVAS),
                    self.get(LayoutFamily.EVIDENCE_BOARD),
                ]
            return [self.get(LayoutFamily.TEXTUAL_ARGUMENT)]

        # 5. PageType hints as secondary filter
        page_hints: list[LayoutFamily] = []
        if page_type:
            try:
                page_enum = PageType(page_type)
                hints = PAGE_TYPE_TO_LAYOUT_FAMILY_HINTS.get(page_enum, [])
                page_hints = [LayoutFamily(h) for h in hints]
            except (ValueError, KeyError):
                pass

        # 6. Fallback to content-type matching with page hints
        content_type = self._infer_content_type_from_strategy(strategy)
        return self.candidates_for(
            content_type,
            asset_count=asset_count,
            preferred=page_hints or preferred,
        )

    def _infer_content_type_from_strategy(
        self, strategy: Any
    ) -> VisualContentType:
        """Infer VisualContentType from CompositionStrategy for fallback matching."""
        from archium.domain.visual.composition_strategy import (
            CompositionStrategy,
            ImageRole,
        )

        if not isinstance(strategy, CompositionStrategy):
            return VisualContentType.MIXED

        if strategy.image_role == ImageRole.DOMINANT:
            return VisualContentType.HERO_IMAGE
        if strategy.image_role == ImageRole.EVIDENCE:
            return VisualContentType.PHOTO_EVIDENCE
        if strategy.image_role == ImageRole.ABSENT:
            return VisualContentType.TEXT_ARGUMENT
        if strategy.drawing_priority >= 0.7:
            return VisualContentType.SITE_PLAN

        return VisualContentType.MIXED


_DEFAULT_REGISTRY = LayoutFamilyRegistry()


def get_layout_family_registry() -> LayoutFamilyRegistry:
    return _DEFAULT_REGISTRY
