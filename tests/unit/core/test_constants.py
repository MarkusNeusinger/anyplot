"""
Tests for core/constants.py.

Tests the centralized constants and helper functions.
"""

from core.constants import (
    INTERACTIVE_LIBRARIES,
    LANGUAGE_FILE_EXTENSIONS,
    LANGUAGES_METADATA,
    LIBRARIES_METADATA,
    QUALITY_THRESHOLD_APPROVAL,
    QUALITY_THRESHOLD_FINAL_APPROVAL,
    SUPPORTED_LANGUAGES,
    SUPPORTED_LIBRARIES,
    language_file_extensions,
    library_file_extension,
)


class TestSupportedLibraries:
    """Tests for SUPPORTED_LIBRARIES constant."""

    def test_contains_expected_libraries(self) -> None:
        """Should contain exactly the expected catalog of library IDs.

        8 Python + ggplot2 (R) + makie (Julia) + chartjs/d3/echarts/highcharts
        (framework-agnostic JavaScript) + muix (React/MUI X JavaScript) = 15.
        (highcharts moved Python → JavaScript in Phase 2, so Python is now 8.)
        """
        expected = {
            "altair",
            "bokeh",
            "chartjs",
            "d3",
            "echarts",
            "ggplot2",
            "highcharts",
            "letsplot",
            "makie",
            "matplotlib",
            "muix",
            "plotly",
            "plotnine",
            "pygal",
            "seaborn",
        }
        assert SUPPORTED_LIBRARIES == expected

    def test_is_frozenset(self) -> None:
        """Should be a frozenset (immutable)."""
        assert isinstance(SUPPORTED_LIBRARIES, frozenset)


class TestLibrariesMetadata:
    """Tests for LIBRARIES_METADATA constant."""

    def test_ids_match_supported_libraries(self) -> None:
        """All metadata IDs should match SUPPORTED_LIBRARIES."""
        metadata_ids = {lib["id"] for lib in LIBRARIES_METADATA}
        assert metadata_ids == SUPPORTED_LIBRARIES

    def test_each_library_has_required_fields(self) -> None:
        """Each library should have all required fields (its version comes from core/library_versions.py)."""
        required_fields = {"id", "name", "language_id", "framework", "documentation_url", "description"}
        for lib in LIBRARIES_METADATA:
            assert required_fields.issubset(lib.keys()), f"Missing fields in {lib.get('id', 'unknown')}"

    def test_framework_values_are_valid(self) -> None:
        """Every library's framework must be one of the allowed values."""
        allowed = {"none", "react", "vue", "svelte", "angular"}
        for lib in LIBRARIES_METADATA:
            assert lib["framework"] in allowed, f"{lib['id']} has invalid framework {lib['framework']}"

    def test_javascript_libraries_are_framework_none(self) -> None:
        """JavaScript libraries are all framework-agnostic.

        chartjs/d3/echarts shipped in Phase 1; highcharts migrated Python →
        JavaScript in Phase 2 (the native highcharts.js outweighs the
        highcharts-core wrapper ~200×, per library-expansion.md §6).
        """
        for lib_id in ("chartjs", "d3", "echarts", "highcharts"):
            lib = next(lib for lib in LIBRARIES_METADATA if lib["id"] == lib_id)
            assert lib["language_id"] == "javascript"
            assert lib["framework"] == "none"

    def test_muix_is_react_javascript_tsx(self) -> None:
        """MUI X is JavaScript with framework=react and a .tsx override.

        It is the first React (framework != none) and first `.tsx` entry — the
        real end-to-end exercise of both the `framework` field and the
        per-library file_extension override. React is a runtime constraint, not a
        language, so language_id stays `javascript` (library-expansion.md §6).
        """
        muix = next(lib for lib in LIBRARIES_METADATA if lib["id"] == "muix")
        assert muix["language_id"] == "javascript"
        assert muix["framework"] == "react"
        assert muix["file_extension"] == ".tsx"

    def test_documentation_urls_are_valid(self) -> None:
        """Documentation URLs should be valid HTTP(S) URLs."""
        for lib in LIBRARIES_METADATA:
            url = lib["documentation_url"]
            assert url.startswith("http://") or url.startswith("https://"), f"Invalid URL for {lib['id']}: {url}"

    def test_ggplot2_is_r_language(self) -> None:
        """ggplot2 is the catalog's first non-Python entry."""
        ggplot2 = next(lib for lib in LIBRARIES_METADATA if lib["id"] == "ggplot2")
        assert ggplot2["language_id"] == "r"

    def test_makie_is_julia_language(self) -> None:
        """Makie is the catalog's first Julia entry (Phase 5)."""
        makie = next(lib for lib in LIBRARIES_METADATA if lib["id"] == "makie")
        assert makie["language_id"] == "julia"


class TestInteractiveLibraries:
    """Tests for INTERACTIVE_LIBRARIES constant."""

    def test_is_subset_of_supported(self) -> None:
        """Interactive libraries should be a subset of supported libraries."""
        assert INTERACTIVE_LIBRARIES.issubset(SUPPORTED_LIBRARIES)

    def test_contains_expected_libraries(self) -> None:
        """Should contain the expected interactive libraries.

        The browser-rendered JavaScript libraries (chartjs, d3, echarts,
        highcharts, and the React MUI X entry muix) ship a self-contained
        interactive HTML page alongside the static PNG.
        """
        expected = {"altair", "bokeh", "chartjs", "d3", "echarts", "highcharts", "letsplot", "muix", "plotly", "pygal"}
        assert INTERACTIVE_LIBRARIES == expected

    def test_matplotlib_seaborn_plotnine_not_interactive(self) -> None:
        """Static-only libraries should not be in interactive set."""
        assert "matplotlib" not in INTERACTIVE_LIBRARIES
        assert "seaborn" not in INTERACTIVE_LIBRARIES
        assert "plotnine" not in INTERACTIVE_LIBRARIES


class TestQualityThresholds:
    """Tests for quality threshold constants."""

    def test_threshold_values(self) -> None:
        """The first review needs 90, the last one after four repair attempts 50."""
        assert QUALITY_THRESHOLD_APPROVAL == 90
        assert QUALITY_THRESHOLD_FINAL_APPROVAL == 50


class TestSupportedLanguages:
    """Tests for SUPPORTED_LANGUAGES + LANGUAGES_METADATA."""

    def test_contains_python_r_julia_and_javascript(self) -> None:
        """Catalog supports Python, R, Julia, and JavaScript."""
        assert SUPPORTED_LANGUAGES == {"python", "r", "julia", "javascript"}

    def test_metadata_ids_match_supported(self) -> None:
        """Every LANGUAGES_METADATA entry must appear in SUPPORTED_LANGUAGES."""
        metadata_ids = {lang["id"] for lang in LANGUAGES_METADATA}
        assert metadata_ids == SUPPORTED_LANGUAGES

    def test_each_language_has_required_fields(self) -> None:
        """Each language must declare id, name, file_extension (its runtime version comes from core/library_versions.py)."""
        required = {"id", "name", "file_extension", "documentation_url", "description"}
        for lang in LANGUAGES_METADATA:
            assert required.issubset(lang.keys()), f"Missing fields in language {lang.get('id', 'unknown')}"

    def test_file_extensions_map(self) -> None:
        """LANGUAGE_FILE_EXTENSIONS exposes the same data as a mapping."""
        assert LANGUAGE_FILE_EXTENSIONS["python"] == ".py"
        assert LANGUAGE_FILE_EXTENSIONS["r"] == ".R"
        assert LANGUAGE_FILE_EXTENSIONS["julia"] == ".jl"
        assert LANGUAGE_FILE_EXTENSIONS["javascript"] == ".js"

    def test_every_library_references_known_language(self) -> None:
        """No library may point at a language we don't list in LANGUAGES_METADATA."""
        known = SUPPORTED_LANGUAGES
        for lib in LIBRARIES_METADATA:
            assert lib["language_id"] in known, f"{lib['id']} has unknown language_id {lib['language_id']}"


class TestLibraryFileExtensions:
    """Tests for the per-library extension override mechanism."""

    def test_library_inherits_language_default(self) -> None:
        """Libraries without an override get their language's default extension."""
        assert library_file_extension("matplotlib") == ".py"
        assert library_file_extension("ggplot2") == ".R"
        assert library_file_extension("makie") == ".jl"
        assert library_file_extension("chartjs") == ".js"
        assert library_file_extension("d3") == ".js"
        assert library_file_extension("echarts") == ".js"

    def test_muix_overrides_to_tsx(self) -> None:
        """MUI X is the one library that overrides its language default (.js → .tsx)."""
        assert library_file_extension("muix") == ".tsx"

    def test_unknown_library_falls_back_to_py(self) -> None:
        """Unknown libraries default to .py rather than raising."""
        assert library_file_extension("does-not-exist") == ".py"

    def test_language_file_extensions_javascript_is_js_and_tsx(self) -> None:
        """JavaScript discovery scans both `.js` (chartjs/d3/echarts/highcharts)
        and `.tsx` (muix, the React entry)."""
        assert language_file_extensions("javascript") == {".js", ".tsx"}

    def test_language_file_extensions_single_extension_languages(self) -> None:
        """Languages without per-library overrides expose just their default."""
        assert language_file_extensions("python") == {".py"}
        assert language_file_extensions("r") == {".R"}
        assert language_file_extensions("julia") == {".jl"}

    def test_language_file_extensions_unknown_language(self) -> None:
        """An unknown language has no extensions to scan."""
        assert language_file_extensions("cobol") == set()
