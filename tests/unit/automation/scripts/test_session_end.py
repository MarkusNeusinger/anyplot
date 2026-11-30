"""How a generation session ended: the facts of the checkout and of the action's execution file."""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from automation.scripts import session_end
from tests.unit.workflows.test_pipeline_retry_gaps import _step, _steps


SCRIPT = Path(session_end.__file__)
IMPL = "plots/spec-a/implementations/python/plotly.py"
BRANCH = "implementation/spec-a/plotly"
ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    **{f"GIT_{who}_{what}": "t@t" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")},
}


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=ENV)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """The job's checkout before the session: the fresh branch on main, with a live implementation."""
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True, env=ENV)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True, env=ENV)
    _git(work, "checkout", "-q", "-b", "main")
    (work / IMPL).parent.mkdir(parents=True)
    (work / IMPL).write_text("import plotly\n", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "live")
    _git(work, "push", "-q", "-u", "origin", "main")
    _git(work, "checkout", "-q", "-b", BRANCH, "origin/main")
    return work


def _run(repo: Path, execution: object = None, impl: str = IMPL) -> dict[str, str]:
    path = repo.parent / "execution.json"
    if execution is not None:
        path.write_text(execution if isinstance(execution, str) else json.dumps(execution), encoding="utf-8")
    argv = ["--base", "origin/main", "--branch", BRANCH, "--impl", impl, "--execution-file", str(path)]
    with contextlib.chdir(repo), contextlib.redirect_stdout(io.StringIO()) as out:
        assert session_end.main(argv) == 0
    lines = out.getvalue().splitlines()
    assert len(lines) == 1 and lines[0].startswith("session-end pushed=")
    found = dict(re.findall(r'(\w+)=("[^"]*"|\S+)', lines[0]))
    return {key: value.strip('"') for key, value in found.items()}


def _change(repo: Path) -> None:
    (repo / IMPL).write_text("import plotly  # better\n", encoding="utf-8")


def test_a_session_that_changed_nothing(repo):
    facts = _run(repo)
    assert (facts["pushed"], facts["commits"], facts["file"], facts["renders"]) == ("no", "0", "unchanged", "none")


def test_a_session_that_stopped_before_the_commit(repo):
    _change(repo)
    (repo / IMPL).with_name("plot-light.png").write_bytes(b"png")
    facts = _run(repo)
    assert (facts["pushed"], facts["commits"], facts["file"], facts["renders"]) == ("no", "0", "changed", "light")


def test_a_session_whose_push_failed(repo):
    _change(repo)
    _git(repo, "commit", "-q", "-a", "-m", "feat")
    facts = _run(repo)
    assert (facts["pushed"], facts["commits"], facts["file"]) == ("no", "1", "changed")


def test_a_session_that_pushed(repo):
    _change(repo)
    _git(repo, "commit", "-q", "-a", "-m", "feat")
    _git(repo, "push", "-q", "-u", "origin", BRANCH)
    for theme in ("light", "dark"):
        (repo / IMPL).with_name(f"plot-{theme}.png").write_bytes(b"png")
    facts = _run(repo)
    assert (facts["pushed"], facts["commits"], facts["renders"]) == ("yes", "1", "light,dark")


def test_a_branch_an_earlier_run_left_is_no_push(repo):
    _git(repo, "push", "-q", "-u", "origin", BRANCH)
    _change(repo)
    _git(repo, "commit", "-q", "-a", "-m", "feat")
    assert _run(repo)["pushed"] == "no"


def test_a_first_generation_and_a_missing_file(repo):
    other = "plots/spec-a/implementations/python/bokeh.py"
    assert _run(repo, impl=other)["file"] == "missing"
    (repo / other).write_text("import bokeh\n", encoding="utf-8")
    assert _run(repo, impl=other)["file"] == "new"


SESSION = [
    {"type": "system", "subtype": "init"},
    {"type": "assistant", "message": {"content": [{"type": "text", "text": "I read the prompt."}]}},
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {}}]}},
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {}}]}},
    {"type": "user", "message": {"content": [{"type": "tool_result", "content": "secret output"}]}},
    {"type": "result", "num_turns": 10, "result": "No defect is listed, so I left the file."},
]


def test_the_sessions_own_words(repo):
    facts = _run(repo, SESSION)
    assert (facts["turns"], facts["last_tool"]) == ("10", "Bash")
    assert facts["end"] == "No defect is listed, so I left the file."


@pytest.mark.parametrize(
    "execution",
    [{"messages": SESSION}, "\n".join(json.dumps(m) for m in SESSION) + "\n\nnot a message\n"],
    ids=["wrapper", "jsonl"],
)
def test_the_other_formats_the_repository_reads(repo, execution):
    facts = _run(repo, execution)
    assert (facts["turns"], facts["last_tool"]) == ("10", "Bash")
    assert facts["end"] == "No defect is listed, so I left the file."


def test_without_a_result_text_the_last_text_counts(repo):
    facts = _run(repo, [*SESSION[:-1], {"type": "result", "num_turns": 10}])
    assert (facts["turns"], facts["end"]) == ("10", "I read the prompt.")


def test_no_tool_output_reaches_the_line(repo):
    assert "secret" not in json.dumps(_run(repo, SESSION))


@pytest.mark.parametrize(
    "words",
    [
        "done\n::error::forged\n##[error]forged",
        "x\r::set-output name=a::b",
        'a " quote and % percent',
        "‮bidi \x1b[31mred\x07",
        "::add-mask::x" * 200,
    ],
)
def test_its_words_stay_one_plain_line(repo, words):
    """The text is the model's, and the line goes into a public log."""
    end = _run(repo, [{"type": "result", "num_turns": 1, "result": words}])["end"]
    assert len(end) <= session_end.END_LIMIT
    assert re.fullmatch(r"[A-Za-z0-9 .,;()/_'+=?-]+", end)


def test_the_last_words_are_kept_when_the_text_is_long(repo):
    facts = _run(repo, [{"type": "result", "num_turns": 1, "result": "x" * 5000 + " and so I stopped."}])
    assert facts["end"].endswith("and so I stopped.")


@pytest.mark.parametrize(
    "execution",
    [
        "",
        "not json",
        "[]",
        "{}",
        "null",
        '[1, "a", null]',
        json.dumps([{"type": "assistant", "message": "text"}, {"type": "result", "num_turns": True, "result": 5}]),
        json.dumps([{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": 7}]}}]),
        "[" * 100_000,
    ],
)
def test_a_file_that_says_nothing_never_fails_the_step(repo, execution):
    facts = _run(repo, execution)
    assert (facts["turns"], facts["last_tool"], facts["end"]) == ("n/a", "n/a", "n/a")


def test_no_execution_file_at_all(repo):
    assert _run(repo)["turns"] == "n/a"


def test_outside_a_repository_it_still_exits_0(tmp_path):
    argv = ["--base", "origin/main", "--branch", BRANCH, "--impl", IMPL]
    result = subprocess.run([sys.executable, "-I", str(SCRIPT), *argv], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout.startswith("session-end pushed=no commits=n/a file=missing renders=none turns=n/a")


# --- the workflow ------------------------------------------------------------------------------------


def test_the_step_runs_before_the_one_that_fails_and_can_break_nothing():
    names = [s.get("name") for s in _steps("impl-generate.yml")]
    at = names.index("Say how the session ended")
    assert names[at + 1] == "Create library metadata file"
    assert names.index("Stop when Claude stopped the session") < at
    step = _step("impl-generate.yml", "Say how the session ended")
    assert step["continue-on-error"] is True and step["timeout-minutes"] <= 5
    # Also after "Stop when Claude stopped the session" failed the job, but not where no session ran.
    assert step["if"].startswith("${{ !cancelled() && steps.inputs.outputs.source_ref == '' && ")
    assert "(steps.claude.outcome == 'success' || steps.claude.outcome == 'failure')" in step["if"]
    # The session can change the workspace's copy, and no token is there for it to take.
    assert 'git show "$GITHUB_SHA:automation/scripts/session_end.py" > "$RUNNER_TEMP/session_end.py"' in step["run"]
    assert 'python3 -I "$RUNNER_TEMP/session_end.py"' in step["run"]
    assert not any("TOKEN" in key or "secrets." in str(value) for key, value in step["env"].items())
    assert "GITHUB_OUTPUT" not in step["run"] and "GITHUB_ENV" not in step["run"]


def test_the_step_as_it_stands(repo, tmp_path):
    """Run the workflow's own lines: the script comes from the commit, not from the workspace."""
    script = repo / "automation" / "scripts" / SCRIPT.name
    script.parent.mkdir(parents=True)
    script.write_bytes(SCRIPT.read_bytes())
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "tools")
    sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    script.write_text("print('the session was here')\n", encoding="utf-8")
    runner = tmp_path / "runner"
    runner.mkdir()
    run = subprocess.run(
        ["bash", "-e", "-o", "pipefail", "-c", _step("impl-generate.yml", "Say how the session ended")["run"]],
        cwd=repo,
        env={
            **ENV,
            "GITHUB_SHA": sha,
            "RUNNER_TEMP": str(runner),
            "EXECUTION_FILE": "",
            "SPEC_ID": "spec-a",
            "LANGUAGE": "python",
            "LIBRARY": "plotly",
            "EXT": ".py",
            "BRANCH": BRANCH,
        },
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.startswith("session-end pushed=no commits=1 file=unchanged") and "was here" not in run.stdout
