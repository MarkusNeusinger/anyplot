"""Filter endpoint for plots."""

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from functools import reduce
from operator import or_
from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from api.cache import get_or_set_cache
from api.dependencies import require_db
from api.exceptions import DatabaseQueryError, raise_validation_error
from api.schemas import FilteredPlotsResponse
from core.config import settings
from core.database import ImplRepository, SpecRepository
from core.database.connection import get_db_context
from core.database.models import Spec


logger = logging.getLogger(__name__)


router = APIRouter(tags=["plots"])


# =============================================================================
# Filter Category Extractors - Unified dispatch pattern for filter logic
# =============================================================================
# These extractors define how to get filter-matching values for each category.
# Each extractor takes (library, spec_tags, impl_tags) and returns a list of values.

FilterExtractor = Callable[[str, dict, dict], list[str]]


def tag_values(tags: dict, category: str) -> list[str]:
    """The text values of one tag category, each once.

    The JSON column also takes a category that is null or no list, and a list that holds more than text. Whoever reads
    the whole catalogue gets no values for these, because one such row must not fail the answer for everybody.
    """
    values = tags.get(category)
    if not isinstance(values, list):
        return []
    return list(dict.fromkeys(value for value in values if isinstance(value, str)))


# Spec-level category extractors (match against spec tags)
_SPEC_EXTRACTORS: dict[str, Callable[[dict], list[str]]] = {
    "plot": lambda tags: tag_values(tags, "plot_type"),
    "data": lambda tags: tag_values(tags, "data_type"),
    "dom": lambda tags: tag_values(tags, "domain"),
    "feat": lambda tags: tag_values(tags, "features"),
}

# Impl-level category extractors (match against impl tags)
_IMPL_EXTRACTORS: dict[str, Callable[[dict], list[str]]] = {
    "dep": lambda tags: tag_values(tags, "dependencies"),
    "tech": lambda tags: tag_values(tags, "techniques"),
    "pat": lambda tags: tag_values(tags, "patterns"),
    "prep": lambda tags: tag_values(tags, "dataprep"),
    "style": lambda tags: tag_values(tags, "styling"),
}


# Every filter category (spec-level and impl-level), in the order the counts are served.
_CATEGORIES = ("lang", "lib", "spec", *_SPEC_EXTRACTORS, *_IMPL_EXTRACTORS)

# A person's filter has a handful of groups; every group adds a counts dict to the answer.
MAX_FILTER_GROUPS = 30


def _get_category_values(
    category: str, spec_id: str, library: str, language: str, spec_tags: dict, impl_tags: dict
) -> list[str]:
    """
    Get the values for a category from the appropriate tag source.

    This unified function replaces the repeated if/elif chains throughout the module.

    Args:
        category: Filter category (lang, lib, spec, plot, data, dom, feat, dep, tech, pat, prep, style)
        spec_id: Specification ID
        library: Library ID
        language: Implementation language id (e.g. "python", "r")
        spec_tags: Spec-level tags dict
        impl_tags: Implementation-level tags dict

    Returns:
        List of values that match this category for the given image/spec/impl
    """
    if category == "lang":
        return [language] if language else []
    if category == "lib":
        return [library]
    if category == "spec":
        return [spec_id]
    if category in _SPEC_EXTRACTORS:
        return _SPEC_EXTRACTORS[category](spec_tags)
    if category in _IMPL_EXTRACTORS:
        return _IMPL_EXTRACTORS[category](impl_tags)
    return []


def _parse_filter_groups(request: Request) -> list[dict]:
    """
    Parse query parameters into filter groups.

    Args:
        request: FastAPI request object

    Returns:
        List of filter group dicts with category and values
    """
    filter_groups: list[dict] = []
    for key, value in request.query_params.multi_items():
        if key in _CATEGORIES and value:
            values = [v.strip() for v in value.split(",") if v.strip()]
            if values:
                filter_groups.append({"category": key, "values": values})

    if len(filter_groups) > MAX_FILTER_GROUPS:
        raise_validation_error(f"at most {MAX_FILTER_GROUPS} filter groups")
    return filter_groups


@dataclass(frozen=True, slots=True)
class CatalogueImpl:
    """The library and the tags of one implementation with code."""

    library_id: str
    tags: dict[str, Any]


@dataclass(frozen=True, slots=True)
class CatalogueSpec:
    """One spec as the MCP tools list, search, and count it; `impls` holds only the implementations with code."""

    id: str
    title: str
    description: str | None
    tags: dict[str, Any] | None
    impls: list[CatalogueImpl]


@dataclass(frozen=True, eq=False)
class _PlotIndex:
    """The catalogue as the filter and the MCP tools read it: plain values, no ORM objects.

    `members[category][value]` is a bitmask over `images`: bit n is set when image n
    carries the value. A filter is then an AND of ORs over integers and a count is a
    `bit_count()`, so a filtered view costs about a millisecond and needs no cache.

    `specs` holds every spec, also one without an implementation. `images` can't stand in
    for it: it knows a spec only by its previews.
    """

    images: list[dict]
    members: dict[str, dict[str, int]]
    global_counts: dict[str, dict[str, int]]
    spec_titles: dict[str, str]
    specs: list[CatalogueSpec]


def _count(members: dict[str, int], mask: int) -> dict[str, int]:
    """Images of `mask` per value of one category, most first, then by name; values without one are left out."""
    counts = [(value, n) for value, bits in members.items() if (n := (bits & mask).bit_count())]
    return dict(sorted(counts, key=lambda x: (-x[1], x[0])))


def catalogue_specs(specs: list[Spec], ids_with_code: set[str]) -> list[CatalogueSpec]:
    """The loaded specs as plain values, in the same order.

    `Impl.code` is deferred because it adds up to megabytes, so the ids of the implementations
    that have code come from a query of their own (`ImplRepository.get_ids_with_code`).
    """
    return [
        CatalogueSpec(
            id=spec.id,
            title=spec.title,
            description=spec.description,
            tags=spec.tags,
            impls=[
                CatalogueImpl(library_id=impl.library_id, tags=impl.impl_tags or {})
                for impl in spec.impls
                if impl.id in ids_with_code
            ],
        )
        for spec in specs
    ]


def _build_index(all_specs: list[Spec], ids_with_code: set[str]) -> _PlotIndex:
    """Turn the loaded specs into the index: one image row per implementation with a preview."""
    images: list[dict] = []
    members: dict[str, dict[str, int]] = {category: {} for category in _CATEGORIES}

    for spec_obj in all_specs:
        spec_tags = spec_obj.tags or {}
        for impl in spec_obj.impls:
            if not impl.preview_url_light:
                continue
            language = impl.library.language if impl.library else "python"
            bit = 1 << len(images)
            for category, by_value in members.items():
                for value in _get_category_values(
                    category, spec_obj.id, impl.library_id, language, spec_tags, impl.impl_tags or {}
                ):
                    by_value[value] = by_value.get(value, 0) | bit
            images.append(
                {
                    "spec_id": spec_obj.id,
                    "library": impl.library_id,
                    "language": language,
                    "quality": impl.quality_score,
                    # Theme-aware URLs (Phase C)
                    "url_light": impl.preview_url_light,
                    "url_dark": impl.preview_url_dark,
                    "html_light": impl.preview_html_light,
                    "html_dark": impl.preview_html_dark,
                    # Legacy single-theme fields (synonyms → light variant)
                    "url": impl.preview_url,
                    "html": impl.preview_html,
                    "title": spec_obj.title,
                }
            )

    everything = (1 << len(images)) - 1
    return _PlotIndex(
        images=images,
        members=members,
        global_counts={category: _count(by_value, everything) for category, by_value in members.items()},
        spec_titles={spec_obj.id: spec_obj.title for spec_obj in all_specs if spec_obj.impls and spec_obj.title},
        specs=catalogue_specs(all_specs, ids_with_code),
    )


async def _load_index(db: AsyncSession) -> _PlotIndex:
    try:
        all_specs = await SpecRepository(db).get_all()
        ids_with_code = await ImplRepository(db).get_ids_with_code()
    except SQLAlchemyError as e:
        logger.error("Database query failed while building the /plots/filter index: %s", e)
        raise DatabaseQueryError("fetch_specs", str(e)) from e
    return _build_index(all_specs, ids_with_code)


async def _refresh_filter_all() -> _PlotIndex:
    """Standalone factory for the startup prewarm, the background refresh of the index, and the MCP tools.

    Creates its own DB session so it can be invoked outside the request
    cycle (e.g. by the lifespan prewarm hook in api/main.py).
    """
    async with get_db_context() as fresh_db:
        return await _load_index(fresh_db)


async def cached_index(factory: Callable[[], Awaitable[_PlotIndex]] = _refresh_filter_all) -> _PlotIndex:
    """The index from the API cache; `factory` loads it when the cache is empty.

    One entry for the whole catalogue, whatever is asked of it. An answer cached per filter would
    load all specs again for every new filter, and two orders of the same filter need different
    `orCounts`.
    """
    return await get_or_set_cache(
        "filter:all", factory, refresh_after=settings.cache_refresh_after, refresh_factory=_refresh_filter_all
    )


def _filtered_view(
    index: _PlotIndex, filter_groups: list[dict], offset: int = 0, limit: int | None = None
) -> FilteredPlotsResponse:
    """Answer one filter from the index: OR within a group, AND across groups."""
    masks = [
        reduce(or_, (index.members[group["category"]].get(value, 0) for value in group["values"]), 0)
        for group in filter_groups
    ]

    # before[i] / after[i]: the images that pass every group before group i / from group i on.
    everything = (1 << len(index.images)) - 1
    before, after = [everything], [everything]
    for mask in masks:
        before.append(before[-1] & mask)
    for mask in reversed(masks):
        after.append(after[-1] & mask)
    after.reverse()

    matched = before[-1]
    images = [image for n, image in enumerate(index.images) if matched >> n & 1] if filter_groups else index.images
    return FilteredPlotsResponse(
        total=len(images),
        images=images[offset : offset + limit] if limit else images[offset:],
        counts={category: _count(by_value, matched) for category, by_value in index.members.items()}
        if filter_groups
        else index.global_counts,
        globalCounts=index.global_counts,
        # Per group: what each value of its category would show with only the OTHER groups applied.
        orCounts=[
            _count(index.members[group["category"]], before[i] & after[i + 1]) for i, group in enumerate(filter_groups)
        ],
        specTitles=index.spec_titles,
        offset=offset,
        limit=limit,
    )


@router.get("/plots/filter", response_model=FilteredPlotsResponse)
async def get_filtered_plots(
    request: Request,
    db: AsyncSession = Depends(require_db),
    limit: int | None = Query(None, ge=1),
    offset: int = Query(0, ge=0),
):
    """
    Get filtered plot images with counts for all filter categories.

    Filter logic:
    - Multiple values in same param: OR (lib=matplotlib,seaborn)
    - Multiple params with same name: AND (lib=matplotlib&lib=seaborn)
    - Different categories: AND (lib=matplotlib&plot=scatter)
    - A value the catalogue does not know matches nothing; more than 30 groups answer 400

    Query params (comma-separated for OR, multiple params for AND):
    - lang: Language filter (python, r)
    - lib: Library filter (matplotlib, seaborn, etc.)
    - spec: Spec ID filter (scatter-basic, etc.)
    - plot: Plot type tag (scatter, bar, line, etc.)
    - data: Data type tag (numeric, categorical, etc.)
    - dom: Domain tag (statistics, finance, etc.)
    - feat: Features tag (basic, 3d, interactive, etc.)
    - dep: Impl dependencies filter (scipy, sklearn, etc.)
    - tech: Impl techniques filter (twin-axes, colorbar, etc.)
    - pat: Impl patterns filter (data-generation, etc.)
    - prep: Impl dataprep filter (kde, binning, etc.)
    - style: Impl styling filter (minimal-chrome, etc.)

    Returns:
        FilteredPlotsResponse with images, counts, and orCounts per group
    """
    filter_groups = _parse_filter_groups(request)
    index = await cached_index(lambda: _load_index(db))
    return _filtered_view(index, filter_groups, offset, limit)
