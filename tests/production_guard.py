"""Keep the test suite away from production: no address of it in the environment, and no real connection.

`tests/conftest.py` imports this module before anything else and registers it as a pytest plugin. It works in two
layers, because neither is enough alone.

The variables that name production are set to an empty text when this module is imported. Deleting them would not do:
`api/main.py` loads the checkout's `.env` and `core/config.py` reads it, and both fill a missing variable while they
leave an empty one alone. Processes that a test starts inherit the empty variables.

A connection to anything but this process's own servers is refused, and the test that tried it fails, also when the
code under test catches the refusal. That covers a test that sets a database URL itself, and a proxy to the production
database on a local port. Two things are out of its sight: the connections of a process that a test starts, and those
of a C library with sockets of its own (gRPC, uvloop). For both, only the empty variables help, and not where a program
reads `.env` with `dotenv_values`, as the maintenance scripts do: test those in this process.

It guards the database and the HTTP services, which are reached over TCP or PostgreSQL's socket file. Other socket
files and UDP datagrams are let through.
"""

from __future__ import annotations

import errno
import ipaddress
import os
import socket
import sys
import traceback
from collections.abc import Generator, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import Any

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]

DATABASE_VARIABLES = ("DATABASE_URL", "INSTANCE_CONNECTION_NAME", "DB_PASS")
"""The two ways `core/database/connection.py` finds the production database, and the password of the second."""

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


OTHER_LOCALHOST = {"127.0.0.1": "::1", "::1": "127.0.0.1"}
"""`localhost` stands for both. A client tries them in turn, and goes on to the next only after a network error."""

REFUSED = "the test reached for a real server, which tests/production_guard.py refuses"


class RealConnectionError(RuntimeError):
    """A test tried to leave its own process. Not an `OSError`, so no retry loop takes it for a network fault."""


_servers: set[int] = set()
"""The descriptors this process bound. Not the socket objects: TLS and uvloop take the descriptor over and drop them."""

_allowed: set[tuple[str, int] | str] = set()
"""What `allow_server` opened: host names in lower case and addresses, each with its port, or a socket file."""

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

    The URL has to name its host, either before the path or as `?host=` with an optional `&port=`. The host can be a
    socket directory.
    """
    from sqlalchemy.engine import make_url  # not at the top: nothing comes before the emptied variables

    parts = make_url(url)
    host = str(parts.query.get("host") or parts.host or "localhost")
    port = int(str(parts.query.get("port") or parts.port or 5432))
    try:
        if host.startswith("/"):
            _allowed.add(os.path.normpath(f"{host}/.s.PGSQL.{port}"))
        else:
            _allowed.add((host.lower(), port))
            with suppress(OSError):  # a host nobody knows: the connection itself reports that better
                _allowed.update((info[4][0], port) for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM))
        yield
    finally:
        _allowed.clear()


def take_refused() -> list[str]:
    """What was refused since the last call. Taken one by one, so that an entry which a helper thread adds meanwhile
    stays for the next call."""
    return [_refused.pop(0) for _ in range(len(_refused))]


def _address(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """The host as an address, or nothing when it is a name."""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return None
    return getattr(address, "ipv4_mapped", None) or address


def _own_servers() -> list[tuple[str, int]]:
    """The addresses on which this process listens: what a test may connect to."""
    addresses = []
    for descriptor in list(_servers):
        with suppress(OSError):  # closed by now, or reused for something else
            blocking = os.get_blocking(descriptor)
            server = socket.socket(fileno=descriptor)
            try:
                os.set_blocking(descriptor, blocking)  # with a default timeout set, the line above turned it off
                listens = server.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN)
                if listens and server.family in (socket.AF_INET, socket.AF_INET6):
                    host, port = server.getsockname()[:2]
                    addresses.append((host, port))
                    if host == "::" and not server.getsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY):
                        addresses.append(("0.0.0.0", port))  # it takes the IPv4 connections too
            finally:
                server.detach()  # the descriptor is only borrowed
    return addresses


def _is_own_server(host: str, port: int) -> bool:
    """Whether this process listens there. The port alone is not enough: another process can have the same one on
    another loopback address."""
    target = _address(host)
    if target is None:
        return False
    everywhere = "0.0.0.0" if target.version == 4 else "::"
    return any(
        port == own_port and (target == _address(own_host) or (target.is_loopback and own_host == everywhere))
        for own_host, own_port in _own_servers()
    )


def _may_connect(family: int, address: Any) -> bool:
    if family == socket.AF_UNIX:
        # multiprocessing talks through such sockets. PostgreSQL's, and so the Cloud SQL proxy's, has a fixed name.
        path = os.path.normpath(os.fsdecode(address))
        return not os.path.basename(path).startswith(".s.PGSQL.") or path in _allowed
    if family not in (socket.AF_INET, socket.AF_INET6):
        return True
    host, port = address[0].lower(), address[1]
    if (host, port) in _allowed:
        return True
    if host == "localhost":
        host = "127.0.0.1" if family == socket.AF_INET else "::1"
    return _is_own_server(host, port)


def _may_look_up(host: str | bytes | None, port: Any) -> bool:
    """Whether a name may be resolved. Without this, a test that asks for a real host would pass on a machine that is
    offline, where the lookup fails before the connection. An address needs no lookup: its connection is checked."""
    name = (host.decode() if isinstance(host, bytes) else host or "").lower()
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
        if (descriptor := args[0].fileno()) != -1:  # a closed socket, which fails to bind
            _servers.add(descriptor)
        return
    if event == "socket.connect":
        target, allowed = args[1], _may_connect(args[0].family, args[1])
        if not allowed and _is_own_server(OTHER_LOCALHOST.get(target[0], ""), target[1]):
            raise ConnectionRefusedError(errno.ECONNREFUSED, f"the test's own server does not listen on {target}")
    elif event == "socket.getaddrinfo":
        target, allowed = args[:2], _may_look_up(args[0], args[1])
    else:
        return
    if not allowed:
        _refused.append(f"{event} {target}{_asked_by()}")
        raise RealConnectionError(f"the test suite opens no real connection: {event} {target}")


def _fail_if_refused[Report: (pytest.TestReport, pytest.CollectReport)](report: Report) -> Report:
    """Fail what the report is about when something in it was refused, whatever came of it: a pass, a skip or an
    expected failure. A report that failed by itself keeps its own error."""
    if refused := take_refused():
        complaint = "\n".join(dict.fromkeys(refused))
        if report.failed:
            report.sections.append((REFUSED, complaint))
        else:
            report.outcome, report.longrepr = "failed", f"{REFUSED}:\n{complaint}"
            vars(report).pop("wasxfail", None)
    return report


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport() -> Generator[None, pytest.TestReport, pytest.TestReport]:
    """Runs for the setup, the call and the teardown of each test, after pytest's own handling of skip and xfail."""
    return _fail_if_refused((yield))


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_make_collect_report() -> Generator[None, pytest.CollectReport, pytest.CollectReport]:
    """Blame the module that connects while it is imported, instead of the first test that runs."""
    report = _fail_if_refused((yield))
    if report.failed:
        report.result = []  # pytest would still count its tests as collected
    return report


empty_production_variables()
sys.addaudithook(_guard)
