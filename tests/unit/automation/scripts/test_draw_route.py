"""automation/scripts/draw_route.py: by which route a file draws its chart.

The signal decides a score of 0 and nobody overrules it, so most of these tests
are about what it must not flag: a placeholder beside real series, a label or a
frame a file adds, data the scan cannot read.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from automation.scripts import draw_route
from automation.scripts.draw_route import ABSENT, READ, UNJUDGED, build_record, facts, note, notice_line, signal


SCRIPT = Path(draw_route.__file__)

HEAD = '''""" anyplot.ai
heatmap-basic: Basic Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: 81/100 | Created: 2026-11-10
"""

import pygal

'''
NATIVE = HEAD + 'chart = pygal.Bar()\nchart.add("a", [1, 2, 3])\nchart.render_to_png("plot.png")\n'
# One spelling of each way a file draws a mark of its own.
NODE = 'rect = self.svg.node(group, "rect", x=1, y=2)\n'
SUBELEMENT = 'ET.SubElement(svg, "rect", {"x": "1"})\n'
MARKUP = 'parts.append(f\'<rect x="{x}" y="{y}"/>\')\n'
MARKS = {"svg.node": NODE, "element tree": SUBELEMENT, "SVG markup": MARKUP}


def _pygal(series: str, marks: str = NODE) -> str:
    return HEAD + f"chart = pygal.Bar()\n{series}\n{marks}"


def _signal(source: str, library: str = "pygal") -> bool:
    return signal(library, facts(source))


# --- the signal ---------------------------------------------------------------


@pytest.mark.parametrize("marks", MARKS.values(), ids=MARKS.keys())
@pytest.mark.parametrize(
    "series",
    [
        'chart.add("", [0])',
        'chart.add("", [])',
        'chart.add("", [0, 0], stroke=False)',
        'chart.add("", [(0, 0)])',
        'chart.add("", [None])',
        "chart.add(phase, [None] * n_tasks)",
        'chart.add("", [0 for _ in rows])',
        'chart.add("", [(0, 0) for _ in rows])',
        'chart.add("", [{"value": 0, "color": "#fff"}])',
        'chart.add("", values=[0.0])',
        'chart.add("", -0)',
        'chart.add("", [float("nan")])',
        'chart.add("", [math.nan, np.nan])',
        'EMPTY = [0, 0]\nchart.add("", EMPTY)',
        "",  # no series at all: the file draws everything itself
    ],
)
def test_a_file_that_hands_pygal_no_data_and_draws_itself_has_the_signal(series, marks):
    assert _signal(_pygal(series, marks))


@pytest.mark.parametrize(
    "series",
    [
        'chart.add("a", [1, 2, 3])',
        'chart.add("a", df[SALES].tolist())',
        'chart.add("a", [0, 0, 1])',
        'chart.add("", [0])\nchart.add("a", [4, 5])',  # a legend entry beside a real series
        'chart.add("a", [{"value": 1, "color": ramp(v)} for v in row])',  # the native heatmap
        'chart.add("a", [0.0 if v is None else v for v in row])',
        'chart.add("a", [float("1.5")])',
        'chart.add("a", [float(value)])',
        'values = [0]\nvalues.append(3)\nchart.add("a", values)',
        'values = [0]\nvalues = rows\nchart.add("a", values)',
        'values = [0]\nvalues += rows\nchart.add("a", values)',
        'for values in table:\n    chart.add("a", values)',
        'values = [0]\nfor values in table:\n    chart.add("a", values)',
        'def add(values):\n    chart.add("a", values)',
        'values = [0]\nadd = lambda values: chart.add("a", values)',
        'chart.add("a", [False, True])',
        'chart.add("a", "000")',
    ],
)
def test_a_series_that_holds_or_may_hold_data_is_no_signal(series):
    """The scan reads what is written out; anything else counts as data."""
    assert not _signal(_pygal(series))


@pytest.mark.parametrize(
    "marks",
    [
        "",
        'self.svg.node(group, "text", x=1, y=2)\n',
        'self.svg.node(group, "g")\n',
        "self.svg.node(group)\n",
        'ET.SubElement(svg, "text", {"x": "1"})\n',
        "parts.append(f'<text x=\"{x}\">{label}</text>')\n",
        "note = 'the rect and the path of the line'\n",
        "# <rect x='1'/> in a comment\n",
    ],
)
def test_text_groups_and_prose_are_no_marks(marks):
    assert not _signal(_pygal('chart.add("", [0])', marks))


@pytest.mark.parametrize(
    "source",
    [
        '"""\nheatmap-basic draws <rect x="1"/> cells.\n"""\nimport pygal\n',
        'def ramp(t):\n    """The color of a <rect x="1"/> cell."""\n    return t\n',
        'class Own:\n    """Draws <line x1="0"/>."""\n',
    ],
    ids=["header", "function", "class"],
)
def test_a_docstring_is_no_mark(source):
    assert facts(source).marks == ()


@pytest.mark.parametrize(
    "call",
    [
        'ET.SubElement(svg, f"{{{NS}}}rect", {"x": "1"})',
        'etree.SubElement(g, "{http://www.w3.org/2000/svg}circle")',
        'SubElement(svg, NS + "path")',
        'ET.Element("{ns}line")',
        'ET.SubElement(svg, tag="rect")',
        'chart.svg.node(group, "circle")',
        'svg.node(group, tag="path")',
        "self.svg.node(group, shape)",  # a tag the file computes
        "self.svg.line(group, points, close=False)",
        "parts.append('<svg:rect x=\"1\"/>')",
    ],
)
def test_every_spelling_of_a_mark_is_found(call):
    assert _signal(_pygal('chart.add("", [0])', call + "\n"))


@pytest.mark.parametrize("library", ["matplotlib", "seaborn", "plotly", "bokeh", "altair", "plotnine", "letsplot"])
def test_only_pygal_has_the_signal(library):
    """Elsewhere a hand-drawn mark goes through a public call, which the route test allows."""
    assert not _signal(_pygal('chart.add("", [0])'), library)


def test_a_set_add_is_no_series():
    assert facts("seen = set()\nseen.add(x)\n").series == ()


def test_a_file_that_does_not_parse_is_not_judged():
    assert facts("def broken(:\n") is None
    assert not signal("pygal", None)
    assert build_record("def broken(:\n", None, language="python", library="pygal", shape="table")["new"] == {
        "status": UNJUDGED,
        "signal": False,
    }


# --- the specs the route is not asked of --------------------------------------


PLOTS = SCRIPT.parents[2] / "plots"
# A spec's shape follows from its own text or from the override list of core/spec_roles.py.
DRAWN_EVERYWHERE = [
    "chessboard-basic",
    "chessboard-pieces",
    "maze-circular",
    "maze-printable",
    "sudoku-basic",
    "crossword-basic",
    "qrcode-basic",
    "datamatrix-basic",
    "barcode-code128",
    "barcode-ean13",
    "feynman-basic",
]


def _shape(spec: str) -> str | None:
    return draw_route.spec_shape(spec, (PLOTS / spec / "specification.md").read_text(encoding="utf-8"))


@pytest.mark.parametrize("spec", DRAWN_EVERYWHERE)
def test_a_spec_every_library_draws_is_exempt(spec):
    """Asking such a spec who drew it would take its files one library after another."""
    assert _shape(spec) == draw_route.GENERATED
    record = build_record(
        _pygal('chart.add("", [0])'),
        _pygal('chart.add("", [0])'),
        language="python",
        library="pygal",
        shape=_shape(spec),
    )
    assert record["applies"] is False
    assert record["new"]["signal"] is False and record["prev"]["signal"] is False


@pytest.mark.parametrize("spec", ["heatmap-basic", "bar-basic", "sankey-basic", "network-basic", "heatmap-correlation"])
def test_a_chart_of_data_is_asked(spec):
    assert draw_route.applies(_shape(spec))


@pytest.mark.parametrize("shape", [None, "generated"])
@pytest.mark.parametrize(
    ("language", "library"), [("python", "pygal"), ("python", "matplotlib"), ("javascript", "muix"), ("r", "ggplot2")]
)
def test_the_exemption_holds_in_every_library(shape, language, library):
    record = build_record("chart.add('', [0])", None, language=language, library=library, shape=shape)
    text = note(record)
    assert "the drawing route applies to this spec: no" in text
    assert "no cap for a workaround here" in text
    assert "NOT FEASIBLE" not in text and "New implementation" not in text


def test_an_unknown_shape_is_exempt_and_says_so():
    """A file wrongly spared loses nothing; one wrongly scored 0 loses its place."""
    assert draw_route.applies(None) is False
    unknown = build_record(NATIVE, None, language="python", library="pygal", shape=None)
    assert "the spec's data shape could not be read" in note(unknown)
    assert "shape=unknown applies=no" in notice_line(unknown)


@pytest.mark.parametrize("text", [None, "", "# no data section\n"])
def test_a_spec_that_cannot_be_read_never_raises(text):
    assert draw_route.spec_shape("no-such-spec", text) in (None, "table")


def test_the_note_names_the_exemption_in_the_words_of_the_prompts():
    prompts = SCRIPT.parents[2] / "prompts"
    for path in ("quality-criteria.md", "workflow-prompts/ai-quality-review.md"):
        text = (prompts / path).read_text(encoding="utf-8")
        assert "`the drawing route applies to this spec: no`" in text, path
    asked = build_record(NATIVE, None, language="python", library="pygal", shape="table")
    assert "the drawing route applies to this spec: yes" in note(asked)


# --- the record, the note and the notice --------------------------------------


def test_the_record_names_lines_and_counts_only():
    source = _pygal('chart.add("secret title", [0])', "class Own(Graph):\n    x = chart._plot\n" + NODE)
    record = build_record(source, NATIVE, language="python", library="pygal", shape="table")
    assert record["version"] == draw_route.RECORD_VERSION
    assert record["new"]["status"] == READ and record["new"]["signal"] is True
    assert record["new"]["series"] == [] and len(record["new"]["placeholders"]) == 1
    assert len(record["new"]["marks"]["svg.node"]) == 1
    assert len(record["new"]["subclasses"]) == 1 and len(record["new"]["private"]) == 1
    assert record["prev"]["signal"] is False and len(record["prev"]["series"]) == 1
    assert "secret title" not in json.dumps(record) and "secret title" not in note(record)
    assert "Own" not in note(record)


def test_the_note_says_the_signal_of_both_sides_in_the_words_the_prompt_names():
    record = build_record(_pygal('chart.add("", [0])'), NATIVE, language="python", library="pygal", shape="table")
    text = note(record)
    new, prev = text.split("Predecessor:")
    assert "- signal NOT FEASIBLE: yes" in new and "- signal NOT FEASIBLE: no" in prev
    prompts = SCRIPT.parents[2] / "prompts"
    for path in ("quality-criteria.md", "workflow-prompts/ai-quality-review.md", "quality-evaluator.md"):
        assert "`signal NOT FEASIBLE: yes`" in (prompts / path).read_text(encoding="utf-8"), path


def test_a_first_generation_and_another_language_say_so():
    first = build_record(NATIVE, None, language="python", library="pygal", shape="table")
    assert first["prev"] == {"status": ABSENT, "signal": False}
    assert "Predecessor: no file" in note(first)
    other = build_record("const x = 1;", None, language="javascript", library="d3", shape="table")
    assert other["new"] == {"status": UNJUDGED, "signal": False}
    assert "New implementation: not judged" in note(other)


def test_a_long_list_of_lines_is_cut():
    lines = note(build_record(_pygal("", NODE * 20), None, language="python", library="pygal", shape="table"))
    assert "svg.node: 20 (lines " in lines and ", …)" in lines


def test_the_notice_is_one_line():
    record = build_record(_pygal('chart.add("", [0])'), NATIVE, language="python", library="pygal", shape="table")
    assert notice_line(record) == (
        "::notice::draw_route library=pygal shape=table applies=yes new=signal/0/1/1 prev=ok/1/0/0 "
        "(verdict/series/placeholders/own marks)"
    )


ARGUMENTS = ["--language", "python", "--library", "pygal", "--spec-id", "heatmap-basic", "--spec-file"]
ARGUMENTS.append(str(PLOTS / "heatmap-basic" / "specification.md"))


@pytest.mark.parametrize("prev", [True, False], ids=["regeneration", "first"])
def test_the_command_writes_the_record_and_the_note(tmp_path, prev):
    """As impl-review runs it: isolated, from a copy outside the repository, with files that may be missing."""
    script = tmp_path / "regen-tools" / "draw_route.py"
    script.parent.mkdir()
    script.write_bytes(SCRIPT.read_bytes())
    script.with_name("adaptability_check.py").write_bytes(SCRIPT.with_name("adaptability_check.py").read_bytes())
    (tmp_path / "new.py").write_text(_pygal('chart.add("", [0])'), encoding="utf-8")
    (tmp_path / "spec.md").write_bytes((PLOTS / "heatmap-basic" / "specification.md").read_bytes())
    if prev:
        (tmp_path / "prev.py").write_text(NATIVE, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-I", str(script), "--source", "new.py", "--prev", "prev.py", "--language", "python"]
        + ["--spec-id", "heatmap-basic", "--spec-file", "spec.md"]
        + ["--library", "pygal", "--out", "record.json", "--note", "note.txt"],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin", "GITHUB_STEP_SUMMARY": str(tmp_path / "summary")},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("::notice::draw_route library=pygal shape=table applies=yes new=signal/")
    record = json.loads((tmp_path / "record.json").read_text(encoding="utf-8"))
    assert record["new"]["signal"] is True
    assert record["prev"]["status"] == (READ if prev else ABSENT)
    assert "signal NOT FEASIBLE: yes" in (tmp_path / "note.txt").read_text(encoding="utf-8")
    assert (tmp_path / "summary").read_text(encoding="utf-8") == "**Drawing route:** signal not feasible (new)\n"


def test_a_pair_without_the_signal_leaves_the_summary_alone(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    (tmp_path / "new.py").write_text(NATIVE, encoding="utf-8")
    assert draw_route.main(["--source", str(tmp_path / "new.py"), *ARGUMENTS]) == 0
    assert "new=ok/1/0/0 prev=absent" in capsys.readouterr().out
    assert not (tmp_path / "summary").exists()


def test_a_missing_source_is_absent(tmp_path, capsys):
    assert draw_route.main(["--source", str(tmp_path / "none.py"), *ARGUMENTS]) == 0
    assert "new=absent" in capsys.readouterr().out


def test_a_summary_that_cannot_be_written_never_costs_the_record(tmp_path, monkeypatch, capsys):
    """The workflow step drops both files when the script fails."""
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "no-such-directory" / "summary"))
    (tmp_path / "new.py").write_text(_pygal('chart.add("", [0])'), encoding="utf-8")
    record = tmp_path / "record.json"
    assert draw_route.main(["--source", str(tmp_path / "new.py"), *ARGUMENTS, "--out", str(record)]) == 0
    assert "::warning::draw_route: the job summary was not written" in capsys.readouterr().out
    assert json.loads(record.read_text(encoding="utf-8"))["new"]["signal"] is True


def test_a_lone_copy_without_the_mirror_exempts_every_spec(tmp_path):
    script = tmp_path / "draw_route.py"
    script.write_bytes(SCRIPT.read_bytes())
    (tmp_path / "new.py").write_text(_pygal('chart.add("", [0])'), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-I", str(script), "--source", "new.py", *ARGUMENTS],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert result.returncode == 0, result.stderr
    assert "shape=unknown applies=no new=ok/0/1/1" in result.stdout


def test_the_script_needs_the_standard_library_only():
    """It runs under `python -I` from a lone copy, next to no package of this repository."""
    text = SCRIPT.read_text(encoding="utf-8")
    imports = {line.split()[1].split(".")[0] for line in text.splitlines() if line.startswith(("import ", "from "))}
    standard = {"__future__", "argparse", "ast", "functools", "importlib", "json", "os", "re", "sys"}
    assert imports <= standard | {"pathlib", "types", "typing"}
