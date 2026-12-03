"""Catalogue snapshots for the agents tests: pinned where a fixture case pins one.

The runtime tests script the adapter's edits against one catalogue file: its search lines, its marker size and its
library version. The pipeline regenerates catalogue files at any time, and a merge that touches only `plots/` runs no
unit tests, so a regeneration breaks these tests without a red check on its own pull request. A case directory
`agents/evals/fixtures/cases/<spec_id>-<library>/` with a `snapshot.json` (`agents/evals/fixtures/README.md`) pins the
snapshot the tests read for that pair, as `load_case` already does for the case itself; every other pair still reads
`plots/` in this checkout.

This module is imported before any test module under it, so the replacement below is what
`from agents.anyplot.dev_fixture import snapshot_from_repo` binds in a test.
"""

from pathlib import Path

from agents.anyplot import dev_fixture
from agents.anyplot.session_state import CatalogueSnapshot


_snapshot_from_repo = dev_fixture.snapshot_from_repo


def _pinned_or_from_repo(spec_id: str, library: str, repo_root: Path = dev_fixture.REPO_ROOT) -> CatalogueSnapshot:
    pinned = dev_fixture.CASES_DIR / f"{spec_id}-{library}" / "snapshot.json"
    if repo_root == dev_fixture.REPO_ROOT and pinned.is_file():
        return CatalogueSnapshot.model_validate_json(pinned.read_text(encoding="utf-8"))
    return _snapshot_from_repo(spec_id, library, repo_root)


dev_fixture.snapshot_from_repo = _pinned_or_from_repo
