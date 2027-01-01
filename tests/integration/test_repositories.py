"""
Integration tests for repository classes.

Tests actual database operations with SQLite in-memory database.
Tests Repository layer interaction with database (no HTTP layer).
"""

from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from core.database.models import LinkShare, SearchMiss
from core.database.repositories import (
    AgentFeedbackRepository,
    FeedbackRepository,
    ImplRepository,
    LibraryRepository,
    LinkShareRepository,
    SearchMissRepository,
    SpecRepository,
)


pytestmark = pytest.mark.integration


class TestSpecSourcesColumn:
    """The storage contract of `specs.sources` that the API deploy order relies on."""

    async def test_sources_round_trip_sql_null_and_loaded_only_on_request(self, test_session):
        from sqlalchemy import inspect, text
        from sqlalchemy.orm import undefer

        from core.database.models import Spec

        block = {"references": [{"title": "An example textbook", "url": "https://example.org/book"}]}
        test_session.add_all(
            [
                Spec(id="with-sources", title="With sources", sources=block),
                Spec(id="without-sources", title="Without sources", sources=None),
            ]
        )
        await test_session.commit()
        test_session.expunge_all()

        # None is stored as SQL NULL, not as the JSON value null, so `IS NULL` finds exactly the spec without sources.
        null_ids = (await test_session.execute(text("SELECT id FROM specs WHERE sources IS NULL"))).scalars().all()
        assert set(null_ids) == {"without-sources"}

        # A plain select leaves the deferred column unloaded: no existing query names it.
        spec = (await test_session.execute(select(Spec).where(Spec.id == "with-sources"))).scalar_one()
        assert "sources" in inspect(spec).unloaded
        test_session.expunge_all()

        # Asked for with undefer, the block comes back as stored.
        loaded = (
            await test_session.execute(select(Spec).where(Spec.id == "with-sources").options(undefer(Spec.sources)))
        ).scalar_one()
        assert loaded.sources == block


class TestSpecRepository:
    """Integration tests for SpecRepository."""

    async def test_get_all(self, test_db_with_data):
        """Should fetch all specs with implementations."""
        repo = SpecRepository(test_db_with_data)
        specs = await repo.get_all()

        assert len(specs) == 2
        spec_ids = {spec.id for spec in specs}
        assert spec_ids == {"bar-grouped", "scatter-basic"}

        # Check implementations
        scatter_spec = next(s for s in specs if s.id == "scatter-basic")
        assert len(scatter_spec.impls) == 2

    async def test_get_by_id(self, test_db_with_data):
        """Should fetch spec by ID with implementations and library info."""
        repo = SpecRepository(test_db_with_data)
        spec = await repo.get_by_id("scatter-basic")

        assert spec is not None
        assert spec.id == "scatter-basic"
        assert spec.title == "Basic Scatter Plot"
        assert len(spec.impls) == 2
        assert spec.impls[0].library.name in ["Matplotlib", "Seaborn"]

    async def test_get_by_id_not_found(self, test_db_with_data):
        """Should return None for non-existent spec."""
        repo = SpecRepository(test_db_with_data)
        spec = await repo.get_by_id("nonexistent")

        assert spec is None

    async def test_get_by_id_with_code(self, test_db_with_data):
        """Should eager-load Impl.code so reading it after the call doesn't lazy-load."""
        repo = SpecRepository(test_db_with_data)
        spec = await repo.get_by_id_with_code("scatter-basic")

        assert spec is not None
        assert len(spec.impls) == 2
        # Touching code on every impl must not trigger a deferred SELECT.
        for impl in spec.impls:
            assert impl.code is not None
            assert isinstance(impl.code, str)

    async def test_the_loaders_by_id_load_the_deferred_sources(self, test_db_with_data):
        """`Spec.sources` is deferred; both loaders by id undefer it, so reading it never lazy-loads (MissingGreenlet).

        The MCP tool reads it through get_by_id_with_code, whose own tests mock the repository.
        """
        repo = SpecRepository(test_db_with_data)
        for loader in (repo.get_by_id, repo.get_by_id_with_code):
            spec = await loader("scatter-basic")
            assert spec is not None
            assert spec.sources["data"] == "computed"
            assert spec.sources["inspired_by"][0]["url"] == "https://example.org/project"
            without = await loader("bar-grouped")
            assert without is not None
            assert without.sources is None
            test_db_with_data.expire_all()

    async def test_get_by_id_with_code_not_found(self, test_db_with_data):
        """Should return None for non-existent spec."""
        repo = SpecRepository(test_db_with_data)
        spec = await repo.get_by_id_with_code("nonexistent")

        assert spec is None

    @pytest.mark.parametrize("library", [None, "matplotlib", "d3"])
    async def test_get_for_chat_loads_what_the_snapshot_reads(self, test_db_with_data, library):
        """The chat's route tests mock the repository, so this is where a field that is not loaded would show."""
        repo = SpecRepository(test_db_with_data)
        whole = await repo.get_by_id_with_code("scatter-basic")
        expected = {
            impl.library_id: (impl.code, impl.library_version)
            for impl in whole.impls
            if library in (None, impl.library_id)
        }
        test_db_with_data.expunge_all()

        spec = await repo.get_for_chat("scatter-basic", library)

        assert spec is not None and spec.id == "scatter-basic"
        assert all((spec.title, spec.description, spec.data, spec.notes))
        assert {impl.library_id: (impl.code, impl.library_version) for impl in spec.impls} == expected
        assert len(expected) == {None: 2, "matplotlib": 1, "d3": 0}[library]

    async def test_get_for_chat_reads_no_other_column(self, test_db_with_data):
        """Every plot page view runs this query; reviews and generation records are many times the code's size."""
        test_db_with_data.expunge_all()
        spec = await SpecRepository(test_db_with_data).get_for_chat("scatter-basic")

        assert {"title", "description", "data", "notes"} <= spec.__dict__.keys()
        assert "tags" not in spec.__dict__ and "impl_tags" not in spec.impls[0].__dict__

    async def test_get_for_chat_not_found(self, test_db_with_data):
        assert await SpecRepository(test_db_with_data).get_for_chat("nonexistent", "matplotlib") is None

    async def test_count_with_impls(self, test_db_with_data):
        """Aggregate count of specs that have at least one impl — used by /stats."""
        repo = SpecRepository(test_db_with_data)
        count = await repo.count_with_impls()
        # Both fixture specs (scatter-basic, bar-grouped) have impls.
        assert count == 2

    async def test_count_with_impls_empty(self, test_session):
        """Empty database returns 0, not None — caller adds to other counts."""
        repo = SpecRepository(test_session)
        assert await repo.count_with_impls() == 0

    async def test_search_by_tag_filters(self, test_db_with_data):
        """AND across categories, OR within one, each value scoped to its category."""
        repo = SpecRepository(test_db_with_data)

        both = await repo.search_by_tag_filters({"plot_type": ["scatter"], "domain": ["statistics"]})
        assert [s.id for s in both] == ["scatter-basic"]

        # Both fixtures share domain=statistics; plot_type narrows, it does not widen
        either = await repo.search_by_tag_filters({"plot_type": ["scatter", "bar"], "domain": ["statistics"]})
        assert sorted(s.id for s in either) == ["bar-grouped", "scatter-basic"]

        # "statistics" is a domain, not a plot type
        assert await repo.search_by_tag_filters({"plot_type": ["statistics"]}) == []

    async def test_create(self, test_session):
        """Should create new spec."""
        repo = SpecRepository(test_session)

        spec_data = {
            "id": "line-timeseries",
            "title": "Time Series Line Plot",
            "description": "A line plot for time series data",
            "applications": ["trends", "time analysis"],
            "data": ["temporal", "numeric"],
            "notes": ["Good for trends"],
            "tags": {"plot_type": ["line"], "domain": ["statistics"]},
            "issue": 44,
            "suggested": "user123",
        }

        spec = await repo.create(spec_data)
        assert spec.id == "line-timeseries"
        assert spec.title == "Time Series Line Plot"
        assert spec.issue == 44

    async def test_update(self, test_db_with_data):
        """Should update existing spec."""
        repo = SpecRepository(test_db_with_data)

        updated = await repo.update("scatter-basic", {"title": "Updated Scatter Plot", "issue": 100})

        assert updated is not None
        assert updated.title == "Updated Scatter Plot"
        assert updated.issue == 100
        assert updated.id == "scatter-basic"  # ID unchanged

    async def test_update_not_found(self, test_db_with_data):
        """Should return None when updating non-existent spec."""
        repo = SpecRepository(test_db_with_data)
        result = await repo.update("nonexistent", {"title": "Test"})

        assert result is None

    async def test_delete(self, test_db_with_data):
        """Should delete spec and cascade delete implementations."""
        repo = SpecRepository(test_db_with_data)

        # Delete spec
        result = await repo.delete("scatter-basic")
        assert result is True

        # Verify deletion
        spec = await repo.get_by_id("scatter-basic")
        assert spec is None

    async def test_delete_not_found(self, test_db_with_data):
        """Should return False when deleting non-existent spec."""
        repo = SpecRepository(test_db_with_data)
        result = await repo.delete("nonexistent")

        assert result is False

    async def test_upsert_create(self, test_session):
        """Should create new spec via upsert."""
        repo = SpecRepository(test_session)

        spec_data = {
            "id": "heatmap-correlation",
            "title": "Correlation Heatmap",
            "description": "A heatmap showing correlations",
            "applications": ["correlation analysis"],
            "data": ["numeric"],
            "notes": ["Use correlation matrix"],
            "tags": {"plot_type": ["heatmap"]},
        }

        spec = await repo.upsert(spec_data)
        assert spec.id == "heatmap-correlation"
        assert spec.title == "Correlation Heatmap"

    async def test_upsert_update(self, test_db_with_data):
        """Should update existing spec via upsert."""
        repo = SpecRepository(test_db_with_data)

        spec_data = {"id": "scatter-basic", "title": "Updated via Upsert", "description": "New description"}

        spec = await repo.upsert(spec_data)
        assert spec.id == "scatter-basic"
        assert spec.title == "Updated via Upsert"


class TestLibraryRepository:
    """Integration tests for LibraryRepository."""

    async def test_get_all(self, test_db_with_data):
        """Should fetch all libraries."""
        repo = LibraryRepository(test_db_with_data)
        libraries = await repo.get_all()

        assert len(libraries) == 2
        assert libraries[0].id == "matplotlib"
        assert libraries[1].id == "seaborn"

    async def test_count_with_languages(self, test_db_with_data):
        """Return (library_count, distinct_language_count) — used by /stats."""
        repo = LibraryRepository(test_db_with_data)
        library_count, language_count = await repo.count_with_languages()
        # Both fixture libraries default to language_id="python", so 2 libs / 1 lang.
        assert library_count == 2
        assert language_count == 1

    async def test_count_with_languages_empty(self, test_session):
        """Empty database returns (0, 0)."""
        repo = LibraryRepository(test_session)
        assert await repo.count_with_languages() == (0, 0)

    async def test_get_by_id(self, test_db_with_data):
        """Should fetch library by ID."""
        repo = LibraryRepository(test_db_with_data)
        library = await repo.get_by_id("matplotlib")

        assert library is not None
        assert library.id == "matplotlib"
        assert library.name == "Matplotlib"
        assert library.version == "3.10.0"

    async def test_get_by_id_not_found(self, test_db_with_data):
        """Should return None for non-existent library."""
        repo = LibraryRepository(test_db_with_data)
        library = await repo.get_by_id("nonexistent")

        assert library is None

    async def test_create(self, test_session):
        """Should create new library."""
        repo = LibraryRepository(test_session)

        library_data = {
            "id": "plotly",
            "name": "Plotly",
            "version": "5.18.0",
            "documentation_url": "https://plotly.com",
            "description": "Interactive plotting library",
        }

        library = await repo.create(library_data)
        assert library.id == "plotly"
        assert library.name == "Plotly"

    async def test_update(self, test_db_with_data):
        """Should update existing library."""
        repo = LibraryRepository(test_db_with_data)

        updated = await repo.update("matplotlib", {"version": "3.11.0"})

        assert updated is not None
        assert updated.version == "3.11.0"
        assert updated.id == "matplotlib"

    async def test_delete(self, test_db_with_data):
        """Should delete library."""
        repo = LibraryRepository(test_db_with_data)

        result = await repo.delete("seaborn")
        assert result is True

        # Verify deletion
        library = await repo.get_by_id("seaborn")
        assert library is None

    async def test_upsert_create(self, test_session):
        """Should create new library via upsert."""
        repo = LibraryRepository(test_session)

        library_data = {"id": "bokeh", "name": "Bokeh", "version": "3.4.0", "documentation_url": "https://bokeh.org"}

        library = await repo.upsert(library_data)
        assert library.id == "bokeh"
        assert library.name == "Bokeh"

    async def test_upsert_update(self, test_db_with_data):
        """Should update existing library via upsert."""
        repo = LibraryRepository(test_db_with_data)

        library_data = {"id": "matplotlib", "version": "3.12.0"}

        library = await repo.upsert(library_data)
        assert library.id == "matplotlib"
        assert library.version == "3.12.0"


class TestImplRepository:
    """Integration tests for ImplRepository."""

    async def test_count_all(self, test_db_with_data):
        """Aggregate count of all impls — used by /stats."""
        repo = ImplRepository(test_db_with_data)
        # Fixture creates 3 impls (scatter+matplotlib, scatter+seaborn, bar+matplotlib).
        assert await repo.count_all() == 3

    async def test_count_all_empty(self, test_session):
        """Empty database returns 0."""
        repo = ImplRepository(test_session)
        assert await repo.count_all() == 0

    async def test_get_by_spec_and_library(self, test_db_with_data):
        """Should fetch specific implementation."""
        repo = ImplRepository(test_db_with_data)
        impl = await repo.get_by_spec_and_library("scatter-basic", "matplotlib", "python")

        assert impl is not None
        assert impl.spec_id == "scatter-basic"
        assert impl.library_id == "matplotlib"
        assert impl.quality_score == 92.5

    async def test_get_by_spec_and_library_not_found(self, test_db_with_data):
        """Should return None for non-existent implementation."""
        repo = ImplRepository(test_db_with_data)
        impl = await repo.get_by_spec_and_library("scatter-basic", "plotly", "python")

        assert impl is None

    async def test_create(self, test_db_with_data):
        """Should create new implementation."""
        repo = ImplRepository(test_db_with_data)

        impl_data = {
            "spec_id": "bar-grouped",
            "library_id": "seaborn",
            "code": "import seaborn as sns\n# bar chart code",
            "preview_url": "https://example.com/bar-seaborn.png",
            "quality_score": 90.0,
            "generated_by": "claude",
            "python_version": "3.13",
            "library_version": "0.13.0",
        }

        impl = await repo.create(impl_data)
        assert impl.spec_id == "bar-grouped"
        assert impl.library_id == "seaborn"
        assert impl.quality_score == 90.0

    async def test_update(self, test_db_with_data):
        """Should update existing implementation."""
        repo = ImplRepository(test_db_with_data)

        # Get an impl ID first
        impl = await repo.get_by_spec_and_library("scatter-basic", "matplotlib", "python")
        assert impl is not None

        updated = await repo.update(str(impl.id), {"quality_score": 99.0})

        assert updated is not None
        assert updated.quality_score == 99.0

    async def test_delete(self, test_db_with_data):
        """Should delete implementation."""
        repo = ImplRepository(test_db_with_data)

        # Get an impl ID first
        impl = await repo.get_by_spec_and_library("scatter-basic", "matplotlib", "python")
        assert impl is not None

        result = await repo.delete(str(impl.id))
        assert result is True

    async def test_upsert_create(self, test_db_with_data):
        """Should create new implementation via upsert."""
        repo = ImplRepository(test_db_with_data)

        impl = await repo.upsert("scatter-basic", "seaborn", {"code": "updated code", "quality_score": 96.0}, "python")
        assert impl.spec_id == "scatter-basic"
        assert impl.library_id == "seaborn"
        assert impl.quality_score == 96.0

    async def test_upsert_update(self, test_db_with_data):
        """Should update existing implementation via upsert."""
        repo = ImplRepository(test_db_with_data)

        impl = await repo.upsert("scatter-basic", "matplotlib", {"quality_score": 98.0}, "python")
        assert impl.spec_id == "scatter-basic"
        assert impl.library_id == "matplotlib"
        assert impl.quality_score == 98.0


class TestFeedbackRepository:
    """Integration tests for FeedbackRepository (issue #5662)."""

    async def test_create(self, test_session):
        """Should persist an entry and find it by its id."""
        repo = FeedbackRepository(test_session)

        entry = await repo.create({"message": "Hello", "reaction": "thumbs_up", "ip_hash": "deadbeef"})
        assert entry.id is not None
        assert entry.message == "Hello"
        assert entry.reaction == "thumbs_up"

        stored = await repo.get_by_id(str(entry.id))
        assert stored is not None
        assert stored.message == "Hello"

    async def test_count_recent_by_ip(self, test_session):
        """Should count entries within the time window per ip_hash."""
        from datetime import datetime, timedelta, timezone

        repo = FeedbackRepository(test_session)

        await repo.create({"message": "one", "ip_hash": "aaa"})
        await repo.create({"message": "two", "ip_hash": "aaa"})
        await repo.create({"message": "three", "ip_hash": "bbb"})

        since = datetime.now(timezone.utc) - timedelta(minutes=1)
        assert await repo.count_recent_by_ip("aaa", since) == 2
        assert await repo.count_recent_by_ip("bbb", since) == 1
        assert await repo.count_recent_by_ip("ccc", since) == 0

    async def test_count_recent_by_ip_messages_only(self, test_session):
        """Reaction-only rows are skipped when counting message-bearing entries."""
        from datetime import datetime, timedelta, timezone

        repo = FeedbackRepository(test_session)

        await repo.create({"message": "one", "ip_hash": "aaa"})
        await repo.create({"reaction": "thumbs_up", "ip_hash": "aaa"})
        await repo.create({"reaction": "thumbs_down", "ip_hash": "aaa"})

        # tz-naive UTC, as the repository contract asks (created_at is TIMESTAMP WITHOUT TIME ZONE).
        since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1)
        assert await repo.count_recent_by_ip("aaa", since) == 3
        assert await repo.count_recent_by_ip("aaa", since, messages_only=True) == 1

    async def test_clear_ip_hashes_clears_only_the_salted_ones_past_the_window(self, test_session):
        """The router's salted hashes outlive no window; a hash of any other scheme is not this statement's to clear.

        Production holds no unsalted hashes since the one-off clean-up of 2026-11-02; the legacy row here
        pins that the statement stays scoped to its own prefix."""
        from datetime import datetime, timedelta, timezone

        repo = FeedbackRepository(test_session)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        old_salted = await repo.create(
            {"message": "a", "ip_hash": "hmac:aaa", "created_at": now - timedelta(minutes=11)}
        )
        new_salted = await repo.create({"message": "b", "ip_hash": "hmac:bbb", "created_at": now})
        legacy = await repo.create({"message": "c", "ip_hash": "f" * 64, "created_at": now - timedelta(days=30)})
        lookalike = await repo.create({"message": "d", "ip_hash": "hmacXccc", "created_at": now - timedelta(days=1)})

        cleared = await repo.clear_ip_hashes("hmac:", now - timedelta(minutes=10))

        assert cleared == 1
        for row in (old_salted, new_salted, legacy, lookalike):
            await test_session.refresh(row)
        assert old_salted.ip_hash is None
        assert (new_salted.ip_hash, legacy.ip_hash, lookalike.ip_hash) == ("hmac:bbb", "f" * 64, "hmacXccc")

    async def test_has_plot_vote(self, test_session):
        """A session's earlier 👍/👎 on the same implementation is found; others are not."""
        repo = FeedbackRepository(test_session)
        vote = {"spec_id": "scatter-basic", "library_id": "matplotlib", "language": "python", "session_id": "s1"}
        await repo.create({**vote, "reaction": "thumbs_up"})
        await repo.create({**vote, "reaction": "bug", "library_id": "plotly"})

        assert await repo.has_plot_vote("s1", "scatter-basic", "matplotlib", "python") is True
        assert await repo.has_plot_vote("s1", "scatter-basic", "matplotlib", None) is True
        assert await repo.has_plot_vote("s1", "scatter-basic", "matplotlib", "r") is False
        assert await repo.has_plot_vote("s1", "scatter-basic", "plotly", "python") is False
        assert await repo.has_plot_vote("s2", "scatter-basic", "matplotlib", "python") is False

    async def test_reaction_counts_per_implementation(self, test_session):
        """Counts 👍/👎 per (spec, library), newest row per session wins."""
        from datetime import datetime, timedelta

        repo = FeedbackRepository(test_session)
        base = datetime(2026, 9, 10, 12, 0, 0)
        vote = {"spec_id": "scatter-basic", "library_id": "matplotlib", "language": "python"}

        # Session s1 changes its mind: 👍 then 👎 — only the 👎 counts.
        await repo.create({**vote, "reaction": "thumbs_up", "session_id": "s1", "created_at": base})
        await repo.create(
            {**vote, "reaction": "thumbs_down", "session_id": "s1", "created_at": base + timedelta(seconds=5)}
        )
        # Session s2 and a session-less row both like it.
        await repo.create({**vote, "reaction": "thumbs_up", "session_id": "s2", "created_at": base})
        await repo.create({**vote, "reaction": "thumbs_up", "created_at": base})
        # Other implementation, other spec, page-level widget row: all ignored.
        await repo.create({**vote, "library_id": "plotly", "reaction": "thumbs_up", "session_id": "s3"})
        await repo.create({**vote, "spec_id": "bar-basic", "reaction": "thumbs_up", "session_id": "s3"})
        await repo.create({"spec_id": "scatter-basic", "reaction": "thumbs_up", "session_id": "s3"})
        await repo.create({**vote, "reaction": "bug", "session_id": "s4"})

        counts = await repo.reaction_counts("scatter-basic", "matplotlib")
        assert counts == {"thumbs_up": 2, "thumbs_down": 1}

        assert await repo.reaction_counts("scatter-basic", "matplotlib", language="python") == counts
        assert await repo.reaction_counts("scatter-basic", "matplotlib", language="r") == {
            "thumbs_up": 0,
            "thumbs_down": 0,
        }
        assert await repo.reaction_counts("scatter-basic", "plotly") == {"thumbs_up": 1, "thumbs_down": 0}

    async def test_version_start_is_the_implementations_updated(self, test_db_with_data):
        """The current version began at `impls.updated`; no `updated`, or no row, means one version."""
        updated = datetime(2026, 11, 8, 4, 54, 13)
        await ImplRepository(test_db_with_data).upsert("scatter-basic", "matplotlib", {"updated": updated}, "python")
        repo = FeedbackRepository(test_db_with_data)

        assert await repo.version_start("scatter-basic", "matplotlib") == updated
        assert await repo.version_start("scatter-basic", "matplotlib", "python") == updated
        assert await repo.version_start("scatter-basic", "matplotlib", "r") is None
        assert await repo.version_start("scatter-basic", "seaborn") is None  # never regenerated
        assert await repo.version_start("scatter-basic", "plotly") is None  # not in the table

    async def test_has_plot_vote_is_per_version(self, test_session):
        """A session that rated an earlier version may rate the current one once; old rows without a version
        boundary still block a repeat when no `since` is given."""
        from datetime import timedelta, timezone

        repo = FeedbackRepository(test_session)
        start = datetime(2026, 11, 8, 12, 0, 0)
        vote = {"spec_id": "scatter-basic", "library_id": "matplotlib", "language": "python", "session_id": "s1"}
        await repo.create({**vote, "reaction": "thumbs_down", "created_at": start - timedelta(days=3)})

        assert await repo.has_plot_vote("s1", "scatter-basic", "matplotlib", "python", since=start) is False
        assert await repo.has_plot_vote("s1", "scatter-basic", "matplotlib", "python") is True

        await repo.create({**vote, "reaction": "thumbs_up", "created_at": start})  # in the second it began
        assert await repo.has_plot_vote("s1", "scatter-basic", "matplotlib", "python", since=start) is True
        # an aware `since` is the same moment
        aware = start.replace(tzinfo=timezone.utc)
        assert await repo.has_plot_vote("s1", "scatter-basic", "matplotlib", "python", since=aware) is True
        assert await repo.has_plot_vote("s2", "scatter-basic", "matplotlib", "python", since=start) is False

    async def test_a_vote_without_a_language_is_on_the_same_image(self, test_session):
        """A row that names no language still blocks a repeat and still counts when the caller names one."""
        repo = FeedbackRepository(test_session)
        start = datetime(2026, 11, 8, 12, 0, 0)
        vote = {"spec_id": "scatter-basic", "library_id": "matplotlib", "language": None, "session_id": "s1"}
        await repo.create({**vote, "reaction": "thumbs_down", "created_at": start})

        assert await repo.has_plot_vote("s1", "scatter-basic", "matplotlib", "python", since=start) is True
        assert await repo.reaction_counts("scatter-basic", "matplotlib", "python", since=start) == {
            "thumbs_up": 0,
            "thumbs_down": 1,
        }

    async def test_reaction_counts_split_at_the_version_start(self, test_session):
        """Votes before the last update are on an earlier version and count only there; within each side the
        newest row per session counts, so old repeated rows from before the guard count once."""
        from datetime import timedelta

        repo = FeedbackRepository(test_session)
        start = datetime(2026, 11, 8, 12, 0, 0)
        vote = {"spec_id": "scatter-basic", "library_id": "matplotlib", "language": "python"}

        def at(hours: float) -> datetime:
            return start + timedelta(hours=hours)

        # s1: an old row repeated before the guard (👍 then 👎), then a 👍 on the new version
        await repo.create({**vote, "reaction": "thumbs_up", "session_id": "s1", "created_at": at(-48)})
        await repo.create({**vote, "reaction": "thumbs_down", "session_id": "s1", "created_at": at(-47)})
        await repo.create({**vote, "reaction": "thumbs_up", "session_id": "s1", "created_at": at(1)})
        # s2 rated only the old version, s3 only the new one
        await repo.create({**vote, "reaction": "thumbs_down", "session_id": "s2", "created_at": at(-2)})
        await repo.create({**vote, "reaction": "thumbs_down", "session_id": "s3", "created_at": at(2)})
        # a session-less row on each side
        await repo.create({**vote, "reaction": "thumbs_up", "created_at": at(-1)})
        await repo.create({**vote, "reaction": "thumbs_up", "created_at": at(3)})

        current = await repo.reaction_counts("scatter-basic", "matplotlib", since=start)
        earlier = await repo.reaction_counts("scatter-basic", "matplotlib", before=start)
        assert current == {"thumbs_up": 2, "thumbs_down": 1}
        assert earlier == {"thumbs_up": 1, "thumbs_down": 2}
        # every vote ever cast, as before: the newest row per session across all versions
        assert await repo.reaction_counts("scatter-basic", "matplotlib") == {"thumbs_up": 3, "thumbs_down": 2}

    async def test_vote_counts_rank_the_implementations(self, test_db_with_data):
        """One entry per implementation with the current version's 👍/👎 and the earlier ones beside them, counted
        as `reaction_counts` counts them; sortable by thumbs down, thumbs up and total. Page reactions and other
        reactions stay out."""
        from datetime import timedelta

        start = datetime(2026, 11, 8, 12, 0, 0)
        await ImplRepository(test_db_with_data).upsert("scatter-basic", "matplotlib", {"updated": start}, "python")
        repo = FeedbackRepository(test_db_with_data)

        async def vote(spec, library, reaction, hours, session=None, language="python"):
            await repo.create(
                {
                    "spec_id": spec,
                    "library_id": library,
                    "language": language,
                    "reaction": reaction,
                    "session_id": session,
                    "created_at": start + timedelta(hours=hours),
                }
            )

        # Regenerated at `start`: s1 rated the old image twice and the new one once, s3 repeats a vote from
        # before the guard on the new one.
        await vote("scatter-basic", "matplotlib", "thumbs_down", -30, "s1")
        await vote("scatter-basic", "matplotlib", "thumbs_up", -20, "s1")
        await vote("scatter-basic", "matplotlib", "thumbs_down", 1, "s1")
        await vote("scatter-basic", "matplotlib", "thumbs_down", -10, "s2")
        await vote("scatter-basic", "matplotlib", "thumbs_down", 2, "s3")
        await vote("scatter-basic", "matplotlib", "thumbs_down", 3, "s3")
        await vote("scatter-basic", "matplotlib", "thumbs_up", 1)
        # Never regenerated: every vote is on its one version.
        await vote("scatter-basic", "seaborn", "thumbs_up", -30, "s1")
        await vote("scatter-basic", "seaborn", "thumbs_up", 2, "s4")
        await vote("scatter-basic", "seaborn", "thumbs_down", 2, "s5", language=None)
        await vote("bar-grouped", "matplotlib", "thumbs_down", 5, "s6", language=None)
        # Not plot votes: a page reaction of the floating widget, and an idea on a plot.
        await repo.create({"spec_id": "scatter-basic", "path": "/scatter-basic", "reaction": "thumbs_down"})
        await vote("scatter-basic", "matplotlib", "idea", 4, "s7")

        def table(entries):
            return [
                (e["path"], e["thumbs_up"], e["thumbs_down"], e["earlier_thumbs_up"], e["earlier_thumbs_down"])
                for e in entries
            ]

        regenerated = ("/scatter-basic/python/matplotlib", 1, 2, 1, 1)
        seaborn = ("/scatter-basic/python/seaborn", 2, 1, 0, 0)
        bar = ("/bar-grouped/python/matplotlib", 0, 1, 0, 0)  # no language stored: the library's
        # a tie on thumbs down goes to the newer vote; on total, to the one with more earlier votes
        assert table(await repo.vote_counts_by_implementation("thumbs_down")) == [regenerated, bar, seaborn]
        assert table(await repo.vote_counts_by_implementation("thumbs_up")) == [seaborn, regenerated, bar]
        assert table(await repo.vote_counts_by_implementation("total")) == [regenerated, seaborn, bar]
        assert table(await repo.vote_counts_by_implementation("thumbs_down", limit=1)) == [regenerated]

        entry = (await repo.vote_counts_by_implementation())[0]
        assert (entry["spec_id"], entry["language"], entry["library_id"]) == ("scatter-basic", "python", "matplotlib")
        assert entry["last_vote"] == (start + timedelta(hours=3)).isoformat() + "+00:00"
        assert set(entry) == {
            "spec_id",
            "language",
            "library_id",
            "path",
            "thumbs_up",
            "thumbs_down",
            "earlier_thumbs_up",
            "earlier_thumbs_down",
            "last_vote",
        }
        # the same rule as the per-image count
        current = await repo.reaction_counts("scatter-basic", "matplotlib", since=start)
        earlier = await repo.reaction_counts("scatter-basic", "matplotlib", before=start)
        assert (current["thumbs_up"], current["thumbs_down"], earlier["thumbs_up"], earlier["thumbs_down"]) == (
            regenerated[1:]
        )
        with pytest.raises(ValueError):
            await repo.vote_counts_by_implementation("thumbs_sideways")


def _case_row(case_id: str, **overrides) -> dict:
    """An `agent_feedback` row as `core.agent_cases.row_from_manifest` returns it."""
    stamp = datetime.strptime(case_id[:16], "%Y%m%dT%H%M%SZ")
    row = {
        "id": case_id,
        "manifest_schema": 1,
        "created_at": stamp,
        "case_uri": f"gs://anyplot-agent-cases/cases/{case_id}/",
        "user_hash": "adm_0123456789abcdef",
        "session_hash": "aaaaaaaaaaaaaaaa",
        "spec_id": "scatter-basic",
        "library_id": "matplotlib",
        "locale": "en",
        "reaction": "thumbs_down",
        "message": None,
        "include_data": True,
        "status": "new",
        "result_version": 3,
        "replaces": None,
        "model": "claude-haiku-5-5",
        "model_version": None,
        "judge_model": None,
        "prompt_hash": None,
        "pipeline_status": "ok",
        "attempts": 1,
        "tokens": None,
        "cost_estimate": None,
        "files": ["plot.py", "data.csv", "manifest.json"],
    }
    return {**row, **overrides}


A = "20261012T100000Z-0000000a"
B = "20261012T110000Z-0000000b"
C = "20261012T120000Z-0000000c"


class TestAgentFeedbackRepository:
    """Integration tests for AgentFeedbackRepository (the agent chat's feedback cases)."""

    async def test_create_case_applies_the_orm_defaults(self, test_session):
        entity = await AgentFeedbackRepository(test_session).create_case(_case_row(A))
        assert (entity.status, entity.tags, entity.superseded_by, entity.promoted_at) == ("new", [], None, None)
        assert entity.created_at == datetime(2026, 10, 12, 10, 0, 0)
        assert entity.updated_at is not None

    async def test_replaces_supersedes_the_row_of_the_same_session_and_version(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(A, status="in_progress", tags=["legend"]))
        await repo.create_case(_case_row(B, replaces=A))

        earlier = await repo.get_by_id(A)
        assert earlier.superseded_by == B
        # The earlier row keeps its triage state; the new one starts fresh.
        assert (earlier.status, earlier.tags) == ("in_progress", ["legend"])
        later = await repo.get_by_id(B)
        assert (later.status, later.tags, later.replaces, later.superseded_by) == ("new", [], A, None)

    @pytest.mark.parametrize("other", [{"result_version": 2}, {"session_hash": "bbbbbbbbbbbbbbbb"}])
    async def test_replaces_leaves_a_row_of_another_session_or_version(self, test_session, other):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(A, **other))
        await repo.create_case(_case_row(B, replaces=A))
        assert (await repo.get_by_id(A)).superseded_by is None
        assert (await repo.get_by_id(B)).replaces == A

    async def test_replaces_leaves_an_already_superseded_row(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(A))
        await repo.create_case(_case_row(C, replaces=A))
        await repo.create_case(_case_row(B, replaces=A))
        assert (await repo.get_by_id(A)).superseded_by == C
        assert (await repo.get_by_id(B)).superseded_by is None

    async def test_replaces_of_an_unknown_case_is_stored_and_supersedes_nothing(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        entity = await repo.create_case(_case_row(B, replaces=A))
        assert (entity.replaces, entity.superseded_by) == (A, None)
        assert await repo.get_by_id(A) is None

    async def test_an_orphan_inserted_after_its_successor_arrives_superseded(self, test_session):
        """The backfill indexes A after the route inserted B naming A: one commit sets A's forward link."""
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(B, replaces=A))
        entity = await repo.create_case(_case_row(A))
        assert entity.superseded_by == B

    async def test_a_chain_backfilled_in_id_order_links_every_step(self, test_session):
        """A, C in the table; the orphan B (replaces A, replaced by C) is backfilled: A -> B -> C."""
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(A))
        await repo.create_case(_case_row(C, replaces=B))
        await repo.create_case(_case_row(B, replaces=A))
        assert (await repo.get_by_id(A)).superseded_by == B
        assert (await repo.get_by_id(B)).superseded_by == C
        assert (await repo.get_by_id(C)).superseded_by is None

    async def test_successor_of(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(B, replaces=A))
        await repo.create_case(_case_row(C, replaces=A))
        assert await repo.successor_of(A, "aaaaaaaaaaaaaaaa", 3) == B
        assert await repo.successor_of(A, "aaaaaaaaaaaaaaaa", 2) is None
        assert await repo.successor_of(A, "bbbbbbbbbbbbbbbb", 3) is None
        assert await repo.successor_of(B, "aaaaaaaaaaaaaaaa", 3) is None

    async def test_list_cases_newest_first_without_superseded_rows(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(A))
        await repo.create_case(_case_row(B, replaces=A))
        await repo.create_case(_case_row(C, session_hash="bbbbbbbbbbbbbbbb"))

        assert [row.id for row in await repo.list_cases()] == [C, B]
        assert [row.id for row in await repo.list_cases(include_superseded=True)] == [C, B, A]

    async def test_list_cases_filters(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(A, reaction="bug", status="done", spec_id="bar-basic", model_version="m1"))
        await repo.create_case(_case_row(B, reaction="thumbs_up", status="in_progress", library_id="seaborn"))
        await repo.create_case(_case_row(C, status="wont_solve"))

        async def ids(**filters):
            return [row.id for row in await repo.list_cases(**filters)]

        assert await ids(reaction="bug") == [A]
        assert await ids(status="done") == [A]
        assert await ids(status=("new", "in_progress")) == [B]
        assert await ids(spec_id="bar-basic") == [A]
        assert await ids(library_id="seaborn") == [B]
        assert await ids(model_version="m1") == [A]
        assert await ids(spec_id="scatter-basic", library_id="matplotlib") == [C]

    async def test_list_cases_tag_filter(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(A))
        await repo.create_case(_case_row(B))
        await repo.create_case(_case_row(C))
        await repo.update(A, {"tags": ["legend", "overlap"]})
        await repo.update(B, {"tags": ["legend-overlap"]})

        assert [row.id for row in await repo.list_cases(tag="legend")] == [A]
        assert [row.id for row in await repo.list_cases(tag="legend-overlap")] == [B]
        assert [row.id for row in await repo.list_cases(tag="overlap")] == [A]
        assert await repo.list_cases(tag="leg") == []

    async def test_list_cases_cursor_and_limit(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        for case_id in (A, B, C):
            await repo.create_case(_case_row(case_id))

        assert [row.id for row in await repo.list_cases(limit=2)] == [C, B]
        assert [row.id for row in await repo.list_cases(before=B, limit=2)] == [A]
        assert await repo.list_cases(before=A) == []

    async def test_siblings(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(A))
        await repo.create_case(_case_row(B))
        await repo.create_case(_case_row(C, result_version=4))
        assert await repo.siblings("aaaaaaaaaaaaaaaa", 3, exclude_id=B) == [A]
        assert await repo.siblings("aaaaaaaaaaaaaaaa", 3, exclude_id=A) == [B]
        assert await repo.siblings("aaaaaaaaaaaaaaaa", 4, exclude_id=C) == []

    async def test_update_changes_only_the_triage_state(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(A))
        promoted_at = datetime(2026, 10, 12, 15, 0, 0)

        updated = await repo.update(
            A,
            {
                "status": "done",
                "tags": ["legend"],
                "expected": "rejected",
                "promoted_at": promoted_at,
                "replaces": B,
                "superseded_by": C,
                "reaction": "bug",
            },
        )

        assert (updated.status, updated.tags, updated.expected, updated.promoted_at) == (
            "done",
            ["legend"],
            "rejected",
            promoted_at,
        )
        assert (updated.replaces, updated.superseded_by, updated.reaction) == (None, None, "thumbs_down")

    async def test_list_all_oldest_first(self, test_session):
        repo = AgentFeedbackRepository(test_session)
        await repo.create_case(_case_row(C))
        await repo.create_case(_case_row(A))
        assert [row.id for row in await repo.list_all()] == [A, C]


class TestLinkShareRepository:
    """The share counters against a real engine: the upsert counts, and the two reads agree on a window."""

    DAY = date(2026, 11, 11)

    async def _rows(self, session) -> list[tuple]:
        result = await session.execute(
            select(
                LinkShare.day,
                LinkShare.platform,
                LinkShare.verified,
                LinkShare.page,
                LinkShare.spec_id,
                LinkShare.language,
                LinkShare.library_id,
                LinkShare.fetches,
            ).order_by(LinkShare.platform, LinkShare.verified, LinkShare.spec_id, LinkShare.library_id)
        )
        return [tuple(row) for row in result.all()]

    async def test_the_same_page_on_the_same_day_is_one_row_that_counts(self, test_session):
        repo = LinkShareRepository(test_session)
        key = {
            "day": self.DAY,
            "platform": "slack",
            "verified": True,
            "page": "spec_detail",
            "spec_id": "scatter-basic",
        }
        for _ in range(3):
            await repo.count(**key, language="python", library_id="matplotlib")
        await test_session.commit()

        assert await self._rows(test_session) == [
            (self.DAY, "slack", True, "spec_detail", "scatter-basic", "python", "matplotlib", 3)
        ]

    async def test_a_verified_and_an_unverified_fetch_are_counted_apart(self, test_session):
        """The verdict is the one thing left that tells a platform's own fetch from a client signing as it."""
        repo = LinkShareRepository(test_session)
        key = {"day": self.DAY, "platform": "slack", "page": "home"}
        await repo.count(**key, verified=True)
        await repo.count(**key, verified=False)
        await repo.count(**key, verified=False)
        await test_session.commit()

        assert await self._rows(test_session) == [
            (self.DAY, "slack", False, "home", "", "", "", 2),
            (self.DAY, "slack", True, "home", "", "", "", 1),
        ]

    async def test_a_page_without_a_plot_counts_too(self, test_session):
        """The home page has no spec, language or library: empty strings, so the key still conflicts.

        With NULLs every fetch would be a row of its own, and the count would stay at one.
        """
        repo = LinkShareRepository(test_session)
        key = {"day": self.DAY, "platform": "whatsapp", "verified": False}
        await repo.count(**key, page="home")
        await repo.count(**key, page="home")
        await repo.count(**key, page="spec_overview", spec_id="scatter-basic")
        await test_session.commit()

        assert await self._rows(test_session) == [
            (self.DAY, "whatsapp", False, "home", "", "", "", 2),
            (self.DAY, "whatsapp", False, "spec_overview", "scatter-basic", "", "", 1),
        ]

    async def test_every_part_of_the_key_makes_a_row_of_its_own(self, test_session):
        repo = LinkShareRepository(test_session)
        base = {
            "day": self.DAY,
            "platform": "slack",
            "verified": True,
            "page": "spec_detail",
            "spec_id": "scatter-basic",
        }
        await repo.count(**base, language="python", library_id="matplotlib")
        await repo.count(**base, language="python", library_id="seaborn")
        await repo.count(**{**base, "platform": "teams"}, language="python", library_id="matplotlib")
        await repo.count(**{**base, "day": self.DAY - timedelta(days=1)}, language="python", library_id="matplotlib")
        await test_session.commit()

        assert len(await self._rows(test_session)) == 4

    async def test_a_page_outside_the_closed_set_is_refused_by_the_table(self, test_session):
        repo = LinkShareRepository(test_session)
        with pytest.raises(IntegrityError):
            await repo.count(day=self.DAY, platform="slack", verified=True, page="legal")
            await test_session.commit()
        await test_session.rollback()

    async def test_both_reads_cover_the_same_days(self, test_session):
        repo = LinkShareRepository(test_session)
        since, until = self.DAY - timedelta(days=2), self.DAY

        async def add(
            day: date, platform: str, spec_id: str = "", library_id: str = "", times: int = 1, verified: bool = True
        ) -> None:
            page = "spec_detail" if library_id else ("spec_overview" if spec_id else "home")
            for _ in range(times):
                await repo.count(
                    day=day,
                    platform=platform,
                    verified=verified,
                    page=page,
                    spec_id=spec_id,
                    language="python" if library_id else "",
                    library_id=library_id,
                )

        await add(self.DAY, "slack", "scatter-basic", "matplotlib", times=2)
        await add(self.DAY, "slack", "scatter-basic", "matplotlib", verified=False)
        await add(self.DAY, "other", "scatter-basic", "matplotlib", times=5, verified=False)
        await add(since, "whatsapp", "heatmap-basic", times=4, verified=False)
        await add(since, "whatsapp", verified=False)
        await add(since - timedelta(days=1), "slack", "bar-basic", times=9)  # the day before the window
        await add(until + timedelta(days=1), "slack", "bar-basic", times=9)  # the day after it
        await test_session.commit()

        assert await repo.by_day_and_platform(since, until) == [
            (since, "whatsapp", False, 5),
            (self.DAY, "other", False, 5),
            (self.DAY, "slack", False, 1),
            (self.DAY, "slack", True, 2),
        ]
        # Named platforms only, plot pages only, most shared first, whatever the verdict; the hub is an entry
        # of its own.
        assert await repo.top_plots(since, until, without_platform="other", limit=5) == [
            ("heatmap-basic", "", "", 4),
            ("scatter-basic", "python", "matplotlib", 3),
        ]
        assert await repo.top_plots(since, until, without_platform="other", limit=1) == [("heatmap-basic", "", "", 4)]

    async def test_specs_sum_hub_and_implementations_and_libraries_sum_across_specs(self, test_session):
        repo = LinkShareRepository(test_session)
        since, until = self.DAY - timedelta(days=2), self.DAY

        async def add(day: date, platform: str, spec_id: str = "", library_id: str = "", times: int = 1) -> None:
            page = "spec_detail" if library_id else ("spec_overview" if spec_id else "home")
            for _ in range(times):
                await repo.count(
                    day=day,
                    platform=platform,
                    verified=True,
                    page=page,
                    spec_id=spec_id,
                    language="python" if library_id else "",
                    library_id=library_id,
                )

        await add(self.DAY, "slack", "scatter-basic", "matplotlib", times=2)
        await add(self.DAY, "teams", "scatter-basic", "plotly")
        await add(since, "whatsapp", "scatter-basic", times=3)  # the hub: the spec's, no library's
        await add(since, "whatsapp", "heatmap-basic", "matplotlib", times=4)
        await add(self.DAY, "slack", "bar-basic", "bokeh", times=4)
        await add(self.DAY, "slack")  # the home page: neither a spec nor a library
        await add(self.DAY, "other", "scatter-basic", "matplotlib", times=50)  # no share
        await add(since - timedelta(days=1), "slack", "scatter-basic", "plotly", times=9)  # the day before the window
        await test_session.commit()

        # Ties go by name: bar-basic before heatmap-basic.
        assert await repo.top_specs(since, until, without_platform="other", limit=5) == [
            ("scatter-basic", 6),
            ("bar-basic", 4),
            ("heatmap-basic", 4),
        ]
        assert await repo.top_libraries(since, until, without_platform="other", limit=5) == [
            ("matplotlib", 6),
            ("bokeh", 4),
            ("plotly", 1),
        ]
        assert await repo.top_specs(since, until, without_platform="other", limit=1) == [("scatter-basic", 6)]
        assert await repo.top_libraries(since, until, without_platform="other", limit=2) == [
            ("matplotlib", 6),
            ("bokeh", 4),
        ]


class TestSearchMissRepository:
    """The search-miss counters against a real engine: the upsert counts, the day's cap, the purge and the list."""

    DAY = date(2026, 11, 17)

    async def _rows(self, session) -> list[tuple]:
        result = await session.execute(
            select(SearchMiss.day, SearchMiss.query, SearchMiss.count).order_by(SearchMiss.day, SearchMiss.query)
        )
        return [tuple(row) for row in result.all()]

    async def test_the_same_text_on_the_same_day_is_one_row_that_counts(self, test_session):
        repo = SearchMissRepository(test_session)
        for _ in range(3):
            assert await repo.count(day=self.DAY, query="spider", max_new_per_day=1000)
        await test_session.commit()

        assert await self._rows(test_session) == [(self.DAY, "spider", 3)]

    async def test_two_texts_on_one_day_and_one_text_on_two_days_are_rows_of_their_own(self, test_session):
        repo = SearchMissRepository(test_session)
        await repo.count(day=self.DAY, query="spider", max_new_per_day=1000)
        await repo.count(day=self.DAY, query="splom", max_new_per_day=1000)
        await repo.count(day=self.DAY - timedelta(days=1), query="spider", max_new_per_day=1000)
        await test_session.commit()

        assert await self._rows(test_session) == [
            (self.DAY - timedelta(days=1), "spider", 1),
            (self.DAY, "spider", 1),
            (self.DAY, "splom", 1),
        ]

    async def test_a_full_day_drops_a_new_text_and_still_counts_a_known_one(self, test_session):
        repo = SearchMissRepository(test_session)
        assert await repo.count(day=self.DAY, query="spider", max_new_per_day=2)
        assert await repo.count(day=self.DAY, query="splom", max_new_per_day=2)

        assert not await repo.count(day=self.DAY, query="kreisdiagramm", max_new_per_day=2)
        assert await repo.count(day=self.DAY, query="spider", max_new_per_day=2)
        # The next day has room again.
        assert await repo.count(day=self.DAY + timedelta(days=1), query="kreisdiagramm", max_new_per_day=2)
        await test_session.commit()

        assert await self._rows(test_session) == [
            (self.DAY, "spider", 2),
            (self.DAY, "splom", 1),
            (self.DAY + timedelta(days=1), "kreisdiagramm", 1),
        ]

    async def test_the_purge_deletes_the_days_before_the_cutoff_only(self, test_session):
        repo = SearchMissRepository(test_session)
        cutoff = self.DAY - timedelta(days=90)
        for day in (cutoff - timedelta(days=5), cutoff - timedelta(days=1), cutoff, self.DAY):
            await repo.count(day=day, query="spider", max_new_per_day=1000)
        await test_session.commit()

        assert await repo.delete_before(cutoff) == 2
        await test_session.commit()

        assert await self._rows(test_session) == [(cutoff, "spider", 1), (self.DAY, "spider", 1)]

    async def test_the_list_sums_a_text_over_its_days_most_searched_first(self, test_session):
        repo = SearchMissRepository(test_session)
        since = self.DAY - timedelta(days=10)

        async def add(day: date, query: str, times: int = 1) -> None:
            for _ in range(times):
                await repo.count(day=day, query=query, max_new_per_day=1000)

        await add(self.DAY, "spider", 2)
        await add(since, "spider", 3)
        await add(self.DAY - timedelta(days=2), "splom", 5)
        await add(self.DAY, "kreisdiagramm", 5)  # a tie with splom: searched more recently, so first
        await add(self.DAY, "gapminder")
        await add(since - timedelta(days=1), "spider", 50)  # the day before the window
        await add(since - timedelta(days=1), "old text", 50)
        await test_session.commit()

        assert await repo.totals(since, limit=10) == [
            ("kreisdiagramm", 5, self.DAY, self.DAY),
            ("spider", 5, since, self.DAY),
            ("splom", 5, self.DAY - timedelta(days=2), self.DAY - timedelta(days=2)),
            ("gapminder", 1, self.DAY, self.DAY),
        ]
        assert await repo.totals(since, limit=2) == [
            ("kreisdiagramm", 5, self.DAY, self.DAY),
            ("spider", 5, since, self.DAY),
        ]
        assert await repo.distinct_since(since) == 4

    async def test_the_list_reads_most_recent_first_and_in_pages_that_neither_repeat_nor_skip(self, test_session):
        repo = SearchMissRepository(test_session)
        since = self.DAY - timedelta(days=10)
        for day, query, times in [
            (self.DAY - timedelta(days=5), "spider", 9),
            (self.DAY, "splom", 1),
            (self.DAY, "kreisdiagramm", 2),
            (self.DAY - timedelta(days=1), "gapminder", 1),
        ]:
            for _ in range(times):
                await repo.count(day=day, query=query, max_new_per_day=1000)
        await test_session.commit()

        recent = await repo.totals(since, limit=10, order="recent")
        assert [query for query, *_ in recent] == ["kreisdiagramm", "splom", "gapminder", "spider"]
        most = await repo.totals(since, limit=10)
        assert [query for query, *_ in most] == ["spider", "kreisdiagramm", "splom", "gapminder"]
        pages = [await repo.totals(since, limit=3, offset=offset, order="recent") for offset in (0, 3, 6)]
        assert [len(page) for page in pages] == [3, 1, 0]
        assert [row for page in pages for row in page] == recent

    async def test_the_full_days_are_those_that_reached_the_cap(self, test_session):
        repo = SearchMissRepository(test_session)
        since = self.DAY - timedelta(days=10)
        for number in range(3):
            await repo.count(day=self.DAY, query=f"junk {number}", max_new_per_day=3)
            await repo.count(day=self.DAY - timedelta(days=2), query=f"junk {number}", max_new_per_day=3)
        await repo.count(day=self.DAY - timedelta(days=1), query="spider", max_new_per_day=3)
        for number in range(3):
            await repo.count(day=since - timedelta(days=1), query=f"old {number}", max_new_per_day=3)
        await test_session.commit()

        assert await repo.full_days(since, 3) == [self.DAY, self.DAY - timedelta(days=2)]

    async def test_deleting_a_day_removes_every_text_of_it_and_nothing_else(self, test_session):
        repo = SearchMissRepository(test_session)
        for query in ("junk 1", "junk 2", "spider"):
            await repo.count(day=self.DAY, query=query, max_new_per_day=1000)
        await repo.count(day=self.DAY - timedelta(days=1), query="spider", max_new_per_day=1000)
        await test_session.commit()

        assert await repo.delete_day(self.DAY) == 3
        await test_session.commit()

        assert await self._rows(test_session) == [(self.DAY - timedelta(days=1), "spider", 1)]

    async def test_deleting_a_text_removes_every_day_of_it_and_nothing_else(self, test_session):
        repo = SearchMissRepository(test_session)
        for day in (self.DAY - timedelta(days=3), self.DAY):
            await repo.count(day=day, query="spider", max_new_per_day=1000)
        await repo.count(day=self.DAY, query="splom", max_new_per_day=1000)
        await test_session.commit()

        assert await repo.delete_query("spider") == 2
        assert await repo.delete_query("spider") == 0
        await test_session.commit()

        assert await self._rows(test_session) == [(self.DAY, "splom", 1)]

    async def test_a_text_with_a_quote_a_percent_or_an_underscore_is_matched_as_written(self, test_session):
        """The rule keeps `'`, `%` and `_`. None of them is a quote's end or a pattern here: a delete of `100%`
        removes that text and not everything that starts with `100`."""
        repo = SearchMissRepository(test_session)
        for query in ("100%", "100 stacked", "it's", "a_b", "axb"):
            assert await repo.count(day=self.DAY, query=query, max_new_per_day=1000)
        assert await repo.count(day=self.DAY, query="it's", max_new_per_day=1000)
        await test_session.commit()

        assert await repo.delete_query("100%") == 1
        assert await repo.delete_query("a_b") == 1
        await test_session.commit()

        assert await self._rows(test_session) == [
            (self.DAY, "100 stacked", 1),
            (self.DAY, "axb", 1),
            (self.DAY, "it's", 2),
        ]
