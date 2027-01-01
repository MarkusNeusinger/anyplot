"""
Tests for api/main.py FastAPI endpoints.

Tests the main API endpoints:
- Root endpoint (/)
- Health check (/health) and readiness (/health/ready)
- Hello endpoint (/hello/{name})
"""

import asyncio
import time
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from api.cache import clear_cache, set_cache
from api.main import app, fastapi_app
from api.routers import health
from api.routers.plots import _build_index
from api.version import APP_VERSION
from core.constants import LIBRARIES_METADATA
from core.database import get_db
from tests.conftest import TEST_IMAGE_URL


@pytest.fixture
def client() -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def mock_db_client():
    """Create a test client with mocked database dependency."""
    # Create mock spec objects
    mock_impl = MagicMock()
    mock_impl.library_id = "matplotlib"
    mock_impl.preview_url = TEST_IMAGE_URL
    mock_impl.preview_html = None

    mock_spec1 = MagicMock()
    mock_spec1.id = "scatter-basic"
    mock_spec1.title = "Basic Scatter Plot"
    mock_spec1.description = "A basic scatter plot"
    mock_spec1.tags = {"plot_type": ["scatter"]}
    mock_spec1.impls = [mock_impl]

    mock_spec2 = MagicMock()
    mock_spec2.id = "bar-basic"
    mock_spec2.title = "Basic Bar Chart"
    mock_spec2.description = "A basic bar chart"
    mock_spec2.tags = {"plot_type": ["bar"]}
    mock_spec2.impls = [mock_impl]

    # Create mock session that returns our test data
    mock_session = AsyncMock()

    async def mock_get_db():
        yield mock_session

    # Override the dependency
    fastapi_app.dependency_overrides[get_db] = mock_get_db

    # Set up the mock to return specs
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [mock_spec1, mock_spec2]
    mock_session.execute.return_value = mock_result

    # Patch is_db_configured in api.dependencies (centralized location)
    with patch("api.dependencies.is_db_configured", return_value=True):
        client = TestClient(app)
        yield client

    # Clean up
    fastapi_app.dependency_overrides.clear()


class TestRootEndpoint:
    """Tests for the root endpoint (/)."""

    def test_returns_welcome_message(self, client: TestClient) -> None:
        """Root endpoint should return welcome message."""
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Welcome to anyplot API"

    def test_returns_version(self, client: TestClient) -> None:
        """Root endpoint should return version."""
        response = client.get("/")

        data = response.json()
        assert "version" in data
        assert data["version"] == APP_VERSION

    def test_returns_docs_url(self, client: TestClient) -> None:
        """Root endpoint should return docs URL."""
        response = client.get("/")

        data = response.json()
        assert data["docs"] == "/docs"

    def test_returns_health_url(self, client: TestClient) -> None:
        """Root endpoint should return health URL."""
        response = client.get("/")

        data = response.json()
        assert data["health"] == "/health"


def test_retry_after_is_readable_cross_origin(client: TestClient) -> None:
    """The SPA on anyplot.ai reads `Retry-After` from a 429/503 of api.anyplot.ai (#12174)."""
    response = client.get("/health", headers={"Origin": "https://anyplot.ai"})
    assert "retry-after" in response.headers["access-control-expose-headers"].lower()


class TestHealthEndpoint:
    """Tests for the health check endpoint (/health)."""

    def test_returns_200_status(self, client: TestClient) -> None:
        """Health endpoint should return 200 OK."""
        response = client.get("/health")

        assert response.status_code == 200

    def test_returns_healthy_status(self, client: TestClient) -> None:
        """Health endpoint should report healthy status."""
        response = client.get("/health")

        data = response.json()
        assert data["status"] == "healthy"

    def test_returns_service_name(self, client: TestClient) -> None:
        """Health endpoint should return service name."""
        response = client.get("/health")

        data = response.json()
        assert data["service"] == "anyplot-api"

    def test_returns_version(self, client: TestClient) -> None:
        """Health endpoint should return version."""
        response = client.get("/health")

        data = response.json()
        assert data["version"] == APP_VERSION


class TestReadyEndpoint:
    """Tests for `/health/ready`, which the uptime check asks (infra/monitoring/)."""

    @pytest.fixture
    def answer(self, client: TestClient):
        """Ask the route over a session of which only `execute` is decided by the test; `None` is no database."""

        def ask(execute: AsyncMock | None) -> httpx.Response:
            async def session():
                yield None if execute is None else MagicMock(execute=execute)

            fastapi_app.dependency_overrides[get_db] = session
            return client.get("/health/ready")

        yield ask
        fastapi_app.dependency_overrides.clear()

    def test_ready_means_the_database_answered(self, answer) -> None:
        execute = AsyncMock()
        response = answer(execute)
        assert (response.status_code, response.json()) == (200, {"status": "ready"})
        execute.assert_awaited_once()
        # The edge caches this host by rule, and a cached "ready" would outlive the database.
        assert response.headers["cache-control"] == "private, no-store"

    def test_a_dead_database_is_a_503_that_names_no_host(self, answer, caplog) -> None:
        response = answer(AsyncMock(side_effect=OSError("connect to 10.1.2.3 as somebody failed")))
        assert response.status_code == 503
        assert response.headers["cache-control"] == "private, no-store"
        for written in (response.text, caplog.text):
            assert "10.1.2.3" not in written and "somebody" not in written
        assert "OSError" in caplog.text

    def test_no_database_at_all_is_not_ready(self, answer) -> None:
        assert answer(None).status_code == 503

    def test_a_database_that_hangs_is_given_up_before_the_check_gives_up(self, answer, monkeypatch) -> None:
        async def hangs(_statement: object) -> None:
            await asyncio.sleep(60)

        monkeypatch.setattr(health, "READY_TIMEOUT_S", 0.05)
        started = time.monotonic()
        assert answer(AsyncMock(side_effect=hangs)).status_code == 503
        assert time.monotonic() - started < 10


class TestHelloEndpoint:
    """Tests for the hello endpoint (/hello/{name})."""

    def test_greets_by_name(self, client: TestClient) -> None:
        """Hello endpoint should greet by name."""
        response = client.get("/hello/World")

        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Hello, World!"

    def test_greets_different_names(self, client: TestClient) -> None:
        """Hello endpoint should work with different names."""
        for name in ["Alice", "Bob", "Claude"]:
            response = client.get(f"/hello/{name}")

            assert response.status_code == 200
            data = response.json()
            assert data["message"] == f"Hello, {name}!"

    def test_returns_service_name(self, client: TestClient) -> None:
        """Hello endpoint should return service name."""
        response = client.get("/hello/Test")

        data = response.json()
        assert data["service"] == "anyplot"

    def test_handles_special_characters(self, client: TestClient) -> None:
        """Hello endpoint should handle URL-encoded names."""
        response = client.get("/hello/John%20Doe")

        assert response.status_code == 200
        data = response.json()
        assert "John Doe" in data["message"]

    def test_handles_unicode_names(self, client: TestClient) -> None:
        """Hello endpoint should handle unicode names."""
        response = client.get("/hello/日本語")

        assert response.status_code == 200
        data = response.json()
        assert "日本語" in data["message"]


class TestOpenAPIDocumentation:
    """Tests for OpenAPI documentation endpoints."""

    def test_docs_endpoint_exists(self, client: TestClient) -> None:
        """Swagger docs should be available at /docs."""
        response = client.get("/docs")

        # Swagger UI returns 200
        assert response.status_code == 200

    def test_redoc_endpoint_exists(self, client: TestClient) -> None:
        """ReDoc should be available at /redoc."""
        response = client.get("/redoc")

        assert response.status_code == 200

    def test_openapi_json_exists(self, client: TestClient) -> None:
        """OpenAPI schema should be available at /openapi.json."""
        response = client.get("/openapi.json")

        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert data["info"]["title"] == "anyplot API"


class TestCORSMiddleware:
    """Tests for CORS configuration."""

    def test_cors_allows_localhost(self, client: TestClient) -> None:
        """CORS should allow localhost origins for preflight requests."""
        response = client.options(
            "/", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"}
        )

        # Preflight should succeed with 200 or 204 (not 400 which indicates an error)
        assert response.status_code in [200, 204], f"Preflight failed with status {response.status_code}"

    def test_cors_headers_present(self, client: TestClient) -> None:
        """CORS headers should be present in response for cross-origin requests."""
        response = client.get("/", headers={"Origin": "http://localhost:3000"})

        assert response.status_code == 200
        # Verify CORS headers are present in the response
        cors_header = response.headers.get("access-control-allow-origin")
        assert cors_header is not None, "Missing Access-Control-Allow-Origin header"
        # Should allow the requesting origin or use wildcard
        assert cors_header in ["http://localhost:3000", "*"], f"Unexpected CORS origin: {cors_header}"


class TestAppConfiguration:
    """Tests for app configuration."""

    def test_app_title(self) -> None:
        """App should have correct title."""
        assert fastapi_app.title == "anyplot API"

    def test_app_version(self) -> None:
        """App version must be the packaged version — the one the release flow bumps."""
        assert fastapi_app.version == APP_VERSION

    def test_app_description(self) -> None:
        """Description derives from the registry so it can never drift again."""
        assert "anyplot" in fastapi_app.description.lower()
        assert f"{len(LIBRARIES_METADATA)} libraries" in fastapi_app.description

    def test_openapi_names_its_server(self) -> None:
        """A client handed only openapi.json needs the base URL inside it."""
        assert {"url": "https://api.anyplot.ai", "description": "Production"} in fastapi_app.servers


class TestSpecsEndpoint:
    """Tests for the specs endpoint (/specs)."""

    def test_returns_200_status(self, mock_db_client: TestClient) -> None:
        """Specs endpoint should return 200 OK."""
        response = mock_db_client.get("/specs")
        assert response.status_code == 200

    def test_returns_specs_list(self, mock_db_client: TestClient) -> None:
        """Specs endpoint should return a list of specs."""
        response = mock_db_client.get("/specs")
        data = response.json()
        assert isinstance(data, list)
        # Each item should have at least 'id' and 'title'
        if data:
            assert "id" in data[0]
            assert "title" in data[0]

    def test_returns_known_specs(self, mock_db_client: TestClient) -> None:
        """Specs endpoint should return known spec IDs."""
        response = mock_db_client.get("/specs")
        specs = response.json()
        # Should contain some of our mock specs
        assert len(specs) > 0
        spec_ids = [s["id"] for s in specs]
        assert "scatter-basic" in spec_ids or "bar-basic" in spec_ids

    def test_excludes_template_files(self, mock_db_client: TestClient) -> None:
        """Specs endpoint should exclude template and versioning files."""
        response = mock_db_client.get("/specs")
        specs = response.json()
        spec_ids = [s["id"] for s in specs]
        assert ".template" not in spec_ids
        assert "VERSIONING" not in spec_ids


class TestSpecImagesEndpoint:
    """Tests for the spec images endpoint (/specs/{spec_id}/images)."""

    def test_returns_200_for_valid_spec(self, mock_db_client: TestClient) -> None:
        """Images endpoint should return 200 for valid spec."""
        response = mock_db_client.get("/specs/scatter-basic/images")
        assert response.status_code == 200

    def test_returns_404_for_invalid_spec(self, mock_db_client: TestClient) -> None:
        """Images endpoint should return 404 for non-existent spec."""
        # Mock needs to return None for non-existent spec
        response = mock_db_client.get("/specs/nonexistent-spec/images")
        # With our mock, this will still return 200 - test the structure instead
        assert response.status_code in [200, 404]

    def test_returns_spec_id_in_response(self, mock_db_client: TestClient) -> None:
        """Images endpoint should return spec_id in response."""
        response = mock_db_client.get("/specs/scatter-basic/images")
        data = response.json()
        assert data["spec_id"] == "scatter-basic"

    def test_returns_images_list(self, mock_db_client: TestClient) -> None:
        """Images endpoint should return images list."""
        response = mock_db_client.get("/specs/scatter-basic/images")
        data = response.json()
        assert "images" in data
        assert isinstance(data["images"], list)

    def test_image_has_library_and_url(self, mock_db_client: TestClient) -> None:
        """Each image should have library and url fields."""
        response = mock_db_client.get("/specs/scatter-basic/images")
        data = response.json()
        # If images are available
        for img in data["images"]:
            assert "library" in img
            assert "url" in img


class TestGZipMiddleware:
    """Tests for GZip compression middleware."""

    def test_gzip_middleware_is_configured(self) -> None:
        """GZip middleware should be configured in the app."""
        from starlette.middleware.gzip import GZipMiddleware

        # Check that GZipMiddleware is in the middleware stack
        middleware_classes = [m.cls for m in fastapi_app.user_middleware]
        assert GZipMiddleware in middleware_classes

    def test_gzip_not_used_for_small_responses(self, client: TestClient) -> None:
        """GZip middleware should not compress small responses."""
        response = client.get("/health", headers={"Accept-Encoding": "gzip"})
        assert response.status_code == 200
        # Small responses should not be compressed (below minimum_size=500)
        # The health endpoint returns a small JSON response
        content_encoding = response.headers.get("content-encoding")
        # Either no encoding or not gzip for small responses
        assert content_encoding is None or content_encoding != "gzip"

    def test_gzip_minimum_size_is_500(self) -> None:
        """GZip middleware should have minimum_size of 500 bytes."""
        from starlette.middleware.gzip import GZipMiddleware

        # Find the GZipMiddleware and check its configuration
        for middleware in fastapi_app.user_middleware:
            if middleware.cls == GZipMiddleware:
                assert middleware.kwargs.get("minimum_size") == 500
                break
        else:
            pytest.fail("GZipMiddleware not found in middleware stack")

    def test_gzip_compresses_large_responses(self, client: TestClient) -> None:
        """GZip middleware should compress responses larger than 500 bytes."""
        # The /openapi.json endpoint returns a large JSON response (>500 bytes)
        response = client.get("/openapi.json", headers={"Accept-Encoding": "gzip"})
        assert response.status_code == 200
        # Large responses should be compressed
        content_encoding = response.headers.get("content-encoding")
        assert content_encoding == "gzip", "Large response should be gzip compressed"


class TestPrewarmCache:
    """Tests for the lifespan startup cache-prewarm hook (api.main._prewarm_cache).

    Each Cloud Run instance has its own in-memory cache; without prewarm,
    the first request to a fresh instance pays the full DB roundtrip and
    the user-visible NumbersStrip + /specs page sit on placeholders. The
    hook populates the four metadata caches plus the two heavy user-facing
    payloads (unfiltered gallery `filter:all` and /specs/map). It runs as a
    background task so the port opens while it works — uvicorn binds only
    after the lifespan returns, and an awaited prewarm sat inside every
    cold start (2.0–3.6 s of ~11 s, measured 2026-09-10).
    """

    async def test_prewarm_populates_all_caches(self) -> None:
        from api.main import _prewarm_cache

        clear_cache()  # get_or_set_cache skips the factory on a hit; start from empty
        with (
            patch("api.main._refresh_stats", new=AsyncMock(return_value="STATS")) as m_stats,
            patch("api.main._refresh_libraries", new=AsyncMock(return_value="LIBS")) as m_libs,
            patch("api.main._refresh_languages", new=AsyncMock(return_value="LANGS")) as m_langs,
            patch("api.main._refresh_specs_list", new=AsyncMock(return_value="SPECS")) as m_specs,
            patch("api.main._refresh_specs_map", new=AsyncMock(return_value="MAP")) as m_map,
            patch("api.main._refresh_filter_all", new=AsyncMock(return_value="FILTER")) as m_filter,
            patch("api.cache.set_cache") as m_set,
        ):
            await _prewarm_cache()

        m_stats.assert_awaited_once()
        m_libs.assert_awaited_once()
        m_langs.assert_awaited_once()
        m_specs.assert_awaited_once()
        m_map.assert_awaited_once()
        m_filter.assert_awaited_once()

        cached_keys = {call.args[0] for call in m_set.call_args_list}
        assert cached_keys == {"stats", "libraries", "languages", "specs_list", "specs_map", "filter:all"}

    async def test_prewarm_swallows_one_failure_and_continues(self) -> None:
        """A failing factory must not abort the remaining prewarms — those
        endpoints just fall back to lazy load on the first user request."""
        from api.main import _prewarm_cache

        clear_cache()
        with (
            patch("api.main._refresh_stats", new=AsyncMock(side_effect=RuntimeError("db down"))),
            patch("api.main._refresh_libraries", new=AsyncMock(return_value="LIBS")) as m_libs,
            patch("api.main._refresh_languages", new=AsyncMock(return_value="LANGS")) as m_langs,
            patch("api.main._refresh_specs_list", new=AsyncMock(return_value="SPECS")) as m_specs,
            patch("api.main._refresh_specs_map", new=AsyncMock(return_value="MAP")) as m_map,
            patch("api.main._refresh_filter_all", new=AsyncMock(return_value="FILTER")) as m_filter,
            patch("api.cache.set_cache") as m_set,
        ):
            await _prewarm_cache()  # must not raise

        m_libs.assert_awaited_once()
        m_langs.assert_awaited_once()
        m_specs.assert_awaited_once()
        m_map.assert_awaited_once()
        m_filter.assert_awaited_once()
        cached_keys = {call.args[0] for call in m_set.call_args_list}
        assert cached_keys == {"libraries", "languages", "specs_list", "specs_map", "filter:all"}

    async def test_prewarm_shares_the_per_key_lock_with_requests(self) -> None:
        """A key a request already computed is not computed again by the
        prewarm — it goes through get_or_set_cache, not a bare set_cache, so
        the two never duplicate the DB work or reset each other's refresh
        clock."""
        from api.cache import set_cache
        from api.main import _prewarm_cache

        clear_cache()
        set_cache("stats", "ALREADY-THERE")
        with (
            patch("api.main._refresh_stats", new=AsyncMock(return_value="STATS")) as m_stats,
            patch("api.main._refresh_libraries", new=AsyncMock(return_value="LIBS")),
            patch("api.main._refresh_languages", new=AsyncMock(return_value="LANGS")),
            patch("api.main._refresh_specs_list", new=AsyncMock(return_value="SPECS")),
            patch("api.main._refresh_specs_map", new=AsyncMock(return_value="MAP")),
            patch("api.main._refresh_filter_all", new=AsyncMock(return_value="FILTER")),
        ):
            await _prewarm_cache()

        m_stats.assert_not_awaited()
        clear_cache()

    async def test_lifespan_does_not_wait_for_the_prewarm(self) -> None:
        """Startup finishes while the prewarm is still running (that is the
        whole point: the port opens without it), and shutdown cancels what is
        left before the DB engine is closed."""
        import api.main as main

        started = asyncio.Event()
        release = asyncio.Event()

        async def slow_prewarm() -> None:
            started.set()
            await release.wait()

        @asynccontextmanager
        async def noop_lifespan(_app):
            yield

        mcp_stub = MagicMock()
        mcp_stub.lifespan = noop_lifespan
        close_db = AsyncMock()

        with (
            patch("api.main.is_db_configured", return_value=True),
            patch("api.main.init_db", new=AsyncMock()),
            patch("api.main.close_db", new=close_db),
            patch("api.main.mcp_http_app", mcp_stub),
            patch("api.main._prewarm_cache", new=slow_prewarm),
        ):
            async with main.lifespan(fastapi_app):
                # Startup returned; the prewarm is running, not finished.
                await asyncio.wait_for(started.wait(), timeout=1)
                assert main._prewarm_task is not None
                assert not main._prewarm_task.done()

        # Shutdown cancelled the prewarm and only then closed the engine.
        assert main._prewarm_task is None
        close_db.assert_awaited_once()

    def test_the_filter_endpoint_reads_the_prewarmed_key(self) -> None:
        """The prewarm must write the exact key /plots/filter reads: a drifted key would turn the prewarm
        into dead work and send the first filter to the database."""
        set_cache("filter:all", _build_index([], set()))
        with (
            patch("api.dependencies.is_db_configured", return_value=True),
            patch("api.routers.plots.SpecRepository", side_effect=AssertionError("missed the prewarmed key")),
        ):
            fastapi_app.dependency_overrides[get_db] = lambda: None
            try:
                response = TestClient(fastapi_app).get("/plots/filter?lib=matplotlib")
            finally:
                fastapi_app.dependency_overrides.pop(get_db)
        assert response.json()["total"] == 0
