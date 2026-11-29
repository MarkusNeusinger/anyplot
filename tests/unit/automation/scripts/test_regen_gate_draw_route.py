"""The regen gate and the drawing route: a chart the library draws replaces a workaround, and never the other way.

`draw_route.py` says which source has the signal (no series holds data, and the file draws the marks), the review's
checklist says which chart it judged a workaround (LM-01 and LM-02 at 1, the total capped at 55). The gate reads both.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from automation.scripts import draw_route
from automation.scripts.regen_gate import (
    CATALOGUE_LIBRARIES,
    CHART_TYPES_FILE,
    CRITERIA,
    DRAW_ROUTE_SIDE_STATUSES,
    DRAW_ROUTE_VERSION,
    KEEP,
    KEEP_NOTE_CODES,
    MERGE,
    NOT_FEASIBLE,
    REASON_CODES,
    WORKAROUND_CAP,
    DrawRoute,
    Readiness,
    build_record,
    chart_types_problem,
    decide,
    draw_route_record_errors,
    is_workaround,
    keep_note,
    load_chart_types,
    load_draw_route,
    main,
    note_problem,
    parse_record_markers,
    render_record_marker,
    render_summary,
    validate_record,
)
from core.constants import SUPPORTED_LIBRARIES
from tests.unit.automation.scripts.test_regen_gate import (
    NEW_CHECKLIST,
    _checklist_json,
    _inp,
    _outputs,
    _regen,
    _with_kind,
)


ROOT = Path(__file__).resolve().parents[4]
WORKAROUND = {**CRITERIA, "LM-01": 1, "LM-02": 1}
NATIVE = {**CRITERIA, "LM-01": 3, "LM-02": 1}
# The native version is worse on several criteria, as a plain chart beside an elaborate drawing is.
LOSSY = {**NATIVE, "VQ-03": 4, "DE-01": 4, "SC-02": 3}
LM_FIX = [{"ref": "P1", "rule": "LM-01", "what": "cells drawn by pygal", "where_visible": "cells, both renders"}]
VQ_FIX = [{"ref": "P1", "rule": "VQ-03", "what": "larger cells", "where_visible": "cells, both renders"}]
# The review named two libraries with a chart type made for the plot, so it is no built one.
TYPED = ("echarts", "seaborn")
PREV_SIGNAL = DrawRoute("read", new=False, prev=True, new_marks=0, prev_marks=9, typed=TYPED)
NEW_SIGNAL = DrawRoute("read", new=True, prev=False, new_marks=9, prev_marks=0, typed=TYPED)
BOTH_SIGNAL = DrawRoute("read", new=True, prev=True, new_marks=9, prev_marks=9, typed=TYPED)
# Neither source has the signal, and the new one draws nothing itself: what a judged workaround needs.
NO_SIGNAL = DrawRoute("read", new=False, prev=False, new_marks=0, prev_marks=9, typed=TYPED)


def _decide(score, rescored, prev, new, improvements, route=NO_SIGNAL, **overrides):
    regen = _regen(prev_rescored=rescored, prev_checklist=prev, prev_weaknesses=[], improvements=improvements)
    overrides["draw_route"] = route
    return decide(_inp(score, {**regen, **overrides.pop("regen", {})}, new_checklist=new, **overrides))


# --- a chart the library draws replaces a workaround ------------------------------------------------


class TestNativeRoute:
    @pytest.mark.parametrize("new", [NATIVE, LOSSY], ids=["equal", "worse on some criteria"])
    def test_it_carries_against_a_capped_predecessor(self, new):
        """LM never carries a merge, so without the route the gate would keep the workaround for ever."""
        result = _decide(78, WORKAROUND_CAP, WORKAROUND, new, LM_FIX)
        assert (result.verdict, result.code) == (MERGE, "merge")
        assert result.reason.startswith("native route: the library draws the new version, no carrier, no regressions")
        assert f"workaround, capped at {WORKAROUND_CAP} as a workaround, so the criterion floor" in result.reason

    def test_it_carries_against_a_predecessor_with_the_signal(self):
        result = _decide(78, 0, WORKAROUND, LOSSY, [], PREV_SIGNAL)
        assert (result.verdict, result.code) == (MERGE, "merge")
        assert "no data passes through the library" in result.reason

    def test_a_carrier_rides_with_it_and_the_floor_stays_off(self):
        result = _decide(78, WORKAROUND_CAP, {**WORKAROUND, "CQ-04": 1}, LOSSY, [{**LM_FIX[0], "rule": "CQ-04"}])
        assert (result.verdict, result.code) == (MERGE, "merge")
        assert "1 carrying (P1)" in result.reason and "criterion floor does not hold" in result.reason

    def test_the_score_still_has_to_hold(self):
        result = _decide(WORKAROUND_CAP - 2, WORKAROUND_CAP, WORKAROUND, LOSSY, LM_FIX)
        assert (result.verdict, result.code) == (KEEP, "below_tolerance")
        # A reviewer that re-scored a predecessor with the signal above 0 sets the bar it wrote.
        result = _decide(78, 82, WORKAROUND, LOSSY, LM_FIX, PREV_SIGNAL)
        assert (result.verdict, result.code) == (KEEP, "below_tolerance")

    @pytest.mark.parametrize(("route", "rescored"), [(NO_SIGNAL, WORKAROUND_CAP), (PREV_SIGNAL, 0)])
    def test_a_regression_still_keeps(self, route, rescored):
        lost = {"regressions": [{"what": "the legend is gone", "where_visible": "both renders"}]}
        result = _decide(78, rescored, WORKAROUND, LOSSY, LM_FIX, route, regen=lost)
        assert (result.verdict, result.code) == (KEEP, "regression")

    def test_a_basic_spec_keeps_its_scenario(self):
        changed = {"scenario_changed": True}
        result = _decide(78, WORKAROUND_CAP, WORKAROUND, LOSSY, LM_FIX, regen=changed, spec_id="heatmap-basic")
        assert (result.verdict, result.code) == (KEEP, "regression")

    def test_one_workaround_never_replaces_another_this_way(self):
        result = _decide(WORKAROUND_CAP, WORKAROUND_CAP, {**WORKAROUND, "DE-01": 4}, WORKAROUND, LM_FIX)
        assert (result.verdict, result.code) == (KEEP, "no_defect_improvement")
        # With a fix that carries, two workarounds are judged as any pair, the floor included.
        fixed = _decide(WORKAROUND_CAP, WORKAROUND_CAP, {**WORKAROUND, "VQ-03": 4}, WORKAROUND, VQ_FIX)
        assert (fixed.verdict, fixed.code) == (MERGE, "merge") and "native route" not in fixed.reason
        traded = _decide(WORKAROUND_CAP, WORKAROUND_CAP, {**WORKAROUND, "VQ-03": 4}, {**WORKAROUND, "DE-01": 4}, VQ_FIX)
        assert (traded.verdict, traded.code) == (KEEP, "criterion_below")

    @pytest.mark.parametrize(
        ("new_marks", "prev_marks", "verdict"),
        [
            (9, 9, KEEP),  # the same drawing, judged twice differently
            (12, 9, KEEP),
            (None, 9, KEEP),  # the new source could not be read
            (3, 9, MERGE),
            (0, 9, MERGE),
            (0, 0, MERGE),  # a workaround the scan sees no mark of
            (10, 0, KEEP),  # and a new file that draws more
            (0, None, KEEP),
            (None, None, MERGE),  # not Python: the sources say nothing
        ],
    )
    def test_the_sources_have_to_agree_with_a_judged_workaround(self, new_marks, prev_marks, verdict):
        route = DrawRoute("read", False, False, new_marks, prev_marks, typed=TYPED)
        assert _decide(84, WORKAROUND_CAP, WORKAROUND, NATIVE, LM_FIX, route).verdict == verdict

    @pytest.mark.parametrize("status", ["missing", "invalid"])
    def test_without_the_record_nothing_is_replaced_this_way(self, status):
        """A record that says nothing about either side neither keeps a merge nor lifts the floor."""
        route = DrawRoute(status, typed=TYPED)
        assert _decide(84, WORKAROUND_CAP, WORKAROUND, NATIVE, LM_FIX, route).code == "no_defect_improvement"
        carried = [{**LM_FIX[0], "rule": "CQ-04"}]
        floor = _decide(78, WORKAROUND_CAP, {**WORKAROUND, "CQ-04": 1}, LOSSY, carried, route)
        assert (floor.verdict, floor.code) == (KEEP, "criterion_below")

    @pytest.mark.parametrize("typed", [(), ("d3",)], ids=["a maze", "packed circles"])
    @pytest.mark.parametrize("marks", [(0, 9), (9, 9), (None, None)], ids=["fewer marks", "same marks", "javascript"])
    def test_a_built_plot_is_judged_as_before(self, marks, typed):
        """Fewer than two libraries have a chart type for it: nothing is kept, carried or lifted for the route."""
        for new, prev in ((False, False), (True, True), (False, True), (True, False)):
            route = DrawRoute("read", new, prev, *marks, typed=typed)
            assert _decide(84, WORKAROUND_CAP, WORKAROUND, NATIVE, LM_FIX, route).code == "no_defect_improvement"
            carried = [{**LM_FIX[0], "rule": "CQ-04"}]
            floor = _decide(78, WORKAROUND_CAP, {**WORKAROUND, "CQ-04": 1}, LOSSY, carried, route)
            assert (floor.verdict, floor.code) == (KEEP, "criterion_below")
            # A file that hands its library no data merges like any other, and a 0 is any other 0.
            assert decide(_inp(draw_route=route)).verdict == MERGE
            assert decide(_inp(score=0, draw_route=route)).code == "score_zero"

    @pytest.mark.parametrize("rescored", [WORKAROUND_CAP + 1, 81])
    def test_two_low_items_without_the_cap_are_no_workaround(self, rescored):
        result = _decide(81, rescored, WORKAROUND, NATIVE, LM_FIX)
        assert (result.verdict, result.code) == (KEEP, "no_defect_improvement")

    @pytest.mark.parametrize("missing", ["LM-01", "VQ-01"])
    def test_an_incomplete_new_checklist_shows_no_native_chart(self, missing):
        new = {cid: score for cid, score in NATIVE.items() if cid != missing}
        assert _decide(84, WORKAROUND_CAP, WORKAROUND, new, LM_FIX).verdict == KEEP

    def test_an_incomplete_re_score_fails_closed(self):
        result = _decide(78, 0, {"LM-01": 1, "LM-02": 1}, LOSSY, LM_FIX, PREV_SIGNAL)
        assert (result.verdict, result.code) == (KEEP, "criterion_below")

    def test_an_ordinary_pair_is_judged_as_before(self):
        assert _decide(85, 85, CRITERIA, LOSSY, VQ_FIX).code == "no_defect_improvement"
        assert decide(_inp()).reason == decide(_inp(draw_route=DrawRoute("read", False, False, 4, 4))).reason


# --- a version the library drew nothing of never replaces the live one ------------------------------


class TestNotFeasible:
    def test_a_merge_becomes_a_keep(self):
        result = decide(_inp(draw_route=NEW_SIGNAL))
        assert (result.verdict, result.code) == (KEEP, NOT_FEASIBLE)
        assert result.reason.endswith("(without it: merge)")

    def test_a_review_that_scored_it_0_says_why(self):
        result = decide(_inp(score=0, draw_route=NEW_SIGNAL))
        assert (result.verdict, result.code) == (KEEP, NOT_FEASIBLE)
        assert decide(_inp(score=0)).code == "score_zero"

    def test_the_live_files_re_score_is_still_read(self):
        """The write-back stores it: a live file with the same route has to lose its old score."""
        result = _decide(0, 0, WORKAROUND, WORKAROUND, LM_FIX, BOTH_SIGNAL)
        assert (result.verdict, result.code, result.prev_rescored) == (KEEP, NOT_FEASIBLE, 0)
        record = build_record(result, spec_id="heatmap-basic", library="pygal", score=0, prev_stored=84)
        assert record["prev_rescored"] == 0 and validate_record(record) == []

    @pytest.mark.parametrize(
        "overrides",
        [
            {"prev_renders": False},
            {"context_ok": False},
            {"regen": {"prev_rescored": 0}},  # not a whole review_regen.json
            {"regen": _regen(prev_rescored="many")},
            {"regen": _regen(prev_rescored=True)},
        ],
        ids=["no renders", "no context", "partial", "no number", "bool"],
    )
    def test_a_re_score_that_could_not_be_compared_is_not_read(self, overrides):
        result = decide(_inp(score=0, draw_route=NEW_SIGNAL, **overrides))
        assert (result.code, result.prev_rescored) == (NOT_FEASIBLE, None)
        missing = decide(_inp(score=0, draw_route=NEW_SIGNAL)).prev_rescored
        assert missing == 85  # the fixture's own, with nothing wrong

    def test_any_other_score_of_0_reads_none(self):
        assert decide(_inp(score=0)).prev_rescored is None

    def test_it_holds_against_a_predecessor_that_is_no_better(self):
        assert _decide(84, 0, WORKAROUND, CRITERIA, LM_FIX, BOTH_SIGNAL).verdict == KEEP

    @pytest.mark.parametrize(
        ("without", "overrides"),
        [
            ("regression", {"regen": {"regressions": [{"what": "the legend is gone", "where_visible": "both"}]}}),
            ("below_tolerance", {"score": 60}),
            ("no_visible_improvement", {"improvements": []}),
            ("no_defect_improvement", {"improvements": LM_FIX}),
            ("criterion_below", {"new": {**CRITERIA, "DE-01": 4}, "score": 85}),
        ],
    )
    def test_it_takes_the_place_of_every_keep_that_compared_the_pair(self, without, overrides):
        """`regression` above all: it would start a retry of the same route."""
        arguments = {
            "score": 84,
            "rescored": 84,
            "prev": {**CRITERIA, "VQ-03": 4},
            "new": CRITERIA,
            "improvements": VQ_FIX,
        }
        arguments |= overrides
        plain = _decide(**arguments, route=NO_SIGNAL)
        assert plain.code == without
        flagged = _decide(**arguments, route=NEW_SIGNAL)
        assert (flagged.verdict, flagged.code) == (KEEP, NOT_FEASIBLE)
        assert flagged.reason.endswith(f"(without it: {without})")

    @pytest.mark.parametrize(
        ("code", "overrides"),
        [
            ("canvas_failed", {"canvas_failed": True}),
            ("render_mismatch", {"render_mismatch": True}),
            ("render_unverified", {"render_unverified": True}),
            ("no_score", {"score": None}),
            ("prev_renders_missing", {"prev_renders": False}),
            ("context_failed", {"context_ok": False}),
            ("regen_json_missing", {"regen": None, "regen_error": "missing"}),
        ],
    )
    def test_a_technical_keep_stays_one(self, code, overrides):
        """It judged nothing, and its pair comes back for another try."""
        inp = replace(_inp(draw_route=NEW_SIGNAL), **overrides)
        assert (decide(inp).verdict, decide(inp).code) == (KEEP, code)

    def test_it_comes_before_the_readiness_regression(self):
        """The keep note tells the next generator what to change, and that is the route."""
        refused = Readiness(status="regression", new="blocked", prev="clean", added=("security:class",))
        assert decide(_inp(readiness=refused)).code == "readiness_regression"
        assert decide(_inp(readiness=refused, draw_route=NEW_SIGNAL)).code == NOT_FEASIBLE

    def test_the_predecessors_signal_alone_never_keeps(self):
        assert decide(_inp(draw_route=PREV_SIGNAL)).verdict == MERGE

    def test_the_code_is_known_everywhere_it_is_read(self):
        assert NOT_FEASIBLE in REASON_CODES and NOT_FEASIBLE in KEEP_NOTE_CODES

    def test_the_next_generator_learns_what_to_do(self):
        text = keep_note({"verdict": KEEP, "code": NOT_FEASIBLE, "pr": 15300})
        assert text.startswith("#15300 was kept because none of its data passes through the library")
        assert "Use a chart type of the library that draws the data." in text
        assert note_problem(text) is None


# --- what the gate reads ----------------------------------------------------------------------------


def _file(tmp_path, record) -> str:
    path = tmp_path / "draw-route.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return str(path)


def _route_record(**overrides) -> dict:
    side = {"status": "read", "signal": False, "marks": {"svg.node": [3, 4], "SVG markup": [9]}}
    return {
        "version": DRAW_ROUTE_VERSION,
        "new": {**side, "signal": True},
        "prev": {"status": "absent", "signal": False},
        **overrides,
    }


def test_the_gate_reads_what_the_script_writes(tmp_path):
    """The two files run alone, each from its own copy, so this holds their contract together."""
    assert DRAW_ROUTE_VERSION == draw_route.RECORD_VERSION
    assert set(DRAW_ROUTE_SIDE_STATUSES) == set(draw_route.STATUSES)
    drawn = "import pygal\nchart = pygal.Bar()\nchart.add('', [0])\nchart.svg.node(group, 'rect')\n"
    native = "import pygal\nchart = pygal.Bar()\nchart.add('a', [1, 2])\n"
    record = draw_route.build_record(native, drawn, language="python", library="pygal")
    assert load_draw_route(_file(tmp_path, record)) == DrawRoute("read", False, True, 0, 1)
    first = draw_route.build_record(drawn, None, language="python", library="pygal")
    assert load_draw_route(_file(tmp_path, first)) == DrawRoute("read", True, False, 1, None)
    other = draw_route.build_record("x <- 1", "x <- 2", language="r", library="ggplot2")
    assert load_draw_route(_file(tmp_path, other)) == DrawRoute("read", False, False, None, None)


# --- the chart types the review names ---------------------------------------------------------------


def _answer(*libraries: str) -> dict:
    return {"chart_types": [{"library": library, "type": f"{library} heatmap"} for library in libraries]}


def _answer_file(tmp_path, payload) -> Path:
    path = tmp_path / CHART_TYPES_FILE
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
    return path


def test_the_libraries_are_the_catalogues():
    assert CATALOGUE_LIBRARIES == SUPPORTED_LIBRARIES


@pytest.mark.parametrize("libraries", [(), ("d3",), ("seaborn", "echarts"), ("plotly", "d3", "altair")])
def test_an_answer_names_libraries(tmp_path, libraries):
    assert chart_types_problem(_answer(*libraries)) is None
    assert load_chart_types(_answer_file(tmp_path, _answer(*libraries))) == tuple(sorted(libraries))


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "{not json",
        "[]",
        {},
        {"chart_types": None},
        {"chart_types": "seaborn, echarts"},
        {"chart_types": ["seaborn", "echarts"]},
        {"chart_types": [{"library": "seaborn"}]},
        {"chart_types": [{"library": "seaborn", "type": " "}]},
        {"chart_types": [{"library": "seaborn", "type": 1}]},
        {"chart_types": [{"library": "seaborn", "type": "x" * 121}]},
        {"chart_types": [{"library": "gnuplot", "type": "splot"}, {"library": "d3", "type": "pack"}]},
        {"chart_types": [{"library": ["d3"], "type": "pack"}]},
        # One library twice is one library.
        {"chart_types": [{"library": "seaborn", "type": "heatmap"}, {"library": "seaborn", "type": "clustermap"}]},
        _answer("<one of the 15>"),  # the form of the prompt, copied unchanged
    ],
    ids=lambda payload: (payload if isinstance(payload, str) else json.dumps(payload))[:60],
)
def test_every_doubt_spares_the_plot(tmp_path, payload):
    path = _answer_file(tmp_path, payload)
    assert load_chart_types(path) == ()
    assert not DrawRoute("read", True, True, 9, 9, typed=load_chart_types(path)).asked


def test_no_answer_spares_the_plot(tmp_path):
    assert load_chart_types(tmp_path / CHART_TYPES_FILE) == ()


@pytest.mark.parametrize(
    ("typed", "asked"), [((), False), (("d3",), False), (("d3", "plotly"), True), (("altair", "d3", "plotly"), True)]
)
def test_two_libraries_make_it_a_chart_type(typed, asked):
    route = DrawRoute("read", True, True, 9, 9, typed=typed)
    assert (route.asked, route.new_blocked, route.prev_blocked) == (asked, asked, asked)
    assert not DrawRoute("missing", typed=typed).asked and not DrawRoute("invalid", typed=typed).asked


@pytest.mark.parametrize(
    ("payload", "problem"),
    [(_answer("seaborn", "echarts"), None), (_answer(), None), (None, "missing"), ("[]", "is not an object")],
)
def test_the_reviews_self_check_names_a_missing_or_malformed_answer(tmp_path, capsys, payload, problem):
    path = tmp_path / CHART_TYPES_FILE if payload is None else _answer_file(tmp_path, payload)
    (tmp_path / "review_weaknesses.json").write_text("[]", encoding="utf-8")
    arguments = ["check-feedback", "--weaknesses", str(tmp_path / "review_weaknesses.json")]
    assert main([*arguments, "--chart-types", str(path)]) == (1 if problem else 0)
    assert (problem or "no problems") in capsys.readouterr().out
    # A caller without the flag, such as an older prompt, is asked for nothing.
    assert main(arguments) == 0


def test_no_record_is_missing(tmp_path):
    assert load_draw_route("") == DrawRoute() == load_draw_route(str(tmp_path / "none.json"))


@pytest.mark.parametrize(
    "overrides",
    [
        {"version": 2},
        {"version": True},
        {"version": None},
        {"new": None},
        {"new": {"status": "read", "signal": "yes", "marks": {}}},
        {"new": {"status": "fine", "signal": False, "marks": {}}},
        {"new": {"status": "read", "signal": False}},
        {"new": {"status": "read", "signal": False, "marks": []}},
        {"new": {"status": "read", "signal": False, "marks": {"svg.node": 3}}},
        {"prev": {"status": "absent", "signal": True}},
        {"prev": {"status": "unjudged", "signal": True}},
    ],
    ids=lambda overrides: json.dumps(overrides)[:60],
)
def test_a_record_that_is_not_the_scripts_decides_nothing(tmp_path, overrides):
    route = load_draw_route(_file(tmp_path, _route_record(**overrides)))
    assert route == DrawRoute(status="invalid")
    assert decide(_inp(draw_route=replace(route, typed=TYPED))).verdict == MERGE


@pytest.mark.parametrize("text", ["[1, 2]", "{not json", ""])
def test_a_broken_file_decides_nothing(tmp_path, text):
    path = tmp_path / "draw-route.json"
    path.write_text(text, encoding="utf-8")
    assert load_draw_route(str(path)).status in ("invalid", "missing")
    assert not load_draw_route(str(path)).new


@pytest.mark.parametrize(
    ("checklist", "expected"),
    [
        ({"LM-01": 1, "LM-02": 1}, True),
        ({"LM-01": 0, "LM-02": 1}, True),
        ({"LM-01": 3, "LM-02": 1}, False),
        ({"LM-01": 1, "LM-02": 2}, False),
        ({"LM-01": 1}, False),
        ({"LM-01": True, "LM-02": 1}, False),
        ({}, False),
    ],
)
def test_what_reads_as_a_judged_workaround(checklist, expected):
    assert is_workaround(checklist) is expected


def test_the_cap_is_the_rubrics():
    for path in ("prompts/quality-criteria.md", "prompts/quality-evaluator.md"):
        rows = [
            line for line in (ROOT / path).read_text(encoding="utf-8").splitlines() if "LM-01 = 1 AND LM-02" in line
        ]
        assert len(rows) == 1 and str(WORKAROUND_CAP) in rows[0], path
    review = (ROOT / "prompts/workflow-prompts/ai-quality-review.md").read_text(encoding="utf-8")
    assert f"| LM-01 = 1 AND LM-02 = 1 (a workaround) | {WORKAROUND_CAP} |" in review


# --- the record and the comment ---------------------------------------------------------------------


def _gate_record(route: DrawRoute | None = None) -> dict:
    inp = _inp() if route is None else _inp(draw_route=route)
    return build_record(decide(inp), spec_id="scatter-annotated", library="altair", score=85, prev_stored=80)


@pytest.mark.parametrize(
    "route", [None, PREV_SIGNAL, NEW_SIGNAL, DrawRoute("invalid"), DrawRoute("read", True, True, 9, 9, typed=("d3",))]
)
def test_the_gate_record_carries_the_block(route):
    """The named libraries too, so that the answers of one spec's reviews can be compared."""
    record = _gate_record(route)
    expected = route or DrawRoute()
    assert record["draw_route"] == {
        "status": expected.status,
        "new": expected.new,
        "prev": expected.prev,
        "typed": "/".join(expected.typed),
    }
    assert validate_record(record) == []
    assert parse_record_markers(render_record_marker(record)) == [record]


def test_a_record_written_before_the_route_still_validates():
    record = _gate_record()
    del record["draw_route"]
    assert validate_record(record) == []


@pytest.mark.parametrize(
    ("block", "error"),
    [
        ("read", "record.draw_route must be an object with status, new, prev, typed"),
        ({"status": "read"}, "record.draw_route must be an object with status, new, prev, typed"),
        (
            {"status": "ok", "new": False, "prev": False, "typed": ""},
            "record.draw_route.status is not one of DRAW_ROUTE_STATUSES",
        ),
        ({"status": "read", "new": "no", "prev": False, "typed": ""}, "record.draw_route.new must be true or false"),
        (
            {"status": "missing", "new": False, "prev": True, "typed": ""},
            "record.draw_route.prev is true only on a record that was read",
        ),
        ({"status": "read", "new": False, "prev": False, "typed": "gnuplot"}, "record.draw_route.typed must be"),
        ({"status": "read", "new": False, "prev": False, "typed": "d3/d3"}, "record.draw_route.typed must be"),
        ({"status": "read", "new": False, "prev": False, "typed": ["d3"]}, "record.draw_route.typed must be"),
    ],
)
def test_a_malformed_block_is_rejected(block, error):
    assert any(error in problem for problem in draw_route_record_errors(block))
    assert any(error in problem for problem in validate_record({**_gate_record(), "draw_route": block}))


def test_the_comment_names_a_side_with_the_signal():
    line = "**Drawing route:** new version hands its library no data, live version no signal"
    summary = render_summary(decide(_inp(draw_route=NEW_SIGNAL)), "80", 85)
    assert f"{line} (chart type in echarts, seaborn)" in summary
    for typed, named in (((), "no library"), (("d3",), "d3")):
        summary = render_summary(decide(_inp(draw_route=replace(NEW_SIGNAL, typed=typed))), "80", 85)
        assert f"{line} (not asked, a built plot: chart type in {named})" in summary
    summary = render_summary(decide(_inp(draw_route=PREV_SIGNAL)), "80", 85)
    assert "**Drawing route:** new version no signal, live version hands its library no data" in summary


@pytest.mark.parametrize("route", [DrawRoute(), DrawRoute("invalid"), DrawRoute("read", False, False, 3, 3)])
def test_the_comment_says_nothing_about_any_other_pair(route):
    assert "Drawing route" not in render_summary(decide(_inp(draw_route=route)), "80", 85)


# --- the command ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("given", "named", "blocked"),
    [
        (True, ("seaborn", "echarts"), True),
        (True, ("d3",), False),  # a built plot
        (True, (), False),
        (True, None, False),  # no answer
        (False, ("seaborn", "echarts"), False),  # no record
    ],
)
def test_decide_reads_the_record_and_the_answer(tmp_path, monkeypatch, capsys, given, named, blocked):
    if named is not None:
        _answer_file(tmp_path, _answer(*named))
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "gh_output"))
    regen = _regen()
    regen["improvements"] = _with_kind(regen["improvements"])
    (tmp_path / "review_regen.json").write_text(json.dumps(regen), encoding="utf-8")
    (tmp_path / "review_checklist.json").write_text(json.dumps(_checklist_json(NEW_CHECKLIST)), encoding="utf-8")
    (tmp_path / "weaknesses.json").write_text(json.dumps([{"id": "W2", "text": "legend", "class": "defect"}]))
    arguments = ["decide", "--spec-id", "scatter-annotated", "--library", "pygal", "--score", "85"]
    arguments += ["--prev-stored", "80", "--regen-json", str(tmp_path / "review_regen.json")]
    arguments += ["--weaknesses-json", str(tmp_path / "weaknesses.json"), "--prev-renders", "available"]
    arguments += ["--record-out", str(tmp_path / "record.json")]
    if given:
        arguments += ["--draw-route", _file(tmp_path, _route_record())]
    assert main(arguments) == 0
    record = json.loads((tmp_path / "record.json").read_text(encoding="utf-8"))
    outputs = _outputs(tmp_path / "gh_output")
    assert record["draw_route"] == {
        "status": "read" if given else "missing",
        "new": given,
        "prev": False,
        "typed": "/".join(sorted(named or ())),
    }
    if blocked:
        assert (outputs["verdict"], outputs["code"]) == (KEEP, NOT_FEASIBLE)
        assert record["keep_note"].startswith("The last attempt was kept because none of its data passes")
    else:
        assert (outputs["verdict"], outputs["code"]) == (MERGE, "merge")
