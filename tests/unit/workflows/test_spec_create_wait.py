"""The step of spec-create's merge job that waits for the merge, run for real with a fake `gh`.

GitHub turns auto-merge off by itself, for example when another merge lands at the same moment. The step asks for it
again, and these tests hold the limits of that retry: only for the verified head, only while the pull request targets
main, never past the deadline, and never without reading the state again afterwards.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml


REPO_ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "spec-create.yml"
HEAD = "a" * 40
# `pr view` plays the listed states one by one and then repeats the last; every call is logged as one JSON line.
FAKE_GH = """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
log = Path(os.environ["GH_LOG"])
seen = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
with log.open("a") as f:
    f.write(json.dumps(args) + "\\n")
if args[:2] == ["pr", "view"]:
    views = json.loads(os.environ["GH_VIEWS"])
    asked = args[args.index("--json") + 1].split(",")
    view = views[min(sum(call[:2] == ["pr", "view"] for call in seen), len(views) - 1)]
    print(json.dumps({key: view[key] for key in asked}))
"""


def _view(**change: object) -> dict[str, object]:
    return {
        "state": "OPEN",
        "headRefOid": HEAD,
        "baseRefName": "main",
        "mergeStateStatus": "CLEAN",
        "reviewDecision": "",
        "autoMergeRequest": {"mergeMethod": "SQUASH"},
        "mergeCommit": None,
    } | change


OFF = _view(autoMergeRequest=None)
MERGED = _view(state="MERGED", autoMergeRequest=None, mergeCommit={"oid": "b" * 40})


class Wait:
    """One run of the step: its exit code, its outputs, the failure text and the `gh` calls."""

    def __init__(self, tmp: Path, views: list[dict[str, object]], *, minutes_over: bool = False) -> None:
        jobs = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]
        steps = [step for job in jobs.values() for step in job["steps"]]
        script = next(step["run"] for step in steps if step.get("name") == "Wait for the merge to land")
        assert "SECONDS + 900" in script
        if minutes_over:
            script = script.replace("SECONDS + 900", "SECONDS + 0")
        tools = tmp / "bin"
        tools.mkdir()
        for name, text in {"gh": FAKE_GH, "sleep": "#!/bin/sh\nexit 0\n"}.items():
            (tools / name).write_text(text, encoding="utf-8")
            (tools / name).chmod(0o755)
        output, log = tmp / "output", tmp / "gh.log"
        output.touch()
        env = {
            "PATH": f"{tools}:{os.environ['PATH']}",
            "GH_LOG": str(log),
            "GH_VIEWS": json.dumps(views),
            "GITHUB_OUTPUT": str(output),
            "RUNNER_TEMP": str(tmp),
            "PR_NUMBER": "7",
            "HEAD_SHA": HEAD,
            "ALREADY_MERGED": "false",
            "REPOSITORY": "owner/repo",
        }
        result = subprocess.run(["bash", "-e", "-c", script], env=env, capture_output=True, text=True, timeout=60)
        self.code = result.returncode
        self.merged = output.read_text(encoding="utf-8") == "merged=true\n"
        failure = tmp / "merge-failure.txt"
        self.failure = failure.read_text(encoding="utf-8") if failure.exists() else ""
        calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.retries = [call for call in calls if "--auto" in call]
        self.disabled = any("--disable-auto" in call for call in calls)


def test_a_lost_auto_merge_is_asked_for_again_at_the_verified_head(tmp_path: Path) -> None:
    run = Wait(tmp_path, [_view(), OFF, _view(), MERGED])

    assert (run.code, run.merged) == (0, True)
    assert len(run.retries) == 1
    assert run.retries[0][run.retries[0].index("--match-head-commit") + 1] == HEAD
    assert not run.disabled


def test_a_retry_that_merges_at_once_still_reports_the_merge(tmp_path: Path) -> None:
    run = Wait(tmp_path, [OFF, MERGED])

    assert (run.code, run.merged, len(run.retries)) == (0, True, 1)


def test_the_retry_gives_up_after_three_reads(tmp_path: Path) -> None:
    run = Wait(tmp_path, [OFF])

    assert (run.code, run.merged, len(run.retries)) == (1, False, 2)
    assert "is open with auto-merge off" in run.failure


@pytest.mark.parametrize("state", [OFF, MERGED], ids=["open", "merged"])
def test_another_base_is_refused_without_a_retry(tmp_path: Path, state: dict[str, object]) -> None:
    run = Wait(tmp_path, [_view(), state | {"baseRefName": "other"}])

    assert (run.code, run.merged, run.retries) == (1, False, [])
    assert run.disabled
    assert "now targets other instead of main" in run.failure


def test_a_moved_head_is_refused_without_a_retry(tmp_path: Path) -> None:
    run = Wait(tmp_path, [OFF | {"headRefOid": "c" * 40}])

    assert (run.code, run.merged, run.retries, run.disabled) == (1, False, [], True)


def test_nothing_is_asked_for_after_the_deadline(tmp_path: Path) -> None:
    run = Wait(tmp_path, [OFF, MERGED], minutes_over=True)

    assert (run.code, run.merged, run.retries, run.disabled) == (1, False, [], True)
    assert "did not merge within 15 minutes" in run.failure
