"""Keep the test suite away from production: no address of it in the environment, and no real connection.

`tests/conftest.py` imports this module before anything else and registers it as a pytest plugin. It works in two
layers, because neither is enough alone.

The variables that name production are set to an empty text when this module is imported. Deleting them would not do:
`api/main.py` loads the checkout's `.env` and `core/config.py` reads it, and both fill a missing variable while they
leave an empty one alone. Processes that a test starts inherit the empty variables.

A connection to anything but this process's own servers is refused, and the test that tried it fails, also when the
code under test catches the refusal. That covers a test that sets a database URL itself, and a proxy to the production
database on a local port. Two things are out of its sight: the connections of a process that a test starts, and those
of a C library with sockets of its own (gRPC, uvloop). For both, only the empty variables help.
"""

from __future__ import annotations

import ipaddress
import os
import socket
import sys
import traceback
from collections.abc import Generator, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]

DATABASE_VARIABLES = ("DATABASE_URL", "INSTANCE_CONNECTION_NAME")
"""Each of the two is enough for `core/database/connection.py` to open the production database."""

SETTINGS_VARIABLES = (
    "ADMIN_TOKEN",
    "AGENT_SERVICE_URL",
    "AGENT_TELEMETRY_DATASET",
    "AGENT_USER_ID_KEY",
    "CACHE_INVALIDATE_TOKEN",
    "CF_ACCESS_AUD",
    "CF_ACCESS_TEAM_DOMAIN",
    "MACHINE_READS_DATASET",
    "ORIGIN_SECRET",
    "PLAUSIBLE_API_KEY",
    "TURNSTILE_SECRET_KEY",
)
"""The settings of `core/config.py` without a default: the secrets, and the addresses of other services. The code reads
an empty one as unset. `tests/unit/test_production_guard.py` fails when a new one is missing here."""


class RealConnectionError(RuntimeError):
    """A test tried to leave its own process. Not an `OSError`, so no retry loop takes it for a network fault."""


_servers: set[int] = set()
"""The descriptors this process bound. Not the socket objects: TLS and uvloop take the descriptor over and drop them."""

_allowed: set[tuple[str, int]] = set()
"""Host names, addresses and socket directories, each with its port, that `allow_server` opened."""

_refused: list[str] = []
"""What was refused since the last look, with the line of this repository that asked for it."""


def empty_production_variables() -> None:
    """Empty every variable that names production, and switch `load_dotenv` off for this process and its children.

    pydantic-settings ignores case and takes the last spelling in `os.environ`, so every other spelling goes. A `.env`
    could bring one back, which is why `load_dotenv` is off too.
    """
    names = DATABASE_VARIABLES + SETTINGS_VARIABLES
    for name in [name for name in os.environ if name.upper() in names]:
        del os.environ[name]
    os.environ.update(dict.fromkeys(names, ""))
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"


@contextmanager
def allow_server(url: str) -> Iterator[None]:
    """Let connections through to the server of a database URL: for the E2E tests and the database of their own.

    `?host=` and `?port=` win over the part before the path, as in asyncpg. The host can be a socket directory.
    """
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query))
    host = query.get("host") or parts.hostname or "localhost"
    port = int(query.get("port") or parts.port or 5432)
    _allowed.add((host, port))
    try:
        with suppress(OSError):  # a host nobody knows: the connection itself reports that better
            _allowed.update((info[4][0], port) for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM))
        yield
    finally:
        _allowed.clear()


def take_refused() -> list[str]:
    """What was refused since the last call."""
    taken = _refused[:]
    _refused.clear()
    return taken


def _address(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """The host as an address, or nothing when it is a name."""
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        return None


def _own_ports() -> Iterator[int]:
    """The TCP ports this process listens on: what a test may connect to."""
    for descriptor in list(_servers):
        with suppress(OSError):  # closed by now, or reused for something else
            server = socket.socket(fileno=descriptor)
            try:
                listens = server.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN)
                if listens and server.family in (socket.AF_INET, socket.AF_INET6):
                    yield server.getsockname()[1]
            finally:
                server.detach()  # the descriptor is only borrowed


def _may_connect(family: int, address: Any) -> bool:
    if family == socket.AF_UNIX:
        # multiprocessing talks through such sockets. PostgreSQL's, and so the Cloud SQL proxy's, has a fixed name.
        directory, name = os.path.split(os.fsdecode(address))
        return not name.startswith(".s.PGSQL.") or (directory, int(name.rpartition(".")[2])) in _allowed
    if family not in (socket.AF_INET, socket.AF_INET6):
        return True
    host, port = address[:2]
    if (host, port) in _allowed:
        return True
    numeric = _address(host)
    on_this_machine = host == "localhost" if numeric is None else numeric.is_loopback
    return on_this_machine and port in _own_ports()


def _may_look_up(host: str | bytes | None, port: Any) -> bool:
    """Whether a name may be resolved. Without this, a test that asks for a real host would pass on a machine that is
    offline, where the lookup fails before the connection. An address needs no lookup: its connection is checked."""
    name = host.decode() if isinstance(host, bytes) else host
    return not name or name == "localhost" or _address(name) is not None or (name, port) in _allowed


def _asked_by() -> str:
    """The innermost line of this repository on the stack, as ` (from api/main.py:12)`, or nothing in a helper thread."""
    for frame in reversed(traceback.extract_stack()):
        path = Path(frame.filename)
        if path.is_relative_to(REPO_ROOT) and "site-packages" not in path.parts and frame.filename != __file__:
            return f" (from {path.relative_to(REPO_ROOT)}:{frame.lineno})"
    return ""


def _guard(event: str, args: tuple[Any, ...]) -> None:
    """The audit hook: remember this process's servers, refuse every other connection and lookup."""
    if event == "socket.bind":
        _servers.add(args[0].fileno())
        return
    if event == "socket.connect":
        target, allowed = args[1], _may_connect(args[0].family, args[1])
    elif event == "socket.getaddrinfo":
        target, allowed = args[:2], _may_look_up(args[0], args[1])
    else:
        return
    if not allowed:
        _refused.append(f"{event} {target}{_asked_by()}")
        raise RealConnectionError(f"the test suite opens no real connection: {event} {target}")


def _complaint() -> str | None:
    refused = take_refused()
    if not refused:
        return None
    return "\n".join(
        ["the test reached for a real server, which tests/production_guard.py refuses:", *dict.fromkeys(refused)]
    )


def _checked() -> Generator[None, Any, Any]:
    """Run one phase of a test and fail it when something in it was refused, whatever the phase made of that.

    A phase that fails by itself keeps its own error and traceback, with the refusal as a note. So Ctrl-C still stops
    the run.
    """
    try:
        result = yield
    except pytest.skip.Exception:
        if complaint := _complaint():
            pytest.fail(complaint, pytrace=False)
        raise
    except BaseException as error:
        if complaint := _complaint():
            error.add_note(complaint)
        raise
    if complaint := _complaint():
        pytest.fail(complaint, pytrace=False)
    return result


@pytest.hookimpl(wrapper=True)
def pytest_runtest_setup() -> Generator[None, Any, Any]:
    return (yield from _checked())


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call() -> Generator[None, Any, Any]:
    return (yield from _checked())


@pytest.hookimpl(wrapper=True)
def pytest_runtest_teardown() -> Generator[None, Any, Any]:
    return (yield from _checked())


@pytest.hookimpl(wrapper=True)
def pytest_make_collect_report() -> Generator[None, pytest.CollectReport, pytest.CollectReport]:
    """Blame the module that connects while it is imported, instead of the first test that runs."""
    report = yield
    if complaint := _complaint():
        report.longrepr = f"{report.longrepr}\n\n{complaint}" if report.failed else complaint
        report.outcome = "failed"
    return report


empty_production_variables()
sys.addaudithook(_guard)
