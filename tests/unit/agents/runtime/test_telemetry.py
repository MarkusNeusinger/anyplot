"""The usage telemetry (`agents/anyplot/telemetry.py`): content-free lines, closed sets, dedupe keys, the beacon."""

import ast
import json
import logging
import re
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any, cast, get_args

import httpx
import pytest
from pydantic import ValidationError

from agents.anyplot import telemetry
from agents.anyplot.dev_fixture import snapshot_from_repo
from agents.anyplot.plugins.ledger import OUTCOMES_PER_MINUTE, RequestLedger
from agents.anyplot.render.contract import ThemeOutput
from agents.anyplot.run_queue import RunQueue
from agents.anyplot.services import Services
from agents.main import Runtime, app, get_runtime
from core.database.models import FEEDBACK_REACTIONS

from .fakes import default_script


USER = "adm_telemetry0000001"
HEADERS = {"X-Anyplot-User": USER, "X-Request-Id": "req-telemetry"}
COLUMN_CANARY = "CanaryColQ7"
CELL_CANARY = "CANARY-CELL-e41a"
NOTE_CANARY = "CANARY-NOTE-90bd"
FILE_CANARY = "CANARY-FILE-77c3"
MESSAGE_CANARY = "CANARY-MSG-1f0e"
CANARY_DATA = f"Source: survey {NOTE_CANARY}\n\n{COLUMN_CANARY},Exam Score,Student\n" + "".join(
    f"{hours},{50 + 2 * hours},{CELL_CANARY if hours == 3 else f'S{hours:02d}'}\n" for hours in range(1, 13)
)


@pytest.fixture
def runtime() -> Iterator[Runtime]:
    fresh = Runtime(queue=RunQueue(concurrency=1, per_minute=1_000, max_wait_s=600))
    app.dependency_overrides[get_runtime] = lambda: fresh
    yield fresh
    app.dependency_overrides.clear()


@pytest.fixture
async def client(runtime: Runtime, services: Services) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://agents") as http:
        yield http


def telemetry_lines(caplog: pytest.LogCaptureFixture) -> list[dict[str, Any]]:
    return [json.loads(r.getMessage()) for r in caplog.records if r.name == telemetry.TELEMETRY_LOGGER]


def session_body(**extra: Any) -> dict[str, Any]:
    return {
        "user": USER,
        "spec_id": "scatter-basic",
        "library": "matplotlib",
        "locale": "en",
        "snapshot": snapshot_from_repo("scatter-basic", "matplotlib").model_dump(),
        **extra,
    }


async def open_session(client: httpx.AsyncClient, **extra: Any) -> str:
    response = await client.post("/v1/sessions", headers=HEADERS, json=session_body(**extra))
    assert response.status_code == 200, response.text
    return str(response.json()["session_id"])


async def plot_session(client: httpx.AsyncClient, **extra: Any) -> str:
    """A session with the canary table pasted, the default bindings confirmed and one plot asked for."""
    sid = await open_session(client, **extra)
    pasted = await client.post(f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": CANARY_DATA})
    assert pasted.status_code == 200, pasted.text
    assert (await client.post(f"/v1/sessions/{sid}/dataset/confirm", headers=HEADERS)).status_code == 200
    turn = await client.post(f"/v1/sessions/{sid}/messages", headers=HEADERS, json={"action": "create_plot"})
    assert turn.status_code == 200, turn.text
    return sid


def lines_of(caplog: pytest.LogCaptureFixture, event: str) -> list[dict[str, Any]]:
    return [line for line in telemetry_lines(caplog) if line["event"] == event]


async def test_a_whole_session_writes_the_four_events_and_none_of_its_content(
    client: httpx.AsyncClient, swap_models, caplog: pytest.LogCaptureFixture
) -> None:
    """The canary: distinctive column names, cells, notes, file name and message never reach a telemetry line."""
    caplog.set_level(logging.INFO)
    swap_models("gemini", default_script())
    sid = await open_session(client)
    pasted = await client.post(
        f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": CANARY_DATA, "source": f"{FILE_CANARY}.csv"}
    )
    assert pasted.status_code == 200, pasted.text
    defaults = pasted.json()["bindings"]
    # The page echoes the defaults after every paste: no manual change.
    assert (await client.put(f"/v1/sessions/{sid}/bindings", headers=HEADERS, json=defaults)).status_code == 200
    assert telemetry.marks(sid).manual_binding_changed is False
    # The user's own choice: x and y swapped.
    bindings = [{"role": "x", "column": "Exam Score"}, {"role": "y", "column": COLUMN_CANARY}]
    assert (await client.put(f"/v1/sessions/{sid}/bindings", headers=HEADERS, json=bindings)).status_code == 200
    assert telemetry.marks(sid).manual_binding_changed is True
    assert (await client.post(f"/v1/sessions/{sid}/dataset/confirm", headers=HEADERS)).status_code == 200
    turn = await client.post(
        f"/v1/sessions/{sid}/messages", headers=HEADERS, json={"text": f"Please plot it {MESSAGE_CANARY}"}
    )
    assert "event: plot" in turn.text
    beacon = await client.post(
        f"/v1/sessions/{sid}/outcome", headers=HEADERS, json={"action": "copied_code", "version": 1}
    )
    assert beacon.status_code == 204
    again = await client.post(  # a second click on the same button is a second row, not a duplicate
        f"/v1/sessions/{sid}/outcome",
        headers={**HEADERS, "X-Request-Id": "req-telemetry-2"},
        json={"action": "copied_code", "version": 1},
    )
    assert again.status_code == 204

    lines = telemetry_lines(caplog)
    assert [line["event"] for line in lines] == ["data_input", "pipeline_run", "chat_turn", "outcome", "outcome"]
    raw = json.dumps(lines)
    for canary in (COLUMN_CANARY, CELL_CANARY, NOTE_CANARY, FILE_CANARY, MESSAGE_CANARY, USER, sid, "Exam Score"):
        assert canary not in raw, canary
    for line in lines:
        assert line["log_type"] == "agent_telemetry" and line["schema"] == 1 and line["source"] == "live"
        assert "user" not in line and "request_id" not in line
        assert line["spec_id"] == "scatter-basic" and line["library"] == "matplotlib"
        assert len(line["session"]) == 16 and line["session"] == lines[0]["session"]

    data_input, run, chat_turn, outcome, _ = lines
    assert data_input["outcome"] == "ok" and data_input["format"] == "csv" and data_input["entry"] == "file"
    assert data_input["file_name"] is True and data_input["notes"] is True and data_input["text_cols"] == 1
    assert data_input["rows_bucket"] == "11_100" and data_input["cols_bucket"] == "3_5"
    assert data_input["spec_fit"] == "direct" and data_input["turn"] == 0
    assert run["run_index"] == 1 and run["status"] == "ok" and run["turn"] == 1
    assert [step["step"] for step in run["steps"]] == ["adapter", "reviewer"]
    # The fields of 2026-10-30, in the conftest's checklist flow (no self-review, no ship-best, no score).
    assert (run["stages"], run["round_scores"], run["plot_language"], run["readiness"]) == (
        ["reviewer_ok"],
        ["unscored"],
        "en",
        "coupled",  # the catalogue file draws its own sample data, which the adapter replaces
    )
    assert (run["loader_notes"], run["edit_failures"], run["validator_rules"], run["adaptation_rules"]) == (
        [],
        [],
        [],
        [],
    )
    assert (run["reviewer_mode"], run["ship_best"], run["self_review"], run["repair_self_review"]) == (
        "checklist",
        False,
        False,
        False,
    )
    assert re.fullmatch(r"[0-9a-f]{16}", run["adapter_prompt"]) and re.fullmatch(
        r"[0-9a-f]{16}", run["reviewer_prompt"]
    )
    assert all(isinstance(step["thoughts"], int) for step in run["steps"])
    assert (run["version"], run["shipped_score"]) == (1, None)  # the checklist review gives no score
    assert chat_turn["kind"] == "plot" and chat_turn["action"] == "text" and chat_turn["turn"] == 1
    assert chat_turn["tools"] == ["plot_pipeline"] and chat_turn["manual_binding_changed"] is True
    assert {step["step"] for step in chat_turn["steps"]} >= {"root", "adapter", "reviewer"}
    # A typed message never sets the language: the session stays English, from nobody.
    assert chat_turn["plot_language"] == "en" and chat_turn["language_source"] == "default"
    assert outcome["action"] == "copied_code" and outcome["version"] == 1 and outcome["turn"] == 1
    assert len({line["idempotency_key"] for line in lines}) == 5


async def test_the_attribution_lines_still_carry_the_user_and_the_telemetry_lines_never(
    client: httpx.AsyncClient, swap_models, caplog: pytest.LogCaptureFixture
) -> None:
    """The sink takes `log_type="agent_telemetry"` only: the user id stays in the debug lines."""
    caplog.set_level(logging.INFO)
    swap_models("gemini", default_script())
    sid = await open_session(client)
    await client.post(f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": CANARY_DATA})
    attribution = [json.loads(r.getMessage()) for r in caplog.records if r.name == "anyplot.agents.attribution"]
    assert attribution and all("log_type" not in line for line in attribution)
    assert any(line.get("user") == USER for line in attribution)
    assert all("user" not in line for line in telemetry_lines(caplog))


async def test_refused_pastes_write_their_outcome_and_cause(
    client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    sid = await open_session(client)
    ragged = f"a,b\n1,2\n3,4,{CELL_CANARY}\n"
    assert (await client.post(f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": ragged})).status_code == 422
    code = "import numpy as np\nx = np.linspace(0, 10, 100)\ny = np.sin(x)\n"
    assert (await client.post(f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": code})).status_code == 422

    first, second = telemetry_lines(caplog)
    assert (first["outcome"], first["cause"], first["format"]) == ("unparseable", "unparseable", "other")
    assert (second["outcome"], second["format"]) == ("code", "code")
    assert first["idempotency_key"] != second["idempotency_key"]
    assert CELL_CANARY not in json.dumps([first, second])


async def test_the_beacon_takes_closed_values_only(client: httpx.AsyncClient) -> None:
    sid = await open_session(client)
    url = f"/v1/sessions/{sid}/outcome"
    assert (await client.post(url, headers=HEADERS, json={"action": "feedback", "reaction": "bug"})).status_code == 204
    for body in (
        {"action": "copied_code", "reaction": "bug"},  # a reaction goes with feedback only
        {"action": "shared_on_twitter"},
        {"action": "feedback", "reaction": "love"},
        {"action": "copied_code", "version": "1"},
        {"action": "copied_code", "note": MESSAGE_CANARY},
        {"action": "copied_code", "version": 1000},
    ):
        assert (await client.post(url, headers=HEADERS, json=body)).status_code == 422, body
    gone = await client.post("/v1/sessions/nope/outcome", headers=HEADERS, json={"action": "copied_code"})
    assert gone.status_code == 404
    unknown = await client.post(url, headers=HEADERS, json={"action": "copied_code", "version": 7})
    assert (unknown.status_code, unknown.json()["detail"]) == (404, "not_found")


async def test_two_actions_never_share_a_key(client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture) -> None:
    """The key holds the action and the version besides the request id: even under one request id (a proxy that
    reuses it) two different actions on one version stay two rows."""
    caplog.set_level(logging.INFO)
    sid = await open_session(client)
    for action in ("saved_session", "feedback"):
        response = await client.post(f"/v1/sessions/{sid}/outcome", headers=HEADERS, json={"action": action})
        assert response.status_code == 204
    keys = [line["idempotency_key"] for line in telemetry_lines(caplog) if line["event"] == "outcome"]
    assert len(keys) == 2 and keys[0] != keys[1]


async def test_the_beacon_is_rate_limited_per_user(client: httpx.AsyncClient) -> None:
    sid = await open_session(client)
    url = f"/v1/sessions/{sid}/outcome"
    codes = [(await client.post(url, headers=HEADERS, json={"action": "downloaded_png"})).status_code]
    for _ in range(OUTCOMES_PER_MINUTE):
        codes.append((await client.post(url, headers=HEADERS, json={"action": "downloaded_png"})).status_code)
    assert codes[:OUTCOMES_PER_MINUTE] == [204] * OUTCOMES_PER_MINUTE
    assert codes[-1] == 429


# --- Closed sets ----------------------------------------------------------------------------

BASELINES: dict[type[telemetry._Event], dict[str, Any]] = {
    telemetry.DataInput: {"format": "csv", "entry": "paste", "outcome": "ok", "size_bucket": "lt1k"},
    telemetry.ChatTurn: {"kind": "talk", "action": "text"},
    telemetry.PipelineRun: {"run_index": 1, "base": "catalogue", "status": "ok"},
    telemetry.Outcome: {"action": "copied_code"},
    telemetry.StepTokens: {"step": "root"},
}


@pytest.mark.parametrize("model", list(BASELINES))
def test_no_field_takes_free_text(model: type[telemetry._Event]) -> None:
    """Enum closure: every field of every event refuses a free text, as a value and inside a list."""
    model(**BASELINES[model])
    for name in model.model_fields:
        if name == "event":
            continue
        for value in (f"free text {MESSAGE_CANARY}", [f"free text {MESSAGE_CANARY}"], {"text": MESSAGE_CANARY}):
            with pytest.raises(ValidationError):
                model(**{**BASELINES[model], name: value})


def test_an_unknown_field_is_refused() -> None:
    with pytest.raises(ValidationError):
        telemetry.ChatTurn.model_validate({"kind": "talk", "action": "text", "message": MESSAGE_CANARY})


def test_an_invalid_event_writes_no_line(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    ledger = RequestLedger(session_id="s1", spec_id="scatter-basic", library="matplotlib", turn=1)
    assert telemetry.write(telemetry.ChatTurn, ledger, kind=MESSAGE_CANARY, action="text") is None
    assert telemetry_lines(caplog) == []
    assert MESSAGE_CANARY not in caplog.text


def test_an_envelope_value_outside_its_set_writes_no_line(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    ledger = RequestLedger(session_id="s1", spec_id=f"Not A Spec {MESSAGE_CANARY}", library="matplotlib")
    assert telemetry.write(telemetry.Outcome, ledger, action="copied_code") is None
    assert MESSAGE_CANARY not in caplog.text


def test_the_reactions_are_the_feedback_reactions() -> None:
    assert get_args(telemetry.Reaction) == FEEDBACK_REACTIONS


def test_the_outcome_actions_are_the_bffs_and_the_pages() -> None:
    """Three copies of one closed set: the agents service's, the BFF's (the API image has no agents package) and the
    page's (`OUTCOME_ACTIONS` in `app/src/lib/agent.ts`); `downloaded_page` is the plot.html download (JS-4b)."""
    from api.routers.agent import OutcomeAction

    page = (Path(__file__).resolve().parents[4] / "app" / "src" / "lib" / "agent.ts").read_text(encoding="utf-8")
    block = page[page.index("export const OUTCOME_ACTIONS = [") :]
    listed = tuple(re.findall(r"^\s+'([a-z_]+)',$", block[: block.index("] as const;")], flags=re.MULTILINE))
    assert get_args(OutcomeAction) == telemetry.OUTCOME_ACTIONS == listed
    assert "downloaded_page" in telemetry.OUTCOME_ACTIONS


def test_the_run_reasons_are_the_pipeline_reasons() -> None:
    from agents.anyplot.schemas import FailureReason, NotReadyReason

    assert get_args(telemetry.FailureReason) == get_args(FailureReason)
    assert get_args(telemetry.NotReadyReason) == get_args(NotReadyReason)


async def test_a_plot_before_the_data_is_ready_is_a_not_ready_run(
    client: httpx.AsyncClient, swap_models, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    swap_models("gemini", default_script())
    sid = await open_session(client)
    await client.post(f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": CANARY_DATA})
    # No `.confirm()`: the pipeline answers not_ready, and the telemetry still counts the attempt.
    await client.post(f"/v1/sessions/{sid}/messages", headers=HEADERS, json={"action": "create_plot"})
    runs = [line for line in telemetry_lines(caplog) if line["event"] == "pipeline_run"]
    assert [(run["status"], run["reason"], run["run_index"]) for run in runs] == [("not_ready", "data_unconfirmed", 1)]


def test_the_prep_ops_are_the_operations() -> None:
    from agents.anyplot.data.prepare import Operation

    union = get_args(get_args(Operation)[0])
    assert {get_args(member.model_fields["op"].annotation)[0] for member in union} == telemetry.PREP_OPS


def test_the_capability_gaps_are_the_unsupported_families() -> None:
    from agents.anyplot.data.prepare import UnsupportedFamily

    assert set(get_args(UnsupportedFamily)) == telemetry.CAPABILITY_GAPS


def test_the_tool_names_are_the_root_tools() -> None:
    from agents.anyplot.agent import ROOT_TOOLS

    names = {getattr(tool, "name", None) or getattr(tool, "__name__", "") for tool in ROOT_TOOLS}
    assert names == telemetry.TOOL_NAMES


# --- Keys, buckets, helpers -----------------------------------------------------------------


def test_the_session_hash_is_salted() -> None:
    import hashlib

    key = telemetry.session_key("abc")
    assert key == telemetry.session_key("abc") and len(key) == 16
    assert key not in (hashlib.sha256(b"abc").hexdigest()[:16], hashlib.sha256(b"abc").hexdigest()[:12])


def test_the_attribution_hash_is_salted_and_not_the_telemetry_hash() -> None:
    import hashlib

    from agents.anyplot.plugins.ledger import session_hash

    plain = hashlib.sha256(b"abc").hexdigest()
    assert len(session_hash("abc")) == 12 and session_hash("abc") == session_hash("abc")
    assert session_hash("abc") not in (plain[:12], telemetry.session_key("abc")[:12])
    assert session_hash("") == ""


def test_arguments_that_json_cannot_carry_hash_by_their_type() -> None:
    from agents.anyplot.plugins.ledger import argument_hash

    looped: dict[str, object] = {}
    looped["self"] = looped

    assert argument_hash(looped) == argument_hash({1: "a", "b": 2}) != argument_hash({})


def test_a_cases_key_is_salted_and_joins_no_log_line_and_no_telemetry_row() -> None:
    import hashlib

    from agents.anyplot.plugins.ledger import case_key, session_hash

    plain = hashlib.sha256(b"abc").hexdigest()
    key = case_key("abc")
    assert re.fullmatch(r"[0-9a-f]{16}", key) and key == case_key("abc")
    assert key != case_key("abd")
    assert key not in (plain[:16], telemetry.session_key("abc"))
    assert not key.startswith(session_hash("abc"))


def test_a_cases_key_depends_on_the_salt_and_has_a_domain_of_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    """A hash that kept its value under another salt would be one that a log's session id reproduces, whatever
    prefix it mixes in; and a key in another hash's domain would join a case to that hash's lines."""
    import hashlib

    from agents.anyplot.plugins import ledger

    key = ledger.case_key("abc")
    for domain in ("", "user", "network", "attribution", "telemetry"):
        assert key != ledger.salted("abc", domain, 16), domain
    assert key not in (hashlib.sha256(b"case:abc").hexdigest()[:16], hashlib.sha256(b"abc").hexdigest()[:16])
    monkeypatch.setattr(ledger, "SESSION_SALT", b"another process")
    assert ledger.case_key("abc") != key


def test_idempotency_keys_repeat_for_the_same_line_only() -> None:
    first = telemetry.idempotency_key("s", 1, "run1", "pipeline_run")
    assert first == telemetry.idempotency_key("s", 1, "run1", "pipeline_run")
    assert first != telemetry.idempotency_key("s", 1, "run2", "pipeline_run")
    assert first != telemetry.idempotency_key("s", 2, "run1", "pipeline_run")


def test_an_idempotency_key_cannot_be_recomputed_from_what_the_logs_hold(monkeypatch: pytest.MonkeyPatch) -> None:
    """A telemetry line shows its session hash, turn and event, and the attribution lines show the request id that
    `attempt` holds: a key that is a plain hash of the four joins a telemetry row to its debug lines."""
    import hashlib

    from agents.anyplot.plugins import ledger

    fields = ("0123456789abcdef", 3, "turn:req-1", "chat_turn")
    key = telemetry.idempotency_key(*fields)
    assert re.fullmatch(r"[0-9a-f]{24}", key)
    assert key != hashlib.sha256(b"0123456789abcdef|3|turn:req-1|chat_turn").hexdigest()[:24]
    for domain in ("", "user", "network", "attribution", "telemetry", "case"):
        assert key != ledger.salted("0123456789abcdef|3|turn:req-1|chat_turn", domain, 24), domain
    monkeypatch.setattr(ledger, "SESSION_SALT", b"another process")
    assert telemetry.idempotency_key(*fields) != key


async def test_every_written_line_carries_the_salted_key_of_its_own_fields(
    client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    """`emit` builds the key from the line's session hash, turn and event and the caller's `attempt`: the lines of
    two refused pastes differ in `attempt` alone, and neither key is the plain hash of those values."""
    import hashlib

    caplog.set_level(logging.INFO)
    sid = await open_session(client)
    for text in ("a,b\n1,2\n3,4,5\n", "import numpy as np\nx = np.linspace(0, 10, 100)\ny = np.sin(x)\n"):
        refused = await client.post(f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": text})
        assert refused.status_code == 422
    first, second = telemetry_lines(caplog)
    assert (first["session"], first["turn"], first["event"]) == (second["session"], second["turn"], second["event"])
    for index, line in enumerate((first, second), start=1):
        fields = (line["session"], line["turn"], f"in{index}", "data_input")
        assert line["idempotency_key"] == telemetry.idempotency_key(*fields)
        plain = "|".join(str(part) for part in fields).encode()
        assert line["idempotency_key"] != hashlib.sha256(plain).hexdigest()[:24]


def test_a_rerun_node_keeps_its_run_index() -> None:
    telemetry.forget("sess-x")
    assert telemetry.run_index("sess-x", "inv-1") == 1
    assert telemetry.run_index("sess-x", "inv-1") == 1  # ADK re-ran the node: the same line, the same key
    assert telemetry.run_index("sess-x", "inv-2") == 2
    telemetry.forget("sess-x")


def test_a_converted_file_kind_survives_a_refused_paste() -> None:
    telemetry.forget("sess-z")
    telemetry.converted("sess-z", kind="xlsx", sheets=3)
    first = telemetry.InputFacts.for_paste("sess-z", size=10, source=True, confirmed=False)
    retry = telemetry.InputFacts.for_paste("sess-z", size=10, source=True, confirmed=False)  # after a 429
    assert (first.format, first.sheets) == (retry.format, retry.sheets) == ("xlsx", 3)
    telemetry.clear_converted("sess-z")  # the paste passed its limits
    assert telemetry.InputFacts.for_paste("sess-z", size=10, source=True, confirmed=False).format is None
    telemetry.forget("sess-z")


def test_the_turn_marks_are_taken_once() -> None:
    telemetry.forget("sess-y")
    telemetry.marks("sess-y").undo = True
    telemetry.note_binding_warnings("sess-y", ["CANARY: not a known sentence"])
    assert telemetry.take_turn_marks("sess-y") == {
        "undo": True,
        "to_long": False,
        "manual_binding_changed": False,
        "binding_warnings": ["other"],
        "conversion": "none",
    }
    assert telemetry.take_turn_marks("sess-y")["undo"] is False
    telemetry.forget("sess-y")


@pytest.mark.parametrize(
    ("notes", "outcome"),
    [
        ([], "none"),
        (["asked"], "asked"),
        (["asked", "date"], "date"),  # the block listed it before the first model call, and the root made it
        (["asked", "index", "asked"], "index"),  # the next model call in the turn changes nothing
        (["number"], "number"),
    ],
)
def test_a_turn_reports_one_conversion_outcome(notes: list[telemetry.ConversionOutcome], outcome: str) -> None:
    telemetry.forget("sess-c")
    for note in notes:
        telemetry.note_conversion("sess-c", note)

    assert telemetry.take_turn_marks("sess-c")["conversion"] == outcome
    assert telemetry.take_turn_marks("sess-c")["conversion"] == "none"
    telemetry.forget("sess-c")


def test_the_conversion_outcome_is_a_closed_enum() -> None:
    event = telemetry.ChatTurn(kind="prep", action="summarize_data", conversion="index")  # type: ignore[arg-type]

    assert event.model_dump()["conversion"] == "index"
    with pytest.raises(ValidationError):
        telemetry.ChatTurn(kind="prep", action="summarize_data", conversion="Month (date)")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("reply", "asked"),
    [("Shall I make it dark?", True), ("Fertig. Soll ich die Achsen tauschen?**", True), ("Done.", False), ("", False)],
)
def test_a_question_is_a_bool(reply: str, asked: bool) -> None:
    assert telemetry.ends_with_question(reply) is asked


def test_buckets() -> None:
    assert [telemetry.size_bucket(n) for n in (10, 5_000, 50_000, 500_000, 2_000_000)] == [
        "lt1k",
        "1k_10k",
        "10k_100k",
        "100k_1m",
        "ge1m",
    ]
    assert [telemetry.missing_bucket(m, 100) for m in (0, 4, 30, 31)] == ["none", "lt5", "5_30", "gt30"]
    assert [telemetry.categories_bucket(n) for n in (5, 6, 50, 51)] == ["le5", "6_12", "13_50", "gt50"]
    assert [telemetry.score_bucket(s) for s in (None, 49, 69, 75, 89, 90)] == [
        None,
        "lt50",
        "50_69",
        "70_79",
        "80_89",
        "90_plus",
    ]


@pytest.mark.parametrize(
    ("stderr", "kwargs", "expected"),
    [
        ('  File "plot.py", line 3\nSyntaxError: invalid syntax', {}, "syntax"),
        (f"Traceback\nKeyError: '{CELL_CANARY}'", {}, "key"),
        ("Traceback\nNameError: name 'x' is not defined", {}, "name"),
        ("", {"timed_out": True}, "timeout"),
        ("", {"reason": "memory"}, "memory"),
        ("Traceback\nZeroDivisionError: division by zero", {}, "other"),
    ],
)
def test_sandbox_failures_are_classes(stderr: str, kwargs: dict[str, Any], expected: str) -> None:
    output = ThemeOutput(theme="light", exit_code=1, stderr_tail=stderr, **kwargs)
    assert telemetry.sandbox_failure(output) == expected


def test_a_clean_render_is_no_failure() -> None:
    assert telemetry.sandbox_failure(ThemeOutput(theme="light", exit_code=0, png=b"png")) is None


def test_input_formats() -> None:
    assert telemetry.input_format("json_records") == "json"
    assert telemetry.input_format("json_records", warnings=["fields_beside_records_to_notes"]) == "api_json"
    assert telemetry.input_format("semicolon") == "semicolon"
    assert telemetry.input_format("csv", convert_kind="xlsx") == "xlsx"
    assert telemetry.input_format(None) == "other"


def test_spec_fit() -> None:
    assert telemetry.spec_fit(complete=True, bound=2, reshape=False) == "direct"
    assert telemetry.spec_fit(complete=True, bound=2, reshape=True) == "needs_reshape"
    assert telemetry.spec_fit(complete=False, bound=1, reshape=False) == "missing_role"
    assert telemetry.spec_fit(complete=False, bound=0, reshape=False) == "incompatible"


def test_the_harness_tags_its_lines(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    ledger = RequestLedger(session_id="s1", spec_id="scatter-basic", library="matplotlib")
    with telemetry.harness():
        record = telemetry.write(telemetry.Outcome, ledger, action="saved_session")
    after = telemetry.write(telemetry.Outcome, ledger, action="saved_session")
    assert record is not None and record["source"] == "harness"
    assert after is not None and after["source"] == "live"


async def test_a_live_request_beside_a_harness_run_stays_live() -> None:
    """The source is a context variable: a harness run in another task of the same loop tags only its own lines."""
    import asyncio

    ledger = RequestLedger(session_id="s1", spec_id="scatter-basic", library="matplotlib")
    inside, release = asyncio.Event(), asyncio.Event()
    records: list[dict[str, Any] | None] = []

    async def harness_run() -> None:
        with telemetry.harness():
            records.append(telemetry.write(telemetry.Outcome, ledger, action="copied_code"))
            inside.set()
            await release.wait()

    task = asyncio.create_task(harness_run())
    await inside.wait()
    live = telemetry.write(telemetry.Outcome, ledger, action="copied_image")
    release.set()
    await task
    assert records[0] is not None and records[0]["source"] == "harness"
    assert live is not None and live["source"] == "live"


def test_the_harness_source_is_restored_after_a_failure() -> None:
    ledger = RequestLedger(session_id="s1", spec_id="scatter-basic", library="matplotlib")
    with pytest.raises(RuntimeError), telemetry.harness():
        raise RuntimeError("the eval run failed")
    record = telemetry.write(telemetry.Outcome, ledger, action="saved_session")
    assert record is not None and record["source"] == "live"


# --- The fields of 2026-10-30 ---------------------------------------------------------------


async def test_every_line_of_a_fanout_session_is_filed_as_fanout(
    client: httpx.AsyncClient, swap_models, caplog: pytest.LogCaptureFixture
) -> None:
    """The admin's fan-out marks the session at its opening; every event of it carries the source, so each
    `source = 'live'` filter (the views, the /debug card) leaves the test sessions out."""
    caplog.set_level(logging.INFO)
    swap_models("gemini", default_script())
    sid = await plot_session(client, source="fanout")
    assert (
        await client.post(f"/v1/sessions/{sid}/outcome", headers=HEADERS, json={"action": "copied_code"})
    ).is_success
    live = await open_session(client)
    assert (
        await client.post(f"/v1/sessions/{live}/outcome", headers=HEADERS, json={"action": "copied_code"})
    ).is_success

    lines = telemetry_lines(caplog)
    fanout, (plain,) = lines[:-1], lines[-1:]
    assert [line["event"] for line in fanout] == ["data_input", "pipeline_run", "chat_turn", "outcome"]
    assert {line["source"] for line in fanout} == {"fanout"} and plain["source"] == "live"
    # The harness keeps its own source, also for a fan-out session.
    ledger = RequestLedger(session_id="s1", spec_id="scatter-basic", library="matplotlib", fanout=True)
    with telemetry.harness():
        record = telemetry.write(telemetry.Outcome, ledger, action="saved_session")
    assert record is not None and record["source"] == "harness"


@pytest.mark.parametrize("source", ["live", "harness", "Fanout", MESSAGE_CANARY, ""])
async def test_the_session_source_is_a_closed_set(client: httpx.AsyncClient, source: str) -> None:
    response = await client.post("/v1/sessions", headers=HEADERS, json=session_body(source=source))
    assert response.status_code == 422


async def test_the_turn_records_the_language_as_the_turn_left_it(
    client: httpx.AsyncClient, swap_models, judge, caplog: pytest.LogCaptureFixture
) -> None:
    """A German message only offers German (`default`); the accepted offer reads `offer`, and the root's
    `set_language` inside a run is read after it. A later choice outside the table is `other`."""
    from agents.anyplot.models import JudgeVerdict

    caplog.set_level(logging.INFO)
    script = {
        "root": [
            {"text": "Sure."},
            {"text": "Gern."},
            {"call": "set_language", "args": {"language": "fr"}},
            {"text": "Bien."},
            {"text": "Okay."},
        ]
    }
    swap_models("gemini", script)
    judge.script = [JudgeVerdict(verdict="in_scope", lang="de")] * 2 + [JudgeVerdict(verdict="in_scope", lang="fr")]
    sid = await open_session(client)

    async def say(text: str) -> None:
        assert (await client.post(f"/v1/sessions/{sid}/messages", headers=HEADERS, json={"text": text})).is_success

    async def pick(body: dict[str, str]) -> None:
        assert (await client.put(f"/v1/sessions/{sid}/language", headers=HEADERS, json=body)).status_code == 200

    await say("Mach es")
    await pick({"language": "de", "via": "offer"})
    await say("weiter")
    await say("en français, s'il te plaît")
    await pick({"language": "Swedish"})
    await say("go on")

    turns = [(line["plot_language"], line["language_source"]) for line in lines_of(caplog, "chat_turn")]
    assert turns == [("en", "default"), ("de", "offer"), ("fr", "chosen"), ("other", "chosen")]
    assert "Swedish" not in json.dumps(telemetry_lines(caplog))


async def test_the_language_offers_and_picks_write_content_free_lines(
    client: httpx.AsyncClient, swap_models, judge, caplog: pytest.LogCaptureFixture
) -> None:
    """`language_offer`: one line per offer the page is sent (`shown`, from a paste or a typed message), per offer
    taken (`offer`) and per pick in the header (`header`), the language as a closed code and nothing else."""
    from agents.anyplot.models import JudgeVerdict

    caplog.set_level(logging.INFO)
    swap_models("gemini", {"root": [{"text": "Sure."}, {"text": "Okay."}]})
    judge.script = [JudgeVerdict(verdict="in_scope", lang="fr")] + [JudgeVerdict(verdict="in_scope", lang="de")] * 2
    sid = await open_session(client)
    pasted = await client.post(f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": "x,y\n1,2\n2,3\n"})
    assert pasted.json()["language"]["offer"] == {"language": "fr", "basis": "data"}
    for text in (f"Mach es {MESSAGE_CANARY}", "Und noch einmal"):  # the second offers nothing: German came once
        assert (await client.post(f"/v1/sessions/{sid}/messages", headers=HEADERS, json={"text": text})).is_success

    for body in ({"language": "de", "via": "offer"}, {"language": "Swedish"}):
        assert (await client.put(f"/v1/sessions/{sid}/language", headers=HEADERS, json=body)).status_code == 200

    lines = lines_of(caplog, "language_offer")
    assert [(line["via"], line["language"]) for line in lines] == [
        ("shown", "fr"),
        ("shown", "de"),
        ("offer", "de"),
        ("header", "other"),
    ]
    # The envelope's keys and the event's own: nothing else reaches the line.
    assert {key for line in lines for key in line} == {
        *telemetry._Envelope.model_fields,
        "schema",
        "event",
        "via",
        "language",
    } - {"schema_"}
    assert "Swedish" not in json.dumps(lines) and MESSAGE_CANARY not in json.dumps(lines)


@pytest.mark.parametrize(
    ("language", "code"),
    [("en", "en"), ("Deutsch", "de"), ("German", "de"), ("JA", "ja"), ("Polski", "pl"), ("sv", "other"), (None, None)],
)
def test_the_plot_language_is_a_closed_code(language: str | None, code: str | None) -> None:
    assert telemetry.plot_language(language) == code
    assert telemetry.plot_language(f"Klingon {MESSAGE_CANARY}"[:40]) == "other"


def test_the_plot_languages_are_the_named_languages() -> None:
    from agents.anyplot.language import COMMON_LANGUAGES, ENGLISH_NAMES

    assert set(get_args(telemetry.PlotLanguage)) == {*ENGLISH_NAMES, "other"}
    assert set(COMMON_LANGUAGES) <= set(get_args(telemetry.PlotLanguage))


def test_the_language_sources_are_the_sessions() -> None:
    from agents.anyplot import language

    assert set(get_args(telemetry.LanguageSource)) == set(get_args(language.LanguageSource)) == language.SOURCES


async def test_a_run_records_its_attempts_and_their_causes_without_their_text(
    client: httpx.AsyncClient, swap_models, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An edit that matches nothing, then a banned import, then the plan that works: the stages in order, the
    failure kind and the rule id, and none of the plan's text."""
    from agents.anyplot.settings import get_settings

    from .fakes import SCATTER_PLAN

    monkeypatch.setenv("AGENT_MAX_ATTEMPTS", "3")
    get_settings.cache_clear()
    caplog.set_level(logging.INFO)
    missing = {**SCATTER_PLAN, "edits": [{"find": f"{MESSAGE_CANARY} not in the code", "replace": "x"}]}
    first, *rest = SCATTER_PLAN["edits"]
    importing = {**first, "replace": f"import subprocess  # {CELL_CANARY}\n{first['replace']}"}
    banned = {**SCATTER_PLAN, "edits": [importing, *rest]}
    swap_models("gemini", default_script(plans=[missing, banned, SCATTER_PLAN]))
    await plot_session(client)

    (run,) = lines_of(caplog, "pipeline_run")
    assert run["status"] == "ok"
    assert run["stages"] == ["edit_apply", "validator", "reviewer_ok"]
    assert (run["edit_failures"], run["validator_rules"]) == (["zero_match"], ["banned-import"])
    assert run["round_scores"] == ["unscored", "unscored", "unscored"]
    raw = json.dumps(telemetry_lines(caplog))
    for canary in (MESSAGE_CANARY, CELL_CANARY, "subprocess", COLUMN_CANARY):
        assert canary not in raw, canary


def test_round_scores_keep_the_round_number_by_position() -> None:
    from agents.anyplot.pipeline import Run, _round_scores
    from agents.anyplot.schemas import Round

    run = Run(view=cast(Any, None), dataset=cast(Any, None))
    run.rounds = [Round(attempt=1, outcome="render_failed"), Round(attempt=2, outcome="ok")]
    run.round_scores = {2: 86}
    assert _round_scores(run) == ["unscored", "80_89"]
    run.round_scores = {1: 72, 2: 93}
    assert _round_scores(run) == ["70_79", "90_plus"]


def test_unknown_ids_are_other_and_never_drop_a_line() -> None:
    rules = telemetry.closed_set(
        ["banned-import", f"new-rule-{MESSAGE_CANARY}", "banned-import"], get_args(telemetry.ValidatorRule)
    )
    assert rules == ["banned-import", "other"]
    assert telemetry.build(telemetry.PipelineRun, run_index=1, base="catalogue", status="ok", validator_rules=rules)
    assert telemetry.readiness("blocked") is None and telemetry.readiness("coupled") == "coupled"
    # A sequence keeps its order and its repeats; only the unknown entry becomes `other`.
    stages = telemetry.closed_list(
        ["adapter_truncated", f"new_stage_{MESSAGE_CANARY}", "adapter_truncated", "reviewer_ok"],
        get_args(telemetry.PipelineStage),
    )
    assert stages == ["adapter_truncated", "other", "adapter_truncated", "reviewer_ok"]
    assert telemetry.build(telemetry.PipelineRun, run_index=1, base="catalogue", status="ok", stages=stages)


def test_the_stages_are_the_pipeline_stages() -> None:
    """Every stage the pipeline can end an attempt or a run with (`pipeline.Stage`, the type of `Run.stage` and
    `Run.stages`) is a telemetry stage; an unknown one is `other`."""
    from agents.anyplot import pipeline

    assert set(get_args(telemetry.PipelineStage)) == {*get_args(pipeline.Stage), "other"}
    assert set(pipeline.ROUND_OUTCOMES) == set(get_args(pipeline.Stage))  # the page's table names each one


async def test_a_library_switch_keeps_the_fanout_source(
    client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    """The mark is written once at the opening; a library switch writes the opening state again, which must not drop
    it: the lines after the switch stay `fanout`, under the new library."""
    caplog.set_level(logging.INFO)
    sid = await open_session(client, source="fanout")
    switched = await client.post(
        f"/v1/sessions/{sid}/library",
        headers=HEADERS,
        json={"library": "seaborn", "snapshot": snapshot_from_repo("scatter-basic", "seaborn").model_dump()},
    )
    assert switched.status_code == 200, switched.text
    assert (await client.post(f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": CANARY_DATA})).is_success
    assert (
        await client.post(f"/v1/sessions/{sid}/outcome", headers=HEADERS, json={"action": "saved_session"})
    ).is_success

    lines = telemetry_lines(caplog)
    assert [(line["event"], line["library"], line["source"]) for line in lines] == [
        ("plot_switch", "seaborn", "fanout"),  # the switch's own line names the target, `from_library` the source
        ("data_input", "seaborn", "fanout"),
        ("outcome", "seaborn", "fanout"),
    ]
    switch = lines[0]
    assert switch["from_library"] == "matplotlib" and switch["switch_source"] == "menu"
    assert (switch["library_changed"], switch["spec_changed"], switch["carried_count"]) == (True, False, 0)


async def test_a_cancelled_turn_records_the_language_the_turn_set(
    runtime: Runtime, client: httpx.AsyncClient, swap_models, judge, caplog: pytest.LogCaptureFixture
) -> None:
    """A client that goes mid-turn closes the stream (Starlette closes the body generator): the line is still
    written, as `cancelled`, and its language fields come from the session after the turn's work, so the root's
    `set_language` of that turn is in it."""
    from agents.anyplot.models import JudgeVerdict
    from agents.main import MessageBody, post_message

    caplog.set_level(logging.INFO)
    swap_models(
        "gemini", {"root": [{"call": "set_language", "args": {"language": "Deutsch"}}, {"text": "Gern gemacht."}]}
    )
    judge.script = [JudgeVerdict(verdict="in_scope", lang="de")]
    sid = await open_session(client)

    response = await post_message(sid, MessageBody(text="Auf Deutsch bitte"), USER, "public", runtime, "req-cancelled")
    stream = cast(AsyncIterator[str], response.body_iterator)
    chunks = []
    async for chunk in stream:
        chunks.append(chunk)
        if "Gern gemacht." in chunk:  # the reply streamed: `set_language` ran before it
            break
    await stream.aclose()  # the client went before `done`

    assert not any("event: done" in chunk for chunk in chunks)
    (turn,) = lines_of(caplog, "chat_turn")
    assert turn["error"] == "cancelled" and turn["kind"] == "error"
    assert (turn["plot_language"], turn["language_source"]) == ("de", "chosen")
    assert sid not in runtime.active  # the run is released at once


def test_the_edit_failures_are_the_edit_failure_kinds() -> None:
    from agents.anyplot.code.edits import FAILURE_KINDS

    assert set(get_args(telemetry.EditFailure)) == {*FAILURE_KINDS, "other"}


VALIDATORS = [
    Path(__file__).resolve().parents[4] / "agents" / "anyplot" / "code" / "validate.py",
    *sorted((Path(__file__).resolve().parents[4] / "agents" / "anyplot" / "code" / "profiles").glob("*/validate.py")),
]


def validator_rule_ids() -> set[str]:
    """Every rule id a validator writes: the first argument of each `add(...)` and `Finding(...)` that is a string, and
    the values of the `protected` tables whose rule goes to `add` by name."""
    ids: set[str] = set()
    for path in VALIDATORS:
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", None)
            first = node.args[0]
            if name in ("add", "Finding") and isinstance(first, ast.Constant) and isinstance(first.value, str):
                ids.add(first.value)
            elif isinstance(node.func, ast.Attribute) and node.func.attr == "append" and isinstance(first, ast.Tuple):
                head = first.elts[0] if first.elts else None
                if isinstance(head, ast.Constant) and isinstance(head.value, str) and "-" in head.value:
                    ids.add(head.value)
    return ids - {""}


def test_the_validator_rules_are_the_validators_rule_ids() -> None:
    """A rule a validator adds without the telemetry knowing it reads `other`: this names it."""
    found = validator_rule_ids() | {"literal-budget"}
    assert len(VALIDATORS) >= 4 and {"banned-import", "dataset-package", "markup-code"} <= found
    assert set(get_args(telemetry.ValidatorRule)) == {*found, "other"}


def test_the_reviewer_modes_and_readiness_are_the_settings() -> None:
    from agents.anyplot.code.readiness import ReadinessStatus
    from agents.anyplot.settings import ReviewerMode
    from agents.anyplot.sub_agents.reviewer import REVIEWER_MODES

    assert set(get_args(telemetry.ReviewerMode)) == set(get_args(ReviewerMode)) == set(REVIEWER_MODES)
    assert set(get_args(telemetry.Readiness)) == set(get_args(ReadinessStatus)) - {"blocked"}


def test_the_loader_codes_are_the_column_kinds() -> None:
    from dataclasses import fields

    from agents.anyplot.data.kinds import ColumnKinds
    from agents.anyplot.pipeline import LOADER_CODES

    assert LOADER_CODES == get_args(telemetry.LoaderNote)
    assert {item.name for item in fields(ColumnKinds)} - {"kinds"} == set(LOADER_CODES)


@pytest.mark.parametrize(
    ("library", "codes"),
    [("matplotlib", []), ("ggplot2", ["inexact", "offset"]), ("makie", ["submillisecond", "offset"])],
)
def test_the_loader_codes_ask_the_runtime_and_name_no_column(library: str, codes: list[str]) -> None:
    """Each runtime says which of the data's cells its loader changes; the line gets the codes, never the notes."""
    from agents.anyplot.data.kinds import ColumnKinds
    from agents.anyplot.pipeline import loader_codes
    from agents.anyplot.render.runtimes import runtime_for

    kinds = ColumnKinds(
        kinds={COLUMN_CANARY: "big-integer", "When": "datetime"},
        inexact={COLUMN_CANARY: 4},
        submillisecond={"When": 2},
        offset={"When": 7},
    )
    found = loader_codes(runtime_for(library), kinds)
    assert found == codes
    record = telemetry.build(telemetry.PipelineRun, run_index=1, base="catalogue", status="ok", loader_notes=found)
    assert record is not None and COLUMN_CANARY not in record.model_dump_json()
    assert loader_codes(runtime_for(library), ColumnKinds(kinds={"x": "integer"})) == []
    assert loader_codes(runtime_for(library), None) == []


def test_thoughts_are_a_part_of_the_output_and_unknown_for_the_judges() -> None:
    ledger = RequestLedger()
    ledger.book_step("adapter_matplotlib", model="gemini-3.8-flash", usage={"candidates": 40, "thoughts": 60}, cached=0)
    ledger.book_judge(100, 5)
    adapter, judge = telemetry.step_tokens(
        ledger.steps, steps=("adapter", "judge"), judge_model="gemini-3.5-flash-lite"
    )
    assert (adapter["output"], adapter["thoughts"]) == (100, 60)
    assert (judge["output"], judge["thoughts"]) == (5, None)
    assert telemetry.StepTokens(**adapter).thoughts == 60


def plot_events(text: str) -> list[dict[str, Any]]:
    """The data of every `plot` event of an SSE answer."""
    blocks = [dict(line.split(": ", 1) for line in block.splitlines() if ": " in line) for block in text.split("\n\n")]
    return [json.loads(block["data"]) for block in blocks if block.get("event") == "plot"]


async def test_a_run_names_the_version_its_outcomes_name(
    client: httpx.AsyncClient, swap_models, services: Services, caplog: pytest.LogCaptureFixture
) -> None:
    """`pipeline_run.version` is the version store's number: the one the `plot` event hands the page and the page
    sends back as `outcome.version`, so a review score joins exactly the version a user took away. A run that ships
    nothing names none."""
    from .fakes import ROOT_REPLY, SCATTER_PLAN, VERDICT_OK

    caplog.set_level(logging.INFO)
    swap_models(
        "gemini",
        {
            # Three plot turns: the one before the data, then two that ship.
            "root": [{"call": "plot_pipeline", "args": {}}, {"text": ROOT_REPLY}] * 3,
            "adapter": [{"json": SCATTER_PLAN}] * 2,
            "reviewer": [{"json": VERDICT_OK}] * 2,
        },
    )
    sid = await open_session(client)
    # Asked before the data is there: a run that ships nothing.
    assert (
        await client.post(f"/v1/sessions/{sid}/messages", headers=HEADERS, json={"action": "create_plot"})
    ).is_success
    assert (await client.post(f"/v1/sessions/{sid}/dataset", headers=HEADERS, json={"text": CANARY_DATA})).is_success
    assert (await client.post(f"/v1/sessions/{sid}/dataset/confirm", headers=HEADERS)).is_success
    shown = []
    for _ in range(2):
        turn = await client.post(f"/v1/sessions/{sid}/messages", headers=HEADERS, json={"action": "create_plot"})
        shown += [plot["version"] for plot in plot_events(turn.text)]
    beacon = await client.post(
        f"/v1/sessions/{sid}/outcome", headers=HEADERS, json={"action": "downloaded_png", "version": shown[-1]}
    )
    assert beacon.status_code == 204

    not_ready, *runs = lines_of(caplog, "pipeline_run")
    assert (not_ready["status"], not_ready["version"]) == ("not_ready", None)
    assert [run["version"] for run in runs] == shown == [1, 2]
    assert [version.number for version in services.versions.all(sid)] == shown
    (outcome,) = lines_of(caplog, "outcome")
    assert outcome["version"] == runs[-1]["version"] and outcome["library"] == runs[-1]["library"]
    assert outcome["session"] == runs[-1]["session"]


def test_one_version_limit_and_a_run_past_it_still_writes_its_line(caplog: pytest.LogCaptureFixture) -> None:
    """Review of #12477: `outcome.version` and the routes stop at `MAX_AGENT_VERSION`, so `pipeline_run.version` does
    too; a run that shipped a version past it (no route or outcome could name it) writes its line without a version
    rather than no line."""
    from types import SimpleNamespace

    from agents.anyplot.pipeline import Run, _telemetry_run
    from agents.anyplot.schemas import PlotResult
    from agents.main import OutcomeBody
    from core.constants import MAX_AGENT_VERSION

    for model in (telemetry.Outcome, OutcomeBody):
        assert model(action="copied_code", version=MAX_AGENT_VERSION).version == MAX_AGENT_VERSION
        with pytest.raises(ValidationError):
            model(action="copied_code", version=MAX_AGENT_VERSION + 1)
    assert [telemetry.version_number(n) for n in (None, 0, 1, MAX_AGENT_VERSION, MAX_AGENT_VERSION + 1)] == [
        None,
        None,
        1,
        MAX_AGENT_VERSION,
        None,
    ]
    assert (
        telemetry.build(
            telemetry.PipelineRun, run_index=1, base="catalogue", status="ok", version=MAX_AGENT_VERSION + 1
        )
        is None
    )  # the field itself is bounded: the pipeline maps first

    caplog.set_level(logging.INFO)
    view = SimpleNamespace(library="matplotlib", readiness="clean")
    run = Run(view=cast(Any, view), dataset=cast(Any, None))
    ledger = RequestLedger(session_id="s-big", spec_id="scatter-basic", library="matplotlib", turn=1)
    result = PlotResult(status="ok", attempts=1, version=MAX_AGENT_VERSION + 1)
    _telemetry_run(ledger, "s-big", "inv-big", run, result, 1.0)
    (line,) = lines_of(caplog, "pipeline_run")
    assert (line["status"], line["version"]) == ("ok", None)
    telemetry.forget("s-big")


async def test_the_run_prompt_hashes_are_the_bundle_hashes(
    client: httpx.AsyncClient, swap_models, caplog: pytest.LogCaptureFixture
) -> None:
    """A run's `adapter_prompt` and `reviewer_prompt` are the feedback bundle's hashes of the same instructions, and
    the bundle hashes both reviewer modes (`reviewer_catalogue` since 2026-10-30), so a catalogue rubric change shows
    in a case's `prompt_hash` too."""
    from agents.anyplot.pipeline import _prompt_hashes as run_hashes
    from agents.main import _prompt_hashes as bundle_hashes

    caplog.set_level(logging.INFO)
    swap_models("gemini", default_script())
    sid = await plot_session(client)
    bundle = (await client.get(f"/v1/sessions/{sid}/bundle", headers=HEADERS)).json()["config"]["prompt_hashes"]
    (run,) = lines_of(caplog, "pipeline_run")
    assert run["adapter_prompt"] == bundle["adapter_matplotlib"]
    assert run["reviewer_prompt"] == bundle["reviewer"]  # the conftest's checklist mode
    assert run_hashes("matplotlib", "catalogue")["reviewer_prompt"] == bundle_hashes()["reviewer_catalogue"]
    assert bundle["reviewer_catalogue"] != bundle["reviewer"]


@pytest.mark.parametrize(
    ("event", "view"),
    [
        (telemetry.PipelineRun, "pipeline_runs"),
        (telemetry.ChatTurn, "chat_turns"),
        (telemetry.PlotSwitch, "plot_switches"),
        (telemetry.LanguageOffer, "language_offers"),
    ],
)
def test_every_field_has_its_typed_column_in_the_views(event: type[telemetry._Event], view: str) -> None:
    """`agents/telemetry/views/02_event_views.sql` reads every field of the line, so a field added to the model (the
    limit fields of 2026-11-01 among them) cannot be forgotten in the view a report reads."""
    sql = (Path(__file__).resolve().parents[4] / "agents" / "telemetry" / "views" / "02_event_views.sql").read_text()
    body = sql.split(f"`anyplot.agent_telemetry.{view}` AS", 1)[1].split("CREATE OR REPLACE VIEW", 1)[0]

    missing = [name for name in event.model_fields if name != "event" and not re.search(rf"payload\.{name}\b", body)]
    assert missing == [], f"{view} lacks {missing}"
