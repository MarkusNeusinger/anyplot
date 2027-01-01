"""`tests/production_guard.py`: the suite sees no production address or secret, and a test that connects fails.

The rules run in this process. What pytest makes of a refusal runs in a pytest of its own, which loads
`tests/conftest.py` as the suite does. The addresses are from 192.0.2.0/24, which RFC 5737 reserves for examples.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from dotenv import load_dotenv
from sqlalchemy.exc import ArgumentError

from core.config import Settings
from core.database import is_db_configured
from tests import production_guard
from tests.e2e import conftest as e2e_conftest
from tests.production_guard import DATABASE_VARIABLES, SETTINGS_VARIABLES, RealConnectionError


REPO_ROOT = Path(__file__).resolve().parents[2]
PRODUCTION_URL = "postgresql://anyplot:none@192.0.2.1:5432/anyplot"


@pytest.fixture
def server() -> Iterator[tuple[str, int]]:
    """The address of a listening socket of this process."""
    with socket.create_server(("127.0.0.1", 0)) as listening:
        yield listening.getsockname()


def refused_by(action, *args) -> list[str]:
    """Run an action that has to be refused, and take the refusal so that it does not fail the calling test."""
    with pytest.raises(RealConnectionError):
        action(*args)
    return production_guard.take_refused()


def connect(address, family: int = socket.AF_INET) -> None:
    with socket.socket(family) as client:
        client.connect(address)


class TestVariables:
    def test_the_suite_runs_without_any_of_them(self) -> None:
        assert {name: os.environ[name] for name in DATABASE_VARIABLES + SETTINGS_VARIABLES} == dict.fromkeys(
            DATABASE_VARIABLES + SETTINGS_VARIABLES, ""
        )
        assert not is_db_configured()

    def test_every_setting_without_a_default_is_emptied(self) -> None:
        """A new secret or service address in `core/config.py` has to be added to the guard."""
        without_default = {name.upper() for name, field in Settings.model_fields.items() if field.default is None}
        assert without_default == set(SETTINGS_VARIABLES)

    def test_an_env_file_brings_none_back(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Both ways the API reads `.env`: pydantic-settings from the working directory, and `load_dotenv`."""
        names = DATABASE_VARIABLES + SETTINGS_VARIABLES
        (tmp_path / ".env").write_text("".join(f"{name}=real\n{name.lower()}=real\n" for name in names))
        monkeypatch.chdir(tmp_path)
        with patch.dict(os.environ):
            load_dotenv(tmp_path / ".env")
            settings = Settings()
        assert [name for name in SETTINGS_VARIABLES if getattr(settings, name.lower())] == []

    def test_another_spelling_is_emptied_too(self) -> None:
        """pydantic-settings takes the last spelling in `os.environ`, so `Admin_Token` would beat an empty one."""
        with patch.dict(os.environ, {"Admin_Token": "real", "admin_token": "real", "database_url": PRODUCTION_URL}):
            production_guard.empty_production_variables()
            assert Settings().admin_token is None
            assert [name for name in os.environ if name.upper() == "DATABASE_URL"] == ["DATABASE_URL"]


class TestConnections:
    def test_a_real_address_is_refused_and_named_with_the_line_that_asked(self) -> None:
        assert refused_by(connect, ("192.0.2.1", 5432)) == [
            f"socket.connect ('192.0.2.1', 5432) (from tests/unit/test_production_guard.py:{connect.__code__.co_firstlineno + 2})"
        ]

    def test_a_real_host_is_refused_before_its_lookup(self) -> None:
        """Offline, the lookup would fail by itself and the test would pass."""
        [refusal] = refused_by(socket.create_connection, ("db.example.com", 5432))
        assert refusal.startswith("socket.getaddrinfo ('db.example.com', 5432)")

    def test_a_test_reaches_its_own_server(self, server: tuple[str, int]) -> None:
        connect(server)
        socket.create_connection(("localhost", server[1])).close()

    def test_a_server_whose_socket_object_is_gone_is_still_ours(self) -> None:
        """TLS and uvloop, and so uvicorn, detach the descriptor from the object that bound it."""
        listening = socket.create_server(("127.0.0.1", 0))
        address = listening.getsockname()
        with socket.socket(fileno=listening.detach()):
            connect(address)

    def test_a_server_that_another_process_runs_here_is_refused(
        self, server: tuple[str, int], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A local port can lead to production: the Cloud SQL proxy listens on one."""
        monkeypatch.setattr(production_guard, "_servers", set())
        assert len(refused_by(connect, server)) == 1

    def test_a_port_that_this_process_only_bound_is_not_its_server(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as bound:
            bound.bind(("127.0.0.1", 0))
            assert len(refused_by(connect, bound.getsockname())) == 1

    def test_a_closed_socket_fails_to_bind_and_leaves_the_guard_working(self, server: tuple[str, int]) -> None:
        closed = socket.socket()
        closed.close()
        with pytest.raises(OSError, match="Bad file descriptor"):
            closed.bind(("127.0.0.1", 0))
        connect(server)
        assert len(refused_by(connect, ("127.0.0.1", server[1] - 1))) == 1

    @pytest.mark.parametrize(
        ("listens_on", "own", "foreign"),
        [
            ("127.0.0.1", ["127.0.0.1", "LocalHost", "::ffff:127.0.0.1"], ["127.0.0.2", "::1", "192.0.2.1"]),
            ("0.0.0.0", ["127.0.0.1", "127.0.0.2", "localhost"], ["::1", "192.0.2.1"]),
            ("::1", ["::1"], ["127.0.0.1", "localhost", "2001:db8::1"]),
            ("::", ["::1"], ["127.0.0.1", "localhost", "192.0.2.1", "2001:db8::1"]),
        ],
    )
    def test_the_port_of_our_server_is_ours_only_where_it_listens(
        self, listens_on: str, own: list[str], foreign: list[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Another process can have the same port on another address. Asked directly, because a container without IPv6
        cannot create such a socket."""
        monkeypatch.setattr(production_guard, "_own_servers", lambda: [(listens_on, 5432)])
        family = {host: socket.AF_INET6 if ":" in host else socket.AF_INET for host in own + foreign}
        reached = [host for host in own + foreign if production_guard._may_connect(family[host], (host, 5432))]
        assert reached == own
        assert not production_guard._may_connect(family[own[0]], (own[0], 5433))

    @pytest.mark.skipif(not socket.has_dualstack_ipv6(), reason="no IPv6 on this machine")
    @pytest.mark.parametrize("both", [True, False])
    def test_a_server_on_every_ipv6_address_takes_ipv4_only_when_it_says_so(self, both: bool) -> None:
        with socket.create_server(("::", 0), family=socket.AF_INET6, dualstack_ipv6=both) as listening:
            port = listening.getsockname()[1]
            assert production_guard._may_connect(socket.AF_INET6, ("::1", port, 0, 0))
            assert production_guard._may_connect(socket.AF_INET, ("127.0.0.1", port)) is both

    def test_a_client_of_localhost_gets_to_the_second_address(self, server: tuple[str, int]) -> None:
        """Where `localhost` is `::1` first, a client goes on to `127.0.0.1` only after a network error."""
        with socket.socket() as client, pytest.raises(ConnectionRefusedError):
            production_guard._guard("socket.connect", (client, ("::1", server[1], 0, 0)))
        assert production_guard.take_refused() == []

    def test_looking_at_a_server_leaves_it_blocking(self) -> None:
        """A new socket object puts a default timeout into effect on its descriptor, which the server shares."""
        with socket.create_server(("127.0.0.1", 0)) as listening:
            socket.setdefaulttimeout(5)
            try:
                connect(listening.getsockname())
            finally:
                socket.setdefaulttimeout(None)
            assert os.get_blocking(listening.fileno())

    def test_a_closed_server_is_no_longer_ours(self) -> None:
        with socket.create_server(("127.0.0.1", 0)) as listening:
            address = listening.getsockname()
        assert len(refused_by(connect, address)) == 1

    @pytest.mark.parametrize("address", ["/cloudsql/p:r:i/.s.PGSQL.5432", b"/var/run/postgresql/.s.PGSQL.5432"])
    def test_a_postgres_socket_file_is_refused(self, address: str | bytes) -> None:
        assert len(refused_by(connect, address, socket.AF_UNIX)) == 1

    def test_any_other_socket_file_is_let_through(self) -> None:
        with pytest.raises(FileNotFoundError):
            connect("/no/such/directory/listener", socket.AF_UNIX)

    def test_only_the_named_server_opens_for_the_e2e_tests(
        self, server: tuple[str, int], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(production_guard, "_servers", set())
        for url in (
            "postgresql+asyncpg://postgres:no#n/e@localhost:{}/test",
            "postgresql://u@/test?host=localhost&port={}",
        ):
            with production_guard.allow_server(url.format(server[1])):
                connect(server)
                socket.create_connection(("localhost", server[1])).close()
                assert len(refused_by(connect, ("127.0.0.1", server[1] - 1))) == 1
            assert len(refused_by(connect, server)) == 1

    @pytest.mark.parametrize("directory", ["/no/such/directory", "/no/such/directory/"])
    def test_the_e2e_server_can_be_a_socket_directory(self, directory: str) -> None:
        """The recipe without Docker in `.claude/skills/verify-migrations/SKILL.md` runs PostgreSQL that way."""
        with production_guard.allow_server(f"postgresql+asyncpg://postgres@/test?host={directory}"):
            with pytest.raises(FileNotFoundError):
                connect("/no/such/directory/.s.PGSQL.5432", socket.AF_UNIX)
            assert len(refused_by(connect, "/cloudsql/p:r:i/.s.PGSQL.5432", socket.AF_UNIX)) == 1

    @pytest.mark.parametrize("own", [None, "${DATABASE_URL}", "${DATABASE_URL}_test"])
    def test_the_e2e_tests_never_take_the_production_url(
        self, own: str | None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Their server is opened, so the guard could not stop them."""
        line = f"TEST_DATABASE_URL={own}\n" if own else ""
        (tmp_path / ".env").write_text(f"DATABASE_URL={PRODUCTION_URL}\n{line}")
        monkeypatch.setattr(e2e_conftest, "__file__", str(tmp_path / "tests/e2e/conftest.py"))
        monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
        monkeypatch.setenv("DATABASE_URL", PRODUCTION_URL)
        assert e2e_conftest._get_database_url() == own
        if own:
            with pytest.raises(ArgumentError), production_guard.allow_server(own):
                pass

    @pytest.mark.parametrize(
        "url", ["postgresql://u@Nowhere.example.com/test", "postgresql://u@/?host=Nowhere.example.com"]
    )
    def test_an_unknown_e2e_host_is_left_to_the_connection(self, url: str) -> None:
        """Its lookup error makes the E2E tests skip, or fail in CI, with their own message."""
        with patch("socket.getaddrinfo", side_effect=socket.gaierror("unknown")), production_guard.allow_server(url):
            assert production_guard._may_look_up("Nowhere.example.com", 5432)
            assert production_guard._may_look_up("nowhere.example.com", 5432)
            assert not production_guard._may_look_up("nowhere.example.com", 5433)


SUITE = f'''
import asyncio

import pytest
from sqlalchemy import text

from core.database import connection, get_db_context


async def read_production():
    async with get_db_context() as session:
        await session.execute(text("SELECT 1"))


def swallow():
    """What a route or a cache refresh does: log the error and go on."""
    connection.DATABASE_URL, connection.engine = "{PRODUCTION_URL}", None
    try:
        asyncio.run(read_production())
    except Exception:
        pass


@pytest.fixture
def connects_before():
    swallow()


@pytest.fixture
def connects_after():
    yield
    swallow()


def test_call():
    swallow()


def test_skip():
    swallow()
    pytest.skip("no database here")


def test_xfail():
    swallow()
    pytest.xfail("known to fail")


@pytest.mark.xfail
def test_xfail_mark():
    swallow()
    assert False


@pytest.mark.xfail
def test_xfail_mark_on_a_pass():
    swallow()


def test_other_error():
    swallow()
    assert "its own" == "error"


def test_setup(connects_before):
    pass


def test_teardown(connects_after):
    pass


def test_clean():
    """Nothing is left over from the tests before it."""
'''


def run_suite(directory: Path, source: str, *options: str, exit_code: pytest.ExitCode) -> str:
    """Run one module in a pytest that loads the suite's conftest, with production in the shell and in `.env`."""
    (directory / "test_it.py").write_text(source)
    (directory / ".env").write_text(f"DATABASE_URL={PRODUCTION_URL}\nADMIN_TOKEN=real\n")
    plugins = ["-p", "no:cacheprovider", "-p", "tests.conftest"]
    command = [sys.executable, "-m", "pytest", "-q", "-rA", *plugins, *options, "."]
    production = {"DATABASE_URL": PRODUCTION_URL, "INSTANCE_CONNECTION_NAME": "p:r:i", "Admin_Token": "real"}
    env = {**os.environ, **production, "PYTHONPATH": str(REPO_ROOT), "PYTHON_DOTENV_DISABLED": ""}
    run = subprocess.run(command, cwd=directory, env=env, capture_output=True, text=True, timeout=120)
    assert run.returncode == exit_code, run.stdout + run.stderr
    return run.stdout


class TestTheSuite:
    def test_a_swallowed_refusal_fails_its_test_in_every_phase(self, tmp_path: Path) -> None:
        output = run_suite(tmp_path, SUITE, exit_code=pytest.ExitCode.TESTS_FAILED)
        outcomes = {line.split(" - ")[0] for line in output.splitlines() if line.startswith(("FAILED ", "ERROR "))}
        assert outcomes == {
            "FAILED test_it.py::test_call",
            "FAILED test_it.py::test_skip",
            "FAILED test_it.py::test_xfail",
            "FAILED test_it.py::test_xfail_mark",
            "FAILED test_it.py::test_xfail_mark_on_a_pass",
            "FAILED test_it.py::test_other_error",
            "ERROR test_it.py::test_setup",
            "ERROR test_it.py::test_teardown",
        }
        assert "PASSED test_it.py::test_clean" in output
        details = output.partition("short test summary info")[0]  # in CI, the summary repeats them in full
        assert details.count(production_guard.REFUSED) == len(outcomes)
        assert details.count("socket.connect ('192.0.2.1', 5432)") == len(outcomes)
        assert "assert 'its own' == 'error'" in output, "the refusal hides the test's own error"

    def test_a_connection_at_import_is_blamed_on_its_module(self, tmp_path: Path) -> None:
        output = run_suite(tmp_path, f"{SUITE}\n\nswallow()\n", "--co", exit_code=pytest.ExitCode.INTERRUPTED)
        assert "ERROR collecting test_it.py" in output
        assert "socket.connect ('192.0.2.1', 5432)" in output
        assert "no tests collected, 1 error" in output

    def test_a_module_that_fails_by_itself_keeps_its_error(self, tmp_path: Path) -> None:
        source = f"{SUITE}\n\nswallow()\nimport no_such_module\n"
        output = run_suite(tmp_path, source, exit_code=pytest.ExitCode.INTERRUPTED)
        assert "socket.connect ('192.0.2.1', 5432)" in output
        assert "No module named 'no_such_module'" in output

    def test_ctrl_c_still_stops_the_run(self, tmp_path: Path) -> None:
        source = f"{SUITE}\n\ndef test_call():\n    swallow()\n    raise KeyboardInterrupt\n"
        output = run_suite(tmp_path, source, exit_code=pytest.ExitCode.INTERRUPTED)
        assert "test_clean" not in output

    def test_the_variables_are_empty_before_the_code_reads_them(self, tmp_path: Path) -> None:
        source = """
from api.main import app
from core.config import settings
from core.database import is_db_configured


def test_nothing_is_configured():
    assert not is_db_configured()
    assert settings.admin_token is None
"""
        assert "1 passed" in run_suite(tmp_path, source, exit_code=pytest.ExitCode.OK)
