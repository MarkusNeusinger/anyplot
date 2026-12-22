"""The filter index answers exactly what the definition of a filter says.

`_filtered_view` works on bitmasks. The reference below spells the definition out,
row by row: an image passes a group when one of the group's values is one of its own
(OR), and passes the filter when it passes every group (AND). The image rows, the
counts and the order of both must be equal.
"""

import random
from collections import Counter
from types import SimpleNamespace

import pytest

from api.routers.plots import _CATEGORIES, _build_index, _filtered_view, _get_category_values


SPEC_TAGS = {"plot_type": "abc", "data_type": "de", "domain": "fgh", "features": "ijkl"}
IMPL_TAGS = {"dependencies": "mn", "techniques": "opqr", "patterns": "st", "dataprep": "uv", "styling": "wx"}
LIBRARIES = {"matplotlib": "python", "seaborn": "python", "ggplot2": "r", "makie": "julia"}


def random_catalogue(rng: random.Random) -> list[SimpleNamespace]:
    """25 specs with random tags; some without tags, one tag category, implementations, a title, a description, code,
    or one of the previews."""

    def maybe[T](value: T) -> T | None:
        return None if rng.random() < 0.1 else value

    def tags(kinds: dict[str, str]) -> dict[str, list[str] | None] | None:
        return maybe({kind: maybe(rng.sample(values, rng.randint(0, len(values)))) for kind, values in kinds.items()})

    def impl(n: int, library: str, language: str) -> SimpleNamespace:
        light, dark, html_light, html_dark = (
            maybe(f"https://example.org/{n}/{library}/plot-{name}")
            for name in ("light.png", "dark.png", "light.html", "dark.html")
        )
        return SimpleNamespace(
            id=f"{n}-{library}",
            code=maybe("code"),
            library_id=library,
            library=maybe(SimpleNamespace(language=language)),
            quality_score=rng.randint(50, 100),
            impl_tags=tags(IMPL_TAGS),
            preview_url_light=light,
            preview_url_dark=dark,
            preview_html_light=html_light,
            preview_html_dark=html_dark,
            preview_url=light,
            preview_html=html_light,
        )

    return [
        SimpleNamespace(
            id=f"spec-{n}",
            title=maybe(f"Spec {n}"),
            description=maybe(f"What spec {n} shows"),
            tags=tags(SPEC_TAGS),
            impls=maybe([impl(n, *item) for item in LIBRARIES.items() if rng.random() < 0.8]) or [],
        )
        for n in range(25)
    ]


def ids_with_code(specs: list[SimpleNamespace]) -> set[str]:
    return {impl.id for spec in specs for impl in spec.impls if impl.code is not None}


def _reference(specs: list[SimpleNamespace], groups: list[dict]) -> tuple[list[dict], dict, list[list]]:
    rows = []
    for spec in specs:
        for impl in spec.impls:
            if not impl.preview_url_light:
                continue
            language = impl.library.language if impl.library else "python"
            image = {
                "spec_id": spec.id,
                "library": impl.library_id,
                "language": language,
                "quality": impl.quality_score,
                "url_light": impl.preview_url_light,
                "url_dark": impl.preview_url_dark,
                "html_light": impl.preview_html_light,
                "html_dark": impl.preview_html_dark,
                "url": impl.preview_url_light,
                "html": impl.preview_html_light,
                "title": spec.title,
            }
            own = (spec.id, impl.library_id, language, spec.tags or {}, impl.impl_tags or {})
            rows.append((image, {c: _get_category_values(c, *own) or [] for c in _CATEGORIES}))

    def passing(some_groups: list[dict]) -> list[tuple[dict, dict]]:
        return [row for row in rows if all(set(g["values"]) & set(row[1][g["category"]]) for g in some_groups)]

    def count(some_rows: list[tuple[dict, dict]], category: str) -> list[tuple[str, int]]:
        counts = Counter(value for _, values in some_rows for value in values[category])
        return sorted(counts.items(), key=lambda x: (-x[1], x[0]))

    matched = passing(groups)
    or_counts = [count(passing(groups[:i] + groups[i + 1 :]), g["category"]) for i, g in enumerate(groups)]
    return [image for image, _ in matched], {c: count(matched, c) for c in _CATEGORIES}, or_counts


def test_filtered_view_equals_the_definition() -> None:
    rng = random.Random(1)
    specs = random_catalogue(rng)
    index = _build_index(specs, ids_with_code(specs))
    vocabulary = {category: [*values, "no-such-value"] for category, values in index.members.items()}
    titles = {spec.id: spec.title for spec in specs if spec.impls and spec.title}
    assert len(titles) < len(specs)
    empty = 0
    for _ in range(300):
        groups = [
            {"category": category, "values": rng.choices(vocabulary[category], k=rng.randint(1, 3))}
            for category in rng.choices(_CATEGORIES, k=rng.randint(0, 4))
        ]
        images, counts, or_counts = _reference(specs, groups)
        view = _filtered_view(index, groups)

        assert (view.total, view.images) == (len(images), images), groups
        # As lists of pairs: the order of the counts is part of the answer.
        assert {c: list(v.items()) for c, v in view.counts.items()} == counts, groups
        assert [list(v.items()) for v in view.orCounts] == or_counts, groups
        assert view.globalCounts == index.global_counts
        assert view.specTitles == titles
        empty += not images
    assert 0 < empty < 200  # both kinds of answer were compared
    # Every request reads the same index, so a view that changed it would change the answers after it.
    assert vars(index) == vars(_build_index(specs, ids_with_code(specs)))


@pytest.mark.parametrize(
    ("value", "counts_as"),
    [
        (1, []),
        (True, []),
        ("abc", []),
        ({"a": 1}, []),
        (None, []),
        (["a", {}, ["b"], 3, None], ["a"]),
        (["a", "b", "a"], ["a", "b"]),
    ],
)
def test_a_tag_category_counts_each_of_its_texts_once_and_nothing_else(value: object, counts_as: list[str]) -> None:
    """The JSON column takes them all, and the one row must not fail the index that every reader shares."""
    specs = random_catalogue(random.Random(3))
    with_preview = next(
        spec for spec in specs if spec.tags and any(i.preview_url_light and i.impl_tags for i in spec.impls)
    )
    implementation = next(i for i in with_preview.impls if i.preview_url_light and i.impl_tags)
    with_preview.tags["features"] = implementation.impl_tags["dependencies"] = counts_as
    expected = _build_index(specs, ids_with_code(specs))

    with_preview.tags["features"] = implementation.impl_tags["dependencies"] = value
    index = _build_index(specs, ids_with_code(specs))

    assert (index.members, index.global_counts) == (expected.members, expected.global_counts)
    assert next(spec for spec in index.specs if spec.id == with_preview.id).tags["features"] == value
