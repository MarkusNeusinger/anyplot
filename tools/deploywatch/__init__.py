"""Says out loud when a merge to main did not reach production.

Cloud Build deploys four services on a push to main and reports each build as a
check run on the commit (`deploy-api (anyplot)` and so on). Nothing carried a
red one any further: on 2026-12-22 the app deploy of 4cf9ba3 failed, and the
only trace was a cross beside a commit that nobody had a reason to open.
`.github/workflows/deploy-watch.yml` runs this module after every push to main
that a deploy trigger looks at, and once a day; it waits for the builds and keeps
ONE issue with a fixed title, opened and assigned to the owner by a failed deploy
and closed by the first run that finds all four services deployed.

It judges the STATE of each service, not the build of one commit, because the
two are not the same thing here:

- A path filter answers `neutral` for a service the commit does not touch, so an
  app commit on top of a failed API deploy would otherwise read as fine.
- Two merges a minute apart queue (`scripts/cloudbuild-wait-turn.sh`), and the
  later one brings the earlier one's code along. The newest commit that has a
  build for the service decides; what became of the ones before it no longer
  matters.

The plot pipeline puts a hundred commits on main in an afternoon, so walking
back through main from its tip would not find the last build of a service. Each
service is looked up by the paths its trigger builds from (`SERVICES`) instead.

The sibling repo kurrentschrift runs the same tool for its two services; its main
is short enough to walk. This file is the pure half (commits and check runs in,
verdict and text out); `__main__.py` does the waiting and the calls to GitHub.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum


ISSUE_TITLE = "A deploy to production failed"

# The GitHub app that owns the check runs. A name alone could be taken by any
# workflow in the repository. The id is what GitHub filters by, and the filter is
# needed: scheduled workflows add their own runs to the commit main rests on, and
# the builds end up on page two.
CHECK_APP = "google-cloud-build"
CHECK_APP_ID = 10529


@dataclass(frozen=True)
class Service:
    """One deploy trigger: what the alarm calls its service, and what it builds from."""

    label: str
    paths: tuple[str, ...]


# Check-run name -> service. Cloud Build makes the name from the trigger's name
# and the project id, so renaming a trigger lands here.
#
# The paths are the trigger's included files as GitHub's commit list wants them, a
# folder or a file without a glob. The filters themselves live in Cloud Build
# (read 2027-01-01): a path added there has to be added here and to the `paths:` of
# deploy-watch.yml, or a build that only this path starts is not watched. What a
# trigger ignores (`agents/evals/**`, the READMEs) needs no entry, because it
# answers `neutral`. Left out: `specs/**` of deploy-api, a folder that is gone.
SERVICES: Mapping[str, Service] = {
    "deploy-api (anyplot)": Service("API", ("api", "core", "pyproject.toml", "uv.lock")),
    "deploy-app (anyplot)": Service("Site", ("app",)),
    "deploy-agents (anyplot)": Service(
        "Chat",
        (
            "agents",
            "core",
            "prompts/library",
            "prompts/default-style-guide.md",
            "prompts/quality-criteria.md",
            "prompts/workflow-prompts/impl-repair-claude.md",
            "prompts/workflow-prompts/ai-quality-review.md",
            "pyproject.toml",
            "uv.lock",
            "README.md",
            ".dockerignore",
        ),
    ),
    "deploy-renderer (anyplot)": Service(
        "Chat renderer",
        (
            "agents/renderer",
            "agents/__init__.py",
            "agents/anyplot/render/harness.py",
            "agents/anyplot/render/convert.py",
            "agents/anyplot/render/text_probe.R",
            "agents/anyplot/render/text_probe.jl",
            "core/__init__.py",
            "core/service_logs.py",
            "automation/js-render",
            "pyproject.toml",
            "uv.lock",
            "README.md",
            ".dockerignore",
            "Project.toml",
            "Manifest.toml",
            "package.json",
            "package-lock.json",
        ),
    ),
}

# `neutral` is Cloud Build's answer when the trigger's path filter does not
# match: nothing was built, so the service still runs what an older commit put
# there.
NOT_BUILT = frozenset({"neutral", "skipped"})


class State(Enum):
    """Where one service stands, seen from the newest commit on main."""

    LIVE = "live"
    RUNNING = "running"
    NOT_STARTED = "not started"
    FAILED = "failed"


# States that can still turn into a deploy by themselves, so the watch waits.
OPEN_STATES = frozenset({State.RUNNING, State.NOT_STARTED})


@dataclass(frozen=True)
class Check:
    """One Cloud Build check run on a commit."""

    name: str
    status: str
    conclusion: str | None
    url: str


@dataclass(frozen=True)
class Commit:
    """A commit on main with the Cloud Build checks it carries."""

    sha: str
    title: str
    checks: Mapping[str, Check]


@dataclass(frozen=True)
class Verdict:
    """What the newest build of one service came to."""

    service: str
    state: State
    commit: Commit | None = None
    check: Check | None = None


def checks_of(payload: Mapping[str, object]) -> dict[str, Check]:
    """The deploy checks in one answer of `GET /repos/…/commits/{sha}/check-runs`."""
    found: dict[str, Check] = {}
    runs = payload.get("check_runs")
    for run in runs if isinstance(runs, list) else []:
        if (run.get("app") or {}).get("slug") == CHECK_APP and run["name"] in SERVICES:
            found[run["name"]] = Check(
                name=run["name"],
                status=run["status"],
                conclusion=run.get("conclusion"),
                url=run.get("details_url") or run.get("html_url") or "",
            )
    return found


def settled(checks: Mapping[str, Check]) -> bool:
    """Whether asking about a commit again can only give the same answer.

    True once every deploy check is there and none is running or failed. A failed
    one is not the last word: it can be started again while the watch still waits
    for another service.
    """
    final = {"success", *NOT_BUILT}
    return all(name in checks and checks[name].conclusion in final for name in SERVICES)


def judge(name: str, commits: Iterable[Commit]) -> Verdict:
    """Where the service behind check `name` stands; `commits` are the ones that touch its paths, newest first.

    Reads no further than the commit that decides, so a caller may hand in a
    generator that fetches each commit's checks on demand.
    """
    service = SERVICES[name].label
    for commit in commits:
        check = commit.checks.get(name)
        if check is None:
            # Every commit on main is a push of its own (squash merges only), so
            # each has a check, `neutral` at least, unless its message carries
            # `[skip ci]`. One without was not looked at or not yet, and a later
            # merge that the trigger ignores does not bring it live.
            return Verdict(service, State.NOT_STARTED, commit)
        if check.status != "completed":
            return Verdict(service, State.RUNNING, commit, check)
        if check.conclusion == "success":
            return Verdict(service, State.LIVE, commit, check)
        if check.conclusion not in NOT_BUILT:
            return Verdict(service, State.FAILED, commit, check)
    # Not one build in the whole window. That is no reason for an alarm, and no
    # proof of a deploy either: `commit` stays empty, so that a caller does not
    # call off an alarm on the strength of it.
    return Verdict(service, State.LIVE)


def describe(verdict: Verdict) -> str:
    """One verdict as one line of markdown, with the link that shows more."""
    commit, check = verdict.commit, verdict.check
    if commit is None:
        return f"**{verdict.service}**: no build among the recent commits"
    # In a code span, because GitHub notifies whoever an issue names with an `@`
    # and a dependency bump's title may well read "Bump @types/node".
    where = f"`{commit.sha[:7]} {commit.title.replace('`', '')}`"
    if check is None:
        return f"**{verdict.service}**: Cloud Build has started no build for {where}"
    build = f"[build]({check.url}) of {where}"
    match verdict.state:
        case State.LIVE:
            return f"**{verdict.service}**: the {build} succeeded"
        case State.RUNNING:
            return f"**{verdict.service}**: the {build} is still not finished"
        case _:
            return f"**{verdict.service}**: the {build} ended with `{check.conclusion}`"


def alarm_text(verdicts: Sequence[Verdict], *, owner: str, run_url: str) -> str:
    """The issue's text: what did not go live, and what to do about it."""
    lines = "\n".join(f"- {describe(v)}" for v in verdicts if v.state is not State.LIVE)
    return f"""@{owner}, production may not be running what main holds:

{lines}

What to do:

1. Open the build's log and find the step that failed. Traffic moves in the step `promote`: if the build stopped before it, visitors still get the previous version.
2. If the failure was a passing one, press **Retry** in the build, but only while no newer build of the same service has deployed or is waiting: a retry puts the code of its own commit live. Otherwise fix it in a new pull request.
3. If there is no build at all, look at the commit's message first: `[skip ci]` anywhere in it starts none. Otherwise look at the triggers in Cloud Build (region europe-west4) and at the connection between GitHub and Google Cloud. Cloud Build has started builds half an hour late before. If none has come by now, the commit most likely goes live with the next merge that builds the same service.
4. If a build is still not finished, open it. If Cloud Build shows it as successful, the code is live and only the report to GitHub got lost. Leave this issue open then: the next build of that service closes it, and if you close it by hand, the next check opens a new one.

The next merge that deploys something checks again, and so does a run every morning. Either closes this issue once all services are deployed. After a retry, [start the check by hand]({run_url.partition("/actions/runs/")[0]}/actions/workflows/deploy-watch.yml).

[This run]({run_url})
"""
