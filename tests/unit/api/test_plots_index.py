"""The filter index answers exactly what the definition of a filter says.

`_filtered_view` works on bitmasks. The reference below spells the definition out,
row by row, as the route computed it before the index: an image passes a group when
one of the group's values is one of its own (OR), and passes the filter when it
passes every group (AND). Totals, counts and their order must be equal.
"""

import random
from collections import Counter
from types import SimpleNamespace

from api.routers.plots import _CATEGORIES, _build_index, _filtered_view, _get_category_values


SPEC_TAGS = {"plot_type": "abc", "data_type": "de", "domain": "fgh", "features": "ijkl"}
IMPL_TAGS = {"dependencies": "mn", "techniques": "opqr", "patterns": "st", "dataprep": "uv", "styling": "wx"}
LIBRARIES = {"matplotlib": "python", "seaborn": "python", "ggplot2": "r", "makie": "julia"}


def _catalogue(rng: random.Random) -> list[SimpleNamespace]:
    """25 specs with random tags; some without tags, implementations, a preview or a title."""

    def tags(kinds: dict[str, str]) -> dict[str, list[str]] | None:
        if rng.random() < 0.1:
            return None
        return {kind: rng.sample(values, rng.randint(0, len(values))) for kind, values in kinds.items()}

    specs = []
    for n in range(25):
        impls = [
            SimpleNamespace(
                library_id=library,
                library=SimpleNamespace(language=language),
                quality_score=90.0,
                impl_tags=tags(IMPL_TAGS),
                preview_url_light=url,
                preview_url_dark=url,
                preview_html_light=None,
                preview_html_dark=None,
                preview_url=url,
                preview_html=None,
            )
            for library, language in LIBRARIES.items()
            if rng.random() < 0.8
            for url in [None if rng.random() < 0.1 else f"https://example.org/{n}/{library}.png"]
        ]
        specs.append(SimpleNamespace(id=f"spec-{n}", title=f"Spec {n}", tags=tags(SPEC_TAGS), impls=impls))
    return specs


def _reference(specs: list[SimpleNamespace], groups: list[dict]) -> tuple[list[str], dict, list[dict]]:
    rows = [
        (
            impl.preview_url,
            {
                c: _get_category_values(
                    c, spec.id, impl.library_id, impl.library.language, spec.tags or {}, impl.impl_tags or {}
                )
                for c in _CATEGORIES
            },
        )
        for spec in specs
        for impl in spec.impls
        if impl.preview_url
    ]

    def passing(some_groups: list[dict]) -> list[tuple[str, dict]]:
        return [row for row in rows if all(set(g["values"]) & set(row[1][g["category"]]) for g in some_groups)]

    def count(some_rows: list[tuple[str, dict]], category: str) -> list[tuple[str, int]]:
        counts = Counter(value for _, values in some_rows for value in values[category])
        return sorted(counts.items(), key=lambda x: (-x[1], x[0]))

    matched = passing(groups)
    or_counts = [count(passing(groups[:i] + groups[i + 1 :]), g["category"]) for i, g in enumerate(groups)]
    return [url for url, _ in matched], {c: count(matched, c) for c in _CATEGORIES}, or_counts


def test_filtered_view_equals_the_definition() -> None:
    rng = random.Random(1)
    specs = _catalogue(rng)
    index = _build_index(specs)
    vocabulary = {category: [*values, "no-such-value"] for category, values in index.members.items()}
    empty = 0
    for _ in range(300):
        groups = [
            {"category": category, "values": rng.choices(vocabulary[category], k=rng.randint(1, 3))}
            for category in rng.choices(_CATEGORIES, k=rng.randint(0, 4))
        ]
        urls, counts, or_counts = _reference(specs, groups)
        view = _filtered_view(index, groups)

        assert (view.total, [image["url"] for image in view.images]) == (len(urls), urls), groups
        # As lists of pairs: the order of the counts is part of the answer.
        assert {c: list(v.items()) for c, v in view.counts.items()} == counts, groups
        assert [list(v.items()) for v in view.orCounts] == or_counts, groups
        assert view.globalCounts == index.global_counts
        empty += not urls
    assert 0 < empty < 200  # both kinds of answer were compared
