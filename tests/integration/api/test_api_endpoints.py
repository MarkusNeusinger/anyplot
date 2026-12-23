"""
API integration tests with SQLite in-memory database.

Tests full API stack using FastAPI's dependency override mechanism
with SQLite in-memory database for fast, isolated testing.
"""

import json
from unittest.mock import MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker

from api.cache import clear_cache
from api.dependencies import get_db
from api.main import app, fastapi_app, mcp_http_app


pytestmark = pytest.mark.integration


@pytest.fixture
async def client(test_db_with_data):
    """
    Create test client with SQLite database override.

    Uses FastAPI's dependency_overrides to inject the test database
    session instead of the production database. Also patches
    is_db_configured to return True.
    """
    # Clear cache to ensure fresh data for each test
    clear_cache()

    async def override_get_db():
        yield test_db_with_data

    fastapi_app.dependency_overrides[get_db] = override_get_db

    # Patch is_db_configured to return True (it checks env vars, not dependencies)
    with patch("api.dependencies.is_db_configured", return_value=True):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    fastapi_app.dependency_overrides.clear()


class TestSpecsEndpoints:
    """Integration tests for /specs endpoints."""

    async def test_get_specs_with_db(self, client):
        """Should return all specs from database."""
        response = await client.get("/specs")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2
        assert data[0]["id"] in ["scatter-basic", "bar-grouped"]

    async def test_get_spec_detail(self, client):
        """Should return spec detail with implementations."""
        response = await client.get("/specs/scatter-basic")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "scatter-basic"
        assert data["title"] == "Basic Scatter Plot"
        assert "implementations" in data
        assert len(data["implementations"]) == 2

    async def test_get_spec_detail_carries_the_sources(self, client):
        """The deferred `specs.sources` column is loaded by the spec detail and served in the stored form."""
        response = await client.get("/specs/scatter-basic")

        assert response.status_code == 200
        sources = response.json()["sources"]
        assert sources["data"] == "computed"
        assert [entry["title"] for entry in sources["inspired_by"]] == ["An example plotting project"]
        assert sources["references"][0] == {
            "title": "An example paper",
            "url": "https://doi.org/10.1000/xyz123",
            "doi": "10.1000/xyz123",
            "isbn": None,
        }
        assert sources["references"][1]["isbn"] == "978-3-16-148410-0"

    async def test_a_spec_without_sources_serves_null(self, client):
        response = await client.get("/specs/bar-grouped")

        assert response.status_code == 200
        assert response.json()["sources"] is None

    async def test_the_crawler_hub_shows_and_marks_up_the_sources(self, client):
        """The prerendered hub loads the spec by id too; its body lists the sources and its page node names them."""
        response = await client.get("/seo-proxy/scatter-basic")

        assert response.status_code == 200
        page = response.text
        assert '<h2>Sources</h2><h3>Inspired by</h3><ul><li><a href="https://example.org/project">' in page
        assert '<a href="https://doi.org/10.1000/xyz123">doi:10.1000/xyz123</a>' in page
        assert "ISBN 978-3-16-148410-0" in page
        assert '"isBasedOn": [{"@type": "CreativeWork", "name": "An example plotting project"' in page
        assert '"citation": [' in page

    async def test_get_spec_not_found(self, client):
        """Should return 404 for non-existent spec."""
        response = await client.get("/specs/nonexistent")

        assert response.status_code == 404

    async def test_get_spec_images(self, client):
        """Should return images for spec."""
        response = await client.get("/specs/scatter-basic/images")

        assert response.status_code == 200
        data = response.json()
        assert "images" in data
        assert len(data["images"]) == 2


class TestLibrariesEndpoints:
    """Integration tests for /libraries endpoints."""

    async def test_get_libraries(self, client):
        """Should return all libraries."""
        response = await client.get("/libraries")

        assert response.status_code == 200
        data = response.json()
        assert "libraries" in data
        assert len(data["libraries"]) == 2

    async def test_get_library_images(self, client):
        """Should return images for library."""
        response = await client.get("/libraries/matplotlib/images")

        assert response.status_code == 200
        data = response.json()
        assert "images" in data
        assert len(data["images"]) == 2

    async def test_get_library_images_invalid(self, client):
        """Should return 404 for invalid library."""
        response = await client.get("/libraries/invalid/images")

        assert response.status_code == 404


class TestStatsEndpoints:
    """Integration tests for /stats endpoint."""

    async def test_get_stats(self, client):
        """Should return statistics from database."""
        response = await client.get("/stats")

        assert response.status_code == 200
        data = response.json()
        assert data["specs"] == 2
        assert data["plots"] == 3  # 2 scatter + 1 bar
        assert data["libraries"] == 2


class TestPlotsFilterEndpoints:
    """Integration tests for /plots/filter endpoint."""

    async def test_filter_no_params(self, client):
        """Should return all images when no filters."""
        response = await client.get("/plots/filter")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 3
        assert len(data["images"]) == 3

    async def test_filter_by_library(self, client):
        """Should filter by library."""
        response = await client.get("/plots/filter?lib=matplotlib")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2  # scatter-matplotlib + bar-matplotlib
        assert all(img["library"] == "matplotlib" for img in data["images"])

    async def test_filter_by_spec(self, client):
        """Should filter by spec."""
        response = await client.get("/plots/filter?spec=scatter-basic")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2  # scatter-matplotlib + scatter-seaborn
        assert all(img["spec_id"] == "scatter-basic" for img in data["images"])

    async def test_filter_by_plot_type(self, client):
        """Should filter by plot type tag."""
        response = await client.get("/plots/filter?plot=scatter")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2

    async def test_filter_combined(self, client):
        """Should filter by multiple parameters (AND logic)."""
        response = await client.get("/plots/filter?lib=matplotlib&plot=scatter")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1  # Only scatter-matplotlib
        assert data["images"][0]["library"] == "matplotlib"
        assert data["images"][0]["spec_id"] == "scatter-basic"


class TestMcpEndpoint:
    """The MCP tools over the real transport and a real session; the unit tests mock both."""

    async def test_one_database_session_answers_every_catalogue_tool(self, client, test_engine):
        """The first call loads the cached index inside the MCP request; the calls after it need no database."""

        async def call(tool: str, **arguments):
            response = await client.post(
                "/mcp/",
                headers={"Accept": "application/json, text/event-stream"},
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": tool, "arguments": arguments},
                },
            )
            [event] = [line for line in response.text.splitlines() if line.startswith("data:")]
            return json.loads(event.removeprefix("data:"))["result"]["structuredContent"]["result"]

        sessions = MagicMock(side_effect=async_sessionmaker(test_engine, expire_on_commit=False))
        with (
            patch("api.mcp.server.is_db_configured", return_value=True),
            patch("core.database.connection.engine", test_engine),
            patch("core.database.connection.AsyncSessionLocal", sessions),
        ):
            async with mcp_http_app.lifespan(fastapi_app):
                specs = await call("list_specs")
                with_seaborn = await call("search_specs_by_tags", library=["seaborn"])
                plot_types = await call("get_tag_values", category="plot_type")

        assert {spec["id"]: spec["library_count"] for spec in specs} == {"scatter-basic": 2, "bar-grouped": 1}
        assert with_seaborn == [spec for spec in specs if spec["id"] == "scatter-basic"]
        assert plot_types == [{"value": "bar", "count": 1}, {"value": "scatter", "count": 1}]
        sessions.assert_called_once_with()


class TestDownloadEndpoints:
    """Integration tests for /download endpoint (image proxy)."""

    async def test_download_spec_not_found(self, client):
        """Should return 404 for non-existent spec."""
        response = await client.get("/download/nonexistent/matplotlib")

        assert response.status_code == 404

    async def test_download_impl_not_found(self, client):
        """Should return 404 for non-existent implementation."""
        response = await client.get("/download/scatter-basic/plotly")

        assert response.status_code == 404


class TestSeoEndpoints:
    """Integration tests for SEO endpoints."""

    async def test_robots_txt(self, client):
        """Should return robots.txt blocking crawlers from all routes."""
        response = await client.get("/robots.txt")
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/plain; charset=utf-8"
        assert "User-agent: *" in response.text
        assert "Disallow: /" in response.text

    async def test_sitemap(self, client):
        """Should return sitemap XML with spec URLs."""
        response = await client.get("/sitemap.xml")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/xml"
        content = response.text
        assert "scatter-basic" in content
        assert "bar-grouped" in content


class TestHealthEndpoints:
    """Integration tests for health endpoints."""

    async def test_root(self, client):
        """Should return API info."""
        response = await client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Welcome to anyplot API"
        assert "version" in data

    async def test_health_check(self, client):
        """Should return healthy status."""
        response = await client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "anyplot-api"

    async def test_hello(self, client):
        """Should return personalized greeting."""
        response = await client.get("/hello/World")

        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Hello, World!"


class TestFeedbackEndpoint:
    """Integration tests for POST /feedback (issue #5662)."""

    async def test_submit_minimal(self, client, test_db_with_data):
        """Should accept a minimal feedback entry and persist it."""
        response = await client.post("/feedback", json={"message": "Looks great!"})

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

        from sqlalchemy import select

        from core.database.models import Feedback

        result = await test_db_with_data.execute(select(Feedback))
        rows = list(result.scalars().all())
        assert len(rows) == 1
        assert rows[0].message == "Looks great!"
        assert rows[0].reaction is None

    async def test_submit_with_context(self, client, test_db_with_data):
        """Should persist all optional context fields."""
        payload = {
            "message": "Bug on mobile",
            "reaction": "bug",
            "contact": "user@example.com",
            "path": "/scatter-basic/python/matplotlib",
            "spec_id": "scatter-basic",
            "library_id": "matplotlib",
            "language": "python",
            "viewport": "375x812",
            "session_id": "abc-123",
        }
        response = await client.post("/feedback", json=payload)

        assert response.status_code == 200

        from sqlalchemy import select

        from core.database.models import Feedback

        result = await test_db_with_data.execute(select(Feedback))
        row = result.scalars().one()
        assert row.message == "Bug on mobile"
        assert row.reaction == "bug"
        assert row.contact == "user@example.com"
        assert row.spec_id == "scatter-basic"
        assert row.library_id == "matplotlib"
        assert row.language == "python"
        assert row.viewport == "375x812"
        assert row.session_id == "abc-123"

    async def test_honeypot_silently_dropped(self, client, test_db_with_data):
        """Should return 200 but write nothing when the honeypot field is filled."""
        response = await client.post("/feedback", json={"message": "spam", "website": "http://spam.example"})

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

        from sqlalchemy import select

        from core.database.models import Feedback

        result = await test_db_with_data.execute(select(Feedback))
        assert list(result.scalars().all()) == []

    async def test_empty_message_rejected(self, client):
        """Should reject whitespace-only message with 400."""
        response = await client.post("/feedback", json={"message": "   "})
        assert response.status_code == 400

    async def test_message_too_long_rejected(self, client):
        """Should reject messages over 500 chars with 400."""
        response = await client.post("/feedback", json={"message": "x" * 501})
        assert response.status_code == 400

    async def test_invalid_reaction_rejected(self, client):
        """Should reject reactions outside the allow-list with 400."""
        response = await client.post("/feedback", json={"message": "hello", "reaction": "fire"})
        assert response.status_code == 400

    async def test_empty_message_and_no_reaction_rejected(self, client):
        """Submissions with neither message nor reaction should 400."""
        response = await client.post("/feedback", json={})
        assert response.status_code == 400

    async def test_rate_limit_triggers_after_threshold(self, client):
        """Should return 429 once a single IP exceeds the per-minute limit.

        Each request uses a distinct message so the duplicate-suppression
        filter (silent 200) doesn't mask the rate limiter under test.
        """
        headers = {"x-forwarded-for": "203.0.113.42"}
        for i in range(5):
            ok = await client.post("/feedback", json={"message": f"spam-{i}"}, headers=headers)
            assert ok.status_code == 200

        blocked = await client.post("/feedback", json={"message": "spam-blocked"}, headers=headers)
        assert blocked.status_code == 429

        # A 👍 on a plot is not blocked by the free-text limit — its own cap is looser.
        vote = await client.post(
            "/feedback",
            json={"reaction": "thumbs_up", "spec_id": "scatter-basic", "library_id": "matplotlib"},
            headers=headers,
        )
        assert vote.status_code == 200

    async def test_one_plot_vote_per_session_and_image(self, client, test_db_with_data):
        """A second 👍/👎 from the same session on the same image is dropped silently."""
        vote = {"spec_id": "scatter-basic", "library_id": "matplotlib", "language": "python", "session_id": "s1"}
        first = await client.post("/feedback", json={**vote, "reaction": "thumbs_up"})
        flipped = await client.post("/feedback", json={**vote, "reaction": "thumbs_down"})
        other_image = await client.post("/feedback", json={**vote, "library_id": "plotly", "reaction": "thumbs_down"})
        assert (first.status_code, flipped.status_code, other_image.status_code) == (200, 200, 200)

        from sqlalchemy import select

        from core.database.models import Feedback

        result = await test_db_with_data.execute(select(Feedback).order_by(Feedback.library_id))
        rows = list(result.scalars().all())
        assert [(r.library_id, r.reaction) for r in rows] == [("matplotlib", "thumbs_up"), ("plotly", "thumbs_down")]

    async def test_a_session_may_rate_a_regenerated_plot_once(self, client, test_db_with_data):
        """A vote on the version before the last update does not block a vote on the current one; a second vote on
        the current one is still dropped, and the old row stays."""
        from datetime import datetime, timedelta, timezone

        from sqlalchemy import select

        from core.database import FeedbackRepository, ImplRepository
        from core.database.models import Feedback

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        vote = {"spec_id": "scatter-basic", "library_id": "matplotlib", "language": "python", "session_id": "s1"}
        await FeedbackRepository(test_db_with_data).create(
            {**vote, "reaction": "thumbs_down", "created_at": now - timedelta(days=3)}
        )
        await ImplRepository(test_db_with_data).upsert(
            "scatter-basic", "matplotlib", {"updated": now - timedelta(days=1)}, "python"
        )

        new_version = await client.post("/feedback", json={**vote, "reaction": "thumbs_up"})
        repeat = await client.post("/feedback", json={**vote, "reaction": "thumbs_down"})
        assert (new_version.status_code, repeat.status_code) == (200, 200)

        result = await test_db_with_data.execute(select(Feedback).order_by(Feedback.created_at))
        assert [r.reaction for r in result.scalars().all()] == ["thumbs_down", "thumbs_up"]
