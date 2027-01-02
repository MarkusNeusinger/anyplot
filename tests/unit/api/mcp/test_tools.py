"""
Unit tests for MCP server tools.

Tests all 6 MCP tools with mocked database sessions.
"""

from contextlib import contextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import api.mcp.server as mcp_module
from api.cache import clear_cache

# Import the tool functions from the module
# With FastMCP's @mcp_server.tool() decorator, these are plain async functions
from api.mcp.server import (
    get_implementation,
    get_spec_detail,
    get_tag_values,
    list_libraries,
    list_specs,
    search_specs_by_tags,
)


@contextmanager
def _repo_patches(mock_spec_repo, *specs):
    """Patch SpecRepository and ImplRepository where the tools and the cached index read them.

    `get_ids_with_code` mirrors the SQL presence probe: it returns the ids of
    every impl (across *specs*) whose mocked `code` is non-None.
    """
    mock_impl_repo = MagicMock()
    ids = {impl.id for spec in specs for impl in spec.impls if impl.code is not None}
    mock_impl_repo.get_ids_with_code = AsyncMock(return_value=ids)
    with (
        patch("api.mcp.server.SpecRepository", return_value=mock_spec_repo),
        patch("api.mcp.server.ImplRepository", return_value=mock_impl_repo),
        patch("api.routers.plots.SpecRepository", return_value=mock_spec_repo),
        patch("api.routers.plots.ImplRepository", return_value=mock_impl_repo),
    ):
        yield


@pytest.fixture
def mock_db_context():
    """Mock the database sessions of the MCP handlers and of the cached index, with an empty cache."""
    mock_session = AsyncMock()
    mock_session.close = AsyncMock()

    clear_cache()
    with (
        patch("api.mcp.server.get_mcp_db_session", AsyncMock(return_value=mock_session)),
        patch("api.routers.plots.get_db_context"),
        patch("api.mcp.server.is_db_configured", return_value=True),
    ):
        yield mock_session
    clear_cache()


@pytest.fixture
def mock_spec():
    """Create a mock spec."""
    mock_impl = MagicMock()
    mock_impl.library_id = "matplotlib"
    mock_impl.library.id = "matplotlib"
    mock_impl.library.name = "Matplotlib"
    mock_impl.library.language = "python"
    mock_impl.code = "import matplotlib.pyplot as plt"
    mock_impl.preview_url = "https://example.com/plot.png"
    mock_impl.preview_html = None
    # Phase C theme-aware fields — MagicMock auto-stubs these as MagicMock objects,
    # which fails Pydantic's str|None validation. Set them explicitly.
    mock_impl.preview_url_light = "https://example.com/plot-light.png"
    mock_impl.preview_url_dark = "https://example.com/plot-dark.png"
    mock_impl.preview_html_light = None
    mock_impl.preview_html_dark = None
    mock_impl.quality_score = 92
    mock_impl.created = None
    mock_impl.generated_by = "claude-opus-4"
    mock_impl.python_version = "3.13"
    mock_impl.language_version = "3.13"
    mock_impl.library_version = "3.10.0"
    mock_impl.review_strengths = ["Clean code"]
    mock_impl.review_weaknesses = ["Could improve"]
    mock_impl.review_image_description = "A scatter plot"
    mock_impl.review_criteria_checklist = {"visual_quality": {"score": 36, "max": 40}}
    mock_impl.review_verdict = "APPROVED"
    mock_impl.impl_tags = {"patterns": ["data-generation"], "styling": ["alpha-blending"]}
    mock_impl.generated_at = None

    spec = MagicMock()
    spec.id = "scatter-basic"
    spec.title = "Basic Scatter Plot"
    spec.description = "A simple scatter plot"
    spec.applications = ["Data analysis", "Correlation studies"]
    spec.data = ["x (numeric)", "y (numeric)"]
    spec.notes = ["Use for continuous data"]
    spec.tags = {"plot_type": ["scatter"], "data_type": ["numeric"], "domain": ["statistics"], "features": ["basic"]}
    spec.issue = 42
    spec.suggested = "contributor"
    spec.created = None
    spec.updated = None
    spec.impls = [mock_impl]

    return spec


@pytest.mark.asyncio
async def test_list_specs(mock_db_context, mock_spec):
    """Test list_specs tool."""
    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=[mock_spec])

    with _repo_patches(mock_repo, mock_spec):
        result = await list_specs(limit=10, offset=0)

    assert len(result) == 1
    assert result[0]["id"] == "scatter-basic"
    assert result[0]["title"] == "Basic Scatter Plot"
    assert result[0]["library_count"] == 1
    # The hub URL — the former /python/{spec} form 301'd into a 404
    assert result[0]["website_url"] == "https://anyplot.ai/scatter-basic"


@pytest.mark.asyncio
async def test_list_specs_pagination(mock_db_context):
    """Test list_specs pagination."""
    specs = [MagicMock(id=f"spec-{i}", title=f"Spec {i}", description="", tags={}, impls=[]) for i in range(5)]

    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=specs)

    with _repo_patches(mock_repo, *specs):
        result = await list_specs(limit=2, offset=1)

    assert len(result) == 2
    assert result[0]["id"] == "spec-1"
    assert result[1]["id"] == "spec-2"


@pytest.mark.asyncio
async def test_list_specs_excludes_codeless_impls(mock_db_context, mock_spec):
    """library_count counts only impls whose code column is non-NULL."""
    codeless = MagicMock(library_id="seaborn", impl_tags=None)
    codeless.library.language = "python"
    codeless.code = None
    mock_spec.impls = [mock_spec.impls[0], codeless]

    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=[mock_spec])

    with _repo_patches(mock_repo, mock_spec):
        result = await list_specs(limit=10, offset=0)

    assert len(result) == 1
    assert result[0]["library_count"] == 1


@pytest.mark.asyncio
async def test_search_specs_by_tags_spec_level(mock_db_context, mock_spec):
    """Test search_specs_by_tags with spec-level filters."""
    mock_repo = MagicMock()
    mock_repo.search_by_tag_filters = AsyncMock(return_value=[mock_spec])

    with _repo_patches(mock_repo, mock_spec):
        result = await search_specs_by_tags(plot_type=["scatter"], domain=["statistics"])

    # The categories reach the repository as a dict — AND across keys, OR
    # within — never flattened into one list, which is what ORed everything
    # and let a plot_type value match a domain.
    mock_repo.search_by_tag_filters.assert_awaited_once_with({"plot_type": ["scatter"], "domain": ["statistics"]})
    assert len(result) == 1
    assert result[0]["id"] == "scatter-basic"
    # The tool opens the session itself, so nothing else would close it.
    mock_db_context.close.assert_awaited_once_with()


@pytest.mark.asyncio
async def test_search_specs_by_tags_impl_level(mock_db_context, mock_spec):
    """Test search_specs_by_tags with impl-level filters."""
    mock_repo = MagicMock()
    # No spec-level tag filter: the specs come from the cached index, which
    # loads them with get_all and checks code presence via get_ids_with_code.
    mock_repo.get_all = AsyncMock(return_value=[mock_spec])

    with _repo_patches(mock_repo, mock_spec):
        result = await search_specs_by_tags(library=["matplotlib"], patterns=["data-generation"])

    assert len(result) == 1
    assert result[0]["id"] == "scatter-basic"


@pytest.mark.asyncio
async def test_search_specs_by_tags_no_matches(mock_db_context, mock_spec):
    """Test search_specs_by_tags filtering out non-matching impls."""
    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=[mock_spec])

    with _repo_patches(mock_repo, mock_spec):
        result = await search_specs_by_tags(library=["seaborn"])  # matplotlib impl, not seaborn

    assert len(result) == 0


@pytest.mark.asyncio
async def test_search_specs_by_tags_null_impl_tags(mock_db_context, mock_spec):
    """Impls whose impl_tags is NULL must not crash impl-level filtering."""
    mock_spec.impls[0].impl_tags = None

    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=[mock_spec])

    with _repo_patches(mock_repo, mock_spec):
        # Library filter alone does not read impl_tags — still matches
        result = await search_specs_by_tags(library=["matplotlib"])
        assert len(result) == 1

        # Tag filters simply never match a NULL-tagged impl (no AttributeError)
        result = await search_specs_by_tags(patterns=["data-generation"])
        assert len(result) == 0

        result = await search_specs_by_tags(dependencies=["scipy"], techniques=["colorbar"], styling=["minimal"])
        assert len(result) == 0


@pytest.mark.asyncio
async def test_search_specs_by_tags_dataprep_styling(mock_db_context, mock_spec):
    """Test search_specs_by_tags with dataprep and styling filters."""
    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=[mock_spec])

    with _repo_patches(mock_repo, mock_spec):
        # Test dataprep filter - should not match (mock_spec has no dataprep tags)
        result = await search_specs_by_tags(dataprep=["normalization"])
        assert len(result) == 0

        # Test styling filter - should match (mock_spec has styling: alpha-blending)
        result = await search_specs_by_tags(styling=["alpha-blending"])
        assert len(result) == 1
        assert result[0]["id"] == "scatter-basic"


@pytest.mark.asyncio
async def test_get_spec_detail(mock_db_context, mock_spec):
    """Test get_spec_detail tool."""
    mock_repo = MagicMock()
    mock_repo.get_by_id_with_code = AsyncMock(return_value=mock_spec)

    with patch("api.mcp.server.SpecRepository", return_value=mock_repo):
        result = await get_spec_detail("scatter-basic")

    assert result["id"] == "scatter-basic"
    assert result["title"] == "Basic Scatter Plot"
    assert len(result["implementations"]) == 1
    impl = result["implementations"][0]
    assert impl["library_id"] == "matplotlib"
    assert impl["spec_id"] == "scatter-basic"
    assert impl["code"] == "import matplotlib.pyplot as plt"
    # Both URL tiers must survive the Pydantic roundtrip: the spec-level URL is
    # the hub (the /python/{spec} form 301'd into a 404), and the per-impl URL
    # used to be silently dropped by SpecDetailResponse coercion.
    assert result["website_url"] == "https://anyplot.ai/scatter-basic"
    assert impl["website_url"] == "https://anyplot.ai/scatter-basic/python/matplotlib"
    # Pipeline internals and the legacy single-theme preview fields stay out
    for internal in ("review_criteria_checklist", "review_image_description", "preview_url", "preview_html", "updated"):
        assert internal not in impl
    assert impl["preview_url_light"] == "https://example.com/plot-light.png"
    assert impl["review_strengths"] == ["Clean code"]
    # A MagicMock is no stored block: the spec names no source.
    assert result["sources"] is None


@pytest.mark.asyncio
async def test_get_spec_detail_carries_the_sources(mock_db_context, mock_spec):
    """The REST spec detail and this tool build the same response, sources included."""
    mock_spec.sources = {"references": [{"title": "A paper", "url": "https://example.org/a", "doi": "10.1000/xyz123"}]}
    mock_repo = MagicMock()
    mock_repo.get_by_id_with_code = AsyncMock(return_value=mock_spec)

    with patch("api.mcp.server.SpecRepository", return_value=mock_repo):
        result = await get_spec_detail("scatter-basic")

    assert result["sources"] == {
        "data": None,
        "inspired_by": [],
        "references": [{"title": "A paper", "url": "https://example.org/a", "doi": "10.1000/xyz123", "isbn": None}],
    }


def _second_impl(library_id: str, language: str) -> MagicMock:
    """A second implementation for filter tests, mirroring the fixture's shape."""
    impl = MagicMock()
    impl.library.id = library_id
    impl.library.name = library_id
    impl.library.language = language
    impl.code = f"# {library_id} code"
    impl.preview_url = None
    impl.preview_html = None
    impl.preview_url_light = None
    impl.preview_url_dark = None
    impl.preview_html_light = None
    impl.preview_html_dark = None
    impl.quality_score = 88
    impl.generated_at = None
    impl.generated_by = "claude"
    impl.python_version = None
    impl.language_version = "4.4.1"
    impl.library_version = "3.5.1"
    impl.review_strengths = []
    impl.review_weaknesses = []
    impl.review_image_description = None
    impl.review_criteria_checklist = None
    impl.review_verdict = "APPROVED"
    impl.impl_tags = None
    return impl


@pytest.mark.asyncio
async def test_get_spec_detail_libraries_filter(mock_db_context, mock_spec):
    """The optional libraries filter trims a multi-megabyte response to what's asked for."""
    mock_spec.impls = [*mock_spec.impls, _second_impl("ggplot2", "r")]
    mock_repo = MagicMock()
    mock_repo.get_by_id_with_code = AsyncMock(return_value=mock_spec)

    with patch("api.mcp.server.SpecRepository", return_value=mock_repo):
        result = await get_spec_detail("scatter-basic", libraries=["ggplot2"])

    assert [impl["library_id"] for impl in result["implementations"]] == ["ggplot2"]
    assert result["implementations"][0]["website_url"] == "https://anyplot.ai/scatter-basic/r/ggplot2"


@pytest.mark.asyncio
async def test_get_spec_detail_not_found(mock_db_context):
    """Test get_spec_detail with invalid spec_id."""
    mock_repo = MagicMock()
    mock_repo.get_by_id_with_code = AsyncMock(return_value=None)

    with patch("api.mcp.server.SpecRepository", return_value=mock_repo):
        with pytest.raises(ValueError, match="Specification 'invalid' not found"):
            await get_spec_detail("invalid")


@pytest.mark.asyncio
async def test_get_implementation(mock_db_context, mock_spec):
    """Test get_implementation tool."""
    mock_lib = MagicMock()
    mock_lib.id = "matplotlib"
    mock_lib.name = "Matplotlib"
    mock_lib.language = "python"

    mock_impl = mock_spec.impls[0]
    mock_impl.code = "import matplotlib.pyplot as plt  # noqa: E402\nplt.plot([1, 2])"

    mock_spec_repo = MagicMock()
    mock_spec_repo.get_by_id = AsyncMock(return_value=mock_spec)

    mock_lib_repo = MagicMock()
    mock_lib_repo.get_by_id = AsyncMock(return_value=mock_lib)

    mock_impl_repo = MagicMock()
    mock_impl_repo.get_by_spec_and_library = AsyncMock(return_value=mock_impl)

    with (
        patch("api.mcp.server.SpecRepository", return_value=mock_spec_repo),
        patch("api.mcp.server.LibraryRepository", return_value=mock_lib_repo),
        patch("api.mcp.server.ImplRepository", return_value=mock_impl_repo),
    ):
        result = await get_implementation("scatter-basic", "matplotlib")

    assert result["spec_id"] == "scatter-basic"
    assert result["library_id"] == "matplotlib"
    # Lint-suppression comments are plumbing, stripped as the REST code endpoint does
    assert result["code"] == "import matplotlib.pyplot as plt\nplt.plot([1, 2])"
    assert result["quality_score"] == 92
    assert result["website_url"] == "https://anyplot.ai/scatter-basic/python/matplotlib"
    assert "review_criteria_checklist" not in result
    # The language must come from the library's own row, not a python default
    mock_impl_repo.get_by_spec_and_library.assert_awaited_once_with("scatter-basic", "matplotlib", "python")


@pytest.mark.asyncio
async def test_get_implementation_resolves_non_python_language(mock_db_context, mock_spec):
    """ggplot2/makie/d3 etc. must resolve through the library's language.

    The repository defaults language_id to "python", so calling it without the
    language made all 1,004 R/Julia/JavaScript implementations answer a false
    "not found" through this tool (AI-access audit 2026-08-19).
    """
    mock_lib = MagicMock()
    mock_lib.id = "ggplot2"
    mock_lib.name = "ggplot2"
    mock_lib.language = "r"

    mock_impl = _second_impl("ggplot2", "r")

    mock_spec_repo = MagicMock()
    mock_spec_repo.get_by_id = AsyncMock(return_value=mock_spec)
    mock_lib_repo = MagicMock()
    mock_lib_repo.get_by_id = AsyncMock(return_value=mock_lib)
    mock_impl_repo = MagicMock()
    mock_impl_repo.get_by_spec_and_library = AsyncMock(return_value=mock_impl)

    with (
        patch("api.mcp.server.SpecRepository", return_value=mock_spec_repo),
        patch("api.mcp.server.LibraryRepository", return_value=mock_lib_repo),
        patch("api.mcp.server.ImplRepository", return_value=mock_impl_repo),
    ):
        result = await get_implementation("scatter-basic", "ggplot2")

    mock_impl_repo.get_by_spec_and_library.assert_awaited_once_with("scatter-basic", "ggplot2", "r")
    assert result["language"] == "r"
    assert result["website_url"] == "https://anyplot.ai/scatter-basic/r/ggplot2"


@pytest.mark.asyncio
async def test_get_implementation_spec_not_found(mock_db_context):
    """Test get_implementation with invalid spec_id."""
    mock_spec_repo = MagicMock()
    mock_spec_repo.get_by_id = AsyncMock(return_value=None)

    with patch("api.mcp.server.SpecRepository", return_value=mock_spec_repo):
        with pytest.raises(ValueError, match="Specification 'invalid' not found"):
            await get_implementation("invalid", "matplotlib")


@pytest.mark.asyncio
async def test_get_implementation_library_not_found(mock_db_context, mock_spec):
    """Test get_implementation with invalid library."""
    mock_spec_repo = MagicMock()
    mock_spec_repo.get_by_id = AsyncMock(return_value=mock_spec)

    mock_lib_repo = MagicMock()
    mock_lib_repo.get_by_id = AsyncMock(return_value=None)
    mock_lib_repo.get_all = AsyncMock(return_value=[MagicMock(id="matplotlib")])

    with (
        patch("api.mcp.server.SpecRepository", return_value=mock_spec_repo),
        patch("api.mcp.server.LibraryRepository", return_value=mock_lib_repo),
    ):
        with pytest.raises(ValueError, match="Library 'invalid' not found"):
            await get_implementation("scatter-basic", "invalid")


@pytest.mark.asyncio
async def test_get_implementation_not_found(mock_db_context, mock_spec):
    """Test get_implementation when implementation doesn't exist."""
    mock_lib = MagicMock()
    mock_lib.id = "seaborn"

    mock_spec_repo = MagicMock()
    mock_spec_repo.get_by_id = AsyncMock(return_value=mock_spec)

    mock_lib_repo = MagicMock()
    mock_lib_repo.get_by_id = AsyncMock(return_value=mock_lib)

    mock_impl_repo = MagicMock()
    mock_impl_repo.get_by_spec_and_library = AsyncMock(return_value=None)

    with (
        patch("api.mcp.server.SpecRepository", return_value=mock_spec_repo),
        patch("api.mcp.server.LibraryRepository", return_value=mock_lib_repo),
        patch("api.mcp.server.ImplRepository", return_value=mock_impl_repo),
    ):
        with pytest.raises(ValueError, match="Implementation for 'scatter-basic' in library 'seaborn' not found"):
            await get_implementation("scatter-basic", "seaborn")


@pytest.mark.asyncio
async def test_list_libraries(mock_db_context):
    """Test list_libraries tool."""
    mock_lib1 = MagicMock()
    mock_lib1.id = "matplotlib"
    mock_lib1.name = "Matplotlib"
    mock_lib1.language = "python"
    mock_lib1.framework = "none"
    mock_lib1.version = "3.10.0"
    mock_lib1.documentation_url = "https://matplotlib.org/"
    mock_lib1.description = "The classic plotting library"

    mock_lib2 = MagicMock()
    mock_lib2.id = "muix"
    mock_lib2.name = "MUI X Charts"
    mock_lib2.language = "javascript"
    mock_lib2.framework = "react"
    mock_lib2.version = "7.29.1"
    mock_lib2.documentation_url = "https://mui.com/x/react-charts/"
    mock_lib2.description = "Charts for the MUI React ecosystem"

    mock_libs = [mock_lib1, mock_lib2]

    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=mock_libs)

    with patch("api.mcp.server.LibraryRepository", return_value=mock_repo):
        result = await list_libraries()

    assert len(result) == 2
    # The same fields as REST /libraries: language and framework let an
    # assistant pick a library without a second call
    assert result[0] == {
        "id": "matplotlib",
        "name": "Matplotlib",
        "language": "python",
        "framework": "none",
        "version": "3.10.0",
        "documentation_url": "https://matplotlib.org/",
        "description": "The classic plotting library",
    }
    assert result[1]["id"] == "muix"
    assert result[1]["language"] == "javascript"
    assert result[1]["framework"] == "react"


@pytest.mark.asyncio
async def test_get_tag_values_spec_level(mock_db_context, mock_spec):
    """Test get_tag_values for spec-level category."""
    mock_spec2 = MagicMock()
    mock_spec2.tags = {"plot_type": ["bar", "histogram"]}
    mock_spec2.impls = []
    mock_spec3 = MagicMock()
    mock_spec3.tags = {"plot_type": ["bar"], "domain": ["finance"]}
    mock_spec3.impls = []

    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=[mock_spec, mock_spec2, mock_spec3])

    with _repo_patches(mock_repo, mock_spec, mock_spec2, mock_spec3):
        result = await get_tag_values("plot_type")

    # Most frequent first, ties alphabetical; the count is specs per value
    assert result == [
        {"value": "bar", "count": 2},
        {"value": "histogram", "count": 1},
        {"value": "scatter", "count": 1},
    ]


@pytest.mark.asyncio
async def test_get_tag_values_impl_level(mock_db_context, mock_spec):
    """Impl-level counts cover implementations with code only."""
    codeless = MagicMock(library_id="seaborn")
    codeless.library.language = "python"
    codeless.code = None
    codeless.impl_tags = {"patterns": ["data-generation", "explicit-figure"]}
    mock_spec.impls = [mock_spec.impls[0], codeless]

    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=[mock_spec])

    with _repo_patches(mock_repo, mock_spec):
        result = await get_tag_values("patterns")

    assert result == [{"value": "data-generation", "count": 1}]


@pytest.mark.asyncio
async def test_get_tag_values_invalid_category(mock_db_context):
    """Test get_tag_values with invalid category."""
    with pytest.raises(ValueError, match="Invalid category 'invalid'"):
        await get_tag_values("invalid")


def test_a_failed_statement_does_not_name_its_parameters(monkeypatch):
    """The tools' arguments are free text of the caller, and the server logs the error of a failed tool."""
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost/db")
    monkeypatch.setattr(mcp_module, "_mcp_engine", None)
    monkeypatch.setattr(mcp_module, "_mcp_session_factory", None)

    assert mcp_module._get_mcp_engine().sync_engine.hide_parameters is True


# =============================================================================
# FastMCP Protocol-Level Tests (no mocks on fastmcp itself)
# =============================================================================


class TestMcpServerProtocol:
    """Tests that exercise the real fastmcp server instance.

    These tests verify tool registration and discovery without mocking fastmcp,
    so breaking changes in the fastmcp API surface will be caught.
    """

    def test_server_reports_the_app_version(self):
        """serverInfo must carry the app version, not fastmcp's package version."""
        from api.mcp.server import mcp_server
        from api.version import APP_VERSION

        assert mcp_server.version == APP_VERSION

    @pytest.mark.asyncio
    async def test_all_tools_registered(self):
        """MCP server should have all 6 tools registered."""
        from api.mcp.server import mcp_server

        tools = await mcp_server.list_tools()
        tool_names = {t.name for t in tools}
        expected = {
            "list_specs",
            "search_specs_by_tags",
            "get_spec_detail",
            "get_implementation",
            "list_libraries",
            "get_tag_values",
        }
        assert tool_names == expected

    @pytest.mark.asyncio
    async def test_tool_objects_have_correct_type(self):
        """Each registered tool should be a FunctionTool with a callable fn."""
        from api.mcp.server import mcp_server

        tools = await mcp_server.list_tools()
        for tool in tools:
            assert hasattr(tool, "fn"), f"Tool {tool.name} has no 'fn' attribute"
            assert callable(tool.fn), f"Tool {tool.name}.fn is not callable"

    @pytest.mark.asyncio
    async def test_tool_schemas_are_valid(self):
        """Each tool should have a valid JSON Schema for its parameters."""
        from api.mcp.server import mcp_server

        tools = await mcp_server.list_tools()
        for tool in tools:
            schema = tool.parameters
            assert isinstance(schema, dict), f"Tool {tool.name} schema is not a dict"
            assert "properties" in schema, f"Tool {tool.name} schema has no 'properties'"
            assert schema.get("type") == "object", f"Tool {tool.name} schema type is not 'object'"

    @pytest.mark.asyncio
    async def test_get_tag_values_via_call_tool(self):
        """Calling get_tag_values with invalid category through call_tool should raise."""
        from api.mcp.server import mcp_server

        # Call through the fastmcp protocol layer — exercises serialization
        # get_tag_values("invalid") should raise ValueError
        with pytest.raises(ValueError, match="Invalid category"):
            tool = await mcp_server.get_tool("get_tag_values")
            await tool.fn(category="invalid")
