"""The deploy alarm (`tools/deploywatch`), against a GitHub that lives in this file.

`.github/workflows/deploy-watch.yml` runs only after a merge, and its alarm path
only after a deploy that failed, so nothing on a pull request ever executes it.
The stand-in below answers the REST calls the tool makes from a list of pushes
and a list of issues, and records what is written. What it cannot say is
whether the token may do any of it and whether GitHub sends the mail.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, urlsplit

import pytest
import yaml

from tools import deploywatch as dw
from tools.deploywatch import __main__ as cli


ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / ".github" / "workflows" / "deploy-watch.yml"
REPO = "owner/repo"
API, SITE, CHAT, RENDERER = dw.SERVICES
CLOUDBUILD_CONFIGS = {
    API: "api/cloudbuild.yaml",
    SITE: "app/cloudbuild.yaml",
    CHAT: "agents/cloudbuild.yaml",
    RENDERER: "agents/renderer/cloudbuild.yaml",
}

State = tuple[str, str | None]
SUCCESS: State = ("completed", "success")
FAILURE: State = ("completed", "failure")
NEUTRAL: State = ("completed", "neutral")
RUNNING: State = ("in_progress", None)


@dataclass
class Push:
    """One commit on main: its deploy checks, and the paths it touches (`None`: every path)."""

    checks: dict[str, State]
    touches: tuple[str, ...] | None = None


def push(states: Mapping[str, State | None] | None = None, touches: tuple[str, ...] | None = None) -> Push:
    """A push that Cloud Build answers `neutral` for every service not named; `None` is a check that never came."""
    answered = dict.fromkeys(dw.SERVICES, NEUTRAL) | dict(states or {})
    return Push({name: state for name, state in answered.items() if state is not None}, touches)


def all_live() -> Push:
    return push(dict.fromkeys(dw.SERVICES, SUCCESS))


def unseen() -> Push:
    """A commit that Cloud Build never looked at."""
    return push(dict.fromkeys(dw.SERVICES))


def check_run(name: str, state: State, url: str, app: str = dw.CHECK_APP) -> dict[str, Any]:
    ids = {"slug": app, "id": dw.CHECK_APP_ID if app == dw.CHECK_APP else 15368}
    return {"name": name, "status": state[0], "conclusion": state[1], "details_url": url, "app": ids}


class GitHub:
    """The REST calls the tool makes, answered from memory."""

    def __init__(self, *pushes: Push, issues: list[dict[str, Any]] | None = None) -> None:
        # Newest first, like GitHub.
        self.pushes = list(pushes)
        self.issues = issues or []
        self.comments: dict[int, list[str]] = {}
        # What other people wrote under every issue, before the tool's own comments.
        self.chatter: list[str] = []
        self.asked: list[str] = []
        self.failing_calls = 0
        # The next writing call of this method fails once, and the world does not change.
        self.failing_write: str | None = None
        # Builds that Cloud Build refuses to start have no id, and their checks all link to the same page.
        self.refuses_builds = False
        # Between two commits. GitHub's dates have no fraction of a second, so quick merges can share one.
        self.apart = timedelta(minutes=1)

    def number(self, position: int) -> int:
        """Counted from the oldest, so that a commit keeps its number when others land on top of it."""
        return len(self.pushes) - position

    def sha(self, position: int) -> str:
        return f"{self.number(position):07x}".ljust(40, "0")

    def build(self, position: int, name: str) -> str:
        if self.refuses_builds:
            return "https://builds.example/"
        return f"https://builds.example/{self.number(position)}/{name.split()[0]}"

    def _listed(self, position: int) -> dict[str, Any]:
        date = datetime(2027, 1, 1, tzinfo=UTC) + self.number(position) * self.apart
        committer = {"date": date.strftime("%Y-%m-%dT%H:%M:%SZ")}
        message = f"Commit {self.number(position)}\n\nbody"
        parents = [{"sha": self.sha(position + 1)}] if position + 1 < len(self.pushes) else []
        return {"sha": self.sha(position), "commit": {"message": message, "committer": committer}, "parents": parents}

    def __call__(self, path: str, *, method: str = "GET", body: dict[str, Any] | None = None) -> Any:
        if self.failing_calls:
            self.failing_calls -= 1
            raise cli.GitHubError(f"{method} {path}: simulated")
        if method == self.failing_write:
            self.failing_write = None
            raise cli.GitHubError(f"{method} {path}: simulated")
        url = urlsplit(path)
        query = {key: values[0] for key, values in parse_qs(url.query).items()}
        parts = url.path.removeprefix(f"repos/{REPO}/").split("/")
        self.asked.append(f"{method} {url.path}" + (f"?path={query['path']}" if "path" in query else ""))
        match method, *parts:
            case "GET", "commits":
                touching = [i for i, p in enumerate(self.pushes) if p.touches is None or query["path"] in p.touches]
                return [self._listed(i) for i in touching[: int(query["per_page"])]]
            case "GET", "commits", sha, "check-runs":
                position = len(self.pushes) - int(sha[:7], 16)
                # In front of the builds, as on a commit that main has rested on for days.
                runs = [check_run("Lint", FAILURE, "", "github-actions")] * 120
                runs += [check_run(n, s, self.build(position, n)) for n, s in self.pushes[position].checks.items()]
                if "app_id" in query:
                    runs = [r for r in runs if str(r["app"]["id"]) == query["app_id"]]
                return {"check_runs": runs[: int(query["per_page"])]}
            case "GET", "issues":
                return [
                    issue
                    for issue in self.issues
                    if issue["state"] == "open"
                    and issue["user"]["login"] == query["creator"]
                    and query["labels"] in issue["labels"]
                ]
            case "POST", "issues":
                assert body is not None
                issue = {**body, "number": 100 + len(self.issues), "state": "open", "user": {"login": cli.BOT}}
                self.issues.append(issue)
                return issue
            case "GET", "issues", number, "comments":
                # Oldest first, and GitHub sorts one issue's comments no other way.
                size, page = int(query.get("per_page", 30)), int(query.get("page", 1))
                written = [("somebody", text) for text in self.chatter]
                written += [(cli.BOT, text) for text in self.comments.get(int(number), [])]
                listed = written[(page - 1) * size : page * size]
                return [{"user": {"login": author}, "body": text} for author, text in listed]
            case "POST", "issues", number, "comments":
                assert body is not None
                self.comments.setdefault(int(number), []).append(body["body"])
                return {}
            case "PATCH", "issues", number:
                assert body is not None
                next(i for i in self.issues if i["number"] == int(number)).update(body)
                return {}
        raise AssertionError(f"the tool made a call this file does not know: {method} {path}")


class Clock:
    """Time that passes only while the tool sleeps, and lets a test change the world in between."""

    def __init__(self, on_sleep: Callable[[float], None] = lambda now: None) -> None:
        self.now = 0.0
        self._on_sleep = on_sleep

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        self._on_sleep(self.now)


@pytest.fixture(autouse=True)
def _run_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_RUN_ID", "42")


def states(github: GitHub) -> dict[str, dw.State]:
    main = cli.Main(github, REPO, "main")
    return {name: dw.judge(name, main.commits(name)).state for name in dw.SERVICES}


def run(github: GitHub, *flags: str) -> int:
    clock = Clock()
    return cli.main(["--repo", REPO, *flags], api=github, clock=clock, sleep=clock.sleep)


# --- which build decides -----------------------------------------------------


@pytest.mark.parametrize(
    ("pushes", "expected"),
    [
        ([SUCCESS], dw.State.LIVE),
        ([FAILURE], dw.State.FAILED),
        ([RUNNING, FAILURE], dw.State.RUNNING),
        ([("queued", None)], dw.State.RUNNING),
        # Every way a build ends without deploying, and a word GitHub may add later.
        ([("completed", "cancelled")], dw.State.FAILED),
        ([("completed", "timed_out")], dw.State.FAILED),
        ([("completed", "something_new")], dw.State.FAILED),
        # A commit that does not touch the service says nothing about it …
        ([NEUTRAL, SUCCESS], dw.State.LIVE),
        # … and above all does not heal a failed deploy below it.
        ([NEUTRAL, NEUTRAL, FAILURE], dw.State.FAILED),
        # A newer build decides, whatever became of the older one.
        ([SUCCESS, FAILURE], dw.State.LIVE),
        ([SUCCESS, ("completed", "cancelled")], dw.State.LIVE),
        ([FAILURE, SUCCESS], dw.State.FAILED),
        # A commit Cloud Build never looked at is not live, and a later merge that the trigger ignores does not
        # change that.
        ([None, SUCCESS], dw.State.NOT_STARTED),
        ([NEUTRAL, None, SUCCESS], dw.State.NOT_STARTED),
        ([SUCCESS, None, SUCCESS], dw.State.LIVE),
        # Nothing built in the whole window: an old deploy, not a failed one.
        ([NEUTRAL, NEUTRAL], dw.State.LIVE),
    ],
)
def test_the_newest_build_of_a_service_decides(pushes: list[State | None], expected: dw.State) -> None:
    assert states(GitHub(*(push({API: state}) for state in pushes)))[API] is expected


def test_each_service_is_judged_by_itself() -> None:
    found = states(GitHub(push({API: FAILURE}), push({CHAT: RUNNING}), all_live()))
    assert found == {API: dw.State.FAILED, SITE: dw.State.LIVE, CHAT: dw.State.RUNNING, RENDERER: dw.State.LIVE}


def test_a_check_of_the_same_name_from_another_app_is_not_a_deploy() -> None:
    payload = {"check_runs": [check_run(API, FAILURE, "", "github-actions"), check_run(API, SUCCESS, "")]}
    assert dw.checks_of(payload)[API].conclusion == "success"
    assert dw.checks_of({"check_runs": [check_run(API, FAILURE, "", "github-actions")]}) == {}


# --- finding it on a busy main -----------------------------------------------


def test_an_afternoon_of_plot_commits_does_not_hide_a_failed_deploy() -> None:
    plots = [push(touches=("plots",)) for _ in range(3 * cli.WINDOW)]
    github = GitHub(*plots, push({SITE: FAILURE}, touches=("app",)), all_live())
    assert states(github)[SITE] is dw.State.FAILED
    asked = [call for call in github.asked if call.endswith("/check-runs")]
    assert len(asked) == 2, "the checks of commits that deploy nothing were fetched"


def test_the_newest_commit_decides_whichever_of_the_paths_it_touches() -> None:
    # Each path has a list of its own, so the order has to come from the dates and not from the lists.
    older_by_first_path = push({API: FAILURE}, touches=(dw.SERVICES[API].paths[0],))
    newer_by_last_path = push({API: SUCCESS}, touches=(dw.SERVICES[API].paths[-1],))
    assert states(GitHub(newer_by_last_path, older_by_first_path))[API] is dw.State.LIVE
    assert states(GitHub(older_by_first_path, newer_by_last_path))[API] is dw.State.FAILED


def test_of_two_merges_in_the_same_second_the_later_one_decides(monkeypatch: pytest.MonkeyPatch) -> None:
    # A commit's id says nothing about its age, so the older one gets the higher id here.
    monkeypatch.setattr(GitHub, "sha", lambda self, position: f"{position + 1:07x}".ljust(40, "0"))
    github = GitHub(push({API: FAILURE}), push({API: SUCCESS}))
    github.apart = timedelta(0)
    (newest, older) = cli.Main(github, REPO, "main").commits(API)
    assert (newest.sha, older.sha) == (github.sha(0), github.sha(1))


def test_a_path_with_more_than_a_page_of_commits_leaves_no_gap() -> None:
    # A success just past the page of the busy path, and an old failure on a quiet one. Reading on below the page
    # would take the old failure for the newest build.
    busy, quiet = dw.SERVICES[API].paths[:2]
    pushes = [push(touches=(busy,)) for _ in range(cli.WINDOW)]
    pushes += [push({API: SUCCESS}, touches=(busy,)), push({API: FAILURE}, touches=(quiet,))]
    main = cli.Main(GitHub(*pushes), REPO, "main")
    verdict = dw.judge(API, main.commits(API))
    assert (verdict.state, verdict.commit) == (dw.State.LIVE, None)


# --- waiting -----------------------------------------------------------------


def _watch(github: GitHub, clock: Clock, minutes: float = 45) -> dict[str, dw.State]:
    main = cli.Main(github, REPO, "main")
    verdicts = cli.watch(main, wait_s=minutes * 60, clock=clock, sleep=clock.sleep)
    return dict(zip(dw.SERVICES, (v.state for v in verdicts), strict=True))


def test_it_waits_until_every_build_is_over() -> None:
    github = GitHub(unseen(), all_live())

    def world(now: float) -> None:
        github.pushes[0] = push({API: RUNNING if now < 180 else SUCCESS, RENDERER: RUNNING if now < 240 else FAILURE})

    clock = Clock(world)
    found = _watch(github, clock)
    assert (found[API], found[RENDERER]) == (dw.State.LIVE, dw.State.FAILED)
    assert clock.now == 240


def test_a_build_that_never_starts_is_given_up_after_the_grace_period() -> None:
    clock = Clock()
    assert set(_watch(GitHub(unseen(), all_live()), clock, _wait_minutes()).values()) == {dw.State.NOT_STARTED}
    assert clock.now == cli.START_GRACE_S < _wait_minutes() * 60


def test_a_build_that_starts_half_an_hour_late_is_no_alarm() -> None:
    # As on 2026-10-14, when three pushes in a row got their checks 27 to 34 minutes after the merge.
    github = GitHub(unseen(), all_live())

    def world(now: float) -> None:
        if now >= 34 * 60:
            github.pushes[0] = push({API: RUNNING if now < 40 * 60 else SUCCESS})

    assert set(_watch(github, Clock(world), _wait_minutes()).values()) == {dw.State.LIVE}


def test_a_build_that_never_ends_is_given_up_at_the_deadline() -> None:
    clock = Clock()
    assert _watch(GitHub(push({API: RUNNING}), all_live()), clock)[API] is dw.State.RUNNING
    assert clock.now == 45 * 60


def test_a_failed_call_is_asked_again_and_a_dead_line_is_not_a_verdict() -> None:
    github = GitHub(all_live())
    github.failing_calls = 3
    assert set(_watch(github, Clock()).values()) == {dw.State.LIVE}
    github.failing_calls = 10_000
    assert run(github, "--wait", "45", "--issue") == 2
    assert github.issues == [], "GitHub not answering was reported as a failed deploy"


def test_one_failed_call_when_the_wait_is_over_does_not_lose_the_alarm() -> None:
    github = GitHub(push({API: FAILURE, RENDERER: RUNNING}), all_live())

    def world(now: float) -> None:
        github.failing_calls = int(now == 45 * 60)

    clock = Clock(world)
    flags = ["--repo", REPO, "--wait", "45", "--issue"]
    assert cli.main(flags, api=github, clock=clock, sleep=clock.sleep) == 1
    assert len(github.issues) == 1


def test_a_failed_build_started_again_during_the_watch_is_no_alarm() -> None:
    github = GitHub(push({SITE: RUNNING}), push({API: FAILURE}), all_live())

    def world(now: float) -> None:
        github.pushes[0].checks[SITE] = RUNNING if now < 600 else SUCCESS
        github.pushes[1].checks[API] = FAILURE if now < 120 else RUNNING if now < 480 else SUCCESS

    clock = Clock(world)
    assert set(_watch(github, clock).values()) == {dw.State.LIVE}
    assert clock.now == 600


def test_a_look_costs_one_call_per_open_commit_and_none_for_a_finished_one() -> None:
    github = GitHub(push({API: RUNNING}), push({API: SUCCESS}), all_live())
    clock = Clock()
    _watch(github, clock)
    looks = clock.now / cli.POLL_S + 1
    # Every service walks over the newest commit, and it is still one call per look.
    assert github.asked.count(f"GET repos/{REPO}/commits/{github.sha(0)}/check-runs") == looks
    assert github.asked.count(f"GET repos/{REPO}/commits/{github.sha(1)}/check-runs") == 1
    # Services share paths, and each list is fetched once per run.
    lists = [call for call in github.asked if "?path=" in call]
    assert len(lists) == len(set(lists)) == len({path for s in dw.SERVICES.values() for path in s.paths})


def test_the_longest_watch_stays_well_inside_the_tokens_hourly_budget() -> None:
    # 1,000 calls for the whole repository, which the plot pipeline lives on as well. The worst case is a build
    # of each service hanging on a commit of its own until the end.
    github = GitHub(*(push({name: RUNNING}) for name in dw.SERVICES), all_live())
    assert run(github, "--wait", str(_wait_minutes())) == 1
    assert len(github.asked) / (_wait_minutes() / 60) < 300


# --- the issue ---------------------------------------------------------------


def test_a_failed_deploy_opens_one_issue_for_the_owner() -> None:
    github = GitHub(push({API: FAILURE}), all_live())
    assert run(github, "--wait", "45", "--issue") == 1
    (issue,) = github.issues
    assert issue["title"] == dw.ISSUE_TITLE
    # Both, because the repository has no watchers whom GitHub would mail otherwise.
    assert issue["assignees"] == ["owner"]
    assert issue["body"].startswith("@owner")
    assert github.build(0, API) in issue["body"]
    assert "**Site**" not in issue["body"], "a healthy service is named as if it had failed"
    assert f"https://github.com/{REPO}/actions/runs/42" in issue["body"]
    assert f"https://github.com/{REPO}/actions/workflows/{WORKFLOW.name}" in issue["body"]


def test_the_same_failed_build_is_reported_once_and_a_new_one_is_added() -> None:
    github = GitHub(push({API: FAILURE}), all_live())
    run(github, "--wait", "45", "--issue")
    # A merge on top that deploys nothing: still not live, so the run is red again, but nobody is mailed twice.
    github.pushes.insert(0, push())
    assert run(github, "--wait", "45", "--issue") == 1
    assert github.comments == {}
    # The attempted fix fails as well: a different build, so the issue hears of it.
    github.pushes.insert(0, push({API: FAILURE}))
    assert run(github, "--wait", "45", "--issue") == 1
    assert len(github.issues) == 1
    assert [github.build(0, API) in text for text in github.comments[100]] == [True]


def test_builds_that_cloud_build_refuses_are_told_apart_although_they_share_an_address() -> None:
    # As on c6cef414, whose renderer build was invalid: no id, and a link to the list of all builds.
    github = GitHub(push({RENDERER: FAILURE}), all_live())
    github.refuses_builds = True
    run(github, "--wait", "45", "--issue")
    for count, service in enumerate([API, RENDERER], start=1):
        github.pushes.insert(0, push({service: FAILURE}))
        for _ in range(2):
            assert run(github, "--wait", "45", "--issue") == 1
        assert len(github.comments[100]) == count


@pytest.mark.parametrize("before", [0, 99, 100, 250])
def test_other_peoples_comments_neither_hide_a_failure_nor_repeat_it(before: int) -> None:
    github = GitHub(push({API: FAILURE}), all_live())
    run(github, "--wait", "45", "--issue")
    github.pushes.insert(0, push({API: FAILURE}))
    # Somebody names the new build before the tool does.
    named = dw.describe(dw.judge(API, cli.Main(github, REPO, "main").commits(API)))
    assert github.build(0, API) in named
    github.chatter = ["me too"] * before + [named]
    for _ in range(2):
        assert run(github, "--wait", "45", "--issue") == 1
    assert [github.build(0, API) in text for text in github.comments[100]] == [True]


def test_a_build_that_never_started_and_one_that_hangs_are_alarms_too() -> None:
    github = GitHub(push({SITE: RUNNING, API: None}), all_live())
    assert run(github, "--wait", "45", "--issue") == 1
    body = github.issues[0]["body"]
    assert "has started no build" in body
    assert "still not finished" in body


def test_the_first_healthy_run_closes_the_issue() -> None:
    github = GitHub(push({API: FAILURE}), all_live())
    run(github, "--wait", "45", "--issue")
    github.pushes.insert(0, push({API: SUCCESS}))
    assert run(github, "--wait", "45", "--issue") == 0
    assert github.issues[0]["state"] == "closed"
    assert len(github.comments[100]) == 1
    # And a healthy run with nothing open writes nothing.
    before = len(github.asked)
    assert run(github, "--wait", "45", "--issue") == 0
    assert [call for call in github.asked[before:] if not call.startswith("GET")] == []


def test_an_alarm_is_not_called_off_without_a_build_to_show_for_it() -> None:
    github = GitHub(push({API: FAILURE}), all_live())
    run(github, "--wait", "45", "--issue")
    # So many merges that deploy nothing later that the failed build is no longer among the commits looked at.
    github.pushes = [push()] * cli.WINDOW + github.pushes
    assert run(github, "--wait", "45", "--issue") == 0
    assert github.issues[0]["state"] == "open"


def test_a_look_back_from_an_older_commit_does_not_call_off_mains_alarm() -> None:
    github = GitHub(push({API: FAILURE}), all_live())
    run(github, "--wait", "45", "--issue")
    github.pushes.pop(0)
    assert run(github, "--sha", "4cf9ba3", "--wait", "45", "--issue") == 0
    assert github.issues[0]["state"] == "open"


@pytest.mark.parametrize("method", ["POST", "PATCH"])
def test_one_bad_answer_neither_loses_an_alarm_nor_repeats_it(method: str) -> None:
    github = GitHub(push({API: FAILURE}), all_live())
    github.failing_write = method
    assert run(github, "--wait", "45", "--issue") == 1
    assert len(github.issues) == 1
    github.pushes[0] = push({API: SUCCESS})
    github.failing_write = method
    assert run(github, "--wait", "45", "--issue") == 0
    assert github.issues[0]["state"] == "closed"
    assert len(github.comments.get(100, [])) <= 1


def test_the_run_names_the_failed_build_even_if_no_issue_can_be_written(capsys: pytest.CaptureFixture[str]) -> None:
    github = GitHub(push({API: FAILURE}), all_live())

    def refuses_to_write(path: str, *, method: str = "GET", body: dict[str, Any] | None = None) -> Any:
        if method != "GET":
            raise cli.GitHubError("simulated")
        return github(path)

    clock = Clock()
    flags = ["--repo", REPO, "--wait", "45", "--issue"]
    assert cli.main(flags, api=refuses_to_write, clock=clock, sleep=clock.sleep) == 2
    assert f"::error::**API**: the [build]({github.build(0, API)})" in capsys.readouterr().err


def test_the_issue_is_only_kept_by_a_run_that_waits() -> None:
    # Without the wait a build still running is no failure, and the open issue would be closed over it.
    with pytest.raises(SystemExit):
        run(GitHub(push({API: RUNNING}), all_live()), "--issue")


def test_somebody_elses_issue_of_the_same_title_is_left_alone() -> None:
    # The repository is public: anyone can file an issue under any title.
    theirs = {
        "number": 7,
        "title": dw.ISSUE_TITLE,
        "body": "",
        "labels": [*cli.ISSUE_LABELS],
        "state": "open",
        "user": {"login": "somebody"},
    }
    github = GitHub(all_live(), issues=[theirs])
    assert run(github, "--wait", "45", "--issue") == 0
    assert theirs["state"] == "open"
    github.pushes.insert(0, push({API: FAILURE}))
    run(github, "--wait", "45", "--issue")
    assert len(github.issues) == 2


def test_the_daily_crawler_alarm_mails_the_owner_and_keeps_to_its_own_issue_as_well() -> None:
    text = (WORKFLOW.parent / "bot-serving-check.yml").read_text(encoding="utf-8")
    lookups = re.findall(r"^ +num=\$\((.*)$", text, re.MULTILINE)
    assert len(lookups) == 2, "one to raise the alarm, one to stand it down"
    own = f"&creator={quote(cli.BOT, safe='')}&labels={cli.ISSUE_LABELS[-1]}&"
    assert all(own in lookup for lookup in lookups), lookups
    created = re.search(r"gh issue create (?:.*\\\n)*.*", text)
    assert created is not None
    assert '--assignee "$GITHUB_REPOSITORY_OWNER"' in created[0]
    assert f"--label {cli.ISSUE_LABELS[-1]}" in created[0], "the next run would not find the issue again"


def test_without_the_flag_nothing_is_written() -> None:
    github = GitHub(push({API: FAILURE}), all_live())
    assert run(github) == 1
    assert [call for call in github.asked if not call.startswith("GET")] == []


def test_looking_once_at_a_running_build_is_no_alarm() -> None:
    assert run(GitHub(push({API: RUNNING}), all_live())) == 0


def test_a_commit_title_can_name_nobody() -> None:
    # GitHub mails whoever an issue names with an `@`, except inside a code span.
    commit = dw.Commit("a" * 40, "Bump `@types/node` for @someone", {})
    line = dw.describe(dw.Verdict("API", dw.State.NOT_STARTED, commit))
    assert re.sub(r"`[^`]*`", "", line).count("@") == 0


# --- the one function that leaves this process -------------------------------


@pytest.fixture
def gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    """Put a `gh` on the PATH that runs the given lines of bash."""

    def install(lines: str) -> None:
        stand_in = tmp_path / "gh"
        stand_in.write_text(f"#!/usr/bin/env bash\n{lines}\n", encoding="utf-8")
        stand_in.chmod(0o755)
        monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")

    return install


def test_a_call_hands_its_body_to_gh_on_stdin(gh: Callable[[str], None]) -> None:
    gh('printf \'{"asked": "%s", "sent": %s}\' "$*" "$(cat)"')
    answer = cli.gh_api("repos/o/r/issues", method="POST", body={"title": "a 'quoted' title"})
    assert answer == {"asked": "api --method POST repos/o/r/issues --input -", "sent": {"title": "a 'quoted' title"}}


@pytest.mark.parametrize("lines", ["echo 'HTTP 502' >&2; exit 1", "echo '<html>no json</html>'"])
def test_an_answer_that_is_none_is_githubs_error(gh: Callable[[str], None], lines: str) -> None:
    gh(lines)
    with pytest.raises(cli.GitHubError, match="GET repos/o/r/commits"):
        cli.gh_api("repos/o/r/commits")


# --- the paths and the workflow around it ------------------------------------


def _workflow() -> dict[Any, Any]:
    loaded: dict[Any, Any] = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return loaded


def _on() -> dict[str, Any]:
    # YAML 1.1 reads the bare word `on` as the boolean.
    on: dict[str, Any] = _workflow()[True]
    return on


def _job() -> dict[str, Any]:
    job: dict[str, Any] = _workflow()["jobs"]["watch"]
    return job


def _command() -> str:
    return str(_job()["steps"][-1]["run"])


def _wait_minutes() -> int:
    found = re.search(r"--wait (\d+)", _command())
    assert found is not None
    return int(found[1])


def test_every_watched_path_is_in_the_repository() -> None:
    # GitHub answers a path that does not exist with an empty list, so a folder that moved would take its
    # commits out of the watch without a word.
    missing = {path for s in dw.SERVICES.values() for path in s.paths if not (ROOT / path).exists()}
    assert missing == set()


def test_every_service_watches_the_folder_of_its_own_build() -> None:
    for name, config in CLOUDBUILD_CONFIGS.items():
        folder = Path(config).parent.as_posix()
        assert folder in dw.SERVICES[name].paths, name


def test_the_workflow_starts_with_every_path_a_service_is_built_from() -> None:
    def pattern(path: str) -> str:
        return f"{path}/**" if (ROOT / path).is_dir() else path

    wanted = {pattern(path) for s in dw.SERVICES.values() for path in s.paths}
    # A folder inside one that is listed needs no line of its own.
    covered = {p for p in wanted for q in wanted if p != q and q.endswith("/**") and p.startswith(q[:-2])}
    assert _on()["push"] == {"branches": ["main"], "paths": sorted(wanted - covered)}
    # A merge that skips CI by its message starts no push run, and only the clock looks at it.
    assert len(_on()["schedule"]) == 1


def test_the_workflow_runs_the_tool_for_main_and_from_main_alone() -> None:
    assert _job()["if"] == "github.ref == 'refs/heads/main'"
    assert re.fullmatch(r'python -m tools\.deploywatch --sha "\$SHA" --wait \d+ --issue', _command().strip())
    # A push and the clock have no inputs, and they are what has to work.
    assert _job()["steps"][-1]["env"]["SHA"] == "${{ inputs.sha || 'main' }}"
    # A run started from another branch does nothing, so it must not cancel the one that does.
    assert _workflow()["concurrency"]["group"] == "deploy-watch-${{ github.ref }}"


def test_the_job_outlives_the_wait_and_the_wait_outlives_every_build() -> None:
    # Cut off by its own timeout, the run would end red without having said why, and without an issue.
    # Cut off before the build is, it would call a build failed that is merely late, also one that started late.
    after_the_wait = (cli.LAST_LOOKS + cli.ISSUE_TRIES - 1) * cli.POLL_S / 60
    assert _job()["timeout-minutes"] >= _wait_minutes() + after_the_wait + 2
    for name, config in CLOUDBUILD_CONFIGS.items():
        longest = yaml.safe_load((ROOT / config).read_text(encoding="utf-8"))["timeout"]
        assert _wait_minutes() * 60 >= cli.START_GRACE_S + int(longest.removesuffix("s")), name


def test_the_token_can_read_checks_and_write_issues_and_no_more() -> None:
    assert _workflow()["permissions"] == {"contents": "read", "checks": "read", "issues": "write"}
    assert "permissions" not in _job()
