"""`infra/monitoring/setup.sh`, run against a stand-in `gcloud`.

The owner runs the script once, by hand, against the real project; nothing else
ever does. Two things are worth holding before that. What the uptime checks look
for must be what the site and the API answer, or a harmless rename sends an
outage mail. And a second run must update what the first one made, or every
change of a threshold leaves another set of alerts behind.

The stand-in answers the lookups from a file and records every call, along with
the policy it was handed. Whether Google accepts the policies is not decided
here: that was rehearsed with the real `gcloud` against a stand-in API
(infra/monitoring/README.md), and the first real run has the last word.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import Response

from api.machine_reads import UPTIME_CHECK_PATHS
from api.routers import health
from api.routers.agent_public import ANON_ID_PATTERN, require_public_identity
from tests.unit.api.test_machine_reads_nginx import UPTIME_CHECK, writes_a_line


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "infra" / "monitoring" / "setup.sh"
CHANNEL = "projects/anyplot/notificationChannels/1"
STATUS = '{"enabled":true,"libraries":["matplotlib"]}'

runs_the_script = pytest.mark.skipif(
    os.name == "nt" or shutil.which("bash") is None, reason="running the script needs bash on the PATH"
)

GCLOUD_STAND_IN = r"""#!/usr/bin/env bash
# Records the call and the policy file it names; answers a lookup from the file of that name, a create with an id.
here=$(dirname "$0")
{ printf '%s\037' "$@"; printf '\036'; } >> "$here/calls"
for word in "$@"; do
  case "$word" in
    --policy-from-file=*) cat "${word#*=}" >> "$here/policies"; printf '\036' >> "$here/policies" ;;
    --filter=*) echo "$word" > "$here/last-lookup"; cat "$here/found" ;;
  esac
done
case "$*" in
  *"uptime describe"*) case "$(cat "$here/last-lookup")" in *site*) echo anyplot.ai ;; *) cat "$here/api-host" ;; esac ;;
  *"channels create"*) echo "projects/anyplot/notificationChannels/1" ;;
  *"uptime create"*) echo "made-$$" ;;
esac
"""

CURL_STAND_IN = r"""#!/usr/bin/env bash
# The watched addresses; the file beside it says what each of them answers. The chat's status wants its header.
here=$(dirname "$0")
name=$(basename "${@: -1}")
if [ "$name" = status ]; then
  case "$*" in *"-H X-Anyplot-Anon: "*) ;; *) exit 22 ;; esac
fi
cat "$here/$name"
"""


@dataclass(frozen=True)
class Outcome:
    returncode: int
    output: str
    calls: list[list[str]]
    policies: list[dict[str, Any]]

    def made(self, *words: str) -> list[list[str]]:
        """The calls that carry these words in this order, side by side."""
        return [c for c in self.calls if any(tuple(c[i : i + len(words)]) == words for i in range(len(c)))]


def _run(tmp_path: Path, *arguments: str, found: str = "", api_host: str = "api.anyplot.ai", **answers: str) -> Outcome:
    """The script with `gcloud` and `curl` replaced.

    *found* is what every lookup prints, *api_host* what a check on the API that is there already asks, *answers* what
    an address says instead of a healthy answer.
    """
    folder = tmp_path / "bin"
    folder.mkdir()
    for name, source in (("gcloud", GCLOUD_STAND_IN), ("curl", CURL_STAND_IN)):
        (folder / name).write_text(source, encoding="utf-8")
        (folder / name).chmod(0o755)
    healthy = {
        "index.html": (ROOT / "app" / "index.html").read_text(encoding="utf-8"),
        "ready": '{"status":"ready"}',
        "status": STATUS,
    }
    for name, body in {"found": found, "api-host": api_host, **healthy, **answers}.items():
        (folder / name).write_text(body, encoding="utf-8")
    done = subprocess.run(
        ["bash", str(SCRIPT), *arguments],
        # Nothing of the caller's environment but the PATH: no login, no project.
        env={"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}", "TMPDIR": str(tmp_path)},
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )

    def records(name: str) -> list[str]:
        file = folder / name
        return file.read_text(encoding="utf-8").split("\x1e")[:-1] if file.exists() else []

    calls = [record.split("\x1f")[:-1] for record in records("calls")]
    policies = [json.loads(text) for text in records("policies")]
    return Outcome(done.returncode, done.stdout + done.stderr, calls, policies)


def _flag(call: list[str], name: str) -> str:
    return next(word.partition("=")[2] for word in call if word.startswith(f"{name}="))


# --- what the checks look for ------------------------------------------------


def _checks() -> dict[str, str]:
    """Host and path -> text of every uptime check the script creates."""
    text = SCRIPT.read_text(encoding="utf-8")
    found = re.findall(r"^\w+=\$\(uptime_check \S+ (\S+) (\S+) '([^']+)'(?: \"\$ANON\")?\)$", text, re.MULTILINE)
    return {host + path: expected for host, path, expected in found}


def test_it_checks_the_site_the_api_and_the_chat() -> None:
    assert set(_checks()) == {"anyplot.ai/index.html", "api.anyplot.ai/health/ready", "api.anyplot.ai/agent/status"}


def test_the_site_check_finds_its_text_in_the_page_that_is_served() -> None:
    assert _checks()["anyplot.ai/index.html"] in (ROOT / "app" / "index.html").read_text(encoding="utf-8")


def test_the_api_check_finds_its_text_in_the_ready_answer() -> None:
    assert "/health/ready" in {getattr(route, "path", None) for route in health.router.routes}

    async def answers(_statement: object) -> None:
        return None

    session: Any = SimpleNamespace(execute=answers)
    body = asyncio.run(health.ready(Response(), session))
    # The separators are those of Starlette's JSONResponse.
    assert _checks()["api.anyplot.ai/health/ready"] in json.dumps(body, separators=(",", ":"))


def test_no_check_is_counted_as_a_reader() -> None:
    # Hundreds of requests a day that Cloudflare may verify as a bot's. Each writer of the crawler statistics
    # knows its checks by the path, so moving one here without the other fills the statistics with ourselves.
    asked = {tuple(address.partition("/")[::2]) for address in _checks()}
    assert {f"/{path}" for host, path in asked if host == "api.anyplot.ai"} == UPTIME_CHECK_PATHS
    (site_path,) = [f"/{path}" for host, path in asked if host == "anyplot.ai"]
    assert not writes_a_line(user_agent=UPTIME_CHECK, request_uri=site_path, category="Monitoring & Analytics")


def test_the_script_checks_the_same_answers_before_it_starts() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert dict(re.findall(r"^answers \"https://(\S+)\" '([^']+)'(?: \"\$ANON\")?$", text, re.MULTILINE)) == _checks()


# --- running it --------------------------------------------------------------


@runs_the_script
def test_a_first_run_creates_three_checks_and_four_alerts(tmp_path: Path) -> None:
    done = _run(tmp_path, "me@example.org")
    assert done.returncode == 0, done.output
    (channel,) = done.made("channels", "create")
    assert _flag(channel, "--channel-labels") == "email_address=me@example.org"
    assert len(done.made("uptime", "create")) == 3
    assert len(done.made("policies", "create")) == 4
    assert done.made("uptime", "update") == done.made("policies", "update") == []
    assert len({policy["displayName"] for policy in done.policies}) == 4
    for policy in done.policies:
        assert policy["notificationChannels"] == [CHANNEL], policy["displayName"]
    # Each uptime alert watches a check that this run made, and no two the same one.
    watched = {
        m[1] for p in done.policies if (m := re.search(r'check_id="(made-\d+)"', json.dumps(p).replace("\\", "")))
    }
    assert len(watched) == 3


@runs_the_script
@pytest.mark.parametrize(("found", "flag"), [("", "--headers"), ("there-already\n", "--update-headers")])
def test_only_the_chat_check_carries_the_header(tmp_path: Path, found: str, flag: str) -> None:
    calls = _run(tmp_path, "me@example.org", found=found).made("monitoring", "uptime")
    asking = [call for call in calls if any(word.startswith("--path=") for word in call)]
    with_header = {_flag(call, "--path") for call in asking if any(word.startswith(f"{flag}=") for word in call)}
    assert (len(asking), with_header) == (3, {"/agent/status"})


@runs_the_script
def test_the_chat_check_sends_an_id_the_route_takes_and_a_new_one_on_every_run(tmp_path: Path) -> None:
    sent = []
    for found, flag in (("", "--headers"), ("there-already\n", "--update-headers")):
        folder = tmp_path / flag
        folder.mkdir()
        calls = _run(folder, "me@example.org", found=found).calls
        (header,) = [_flag(call, flag) for call in calls if any(word.startswith(f"{flag}=") for word in call)]
        name, _, value = header.partition("=")
        # FastAPI reads the header's name off the parameter.
        assert name.lower().replace("-", "_") in inspect.signature(require_public_identity).parameters
        assert re.fullmatch(ANON_ID_PATTERN, value)
        sent.append(value)
    # `gcloud monitoring uptime update` (594) drops a header that it is handed unchanged, and the route answers a
    # request without one with a 400: the second run would turn the chat's check red for good.
    assert sent[0] != sent[1]


@runs_the_script
def test_one_failing_probe_of_a_deploys_smoke_test_is_not_a_server_error_mail(tmp_path: Path) -> None:
    # The smoke test asks a revision that no visitor gets, and curl asks again up to `--retry` times.
    (policy,) = [p for p in _run(tmp_path, "me@example.org").policies if "server errors" in p["displayName"]]
    allowed = policy["conditions"][0]["conditionThreshold"]["thresholdValue"]
    for file in ("api/cloudbuild.yaml", "app/deploy_smoke.sh", "agents/cloudbuild.yaml"):
        retries = [int(n) for n in re.findall(r"--retry (\d+) ", (ROOT / file).read_text(encoding="utf-8"))]
        assert retries and allowed >= max(retries) + 1, file


@runs_the_script
def test_a_second_run_updates_and_creates_nothing(tmp_path: Path) -> None:
    done = _run(tmp_path, "me@example.org", found="there-already\n")
    assert done.returncode == 0, done.output
    assert [call for call in done.calls if "create" in call] == []
    assert len(done.made("uptime", "update", "there-already")) == 3
    assert len(done.made("policies", "update", "there-already")) == 4


@runs_the_script
def test_a_check_that_asks_another_host_stops_the_run(tmp_path: Path) -> None:
    # `gcloud monitoring uptime update` cannot change the host, so the run would end well with the old one watched.
    done = _run(tmp_path, "me@example.org", found="there-already\n", api_host="old.anyplot.ai")
    assert done.returncode != 0
    assert "old.anyplot.ai, not api.anyplot.ai" in done.output


@runs_the_script
def test_a_name_that_exists_twice_stops_the_run(tmp_path: Path) -> None:
    done = _run(tmp_path, "me@example.org", found="one\ntwo\n")
    assert done.returncode != 0
    assert "more than one" in done.output
    assert [call for call in done.calls if {"create", "update", "delete"} & set(call)] == []


@runs_the_script
@pytest.mark.parametrize(
    ("answers", "named"),
    [
        ({"ready": '{"detail":"Not Found"}'}, "/health/ready"),
        ({"ready": ""}, "/health/ready"),
        ({"status": '{"enabled":false}'}, "/agent/status"),
        ({"index.html": "<html></html>"}, "/index.html"),
    ],
)
def test_an_address_that_is_not_healthy_stops_the_run_before_it_touches_anything(
    tmp_path: Path, answers: dict[str, str], named: str
) -> None:
    done = _run(tmp_path, "me@example.org", **answers)
    assert done.returncode != 0
    assert named in done.output
    assert done.calls == []


@runs_the_script
def test_the_test_mail_is_added_by_the_flag_and_removed_without_it(tmp_path: Path) -> None:
    for folder in ("with", "without"):
        (tmp_path / folder).mkdir()
    flagged = _run(tmp_path / "with", "--test-mail", "me@example.org")
    assert flagged.returncode == 0, flagged.output
    assert [p["displayName"] for p in flagged.policies][4:] == ["anyplot test mail"]
    # A run without the address would move the alerts to the account's, which got no test mail.
    assert f"bash {SCRIPT} me@example.org\n" in flagged.output
    plain = _run(tmp_path / "without", "me@example.org", found="there-already\n")
    (removed,) = plain.made("policies", "delete", "there-already")
    lookup = plain.calls[plain.calls.index(removed) - 1]
    assert _flag(lookup, "--filter") == 'displayName="anyplot test mail"'


@runs_the_script
@pytest.mark.parametrize("arguments", [[], ["nonsense"], ["me@example.org", "you@example.org"]])
def test_without_one_address_nothing_happens(tmp_path: Path, arguments: list[str]) -> None:
    done = _run(tmp_path, *arguments)
    assert done.returncode != 0
    assert [call for call in done.calls if call[0] != "config"] == []
