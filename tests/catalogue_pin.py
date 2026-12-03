"""The catalogue the unit tests read: `plots/` as it was at one fixed commit, not the working tree.

The pipeline regenerates catalogue files at any time and merges them, and a pull request that changes only
`plots/*/implementations/**` and `plots/*/metadata/**` starts no "Run Tests" job (`paths-ignore` in
`.github/workflows/ci-tests.yml`). A test that read those files from the working tree therefore broke with no red
check on the pull request that broke it, and failed on the next unrelated code pull request instead. So a test that
reads implementations or metadata reads them here: `plots/` of the commit `PIN`, extracted once with `git archive`
into the user's cache, where every checkout, worktree and pytest-xdist worker finds it.

A test that reads only specification files (`specification.md`, `specification.yaml`) keeps reading the working
tree: a change to one of them runs the tests, so a spec pull request that breaks such a test is red itself. A
catalogue snapshot the agents tests build (`tests/unit/agents/conftest.py`) comes from here whole, its specification
text included, so its code and its roles always belong together.

Re-pinning is a deliberate change of its own ("Re-pin the catalogue" in `docs/development.md`): set `PIN` to a newer
commit on `main`, run the unit tests, and adapt the tests that fail to the files as they are now, in the same pull
request.
"""

import os
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path


PIN = "edca51299985dbf0c64f7f489d6c66dee54ea453"
"""A commit on `main`: the unit tests read the catalogue's implementations and metadata as they were there."""

REPO_ROOT = Path(__file__).resolve().parents[1]


def cache_root() -> Path:
    """Where the pinned `plots/` is extracted: one directory per commit in the user's cache, beside the agents'
    tree-sitter grammars (`agents.anyplot.code.treesitter.development_grammars_dir`)."""
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return cache / "anyplot" / f"catalogue-{PIN}"


def _require_pin() -> None:
    """Fail when this clone lacks the commit: reading the working tree instead would hide a break again."""
    found = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "cat-file", "-e", f"{PIN}^{{commit}}"], capture_output=True, check=False
    )
    if found.returncode != 0:
        raise RuntimeError(
            f"The unit tests read the catalogue at commit {PIN} (tests/catalogue_pin.py), and this clone does not "
            f"have it. Fetch it with `git fetch origin {PIN}`, or `git fetch --unshallow origin` in a shallow clone."
        )


COMPLETE = ".complete"
"""The marker the extraction writes last: a cache directory without it is not trusted and is extracted again."""


def _extract(root: Path) -> None:
    """Extract `plots/` of `PIN` to `root`. Each process extracts to a directory of its own beside `root` and renames
    it into place, so a parallel worker never reads a half-written tree: the first rename wins, the rest discard
    their copy. A directory at `root` without the marker (not one this function wrote) is removed first."""
    root.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f"{root.name}.", dir=root.parent))
    try:
        command = ["git", "-C", str(REPO_ROOT), "archive", "--format=tar", PIN, "plots"]
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as archive:
            assert archive.stdout is not None and archive.stderr is not None
            try:
                with tarfile.open(fileobj=archive.stdout, mode="r|") as tar:
                    tar.extractall(staging, filter="data")
            except tarfile.TarError as error:
                archive.wait()
                stderr = archive.stderr.read().decode(errors="replace").strip()
                raise RuntimeError(f"`git archive {PIN} plots` gave no readable archive: {stderr or error}") from error
            stderr = archive.stderr.read().decode(errors="replace").strip()
        if archive.returncode != 0:
            raise RuntimeError(f"`git archive {PIN} plots` exited with {archive.returncode}: {stderr}")
        (staging / COMPLETE).touch()
        if root.is_dir() and not (root / COMPLETE).is_file():
            shutil.rmtree(root, ignore_errors=True)
        try:
            staging.rename(root)
        except OSError:
            if not (root / COMPLETE).is_file():
                raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def pinned_root() -> Path:
    """A directory laid out like a checkout's root that holds `plots/` of `PIN`, extracted on first use."""
    root = cache_root()
    if not (root / COMPLETE).is_file():
        _require_pin()
        _extract(root)
    return root


PINNED_ROOT = pinned_root()
"""The root of the pinned catalogue: `PINNED_ROOT / "plots" / <spec> / ...`, as in a checkout."""
PINNED_PLOTS = PINNED_ROOT / "plots"
"""The pinned `plots/`."""
