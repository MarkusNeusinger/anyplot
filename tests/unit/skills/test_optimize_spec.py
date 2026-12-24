"""The regeneration script of the optimize-spec skill: what it dispatches, what it refuses, what it reports.

Each test runs the script as a process with a stand-in for `gh` first on the PATH, so nothing leaves this machine.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / ".claude" / "skills" / "optimize-spec" / "regenerate.sh"

GH = """#!/usr/bin/env bash
# The script's own filter, the last argument, runs over the canned JSON as `gh --jq` would.
case "$1 $2" in
  "workflow run") printf '%s\\n' "$*" >> "$GH_LOG"; [ -z "${GH_DISPATCH_FAILS:-}" ] ;;
  "pr list") jq -r "${!#}" <<< "${GH_PRS:-[]}" ;;
  "run list") jq -r "${!#}" <<< "${GH_RUNS:-[]}" ;;
esac
"""


def _pull(number: int, library: str, state: str, label: str, spec: str = "funnel-basic") -> dict[str, object]:
    return {
        "number": number,
        "state": state,
        "headRefName": f"implementation/{spec}/{library}",
        "labels": [{"name": label}],
    }


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """A check directory with the requests of two libraries, and the stand-in for `gh`."""
    requests = tmp_path / "requests"
    requests.mkdir()
    for library in ("d3", "pygal"):
        (requests / f"{library}.txt").write_text(f"Fix the {library} legend; keep the data.\n", encoding="utf-8")
    gh = tmp_path / "bin" / "gh"
    gh.parent.mkdir()
    gh.write_text(GH, encoding="utf-8")
    gh.chmod(0o755)
    return tmp_path


def _run(workspace: Path, *libraries: str, **settings: str) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "PATH": f"{workspace / 'bin'}{os.pathsep}{os.environ['PATH']}",
        "GH_LOG": str(workspace / "gh.log"),
        "STAGGER": "0",
        "POLL": "0",
        **settings,
    }
    command = ["bash", str(SCRIPT), str(workspace), "funnel-basic", *libraries]
    return subprocess.run(command, env=env, capture_output=True, text=True, timeout=30)


def _dispatched(workspace: Path) -> list[str]:
    log = workspace / "gh.log"
    return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


def test_each_library_is_dispatched_with_its_own_request(workspace: Path) -> None:
    pulls = [
        _pull(7, "d3", "CLOSED", "regen:kept"),
        _pull(9, "d3", "MERGED", "regen:improved"),
        _pull(8, "pygal", "CLOSED", "regen:kept"),
        _pull(11, "d3", "MERGED", "regen:improved", spec="funnel-basic-flow"),
    ]
    result = _run(workspace, "d3", "pygal", GH_PRS=json.dumps(pulls))

    assert result.returncode == 0, result.stderr
    first, second = _dispatched(workspace)
    assert "specification_id=funnel-basic" in first
    assert "library=d3" in first and "Fix the d3 legend; keep the data." in first
    assert "library=pygal" in second and "Fix the pygal legend; keep the data." in second
    assert " d3 #9 MERGED [regen:improved]" in result.stdout
    assert " pygal #8 CLOSED [regen:kept]" in result.stdout
    assert result.stdout.rstrip().endswith("all settled")


@pytest.mark.parametrize("content", [None, " \n\n"])
def test_a_missing_or_blank_request_stops_before_the_first_dispatch(workspace: Path, content: str | None) -> None:
    if content is not None:
        (workspace / "requests" / "muix.txt").write_text(content, encoding="utf-8")
    result = _run(workspace, "d3", "muix")

    assert result.returncode == 2
    assert "no request for muix" in result.stderr
    assert _dispatched(workspace) == []


def test_a_library_is_not_dispatched_twice(workspace: Path) -> None:
    pulls = json.dumps([_pull(7, "d3", "CLOSED", "regen:kept")])
    _run(workspace, "d3", GH_PRS=pulls)
    again = _run(workspace, "d3", GH_PRS=pulls)

    assert again.returncode == 1
    assert "skip d3: dispatched before" in again.stdout
    assert len(_dispatched(workspace)) == 1


def test_a_failed_dispatch_is_reported_and_can_be_repeated(workspace: Path) -> None:
    result = _run(workspace, "d3", GH_DISPATCH_FAILS="1")

    assert result.returncode == 1
    assert "dispatch failed: d3" in result.stdout
    assert (workspace / "regenerations.txt").read_text(encoding="utf-8") == ""


def test_a_failed_generate_run_settles_the_library(workspace: Path) -> None:
    runs = [
        {"databaseId": 98, "conclusion": "failure", "displayTitle": "Generate: pygal for funnel-basic"},
        {"databaseId": 99, "conclusion": "failure", "displayTitle": "Generate: d3 for funnel-basic"},
    ]
    result = _run(workspace, "d3", GH_RUNS=json.dumps(runs))

    assert result.returncode == 0
    assert "d3 generate failure 99" in result.stdout


def test_the_wait_ends_after_its_limit(workspace: Path) -> None:
    result = _run(workspace, "d3", MINUTES="0")

    assert result.returncode == 3
    assert "not settled after 0 minutes: d3" in result.stdout
