"""render_match.py: do the live pictures carry the fingerprint of the code in the checkout?

No test asks the network: `ask_one` answers from a dictionary, and the HEAD request itself runs against an HTTP
server on localhost.
"""

from __future__ import annotations

import http.client
import json
import threading
import urllib.request
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from automation.scripts import render_hash, render_match
from automation.scripts.render_match import Answer, Pair
from tests.catalogue_pin import PINNED_PLOTS, PINNED_ROOT


BAR = Pair("bar-basic", "python", "bokeh")
PIE = Pair("pie-basic", "javascript", "muix")
MAP = Pair("map-basic", "r", "ggplot2")
SOURCES = {
    BAR: ('"""anyplot.ai\nQuality: 87/100\n"""\n\nx = 1\n', "bokeh.py"),
    PIE: ("// anyplot.ai\n// Quality: 80/100\n\nconst x = 1;\n", "muix.tsx"),
    MAP: ("#' anyplot.ai\n#' Quality: 80/100\n\nx <- 1\n", "ggplot2.R"),
}
OTHER = "0" * 64


@pytest.fixture(autouse=True)
def no_step_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    """On GitHub the invented mismatches would land in the test job's own summary."""
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    for pair, (source, name) in SOURCES.items():
        impl = tmp_path / "plots" / pair.spec / "implementations" / pair.language / name
        impl.parent.mkdir(parents=True)
        impl.write_text(source, encoding="utf-8")
        metadata = tmp_path / "plots" / pair.spec / "metadata" / pair.language / f"{pair.library}.yaml"
        metadata.parent.mkdir(parents=True)
        metadata.write_text("library: x\ngenerated_by: claude-opus\n", encoding="utf-8")
    (tmp_path / "plots" / "bar-basic" / "implementations" / "python" / ".gitkeep").touch()
    return tmp_path


def code(pair: Pair) -> str:
    return render_hash.code_hash(SOURCES[pair][0].encode(), pair.language)


class Live:
    """The live pictures: every one carries its code's hash unless a test says otherwise. Counts the questions."""

    def __init__(self, **changed: Answer) -> None:
        self.changed = {key.replace("_", "-"): answer for key, answer in changed.items()}
        self.asked: list[str] = []
        self.queries: set[str] = set()

    def __call__(self, url: str) -> Answer:
        path, _, query = url.removeprefix(f"{render_match.LIVE_URL}/").partition("?")
        self.asked.append(path)
        self.queries.add(query)
        spec, language, library, picture = path.split("/")
        theme = picture.removeprefix("plot-").removesuffix(".png")
        for key in (f"{library}-{theme}", library):
            if key in self.changed:
                return self.changed[key]
        return Answer(200, code(Pair(spec, language, library)))


def run(root: Path, live: Live, *args: str) -> tuple[int, dict[str, str]]:
    out = root / "out.json"
    status = render_match.main(["--out", str(out), *args], root=root, ask_one=live)
    return status, json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}


# --- the pairs and their states -------------------------------------------------------


def test_every_implementation_is_a_pair_and_nothing_else_is(root: Path) -> None:
    assert set(render_match.find_pairs(root)) == set(SOURCES)


def test_every_implementation_file_of_the_catalogue_is_a_pair() -> None:
    """A language or a file ending the script doesn't know would drop out of the check without a word."""
    files = [path for path in PINNED_PLOTS.glob("*/implementations/*/*") if path.is_file() and path.name != ".gitkeep"]
    assert files and len(render_match.find_pairs(PINNED_ROOT)) == len(files)


HERE = "a" * 64


@pytest.mark.parametrize(
    ("answers", "state"),
    [
        pytest.param([Answer(200, HERE), Answer(200, HERE)], "match", id="both carry the hash"),
        pytest.param([Answer(200, HERE), Answer(200, OTHER)], "mismatch", id="one theme is of other code"),
        pytest.param([Answer(200), Answer(200)], "unknown", id="none carries a hash"),
        pytest.param([Answer(200, HERE), Answer(200)], "unknown", id="one carries none"),
        pytest.param([Answer(200, OTHER), Answer(200)], "mismatch", id="a wrong hash beats a missing one"),
        pytest.param([Answer(200, HERE), Answer(404)], "missing", id="one theme is gone"),
        pytest.param([Answer(200, OTHER), Answer(404)], "missing", id="a missing picture beats everything"),
        pytest.param([Answer(200, HERE), Answer(503)], "unread", id="the storage failed"),
        pytest.param([Answer(200, HERE), Answer(None)], "unread", id="no answer at all"),
        pytest.param([Answer(200, OTHER), Answer(None)], "mismatch", id="a wrong hash is certain without the other"),
        pytest.param([Answer(200, ""), Answer(200, "")], "mismatch", id="an empty value is no match"),
    ],
)
def test_the_state_of_a_pair(answers: list[Answer], state: str) -> None:
    assert render_match.judge(HERE, None, answers) == state


MERGED = datetime(2026, 12, 25, 14, 0, tzinfo=UTC)
OLD, NEW = MERGED - timedelta(seconds=1), MERGED + timedelta(seconds=45)


@pytest.mark.parametrize(
    ("answers", "state"),
    [
        pytest.param([Answer(200, None, NEW), Answer(200, None, NEW)], "unknown", id="promoted after its review"),
        pytest.param([Answer(200, None, OLD), Answer(200, None, OLD)], "outdated", id="from an earlier merge"),
        pytest.param([Answer(200, HERE, NEW), Answer(200, None, OLD)], "outdated", id="only one was replaced"),
        pytest.param([Answer(200, HERE, OLD), Answer(200, HERE, OLD)], "match", id="the hash beats the clock"),
        pytest.param([Answer(200, None, OLD), Answer(None)], "outdated", id="certain without the other"),
        pytest.param([Answer(200, OTHER, NEW), Answer(200, None, OLD)], "mismatch", id="a wrong hash says more"),
    ],
)
def test_a_picture_without_a_hash_is_measured_by_its_age(answers: list[Answer], state: str) -> None:
    """The first promotion of a pair with the hash can fail, and then only the clock tells."""
    assert render_match.judge(HERE, MERGED, answers) == state


def test_the_age_is_measured_against_the_metadata(root: Path) -> None:
    live = Live(bokeh=Answer(200, None, OLD), muix=Answer(200, None, OLD))
    metadata = root / "plots/bar-basic/metadata/python/bokeh.yaml"
    metadata.write_text("library: bokeh\nupdated: '2026-12-25T14:00:00Z'\n", encoding="utf-8")
    status, states = run(root, live)
    assert (status, states[BAR.name], states[PIE.name]) == (render_match.EXIT_BROKEN, "outdated", "unknown")


def test_every_metadata_file_of_the_catalogue_says_when_it_was_updated() -> None:
    """A stamp in another form would turn the age off without a word."""
    pairs = render_match.find_pairs(PINNED_ROOT)
    assert pairs and all(render_match.updated_at(pair, PINNED_ROOT) for pair in pairs)


def test_a_changed_header_keeps_the_match_and_changed_code_does_not(root: Path) -> None:
    """The pipeline writes a new score into the header without a new render."""
    impl = root / "plots/bar-basic/implementations/python/bokeh.py"
    impl.write_text(SOURCES[BAR][0].replace("87/100", "84/100"), encoding="utf-8")
    assert run(root, Live())[0] == 0
    impl.write_text(SOURCES[BAR][0].replace("x = 1", "x = 2"), encoding="utf-8")
    status, states = run(root, Live())
    assert (status, states[BAR.name]) == (render_match.EXIT_BROKEN, "mismatch")


# --- the exit code, the counts and the report ------------------------------------------


def test_all_matching_and_unknown_pairs_pass(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    live = Live(bokeh=Answer(200))
    status, states = run(root, live)
    assert status == 0
    assert states == {BAR.name: "unknown", MAP.name: "match", PIE.name: "match"}
    assert len(live.asked) == 6  # both themes of three pairs
    counts = "total=3 match=2 unknown=1 mismatch=0 outdated=0 missing=0 unread=0"
    assert f"::notice::render_match {counts}" in capsys.readouterr().out


def test_each_look_asks_past_the_cache_with_a_query_of_its_own(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With a fixed one, the second look could get the first one's answer back from Google's cache."""
    clock = iter([1, 2])
    monkeypatch.setattr(render_match.time, "time_ns", lambda: next(clock))
    live = Live()
    run(root, live)
    run(root, live)
    assert live.queries == {"cb=1", "cb=2"}


def test_only_unread_pairs_have_their_own_exit_code(root: Path) -> None:
    assert run(root, Live(bokeh_dark=Answer(None)))[0] == render_match.EXIT_UNREAD
    assert run(root, Live(bokeh_dark=Answer(None), muix=Answer(404)))[0] == render_match.EXIT_BROKEN
    # A crash ends with 1 and a usage error with 2; neither may pass for a finding.
    assert not {render_match.EXIT_UNREAD, render_match.EXIT_BROKEN} & {0, 1, 2}


def test_a_checkout_without_implementations_is_an_error(tmp_path: Path) -> None:
    assert run(tmp_path, Live()) == (2, {})


def test_the_report_names_each_broken_pair_with_its_command_and_what_to_look_at_first(root: Path) -> None:
    report = root / "report.md"
    live = Live(bokeh=Answer(200, OTHER), muix_light=Answer(404), ggplot2=Answer(200, OTHER))
    assert run(root, live, "--report", str(report))[0] == render_match.EXIT_BROKEN
    text = report.read_text(encoding="utf-8")
    assert text.startswith("3 of 3 live plots don't show the picture of the code on `main`:")
    command = "gh workflow run impl-generate.yml -f specification_id"
    assert f"`{command}=bar-basic -f library=bokeh -f source_ref=main -f source_model=claude-opus`" in text
    assert f"`{command}=pie-basic -f library=muix -f source_ref=main -f source_model=claude-opus`" in text
    assert f"`{command}=map-basic -f library=ggplot2 -f regen_gate=false`" in text
    assert text.count("was made from other code") == 2 and text.count("is missing") == 1
    # R and Julia have no render of main's code: their command replaces the file, and the reader has to know.
    assert "`regen_gate=false`, for R and Julia, writes new code, and that code replaces the file on `main`." in text
    assert text.index("Before you run one of these commands") > text.index(f"`{command}=map-basic")


def test_the_report_is_empty_when_no_pair_is_broken(root: Path) -> None:
    report = root / "report.md"
    run(root, Live(bokeh=Answer(None)), "--report", str(report))
    assert report.read_text(encoding="utf-8") == ""


def test_a_long_report_is_cut_with_its_count(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(render_match, "MAX_LISTED", 1)
    states = {BAR: "mismatch", PIE: "missing", MAP: "mismatch"}
    text = render_match.report(states, root)
    assert BAR.name in text and PIE.name not in text
    assert "\n- and 2 more, in the run's artifact\n\n" in text


@pytest.mark.parametrize("author", ["'adopted:gemini/muix-9'", ".hidden", "a" * 41, "x; rm -rf /"])
def test_an_author_impl_generate_would_refuse_is_left_out(root: Path, author: str) -> None:
    metadata = root / "plots/bar-basic/metadata/python/bokeh.yaml"
    metadata.write_text(f"library: bokeh\ngenerated_by: {author}\n", encoding="utf-8")
    assert render_match.new_render_command(BAR, root).endswith("-f library=bokeh -f source_ref=main")
    metadata.unlink()
    assert render_match.new_render_command(BAR, root).endswith("-f library=bokeh -f source_ref=main")


def test_the_step_summary_holds_the_counts_and_the_report(
    root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    run(root, Live(bokeh=Answer(404)))
    text = summary.read_text(encoding="utf-8")
    assert "total=3 match=2 unknown=0 mismatch=0 outdated=0 missing=1 unread=0" in text
    assert "`bar-basic/python/bokeh`" in text


# --- the second look -------------------------------------------------------------------


@pytest.mark.parametrize("suspect", ["mismatch", "outdated", "missing", "unread"])
def test_the_second_look_asks_only_for_the_suspects(root: Path, suspect: str) -> None:
    first = root / "first.json"
    states = {BAR.name: suspect, PIE.name: "match", MAP.name: "unknown"}
    first.write_text(json.dumps(states), encoding="utf-8")
    live = Live(ggplot2=Answer(404))  # would show if it were asked for again
    status, now = run(root, live, "--recheck", str(first))
    assert status == 0
    assert now == {BAR.name: "match", PIE.name: "match", MAP.name: "unknown"}
    assert set(live.asked) == {f"{BAR.name}/plot-light.png", f"{BAR.name}/plot-dark.png"}


def test_the_second_look_leaves_out_a_pair_merged_since_and_a_removed_one(root: Path) -> None:
    """A pair that merged between the looks may still wait for its pictures."""
    first = root / "first.json"
    first.write_text(json.dumps({PIE.name: "unread", MAP.name: "match", "gone/python/altair": "missing"}))
    status, now = run(root, Live(bokeh=Answer(404)), "--recheck", str(first))
    assert (status, now) == (0, {PIE.name: "match", MAP.name: "match"})


# --- the request ------------------------------------------------------------------------


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[str, list[int]]]:
    """A local HTTP server that answers with the statuses of the list, the last one for good."""
    script: list[int] = []
    waits: list[float] = []
    monkeypatch.setattr(render_match.time, "sleep", waits.append)

    class Handler(BaseHTTPRequestHandler):
        def do_HEAD(self) -> None:
            status = script.pop(0) if len(script) > 1 else script[0]
            self.send_response(status)
            if status == 200:
                self.send_header(render_hash.FINGERPRINT_HEADER.title(), HERE)  # header names ignore case
                self.send_header("Last-Modified", "Fri, 25 Dec 2026 14:00:45 GMT")
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}/plot-light.png", script
    httpd.shutdown()
    thread.join()
    httpd.server_close()


def test_a_picture_answers_with_its_fingerprint_and_its_age(server: tuple[str, list[int]]) -> None:
    url, script = server
    script.append(200)
    assert render_match.ask(url) == Answer(200, HERE, NEW)


def test_a_storage_error_is_tried_again_and_a_missing_picture_is_not(server: tuple[str, list[int]]) -> None:
    url, script = server
    script[:] = [503, 503, 200]
    assert render_match.ask(url) == Answer(200, HERE, NEW)
    script[:] = [404, 200]
    assert render_match.ask(url) == Answer(404)
    script[:] = [503]
    assert render_match.ask(url) == Answer(503)


@pytest.mark.parametrize(
    "error",
    [ConnectionResetError("reset"), TimeoutError("timed out"), http.client.BadStatusLine("garbage")],
    ids=["dropped", "timed out", "garbled"],
)
def test_no_usable_connection_is_no_answer(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    tries: list[str] = []

    def fail(request: urllib.request.Request, timeout: float) -> None:
        tries.append(request.get_method())
        raise error

    monkeypatch.setattr(render_match.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(render_match.urllib.request, "urlopen", fail)
    assert render_match.ask("https://example.org/plot-light.png") == Answer(None)
    assert tries == ["HEAD"] * render_match.ATTEMPTS
