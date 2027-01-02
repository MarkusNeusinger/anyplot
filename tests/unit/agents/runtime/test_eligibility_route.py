"""`POST /v1/eligibility`: what the plot page's button and the chat's library menu ask before anybody opens a session.

The answer is the one `POST /v1/sessions` would give for the same snapshot, read from the code it is sent.
"""

import asyncio
import threading
from collections.abc import AsyncIterator, Iterator
from typing import Any

import httpx
import pytest

from agents.anyplot import opening
from agents.anyplot.services import Services
from agents.main import Runtime, app, get_runtime

from .test_service_flow import HEADERS, USER, permissive_queue, snapshot_body


REFUSED = "survival-kaplan-meier"
"""A spec whose matplotlib plot in the pinned catalogue the chat refuses, though it is no map."""


@pytest.fixture
def runtime() -> Iterator[Runtime]:
    fresh = Runtime(queue=permissive_queue())
    app.dependency_overrides[get_runtime] = lambda: fresh
    yield fresh
    app.dependency_overrides.clear()


@pytest.fixture
async def client(runtime: Runtime, services: Services) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://agents") as http:
        yield http


async def ask(client: httpx.AsyncClient, spec: str, snapshots: dict[str, Any]) -> httpx.Response:
    return await client.post("/v1/eligibility", headers=HEADERS, json={"spec_id": spec, "snapshots": snapshots})


async def opens(client: httpx.AsyncClient, spec: str, library: str, snapshot: dict[str, Any]) -> bool:
    body = {"user": USER, "spec_id": spec, "library": library, "locale": "en", "snapshot": snapshot}
    response = await client.post("/v1/sessions", headers=HEADERS, json=body)
    assert response.status_code in (200, 422)
    return response.status_code == 200


@pytest.mark.parametrize(
    ("spec", "library", "eligible", "reason"),
    [
        ("scatter-basic", "matplotlib", True, "synthetic-data"),
        ("scatter-basic", "seaborn", True, "synthetic-data"),
        (REFUSED, "matplotlib", False, "security"),
        ("choropleth-basic", "matplotlib", False, "map-spec"),
        ("scatter-basic", "ggplot2", False, "library-disabled"),
    ],
)
async def test_the_answer_is_the_one_opening_the_session_gives(
    client: httpx.AsyncClient, spec: str, library: str, eligible: bool, reason: str
) -> None:
    snapshot = snapshot_body(spec, library)

    response = await ask(client, spec, {library: snapshot})

    assert response.status_code == 200, response.text
    answer = response.json()["libraries"][library]
    assert answer["eligible"] is eligible and (answer["status"] == "blocked") is not eligible
    assert any(line.startswith(reason) for line in answer["reasons"]), answer
    assert await opens(client, spec, library, snapshot) is eligible


async def test_one_request_answers_for_every_library_of_the_spec(client: httpx.AsyncClient) -> None:
    snapshots = {library: snapshot_body(REFUSED, library) for library in ("matplotlib", "seaborn")}

    answer = (await ask(client, REFUSED, snapshots)).json()["libraries"]

    assert {library: entry["eligible"] for library, entry in answer.items()} == {"matplotlib": False, "seaborn": True}


async def test_a_file_over_the_limits_is_one_refused_library(client: httpx.AsyncClient) -> None:
    """Opening it would answer `422`, so the page may not offer it; its siblings keep their answers."""
    large = {**snapshot_body(), "code": "x = 1\n" * 20_000}
    snapshots = {"matplotlib": large, "seaborn": snapshot_body(library="seaborn")}

    answer = (await ask(client, "scatter-basic", snapshots)).json()["libraries"]

    assert answer["matplotlib"] == {"eligible": False, "status": "blocked", "reasons": ["snapshot"]}
    assert answer["seaborn"]["eligible"] is True
    assert await opens(client, "scatter-basic", "matplotlib", large) is False


async def test_a_file_the_scan_fails_on_is_one_refused_library(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    real = opening.assess

    def assess(snapshot: Any, library: str, settings: Any) -> Any:
        if library == "matplotlib":
            raise RuntimeError("secret code")
        return real(snapshot, library, settings)

    monkeypatch.setattr(opening, "assess", assess)

    snapshots = {library: snapshot_body(library=library) for library in ("matplotlib", "seaborn")}
    answer = (await ask(client, "scatter-basic", snapshots)).json()["libraries"]

    assert answer["matplotlib"] == {"eligible": False, "status": "blocked", "reasons": ["scan-failed"]}
    assert answer["seaborn"]["eligible"] is True
    assert "RuntimeError" in caplog.text and "secret code" not in caplog.text


async def test_each_version_of_a_file_is_read_once(client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every visit of a plot page asks; only new code costs a scan, and it changes the answer at once."""
    real, read = opening.assess, []

    def assess(snapshot: Any, library: str, settings: Any) -> Any:
        read.append(library)
        return real(snapshot, library, settings)

    monkeypatch.setattr(opening, "assess", assess)
    before = snapshot_body()
    regenerated = {**before, "code": "import os\n" + before["code"] + "\nos.system('id')\n"}

    async def eligible(snapshot: dict[str, Any]) -> bool:
        answer = (await ask(client, "scatter-basic", {"matplotlib": snapshot})).json()
        return answer["libraries"]["matplotlib"]["eligible"]

    assert [await eligible(before), await eligible(before)] == [True, True] and len(read) == 1
    assert [await eligible(regenerated), await eligible(regenerated)] == [False, False] and len(read) == 2
    assert await eligible(before) is True


async def test_a_scan_leaves_the_event_loop_to_the_turns(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """While a file is read the service answers others, and a second question about the file waits for that reading."""
    real, read = opening.assess, []
    started, finish = threading.Event(), threading.Event()

    def assess(snapshot: Any, library: str, settings: Any) -> Any:
        read.append(threading.current_thread())
        started.set()
        assert finish.wait(10)
        return real(snapshot, library, settings)

    monkeypatch.setattr(opening, "assess", assess)
    asked = [asyncio.create_task(ask(client, "scatter-basic", {"matplotlib": snapshot_body()})) for _ in range(2)]
    try:
        assert await asyncio.to_thread(started.wait, 10)
        status = await asyncio.wait_for(client.get("/v1/status", headers=HEADERS), 5)
        assert status.status_code == 200 and not any(task.done() for task in asked)
    finally:
        finish.set()
    first, second = await asyncio.gather(*asked)

    assert first.json() == second.json() and first.json()["libraries"]["matplotlib"]["eligible"] is True
    assert len(read) == 1 and read[0] is not threading.main_thread()


async def test_opening_a_session_never_waits_behind_a_question(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A crawler can ask about many specs nobody has asked about yet; a visitor who opens the chat goes past them."""
    real = opening.assess
    started, finish = threading.Event(), threading.Event()

    def assess(snapshot: Any, library: str, settings: Any) -> Any:
        if library == "seaborn":
            started.set()
            assert finish.wait(10)
        return real(snapshot, library, settings)

    monkeypatch.setattr(opening, "assess", assess)
    asked = asyncio.create_task(ask(client, "scatter-basic", {"seaborn": snapshot_body(library="seaborn")}))
    try:
        assert await asyncio.to_thread(started.wait, 10)
        opened = opens(client, "scatter-basic", "matplotlib", snapshot_body())
        assert await asyncio.wait_for(opened, 5) is True and not asked.done()
    finally:
        finish.set()
    assert (await asked).status_code == 200


async def test_a_scan_that_fails_is_not_repeated_at_every_question(
    client: httpx.AsyncClient, services: Services, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The answer stands for a while, for this version of the file; the next version is read at once."""
    read, now = [], [1000.0]

    def assess(snapshot: Any, library: str, settings: Any) -> Any:
        read.append(snapshot.code)
        raise RuntimeError

    monkeypatch.setattr(opening, "assess", assess)
    monkeypatch.setattr(opening, "monotonic", lambda: now[0])
    first = snapshot_body()

    for _ in range(3):
        answer = (await ask(client, "scatter-basic", {"matplotlib": first})).json()["libraries"]["matplotlib"]
        assert answer == {"eligible": False, "status": "blocked", "reasons": ["scan-failed"]}
    assert len(read) == 1 and services.eligibility.refused("scatter-basic", "matplotlib")

    await ask(client, "scatter-basic", {"matplotlib": {**first, "code": "x = 1\n"}})
    assert len(read) == 2
    now[0] += opening.FAILED_SCAN_KEPT_S
    # An open chat offers the library again, so a switch to it can read the file.
    assert services.eligibility.known("scatter-basic", "matplotlib") is None
    await ask(client, "scatter-basic", {"matplotlib": {**first, "code": "x = 1\n"}})
    assert len(read) == 3


async def test_an_api_of_the_version_before_still_gets_its_answer(client: httpx.AsyncClient) -> None:
    """The API and this service deploy on their own, so the API may ask the old way for a while."""

    async def old_way(spec: str, library: str) -> dict[str, Any]:
        response = await client.get("/v1/eligibility", headers=HEADERS, params={"spec": spec, "library": library})
        assert response.status_code == 200, response.text
        return response.json()

    assert await old_way("scatter-basic", "matplotlib") == {"eligible": True, "status": "unchecked", "reasons": []}
    assert await old_way("choropleth-basic", "matplotlib") == {
        "eligible": False,
        "status": "blocked",
        "reasons": ["map-spec"],
    }
    assert (await old_way("scatter-basic", "ggplot2"))["reasons"] == ["library-disabled"]

    asked = (await ask(client, REFUSED, {"matplotlib": snapshot_body(REFUSED)})).json()["libraries"]["matplotlib"]
    assert asked["eligible"] is False and await old_way(REFUSED, "matplotlib") == asked


async def test_a_library_the_service_does_not_list_is_one_refused_library(client: httpx.AsyncClient) -> None:
    """The catalogue can hold a library before the service does; the spec's others keep their answers."""
    snapshots = {"excel": {**snapshot_body(), "library": "excel"}, "matplotlib": snapshot_body()}

    answer = (await ask(client, "scatter-basic", snapshots)).json()["libraries"]

    assert answer["excel"] == {"eligible": False, "status": "blocked", "reasons": ["unsupported-library"]}
    assert answer["matplotlib"]["eligible"] is True


@pytest.mark.parametrize(
    "body",
    [
        {"spec_id": "scatter-basic", "snapshots": {}},
        {"spec_id": "scatter-basic"},
        {"spec_id": "Scatter Basic", "snapshots": {"matplotlib": {}}},
    ],
)
async def test_a_question_the_service_cannot_read_is_invalid(client: httpx.AsyncClient, body: dict[str, Any]) -> None:
    response = await client.post("/v1/eligibility", headers=HEADERS, json=body)

    assert response.status_code == 422


async def test_a_snapshot_of_another_spec_is_invalid(client: httpx.AsyncClient) -> None:
    response = await ask(client, "bar-basic", {"matplotlib": snapshot_body()})

    assert (response.status_code, response.json()) == (422, {"detail": "invalid"})
