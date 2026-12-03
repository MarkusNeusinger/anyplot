"""Catalogue snapshots for the agents tests: from the pinned catalogue, or pinned by a fixture case.

The runtime tests script the adapter's edits against catalogue files: their search lines, their marker sizes and their
library versions. The pipeline regenerates catalogue files at any time, and a merge that touches only `plots/` runs no
unit tests, so a regeneration broke these tests without a red check on its own pull request. So a snapshot the tests
build from the repository is built from the pinned catalogue (`tests/catalogue_pin.py`) instead of `plots/` in this
checkout. A case directory `agents/evals/fixtures/cases/<spec_id>-<library>/` with a `snapshot.json`
(`agents/evals/fixtures/README.md`) still pins the snapshot for its pair first, as `load_case` already does for the
case itself. A call with another `repo_root` reads that root.

This module is imported before any test module under it, so the replacement below is what
`from agents.anyplot.dev_fixture import snapshot_from_repo` binds in a test.
"""

from pathlib import Path

from agents.anyplot import dev_fixture
from agents.anyplot.session_state import CatalogueSnapshot
from tests.catalogue_pin import PINNED_ROOT


_snapshot_from_repo = dev_fixture.snapshot_from_repo


def _pinned_or_from_repo(spec_id: str, library: str, repo_root: Path = dev_fixture.REPO_ROOT) -> CatalogueSnapshot:
    if repo_root != dev_fixture.REPO_ROOT:
        return _snapshot_from_repo(spec_id, library, repo_root)
    pinned = dev_fixture.CASES_DIR / f"{spec_id}-{library}" / "snapshot.json"
    if pinned.is_file():
        return CatalogueSnapshot.model_validate_json(pinned.read_text(encoding="utf-8"))
    return _snapshot_from_repo(spec_id, library, PINNED_ROOT)


dev_fixture.snapshot_from_repo = _pinned_or_from_repo
