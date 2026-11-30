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
from core.constants import SUPPORTED_LIBRARIES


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


def _signal(source: str, library: str = "pygal", language: str = "python") -> str:
    return signal(facts(source, library, language))


def _script(source: str, library: str) -> str:
    return _signal(source, library, "javascript")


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
def test_no_other_python_library_has_this_signal(library):
    """Elsewhere a mark the file draws may go through the library: a matplotlib patch, a bokeh glyph."""
    source = f"import {MODULES.get(library, library)} as lib\n" + _pygal('chart.add("", [0])') + "lib.lineplot(x)\n"
    assert _signal(source, library) == NO_SIGNAL


def test_a_set_add_is_no_series():
    assert facts("seen = set()\nseen.add(x)\n", "pygal").series == ()


def test_a_file_that_does_not_parse_is_not_judged():
    assert facts("def broken(:\n", "pygal") is None
    assert signal(None) == NO_SIGNAL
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


# --- the signal: no data passes through a JavaScript chart ----------------------

CHARTJS = """// anyplot.ai
const ctx = document.getElementById("c").getContext("2d");
const painter = {{ id: "painter", afterDraw(chart) {{ const c = chart.ctx; c.fillRect(0, 0, 4, 4); }} }};
new Chart(ctx, {{
  type: "scatter",
  data: {{ {datasets} }},
  plugins: [painter],
}});
"""
HIGHCHARTS = """const chart = Highcharts.chart("container", {{
  title: {{ text: "heatmap-basic · javascript · highcharts · anyplot.ai" }},
  plotOptions: {{ series: {{ animation: false }} }},
  {series}
}});
const r = chart.renderer;
r.rect(1, 2, 3, 4, 0).add();
"""
ECHARTS = """const chart = echarts.init(document.getElementById("container"));
chart.setOption({{
  {series}
  graphic: [{{ type: "line", shape: {{ x1: 0, y1: 0, x2: 1, y2: 1 }} }}],
}});
"""
MUIX = """import {{ ChartsDataProvider }} from "@mui/x-charts/ChartsDataProvider";
import {{ ChartsXAxis }} from "@mui/x-charts/ChartsXAxis";
import {{ useXScale, useYScale }} from "@mui/x-charts/hooks";
{imports}
function Cells() {{
  const x = useXScale();
  return <g>{{cells.map((c) => <rect key={{c.id}} x={{x(c.x)}} width={{4}} />)}}</g>;
}}
export default function Chart() {{
  return (
    <ChartsDataProvider {series}>
      <Cells />
      <ChartsXAxis label="Don't panic" />
    </ChartsDataProvider>
  );
}}
"""


def _chartjs(datasets: str) -> str:
    return _script(CHARTJS.format(datasets=datasets), "chartjs")


def _highcharts(series: str, more: str = "") -> str:
    return _script(HIGHCHARTS.format(series=series) + more, "highcharts")


def _echarts(series: str, more: str = "") -> str:
    return _script(ECHARTS.format(series=series) + more, "echarts")


def _muix(series: str = "series={[]}", imports: str = "", more: str = "") -> str:
    return _script(MUIX.format(series=series, imports=imports) + more, "muix")


@pytest.mark.parametrize(
    "datasets",
    [
        "datasets: []",
        "labels: ['a', 'b'], datasets: [ ]",
        "datasets: [{ data: [] }]",
        "datasets: [{ data: [], showLine: false, pointRadius: 0 }]",
        'datasets: [{ label: "Retained", data: [ ], backgroundColor: t.palette[0] }, { label: "Churned", data: [] }]',
        'datasets: [{ label: "only a legend entry" }]',
        "datasets: [ /* nothing: the plugin draws */ ]",
        'datasets: [{ label: "datasets: [1, 2]", data: [] }]',  # a string is no code
    ],
)
def test_a_chartjs_file_with_empty_datasets_draws_its_data_itself(datasets):
    assert _chartjs(datasets) == NO_DATA


@pytest.mark.parametrize(
    "datasets",
    [
        "datasets: [{ data: points }]",
        "datasets: [{ data: [1, 2, 3] }]",
        "datasets: [{ data: [] }, { data: points }]",
        "datasets: [{ data }]",
        "datasets: [{ ...base, data: [] }]",
        "datasets: [...layers]",
        "datasets: [makeDataset()]",
        'datasets: [{ "data": points }]',
        'datasets: [{ ["data"]: points }]',
        "datasets: rows.map((r) => ({ data: r }))",
        "datasets: layers",
        "datasets",
        '"datasets": layers',
    ],
)
def test_a_chartjs_dataset_that_holds_or_may_hold_data_is_no_signal(datasets):
    assert _chartjs(datasets) == NO_SIGNAL


@pytest.mark.parametrize(
    "fill",
    [
        "chart.data.datasets[0].data = points;",
        "chart.data.datasets.push({ data: points });",
        "chart.data.datasets = layers;",
        "axisSets.forEach((set, k) => (set.data = axes[k]));",  # line-3d-trajectory, flagged by the first count
        "chart.data.datasets[0].data.push(1);",
        "Object.assign(chart.data.datasets[0], more);",
    ],
)
def test_a_chart_that_is_filled_later_is_no_signal(fill):
    assert _script(CHARTJS.format(datasets="datasets: [{ data: [] }]") + fill, "chartjs") == NO_SIGNAL


@pytest.mark.parametrize("series", ["series: []", "series: [ ],", "series: [\n  // drawn by hand below\n  ],"])
def test_a_highcharts_file_with_an_empty_series_draws_its_data_itself(series):
    assert _highcharts(series) == NO_DATA


@pytest.mark.parametrize(
    "series",
    [
        # The five files the first count flagged wrongly: the series under a name, or a shorthand.
        "series,",
        "series: tiers,",
        "series: tiers.map((t) => ({ data: t })),",
        "series: [{ data: points }],",
        "series: [{ data: [] }],",  # Highcharts draws a legend entry of it: the review weighs that
        "series: [...groups],",
        "...base,\n  series: more,",
        '"series": groups,',
        "",
    ],
)
def test_a_highcharts_series_that_holds_or_may_hold_data_is_no_signal(series):
    assert _highcharts(series) == NO_SIGNAL


@pytest.mark.parametrize(
    "more",
    [
        "chart.addSeries({ data: points });",
        "chart.series[0].setData(points);",
        "chart.series[0].addPoint(1);",
        "const series = groups.map((g) => ({ data: g }));",
        "const series = [];\nseries.push({ data: points });",
        'chart.update({ ["series"]: groups });',
    ],
)
def test_a_highcharts_series_that_is_added_later_is_no_signal(more):
    assert _highcharts("series: [],", more) == NO_SIGNAL


def test_highcharts_needs_the_renderer_and_a_mark():
    without = 'Highcharts.chart("container", { series: [] });\n'
    assert _script(without, "highcharts") == NO_SIGNAL
    assert _script(without + "panel.rect(1, 2, 3, 4);\n", "highcharts") == NO_SIGNAL
    assert _script(without + "chart.renderer.text(word, x, y).add();\n", "highcharts") == NO_DATA  # a word cloud


@pytest.mark.parametrize("series", ["", "series: [],"])
def test_an_echarts_file_with_graphic_elements_alone_draws_its_data_itself(series):
    assert _echarts(series) == NO_DATA


@pytest.mark.parametrize(
    ("series", "more"),
    [
        ('series: [{ type: "heatmap", data: cells }],', ""),
        # A custom series holds the data, and ECharts calls renderItem for each datum.
        ('series: [{ type: "custom", renderItem: cell, data: cells }],', ""),
        ("series,", ""),
        ("series: layers,", ""),
        ("dataset: { source: rows },", ""),
        ('"series": layers,', ""),
        ("...base,", "const base = { series: layers };"),
        ("", "option.series = layers;"),
        ("", "chart.setOption({ series: layers });"),
    ],
)
def test_an_echarts_series_that_holds_or_may_hold_data_is_no_signal(series, more):
    assert _echarts(series, more) == NO_SIGNAL


@pytest.mark.parametrize("series", ["series={[]}", "series={ [ ] }", "width={800}"])
def test_a_muix_file_without_a_plot_and_without_data_draws_its_data_itself(series):
    assert _muix(series) == NO_DATA


@pytest.mark.parametrize(
    "imports",
    [
        'import type { ChartSeriesType } from "@mui/x-charts/internals";',
        'import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";',
        'import { ChartsReferenceLine, ChartsGrid } from "@mui/x-charts";',
        'import { Delaunay } from "d3-delaunay"\nimport { ChartsYAxis } from "@mui/x-charts/ChartsYAxis"',
    ],
)
def test_what_muix_imports_for_the_frame_is_no_plot(imports):
    assert _muix(imports=imports) == NO_DATA


@pytest.mark.parametrize(
    ("series", "imports", "more"),
    [
        ("series={groups}", "", ""),
        ("series={[{ data: points }]}", "", ""),
        ("{...chartProps}", "", "const chartProps = { series: groups };"),
        ("{...chartProps}", "", ""),
        ("series={[]}", 'import { ScatterPlot } from "@mui/x-charts/ScatterChart";', ""),
        ("series={[]}", 'import { BarChart } from "@mui/x-charts";', ""),
        ("series={[]}", 'import { SomethingNew } from "@mui/x-charts";', ""),
        ("series={[]}", 'import { ChartsText as Plot } from "@mui/x-charts";', ""),
        ("series={[]}", 'import * as charts from "@mui/x-charts";', ""),
        ("series={[]}", 'import Charts from "@mui/x-charts";', ""),
        ("series={[]}", "", 'const { BarPlot } = await import("@mui/x-charts/BarChart");'),
        ("series={[]}", "", "const series = groups;"),
        ("series={[]}", "", "<LineChart series={[{ data: points }]} />"),
    ],
)
def test_a_muix_file_that_draws_or_may_draw_is_no_signal(series, imports, more):
    assert _muix(series, imports, more) == NO_SIGNAL


@pytest.mark.parametrize(
    ("library", "source"),
    [
        ("chartjs", 'new Chart(c, { type: "bar", data: { datasets: [] } });\n'),
        ("highcharts", 'const chart = Highcharts.chart("c", { series: [] });\nchart.renderer.g();\n'),
        ("echarts", 'echarts.init(c).setOption({ title: { text: "graphic" } });\n'),
        ("muix", 'import { ChartContainer } from "@mui/x-charts";\n<ChartContainer series={[]} />\n'),
    ],
)
def test_a_file_that_draws_nothing_itself_is_no_signal(library, source):
    """Then the scan has missed how the data goes in, or the picture is empty, which AR-04 finds."""
    assert _script(source, library) == NO_SIGNAL


@pytest.mark.parametrize(
    "noise",
    [
        "// datasets: rows",
        "/* datasets: rows,\n   chart.data.datasets[0].data = rows */",
        'const text = "datasets: rows and chart.data.datasets[0].data = rows";',
        "const text = 'it\\'s datasets: rows';",
        "const text = `datasets: rows ${1 + 1} .data = rows`;",
        "const text = `a ${`b ${1} datasets: rows`} c`;",
        'const re = /datasets: [/]rows"/g;',
        "const half = a / b; const c = d / e;",
        "const url = 'https://anyplot.ai'; const n = 4 / 2; // datasets: rows",
    ],
)
def test_comments_strings_templates_and_regexes_are_no_code(noise):
    assert _script(noise + "\n" + CHARTJS.format(datasets="datasets: []"), "chartjs") == NO_DATA


def test_what_a_template_holds_in_braces_is_code():
    filled = "const text = `${(chart.data.datasets[0].data = rows).length} rows`;\n"
    assert _script(CHARTJS.format(datasets="datasets: []") + filled, "chartjs") == NO_SIGNAL


@pytest.mark.parametrize("broken", ["{", "[", "(", "`", '"', "/*", "datasets: [", "new Chart(c, { data: { datasets: ["])
def test_a_script_that_does_not_parse_is_no_signal_and_never_an_error(broken):
    source = CHARTJS.format(datasets="datasets: [{ data: points }]")
    assert _script(source + broken, "chartjs") == NO_SIGNAL
    assert _script(broken, "chartjs") in (NO_SIGNAL, UNUSED)


# --- the signal: no trace in a plotly figure ------------------------------------

PLOTLY = 'import plotly.graph_objects as go\nfig = go.Figure()\n{body}\nfig.write_image("plot.png")\n'


@pytest.mark.parametrize(
    "body",
    [
        'fig.add_shape(type="rect", x0=0, x1=1, y0=0, y1=1)',
        'fig.add_annotation(x=0, y=0, text="5")\nfig.update_layout(shapes=[{"type": "path", "path": p}])',
        'fig.update_layout(go.Layout(images=[{"source": png}]))',
        "fig = go.Figure(layout=go.Layout(shapes=tiles))",
    ],
)
def test_a_plotly_figure_of_annotation_layers_alone_draws_its_data_itself(body):
    assert _signal(PLOTLY.format(body=body), "plotly") == NO_DATA


@pytest.mark.parametrize(
    "body",
    [
        "fig.add_trace(go.Scatter(x=x, y=y))",
        "fig.add_traces(traces)",
        "fig.add_bar(x=x, y=y)",
        "fig = go.Figure(go.Heatmap(z=z))",
        "fig = go.Figure(data=traces)",
        "fig = go.Figure({'data': traces})",
        "fig.data = traces",
        "fig.update(data=traces)",
        "fig = go.Figure(frames=frames)",
        "fig = build(go)",
        "import plotly.figure_factory as ff\nfig = ff.create_gantt(df)",
        "import plotly.express as px\nfig = px.bar(df)",
        "from plotly.graph_objects import Scatter\nfig.add_shape()",
        "import plotly\nfig = plotly.graph_objects.Figure(data)",
        "",
    ],
)
def test_a_plotly_figure_that_has_or_may_have_a_trace_is_no_signal(body):
    shape = "\nfig.add_shape(type='rect')" if body else ""
    assert _signal(PLOTLY.format(body=body + shape), "plotly") == NO_SIGNAL


def test_plotly_colors_are_no_trace():
    body = 'import plotly.express as px\nfig.add_shape(line_color=px.colors.qualitative.Set2[0], type="line")'
    assert _signal(PLOTLY.format(body=body), "plotly") == NO_DATA


# --- data that goes in by a way of its own -------------------------------------

PYGAL_DRAWN = "import pygal\nc = pygal.Bar()\n{data}\nc.svg.node(g, 'rect')\n"


@pytest.mark.parametrize(
    "data",
    [
        "add = c.add\nadd('a', [1, 2])",
        "c(1, 3, 3, 7)",  # pygal's call syntax
        "c = pygal.Bar()(1, 3, 3, 7)(1, 6, 6, 4)",
        "for row in rows:\n    c.add(*row)",
        "c.add(**row)",
        "getattr(c, 'add')('a', [1])",
        "c.raw_series = [([1, 2], {'title': 'a'})]",
        "setattr(c, 'raw_series', rows)",
    ],
)
def test_every_other_way_to_give_pygal_a_series_is_a_doubt(data):
    assert _signal(PYGAL_DRAWN.format(data=data)) == NO_SIGNAL
    assert _signal(PYGAL_DRAWN.format(data="c.add('', [0])")) == NO_DATA


@pytest.mark.parametrize(
    "body",
    [
        "fig.append_trace(dict(type='scatter', y=[1]), 1, 1)",
        "fig = go.Figure(**spec)",
        "import plotly.io as pio\nfig = pio.from_json(text)",
        "import plotly.io as pio\nfig = pio.read_json('fig.json')",
        "fig['data'] = traces",
    ],
)
def test_every_other_way_to_give_plotly_a_trace_is_a_doubt(body):
    assert _signal(PLOTLY.format(body=body + "\nfig.add_shape(type='rect')"), "plotly") == NO_SIGNAL


@pytest.mark.parametrize(
    ("library", "source"),
    [
        # The empty array is read into another name and filled there.
        ("chartjs", "const cfg = { data: { datasets: [] } };\nconst ds = cfg.data.datasets;\nds.push({ data: rows });"),
        ("chartjs", "const cfg = { data: { datasets: [] } };\nconst [first] = cfg.data.datasets;\nfill(first);"),
        ("highcharts", "const o = { series: [] };\nconst s = o.series;\ns.push({ data: rows });"),
        ("highcharts", "const o = { series: [] };\nHighcharts.merge(true, o, extra);"),
        # ECharts draws the regions of a map without any series.
        (
            "echarts",
            "echarts.init(c).setOption({ geo: { map: 'world', regions: rows }, graphic: [{ type: 'text' }] });",
        ),
        # A spread into a component of MUI X can hold a series, behind an arrow function as well.
        (
            "muix",
            'import { ChartContainer } from "@mui/x-charts";\n<ChartContainer onClick={() => 1} {...more}><rect /></ChartContainer>',
        ),
        (
            "muix",
            'import { ChartContainer } from "@mui/x-charts";\n<ChartContainer sx={{ a: 1 }} { ...more }><rect /></ChartContainer>',
        ),
    ],
)
def test_every_other_way_to_give_a_javascript_chart_its_data_is_a_doubt(library, source):
    drawn = {
        "chartjs": "new Chart(c, cfg);\nx.fillRect(1, 2, 3, 4);\n",
        "highcharts": 'const ch = Highcharts.chart("c", o);\nch.renderer.rect(1, 2, 3, 4).add();\n',
    }
    assert _script(f"{source}\n{drawn.get(library, '')}", library) == NO_SIGNAL


def test_a_spread_into_an_element_of_the_files_own_is_no_doubt():
    own = 'import { ChartContainer } from "@mui/x-charts";\n<ChartContainer series={[]} sx={{ ...base }}><rect {...box} /></ChartContainer>'
    assert _script(own, "muix") == NO_DATA


# --- the signal in all fifteen libraries ---------------------------------------

LOADED = {
    "chartjs": ("javascript", "new Chart(c, { data: { datasets: [{ data: [1] }] } });"),
    "d3": ("javascript", 'd3.select("#c").append("svg");'),
    "echarts": ("javascript", "echarts.init(c).setOption({ series: [{ data: [1] }] });"),
    "highcharts": ("javascript", 'Highcharts.chart("c", { series: [{ data: [1] }] });'),
    "muix": ("javascript", 'import { BarChart } from "@mui/x-charts/BarChart";\n<BarChart series={[{ data: [1] }]} />'),
    "ggplot2": ("r", "library(ggplot2)\nggplot(df, aes(x, y)) + geom_point()"),
    "makie": ("julia", "using CairoMakie\nfig = Figure()\nscatter!(ax, x, y)"),
}


def test_every_library_of_the_catalogue_is_covered():
    assert {*LIBRARIES, *LOADED} == set(SUPPORTED_LIBRARIES)
    assert {lib for lib, (language, _) in LOADED.items() if language == "javascript"} == {
        *draw_route.SCRIPT_NAMES,
        "muix",
    }


@pytest.mark.parametrize("library", LOADED)
def test_a_file_in_another_language_that_uses_its_library_is_no_signal(library):
    language, source = LOADED[library]
    assert _signal(source, library, language) == NO_SIGNAL


@pytest.mark.parametrize("library", LOADED)
def test_a_file_in_another_language_that_never_loads_its_library_does_not_use_it(library):
    language = LOADED[library][0]
    comment = "//" if language == "javascript" else "#"
    name = {"chartjs": "Chart", "highcharts": "Highcharts", "makie": "CairoMakie"}.get(library, library)
    source = f"{comment} Library: {name}\n{comment} drawn with {name}\nx = 1\n"
    assert _signal(source, library, language) == UNUSED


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
    other = build_record('d3.select("#c");', None, language="javascript", library="d3")
    assert other["new"] == {"status": UNJUDGED, "signal": NO_SIGNAL}
    assert "New implementation: not judged" in note(other)


def test_the_note_shows_the_facts_the_scan_can_read_for_the_library():
    """A matplotlib file adds no series the scan knows, and "none" would read as if it handed over nothing."""
    plain = note(
        build_record("import matplotlib.pyplot as plt\nplt.plot(x)\n", None, language="python", library="matplotlib")
    )
    assert "series that hold data" not in plain and "classes derived" in plain
    script = note(build_record(CHARTJS.format(datasets="datasets: []"), None, language="javascript", library="chartjs"))
    assert (
        "- series that hold data: none" in script and "- placeholder series (empty, zero or None): 1 (line 6)" in script
    )
    assert "canvas call: 1 (line 3)" in script and "classes derived" not in script
    assert "- signal THE FILE DRAWS THE DATA: yes, no series holds data" in script


def test_the_text_a_file_writes_is_no_mark_in_the_counts():
    """The counts say which of two files draws less around its library; a value label is no drawing."""
    labels = CHARTJS.format(datasets="datasets: [{ data: points }]").replace(
        "fillRect(0, 0, 4, 4)", 'fillText("5", 1, 2)'
    )
    assert facts(labels, "chartjs", "javascript").marks == ()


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
