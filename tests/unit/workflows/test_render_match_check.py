"""render-match-check.yml: two looks at the live pictures, and one alarm issue.

The steps run here under bash with a fake `python3` (the check, whose exit codes and files the test picks), a fake
`git`, `gh` and `sleep` on PATH. What the check itself finds is `tests/unit/automation/scripts/test_render_match.py`.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from automation.scripts import render_match


WORKFLOW = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "render-match-check.yml"
COMPARE = "Compare every live picture with its code"
ALARM = "Raise the alarm"
CLEAR = "Stand the alarm down"

# Each call of the check takes the next exit code of $CODES, writes --out, and writes $REPORT_TEXT to --report.
FAKE_PYTHON = r"""#!/bin/bash
printf 'python3 %s\n' "$*" >> "$LOG"
script="$1"; shift
[ "$script" = automation/scripts/render_match.py ] || exit 2
while [ $# -gt 0 ]; do
  case "$1" in
    --out) echo '{}' > "$2"; shift 2 ;;
    --recheck) [ -f "$2" ] || exit 2; shift 2 ;;
    --report) printf '%s' "$REPORT_TEXT" > "$2"; shift 2 ;;
    *) exit 2 ;;
  esac
done
n=$(cat "$LOG.n" 2>/dev/null || echo 1)
echo $((n + 1)) > "$LOG.n"
exit "$(echo "$CODES" | cut -d' ' -f"$n")"
"""
FAKE_LOGGED = r"""#!/bin/bash
printf '%s %s\n' "$(basename "$0")" "$*" >> "$LOG"
"""
# The lookup of the open issue prints $OPEN_ISSUE; a body from stdin lands in $LOG.body.
FAKE_GH = r"""#!/bin/bash
printf 'gh %s\n' "$*" >> "$LOG"
case "$2" in
  repos/o/r/issues*) printf '%s\n' "$OPEN_ISSUE" ;;
  create | comment) case "$*" in *"--body-file -"*) cat > "$LOG.body" ;; esac ;;
esac
"""


def _workflow() -> dict[Any, Any]:
    return dict(yaml.safe_load(WORKFLOW.read_text(encoding="utf-8")))


def _steps() -> dict[str, dict[str, Any]]:
    return {step["name"]: step for step in _workflow()["jobs"]["render-match"]["steps"]}


class Runner:
    def __init__(self, tmp: Path) -> None:
        self.temp, self.log, self.bin = tmp / "temp", tmp / "log", tmp / "bin"
        self.temp.mkdir()
        self.bin.mkdir()
        fakes = {"python3": FAKE_PYTHON, "gh": FAKE_GH, "git": FAKE_LOGGED, "sleep": FAKE_LOGGED}
        for name, body in fakes.items():
            (self.bin / name).write_text(body, encoding="utf-8")
            (self.bin / name).chmod(0o755)

    def run(self, name: str, **env: str) -> subprocess.CompletedProcess[str]:
        script = _steps()[name]["run"]
        assert "${{" not in script
        values = {
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "LOG": str(self.log),
            "RUNNER_TEMP": str(self.temp),
            "REF": "refs/heads/main",
            "RUN_URL": "https://github.com/o/r/actions/runs/1",
            "GH_REPO": "o/r",
            "GITHUB_REPOSITORY_OWNER": "o",
            "ALARM_TITLE": _steps()[ALARM]["env"]["ALARM_TITLE"],
            "REPORT_TEXT": "",
            "CODES": "0",
            "OPEN_ISSUE": "",
            **env,
        }
        command = ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script]
        return subprocess.run(command, env=values, capture_output=True, text=True)

    def calls(self) -> list[str]:
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []

    def body(self) -> str:
        return Path(f"{self.log}.body").read_text(encoding="utf-8")


@pytest.fixture
def runner(tmp_path: Path) -> Runner:
    return Runner(tmp_path)


def test_a_clean_first_look_is_the_result(runner: Runner) -> None:
    assert runner.run(COMPARE).returncode == 0
    (call,) = runner.calls()
    assert call == f"python3 automation/scripts/render_match.py --out {runner.temp}/render-match-first.json"
    assert (runner.temp / "render-match.json").exists()


UNREAD, BROKEN = str(render_match.EXIT_UNREAD), str(render_match.EXIT_BROKEN)


@pytest.mark.parametrize("first", [UNREAD, BROKEN])
@pytest.mark.parametrize("second", ["0", UNREAD, BROKEN])
def test_suspects_get_a_second_look_on_a_fresh_checkout_and_it_decides(runner: Runner, first: str, second: str) -> None:
    result = runner.run(COMPARE, CODES=f"{first} {second}")
    assert result.returncode == int(second)
    _, *rest = runner.calls()
    script, temp = "python3 automation/scripts/render_match.py", runner.temp
    assert rest == [
        "sleep 900",
        "git fetch -q --depth 1 origin refs/heads/main",
        "git checkout -q --detach FETCH_HEAD",
        f"{script} --out {temp}/render-match.json --recheck {temp}/render-match-first.json --report {temp}/render-match.md",
    ]


@pytest.mark.parametrize("code", ["1", "2"], ids=["a crash", "a usage error"])
def test_a_check_that_cannot_run_fails_at_once(runner: Runner, code: str) -> None:
    assert runner.run(COMPARE, CODES=code).returncode == int(code)
    assert len(runner.calls()) == 1


def test_the_alarm_opens_one_issue_with_the_pairs(runner: Runner) -> None:
    (runner.temp / "render-match.md").write_text("1 of 3 live plots\n\n- `bar-basic/python/bokeh`\n", encoding="utf-8")
    assert runner.run(ALARM).returncode == 0
    create = [call for call in runner.calls() if call.startswith("gh issue create")]
    title = "Live pictures do not match their code"
    # Assigned, or nobody is mailed: the repository has no watchers.
    assert create == [f"gh issue create --title {title} --label bug --label infrastructure --assignee o --body-file -"]
    body = runner.body()
    assert "https://github.com/o/r/actions/runs/1" in body and "- `bar-basic/python/bokeh`" in body
    assert "This issue closes itself on the next clean run." in body


def test_an_open_alarm_gets_a_comment_instead_of_a_second_issue(runner: Runner) -> None:
    (runner.temp / "render-match.md").write_text("1 of 3 live plots\n", encoding="utf-8")
    assert runner.run(ALARM, OPEN_ISSUE="77").returncode == 0
    assert runner.calls()[-1] == "gh issue comment 77 --body-file -"
    assert "1 of 3 live plots" in runner.body()


@pytest.mark.parametrize("report", [None, ""])
def test_a_check_without_a_report_says_that_it_could_not_finish(runner: Runner, report: str | None) -> None:
    if report is not None:
        (runner.temp / "render-match.md").write_text(report, encoding="utf-8")
    assert runner.run(ALARM).returncode == 0
    # The first look may have found broken pairs before the second one died, so it must not deny any.
    assert "could not finish, or it could not read every picture, so this text names no pair" in runner.body()
    assert "impl-generate" not in runner.body() and "Before you run" not in runner.body()


def test_a_clean_run_closes_the_open_alarm_and_only_then(runner: Runner) -> None:
    assert runner.run(CLEAR).returncode == 0
    assert not [call for call in runner.calls() if "close" in call or "comment" in call]
    assert runner.run(CLEAR, OPEN_ISSUE="77").returncode == 0
    assert runner.calls()[-1] == "gh issue close 77"


def test_only_the_default_branch_touches_the_issue() -> None:
    guard = "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)"
    steps = _steps()
    assert steps[ALARM]["if"] == f"failure() && {guard}"
    assert steps[CLEAR]["if"] == f"success() && {guard}"
    assert steps[ALARM]["env"]["ALARM_TITLE"] == steps[CLEAR]["env"]["ALARM_TITLE"]


@pytest.mark.parametrize("name", [ALARM, CLEAR])
def test_only_the_workflows_own_open_issue_with_the_alarms_title_is_touched(name: str) -> None:
    """The repository is public, and a stranger's issue under the title is assigned to nobody."""
    step = _steps()[name]
    assert "/issues?state=open&creator=github-actions%5Bbot%5D&labels=infrastructure&" in step["run"]
    assert "select(.title == env.ALARM_TITLE)" in step["run"]
    assert {"GH_TOKEN", "GH_REPO"} <= step["env"].keys()


def test_a_lost_upload_neither_raises_nor_keeps_the_alarm() -> None:
    step = _steps()["Keep the result"]
    assert step["if"] == "always()"  # the issue refers to it exactly when the comparison failed
    assert step["continue-on-error"] is True


def test_the_script_runs_on_the_repositorys_python_and_the_second_look_on_the_branch_tip() -> None:
    names = list(_steps())
    assert names.index("Set up Python") < names.index(COMPARE)
    assert _steps()["Set up Python"]["with"] == {"python-version-file": ".python-version"}
    assert _steps()[COMPARE]["env"]["REF"] == "${{ github.ref }}"


def test_the_check_has_no_login_and_only_the_issue_right() -> None:
    workflow = _workflow()
    assert workflow["permissions"] == {"contents": "read", "issues": "write"}
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "google-github-actions" not in text
    assert text.count("secrets.") == text.count("secrets.GITHUB_TOKEN")


def test_the_comparisons_limit_is_below_the_jobs() -> None:
    """A job that runs into its own limit counts as cancelled, and `failure()` would not raise the alarm."""
    job = _workflow()["jobs"]["render-match"]
    assert 15 < _steps()[COMPARE]["timeout-minutes"] < job["timeout-minutes"]
