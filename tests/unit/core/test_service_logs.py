"""`core.service_logs`: no exception text, foreign message or warning text reaches a server log.

The rules change process-wide hooks and act only with `K_SERVICE` set, so the tests of the sinks run in a process of
their own and read what it really wrote to stdout and stderr, under each service's own logging setup.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from core.service_logs import MAX_CHAIN, MAX_FRAMES, MAX_GROUP, content_free_traceback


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
