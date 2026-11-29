"""The "Drawing route" step of impl-review.yml, and what reads its two files.

The step runs automation/scripts/draw_route.py, the workflow-ref copy, on the
implementation at the PR head and on main's, before any model session of the
job. The reviewer reads the note under /tmp, the regen gate the record under
$RUNNER_TEMP. A step that fails leaves neither file.

The step script runs here under `bash -e` and `bash -eo pipefail` against the
scratch origin of test_render_hash_steps, with the note's fixed /tmp path
moved into the test's own directory (the tests run in parallel).
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit.workflows.test_pipeline_retry_gaps import _step, _steps
from tests.unit.workflows.test_render_hash_steps import EXT, LANG, SHELL_IDS, SHELLS, SPEC, TOOLS, Repo


STEP = "Drawing route"
NOTE = "/tmp/anyplot-draw-route.txt"
ROOT = Path(__file__).resolve().parents[3]
PYGAL = f"plots/{SPEC}/implementations/{LANG}/pygal{EXT}"
DRAWN = "import pygal\nchart = pygal.Bar()\nchart.add('', [0])\nchart.svg.node(group, 'rect')\n"
NATIVE = "import pygal\nchart = pygal.Bar()\nchart.add('a', [1, 2, 3])\n"


SPEC_FILE = f"plots/{SPEC}/specification.md"
TABLE = "# t\n\n## Data\n\n- `x` (numeric) - Horizontal values\n- `y` (numeric) - Vertical values\n"
# No role carries a numeric, categorical, datetime or boolean kind: the shape `generated`.
GENERATED = "# t\n\n## Data\n\n- `content` (string) - The text to encode\n"


def _repo(tmp_path: Path, *, main: str | None, head: str, spec: str | None = TABLE) -> Repo:
    """A repository whose main holds `main` (or no pygal file) and `spec`, and whose PR head holds `head`."""
    repo = Repo(tmp_path)
    tools = repo.runner / "regen-tools"
    tools.mkdir()
    for name in ("draw_route.py", "adaptability_check.py"):
        shutil.copy(TOOLS / name, tools / name)
    files = {path: text for path, text in ((PYGAL, main), (SPEC_FILE, spec)) if text is not None}
    if files:
        branch = repo.git("rev-parse", "--abbrev-ref", "HEAD")
        repo.git("checkout", "-q", "main")
        repo.commit(files, "feat: the live file")
        repo.git("push", "-q", "origin", "HEAD:refs/heads/main")
        repo.git("checkout", "-q", branch)
    repo.commit({PYGAL: head}, "feat: regenerate")
    repo.push()
    repo.git("fetch", "-q", "origin")  # impl-review's checkout has origin/main
    return repo


def _run(repo: Repo, shell: list[str], **env: str) -> subprocess.CompletedProcess[str]:
    script = str(_step("impl-review.yml", STEP)["run"]).replace(NOTE, str(repo.tmp / "note.txt"))
    return repo.run(script, shell, **{"HEAD_SHA": repo.git("rev-parse", "HEAD"), "LIBRARY": "pygal", **env})


def _record(repo: Repo) -> dict:
    return json.loads((repo.runner / "draw-route.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("shell", SHELLS, ids=SHELL_IDS)
class TestDrawRouteStep:
    def test_both_sources_are_read(self, tmp_path, shell):
        repo = _repo(tmp_path, main=DRAWN, head=NATIVE)
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        notice = "::notice::draw_route library=pygal shape=table applies=yes new=ok/1/0/0 prev=signal/0/1/1"
        assert notice in result.stdout
        record = _record(repo)
        assert (record["new"]["signal"], record["prev"]["signal"]) == (False, True)
        note = (repo.tmp / "note.txt").read_text(encoding="utf-8")
        assert note.index("signal NOT FEASIBLE: no") < note.index("signal NOT FEASIBLE: yes")

    def test_a_first_generation_has_no_predecessor(self, tmp_path, shell):
        repo = _repo(tmp_path, main=None, head=DRAWN)
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "new=signal/0/1/1 prev=absent" in result.stdout
        assert _record(repo)["prev"] == {"status": "absent", "signal": False}

    def test_the_head_is_read_not_the_workspace(self, tmp_path, shell):
        repo = _repo(tmp_path, main=NATIVE, head=DRAWN)
        (repo.ws / PYGAL).write_text(NATIVE, encoding="utf-8")
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert _record(repo)["new"]["signal"] is True

    def test_another_language_is_not_judged(self, tmp_path, shell):
        repo = _repo(tmp_path, main=None, head=NATIVE)
        repo.commit({f"plots/{SPEC}/implementations/javascript/d3.js": "const x = 1;\n"}, "feat: implement d3")
        repo.push()
        result = _run(repo, shell, LANGUAGE="javascript", LIBRARY="d3", EXT=".js")
        assert result.returncode == 0, result.stdout + result.stderr
        assert "library=d3 shape=table applies=yes new=unjudged prev=absent" in result.stdout

    @pytest.mark.parametrize(("spec", "shape"), [(GENERATED, "generated"), (None, "unknown")])
    def test_a_generated_spec_or_one_that_is_missing_is_exempt(self, tmp_path, shell, spec, shape):
        repo = _repo(tmp_path, main=DRAWN, head=DRAWN, spec=spec)
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert f"shape={shape} applies=no new=ok/0/1/1 prev=ok/0/1/1" in result.stdout
        record = _record(repo)
        assert (record["applies"], record["new"]["signal"], record["prev"]["signal"]) == (False, False, False)
        note = (repo.tmp / "note.txt").read_text(encoding="utf-8")
        assert "the drawing route applies to this spec: no" in note

    def test_the_spec_is_mains_not_the_heads(self, tmp_path, shell):
        """A branch based on an older main, or a head that carries another spec, exempts nothing."""
        repo = _repo(tmp_path, main=DRAWN, head=DRAWN)
        repo.commit({SPEC_FILE: GENERATED}, "docs: another spec")
        repo.push()
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert _record(repo)["applies"] is True and _record(repo)["new"]["signal"] is True

    def test_a_failure_leaves_no_file_of_an_earlier_run(self, tmp_path, shell):
        repo = _repo(tmp_path, main=DRAWN, head=NATIVE)
        (repo.runner / "draw-route.json").write_text('{"stale": true}', encoding="utf-8")
        (repo.tmp / "note.txt").write_text("stale", encoding="utf-8")
        (repo.runner / "regen-tools" / "draw_route.py").unlink()
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::drawing route not read" in result.stdout
        assert not (repo.runner / "draw-route.json").exists() and not (repo.tmp / "note.txt").exists()

    def test_a_script_that_stops_half_way_leaves_neither_file(self, tmp_path, shell):
        repo = _repo(tmp_path, main=DRAWN, head=NATIVE)
        script = "import sys\nopen(sys.argv[sys.argv.index('--out') + 1], 'w').write('{')\nsys.exit(1)\n"
        (repo.runner / "regen-tools" / "draw_route.py").write_text(script, encoding="utf-8")
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert not (repo.runner / "draw-route.json").exists()

    def test_no_copy_of_either_source_is_left_behind(self, tmp_path, shell):
        """The predecessor's header holds the stored score, which the review must not see."""
        repo = _repo(tmp_path, main=DRAWN, head=NATIVE)
        assert _run(repo, shell).returncode == 0
        assert sorted(p.name for p in repo.runner.iterdir()) == ["draw-route.json", "regen-tools"]


def test_the_step_runs_before_the_review_for_every_language_and_never_fails_the_job():
    names = [s.get("name") for s in _steps("impl-review.yml")]
    step = _step("impl-review.yml", STEP)
    assert names.index("Checkout PR code") < names.index(STEP) < names.index("Run AI Quality Review")
    assert step["continue-on-error"] is True and "if" not in step
    assert "exit 1" not in str(step["run"])
    assert step["env"] == {
        "HEAD_SHA": "${{ steps.pr.outputs.head_sha }}",
        "SPEC_ID": "${{ steps.pr.outputs.specification_id }}",
        "LIBRARY": "${{ steps.pr.outputs.library }}",
        "LANGUAGE": "${{ steps.lang.outputs.language }}",
        "EXT": "${{ steps.lang.outputs.ext }}",
    }


def test_the_script_is_the_workflow_refs_copy_and_runs_isolated():
    """Copied before the checkout of the PR head, so the head cannot choose its own rules."""
    checkout = str(_step("impl-review.yml", "Checkout PR code")["run"])
    # The mirror beside it says which specs are exempt.
    for script in ("draw_route.py", "adaptability_check.py"):
        assert checkout.index(f"automation/scripts/{script}") < checkout.index("git checkout")
    assert 'python3 -I "$RUNNER_TEMP/regen-tools/draw_route.py"' in str(_step("impl-review.yml", STEP)["run"])


def test_the_gate_and_the_pair_artifact_get_the_record():
    gate = str(_step("impl-review.yml", "Regen gate")["run"])
    assert '[ -s "$RUNNER_TEMP/draw-route.json" ] && ADAPT+=(--draw-route "$RUNNER_TEMP/draw-route.json")' in gate
    assert 'cp "$RUNNER_TEMP/draw-route.json" "$DIR/adapt/"' in str(_step("impl-review.yml", "Stage regen pair")["run"])


def test_the_reviewer_is_pointed_at_the_note_the_step_writes():
    assert f"NOTE={NOTE}" in str(_step("impl-review.yml", STEP)["run"])
    for path in ("quality-criteria.md", "workflow-prompts/ai-quality-review.md"):
        assert NOTE in (ROOT / "prompts" / path).read_text(encoding="utf-8"), path
