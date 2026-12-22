"""The "Tile source check" step of impl-review.yml, and what reads its verdict.

The step runs contract_check.py's `tile-source`, the workflow-ref copy, on the
file at the PR head and on its predecessor on main. The regen gate reads the
verdict of a regeneration; the first-implementation path is held by "Add
preliminary verdict label (early)" (test_first_review_verdict.py).
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit.workflows.test_pipeline_retry_gaps import _step, _steps
from tests.unit.workflows.test_render_hash_steps import EXT, LANG, SHELL_IDS, SHELLS, SPEC, TOOLS, Repo


STEP = "Tile source check"
BOKEH = f"plots/{SPEC}/implementations/{LANG}/bokeh{EXT}"
ESRI = 'url = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/x/MapServer/tile/{z}/{y}/{x}"\n'
USGS = 'url = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"\n'


def _repo(tmp_path: Path, *, main: str | None, head: str) -> Repo:
    """A repository whose main holds `main` (or no bokeh file) and whose PR head holds `head`."""
    repo = Repo(tmp_path)
    tools = repo.runner / "regen-tools"
    tools.mkdir()
    shutil.copy(TOOLS / "contract_check.py", tools / "contract_check.py")
    if main is not None:
        branch = repo.git("rev-parse", "--abbrev-ref", "HEAD")
        repo.git("checkout", "-q", "main")
        repo.commit({BOKEH: main}, "feat: the live file")
        repo.git("push", "-q", "origin", "HEAD:refs/heads/main")
        repo.git("checkout", "-q", branch)
    repo.commit({BOKEH: head}, "feat: regenerate")
    repo.push()
    repo.git("fetch", "-q", "origin")  # impl-review's checkout has origin/main
    return repo


def _run(repo: Repo, shell: list[str], **env: str) -> subprocess.CompletedProcess[str]:
    script = str(_step("impl-review.yml", STEP)["run"])
    return repo.run(script, shell, **{"HEAD_SHA": repo.git("rev-parse", "HEAD"), "LIBRARY": "bokeh", **env})


@pytest.mark.parametrize("shell", SHELLS, ids=SHELL_IDS)
class TestTileSourceStep:
    @pytest.mark.parametrize(
        ("main", "head", "verdict"),
        [
            (ESRI, USGS, {"version": 1, "new": [], "prev": ["Esri"]}),
            (ESRI, ESRI + "x = 1\n", {"version": 1, "new": ["Esri"], "prev": ["Esri"]}),
            (None, ESRI, {"version": 1, "new": ["Esri"], "prev": None}),
        ],
        ids=["swap", "still", "first"],
    )
    def test_both_sources_are_read(self, tmp_path, shell, main, head, verdict):
        repo = _repo(tmp_path, main=main, head=head)
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert json.loads((repo.runner / "tile-source.json").read_text(encoding="utf-8")) == verdict
        assert sorted(p.name for p in repo.runner.iterdir()) == ["regen-tools", "tile-source.json"]

    def test_no_file_leaves_no_verdict_not_even_an_old_one(self, tmp_path, shell):
        repo = _repo(tmp_path, main=None, head=ESRI)
        (repo.runner / "tile-source.json").write_text('{"stale": true}', encoding="utf-8")
        result = _run(repo, shell, SPEC_ID="no-such-spec")
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::tile sources not read" in result.stdout
        assert not (repo.runner / "tile-source.json").exists()


def test_the_verdict_is_written_before_the_review_and_reaches_the_gate():
    names = [s.get("name") for s in _steps("impl-review.yml")]
    assert names.index("Checkout PR code") < names.index(STEP) < names.index("Run AI Quality Review")
    assert _step("impl-review.yml", STEP)["continue-on-error"] is True
    gate = str(_step("impl-review.yml", "Regen gate")["run"])
    assert '[ -s "$RUNNER_TEMP/tile-source.json" ] && ADAPT+=(--tile-source "$RUNNER_TEMP/tile-source.json")' in gate
