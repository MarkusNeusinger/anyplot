"""What impl-review does when the render hash does not match (rule P2b).

"Check the render hash" writes `stop=true` for everything but a match: the
staged renders were made from other code than the PR head holds, or nothing
ties them to it (test_render_hash_steps.py). The step "Stop on the render
hash" then stops the review:

- A first generation gets the label `ai-render-unverified` and stays open; no
  review, no score, no header commit, and the run ends as failed. The
  watchdog rescues nothing that carries the label and reports it. A later
  review whose check reads `match` removes the label.
- A first generation whose hash could not be downloaded gets `ai-review-failed`
  instead, the label of a failed review, so the watchdog runs the review again.
  It does that once per PR and never for a parked one, so the step reads the
  labels first: a parked PR gets no second label, and a rescued one is told
  that the review must be started by hand.
- A regeneration runs no review either; the regen gate keeps the live
  implementation (`render_mismatch` or `render_unverified`), and the keep path
  closes the PR.

These tests run the step scripts with a stub `gh`, under `bash -e` (what
Actions runs them with) and under pipefail, and pin the `if:` and `env:`
wiring that no local run reaches: which steps a stop switches off, which
three the keep path switches on, and what each step is handed.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml

from automation.scripts import regen_gate, regen_pick_pairs, render_hash
from tests.unit.workflows.pr_guard_support import own_pr, stage_guard
from tests.unit.workflows.test_pipeline_retry_gaps import (
    BASH_E,
    FAKE_GH_WATCHDOG,
    PIPEFAIL,
    VERDICT_STEP,
    _calls,
    _code_only,
    _run,
    _step,
    _steps,
)


ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "automation" / "scripts"
WORKFLOWS = ROOT / ".github" / "workflows"
REVIEW = "impl-review.yml"
CHECK = "Check the render hash"
STOP = "Stop on the render hash"
CLEAR = "Clear the ai-render-unverified label"
GATE = "Regen gate"
EARLY = "Add preliminary verdict label (early)"
RUN_REVIEW = "Run AI Quality Review"
STOPPED = "steps.render_stop.outputs.stopped != 'true'"
KEEP = "steps.render_stop.outputs.keep == 'true'"
# Between the stop and the regen gate: every step that reads the renders,
# prepares the review or runs it.
SWITCHED_OFF = [
    "Verify both theme renders exist",
    "Canvas dimension gate",
    "Adaptability check (record-only)",
    "Readiness check",
    "React with eyes emoji",
    "Hide the previous review",
    RUN_REVIEW,
]
# The keep path of a stopped regeneration. Nothing else: no step between them
# may be able to fail it.
SWITCHED_ON = [GATE, EARLY, VERDICT_STEP]
ENV = {"PR_NUM": "7", "SPEC_ID": "spec-a", "LIBRARY": "plotly"}


SHELLS = {"bash-e": BASH_E, "pipefail": PIPEFAIL}
# The shell the step scripts of the running test use (see `both_shells`).
_ACTIVE = {"shell": PIPEFAIL}


@pytest.fixture(params=sorted(SHELLS))
def both_shells(request):
    """Run a class's step scripts under both shells.

    None of these steps sets `shell:`, so Actions runs them under `bash -e`,
    where a failed command inside a pipeline passes unseen.
    """
    _ACTIVE["shell"] = SHELLS[request.param]
    yield
    _ACTIVE["shell"] = PIPEFAIL


def _run_step(script: str, cwd: Path, tmp_path: Path, **env: str):
    return _run(script, cwd, tmp_path, shell=_ACTIVE["shell"], **env)


def _names() -> list[str]:
    return [str(s.get("name")) for s in _steps(REVIEW)]


def _stop(tmp_path: Path, **env: str):
    """The stop step, by default after a mismatch (what the check wrote for it)."""
    output, summary = tmp_path / "output", tmp_path / "summary"
    result, calls = _run_step(
        str(_step(REVIEW, STOP)["run"]),
        tmp_path,
        tmp_path,
        GITHUB_OUTPUT=str(output),
        GITHUB_STEP_SUMMARY=str(summary),
        **{**ENV, "CAUSE": "mismatch", "RETRY": "false", "KEEP_CODE": render_hash.KEEP_CODE, **env},
    )
    return result, calls, output.read_text(encoding="utf-8") if output.exists() else ""


# What the check writes for each cause but a failed download: all of them park a first generation.
PARKING = [
    ("mismatch", render_hash.KEEP_CODE),
    ("missing", render_hash.UNVERIFIED_CODE),
    ("content", render_hash.UNVERIFIED_CODE),
    ("head", render_hash.UNVERIFIED_CODE),
]


@pytest.mark.usefixtures("both_shells")
class TestStopStep:
    def test_none_of_these_steps_sets_a_shell(self):
        workflow = yaml.safe_load((WORKFLOWS / REVIEW).read_text(encoding="utf-8"))
        assert "defaults" not in workflow and all("defaults" not in job for job in workflow["jobs"].values())
        for name in (STOP, CLEAR, GATE, EARLY, VERDICT_STEP):
            assert "shell" not in _step(REVIEW, name), name

    @pytest.mark.parametrize(("cause", "code"), PARKING)
    def test_a_first_generation_gets_the_label_and_nothing_else(self, tmp_path, cause, code):
        result, calls, output = _stop(tmp_path, IS_REGEN="false", CAUSE=cause, KEEP_CODE=code)
        # The run ends red like every other end without a verdict, with the label on.
        assert result.returncode == 1, result.stdout + result.stderr
        assert (
            f"::error::The review of PR #7 stopped on the render hash ({cause}): nothing was scored." in result.stdout
        )
        assert "could not be added" not in result.stdout
        assert output == "stopped=true\n"
        assert _calls(calls, "pr", "edit") == [["pr", "edit", "7", "--add-label", render_hash.STOP_LABEL]]
        (created,) = _calls(calls, "label", "create")
        assert created[2] == render_hash.STOP_LABEL
        # No comment (the check posted it), no close, no dispatch, and never the label the watchdog rescues:
        # another review would read the same staging.
        assert len(calls) == 2
        assert render_hash.RETRY_LABEL not in result.stdout
        assert f"::warning::render_stop spec=spec-a lib=plotly pr=7 regeneration=false cause={cause}" in result.stdout

    def test_a_failed_download_ends_as_a_failed_review_for_the_watchdog(self, tmp_path):
        """The storage failed, the renders were not judged: the PR is not parked, its review runs again."""
        result, calls, output = _stop(
            tmp_path, IS_REGEN="false", CAUSE="fetch", RETRY="true", KEEP_CODE=render_hash.UNVERIFIED_CODE
        )
        assert result.returncode == 1, result.stdout + result.stderr
        assert output == "stopped=true\n"  # the review still does not run on renders it could not check
        assert _calls(calls, "pr", "edit") == [["pr", "edit", "7", "--add-label", render_hash.RETRY_LABEL]]
        (created,) = _calls(calls, "label", "create")
        assert created[2] == render_hash.RETRY_LABEL
        # The description the other two places give that label, so whichever creates it first agrees.
        assert created[created.index("--description") + 1] == "AI review failed; watchdog re-dispatches once"
        # One read of the labels (is the PR parked, was it rescued), the label, and nothing else.
        assert len(_calls(calls, "pr", "view")) == 1 and len(calls) == 3
        assert render_hash.STOP_LABEL not in result.stdout
        assert "The PR carries ai-review-failed: the watchdog starts the review again once." in result.stdout

    FETCH = {"IS_REGEN": "false", "CAUSE": "fetch", "RETRY": "true", "KEEP_CODE": render_hash.UNVERIFIED_CODE}
    RERUN = "gh workflow run impl-review.yml -f pr_number=7"

    @pytest.mark.parametrize("labels", ["ai-render-unverified", "quality:72 ai-attempt-1 ai-render-unverified"])
    def test_a_failed_download_on_a_parked_pr_leaves_it_parked(self, tmp_path, labels):
        """The watchdog skips a parked PR before it looks for a failed review: the label would promise nothing."""
        result, calls, output = _stop(tmp_path, GH_LABELS=labels, **self.FETCH)
        assert result.returncode == 1, result.stdout + result.stderr
        assert output == "stopped=true\n"
        assert not _calls(calls, "pr", "edit") and not _calls(calls, "label", "create")
        assert render_hash.RETRY_LABEL not in result.stdout
        assert "the watchdog starts the review again" not in result.stdout
        expected = (
            "::error::The review of PR #7 stopped on the render hash (fetch): nothing was scored. The PR stays "
            f"parked (ai-render-unverified), and no workflow starts the review again: {self.RERUN}"
        )
        assert expected in result.stdout
        assert "regeneration=false cause=fetch: no review; the PR stays parked" in result.stdout

    def test_a_failed_download_on_a_rescued_pr_says_that_nothing_restarts_it(self, tmp_path):
        """The watchdog rescues a PR once in its life; after that it only reports the label."""
        result, calls, output = _stop(tmp_path, GH_LABELS="ai-review-rescued quality:72", **self.FETCH)
        assert result.returncode == 1, result.stdout + result.stderr
        assert output == "stopped=true\n"
        # Still the label of a failed review: the watchdog's report is how the PR gets seen.
        assert _calls(calls, "pr", "edit") == [["pr", "edit", "7", "--add-label", render_hash.RETRY_LABEL]]
        assert "the watchdog starts the review again once" not in result.stdout
        expected = (
            "The PR carries ai-review-failed: the watchdog has already rescued this PR once and only reports it "
            f"now; start the review by hand ({self.RERUN})."
        )
        assert expected in result.stdout

    def test_labels_that_cannot_be_read_count_as_neither(self, tmp_path):
        """Three attempts, then the label as before: a failed read must not hide the PR from the watchdog."""
        result, calls, output = _stop(tmp_path, GH_FAIL_VIEW="1", **self.FETCH)
        assert result.returncode == 1, result.stdout + result.stderr
        assert output == "stopped=true\n"
        assert len(_calls(calls, "pr", "view")) == 3
        assert result.stdout.count("::warning::gh pr view (labels) failed (attempt ") == 3
        assert _calls(calls, "pr", "edit") == [["pr", "edit", "7", "--add-label", render_hash.RETRY_LABEL]]
        assert "The PR carries ai-review-failed: the watchdog starts the review again once." in result.stdout

    @pytest.mark.parametrize(("cause", "code"), PARKING)
    def test_only_a_failed_download_reads_the_labels(self, tmp_path, cause, code):
        """Every other cause parks the PR whatever it carries, so a failing read cannot get in its way."""
        result, calls, _ = _stop(tmp_path, IS_REGEN="false", CAUSE=cause, KEEP_CODE=code, GH_FAIL_VIEW="1")
        assert result.returncode == 1 and not _calls(calls, "pr", "view")
        assert _calls(calls, "pr", "edit") == [["pr", "edit", "7", "--add-label", render_hash.STOP_LABEL]]

    @pytest.mark.parametrize(
        ("env", "code"),
        [
            ({"CAUSE": "mismatch", "KEEP_CODE": "render_mismatch"}, "render_mismatch"),
            ({"CAUSE": "missing", "KEEP_CODE": "render_unverified"}, "render_unverified"),
            # A failed download as well: the watchdog only flags a regeneration's failed review.
            ({"CAUSE": "fetch", "RETRY": "true", "KEEP_CODE": "render_unverified"}, "render_unverified"),
            # Never a code the gate does not know: it would judge a review that never ran.
            ({"CAUSE": "", "KEEP_CODE": ""}, "render_unverified"),
            ({"CAUSE": "missing", "KEEP_CODE": "merge"}, "render_unverified"),
        ],
        ids=["mismatch", "missing", "download-failed", "no-outputs", "foreign-code"],
    )
    def test_a_regeneration_asks_for_the_keep_and_calls_nothing(self, tmp_path, env, code):
        result, calls, output = _stop(tmp_path, IS_REGEN="true", **env)
        assert result.returncode == 0, result.stdout + result.stderr
        assert output == f"stopped=true\nkeep=true\ncode={code}\n"
        assert calls == []
        assert "regeneration=true" in result.stdout and f"({code})" in result.stdout

    @pytest.mark.parametrize(
        ("env", "label"),
        [({}, render_hash.STOP_LABEL), ({"CAUSE": "fetch", "RETRY": "true"}, render_hash.RETRY_LABEL)],
        ids=["parked", "retried"],
    )
    def test_a_label_that_cannot_be_added_fails_the_job_after_the_stop_is_written(self, tmp_path, env, label):
        """The review must stay stopped whatever the API does, so the output comes first."""
        result, calls, output = _stop(tmp_path, IS_REGEN="false", GH_FAIL_ADD_LABEL=label, **env)
        assert result.returncode == 1
        assert output == "stopped=true\n"
        assert len(_calls(calls, "pr", "edit")) == 3
        assert f"::error::{label} could not be added to PR #7" in result.stdout
        # Without the label the watchdog acts on the PR, and the message says so.
        assert "Case 2" in result.stdout and "add the label by hand" in result.stdout
        assert "::error::The review of PR #7 stopped" not in result.stdout

    def test_a_label_that_already_exists_is_fine(self, tmp_path):
        result, calls, output = _stop(tmp_path, IS_REGEN="false", GH_LABEL_CREATE_RC="1")
        assert output == "stopped=true\n"
        assert len(_calls(calls, "pr", "edit")) == 1 and "could not be added" not in result.stdout

    def test_no_step_and_no_workflow_acts_on_the_failed_run(self):
        """A first-generation stop ends the job as failed; nothing may turn that into a rescue."""
        after = _names()[_names().index(STOP) + 1 :]
        on_failure = [
            n for n in after if re.search(r"failure\(\)|always\(\)|cancelled\(\)", str(_step(REVIEW, n).get("if", "")))
        ]
        assert on_failure == [
            "Claude session summary",
            "Name the denied tool calls",
            "Restore the stored review",
            "Re-dispatch review after a post-score failure",
        ]
        # The first two need a review outcome, the last a review or a skipped one; the restore only resets the
        # workspace.
        for name in ("Claude session summary", "Name the denied tool calls"):
            assert (
                "steps.review.outcome == 'success' || steps.review.outcome == 'failure'" in _step(REVIEW, name)["if"]
            ), name
        rescue = _step(REVIEW, "Re-dispatch review after a post-score failure")["if"]
        assert "steps.review.conclusion == 'success'" in rescue and "render_stop" not in rescue
        # And no workflow starts on a finished review run.
        review_name = yaml.safe_load((WORKFLOWS / REVIEW).read_text(encoding="utf-8"))["name"]
        for path in WORKFLOWS.glob("*.yml"):
            workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
            triggers = workflow.get(True, workflow.get("on"))  # YAML reads a bare `on` as True
            watched = triggers.get("workflow_run", {}) if isinstance(triggers, dict) else {}
            assert review_name not in ((watched or {}).get("workflows") or []), path.name

    def test_the_first_line_of_the_script_writes_the_output(self):
        lines = [line.strip() for line in _code_only(str(_step(REVIEW, STOP)["run"])).splitlines() if line.strip()]
        assert lines[0] == 'echo "stopped=true" >> "$GITHUB_OUTPUT"'


@pytest.mark.usefixtures("both_shells")
class TestClearStep:
    """The label of an earlier stop goes once a later review's check reads `match`."""

    def _clear(self, tmp_path: Path, **env: str):
        return _run_step(str(_step(REVIEW, CLEAR)["run"]), tmp_path, tmp_path, PR_NUM="7", **env)

    def test_the_label_goes_when_it_is_there(self, tmp_path):
        result, calls = self._clear(tmp_path, GH_LABELS=f"quality:85 {render_hash.STOP_LABEL}")
        assert result.returncode == 0, result.stdout + result.stderr
        assert _calls(calls, "pr", "edit") == [["pr", "edit", "7", "--remove-label", render_hash.STOP_LABEL]]

    @pytest.mark.parametrize(
        ("env", "views", "edits"),
        [
            ({"GH_LABELS": "quality:85"}, 1, 0),
            ({"GH_FAIL_VIEW": "1"}, 3, 0),
            ({"GH_LABELS": "ai-render-unverified", "GH_FAIL_PR_REMOVE": "1"}, 1, 3),
        ],
        ids=["absent", "unreadable-labels", "remove-fails"],
    )
    def test_it_never_fails_the_review_and_tries_three_times(self, tmp_path, env, views, edits):
        """A label that stays on a reviewed PR hides it from every watchdog rescue, so one failed call is not the end."""
        result, calls = self._clear(tmp_path, **env)
        assert result.returncode == 0, result.stdout + result.stderr
        assert (len(_calls(calls, "pr", "view")), len(_calls(calls, "pr", "edit"))) == (views, edits)
        if views == 3 or edits == 3:
            assert "the watchdog keeps skipping the PR" in result.stdout

    def test_it_runs_only_after_a_check_that_reads_match(self):
        """Only a positive match unparks the PR.

        A check that was skipped (cloud auth) or crashed has no `status`
        output, and `missing` and `unreadable` have shown nothing about the
        renders, so the label of an earlier mismatch stays in all four cases.
        """
        names = _names()
        assert names[names.index("Verify both theme renders exist") + 1] == CLEAR
        assert names.index(STOP) < names.index(CLEAR) < names.index(RUN_REVIEW)
        step = _step(REVIEW, CLEAR)
        # No status function, so a failed verify (or any earlier failure) skips it as well.
        assert step["if"] == "steps.render_hash.outputs.status == 'match'"
        assert "continue-on-error" not in step

    @pytest.mark.parametrize(
        ("staged", "head", "extra", "status"),
        [
            ("print(1)\n", "print(1)\n", [], "match"),
            ("print(1)\n", "print(2)\n", [], "mismatch"),
            (None, "print(1)\n", [], "missing"),
            ("print(1)\n", "print(1)\n", ["--fetch-error=ServiceException: 503"], "unreadable"),
        ],
    )
    def test_the_check_writes_the_status_the_step_keys_on(self, tmp_path, monkeypatch, staged, head, extra, status):
        output = tmp_path / "output"
        monkeypatch.setenv("GITHUB_OUTPUT", str(output))
        monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
        hash_file, source = tmp_path / "render.sha256", tmp_path / "head.py"
        source.write_text(head, encoding="utf-8")
        if staged is not None:
            (tmp_path / "rendered.py").write_text(staged, encoding="utf-8")
            write = [
                "write",
                "--source",
                str(tmp_path / "rendered.py"),
                "--language",
                "python",
                "--out",
                str(hash_file),
            ]
            assert render_hash.main(write) == 0
        check = ["check", "--hash", str(hash_file), "--source", str(source), "--language", "python", "--head", "a" * 40]
        assert render_hash.main([*check, *extra]) == 0
        assert output.read_text(encoding="utf-8").splitlines()[0] == f"status={status}"


# --- the keep path of a stopped regeneration: gate, early verdict, verdict -----------------------

GATE_ENV = {
    **ENV,
    "SCORE": "",
    "PREV_STORED": "88",
    "PREV_RENDERS": "missing",
    "CONTEXT_OUTCOME": "success",
    "CHANGE_REQUEST_PRESENT": "false",
    "MODEL_ID": "n/a",
    "CRITERIA_VERSION": "n/a",
    "PROMPTS_TREE": "n/a",
    "PREV_MODEL": "n/a",
    "PREV_CRITERIA_VERSION": "n/a",
    "LANGUAGE": "python",
    "EXT": ".py",
    "REVIEW_SKIPPED": "",
    "ADAPT_ROUTE": "",
}


def _gate(tmp_path: Path, **env: str):
    """The "Regen gate" step in an empty directory: no review ran, so none of its files exist."""
    runner = tmp_path / "runner"
    (runner / "regen-tools").mkdir(parents=True, exist_ok=True)
    shutil.copy(TOOLS / "regen_gate.py", runner / "regen-tools" / "regen_gate.py")
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    output = tmp_path / "gate_output"
    output.unlink(missing_ok=True)
    result, _ = _run_step(
        str(_step(REVIEW, GATE)["run"]),
        work,
        tmp_path,
        RUNNER_TEMP=str(runner),
        GITHUB_OUTPUT=str(output),
        **{**GATE_ENV, **env},
    )
    outputs = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines() if "=" in line)
    return result, outputs, runner


# What the stop step hands the gate, and the reason the gate then gives.
KEEPS = [
    ("render_mismatch", "render_mismatch", "not made from the code at the PR head"),
    ("render_unverified", "render_unverified", "nothing ties the staged renders to the code at the PR head"),
    # A keep without a code the gate knows is unverified: it must never judge a review that did not run.
    ("", "render_unverified", "nothing ties the staged renders to the code at the PR head"),
]


@pytest.mark.usefixtures("both_shells")
class TestKeepPath:
    @pytest.mark.parametrize(("handed", "code", "reason"), KEEPS, ids=["mismatch", "unverified", "no-code"])
    def test_the_gate_keeps_without_any_review_file(self, tmp_path, handed, code, reason):
        result, outputs, runner = _gate(tmp_path, RENDER_KEEP="true", RENDER_STOP_CODE=handed)
        assert result.returncode == 0, result.stdout + result.stderr
        assert (outputs["verdict"], outputs["code"]) == ("keep", code)
        assert f" verdict=keep code={code} " in result.stdout and "script_crashed" not in result.stdout
        record = json.loads((runner / "anyplot-regen-record.json").read_text(encoding="utf-8"))
        assert (record["verdict"], record["code"], record["pr"]) == ("keep", code, 7)
        assert regen_gate.validate_record(record) == []
        assert record["adapt"]["review"] == "skipped"
        assert reason in (runner / "anyplot-regen-summary.md").read_text()

    @pytest.mark.parametrize("keep", ["", "false"])
    def test_without_the_stop_the_gate_gets_no_flag(self, tmp_path, keep):
        # A code alone does nothing: the flag follows the stop step's `keep`.
        result, outputs, _ = _gate(tmp_path, RENDER_KEEP=keep, RENDER_STOP_CODE="render_mismatch")
        assert result.returncode == 0, result.stdout + result.stderr
        assert outputs["code"] == "no_score"

    def test_the_early_verdict_marks_the_keep(self, tmp_path):
        env = {"PR_NUM": "7", "SCORE": "", "ATTEMPT_COUNT": "0", "IS_REGEN": "true", "GATE_VERDICT": "keep"}
        output = tmp_path / "output"
        result, calls = _run_step(
            str(_step(REVIEW, EARLY)["run"]), tmp_path, tmp_path, GITHUB_OUTPUT=str(output), **env
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert _calls(calls, "pr", "edit") == [["pr", "edit", "7", "--add-label", "regen:kept"]]
        assert output.read_text(encoding="utf-8") == "approved=false\n"

    def _verdict(self, tmp_path: Path, code: str = "render_mismatch", **env: str):
        """Gate, then the verdict step with what the gate left in $RUNNER_TEMP."""
        gate, outputs, runner = _gate(tmp_path, RENDER_KEEP="true", RENDER_STOP_CODE=code)
        assert gate.returncode == 0, gate.stdout + gate.stderr
        work = tmp_path / "work"
        result, calls = _run_step(
            str(_step(REVIEW, VERDICT_STEP)["run"]),
            work,
            tmp_path,
            RUNNER_TEMP=str(runner),
            **{
                **ENV,
                # What the stop step handed the gate; the verdict step reads it for its comment.
                "RENDER_STOP_CODE": code,
                "LANGUAGE": "python",
                "EXT": ".py",
                "SCORE": "",
                "ATTEMPT": "1",
                "ATTEMPT_COUNT": "0",
                "ISSUE_NUMBER": "",
                "REPOSITORY": "o/r",
                "RUN_ID": "1",
                "MODEL": "sonnet",
                "IS_REGEN": "true",
                "GATE_VERDICT": outputs["verdict"],
                "GATE_REASON": outputs["reason"],
                "GATE_CODE": outputs["code"],
                "PREV_STORED": "88",
                "MODEL_ID": "n/a",
                "WB_STATUS": "",
                "WB_PR": "",
                "WB_SCORE": "",
                "NOTHING_TO_REPAIR": "",
                "REVIEW_SKIPPED": "",
                "ADAPT_COUNTED": "",
                "ADAPT_OVERRULED": "",
                **env,
            },
        )
        return result, calls

    @pytest.mark.parametrize(
        ("code", "why"),
        [
            ("render_mismatch", "No review ran: the staged renders of this PR were not made from the code at its head"),
            (
                "render_unverified",
                "No review ran: nothing ties the staged renders of this PR to the code at its head, because the "
                "render hash is missing or could not be read, or the implementation at the head could not be read",
            ),
        ],
    )
    def test_the_verdict_step_closes_the_pr_and_says_why_no_review_ran(self, tmp_path, code, why):
        result, calls = self._verdict(tmp_path, code, RENDER_STOPPED="true")
        assert result.returncode == 0, result.stdout + result.stderr
        assert ["pr", "close", "7", "--delete-branch"] in calls
        assert not _calls(calls, "workflow", "run")  # no merge, no repair
        (comment,) = _calls(calls, "pr", "comment")
        body = Path(comment[-1]).read_text(encoding="utf-8")
        assert "## :leftwards_arrow_with_hook: Regeneration kept the live implementation" in body
        assert why in body
        assert "This PR is closed without merging" in body
        assert "compared this render" not in body and "(score " not in body
        assert f"**Stored review:** unchanged (the gate has no re-score of the live implementation: {code})." in body
        (marker,) = regen_gate.parse_record_markers(body)
        assert (marker["code"], marker["verdict"], marker["writeback"]) == (code, "keep", "no_rescore")

    @pytest.mark.parametrize(
        ("stop_code", "why"),
        [
            ("render_mismatch", "No review ran: the staged renders of this PR were not made from the code at its head"),
            ("render_unverified", "No review ran: nothing ties the staged renders of this PR to the code at its head"),
        ],
    )
    def test_the_reason_is_the_stops_own_and_not_the_gates(self, tmp_path, stop_code, why):
        """A gate that crashed keeps with another code; the comment must still say what the check found."""
        result, calls = self._verdict(
            tmp_path, stop_code, RENDER_STOPPED="true", GATE_CODE="script_crashed", GATE_REASON="the gate crashed"
        )
        assert result.returncode == 0, result.stdout + result.stderr
        (comment,) = _calls(calls, "pr", "comment")
        assert why in Path(comment[-1]).read_text(encoding="utf-8")

    def test_without_the_flag_the_comment_is_the_ordinary_keep(self, tmp_path):
        """The control: the same run as an ordinary keep after a review, whose write-back is missing."""
        result, calls = self._verdict(tmp_path, RENDER_STOPPED="", SCORE="85")
        assert result.returncode == 0, result.stdout + result.stderr
        (comment,) = _calls(calls, "pr", "comment")
        body = Path(comment[-1]).read_text(encoding="utf-8")
        assert "The regen gate compared this render (score 85) with the implementation on main" in body
        assert "No review ran" not in body and "the write-back failed" in body


# --- wiring --------------------------------------------------------------------------------------


class TestWiring:
    def test_the_stop_follows_the_check_and_keys_on_its_output(self):
        names = _names()
        assert names[names.index(CHECK) + 1] == STOP
        step = _step(REVIEW, STOP)
        assert (step["id"], step["if"]) == ("render_stop", "steps.render_hash.outputs.stop == 'true'")
        assert "continue-on-error" not in step
        assert step["env"]["IS_REGEN"] == "${{ steps.regen.outputs.is_regen }}"
        # What the check found: why, whether another run is worth it, and the gate's code.
        assert step["env"]["CAUSE"] == "${{ steps.render_hash.outputs.cause }}"
        assert step["env"]["RETRY"] == "${{ steps.render_hash.outputs.retry }}"
        assert step["env"]["KEEP_CODE"] == "${{ steps.render_hash.outputs.code }}"
        # Regeneration or not is known before the stop.
        assert names.index("Detect regeneration") < names.index(STOP)

    @pytest.mark.parametrize("name", SWITCHED_OFF)
    def test_a_stop_switches_off(self, name):
        names = _names()
        assert names.index(STOP) < names.index(name) < names.index(GATE)
        assert STOPPED in _step(REVIEW, name)["if"], name

    def test_nothing_else_between_the_stop_and_the_gate_reads_the_renders_or_reviews(self):
        """A step added there later has to decide: this list is every step that still runs after a stop."""
        names = _names()
        between = names[names.index(STOP) + 1 : names.index(GATE)]
        still_running = [n for n in between if STOPPED not in str(_step(REVIEW, n).get("if", ""))]
        review_keyed = [n for n in still_running if "steps.review." in str(_step(REVIEW, n).get("if", ""))]
        # The label's removal keys on a match of the check, and a stop is never a match.
        assert CLEAR in still_running
        still_running.remove(CLEAR)
        assert sorted(set(still_running) - set(review_keyed)) == [
            "Contract check (record-only)",
            "Download previous production renders (regen)",
            "Drawing route",
            "Record review start time",
            "Record rules version",
            "Restore the stored review",
            "Tile source check",
        ]

    @pytest.mark.parametrize("name", SWITCHED_ON)
    def test_the_keep_path_switches_on(self, name):
        """The whole condition: with `&&` in place of the last `||` a stopped regeneration would run nothing."""
        reviewed = (
            "(steps.review.conclusion == 'success' && steps.score.outputs.has_output == 'true')"
            " || steps.adapt.outputs.review_skipped == 'true'"
        )
        expected = f"{reviewed} || {KEEP}"
        if name == GATE:
            expected = f"steps.regen.outputs.is_regen == 'true' && ({expected})"
        assert _step(REVIEW, name)["if"] == expected, name

    def test_the_steps_get_what_they_read(self):
        """The step tests inject these values themselves, so the wiring is pinned here."""
        check = _step(REVIEW, CHECK)["env"]
        assert check["IS_REGEN"] == "${{ steps.regen.outputs.is_regen }}"
        # A wrong name here reads as an empty string: the check would then compare
        # another path, find no file, and stop every review.
        assert check["HEAD_SHA"] == "${{ steps.pr.outputs.head_sha }}"
        assert check["SPEC_ID"] == "${{ steps.pr.outputs.specification_id }}"
        assert check["LIBRARY"] == "${{ steps.pr.outputs.library }}"
        assert check["LANGUAGE"] == "${{ steps.lang.outputs.language }}"
        assert check["EXT"] == "${{ steps.lang.outputs.ext }}"
        verdict = _step(REVIEW, VERDICT_STEP)["env"]
        assert verdict["RENDER_STOPPED"] == "${{ steps.render_stop.outputs.keep }}"
        assert verdict["RENDER_STOP_CODE"] == "${{ steps.render_stop.outputs.code }}"
        assert verdict["GATE_CODE"] == "${{ steps.gate.outputs.code }}"
        for name in (CHECK, STOP, CLEAR):
            assert _step(REVIEW, name)["env"]["GH_TOKEN"] == "${{ secrets.GITHUB_TOKEN }}", name
            assert _step(REVIEW, name)["env"]["PR_NUM"] == "${{ steps.pr.outputs.pr_number }}", name

    def test_the_check_reads_the_file_the_review_reads(self):
        """The path and the names the check is run with, built from the step's own variables."""
        script = _code_only(str(_step(REVIEW, CHECK)["run"]))
        assert 'git show "${HEAD_SHA}:plots/${SPEC_ID}/implementations/${LANGUAGE}/${LIBRARY}${EXT}" > "$SRC"' in script
        assert '"gs://anyplot-images/staging/${SPEC_ID}/${LANGUAGE}/${LIBRARY}/render.sha256" "$HASH"' in script
        assert 'WORDING=(--spec-id "$SPEC_ID" --library "$LIBRARY" --pr-number "$PR_NUM")' in script
        assert '--head "$HEAD_SHA"' in script and '--language "$LANGUAGE"' in script

    def test_the_gate_still_needs_a_regeneration(self):
        assert _step(REVIEW, GATE)["if"].startswith("steps.regen.outputs.is_regen == 'true' && (")
        assert _step(REVIEW, GATE)["env"]["RENDER_KEEP"] == "${{ steps.render_stop.outputs.keep }}"
        assert _step(REVIEW, GATE)["env"]["RENDER_STOP_CODE"] == "${{ steps.render_stop.outputs.code }}"
        script = str(_step(REVIEW, GATE)["run"])
        decide = script.index('python3 "$RUNNER_TEMP/regen-tools/regen_gate.py" decide')
        assert script.index("FLAGS+=(--render-mismatch)") < script.index("FLAGS+=(--render-unverified)") < decide

    @pytest.mark.parametrize(
        "name",
        [
            "Update metadata and implementation header",
            "Write back the re-score (regen keep)",
            "Re-dispatch review after a post-score failure",
            "Stage regen pair",
            "Add quality score label",
            "Add carried quality score label",
            # Only the metadata step needs it, and its network call could fail the keep.
            "Install Python dependencies for metadata update",
        ],
    )
    def test_a_stop_never_reaches(self, name):
        """No header commit, no score, no stored review, and no second review of the same staging."""
        assert "render_stop" not in _step(REVIEW, name)["if"], name

    def test_only_the_stop_and_the_gate_steps_read_the_outputs(self):
        text = (WORKFLOWS / REVIEW).read_text(encoding="utf-8")
        # `stop` switches the stop step on, which reads `cause`, `retry` and `code`; `status`
        # switches on the removal of the label after a match.
        assert set(re.findall(r"steps\.render_hash\.outputs\.(\w+)", text)) == {
            "stop",
            "status",
            "cause",
            "retry",
            "code",
        }
        assert set(re.findall(r"steps\.render_stop\.outputs\.(\w+)", text)) == {"stopped", "keep", "code"}

    def test_the_names_agree_across_the_workflows_and_the_scripts(self):
        stop = _code_only(str(_step(REVIEW, STOP)["run"]))
        assert f'LABEL="{render_hash.STOP_LABEL}"' in stop and f'LABEL="{render_hash.RETRY_LABEL}"' in stop
        assert f'--remove-label "{render_hash.STOP_LABEL}"' in str(_step(REVIEW, CLEAR)["run"])
        for code in (render_hash.KEEP_CODE, render_hash.UNVERIFIED_CODE):
            assert code in regen_gate.REASON_CODES and code in regen_pick_pairs.RETURN_CODES
            assert code in stop
        # The label the watchdog re-runs is the one the review's other failure paths create.
        review = (WORKFLOWS / REVIEW).read_text(encoding="utf-8")
        assert f'gh label create "{render_hash.RETRY_LABEL}"' in review
        # No PR may still carry the label this one replaced.
        for path in WORKFLOWS.glob("*.yml"):
            assert "ai-render-mismatch" not in path.read_text(encoding="utf-8"), path.name

    def test_the_watchdog_skips_the_label_and_reports_it(self):
        script = str(_step("watchdog-stuck-jobs.yml", "Scan and dispatch")["run"])
        skip = script.index(f'grep -q " {render_hash.STOP_LABEL} "')
        # Up to the block's `continue`: a search for the closing `fi` would stop inside the label's name.
        block = script[skip : script.index("continue", skip) + len("continue")]
        assert "::warning::PR #$num: review stopped on the render hash" in block and block.endswith("continue")
        # Before every case that rescues: none of them may see the PR.
        assert skip < script.index("# Case 0:") < script.index("# Case 1:") < script.index("# Case 2:")

    # A PR as the watchdog's scan lists it, last touched long before the stale window.
    def _scan(self, tmp_path: Path, labels: str):
        prs = [
            own_pr(
                7,
                "implementation/spec-a/plotly",
                labels=[{"name": name} for name in labels.split()],
                updatedAt="2026-01-01T00:00:00Z",
            )
        ]
        stage_guard(tmp_path / "runner")
        return _run(
            _step("watchdog-stuck-jobs.yml", "Scan and dispatch")["run"],
            tmp_path,
            tmp_path,
            fake_gh=FAKE_GH_WATCHDOG,
            GH_REPO="owner/repo",
            STALE_HOURS="4",
            DRY_RUN="false",
            GH_PRS_JSON=json.dumps(prs),
            GH_FRESH_LABELS=labels,
        )

    # Each set of labels without the parking label is one the scan acts on.
    RESCUED_WITHOUT_THE_LABEL = ["ai-review-failed", "ai-rejected ai-attempt-1 quality:72", "quality:72"]

    @pytest.mark.parametrize("labels", RESCUED_WITHOUT_THE_LABEL)
    def test_the_scan_leaves_a_parked_pr_alone(self, tmp_path, labels):
        """Run, not read: a skip that lost its `continue` would still print the warning and then rescue the PR."""
        result, calls = self._scan(tmp_path, f"{labels} {render_hash.STOP_LABEL}")
        assert result.returncode == 0, result.stdout + result.stderr
        assert not _calls(calls, "workflow", "run") and not _calls(calls, "pr", "edit")
        assert "::warning::PR #7: review stopped on the render hash (ai-render-unverified)" in result.stdout

    @pytest.mark.parametrize("labels", RESCUED_WITHOUT_THE_LABEL)
    def test_the_same_pr_without_the_label_is_rescued(self, tmp_path, labels):
        """The control: these are PRs the scan dispatches for, so the test above shows the skip and not an idle scan."""
        result, calls = self._scan(tmp_path, labels)
        assert result.returncode == 0, result.stdout + result.stderr
        assert _calls(calls, "workflow", "run")

    def test_generating_the_pair_again_replaces_the_stopped_pr(self):
        """What the stop comment tells the reader: impl-generate deletes the pair's branch, which closes its PR."""
        script = str(_step("impl-generate.yml", "Create implementation branch")["run"])
        delete = 'git push origin --delete "$BRANCH"'
        assert script.index(delete) < script.index('git checkout -b "$BRANCH" origin/main')
        result = render_hash.Comparison(
            "mismatch", staged="a" * 64, head="b" * 64, form=render_hash.FORM_CODE, cause=render_hash.CAUSE_MISMATCH
        )
        text = render_hash.comment(result, "c" * 40, "", spec_id="spec-a", library="plotly")
        assert "replaces this PR's branch, which closes this PR, and opens a new one" in text
        assert "gh workflow run bulk-generate.yml -f specification_id=spec-a -f library=plotly" in text


def _references(workflow: dict[str, Any]) -> set[str]:
    return set(re.findall(r"steps\.([A-Za-z0-9_-]+)\.(?:outputs|outcome|conclusion)\b", yaml.safe_dump(workflow)))


@pytest.mark.parametrize(
    "filename", ["impl-review.yml", "impl-generate.yml", "impl-repair.yml", "watchdog-stuck-jobs.yml"]
)
def test_the_edited_workflows_parse_and_reference_only_steps_that_exist(filename):
    """Nothing runs these files before the merge, and a wrong step id only reads as an empty string."""
    workflow = yaml.safe_load((WORKFLOWS / filename).read_text(encoding="utf-8"))
    for job in workflow["jobs"].values():
        ids = {step["id"] for step in job.get("steps", []) if "id" in step}
        missing = _references({"job": job}) - ids
        assert not missing, f"{filename}: no step with id {sorted(missing)}"


@pytest.mark.parametrize(
    "filename", ["impl-review.yml", "impl-generate.yml", "impl-repair.yml", "watchdog-stuck-jobs.yml"]
)
def test_every_condition_of_the_edited_workflows_is_well_formed(filename):
    """A malformed `if:` fails the whole workflow file at load, which no local run shows.

    Not an expression parser: balanced parentheses, closed strings, and no
    operator at an end or doubled.
    """
    for condition in [str(s["if"]) for s in _steps(filename) if "if" in s]:
        bare = re.sub(r"'[^']*'", "''", condition)  # string literals hold no syntax
        assert "'" not in bare.replace("''", ""), condition
        assert bare.count("(") == bare.count(")"), condition
        assert not re.search(r"^\s*(&&|\|\|)|(&&|\|\||!|==|!=)\s*$", bare), condition
        # `cancelled()` is a call, so empty parentheses are fine.
        assert not re.search(r"(&&|\|\|)\s*(&&|\|\||\))|\(\s*(&&|\|\|)", bare), condition
