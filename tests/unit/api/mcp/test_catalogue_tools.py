"""The MCP tools that read the cached index answer exactly what the catalogue's rows say.

The reference below spells each tool out over the rows of the database: a spec row with all of its
implementations, and an implementation counts when it has code. The answers must be equal field by
field and in the same order, for a catalogue with gaps in every place where a row can have one.
"""

import copy
import json
import random
from collections import Counter
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from api.cache import clear_cache, get_cache
from api.mcp.server import get_tag_values, list_specs, search_specs_by_tags
from api.routers.plots import tag_values
from tests.unit.api.test_plots_index import IMPL_TAGS, LIBRARIES, SPEC_TAGS, ids_with_code, random_catalogue


VOCABULARY = {**SPEC_TAGS, **IMPL_TAGS, "library": list(LIBRARIES)}

Rows = list[SimpleNamespace]
Filters = dict[str, list[str]]


def _with_code(spec: SimpleNamespace) -> Rows:
    return [impl for impl in spec.impls if impl.code is not None]


def _summaries(specs: Rows) -> list[dict[str, Any]]:
    return [
        {
            "id": spec.id,
            "title": spec.title,
            "description": spec.description,
            "tags": spec.tags,
            "library_count": len(_with_code(spec)),
            "website_url": f"https://anyplot.ai/{spec.id}",
        }
        for spec in specs
    ]


def _spec_level(specs: Rows, filters: Filters) -> Rows:
    return [
        spec
        for spec in specs
        if all(set(values) & set((spec.tags or {}).get(c) or []) for c, values in filters.items())
    ]


def _texts(tags: dict[str, Any] | None, category: str) -> set[str]:
    values = (tags or {}).get(category)
    return {value for value in values if isinstance(value, str)} if isinstance(values, list) else set()


def _impl_level(specs: Rows, filters: Filters) -> Rows:
    def values_of(impl: SimpleNamespace, category: str) -> set[str]:
        return {impl.library_id} if category == "library" else _texts(impl.impl_tags, category)

    return [
        spec
        for spec in specs
        if any(all(set(values) & values_of(impl, c) for c, values in filters.items()) for impl in _with_code(spec))
    ]


def _tag_values(specs: Rows, category: str) -> list[dict[str, Any]]:
    rows = [spec.tags for spec in specs]
    if category in IMPL_TAGS:
        rows = [impl.impl_tags for spec in specs for impl in _with_code(spec)]
    counts = Counter(value for tags in rows for value in _texts(tags, category))
    return [{"value": value, "count": n} for value, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))]


@pytest.fixture
def specs() -> Rows:
    rows = random_catalogue(random.Random(2))
    for spec in rows:
        spec.title = spec.title or "Untitled"  # the one gap the column does not allow
    # The JSON columns take these too: a value listed twice counts once, and what is no list or no text has no values.
    rows[0].tags = {"plot_type": ["a", "a"], "features": "ij"}
    odd = next(impl for spec in rows for impl in _with_code(spec))
    odd.impl_tags = {"techniques": ["o", {}, 3, "o"], "patterns": "st", "styling": 3}
    return rows


@pytest.fixture
def repository(specs: Rows):
    """The database behind both readers. It finds the specs of a spec-level filter itself, as the real one does."""
    repo = MagicMock()
    # A copy, so that a change to the index can't change the rows it is compared with.
    repo.get_all = AsyncMock(return_value=copy.deepcopy(specs))
    repo.search_by_tag_filters = AsyncMock(side_effect=lambda filters: _spec_level(specs, filters))
    impl_repo = MagicMock(get_ids_with_code=AsyncMock(return_value=ids_with_code(specs)))
    clear_cache()
    with (
        patch("api.mcp.server.is_db_configured", return_value=True),
        patch("api.mcp.server.get_mcp_db_session", AsyncMock()),
        patch("api.mcp.server.SpecRepository", return_value=repo),
        patch("api.mcp.server.ImplRepository", return_value=impl_repo),
        patch("api.routers.plots.get_db_context"),
        patch("api.routers.plots.SpecRepository", return_value=repo),
        patch("api.routers.plots.ImplRepository", return_value=impl_repo),
    ):
        yield repo
    clear_cache()


def _same(answer: list[dict[str, Any]], expected: list[dict[str, Any]]) -> bool:
    """Equal as the client receives it, so the order of the fields counts too."""
    return json.dumps(answer) == json.dumps(expected)


async def test_every_answer_equals_the_rows_and_the_catalogue_is_read_once(specs, repository) -> None:
    rng = random.Random(3)
    # The catalogue has the rows that `images` and `/specs` leave out.
    assert any(not spec.impls for spec in specs)
    assert any(impl.code and not impl.preview_url_light for spec in specs for impl in spec.impls)
    assert any(impl.code is None and impl.preview_url_light for spec in specs for impl in spec.impls)

    assert _same(await list_specs(), _summaries(specs))
    for limit in (0, 1, 7, 100, -1):
        for offset in (0, 3, 24, 25, 60, -2):
            assert _same(await list_specs(limit, offset), _summaries(specs[offset : offset + limit])), (limit, offset)

    for category in (*SPEC_TAGS, *IMPL_TAGS):
        assert _same(await get_tag_values(category), _tag_values(specs, category)), category

    found = 0
    for n in range(300):
        # Two thirds without a spec-level filter: those are the ones the index answers.
        categories = list(VOCABULARY if n % 3 == 0 else [*IMPL_TAGS, "library"])
        filters = {
            category: rng.choices([*VOCABULARY[category], "no-such-value"], k=rng.randint(0, 2))
            for category in rng.sample(categories, rng.randint(0, 3))
        }
        used = {category: values for category, values in filters.items() if values}
        expected = _spec_level(specs, {c: v for c, v in used.items() if c in SPEC_TAGS})
        if impl_filters := {c: v for c, v in used.items() if c not in SPEC_TAGS}:
            expected = _impl_level(expected, impl_filters)
        limit = rng.choice([1, 5, 100])
        assert _same(await search_specs_by_tags(**filters, limit=limit), _summaries(expected[:limit])), filters
        found += 0 < len(expected) < len(specs)
    assert found > 100  # most filters picked some specs, not all and not none

    repository.get_all.assert_awaited_once()
    # The entry that the startup prewarm fills and `/plots/filter` reads.
    assert len(get_cache("filter:all").specs) == len(specs)


async def test_a_search_reads_each_tag_category_once_however_many_values_it_asks_for(specs, repository) -> None:
    """The comparison runs on the event loop, so its work must not grow with values times implementations."""
    with patch("api.mcp.server.tag_values", side_effect=tag_values) as read:
        assert await search_specs_by_tags(techniques=[f"unknown-{n}" for n in range(1000)]) == []
    assert read.call_count == sum(len(_with_code(spec)) for spec in specs)


async def test_an_answer_shares_nothing_with_the_index(specs, repository) -> None:
    """Every call reads the same index, so a caller that edits its answer must not edit the next one."""
    for spec in [*await list_specs(), *await search_specs_by_tags()]:
        for values in (spec["tags"] or {}).values():
            if isinstance(values, list):
                values.append("edited")
        spec.clear()

    assert _same(await list_specs(), _summaries(specs))
