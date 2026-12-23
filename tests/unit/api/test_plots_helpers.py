"""
Tests for plots filter helper functions.

Directly tests the pure helper functions in api/routers/plots.py.
"""

from api.routers.plots import _get_category_values


class TestGetCategoryValues:
    """Tests for _get_category_values."""

    def test_lang_category(self) -> None:
        result = _get_category_values("lang", "scatter-basic", "matplotlib", "python", {}, {})
        assert result == ["python"]

    def test_lang_category_r(self) -> None:
        result = _get_category_values("lang", "biplot-pca", "ggplot2", "r", {}, {})
        assert result == ["r"]

    def test_lang_category_empty(self) -> None:
        result = _get_category_values("lang", "s", "m", "", {}, {})
        assert result == []

    def test_lib_category(self) -> None:
        result = _get_category_values("lib", "scatter-basic", "matplotlib", "python", {}, {})
        assert result == ["matplotlib"]

    def test_spec_category(self) -> None:
        result = _get_category_values("spec", "scatter-basic", "matplotlib", "python", {}, {})
        assert result == ["scatter-basic"]

    def test_spec_level_category(self) -> None:
        spec_tags = {"plot_type": ["scatter", "line"]}
        result = _get_category_values("plot", "s", "m", "python", spec_tags, {})
        assert result == ["scatter", "line"]

    def test_impl_level_category(self) -> None:
        impl_tags = {"techniques": ["annotations", "colorbar"]}
        result = _get_category_values("tech", "s", "m", "python", {}, impl_tags)
        assert result == ["annotations", "colorbar"]

    def test_unknown_category(self) -> None:
        result = _get_category_values("unknown", "s", "m", "python", {}, {})
        assert result == []

    def test_data_category(self) -> None:
        spec_tags = {"data_type": ["numeric"]}
        result = _get_category_values("data", "s", "m", "python", spec_tags, {})
        assert result == ["numeric"]

    def test_dom_category(self) -> None:
        spec_tags = {"domain": ["statistics", "finance"]}
        result = _get_category_values("dom", "s", "m", "python", spec_tags, {})
        assert result == ["statistics", "finance"]

    def test_feat_category(self) -> None:
        spec_tags = {"features": ["basic", "3d"]}
        result = _get_category_values("feat", "s", "m", "python", spec_tags, {})
        assert result == ["basic", "3d"]

    def test_dep_category(self) -> None:
        impl_tags = {"dependencies": ["scipy"]}
        result = _get_category_values("dep", "s", "m", "python", {}, impl_tags)
        assert result == ["scipy"]

    def test_pat_category(self) -> None:
        impl_tags = {"patterns": ["data-generation"]}
        result = _get_category_values("pat", "s", "m", "python", {}, impl_tags)
        assert result == ["data-generation"]

    def test_prep_category(self) -> None:
        impl_tags = {"dataprep": ["binning"]}
        result = _get_category_values("prep", "s", "m", "python", {}, impl_tags)
        assert result == ["binning"]

    def test_style_category(self) -> None:
        impl_tags = {"styling": ["minimal-chrome"]}
        result = _get_category_values("style", "s", "m", "python", {}, impl_tags)
        assert result == ["minimal-chrome"]

    def test_missing_key_in_tags(self) -> None:
        spec_tags = {"other_key": ["value"]}
        result = _get_category_values("plot", "s", "m", "python", spec_tags, {})
        assert result == []
