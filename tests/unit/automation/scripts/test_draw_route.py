"""automation/scripts/draw_route.py: by which route a file draws its chart.

The signal holds a score at 79 and nobody overrules it, so most of these tests
are about what it must not flag: a placeholder beside real series, a label or a
frame a file adds, data or a use of the library the scan cannot read.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from automation.scripts import draw_route
from automation.scripts.draw_route import (
    ABSENT,
    MODULES,
    NO_DATA,
    NO_SIGNAL,
    READ,
    SEABORN_STYLING,
    SIGNAL_TEXT,
    SIGNALS,
    UNJUDGED,
    UNUSED,
    build_record,
    facts,
    note,
    notice_line,
    signal,
)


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


def _signal(source: str, library: str = "pygal") -> str:
    return signal(library, facts(source, library))


# --- the signal: no data passes through pygal ----------------------------------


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
    assert _signal(_pygal(series, marks)) == NO_DATA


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
    assert facts(source, "pygal").marks == ()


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
    assert _signal(_pygal('chart.add("", [0])', call + "\n")) == NO_DATA


LIBRARIES = ["altair", "bokeh", "letsplot", "matplotlib", "plotly", "plotnine", "pygal", "seaborn"]


@pytest.mark.parametrize("library", [library for library in LIBRARIES if library != "pygal"])
def test_only_pygal_has_this_signal(library):
    """Elsewhere a mark the file draws may go through the library: a matplotlib patch, a bokeh glyph."""
    source = f"import {MODULES.get(library, library)} as lib\n" + _pygal('chart.add("", [0])') + "lib.lineplot(x)\n"
    assert _signal(source, library) == NO_SIGNAL


def test_a_set_add_is_no_series():
    assert facts("seen = set()\nseen.add(x)\n", "pygal").series == ()


def test_a_file_that_does_not_parse_is_not_judged():
    assert facts("def broken(:\n", "pygal") is None
    assert signal("pygal", None) == NO_SIGNAL
    assert build_record("def broken(:\n", None, language="python", library="pygal")["new"] == {
        "status": UNJUDGED,
        "signal": NO_SIGNAL,
    }


# --- the signal: the library is not used ---------------------------------------


@pytest.mark.parametrize("library", LIBRARIES)
def test_a_file_that_never_loads_its_library_does_not_use_it(library):
    other = "import numpy as np\nfrom cairosvg import svg2png\n\nfig = draw(np.arange(3))\nsvg2png(fig)\n"
    assert _signal(other, library) == UNUSED
    # Its name in the title or the docstring is no use of it.
    named = f'"""Library: {library} 1.0"""\nTITLE = "maze · python · {MODULES.get(library, library)} · anyplot.ai"\n'
    assert _signal(named + other, library) == UNUSED


@pytest.mark.parametrize("library", LIBRARIES)
@pytest.mark.parametrize(
    "load",
    [
        "import {module}\n",
        "import {module} as lib\n",
        "import {module}.sub as lib\n",
        "from {module} import Chart\n",
        "from {module}.sub import Chart\n",
        'import importlib\nlib = importlib.import_module("{module}")\n',
        'import importlib\nlib = importlib.import_module("{module}.sub")\n',
        'import importlib.util\nspec = importlib.util.find_spec("{module}")\n',
        'lib = __import__("{module}")\n',
    ],
    ids=lambda load: load.splitlines()[-1],
)
def test_a_file_that_loads_its_library_uses_it(library, load):
    """Seaborn is loaded for its styling alone by dozens of files, so there the use counts and not the import."""
    source = load.format(module=MODULES.get(library, library))
    used = source + ("seaborn.heatmap(x)\nlib.heatmap(x)\n" if library == "seaborn" else "")
    assert _signal(used, library) == NO_SIGNAL


@pytest.mark.parametrize(
    "code",
    [
        "",
        'sns.set_theme(style="ticks", rc={"axes.facecolor": PAGE_BG})\nsns.despine(ax=ax)',
        'cmap = sns.blend_palette(["#fff", "#000"], as_cmap=True)\nax.pcolormesh(z, cmap=cmap)',
        'tips = sns.load_dataset("tips")\nax.bar(tips["day"], tips["total_bill"])',
        'sns.move_legend(ax, "upper left")\nsns.set_context("talk")',
    ],
)
def test_seaborn_for_styling_alone_is_not_used(code):
    matplotlib = "import matplotlib.pyplot as plt\nfig, ax = plt.subplots()\nax.pie(values)\n"
    assert _signal(f"import seaborn as sns\n{matplotlib}{code}\n", "seaborn") == UNUSED
    assert _signal(f"from seaborn import set_theme\n{matplotlib}set_theme()\n", "seaborn") == UNUSED


@pytest.mark.parametrize(
    "code",
    [
        "import seaborn as sns\nsns.heatmap(z, ax=ax)",
        "import seaborn\nseaborn.kdeplot(x)",
        "import seaborn as sns\ngrid.map(sns.lineplot, 'x', 'y')",
        "import seaborn as sns\nplot = sns.scatterplot\nplot(x=x, y=y)",
        "import seaborn as sns\ngetattr(sns, 'lineplot')(x=x, y=y)",
        "import seaborn as sns\ndraw(sns)",
        "import seaborn as sns\nsns.something_new(x)",
        "import seaborn.objects as so\nso.Plot(df, x='a')",
        "import seaborn as sns\nsns.objects.Plot(df, x='a')",
        "import seaborn as sns\nso = sns.objects\nso.Plot(df, x='a')",
        "import seaborn as sns\nax.bar(x, y, estimator=sns)",
        "from seaborn import set_theme\nimport seaborn.objects as so\nset_theme()\nso.Plot(df)",
        "from seaborn import heatmap\nheatmap(z)",
        "from seaborn import objects as so\nso.Plot(df)",
        "from seaborn.axisgrid import FacetGrid\nFacetGrid(df)",
        "def panel(ax):\n    import seaborn as sns\n\n    sns.lineplot(x=x, y=y, ax=ax)",
    ],
)
def test_every_doubt_about_seaborn_is_a_use(code):
    assert _signal(code + "\n", "seaborn") == NO_SIGNAL


def test_what_counts_as_styling_exists_in_seaborn_and_draws_nothing():
    """A name seaborn does not have would be a typo; one that draws would hold a chart of its own at 79."""
    seaborn = pytest.importorskip("seaborn")
    assert sorted(name for name in SEABORN_STYLING if not hasattr(seaborn, name)) == []
    assert not {name for name in SEABORN_STYLING if name.endswith("plot") or name.endswith("map")}


def test_the_library_not_used_comes_first():
    """A pygal file that loads no pygal and draws marks has both; the wider reason is the one to name."""
    assert _signal("import cairosvg\nparts.append(f'<rect x=\"{x}\"/>')\n") == UNUSED


# --- the record, the note and the notice --------------------------------------


def test_the_script_knows_nothing_of_the_spec():
    """The question is asked of the file, so no plot is exempt and none is ruled out."""
    text = note(build_record(_pygal('chart.add("", [0])'), None, language="python", library="pygal"))
    assert "A signal that says yes is the answer\nfor that side (review_route.json)" in text
    source = SCRIPT.read_text(encoding="utf-8").split('"""', 2)[2]  # the code, without the module's text
    assert "spec" not in source.lower()


def test_the_record_names_lines_and_counts_only():
    source = _pygal('chart.add("secret title", [0])', "class Own(Graph):\n    x = chart._plot\n" + NODE)
    record = build_record(source, NATIVE, language="python", library="pygal")
    assert record["version"] == draw_route.RECORD_VERSION
    assert record["new"]["status"] == READ and record["new"]["signal"] == NO_DATA
    assert record["new"]["series"] == [] and len(record["new"]["placeholders"]) == 1
    assert len(record["new"]["marks"]["svg.node"]) == 1
    assert len(record["new"]["subclasses"]) == 1 and len(record["new"]["private"]) == 1
    assert record["prev"]["signal"] == NO_SIGNAL and len(record["prev"]["series"]) == 1
    assert "secret title" not in json.dumps(record) and "secret title" not in note(record)
    assert "Own" not in note(record)


def test_the_note_says_the_signal_of_both_sides_in_the_words_the_prompt_names():
    record = build_record(_pygal('chart.add("", [0])'), NATIVE, language="python", library="pygal")
    text = note(record)
    new, prev = text.split("Predecessor:")
    assert "- signal THE FILE DRAWS THE DATA: yes, no series holds data" in new
    assert "- signal THE FILE DRAWS THE DATA: no\n" in prev
    unused = note(build_record("import cairosvg\n", NATIVE, language="python", library="pygal"))
    assert "- signal THE FILE DRAWS THE DATA: yes, the library is not used" in unused
    prompts = SCRIPT.parents[2] / "prompts"
    for path in ("quality-criteria.md", "workflow-prompts/ai-quality-review.md"):
        assert "`signal THE FILE DRAWS THE DATA: yes`" in (prompts / path).read_text(encoding="utf-8"), path


def test_every_signal_has_its_words():
    assert set(SIGNAL_TEXT) == set(SIGNALS) - {NO_SIGNAL}


def test_a_first_generation_and_another_language_say_so():
    first = build_record(NATIVE, None, language="python", library="pygal")
    assert first["prev"] == {"status": ABSENT, "signal": NO_SIGNAL}
    assert "Predecessor: no file" in note(first)
    other = build_record("const x = 1;", None, language="javascript", library="d3")
    assert other["new"] == {"status": UNJUDGED, "signal": NO_SIGNAL}
    assert "New implementation: not judged" in note(other)


def test_a_long_list_of_lines_is_cut():
    lines = note(build_record(_pygal("", NODE * 20), None, language="python", library="pygal"))
    assert "svg.node: 20 (lines " in lines and ", …)" in lines


def test_the_notice_is_one_line():
    record = build_record(_pygal('chart.add("", [0])'), NATIVE, language="python", library="pygal")
    assert notice_line(record) == (
        "::notice::draw_route library=pygal new=signal/0/1/1 prev=ok/1/0/0 (verdict/series/placeholders/own marks)"
    )


ARGUMENTS = ["--language", "python", "--library", "pygal"]


@pytest.mark.parametrize("prev", [True, False], ids=["regeneration", "first"])
def test_the_command_writes_the_record_and_the_note(tmp_path, prev):
    """As impl-review runs it: isolated, from a copy outside the repository, with files that may be missing."""
    script = tmp_path / "regen-tools" / "draw_route.py"
    script.parent.mkdir()
    script.write_bytes(SCRIPT.read_bytes())
    (tmp_path / "new.py").write_text(_pygal('chart.add("", [0])'), encoding="utf-8")
    if prev:
        (tmp_path / "prev.py").write_text(NATIVE, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-I", str(script), "--source", "new.py", "--prev", "prev.py", *ARGUMENTS]
        + ["--out", "record.json", "--note", "note.txt"],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin", "GITHUB_STEP_SUMMARY": str(tmp_path / "summary")},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("::notice::draw_route library=pygal new=signal/")
    record = json.loads((tmp_path / "record.json").read_text(encoding="utf-8"))
    assert record["new"]["signal"] == NO_DATA
    assert record["prev"]["status"] == (READ if prev else ABSENT)
    assert "signal THE FILE DRAWS THE DATA: yes" in (tmp_path / "note.txt").read_text(encoding="utf-8")
    summary = (tmp_path / "summary").read_text(encoding="utf-8")
    assert summary == "**Drawing route:** the file draws the data (new: no series holds data)\n"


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
    assert json.loads(record.read_text(encoding="utf-8"))["new"]["signal"] == NO_DATA


def test_the_script_needs_the_standard_library_only():
    """It runs under `python -I` from a lone copy, next to no package of this repository."""
    text = SCRIPT.read_text(encoding="utf-8")
    imports = {line.split()[1].split(".")[0] for line in text.splitlines() if line.startswith(("import ", "from "))}
    assert imports <= {"__future__", "argparse", "ast", "json", "os", "re", "sys", "pathlib", "typing"}
