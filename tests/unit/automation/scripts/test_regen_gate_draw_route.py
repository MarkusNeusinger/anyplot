"""The regen gate and the drawing route: a file that draws its data itself scores at most 79.

Two sources say who draws a side's data: the signal `draw_route.py` reads from the source, and the review's word in
`review_route.json`. Either is enough. The cap holds on both scores the gate compares, and a chart the library draws
replaces one the file draws itself, never the other way round.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from automation.scripts import draw_route
from automation.scripts.regen_gate import (
    BY_FILE,
    BY_LIBRARY,
    CRITERIA,
    DRAW_ROUTE_SIDE_STATUSES,
    DRAW_ROUTE_SIGNALS,
    DRAW_ROUTE_VERSION,
    KEEP,
    KEEP_NOTE_CODES,
    MERGE,
    NOTHING_TO_REPAIR_MIN,
    REASON_CODES,
    ROUTE_CAP,
    ROUTE_FILE,
    ROUTE_LM_MAX,
    ROUTE_REGRESSION,
    ROUTE_WHY_LIMIT,
    SCORE_CAP_REASONS,
    DrawRoute,
    Readiness,
    build_record,
    capped_score,
    decide,
    draw_route_record_errors,
    keep_note,
    load_draw_route,
    load_route,
    main,
    note_problem,
    parse_record_markers,
    render_record_marker,
    render_summary,
    route_problems,
    route_word,
    score_cap_entry,
    score_cap_problems,
    unanswered_sides,
    validate_record,
)
from tests.unit.automation.scripts.test_regen_gate import (
    NEW_CHECKLIST,
    _checklist_json,
    _inp,
    _outputs,
    _regen,
    _with_kind,
)


ROOT = Path(__file__).resolve().parents[4]
PAINTED = {**CRITERIA, "LM-01": 2, "LM-02": 1}
NATIVE = {**CRITERIA, "LM-01": 3, "LM-02": 1}
# The native version is worse on several criteria, as a plain chart beside an elaborate drawing is.
LOSSY = {**NATIVE, "VQ-03": 4, "DE-01": 4, "SC-02": 3}
LM_FIX = [{"ref": "P1", "rule": "LM-01", "what": "cells drawn by pygal", "where_visible": "cells, both renders"}]
VQ_FIX = [{"ref": "P1", "rule": "VQ-03", "what": "larger cells", "where_visible": "cells, both renders"}]
# The live file draws its data itself, the library draws the new one's: by the source, by the review, and with no
# source to read (JavaScript).
BY_SOURCE = DrawRoute("read", "", "no_data", 0, 9, BY_LIBRARY, BY_FILE)
BY_REVIEW = DrawRoute("read", "", "", 0, 9, BY_LIBRARY, BY_FILE)
BY_REVIEW_JS = DrawRoute("read", "", "", None, None, BY_LIBRARY, BY_FILE)
BOTH_PAINTED = DrawRoute("read", "no_data", "no_data", 9, 9, BY_FILE, BY_FILE)
NEW_PAINTED = DrawRoute("read", "", "", 9, 0, BY_FILE, BY_LIBRARY)
BOTH_NATIVE = DrawRoute("read", "", "", 0, 0, BY_LIBRARY, BY_LIBRARY)


def _decide(score, rescored, prev, new, improvements, route, **overrides):
    regen = _regen(prev_rescored=rescored, prev_checklist=prev, prev_weaknesses=[], improvements=improvements)
    overrides["draw_route"] = route
    return decide(_inp(score, {**regen, **overrides.pop("regen", {})}, new_checklist=new, **overrides))


# --- the cap -----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("score", "by_file", "expected"), [(94, True, 79), (80, True, 79), (79, True, 79), (61, True, 61), (94, False, 94)]
)
def test_a_score_of_80_or_more_means_that_the_library_drew_the_chart(score, by_file, expected):
    assert capped_score(score, by_file) == expected


def test_the_cap_is_the_rubrics():
    for path in ("quality-criteria.md", "quality-evaluator.md", "workflow-prompts/ai-quality-review.md"):
        text = (ROOT / "prompts" / path).read_text(encoding="utf-8")
        rows = [line for line in text.splitlines() if line.startswith("|") and "he file draws its data itself" in line]
        assert len(rows) == 1 and rows[0].rstrip("| ").strip("*").split()[-1].strip("*") == str(ROUTE_CAP), path
        assert f"LM-01 is at most {ROUTE_LM_MAX['LM-01']} and LM-02 at most {ROUTE_LM_MAX['LM-02']}" in text or (
            f"LM-01 at most {ROUTE_LM_MAX['LM-01']} and LM-02 at most {ROUTE_LM_MAX['LM-02']}" in text
        ), path


def test_a_capped_review_always_gets_its_repairs():
    """`nothing-to-repair` approves a first generation from 80 on, and no capped score reaches that."""
    assert ROUTE_CAP < NOTHING_TO_REPAIR_MIN


@pytest.mark.parametrize("route", [BOTH_PAINTED, replace(BY_REVIEW, new=""), replace(BY_SOURCE, prev="")])
def test_the_live_files_re_score_is_held_too(route):
    """The write-back stores it, and the new score is compared with it."""
    result = _decide(79, 92, {**PAINTED, "VQ-03": 4}, PAINTED, VQ_FIX, route)
    assert result.prev_rescored == ROUTE_CAP
    record = build_record(result, spec_id="heatmap-basic", library="pygal", score=79, prev_stored=92)
    assert record["prev_rescored"] == ROUTE_CAP and validate_record(record) == []


def test_a_re_score_under_the_cap_stays_as_it_is():
    assert _decide(79, 66, PAINTED, PAINTED, VQ_FIX, BOTH_PAINTED).prev_rescored == 66


@pytest.mark.parametrize(
    "route", [DrawRoute(), BOTH_NATIVE, NEW_PAINTED, replace(BOTH_PAINTED, prev="", prev_signal="")]
)
def test_the_re_score_of_a_file_its_library_draws_is_never_held(route):
    assert _decide(92, 92, {**CRITERIA, "VQ-03": 4}, CRITERIA, VQ_FIX, route).prev_rescored == 92


# --- a chart the library draws replaces one the file draws itself ------------------------------------


@pytest.mark.parametrize("route", [BY_SOURCE, BY_REVIEW, BY_REVIEW_JS], ids=["source", "review", "review, JavaScript"])
class TestNativeRoute:
    @pytest.mark.parametrize("new", [NATIVE, LOSSY], ids=["equal", "worse on some criteria"])
    def test_it_carries(self, route, new):
        """LM never carries a merge, so without the route the gate would keep the drawing for ever."""
        result = _decide(84, 79, PAINTED, new, LM_FIX, route)
        assert (result.verdict, result.code) == (MERGE, "merge")
        assert result.reason.startswith("native route: the library draws the new version, no carrier, no regressions")
        why = "by its source" if route.prev_signal else "by the review"
        assert f"the live file draws its data itself, {why}, so the criterion floor" in result.reason

    @pytest.mark.parametrize("rescored", [79, 86, 94])
    def test_a_score_of_78_is_enough_against_any_re_score(self, route, rescored):
        assert _decide(78, rescored, PAINTED, LOSSY, LM_FIX, route).verdict == MERGE
        below = _decide(77, rescored, PAINTED, LOSSY, LM_FIX, route)
        assert (below.verdict, below.code) == (KEEP, "below_tolerance")

    def test_a_carrier_rides_with_it_and_the_floor_stays_off(self, route):
        result = _decide(84, 79, {**PAINTED, "CQ-04": 1}, LOSSY, [{**LM_FIX[0], "rule": "CQ-04"}], route)
        assert (result.verdict, result.code) == (MERGE, "merge")
        assert "1 carrying (P1)" in result.reason and "criterion floor does not hold" in result.reason

    def test_a_regression_still_keeps(self, route):
        lost = {"regressions": [{"what": "the legend is gone", "where_visible": "both renders"}]}
        result = _decide(84, 79, PAINTED, LOSSY, LM_FIX, route, regen=lost)
        assert (result.verdict, result.code) == (KEEP, "regression")

    def test_a_basic_spec_keeps_its_scenario(self, route):
        changed = {"scenario_changed": True}
        result = _decide(84, 79, PAINTED, LOSSY, LM_FIX, route, regen=changed, spec_id="heatmap-basic")
        assert (result.verdict, result.code) == (KEEP, "regression")

    @pytest.mark.parametrize("missing", ["LM-01", "VQ-01"])
    def test_an_incomplete_review_shows_no_native_chart(self, route, missing):
        new = {cid: score for cid, score in NATIVE.items() if cid != missing}
        assert _decide(84, 79, PAINTED, new, LM_FIX, route).verdict == KEEP

    def test_an_incomplete_re_score_fails_closed(self, route):
        result = _decide(84, 79, {"LM-01": 1, "LM-02": 1}, LOSSY, LM_FIX, route)
        assert (result.verdict, result.code) == (KEEP, "criterion_below")

    @pytest.mark.parametrize("word", ["", BY_FILE])
    def test_the_review_has_to_say_that_the_library_draws_the_new_one(self, route, word):
        result = _decide(84, 79, PAINTED, NATIVE, LM_FIX, replace(route, new=word))
        assert (result.verdict, result.code) == (KEEP, "no_defect_improvement")

    def test_no_signal_may_say_otherwise(self, route):
        result = _decide(79, 79, PAINTED, NATIVE, LM_FIX, replace(route, new_signal="unused"))
        assert (result.verdict, result.code) == (KEEP, "no_defect_improvement")

    @pytest.mark.parametrize("status", ["missing", "invalid"])
    def test_without_the_record_of_both_sources_nothing_is_replaced_this_way(self, route, status):
        blind = DrawRoute(status, new=BY_LIBRARY, prev=BY_FILE)
        assert _decide(84, 79, PAINTED, NATIVE, LM_FIX, blind).code == "no_defect_improvement"
        carried = [{**LM_FIX[0], "rule": "CQ-04"}]
        floor = _decide(78, 79, {**PAINTED, "CQ-04": 1}, LOSSY, carried, blind)
        assert (floor.verdict, floor.code) == (KEEP, "criterion_below")


@pytest.mark.parametrize(
    ("new_marks", "prev_marks", "verdict"),
    [
        (9, 9, KEEP),  # the same drawing, judged twice differently
        (12, 9, KEEP),
        (None, 9, KEEP),  # the new source could not be read
        (3, 9, MERGE),
        (0, 9, MERGE),
        (0, 0, MERGE),  # a drawing the scan sees no mark of
        (10, 0, KEEP),  # and a new file that draws more
        (0, None, KEEP),
        (None, None, MERGE),  # not Python: the sources say nothing
    ],
)
def test_the_sources_have_to_agree_where_only_the_review_names_the_predecessor(new_marks, prev_marks, verdict):
    route = DrawRoute("read", "", "", new_marks, prev_marks, BY_LIBRARY, BY_FILE)
    assert _decide(84, 79, PAINTED, NATIVE, LM_FIX, route).verdict == verdict


def test_one_drawing_never_replaces_another_this_way():
    result = _decide(79, 79, {**PAINTED, "DE-01": 4}, PAINTED, LM_FIX, BOTH_PAINTED)
    assert (result.verdict, result.code) == (KEEP, "no_defect_improvement")
    # With a fix that carries, two drawings are judged as any pair, the floor included.
    fixed = _decide(79, 79, {**PAINTED, "VQ-03": 4}, PAINTED, VQ_FIX, BOTH_PAINTED)
    assert (fixed.verdict, fixed.code) == (MERGE, "merge") and "native route" not in fixed.reason
    traded = _decide(79, 79, {**PAINTED, "VQ-03": 4}, {**PAINTED, "DE-01": 4}, VQ_FIX, BOTH_PAINTED)
    assert (traded.verdict, traded.code) == (KEEP, "criterion_below")


class TestNeverTheOtherWay:
    """A file that draws its data itself never replaces one its library draws."""

    @pytest.mark.parametrize("rescored", [81, 85, 92])
    def test_a_re_score_of_81_or_more_is_out_of_its_reach(self, rescored):
        result = _decide(79, rescored, {**NATIVE, "VQ-03": 4}, PAINTED, VQ_FIX, NEW_PAINTED)
        assert (result.verdict, result.code) == (KEEP, "below_tolerance")

    @pytest.mark.parametrize("rescored", [60, 75, 80])
    def test_below_that_the_criterion_floor_keeps_it(self, rescored):
        result = _decide(79, rescored, {**NATIVE, "VQ-03": 4}, PAINTED, VQ_FIX, NEW_PAINTED)
        assert (result.verdict, result.code) == (KEEP, "criterion_below")
        assert "LM-01 2 < 3" in result.reason

    def test_a_clumsy_use_of_the_library_has_the_same_items_and_still_stays(self):
        """LM 2 and 1 on both sides, so neither the tolerance nor the floor says anything."""
        clumsy = {**PAINTED, "VQ-03": 4}
        result = _decide(79, 76, clumsy, PAINTED, VQ_FIX, NEW_PAINTED)
        assert (result.verdict, result.code) == (KEEP, ROUTE_REGRESSION)
        assert result.reason.endswith("so the live implementation stays (without it: merge)")

    def test_the_source_says_so_while_the_review_scored_as_if_the_library_drew_it(self):
        strong = {**CRITERIA, "LM-01": 4, "LM-02": 3}
        route = DrawRoute("read", "no_data", "", 9, 0, BY_LIBRARY, BY_LIBRARY)
        assert _decide(79, 76, {**strong, "VQ-03": 4}, strong, VQ_FIX, route).verdict == KEEP
        # Without the review's word on the live file, the items are compared at their limits, and the floor keeps it.
        blind = replace(route, prev="")
        result = _decide(79, 76, {**strong, "VQ-03": 4}, strong, VQ_FIX, blind)
        assert (result.verdict, result.code) == (KEEP, "criterion_below")
        assert "LM-01 2 < 4, LM-02 1 < 3" in result.reason

    def test_a_change_request_does_not_lift_it(self):
        applied = {"change_request_applied": True}
        prev = {**NATIVE, "VQ-03": 4}
        result = _decide(79, 75, prev, PAINTED, VQ_FIX, NEW_PAINTED, regen=applied, change_request_present=True)
        assert (result.verdict, result.code) == (KEEP, ROUTE_REGRESSION)

    @pytest.mark.parametrize("new_signal", DRAW_ROUTE_SIGNALS)
    @pytest.mark.parametrize("new", ["", BY_LIBRARY, BY_FILE])
    @pytest.mark.parametrize("prev", ["", BY_LIBRARY, BY_FILE])
    @pytest.mark.parametrize("prev_signal", DRAW_ROUTE_SIGNALS)
    @pytest.mark.parametrize("marks", [(0, 9), (9, 0), (None, None)])
    def test_whatever_the_scores_are(self, new_signal, new, prev, prev_signal, marks):
        """Every answer of both sources against every set of items that would otherwise merge."""
        route = DrawRoute("read", new_signal, prev_signal, *marks, new, prev)
        for rescored in (50, 76, 80):
            for old in (PAINTED, NATIVE, {**CRITERIA, "LM-01": 4, "LM-02": 3}):
                for young in (PAINTED, NATIVE, CRITERIA):
                    score = capped_score(96, route.new_by_file)
                    result = _decide(score, rescored, {**old, "VQ-03": 4}, young, VQ_FIX, route)
                    if route.new_by_file and not route.prev_by_file:
                        assert result.verdict == KEEP  # also without the review's word on the live file

    def test_the_keep_tells_the_next_generator_what_to_change(self):
        assert ROUTE_REGRESSION in REASON_CODES and ROUTE_REGRESSION in KEEP_NOTE_CODES
        text = keep_note({"verdict": KEEP, "code": ROUTE_REGRESSION, "pr": 15300})
        assert text.startswith("#15300 was kept because its file draws the data itself")
        assert "Hand the values to the library" in text and note_problem(text) is None

    def test_it_comes_before_the_other_regressions(self):
        refused = Readiness(status="regression", new="blocked", prev="clean", added=("security:class",))
        clumsy = {**PAINTED, "VQ-03": 4}
        for route, code in ((BOTH_NATIVE, "readiness_regression"), (NEW_PAINTED, ROUTE_REGRESSION)):
            assert _decide(79, 76, clumsy, PAINTED, VQ_FIX, route, readiness=refused).code == code


def test_two_files_that_draw_their_data_themselves_are_compared_at_their_limits():
    """The review scored the live one as if its library drew it; that is no reason to keep it."""
    route = DrawRoute("read", "no_data", "no_data", 9, 9, BY_FILE, BY_LIBRARY)
    old = {**CRITERIA, "LM-01": 4, "LM-02": 3, "VQ-03": 4}
    assert _decide(79, 90, old, PAINTED, VQ_FIX, route).verdict == MERGE


def test_an_ordinary_pair_is_judged_as_before():
    for route in (DrawRoute(), DrawRoute("read", "", "", 4, 4), BOTH_NATIVE):
        assert _decide(85, 85, CRITERIA, LOSSY, VQ_FIX, route).code == "no_defect_improvement"
        assert decide(_inp()).reason == decide(_inp(draw_route=route)).reason


# --- the record of "Drawing route" -------------------------------------------------------------------


def _file(tmp_path, record, name: str = "draw-route.json") -> str:
    path = tmp_path / name
    path.write_text(record if isinstance(record, str) else json.dumps(record), encoding="utf-8")
    return str(path)


def _route_record(**overrides) -> dict:
    side = {"status": "read", "signal": "", "marks": {"svg.node": [3, 4], "SVG markup": [9]}}
    return {
        "version": DRAW_ROUTE_VERSION,
        "new": {**side, "signal": "no_data"},
        "prev": {"status": "absent", "signal": ""},
        **overrides,
    }


def test_the_gate_reads_what_the_script_writes(tmp_path):
    """The two files run alone, each from its own copy, so this holds their contract together."""
    assert DRAW_ROUTE_VERSION == draw_route.RECORD_VERSION
    assert set(DRAW_ROUTE_SIDE_STATUSES) == set(draw_route.STATUSES)
    assert DRAW_ROUTE_SIGNALS == draw_route.SIGNALS
    drawn = "import pygal\nchart = pygal.Bar()\nchart.add('', [0])\nchart.svg.node(group, 'rect')\n"
    native = "import pygal\nchart = pygal.Bar()\nchart.add('a', [1, 2])\n"
    record = draw_route.build_record(native, drawn, language="python", library="pygal")
    assert load_draw_route(_file(tmp_path, record)) == DrawRoute("read", "", "no_data", 0, 1)
    first = draw_route.build_record(drawn, None, language="python", library="pygal")
    assert load_draw_route(_file(tmp_path, first)) == DrawRoute("read", "no_data", "", 1, None)
    unused = draw_route.build_record("import matplotlib\n", native, language="python", library="pygal")
    assert load_draw_route(_file(tmp_path, unused)) == DrawRoute("read", "unused", "", 0, 0)
    other = draw_route.build_record("ggplot(df)", "ggplot(df2)", language="r", library="ggplot2")
    assert load_draw_route(_file(tmp_path, other)) == DrawRoute("read", "", "", None, None)
    unloaded = draw_route.build_record("ggplot(df)", "plot(x)", language="r", library="ggplot2")
    assert load_draw_route(_file(tmp_path, unloaded)) == DrawRoute("read", "", "unused", None, 0)


# Chart.js in the four ways a file can draw: its datasets hold the data, hold nothing, or hold a side of it (the start
# and the goal of a maze) while a plugin draws the walls, and the first with a small extra of its own.
JS_NATIVE = "new Chart(ctx, { data: { datasets: [{ data: walls }] } });\n"
JS_EMPTY = "new Chart(ctx, { data: { datasets: [] }, plugins: [walls] });\nc.lineTo(1, 2);\nc.fillRect(1, 2, 3, 4);\n"
JS_SIDE = "new Chart(ctx, { data: { datasets: [{ data: goal }] }, plugins: [walls] });\nc.lineTo(1, 2);\nc.arc(1, 2);\n"
JS_EXTRA = JS_NATIVE + "c.lineTo(1, 2);\n"


@pytest.mark.parametrize(
    ("new", "prev", "word", "verdict"),
    [
        # The source alone names an empty one, whatever the review says about it.
        (JS_NATIVE, JS_EMPTY, (BY_LIBRARY, ""), MERGE),
        (JS_NATIVE, JS_EMPTY, (BY_LIBRARY, BY_LIBRARY), MERGE),
        (JS_EMPTY, JS_NATIVE, (BY_LIBRARY, BY_LIBRARY), KEEP),
        (JS_EMPTY, JS_NATIVE, ("", ""), KEEP),
        # Only the review can name one that hands over a side of its data, and the sources have to agree.
        (JS_NATIVE, JS_SIDE, (BY_LIBRARY, BY_FILE), MERGE),
        (JS_EXTRA, JS_SIDE, (BY_LIBRARY, BY_FILE), MERGE),
        (JS_SIDE, JS_SIDE, (BY_LIBRARY, BY_FILE), KEEP),  # the same drawing, judged twice differently
        (JS_SIDE, JS_NATIVE, (BY_FILE, BY_LIBRARY), KEEP),
        (JS_SIDE, JS_NATIVE, (BY_FILE, ""), KEEP),
        # Two files that draw their data themselves are an ordinary pair, and nothing here carries.
        (JS_EMPTY, JS_EMPTY, (BY_FILE, BY_FILE), KEEP),
        (JS_SIDE, JS_EMPTY, (BY_FILE, BY_FILE), KEEP),
        (JS_EMPTY, JS_SIDE, (BY_FILE, BY_FILE), KEEP),
        (JS_NATIVE, JS_NATIVE, (BY_LIBRARY, BY_LIBRARY), KEEP),
    ],
)
def test_the_transitions_of_a_javascript_pair(tmp_path, new, prev, word, verdict):
    record = draw_route.build_record(new, prev, language="javascript", library="chartjs")
    route = replace(load_draw_route(_file(tmp_path, record)), new=word[0], prev=word[1])
    result = _decide(capped_score(84, route.new_by_file), 79, PAINTED, NATIVE, LM_FIX, route)
    assert result.verdict == verdict, result.reason
    assert ("native route" in result.reason) is (verdict == MERGE)


def test_no_record_is_missing(tmp_path):
    assert load_draw_route("") == DrawRoute() == load_draw_route(str(tmp_path / "none.json"))


@pytest.mark.parametrize(
    "overrides",
    [
        {"version": 2},
        {"version": True},
        {"version": None},
        {"new": None},
        {"new": {"status": "read", "signal": True, "marks": {}}},
        {"new": {"status": "read", "signal": "painted", "marks": {}}},
        {"new": {"status": "read", "signal": ["no_data"], "marks": {}}},
        {"new": {"status": "fine", "signal": "", "marks": {}}},
        {"new": {"status": "read", "signal": ""}},
        {"new": {"status": "read", "signal": "", "marks": []}},
        {"new": {"status": "read", "signal": "", "marks": {"svg.node": 3}}},
        {"prev": {"status": "absent", "signal": "no_data"}},
        {"prev": {"status": "unjudged", "signal": "unused"}},
    ],
    ids=lambda overrides: json.dumps(overrides)[:60],
)
def test_a_record_that_is_not_the_scripts_decides_nothing(tmp_path, overrides):
    route = load_draw_route(_file(tmp_path, _route_record(**overrides)))
    assert route == DrawRoute(status="invalid")
    assert not route.new_by_file and not route.prev_by_file


@pytest.mark.parametrize("text", ["[1, 2]", "{not json", ""])
def test_a_broken_file_decides_nothing(tmp_path, text):
    route = load_draw_route(_file(tmp_path, text))
    assert route.status in ("invalid", "missing") and not route.new_by_file


# --- the review's word -------------------------------------------------------------------------------


def _word(new: object = BY_LIBRARY, prev: object = None) -> dict:
    sides = {"new": {"draws": new, "why": "chart.add(...) in line 40"}}
    if prev is not None:
        sides["prev"] = {"draws": prev, "why": "svg.node(...) in lines 60 to 71"}
    return sides


@pytest.mark.parametrize(
    ("payload", "new", "prev"),
    [
        (_word(BY_LIBRARY), BY_LIBRARY, ""),
        (_word(BY_FILE), BY_FILE, ""),
        (_word(BY_LIBRARY, BY_FILE), BY_LIBRARY, BY_FILE),
        ({**_word(), "prev": "file"}, BY_LIBRARY, ""),
        (_word("<library or file>", "<library or file>"), "", ""),  # the form of the prompt, copied unchanged
        (_word("File"), "", ""),
        (_word(["file"]), "", ""),
        (_word(None), "", ""),
        ({}, "", ""),
        ([], "", ""),
        ("file", "", ""),
        (None, "", ""),
    ],
    ids=lambda value: json.dumps(value)[:50],
)
def test_the_word_of_each_side(tmp_path, payload, new, prev):
    assert (route_word(payload, "new"), route_word(payload, "prev")) == (new, prev)
    route = load_route("", Path(_file(tmp_path, payload, ROUTE_FILE)))
    assert (route.new, route.prev, route.status) == (new, prev, "missing")


def test_a_missing_answer_caps_nothing_by_itself(tmp_path):
    """It fails open, and the source's signal holds without it."""
    route = load_route("", tmp_path / ROUTE_FILE)
    assert route == DrawRoute() and not route.new_by_file
    route = load_route(_file(tmp_path, _route_record()), tmp_path / ROUTE_FILE)
    assert route.new_by_file and not route.prev_by_file


def test_either_source_is_enough():
    for signal, word, by_file in (
        ("", "", False),
        ("", BY_LIBRARY, False),
        ("", BY_FILE, True),
        ("no_data", BY_LIBRARY, True),
        ("unused", "", True),
    ):
        assert DrawRoute("read", signal, "", new=word).new_by_file is by_file
        assert DrawRoute("read", "", signal, prev=word).prev_by_file is by_file


# --- the review's self-check -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("payload", "checklist", "score", "problem"),
    [
        (_word(BY_LIBRARY), CRITERIA, 94, None),
        (_word(BY_FILE), PAINTED, 79, None),
        (_word(BY_FILE), PAINTED, None, None),
        (_word(BY_FILE), {**PAINTED, "LM-01": 1}, 60, None),
        (_word(BY_FILE), {}, 79, None),
        (_word(BY_FILE), {**PAINTED, "LM-01": 4}, 79, "LM-01 is at most 2 (it is 4)"),
        (_word(BY_FILE), {**PAINTED, "LM-02": 3}, 79, "LM-02 is at most 1 (it is 3)"),
        (_word(BY_FILE), PAINTED, 84, "the score is at most 79 (it is 84)"),
        (_word("<library or file>"), CRITERIA, 80, '"new" must be an object with "draws"'),
        ({}, CRITERIA, 80, '"new" must be an object with "draws"'),
        ([], CRITERIA, 80, "is not an object"),
        ({"new": {"draws": BY_LIBRARY}}, CRITERIA, 80, '"new" needs a "why"'),
        ({"new": {"draws": BY_LIBRARY, "why": " "}}, CRITERIA, 80, '"new" needs a "why"'),
        ({"new": {"draws": BY_FILE, "why": "x" * (ROUTE_WHY_LIMIT + 1)}}, PAINTED, 70, '"new" needs a "why"'),
    ],
    ids=lambda value: str(value)[:40],
)
def test_what_the_self_check_finds_on_a_first_generation(payload, checklist, score, problem):
    found = route_problems(payload, checklist, score=score)
    assert (len(found) == 1 and problem in found[0]) if problem else found == []


@pytest.mark.parametrize(
    ("payload", "prev", "rescored", "problem"),
    [
        (_word(BY_LIBRARY, BY_LIBRARY), CRITERIA, 92, None),
        (_word(BY_LIBRARY, BY_FILE), PAINTED, 79, None),
        (_word(BY_LIBRARY), CRITERIA, 92, '"prev" must be an object with "draws"'),
        (_word(BY_LIBRARY, BY_FILE), CRITERIA, 79, "LM-01 is at most 2"),
        (_word(BY_LIBRARY, BY_FILE), PAINTED, 86, "prev_rescored is at most 79 (it is 86)"),
    ],
    ids=lambda value: str(value)[:40],
)
def test_on_a_regeneration_it_holds_the_predecessor_to_the_same(payload, prev, rescored, problem):
    found = route_problems(payload, CRITERIA, _regen(prev_rescored=rescored, prev_checklist=prev), 94)
    assert bool(found) is bool(problem) and (problem is None or problem in found[0])


@pytest.mark.parametrize(
    ("new", "prev", "answer", "problems"),
    [
        (JS_EMPTY, JS_NATIVE, _word(BY_LIBRARY, BY_LIBRARY), ['"new" must be "file"']),
        (JS_EMPTY, JS_EMPTY, _word(BY_LIBRARY, BY_LIBRARY), ['"new" must be "file"', '"prev" must be "file"']),
        (JS_NATIVE, JS_EMPTY, _word(BY_LIBRARY, BY_LIBRARY), ['"prev" must be "file"']),
        (JS_NATIVE, JS_EMPTY, _word(BY_LIBRARY, BY_FILE), []),
        (JS_EMPTY, None, _word(BY_FILE), []),
        (JS_NATIVE, JS_NATIVE, _word(BY_LIBRARY, BY_LIBRARY), []),
        (JS_SIDE, JS_NATIVE, _word(BY_LIBRARY, BY_LIBRARY), []),  # the source leaves this one to the review
    ],
)
def test_an_answer_against_the_source_is_named_while_it_can_be_changed(tmp_path, capsys, new, prev, answer, problems):
    """Otherwise the score is held at 79 and no line tells the next generation why, or what to change."""
    note = draw_route.note(draw_route.build_record(new, prev, language="javascript", library="chartjs"))
    _file(tmp_path, note, "note.txt")
    _file(tmp_path, answer, ROUTE_FILE)
    arguments = ["check-feedback", "--route", str(tmp_path / ROUTE_FILE)]
    if prev is None:
        arguments += ["--weaknesses", _file(tmp_path, "[]", "weaknesses.json")]
    else:
        arguments += ["--regen", _file(tmp_path, _regen(prev_rescored=70, prev_checklist=PAINTED), "regen.json")]
    main([*arguments, "--draw-note", str(tmp_path / "note.txt")])
    printed = capsys.readouterr().out
    assert [p for p in ('"new" must be "file"', '"prev" must be "file"') if p in printed] == problems
    # Without the note (the step failed, an older caller) the answer stands as it is.
    main([*arguments, "--draw-note", str(tmp_path / "none.txt")])
    assert "the source decides it" not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("payload", "score", "problem"),
    [
        (_word(BY_LIBRARY), "94", None),
        (_word(BY_FILE), "94", "the score is at most 79"),
        (_word(BY_FILE), None, "LM-01 is at most 2"),
        (None, "94", "missing"),
        ("{not json", "94", ROUTE_FILE),
    ],
)
def test_the_command_names_every_problem(tmp_path, capsys, payload, score, problem):
    _file(tmp_path, "[]", "review_weaknesses.json")
    _file(tmp_path, _checklist_json(CRITERIA), "review_checklist.json")
    if payload is not None:
        _file(tmp_path, payload, ROUTE_FILE)
    if score is not None:
        _file(tmp_path, score + "\n", "quality_score.txt")
    arguments = ["check-feedback", "--weaknesses", str(tmp_path / "review_weaknesses.json")]
    arguments += ["--checklist", str(tmp_path / "review_checklist.json")]
    route = ["--route", str(tmp_path / ROUTE_FILE), "--score-file", str(tmp_path / "quality_score.txt")]
    assert main([*arguments, *route]) == (1 if problem else 0)
    assert (problem or "no problems") in capsys.readouterr().out
    # The workflow's own run of it only warns, and a caller without the flag is asked for nothing.
    assert main([*arguments, *route, "--warn-only"]) == 0
    assert main(arguments) == 0


def test_it_reads_the_predecessor_from_the_regeneration(tmp_path, capsys):
    _file(tmp_path, _regen(prev_rescored=86, prev_checklist=PAINTED), "review_regen.json")
    _file(tmp_path, _word(BY_LIBRARY, BY_FILE), ROUTE_FILE)
    main(["check-feedback", "--regen", str(tmp_path / "review_regen.json"), "--route", str(tmp_path / ROUTE_FILE)])
    assert "prev_rescored is at most 79 (it is 86)" in capsys.readouterr().out


# --- the command that caps ---------------------------------------------------------------------------


@pytest.mark.parametrize("answer", ["", "{not json", "[]", "null", "[" * 200_000, "\x00", '"file"'])
def test_a_broken_answer_never_takes_the_sources_signal_away(tmp_path, capsys, answer):
    side = {"status": "read", "signal": "no_data", "marks": {}}
    arguments = ["route-cap", "--score", "92", "--route", _file(tmp_path, answer, ROUTE_FILE)]
    assert main([*arguments, "--draw-route", _file(tmp_path, _route_record(new=side))]) == 0
    assert capsys.readouterr().out.strip() == "79"


def test_an_answer_that_is_no_text_takes_nothing_away_either(tmp_path, capsys):
    (tmp_path / ROUTE_FILE).write_bytes(b"\xff\xfe\x00")
    arguments = ["route-cap", "--score", "92", "--route", str(tmp_path / ROUTE_FILE)]
    assert main([*arguments, "--draw-route", _file(tmp_path, _route_record())]) == 0
    assert capsys.readouterr().out.strip() == "79"


@pytest.mark.parametrize(
    ("score", "word", "signal", "printed"),
    [
        ("92", BY_FILE, "", "79"),
        ("92", BY_LIBRARY, "no_data", "79"),
        ("92", None, "unused", "79"),
        ("92", BY_LIBRARY, "", "92"),
        ("92", None, "", "92"),
        ("92", None, None, "92"),
        ("61", BY_FILE, "no_data", "61"),
        ("0", BY_FILE, "no_data", "0"),
        ("101", BY_FILE, "", "101"),
        ("n/a", BY_FILE, "", "n/a"),
    ],
)
def test_route_cap_prints_the_score_the_workflow_goes_on_with(tmp_path, capsys, score, word, signal, printed):
    arguments = ["route-cap", "--score", score, "--route", str(tmp_path / ROUTE_FILE)]
    if word:
        _file(tmp_path, _word(word), ROUTE_FILE)
    if signal is not None:
        side = {"status": "read", "signal": signal, "marks": {}}
        arguments += ["--draw-route", _file(tmp_path, _route_record(new=side))]
    assert main(arguments) == 0
    assert capsys.readouterr().out.strip() == printed


@pytest.mark.parametrize(
    ("signal", "word", "reason"),
    [
        ("no_data", BY_LIBRARY, "no_data"),
        ("no_data", "", "no_data"),
        ("unused", BY_FILE, "unused"),
        ("", BY_FILE, "file"),
        ("", BY_LIBRARY, None),
        ("", "", None),
    ],
)
def test_the_stored_review_says_why_a_score_is_held(tmp_path, capsys, signal, word, reason):
    """Whoever reads the 79 reads the reason beside it; no file is written where nothing is held."""
    cap = {"max": ROUTE_CAP, "reason": reason} if reason else None
    assert score_cap_entry(signal, word) == cap
    assert cap is None or score_cap_problems(cap) == []
    side = {"status": "read", "signal": signal, "marks": {}}
    arguments = ["route-cap", "--score", "92", "--route", str(tmp_path / ROUTE_FILE)]
    arguments += ["--draw-route", _file(tmp_path, _route_record(new=side)), "--cap-out", str(tmp_path / "cap.json")]
    if word:
        _file(tmp_path, _word(word), ROUTE_FILE)
    assert main(arguments) == 0
    assert capsys.readouterr().out.strip() == ("79" if reason else "92")
    written = tmp_path / "cap.json"
    assert written.exists() is (cap is not None)
    assert cap is None or json.loads(written.read_text(encoding="utf-8")) == cap


def test_every_signal_is_a_reason():
    assert set(SCORE_CAP_REASONS) == set(DRAW_ROUTE_SIGNALS) - {""} | {BY_FILE}


UNANSWERED = DrawRoute("read")


@pytest.mark.parametrize(
    ("route", "score", "rescored", "sides"),
    [
        # A score of 80 or more promises that the library drew the chart, so somebody has to say so.
        (UNANSWERED, 80, None, ["new"]),
        (UNANSWERED, 100, 92, ["new", "prev"]),
        (UNANSWERED, 79, 92, ["prev"]),
        (UNANSWERED, 79, 79, []),
        (UNANSWERED, 0, 0, []),
        (UNANSWERED, None, None, []),
        (replace(UNANSWERED, new=BY_LIBRARY), 92, 92, ["prev"]),
        (replace(UNANSWERED, new=BY_FILE, prev=BY_LIBRARY), 92, 92, []),
        (replace(UNANSWERED, new_signal="no_data"), 92, None, []),
        (replace(UNANSWERED, new=BY_LIBRARY, prev_signal="unused"), 92, 92, []),
    ],
)
def test_a_review_at_80_or_more_has_to_answer(tmp_path, capsys, route, score, rescored, sides):
    regen = None if rescored is None else {"prev_rescored": rescored}
    assert unanswered_sides(route, score, regen) == sides
    assert unanswered_sides(route, score, None if rescored is None else {"prev_rescored": str(rescored)}) == sides
    side = {"status": "read", "marks": {}}
    record = _route_record(new={**side, "signal": route.new_signal}, prev={**side, "signal": route.prev_signal})
    answer = {s: {"draws": w, "why": "x"} for s, w in (("new", route.new), ("prev", route.prev)) if w}
    arguments = ["route-cap", "--score", "n/a" if score is None else str(score)]
    arguments += ["--route", _file(tmp_path, answer, ROUTE_FILE), "--draw-route", _file(tmp_path, record)]
    if regen:
        arguments += ["--regen-json", _file(tmp_path, regen, "review_regen.json")]
    assert main([*arguments, "--answer-required"]) == 0
    printed = capsys.readouterr()
    assert (printed.out.strip() == "unanswered") is bool(sides)
    assert not sides or f"no answer for {', '.join(sides)}" in printed.err
    # Rules that do not ask for the answer are not held to it.
    assert main(arguments) == 0
    assert capsys.readouterr().out.strip() != "unanswered"


# --- the record and the comment ---------------------------------------------------------------------


def _gate_record(route: DrawRoute | None = None) -> dict:
    inp = _inp() if route is None else _inp(draw_route=route)
    return build_record(decide(inp), spec_id="scatter-annotated", library="altair", score=85, prev_stored=80)


@pytest.mark.parametrize("route", [None, BY_SOURCE, BY_REVIEW, BOTH_PAINTED, DrawRoute("invalid", new=BY_FILE)])
def test_the_gate_record_carries_the_block(route):
    record = _gate_record(route)
    expected = route or DrawRoute()
    assert record["draw_route"] == {
        "status": expected.status,
        "new": expected.new,
        "prev": expected.prev,
        "new_signal": expected.new_signal,
        "prev_signal": expected.prev_signal,
    }
    assert validate_record(record) == []
    assert parse_record_markers(render_record_marker(record)) == [record]


def test_a_record_written_before_the_route_still_validates():
    record = _gate_record()
    del record["draw_route"]
    assert validate_record(record) == []


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ("read", "record.draw_route must be an object with status, new, prev, new_signal, prev_signal"),
        ({"typed": ""}, "record.draw_route must be an object with"),
        ({"status": "ok"}, "record.draw_route.status is not one of DRAW_ROUTE_STATUSES"),
        ({"new": "pygal"}, "record.draw_route.new must be library, file or empty"),
        ({"prev": ["file"]}, "record.draw_route.prev must be library, file or empty"),
        ({"prev_signal": True}, "record.draw_route.prev_signal is not one of DRAW_ROUTE_SIGNALS"),
        ({"status": "missing"}, "record.draw_route.new_signal is set only on a record that was read"),
    ],
)
def test_a_malformed_block_is_rejected(change, error):
    block = {"status": "read", "new": BY_FILE, "prev": "", "new_signal": "no_data", "prev_signal": ""}
    assert draw_route_record_errors(block) == []
    block = change if isinstance(change, str) else {**block, **change}
    assert any(error in problem for problem in draw_route_record_errors(block))
    assert any(error in problem for problem in validate_record({**_gate_record(), "draw_route": block}))


@pytest.mark.parametrize(
    ("route", "new", "live"),
    [
        (BY_SOURCE, "its library", "the file itself (its source)"),
        (BY_REVIEW, "its library", "the file itself (the review)"),
        (NEW_PAINTED, "the file itself (the review)", "its library"),
        (DrawRoute("read", "unused", "", 0, 0), "the file itself (its source)", "not answered"),
    ],
)
def test_the_comment_names_who_draws_each_side(route, new, live):
    line = f"**Drawing route:** the data of the new version is drawn by {new}, of the live version by {live}. "
    summary = render_summary(decide(_inp(draw_route=route)), "80", 85)
    assert line + "A file that draws its data itself scores at most 79." in summary


@pytest.mark.parametrize("route", [DrawRoute(), DrawRoute("invalid"), BOTH_NATIVE])
def test_the_comment_says_nothing_about_any_other_pair(route):
    assert "Drawing route" not in render_summary(decide(_inp(draw_route=route)), "80", 85)


# --- the command that decides ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("with_record", "word", "verdict", "rescored"),
    [
        (True, _word(BY_LIBRARY, BY_FILE), MERGE, ROUTE_CAP),
        (True, _word(BY_LIBRARY, BY_LIBRARY), KEEP, 92),
        (True, None, KEEP, 92),
        (False, _word(BY_LIBRARY, BY_FILE), KEEP, ROUTE_CAP),
    ],
    ids=["painted to native", "native to native", "no word", "no record"],
)
def test_decide_reads_the_record_and_the_word(tmp_path, monkeypatch, with_record, word, verdict, rescored):
    """End to end: a live file re-scored at 92 that draws its data itself loses to a plain 80 its library draws."""
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "gh_output"))
    regen = _regen(prev_rescored=92, prev_checklist=PAINTED, prev_weaknesses=[], improvements=_with_kind(LM_FIX))
    _file(tmp_path, regen, "review_regen.json")
    _file(tmp_path, _checklist_json(NATIVE), "review_checklist.json")
    _file(tmp_path, [], "weaknesses.json")
    if word is not None:
        _file(tmp_path, word, ROUTE_FILE)
    arguments = ["decide", "--spec-id", "scatter-annotated", "--library", "chartjs", "--score", "80"]
    arguments += ["--prev-stored", "92", "--regen-json", str(tmp_path / "review_regen.json")]
    arguments += ["--weaknesses-json", str(tmp_path / "weaknesses.json"), "--prev-renders", "available"]
    arguments += ["--record-out", str(tmp_path / "record.json")]
    if with_record:
        record = draw_route.build_record(JS_NATIVE, JS_SIDE, language="javascript", library="chartjs")
        arguments += ["--draw-route", _file(tmp_path, record)]
    assert main(arguments) == 0
    outputs = _outputs(tmp_path / "gh_output")
    record = json.loads((tmp_path / "record.json").read_text(encoding="utf-8"))
    assert (outputs["verdict"], outputs["prev_rescored"]) == (verdict, str(rescored))
    assert record["draw_route"]["status"] == ("read" if with_record else "missing")
    assert record["draw_route"]["prev"] == (word or {}).get("prev", {}).get("draws", "")
    assert validate_record(record) == []


def test_a_complete_review_of_a_first_generation_has_no_predecessor_side():
    assert route_problems(_word(BY_LIBRARY), NEW_CHECKLIST, score=85) == []
