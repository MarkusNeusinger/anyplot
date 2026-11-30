"""The "Drawing route" step of impl-review.yml, and what reads its two files.

The step runs automation/scripts/draw_route.py, the workflow-ref copy, on the
implementation at the PR head and on main's, before any model session of the
job. The reviewer reads the note under /tmp; "Extract quality score", which
takes the Library Mastery points off a file that draws its data itself, and the
regen gate read the record under $RUNNER_TEMP. A step that fails leaves neither
file.

The step script runs here under `bash -e` and `bash -eo pipefail` against the
scratch origin of test_render_hash_steps, with the note's fixed /tmp path
moved into the test's own directory (the tests run in parallel).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from automation.scripts.regen_gate import CRITERIA, checklist_scores
from tests.unit.automation.scripts.test_regen_gate import _checklist_json
from tests.unit.workflows.test_pipeline_retry_gaps import _step, _steps
from tests.unit.workflows.test_render_hash_steps import EXT, LANG, SHELL_IDS, SHELLS, SPEC, TOOLS, Repo


STEP = "Drawing route"
NOTE = "/tmp/anyplot-draw-route.txt"
ROOT = Path(__file__).resolve().parents[3]
PYGAL = f"plots/{SPEC}/implementations/{LANG}/pygal{EXT}"
DRAWN = "import pygal\nchart = pygal.Bar()\nchart.add('', [0])\nchart.svg.node(group, 'rect')\n"
NATIVE = "import pygal\nchart = pygal.Bar()\nchart.add('a', [1, 2, 3])\n"


def _repo(tmp_path: Path, *, main: str | None, head: str) -> Repo:
    """A repository whose main holds `main` (or no pygal file) and whose PR head holds `head`."""
    repo = Repo(tmp_path)
    tools = repo.runner / "regen-tools"
    tools.mkdir()
    shutil.copy(TOOLS / "draw_route.py", tools / "draw_route.py")
    if main is not None:
        branch = repo.git("rev-parse", "--abbrev-ref", "HEAD")
        repo.git("checkout", "-q", "main")
        repo.commit({PYGAL: main}, "feat: the live file")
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
        assert "::notice::draw_route library=pygal new=ok/1/0/0 prev=signal/0/1/1" in result.stdout
        record = _record(repo)
        assert (record["new"]["signal"], record["prev"]["signal"]) == ("", "no_data")
        note = (repo.tmp / "note.txt").read_text(encoding="utf-8")
        assert note.index("signal THE FILE DRAWS THE DATA: no") < note.index("signal THE FILE DRAWS THE DATA: yes")

    def test_a_first_generation_has_no_predecessor(self, tmp_path, shell):
        repo = _repo(tmp_path, main=None, head=DRAWN)
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "new=signal/0/1/1 prev=absent" in result.stdout
        assert _record(repo)["prev"] == {"status": "absent", "signal": ""}

    def test_the_head_is_read_not_the_workspace(self, tmp_path, shell):
        repo = _repo(tmp_path, main=NATIVE, head=DRAWN)
        (repo.ws / PYGAL).write_text(NATIVE, encoding="utf-8")
        result = _run(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert _record(repo)["new"]["signal"] == "no_data"

    def test_another_language_is_not_judged(self, tmp_path, shell):
        repo = _repo(tmp_path, main=None, head=NATIVE)
        drawn = 'd3.select("#container").append("svg");\n'
        repo.commit({f"plots/{SPEC}/implementations/javascript/d3.js": drawn}, "feat: implement d3")
        repo.push()
        result = _run(repo, shell, LANGUAGE="javascript", LIBRARY="d3", EXT=".js")
        assert result.returncode == 0, result.stdout + result.stderr
        assert "library=d3 new=unjudged prev=absent" in result.stdout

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
    assert checkout.index("automation/scripts/draw_route.py") < checkout.index("git checkout")
    assert 'python3 -I "$RUNNER_TEMP/regen-tools/draw_route.py"' in str(_step("impl-review.yml", STEP)["run"])


def test_the_gate_and_the_pair_artifact_get_the_record():
    gate = str(_step("impl-review.yml", "Regen gate")["run"])
    assert '[ -s "$RUNNER_TEMP/draw-route.json" ] && ADAPT+=(--draw-route "$RUNNER_TEMP/draw-route.json")' in gate
    assert 'cp "$RUNNER_TEMP/draw-route.json" "$DIR/adapt/"' in str(_step("impl-review.yml", "Stage regen pair")["run"])


# --- the points of the score -----------------------------------------------------------------------------------------

SCORE = "Extract quality score"
BY_FILE = {"new": {"draws": "file", "why": "renderer.rect in lines 40 to 52"}}
BY_LIBRARY = {"new": {"draws": "library", "why": "series in line 30"}}
PAINTED = {"version": 1, "new": {"status": "read", "signal": "unused", "marks": {}}, "prev": {}}
PAINTED["prev"] = {"status": "absent", "signal": ""}
GIVEN = {**CRITERIA, "LM-01": 4, "LM-02": 2}  # 96 points, 90 of them not for Library Mastery
TAKEN = {**CRITERIA, "LM-01": 0, "LM-02": 0}


def _score(
    tmp_path: Path, shell: list[str], score: str | None, word, record, gate=True, prompt=None, regen=None, points=GIVEN
):
    """Run the score step in a workspace with the files a review leaves, and return its outputs and log."""
    workspace, runner, stubs = tmp_path / "ws", tmp_path / "runner", tmp_path / "bin"
    for folder in (workspace, runner / "regen-tools", stubs):
        folder.mkdir(parents=True)
    if gate:
        shutil.copy(TOOLS / "regen_gate.py", runner / "regen-tools" / "regen_gate.py")
    if score is not None:
        (workspace / "quality_score.txt").write_text(f"{score}\n", encoding="utf-8")
    if word is not None:
        (workspace / "review_route.json").write_text(json.dumps(word), encoding="utf-8")
    if record is not None:
        (runner / "draw-route.json").write_text(json.dumps(record), encoding="utf-8")
    if prompt is not None:
        path = workspace / "prompts/workflow-prompts/ai-quality-review.md"
        path.parent.mkdir(parents=True)
        path.write_text(prompt, encoding="utf-8")
    if regen is not None:
        (workspace / "review_regen.json").write_text(json.dumps(regen), encoding="utf-8")
    if points is not None:
        (workspace / "review_checklist.json").write_text(json.dumps(_checklist_json(points)), encoding="utf-8")
    # A reason an earlier run left must never reach this one's metadata.
    (runner / "drawn-by-file.json").write_text('"stale"', encoding="utf-8")
    # The fallback for a missing score file: this run's review comment.
    comments = [{"user": {"login": "claude[bot]"}, "created_at": "2026-11-30T10:00:00Z", "body": "### Score: 93/100"}]
    (stubs / "gh").write_text(f"#!/bin/sh\ncat << 'EOF'\n{json.dumps(comments)}\nEOF\n", encoding="utf-8")
    (stubs / "gh").chmod(0o755)
    output = tmp_path / "output"
    env = {"PATH": f"{stubs}:{os.environ['PATH']}", "RUNNER_TEMP": str(runner), "GITHUB_OUTPUT": str(output)}
    env |= {"PR_NUM": "7", "REPOSITORY": "o/r", "REVIEW_STARTED_AT": "2026-11-30T09:00:00Z", "GH_TOKEN": "x"}
    script = str(_step("impl-review.yml", SCORE)["run"])
    result = subprocess.run([*shell, script], cwd=workspace, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    return dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines()), result.stdout


SHELL_COMMANDS = {"bash-e": ["bash", "-e", "-c"], "pipefail": ["bash", "-eo", "pipefail", "-c"]}


@pytest.mark.parametrize("shell", SHELL_COMMANDS.values(), ids=SHELL_COMMANDS.keys())
class TestThePoints:
    @pytest.mark.parametrize(
        ("score", "word", "record", "left"),
        [
            ("96", BY_FILE, None, "90"),  # JavaScript: the review's word alone
            ("96", BY_LIBRARY, PAINTED, "90"),  # the source, whatever the review says
            ("96", None, PAINTED, "90"),
            ("75", BY_FILE, None, "75"),  # another cap holds the score lower
            ("0", BY_FILE, PAINTED, "0"),
            ("96", BY_LIBRARY, None, "96"),
            ("96", None, None, "96"),
            (None, BY_FILE, None, "90"),  # the score of the comment loses them as well
        ],
    )
    def test_a_file_that_draws_its_data_itself_has_no_mastery_points(self, tmp_path, shell, score, word, record, left):
        outputs, log = _score(tmp_path, shell, score, word, record)
        assert outputs == {"score": left, "has_output": "true"}
        typed = score or "93"
        assert (f"::notice::score {typed} is {left} without Library Mastery points" in log) is (typed != left)
        reason = tmp_path / "runner" / "drawn-by-file.json"
        by_file = record is PAINTED or word is BY_FILE
        assert reason.exists() is by_file
        expected = "unused" if record is PAINTED else "file"
        assert not by_file or json.loads(reason.read_text(encoding="utf-8")) == expected
        # The checklist the gate and the metadata read afterwards adds up to the same score.
        checklist = json.loads((tmp_path / "ws" / "review_checklist.json").read_text(encoding="utf-8"))
        assert checklist_scores(checklist) == (TAKEN if by_file else GIVEN)

    @pytest.mark.parametrize(
        ("score", "points", "word", "record", "regen", "complete"),
        [
            ("96", GIVEN, BY_LIBRARY, None, None, True),
            ("96", GIVEN, BY_FILE, None, None, True),
            ("96", GIVEN, None, PAINTED, None, True),  # the source answers
            ("90", TAKEN, None, None, None, True),  # without the points the answer changes nothing
            ("0", None, None, None, None, True),
            ("96", GIVEN, None, None, None, False),
            ("61", GIVEN, None, None, None, False),
            ("96", GIVEN, {"new": {"draws": "<library or file>", "why": "x"}}, None, None, False),
            ("96", GIVEN, BY_LIBRARY, None, {"prev_rescored": 90, "prev_checklist": GIVEN}, False),
            ("96", GIVEN, BY_LIBRARY, None, {"prev_rescored": 90, "prev_checklist": TAKEN}, True),
            ("96", GIVEN, {**BY_LIBRARY, "prev": BY_LIBRARY["new"]}, None, {"prev_rescored": 90}, True),
        ],
    )
    def test_a_review_that_gives_the_points_and_does_not_answer_is_missing_output(
        self, tmp_path, shell, score, points, word, record, regen, complete
    ):
        asks = "Write the answer to `review_route.json` in step 10."
        outputs, log = _score(tmp_path, shell, score, word, record, prompt=asks, regen=regen, points=points)
        assert outputs["has_output"] == ("true" if complete else "false")
        assert complete or (outputs["score"] == "0" and "doesn't say who draws the data" in log)

    @pytest.mark.parametrize("prompt", [None, "# Review rules of an older main"])
    def test_rules_that_do_not_ask_are_not_held_to_it(self, tmp_path, shell, prompt):
        """A PR branched before the rule carries prompts without it, and would never get a valid review."""
        outputs, _ = _score(tmp_path, shell, "92", None, None, prompt=prompt)
        assert outputs == {"score": "92", "has_output": "true"}

    def test_a_gate_that_cannot_run_never_costs_the_score(self, tmp_path, shell):
        outputs, log = _score(tmp_path, shell, "92", BY_FILE, PAINTED, gate=False)
        assert outputs == {"score": "92", "has_output": "true"}
        assert "::warning::the drawing route was not applied to the score" in log

    def test_an_invalid_score_stays_missing_output(self, tmp_path, shell):
        outputs, _ = _score(tmp_path, shell, "ninety", BY_FILE, PAINTED)
        assert outputs == {"score": "0", "has_output": "false"}


def test_every_later_step_reads_the_score_without_the_points():
    """They go off where the score becomes an output, so the gate, the labels and the metadata all get it."""
    script = str(_step("impl-review.yml", SCORE)["run"])
    assert script.index("route-score") < script.index('echo "score=$SCORE" >> $GITHUB_OUTPUT')
    readers = [s.get("name") for s in _steps("impl-review.yml") if "cat quality_score.txt" in str(s.get("run"))]
    assert readers == [SCORE]


def test_the_rules_ask_for_the_answer_the_step_requires():
    text = (ROOT / "prompts/workflow-prompts/ai-quality-review.md").read_text(encoding="utf-8")
    script = str(_step("impl-review.yml", SCORE)["run"])
    assert 'grep -q "review_route.json" prompts/workflow-prompts/ai-quality-review.md' in script
    assert "review_route.json" in text


WRITER = "Update metadata and implementation header"


@pytest.mark.parametrize("stored", [None, "file"])
@pytest.mark.parametrize("reason", [None, "unused"])
def test_the_metadata_says_why_the_points_are_gone(tmp_path, stored, reason):
    """Set from this review's file, removed without one: a repair review starts from the metadata of the one before."""
    run = str(_step("impl-review.yml", WRITER)["run"])
    assert 'export DRAWN_BY_FILE="$RUNNER_TEMP/drawn-by-file.json"' in run
    assert '--reason-out "$RUNNER_TEMP/drawn-by-file.json"' in str(_step("impl-review.yml", SCORE)["run"])
    writer = run.split("cat > /tmp/update_metadata.py << 'EOF'\n", 1)[1].split("\nEOF\n", 1)[0]
    (tmp_path / "writer.py").write_text(writer, encoding="utf-8")
    review = {"strengths": ["x"], **({"drawn_by_file": stored} if stored else {})}
    meta = tmp_path / "meta.yaml"
    meta.write_text(yaml.safe_dump({"quality_score": 82, "review": review}), encoding="utf-8")
    if reason:
        (tmp_path / "drawn-by-file.json").write_text(json.dumps(reason), encoding="utf-8")
    env = {**os.environ, "DRAWN_BY_FILE": str(tmp_path / "drawn-by-file.json")}
    arguments = [sys.executable, "writer.py", str(meta), "79", "2026-11-30T10:00:00Z"]
    result = subprocess.run(arguments, cwd=tmp_path, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    data = yaml.safe_load(meta.read_text(encoding="utf-8"))
    assert data["quality_score"] == 79 and data["review"].get("drawn_by_file") == reason


def test_a_stale_word_never_stands_in():
    detect = str(_step("impl-review.yml", "Detect regeneration")["run"])
    assert detect.index("review_route.json") < detect.index("git fetch")


def test_the_reviewer_is_pointed_at_the_note_the_step_writes():
    assert f"NOTE={NOTE}" in str(_step("impl-review.yml", STEP)["run"])
    for path in ("quality-criteria.md", "workflow-prompts/ai-quality-review.md"):
        assert NOTE in (ROOT / "prompts" / path).read_text(encoding="utf-8"), path
