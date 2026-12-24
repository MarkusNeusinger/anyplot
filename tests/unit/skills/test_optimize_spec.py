"""The regeneration script of the optimize-spec skill: what it dispatches, what it refuses, when it calls a picture final.

Each test runs the script as a process with a stand-in for `gh` first on the PATH, so nothing leaves this machine.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from core.constants import SUPPORTED_LIBRARIES


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / ".claude" / "skills" / "optimize-spec" / "regenerate.sh"

GH = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$GH_LOG"
case "$*" in
  "workflow run "*) [ -z "${GH_DISPATCH_FAILS:-}" ] ;;
  *) [ -z "${GH_LIST_FAILS:-}" ] || { echo "$GH_LIST_FAILS" >&2; exit 1; } ;;&
  "run list --workflow=impl-merge.yml "*) echo "${GH_MERGES:-[]}" ;;
  "run list --workflow=impl-generate.yml "*) echo "${GH_RUNS:-[]}" ;;
  "pr list "*) echo "${GH_PULLS:-[]}" ;;
esac
"""


def _at(minute: int) -> str:
    """A time after every dispatch of these tests; the script compares the times GitHub gives as text."""
    return f"2999-01-01T00:{minute:02d}:00Z"


def _run(
    number: int, minute: int, conclusion: str = "success", library: str = "d3", spec: str = "funnel-basic"
) -> dict[str, object]:
    return {
        "databaseId": number,
        "status": "completed" if conclusion else "in_progress",
        "conclusion": conclusion,
        "displayTitle": f"Generate: {library} for {spec}",
        "createdAt": _at(minute),
    }


def _pull(
    number: int, minute: int, state: str, label: str = "regen", library: str = "d3", spec: str = "funnel-basic"
) -> dict[str, object]:
    return {
        "number": number,
        "state": state,
        "headRefName": f"implementation/{spec}/{library}",
        "labels": [{"name": label}],
        "createdAt": _at(minute),
    }


def _merge(number: int, conclusion: str = "success") -> dict[str, object]:
    return {
        "status": "completed" if conclusion else "in_progress",
        "conclusion": conclusion,
        "displayTitle": f"Merge: PR #{number}",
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


def _regenerate(
    workspace: Path,
    *libraries: str,
    runs: list[dict[str, object]] | None = None,
    pulls: list[dict[str, object]] | None = None,
    merges: list[dict[str, object]] | None = None,
    **settings: str,
) -> subprocess.CompletedProcess[str]:
    """One pass of the script: it looks once and then reports what is still open."""
    env = {
        **os.environ,
        "PATH": f"{workspace / 'bin'}{os.pathsep}{os.environ['PATH']}",
        "GH_LOG": str(workspace / "gh.log"),
        "GH_RUNS": json.dumps(runs or []),
        "GH_PULLS": json.dumps(pulls or []),
        "GH_MERGES": json.dumps(merges or []),
        "STAGGER": "0",
        "MINUTES": "0",
        **settings,
    }
    command = ["bash", str(SCRIPT), str(workspace), "funnel-basic", *libraries]
    return subprocess.run(command, env=env, capture_output=True, text=True, timeout=30)


def _calls(workspace: Path, start: str) -> list[str]:
    log = workspace / "gh.log"
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return [line for line in lines if line.startswith(start)]


def test_each_library_is_dispatched_with_its_own_request(workspace: Path) -> None:
    result = _regenerate(
        workspace,
        "d3",
        "pygal",
        runs=[_run(100, 1), _run(101, 2, library="pygal")],
        pulls=[_pull(7, 5, "MERGED", "regen:improved"), _pull(8, 6, "CLOSED", "regen:kept", library="pygal")],
        merges=[_merge(7)],
    )

    assert result.returncode == 0, result.stdout + result.stderr
    first, second = _calls(workspace, "workflow run")
    assert first.startswith("workflow run impl-generate.yml --ref main ")
    assert "specification_id=funnel-basic" in first
    assert "library=d3" in first and "Fix the d3 legend; keep the data." in first
    assert "library=pygal" in second and "Fix the pygal legend; keep the data." in second
    assert " d3 #7 MERGED [regen:improved]" in result.stdout
    assert " pygal #8 CLOSED [regen:kept]" in result.stdout
    assert result.stdout.rstrip().endswith("all settled")


def test_the_lists_reach_back_to_the_first_dispatch(workspace: Path) -> None:
    (workspace / "regenerations.txt").write_text("2026-12-01T10:00:00Z d3\n", encoding="utf-8")
    _regenerate(workspace, "d3", "pygal")

    for listing in _calls(workspace, "run list"):
        assert "--created >=2026-12-01T10:00:00Z" in listing
    (pulls,) = _calls(workspace, "pr list")
    assert "--state all" in pulls and "created:>=2026-12-01T10:00:00Z funnel-basic" in pulls


@pytest.mark.parametrize("content", [None, " \n\n"])
def test_a_missing_or_blank_request_stops_before_the_first_dispatch(workspace: Path, content: str | None) -> None:
    if content is not None:
        (workspace / "requests" / "muix.txt").write_text(content, encoding="utf-8")
    result = _regenerate(workspace, "d3", "muix")

    assert result.returncode == 2
    assert "no request for muix" in result.stderr
    assert _calls(workspace, "workflow run") == []


def test_the_same_command_goes_on_waiting_without_a_second_dispatch(workspace: Path) -> None:
    cut_off = _regenerate(workspace, "d3", runs=[_run(100, 1, "")])
    again = _regenerate(workspace, "d3", runs=[_run(100, 1)], pulls=[_pull(7, 5, "CLOSED", "regen:kept")])

    assert cut_off.returncode == 3
    assert "not settled after 0 minutes: d3" in cut_off.stdout
    assert again.returncode == 0
    assert "skip d3: dispatched before" in again.stdout and " d3 #7 CLOSED [regen:kept]" in again.stdout
    assert len(_calls(workspace, "workflow run")) == 1


def test_a_failed_dispatch_is_reported_and_can_be_repeated(workspace: Path) -> None:
    result = _regenerate(workspace, "d3", GH_DISPATCH_FAILS="1")

    assert result.returncode == 1
    assert "dispatch failed: d3" in result.stdout
    assert (workspace / "regenerations.txt").read_text(encoding="utf-8") == ""


@pytest.mark.parametrize(
    ("runs", "pulls", "merges"),
    [
        pytest.param([], [], [], id="run not listed yet"),
        pytest.param([_run(100, 1)], [_pull(7, 5, "OPEN")], [], id="review running"),
        pytest.param([_run(101, 9, ""), _run(100, 1, "failure")], [], [], id="retry after a failed run"),
        pytest.param(
            [_run(101, 9, ""), _run(100, 1, "failure")],
            [_pull(7, 5, "CLOSED")],
            [],
            id="retry that closed the pull request",
        ),
        pytest.param([_run(100, 1)], [_pull(7, 5, "MERGED")], [_merge(7, "")], id="merge run still running"),
        pytest.param([_run(100, 1)], [_pull(7, 5, "MERGED")], [_merge(77)], id="merge run not listed yet"),
        pytest.param(
            [_run(100, 1), _run(101, 9, "")], [_pull(7, 5, "MERGED")], [_merge(7)], id="follow-up being generated"
        ),
        pytest.param(
            [_run(100, 1), _run(101, 9)],
            [_pull(7, 5, "MERGED"), _pull(9, 14, "OPEN")],
            [_merge(7)],
            id="follow-up under review",
        ),
        pytest.param(
            [_run(100, 1, spec="funnel-basic-flow")],
            [_pull(7, 5, "CLOSED", "regen:kept", spec="funnel-basic-flow")],
            [],
            id="another spec whose name begins the same",
        ),
    ],
)
def test_a_picture_is_not_final_while_something_is_under_way(
    workspace: Path, runs: list[dict[str, object]], pulls: list[dict[str, object]], merges: list[dict[str, object]]
) -> None:
    result = _regenerate(workspace, "d3", runs=runs, pulls=pulls, merges=merges)

    assert result.returncode == 3, result.stdout
    assert "not settled after 0 minutes: d3" in result.stdout


@pytest.mark.parametrize(
    ("runs", "pulls", "merges", "outcome"),
    [
        pytest.param([_run(100, 1, "failure")], [], [], "generate failure 100", id="last run failed"),
        pytest.param(
            [_run(100, 1), _run(101, 9)],
            [_pull(9, 14, "CLOSED", "regen:kept"), _pull(7, 5, "MERGED", "regen:improved")],
            [_merge(7)],
            "#7 MERGED [regen:improved], then #9 CLOSED [regen:kept]",
            id="follow-up kept the merged picture",
        ),
        pytest.param(
            [_run(100, 1), _run(101, 9, "failure")],
            [_pull(7, 5, "MERGED", "regen:improved")],
            [_merge(7)],
            "#7 MERGED [regen:improved], then generate failure 101",
            id="follow-up failed",
        ),
        pytest.param(
            [_run(100, 1)],
            [_pull(7, 5, "MERGED", "regen:improved")],
            [_merge(7, "failure")],
            "#7 MERGED [regen:improved], but its merge run failed",
            id="merge run failed after the merge",
        ),
    ],
)
def test_the_final_line_tells_the_whole_story(
    workspace: Path,
    runs: list[dict[str, object]],
    pulls: list[dict[str, object]],
    merges: list[dict[str, object]],
    outcome: str,
) -> None:
    result = _regenerate(workspace, "d3", runs=runs, pulls=pulls, merges=merges)

    assert result.returncode == 0, result.stdout + result.stderr
    assert f" d3 {outcome}" in result.stdout


def test_a_list_longer_than_one_argument_is_read(workspace: Path) -> None:
    listing = workspace / "runs.json"
    others = [_run(1000 + number, 0, library="muix") for number in range(1000)]
    listing.write_text(json.dumps([*others, _run(100, 1, "failure")]), encoding="utf-8")
    assert listing.stat().st_size > 128 * 1024
    gh = workspace / "bin" / "gh"
    gh.write_text(GH.replace('echo "${GH_RUNS:-[]}"', f'cat "{listing}"'), encoding="utf-8")
    result = _regenerate(workspace, "d3")

    assert result.returncode == 0, result.stdout + result.stderr
    assert " d3 generate failure 100" in result.stdout


def test_the_script_and_the_registry_name_the_same_libraries() -> None:
    source = (SCRIPT.parent / "optimize_spec.js").read_text(encoding="utf-8")
    listed = source.split("const LIBRARIES = [", 1)[1].split("]", 1)[0]

    assert sorted(re.findall(r"'([a-z0-9]+)'", listed)) == sorted(SUPPORTED_LIBRARIES)


def test_an_unreadable_github_is_named_and_settles_nothing(workspace: Path) -> None:
    result = _regenerate(workspace, "d3", GH_LIST_FAILS="HTTP 401: Bad credentials")

    assert result.returncode == 3
    assert "gh can't be read, trying again: HTTP 401: Bad credentials" in result.stdout
    assert "not settled after 0 minutes: d3 (gh: HTTP 401: Bad credentials)" in result.stdout
