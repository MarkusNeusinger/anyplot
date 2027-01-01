"""`core.service_logs`: no exception text, foreign message or warning text reaches a server log.

The rules change process-wide hooks and act only with `K_SERVICE` set, so the tests of the sinks run in a process of
their own and read what it really wrote to stdout and stderr, under each service's own logging setup.
"""

import io
import logging
import os
import re
import subprocess
import sys
import threading
import warnings
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from core.service_logs import HOOKS, MAX_CHAIN, MAX_FRAMES, MAX_GROUP, content_free_traceback, keep_content_out_of_logs


REPO_ROOT = Path(__file__).resolve().parents[3]
CANARY = "CANARYsalary"
SERVICES = ("api.main", "agents.main", "agents.renderer.main")

SINKS = """
import ast, asyncio, gc, importlib, json, logging, sys, threading, warnings

importlib.import_module(sys.argv[1])
canary = sys.argv[2]


def failing():
    try:
        json.dumps({canary: float("nan")}, allow_nan=False)  # Python adds a note that quotes the key
    except ValueError as error:
        raise KeyError(canary) from error


class Broken:
    def __del__(self):
        failing()


async def unread():
    await asyncio.wait({asyncio.create_task(asyncio.to_thread(failing))})


try:
    failing()
except KeyError:
    logging.getLogger("uvicorn.error").error("Exception in ASGI application", exc_info=True)
asyncio.run(unread())
gc.collect()
threading.Thread(target=failing).start()
Broken()
warnings.warn(canary, UserWarning)
logging.getLogger(sys.argv[1]).error("two places, one argument: %s %s", canary)
ast.parse("x = '\\\\q" + canary + "'")
"""

FOREIGN = """
import importlib, logging, sys

importlib.import_module(sys.argv[1])
for name in ("google_adk.google.adk.runners", "anthropic._base_client", "concurrent.futures"):
    logging.getLogger(name).error(f"plugin failed: {sys.argv[2]}")
    logging.getLogger(name).error("request failed: %s", sys.argv[2])

# A record that `makeLogRecord` fills in after the factory made it, as a log server or a queue does.
given = {"name": "multiprocessing", "levelno": logging.ERROR, "levelname": "ERROR", "msg": sys.argv[2]}
try:
    raise KeyError(sys.argv[2])
except KeyError:
    logging.getLogger().handle(logging.makeLogRecord({**given, "exc_info": sys.exc_info()}))
logging.getLogger().handle(logging.makeLogRecord({**given, "exc_text": sys.argv[2]}))
"""


API_REQUESTS = """
import asyncio, logging, sys

import httpx

import api.main
from api.mcp.server import mcp_server

canary = sys.argv[2]


async def failing():
    raise KeyError(canary)


api.main.fastapi_app.add_api_route("/failing", failing)


async def requests():
    transport = httpx.ASGITransport(app=api.main.app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/failing", params={"session": canary})).status_code == 500
    try:
        await mcp_server.call_tool("get_tag_values", {"category": canary})
    except Exception as error:
        assert canary in str(error)
    else:
        raise AssertionError("the tool took an unknown category")


asyncio.run(requests())
logging.getLogger("api.main").info("still logged")
"""


def output_of(code: str, service: str, **env: str) -> str:
    """Everything `code` wrote in a fresh interpreter with `service` imported; it must have ended well."""
    done = subprocess.run(
        [sys.executable, "-c", code, service, CANARY],
        cwd=REPO_ROOT,
        env={**os.environ, "ENVIRONMENT": "production", **env},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stdout
    return done.stdout


@pytest.mark.parametrize("service", SERVICES)
def test_no_sink_prints_an_exceptions_text_on_cloud_run(service: str) -> None:
    output = output_of(SINKS, service, K_SERVICE="anyplot-test")

    assert CANARY not in output
    assert "SyntaxWarning" not in output
    # What failed and where stays: uvicorn's line, the unread task's, the thread's and the destructor's.
    assert output.count("KeyError\n") == 4
    assert output.count("caused by ValueError\n") == 4
    assert output.count("in failing\n") == 8
    assert "ERROR asyncio at base_events.py:" in output
    assert "UserWarning at <string>:" in output
    assert re.search(rf"^ERROR {re.escape(service)} at <string>:\d+: not written by \w+\nTypeError\n", output, re.M)


@pytest.mark.parametrize("service", ["agents.main", "agents.renderer.main"])
def test_the_services_that_hold_content_withhold_the_messages_of_foreign_loggers(service: str) -> None:
    output = output_of(FOREIGN, service, K_SERVICE="anyplot-test")

    assert CANARY not in output
    assert output.count("message withheld") == 8
    assert output.count("KeyError\n") == 1 and output.count("traceback withheld\n") == 1
    assert "ERROR google_adk.google.adk.runners at <string>:6: message withheld" in output


def test_a_failed_request_to_the_api_names_its_class_and_line_but_no_text() -> None:
    """Through the real middleware stack, where Starlette hands on a route's exception as its own cause's member."""
    dockerfile = (REPO_ROOT / "api" / "Dockerfile").read_text(encoding="utf-8")
    (rich,) = re.findall(r"^ENV FASTMCP_ENABLE_RICH_LOGGING=(\S+)$", dockerfile, re.MULTILINE)

    output = output_of(API_REQUESTS, "api.main", K_SERVICE="anyplot-test", FASTMCP_ENABLE_RICH_LOGGING=rich)

    assert CANARY not in output  # httpx's line per request would hold it too, in the URL
    assert "Unhandled exception on /failing\nKeyError\n" in output
    assert "in failing\n" in output
    assert "get_tag_values" in output and "ValueError\n" in output
    assert "still logged" in output


def test_a_developers_machine_keeps_the_full_text() -> None:
    assert output_of(SINKS, "agents.renderer.main", K_SERVICE="").count(CANARY) > 4


@pytest.fixture
def installed(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The rules in this process, vouching for the loggers under `ours`, and taken back after the test."""
    factory = logging.getLogRecordFactory()
    monkeypatch.setenv("K_SERVICE", "anyplot-test")
    for owner, name in ((logging, "makeLogRecord"), *((owner, name) for owner, name, _ in HOOKS)):
        monkeypatch.setattr(owner, name, getattr(owner, name))
    with warnings.catch_warnings():
        keep_content_out_of_logs(own=("ours",))
        yield
    logging.setLogRecordFactory(factory)


@pytest.mark.usefixtures("installed")
class TestInstalled:
    """The same rules in this process, one by one."""

    def test_a_second_call_changes_nothing(self) -> None:
        before = logging.getLogRecordFactory()

        keep_content_out_of_logs()

        assert logging.getLogRecordFactory() is before

    def test_a_library_loses_its_message_and_the_service_keeps_its_own(self, caplog: pytest.LogCaptureFixture) -> None:
        logging.getLogger("ours.part").warning("kept %s", "value")
        logging.getLogger("library").warning("lost %s", CANARY)
        logging.getLogger("asyncio").error(CANARY)

        kept, lost, task = caplog.messages
        assert kept == "kept value"
        assert re.fullmatch(r"WARNING library at test_service_logs\.py:\d+: message withheld", lost)
        assert task.startswith("ERROR asyncio at ")

    def test_the_exception_stays_on_the_record_without_its_text(self, caplog: pytest.LogCaptureFixture) -> None:
        error = chained()

        logging.getLogger("ours").error("failed", exc_info=error)

        (record,) = caplog.records
        assert record.exc_info is not None and record.exc_info[1] is error
        assert record.exc_text == content_free_traceback(error)
        assert CANARY not in caplog.text.replace("CANARY)", "")

    def test_a_traceback_that_cannot_be_made_is_withheld(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def fails(exc: BaseException) -> str:
            raise RuntimeError(CANARY)

        monkeypatch.setattr("core.service_logs.content_free_traceback", fails)
        logging.getLogger("ours").error("failed", exc_info=KeyError(CANARY))

        assert caplog.records[0].exc_text == "traceback withheld (RuntimeError)"

    def test_a_record_filled_in_later_is_cleaned_too(self) -> None:
        given = {"name": "library", "levelname": "ERROR", "filename": "part.py", "lineno": 7, "msg": CANARY}

        record = logging.makeLogRecord({**given, "exc_text": CANARY})

        assert record.getMessage() == "ERROR library at part.py:7: message withheld"
        assert record.exc_text == "traceback withheld"

    def test_a_record_that_cannot_be_written_names_its_place(self, capsys: pytest.CaptureFixture[str]) -> None:
        handler = logging.StreamHandler(sys.stderr)

        handler.handle(logging.makeLogRecord({"name": "ours", "msg": "%s %s", "args": (CANARY,)}))

        written = capsys.readouterr().err
        assert "ours at :0: not written by StreamHandler\nTypeError\n" in written
        assert CANARY not in written

    def test_a_record_that_cannot_be_written_never_fails_the_call(self, monkeypatch: pytest.MonkeyPatch) -> None:
        class Gone(io.StringIO):
            def write(self, text: str) -> int:
                raise BrokenPipeError(CANARY)

        for stderr in (None, Gone()):
            monkeypatch.setattr(sys, "stderr", stderr)
            logging.StreamHandler(Gone()).handle(logging.makeLogRecord({"name": "ours", "msg": "text"}))

    def test_warnings_threads_and_destructors_name_class_and_place(self, caplog: pytest.LogCaptureFixture) -> None:
        caplog.set_level(logging.WARNING)
        error = chained()

        def failing() -> None:
            raise error

        class Broken:
            def __del__(self) -> None:
                raise error

        warnings.warn(CANARY, UserWarning, stacklevel=1)
        for target in (failing, sys.exit):
            thread = threading.Thread(target=target)
            thread.start()
            thread.join()
        Broken()

        warned, *failures = caplog.records
        assert re.fullmatch(r"UserWarning at test_service_logs\.py:\d+", warned.getMessage())
        assert [record.getMessage() for record in failures] == ["thread failed", "exception ignored"]
        assert all((record.exc_text or "").startswith("ValueError\n") for record in failures)


def chained() -> BaseException:
    try:
        try:
            raise ConnectionResetError(104, CANARY)
        except OSError:
            int(CANARY)
    except ValueError as error:
        return error
    raise AssertionError("int() took a word")


class TestContentFreeTraceback:
    def test_names_the_classes_the_frames_and_the_context_newest_first(self) -> None:
        lines = content_free_traceback(chained()).splitlines()

        assert lines[0] == "ValueError"
        assert "raised while handling ConnectionResetError [errno=104]" in lines
        assert sum(", in chained" in line for line in lines) == 2
        assert CANARY not in "\n".join(lines).replace("CANARY)", "")

    def test_a_suppressed_context_stays_out(self) -> None:
        try:
            try:
                raise KeyError(CANARY)
            except KeyError:
                raise ValueError(CANARY) from None
        except ValueError as error:
            assert "while handling" not in content_free_traceback(error)

    def test_keeps_the_codes_that_quote_nothing(self) -> None:
        class Refused(Exception):
            sqlstate = "42P01"
            status_code = 429
            code = CANARY

        assert content_free_traceback(Refused()).endswith("Refused [status_code=429, sqlstate=42P01]")

        class Quoting(Exception):
            sqlstate = CANARY

        assert content_free_traceback(Quoting()).endswith("Quoting")

    def test_a_group_shows_where_each_member_failed(self) -> None:
        members = [chained(), chained(), *(KeyError(CANARY) for _ in range(MAX_GROUP))]
        lines = content_free_traceback(ExceptionGroup(CANARY, members)).splitlines()

        assert lines[:2] == ["ExceptionGroup", "  | ValueError"]
        assert lines.count("  | ValueError") == 2
        assert sum(", in chained" in line for line in lines) == 4
        assert lines.count("  | KeyError") == MAX_GROUP - 2
        assert lines[-1] == "  | and 2 more"
        assert CANARY not in "\n".join(lines).replace("CANARY)", "")

    def test_a_member_past_the_limit_keeps_its_class(self) -> None:
        first = error = ValueError(CANARY)
        for _ in range(MAX_CHAIN):
            error.__cause__ = error = ValueError(CANARY)

        assert content_free_traceback(ExceptionGroup(CANARY, [first, KeyError(CANARY)])).endswith("\n  | KeyError")

    def test_groups_in_groups_share_the_limit(self) -> None:
        group: Exception = KeyError(CANARY)
        for _ in range(MAX_CHAIN):
            group = ExceptionGroup(CANARY, [group] * MAX_GROUP)

        lines = content_free_traceback(group).splitlines()
        assert len(lines) <= 1 + MAX_CHAIN * MAX_GROUP  # the outermost group, and the members of each one shown

    def test_a_failure_deep_in_a_library_still_names_the_services_own_line(self) -> None:
        library: dict[str, Callable[[int], float]] = {}
        code = "def deep(depth):\n    return deep(depth - 1) if depth else 1 / 0\n"
        exec(compile(code, str(REPO_ROOT / ".venv/lib/site-packages/library.py"), "exec"), library)

        def asks() -> None:
            library["deep"](MAX_FRAMES)

        with pytest.raises(ZeroDivisionError) as caught:
            asks()

        lines = content_free_traceback(caught.value).splitlines()
        assert lines[0] == "ZeroDivisionError" and lines[1].endswith(", in asks")
        assert sum("test_service_logs.py" in line for line in lines) == 1

    def test_ends_for_a_group_that_leads_back_to_itself(self) -> None:
        error = KeyError(CANARY)
        error.__cause__ = ExceptionGroup(CANARY, [error])

        assert content_free_traceback(error).splitlines() == ["KeyError", "caused by ExceptionGroup", "  | KeyError"]

    def test_ends_for_a_chain_that_loops_and_cuts_a_deep_stack(self) -> None:
        def deep(depth: int) -> None:
            if depth:
                return deep(depth - 1)
            raise ValueError(CANARY)

        with pytest.raises(ValueError) as caught:
            deep(MAX_FRAMES * 2)
        first, second = caught.value, KeyError(CANARY)
        first.__cause__, second.__cause__ = second, first

        text = content_free_traceback(first)
        assert text.count("ValueError\n") == 1
        assert text.count(", in deep") <= MAX_FRAMES
