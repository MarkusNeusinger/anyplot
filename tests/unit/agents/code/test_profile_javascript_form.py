"""Tests for agents/anyplot/code/profiles/javascript/form.py: JavaScript and TSX adaptable-code form checker and CLI."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

import pytest

from agents.anyplot.code.profiles.javascript.form import CONSTANTS_MARKER as JS_CONSTANTS_MARKER
from agents.anyplot.code.profiles.javascript.form import DATA_MARKER as JS_DATA_MARKER
from agents.anyplot.code.profiles.javascript.form import (
    JAVASCRIPT_CHECKER_VERSION,
    JS_TARGETS,
    LIBRARIES,
    JsRecord,
    check,
    check_source,
    format_report,
    library_of,
    main,
    run_report,
)
from agents.anyplot.code.profiles.javascript.form import PLOT_MARKER as JS_PLOT_MARKER
from agents.anyplot.code.profiles.javascript.regions import find_regions
from core.adaptability import CHECKER_VERSION, RULE_CLASSES, Record
from core.adaptability import CONSTANTS_MARKER as PY_CONSTANTS_MARKER
from core.adaptability import DATA_MARKER as PY_DATA_MARKER
from core.adaptability import PLOT_MARKER as PY_PLOT_MARKER
from core.defects import DEFECT_RE
from core.palette import IMPRINT
from core.spec_roles import MAP_SPECS, Shape, parse_roles


BAR_GROUPED_ROLES = parse_roles(
    [
        "`category` (categorical) - Labels for each group of bars on the x-axis",
        "`group` (categorical) - The different series being compared",
        "`value` (numeric) - Heights of the bars representing the measured quantity",
    ]
)
BAR_BASIC_ROLES = parse_roles(["`category` (categorical) - Category labels", "`value` (numeric) - Values"])
TIMESERIES_ROLES = parse_roles(
    ["`date` (datetime) - Observation date or timestamp", "`value` (numeric) - Measured value"]
)
SCATTER_LABEL_ROLES = parse_roles(
    [
        "`x` (numeric) - Horizontal coordinate",
        "`y` (numeric) - Vertical coordinate",
        "`label` (string, optional) - Optional point label",
    ]
)

HEADER_JS = textwrap.dedent("""\
    // anyplot.ai
    // bar-grouped: Grouped Bar Chart
    // Library: chartjs 4.6.1 | JavaScript 22.23.4
    // Quality: 90/100 | Updated: 2026-12-01
    //# anyplot-orientation: landscape
""")

MUIX_HEAD = textwrap.dedent("""\
    // anyplot.ai
    // bar-grouped: Grouped Bar Chart
    // Library: MUI X Charts | React | Node
    // Quality: 90/100 | Updated: 2026-12-01
    //# anyplot-orientation: landscape
    import { BarChart } from "@mui/x-charts/BarChart";

    const t = window.ANYPLOT_TOKENS;

    // Columns: set these to your data's column names
    const QUARTER = "Quarter";  // role: category
    const PRODUCT_LINE = "Product line";  // role: group
    const SALES = "Sales (thousand USD)";  // role: value
""")

MUIX_BLOCK = textwrap.dedent("""
    // Data: replace this block with your own records, one object per row
    const data = [
      { [QUARTER]: "Q1", [PRODUCT_LINE]: "Electronics", [SALES]: 245 },
      { [QUARTER]: "Q2", [PRODUCT_LINE]: "Electronics", [SALES]: 312 },
      { [QUARTER]: "Q1", [PRODUCT_LINE]: "Clothing", [SALES]: 178 },
      { [QUARTER]: "Q2", [PRODUCT_LINE]: "Clothing", [SALES]: 195 },
    ];

    // Plot: reads only data and the constants above
""")

MUIX_PLOT = textwrap.dedent("""\
    const quarters = [...new Set(data.map((d) => d[QUARTER]))];
    const lines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];

    export default function Chart() {
      return (
        <BarChart
          width={window.ANYPLOT_SIZE.width}
          height={window.ANYPLOT_SIZE.height - 40}
          colors={t.palette}
          skipAnimation
          xAxis={[{ scaleType: "band", data: quarters, label: QUARTER, height: 72 }]}
          yAxis={[{ label: SALES, width: 84 }]}
          series={lines.map((line) => ({
            label: line,
            data: quarters.map((q) => data.find((d) => d[QUARTER] === q && d[PRODUCT_LINE] === line)?.[SALES] ?? null),
          }))}
        />
      );
    }
""")

JS_COLUMNS_AND_BLOCK = textwrap.dedent("""\
    // Columns: set these to your data's column names
    const QUARTER = "Quarter";  // role: category
    const PRODUCT_LINE = "Product line";  // role: group
    const SALES = "Sales (thousand USD)";  // role: value

    // Data: replace this block with your own records, one object per row
    const data = [
      { [QUARTER]: "Q1", [PRODUCT_LINE]: "Electronics", [SALES]: 245 },
      { [QUARTER]: "Q2", [PRODUCT_LINE]: "Electronics", [SALES]: 312 },
      { [QUARTER]: "Q1", [PRODUCT_LINE]: "Clothing", [SALES]: 178 },
      { [QUARTER]: "Q2", [PRODUCT_LINE]: "Clothing", [SALES]: 195 },
    ];

    // Plot: reads only data and the constants above
""")


def muix_source(extra: str = "", *, head: str = MUIX_HEAD, block: str = MUIX_BLOCK, plot: str = MUIX_PLOT) -> str:
    return head + block + textwrap.dedent(extra) + plot


def check_js(
    code: str,
    *,
    library: str = "muix",
    spec_id: str = "bar-grouped",
    roles=BAR_GROUPED_ROLES,
    shape: Shape | None = "table",
) -> Record:
    return check_source(code, spec_id, library=library, roles=roles, shape=shape)


def by_class(record: Record, cls: str) -> list:
    return [finding for finding in record.findings if finding.cls == cls]


class TestMarkerEquivalence:
    @pytest.mark.parametrize("tail", ["", ": hint", " - hint", " — hint", " – hint", "s", "Frame", " block"])
    def test_javascript_strict_markers_match_exactly_when_python_markers_match(self, tail: str) -> None:
        """Mutation target for markers: dropping the dash form from `_MARKER_TAIL` must turn this red."""
        assert bool(JS_DATA_MARKER.match(f"// Data{tail}")) is bool(PY_DATA_MARKER.match(f"# Data{tail}"))
        assert bool(JS_PLOT_MARKER.match(f"// Plot{tail}")) is bool(PY_PLOT_MARKER.match(f"# Plot{tail}"))
        assert bool(JS_CONSTANTS_MARKER.match(f"// Constants{tail}")) is bool(
            PY_CONSTANTS_MARKER.match(f"# Constants{tail}")
        )


class TestLibrarySkeletons:
    def test_chartjs_data_block_skeleton_verbatim_passes(self) -> None:
        # Verbatim from prompts/library/chartjs.md ("Data block") with its head and canvas creation.
        code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;

            // Columns: set these to your data's column names
            const QUARTER = "Quarter";  // role: category
            const PRODUCT_LINE = "Product line";  // role: group
            const SALES = "Sales (thousand USD)";  // role: value

            // Data: replace this block with your own records, one object per row
            const data = [
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Electronics", [SALES]: 245 },
              { [QUARTER]: "Q2", [PRODUCT_LINE]: "Electronics", [SALES]: 312 },
              { [QUARTER]: "Q3", [PRODUCT_LINE]: "Electronics", [SALES]: 287 },
              { [QUARTER]: "Q4", [PRODUCT_LINE]: "Electronics", [SALES]: 425 },
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Clothing", [SALES]: 178 },
              { [QUARTER]: "Q2", [PRODUCT_LINE]: "Clothing", [SALES]: 195 },
              { [QUARTER]: "Q3", [PRODUCT_LINE]: "Clothing", [SALES]: 285 },
              { [QUARTER]: "Q4", [PRODUCT_LINE]: "Clothing", [SALES]: 310 },
            ];

            // Plot: reads only data and the constants above
            const quarters = [...new Set(data.map((d) => d[QUARTER]))];
            const lines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
            const datasets = lines.map((line, i) => ({
              label: line,
              data: quarters.map((q) => data.find((d) => d[QUARTER] === q && d[PRODUCT_LINE] === line)?.[SALES] ?? null),
              backgroundColor: t.palette[i],
            }));
            const canvas = document.createElement("canvas");
            document.getElementById("container").appendChild(canvas);
            new Chart(canvas, {
              type: "bar",
              data: { labels: quarters, datasets },
              options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                scales: {
                  x: { title: { display: true, text: QUARTER } },
                  y: { title: { display: true, text: SALES } },
                },
              },
            });
        """)
        record = check_js(code, library="chartjs")
        assert record.status == "pass"
        assert record.findings == []
        assert isinstance(record, JsRecord) and record.library == "chartjs"

    def test_d3_data_block_skeleton_verbatim_passes(self) -> None:
        # Verbatim from prompts/library/d3.md ("Data block") with its head and svg mount.
        code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;
            const { width, height } = window.ANYPLOT_SIZE;

            // Columns: set these to your data's column names
            const QUARTER = "Quarter";  // role: category
            const PRODUCT_LINE = "Product line";  // role: group
            const SALES = "Sales (thousand USD)";  // role: value

            // Data: replace this block with your own records, one object per row
            const data = [
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Electronics", [SALES]: 245 },
              { [QUARTER]: "Q2", [PRODUCT_LINE]: "Electronics", [SALES]: 312 },
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Clothing", [SALES]: 178 },
              { [QUARTER]: "Q2", [PRODUCT_LINE]: "Clothing", [SALES]: 195 },
            ];

            // Plot: reads only data and the constants above
            const iw = width - 120;
            const ih = height - 100;
            const g = d3.select("#container").append("svg").attr("width", width).attr("height", height).append("g");
            const x = d3.scaleBand().domain(new Set(data.map((d) => d[QUARTER]))).range([0, iw]).padding(0.2);
            const xGroup = d3.scaleBand().domain(new Set(data.map((d) => d[PRODUCT_LINE]))).range([0, x.bandwidth()]).padding(0.05);
            const y = d3.scaleLinear().domain([0, d3.max(data, (d) => d[SALES])]).nice().range([ih, 0]);
            const color = d3.scaleOrdinal().domain(xGroup.domain()).range(t.palette);
            g.selectAll("rect").data(data.filter((d) => d[SALES] != null)).join("rect")
              .attr("x", (d) => x(d[QUARTER]) + xGroup(d[PRODUCT_LINE]))
              .attr("y", (d) => y(d[SALES]))
              .attr("width", xGroup.bandwidth()).attr("height", (d) => ih - y(d[SALES]))
              .attr("fill", (d) => color(d[PRODUCT_LINE]));
        """)
        record = check_js(code, library="d3")
        assert record.status == "pass"
        assert record.findings == []
        assert isinstance(record, JsRecord) and record.library == "d3"

    def test_echarts_data_block_skeleton_verbatim_passes(self) -> None:
        # Verbatim from prompts/library/echarts.md ("Data block") with its head.
        code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;

            // Columns: set these to your data's column names
            const QUARTER = "Quarter";  // role: category
            const PRODUCT_LINE = "Product line";  // role: group
            const SALES = "Sales (thousand USD)";  // role: value

            // Data: replace this block with your own records, one object per row
            const data = [
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Electronics", [SALES]: 245 },
              { [QUARTER]: "Q2", [PRODUCT_LINE]: "Electronics", [SALES]: 312 },
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Clothing", [SALES]: 178 },
              { [QUARTER]: "Q2", [PRODUCT_LINE]: "Clothing", [SALES]: 195 },
            ];

            // Plot: reads only data and the constants above
            const quarters = [...new Set(data.map((d) => d[QUARTER]))];
            const lines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
            const chart = echarts.init(document.getElementById("container"));
            chart.setOption({
              color: t.palette,
              xAxis: { type: "category", data: quarters, name: QUARTER },
              yAxis: { type: "value", name: SALES },
              legend: { data: lines },
              series: lines.map((line) => ({
                type: "bar",
                name: line,
                data: quarters.map((q) => data.find((d) => d[QUARTER] === q && d[PRODUCT_LINE] === line)?.[SALES] ?? null),
              })),
            });
        """)
        record = check_js(code, library="echarts")
        assert record.status == "pass"
        assert record.findings == []
        assert isinstance(record, JsRecord) and record.library == "echarts"

    def test_highcharts_data_block_skeleton_verbatim_passes(self) -> None:
        # Verbatim from prompts/library/highcharts.md ("Data block") with its head.
        code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;

            // Columns: set these to your data's column names
            const QUARTER = "Quarter";  // role: category
            const PRODUCT_LINE = "Product line";  // role: group
            const SALES = "Sales (thousand USD)";  // role: value

            // Data: replace this block with your own records, one object per row
            const data = [
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Electronics", [SALES]: 245 },
              { [QUARTER]: "Q2", [PRODUCT_LINE]: "Electronics", [SALES]: 312 },
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Clothing", [SALES]: 178 },
              { [QUARTER]: "Q2", [PRODUCT_LINE]: "Clothing", [SALES]: 195 },
            ];

            // Plot: reads only data and the constants above
            const quarters = [...new Set(data.map((d) => d[QUARTER]))];
            const lines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
            Highcharts.chart("container", {
              colors: t.palette,
              xAxis: { categories: quarters, title: { text: QUARTER } },
              yAxis: { title: { text: SALES } },
              series: lines.map((line) => ({
                type: "column",
                name: line,
                data: quarters.map((q) => data.find((d) => d[QUARTER] === q && d[PRODUCT_LINE] === line)?.[SALES] ?? null),
              })),
            });
        """)
        record = check_js(code, library="highcharts")
        assert record.status == "pass"
        assert record.findings == []
        assert isinstance(record, JsRecord) and record.library == "highcharts"

    def test_muix_data_block_and_script_skeletons_verbatim_pass(self) -> None:
        record = check_js(muix_source())
        assert record.status == "pass"
        assert record.findings == []
        assert record.constants == {"category": "QUARTER", "group": "PRODUCT_LINE", "value": "SALES"}
        assert record.color_role == "group"
        assert isinstance(record, JsRecord) and record.library == "muix"

        # Verbatim Script Skeleton from prompts/library/muix.md
        single_code = textwrap.dedent("""\
            // anyplot.ai
            // bar-basic: Basic Bar Chart
            // Library: MUI X Charts | React | Node
            // License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
            // Quality: pending | Created: 2026-06-09
            //# anyplot-orientation: landscape
            import { BarChart } from "@mui/x-charts/BarChart";

            const t = window.ANYPLOT_TOKENS;

            // Columns: set these to your data's column names
            const DAY = "Day";  // role: category
            const VISITS = "Visits";  // role: value

            // Data: replace this block with your own records, one object per row
            const data = [
              { [DAY]: "Mon", [VISITS]: 12 },
              { [DAY]: "Tue", [VISITS]: 19 },
              { [DAY]: "Wed", [VISITS]: 7 },
              { [DAY]: "Thu", [VISITS]: 15 },
              { [DAY]: "Fri", [VISITS]: 11 },
            ];

            // Plot: the default-exported component reads only data and the constants above
            export default function Chart() {
              return (
                <BarChart
                  width={window.ANYPLOT_SIZE.width}
                  height={window.ANYPLOT_SIZE.height - 40}
                  colors={t.palette}
                  skipAnimation
                  xAxis={[{ scaleType: "band", data: data.map((d) => d[DAY]) }]}
                  series={[{ data: data.map((d) => d[VISITS]), label: VISITS }]}
                />
              );
            }
        """)
        single_rec = check_js(single_code, spec_id="bar-basic", roles=BAR_BASIC_ROLES)
        assert single_rec.status == "pass"
        assert single_rec.findings == []

    def test_records_carry_javascript_checker_version_and_library(self) -> None:
        excluded = check_source("// map\n", sorted(MAP_SPECS)[0], library="d3", roles=[])
        records = [check_js(muix_source()), check_js("const x = (\n"), excluded]
        assert [rec.status for rec in records] == ["pass", "fail", "excluded"]
        assert {rec.to_dict()["version"] for rec in records} == {JAVASCRIPT_CHECKER_VERSION}
        assert JAVASCRIPT_CHECKER_VERSION != CHECKER_VERSION
        assert excluded.to_dict()["library"] == "d3"

    def test_deeply_nested_expression_does_not_overflow_stack(self) -> None:
        nested_parens = "const val = " + "(" * 800 + "1" + ")" * 800 + ";\n"
        nested_sum = "const sum = " + " + ".join(["1"] * 1000) + ";\n"
        nested_blocks = "{ " * 600 + "const inner = 1;" + " }" * 600 + "\n"
        nested_arrays = "const arr = " + "[" * 400 + "1" + "]" * 400 + ";\n"
        nested_ternary = "const tern = " + "true ? ".join([""] * 300) + "1" + " : 0" * 299 + ";\n"
        record = check_js(
            muix_source(extra=nested_parens + nested_sum + nested_blocks + nested_arrays + nested_ternary)
        )
        assert record.status == "pass", record.findings


class TestPerLibraryIdioms:
    def test_chartjs_setup_passes_above_block_and_plot_or_missing_palette_fails(self) -> None:
        head = (
            HEADER_JS
            + "const t = window.ANYPLOT_TOKENS;\n"
            + "Chart.register({ id: 'custom' });\n"
            + "Chart.defaults.font.size = 14;\n"
        )
        plot = textwrap.dedent("""\
            const lines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
            const canvas = document.createElement("canvas");
            new Chart(canvas, {
              type: "bar",
              data: {
                datasets: lines.map((line, i) => ({ label: line, data: [], backgroundColor: t.palette[i] })),
              },
            });
        """)
        assert check_js(head + JS_COLUMNS_AND_BLOCK + plot, library="chartjs").status == "pass"

        no_pal_plot = plot.replace("t.palette[i]", '"#123456"')
        fail_pal = check_js(head + JS_COLUMNS_AND_BLOCK + no_pal_plot, library="chartjs")
        assert by_class(fail_pal, "palette")

        bad_block = JS_COLUMNS_AND_BLOCK.replace("const data = [", "Chart.register({ id: 'bad' });\nconst data = [", 1)
        fail_setup = check_js(head + bad_block + plot, library="chartjs")
        assert any("inside the Data block" in f.observed for f in by_class(fail_setup, "layout"))

    def test_d3_color_helpers_pass_above_block_and_selection_methods_fail_in_block(self) -> None:
        head = (
            HEADER_JS
            + "const t = window.ANYPLOT_TOKENS;\n"
            + "const ramp = d3.interpolateRgbBasis([t.palette[0], t.palette[2]]);\n"
        )
        plot = textwrap.dedent("""\
            const color = d3.scaleOrdinal().range(t.palette);
            d3.select("#container").append("svg").attr("fill", ramp(0.5)).attr("stroke", color("A"));
        """)
        assert check_js(head + JS_COLUMNS_AND_BLOCK + plot, library="d3").status == "pass"

        bad_block = JS_COLUMNS_AND_BLOCK.replace("const data = [", 'svg.append("g");\nconst data = [', 1)
        fail_rec = check_js(head + bad_block + plot, library="d3")
        assert any(".append" in f.observed for f in by_class(fail_rec, "layout"))

    @pytest.mark.parametrize(
        "d3_expr",
        [
            "const grouped = d3.rollup(data, (v) => d3.sum(v, (r) => r.Quarter.length), (d) => d[PRODUCT_LINE]);",
            "const byQ = d3.rollup(data, (v) => v.length, (d) => d.Quarter);",
            "const med = d3.quantile(data, 0.5, (d) => d.Quarter.length);",
            "const cs = d3.cumsum(data, (d) => d.Quarter.length);",
            "const lineGen = d3.line().x((d) => d.Quarter.length).y((d) => d[SALES]);",
            "const arcs = d3.pie().value(({ Quarter }) => Quarter.length)(data);",
            'd3.select("#container").append("svg").datum(data[0]).text((d) => d.Quarter);',
        ],
    )
    def test_d3_rollup_quantile_cumsum_datum_and_shape_generators_propagate_records(self, d3_expr: str) -> None:
        head = HEADER_JS + "const t = window.ANYPLOT_TOKENS;\n"
        plot = f'const color = d3.scaleOrdinal().range(t.palette);\n{d3_expr}\nd3.select("#container").attr("fill", color("A"));\n'
        rec = check_js(head + JS_COLUMNS_AND_BLOCK + plot, library="d3")
        assert rec.status == "fail"
        assert by_class(rec, "column-literal")

        # Non-record tuple array passed to `d3.line()` does not falsely mark tuple elements as records of `data`.
        fit_plot = textwrap.dedent("""\
            const color = d3.scaleOrdinal().range(t.palette);
            const fit = [{ Quarter: 0, y: 1 }, { Quarter: 1, y: 2 }];
            const path = d3.line().x((p) => p.Quarter).y((p) => p.y)(fit);
            d3.select("#container").append("svg").attr("d", path).attr("stroke", color(data[0][PRODUCT_LINE]));
        """)
        assert check_js(head + JS_COLUMNS_AND_BLOCK + fit_plot, library="d3").status == "pass"

    def test_echarts_register_theme_passes_in_head_and_set_option_fails_in_block(self) -> None:
        head = HEADER_JS + 'const t = window.ANYPLOT_TOKENS;\necharts.registerTheme("imprint", {});\n'
        plot = textwrap.dedent("""\
            const chart = echarts.init(document.getElementById("container"), "imprint");
            chart.setOption({ color: t.palette, series: [{ type: "bar", encode: { x: QUARTER, y: SALES } }] });
        """)
        assert check_js(head + JS_COLUMNS_AND_BLOCK + plot, library="echarts").status == "pass"

        bad_block = JS_COLUMNS_AND_BLOCK.replace("const data = [", "chart.setOption({});\nconst data = [", 1)
        fail_rec = check_js(head + bad_block + plot, library="echarts")
        assert any(".setOption" in f.observed for f in by_class(fail_rec, "layout"))

    def test_highcharts_setup_passes_in_head_and_keys_column_literal_fails(self) -> None:
        head = HEADER_JS + "const t = window.ANYPLOT_TOKENS;\nHighcharts.setOptions({ lang: { thousandsSep: ',' } });\n"
        plot = 'Highcharts.chart("container", { colors: t.palette, series: [{ data: [] }] });\n'
        assert check_js(head + JS_COLUMNS_AND_BLOCK + plot, library="highcharts").status == "pass"

        bad_keys = 'Highcharts.chart("container", { colors: t.palette, series: [{ keys: ["Quarter"], data: [] }] });\n'
        fail_rec = check_js(head + JS_COLUMNS_AND_BLOCK + bad_keys, library="highcharts")
        assert by_class(fail_rec, "column-literal")

    def test_muix_lighten_in_head_passes_and_hook_or_create_root_in_block_fails(self) -> None:
        head = MUIX_HEAD.replace(
            "const t = window.ANYPLOT_TOKENS;",
            'import { lighten } from "@mui/material/styles";\nconst t = window.ANYPLOT_TOKENS;\nconst TINT = lighten(t.palette[0], 0.2);',
        )
        assert check_js(muix_source(head=head, extra="const c = TINT;\n")).status == "pass"

        hook_block = MUIX_BLOCK.replace("const data = [", "const s = useXScale();\nconst data = [", 1)
        hook_head = 'import { useXScale } from "@mui/x-charts/hooks";\n' + MUIX_HEAD
        fail_rec = check_js(muix_source(head=hook_head, block=hook_block))
        assert any("useXScale" in f.observed for f in by_class(fail_rec, "layout"))


class TestMustPassIdioms:
    def test_d3_range_random_and_seeded_generator_inside_block_pass(self) -> None:
        """Mutation target for layout: treating every `d3.` call as a plot call must turn this red."""
        code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;
            const QUARTER = "Quarter";  // role: category
            const PRODUCT_LINE = "Product line";  // role: group
            const SALES = "Sales (thousand USD)";  // role: value

            // Data
            function mulberry32(seed) {
              let a = seed >>> 0;
              return () => {
                a = (a + 0x6d2b79f5) >>> 0;
                return a / 4294967296;
              };
            }
            const rng = mulberry32(42);
            const normal = d3.randomNormal.source(d3.randomLcg(42))(0, 1);
            const data = d3.range(12).map((i) => ({
              [QUARTER]: `Q${(i % 4) + 1}`,
              [PRODUCT_LINE]: i < 6 ? "Electronics" : "Clothing",
              [SALES]: Math.round(200 + rng() * 50 + normal() * 10),
            }));

            // Plot
            const color = d3.scaleOrdinal().range(t.palette);
            d3.select("#container").append("svg").attr("fill", color(data[0][PRODUCT_LINE]));
        """)
        record = check_js(code, library="d3")
        assert record.status == "pass", record.findings
        assert record.findings == []

    def test_highcharts_set_options_and_color_helper_above_data_pass(self) -> None:
        head = HEADER_JS + textwrap.dedent("""\
                const t = window.ANYPLOT_TOKENS;
                Highcharts.setOptions({ chart: { animation: false } });
                const tint = Highcharts.color(t.palette[2]).brighten(0.3).get();
            """)
        plot = 'Highcharts.chart("container", { colors: t.palette, chart: { plotBackgroundColor: tint } });\n'
        record = check_js(head + JS_COLUMNS_AND_BLOCK + plot, library="highcharts")
        assert record.status == "pass", record.findings
        assert by_class(record, "layout") == []

    def test_second_plot_comment_further_down_passes(self) -> None:
        record = check_js(muix_source(extra="// Plot: callouts and reference lines\n"))
        assert record.status == "pass"
        assert by_class(record, "layout") == []

    def test_typescript_annotations_and_as_const_in_muix_block_pass(self) -> None:
        head = textwrap.dedent("""\
            import { BarChart } from "@mui/x-charts/BarChart";
            const t = window.ANYPLOT_TOKENS;
            const Q = "Quarter";  // role: category
            const V = "Visits";  // role: value
        """)
        block = textwrap.dedent("""
            // Data
            const QUARTERS = ["Q1", "Q2", "Q3"] as const;
            const data: Array<{ [Q]: string; [V]: number }> = QUARTERS.map((q, i) => ({
              [Q]: q,
              [V]: (i + 1) * 10,
            }));

            // Plot
        """)
        plot = textwrap.dedent("""\
            export default function Chart() {
              return (
                <BarChart
                  width={window.ANYPLOT_SIZE.width}
                  height={window.ANYPLOT_SIZE.height}
                  colors={t.palette}
                  skipAnimation
                  xAxis={[{ scaleType: "band", data: data.map((d) => d[Q]) }]}
                  series={[{ data: data.map((d) => d[V]), label: V }]}
                />
              );
            }
        """)
        record = check_js(head + block + plot, spec_id="bar-basic", roles=BAR_BASIC_ROLES)
        assert record.status == "pass", record.findings
        assert record.findings == []

    def test_column_named_width_allows_object_option_jsx_attribute_and_member_property(self) -> None:
        roles = parse_roles(["`x` (categorical) - category", "`width` (numeric) - bar width"])
        code = textwrap.dedent("""\
            import { BarChart } from "@mui/x-charts/BarChart";
            const t = window.ANYPLOT_TOKENS;
            const CAT = "x";  // role: x
            const BAR_W = "width";  // role: width

            // Data
            const data = [
              { [CAT]: "A", [BAR_W]: 10 },
              { [CAT]: "B", [BAR_W]: 20 },
            ];

            // Plot
            const opts = { width: 0.6 };
            const chart = { width: window.ANYPLOT_SIZE.width };
            const w = chart.width * opts.width;
            export default function Chart() {
              return (
                <BarChart
                  width={600}
                  height={w}
                  colors={t.palette}
                  skipAnimation
                  xAxis={[{ scaleType: "band", data: data.map((d) => d[CAT]) }]}
                  series={[{ data: data.map((d) => d[BAR_W]), label: BAR_W }]}
                />
              );
            }
        """)
        record = check_js(code, spec_id="bar-width", roles=roles)
        assert record.status == "pass", record.findings
        assert record.findings == []

    def test_loop_arrow_and_callback_variables_matching_block_local_scope_pass(self) -> None:
        """Mutation target for interface: counting names bound in a loop body of the block as top-level must turn red."""
        block = textwrap.dedent("""
            // Data
            const rows: Array<Record<string, string | number>> = [];
            for (let item = 0; item < 2; item++) {
              const Set = item + 1;
              const step = Set * 100;
              rows.push({ [QUARTER]: `Q${Set}`, [PRODUCT_LINE]: "Electronics", [SALES]: step });
            }
            const extra = [1, 2].map((u) => {
              const inner = u * 80;
              return { [QUARTER]: `Q${u}`, [PRODUCT_LINE]: "Clothing", [SALES]: inner };
            });
            const data = [...rows, ...extra];

            // Plot
        """)
        extra = textwrap.dedent("""\
            let acc = 0;
            for (const item of data) {
              acc += Number(item[SALES]);
            }
            const doubled = data.map((u) => Number(u[SALES]) * 2);
            doubled.forEach((step) => {
              acc += step;
            });
        """)
        record = check_js(muix_source(block=block, extra=extra))
        assert record.status == "pass", record.findings
        assert by_class(record, "interface") == []

    def test_palette_single_positions_computed_index_and_dynamic_slice_pass(self) -> None:
        extra = textwrap.dedent("""\
            const groups = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
            const brand = t.palette[0];
            const alertRed = t.palette[4];
            const byGroup = groups.map((line, i) => [line, t.palette[i]]);
            const sliced = t.palette.slice(0, groups.length);
            const droppedFirst = t.palette.slice(1);
        """)
        record = check_js(muix_source(extra=extra))
        assert record.status == "pass", record.findings
        assert by_class(record, "palette") == []

    def test_iso_dates_utc_timestamps_converted_dates_year_numbers_and_null_pass(self) -> None:
        """Mutation target for layout, dates: flagging every `new Date(` in the block must turn this red."""
        roles = parse_roles(
            [
                "`day` (datetime) - calendar date",
                "`ts` (datetime) - UTC timestamp",
                "`year` (datetime) - integer year",
                "`val` (numeric) - measurement",
            ]
        )
        code = textwrap.dedent("""\
            import { LineChart } from "@mui/x-charts/LineChart";
            const t = window.ANYPLOT_TOKENS;
            const DAY = "Day";  // role: day
            const TS = "Timestamp";  // role: ts
            const YEAR = "Year";  // role: year
            const V = "Value";  // role: val

            // Data
            const data = [0, 1, 2].map((i) => ({
              [DAY]: i === 0 ? "2024-01-31" : new Date(Date.UTC(2025, 0, 2 + i)).toISOString().slice(0, 10),
              [TS]: "2024-01-31T07:00:00.000Z",
              [YEAR]: 1970,
              [V]: i === 1 ? null : i * 10,
            }));

            // Plot
            export default function Chart() {
              return (
                <LineChart
                  width={window.ANYPLOT_SIZE.width}
                  height={window.ANYPLOT_SIZE.height}
                  colors={t.palette}
                  skipAnimation
                  xAxis={[{ scaleType: "point", data: data.map((d) => d[DAY]) }]}
                  series={[{ data: data.map((d) => d[V]), label: V }]}
                />
              );
            }
        """)
        record = check_js(code, spec_id="timeseries-demo", roles=roles)
        assert record.status == "pass", record.findings
        assert record.findings == []

    def test_template_literal_with_computed_expression_passes(self) -> None:
        extra = textwrap.dedent("""\
            const peak = Math.max(...data.map((d) => d[SALES]));
            const note = `Peak: ${peak.toFixed(1)}`;
        """)
        record = check_js(muix_source(extra=extra))
        assert record.status == "pass", record.findings
        assert record.findings == []

    def test_data_sort_as_last_block_statement_passes(self) -> None:
        code = textwrap.dedent("""\
            import { LineChart } from "@mui/x-charts/LineChart";
            const t = window.ANYPLOT_TOKENS;
            const DAY = "Day";  // role: date
            const VAL = "Value";  // role: value

            // Data
            const data = [
              { [DAY]: "2024-02-01", [VAL]: 20 },
              { [DAY]: "2024-01-15", [VAL]: 10 },
            ];
            data.sort((a, b) => Date.parse(a[DAY]) - Date.parse(b[DAY]));

            // Plot
            export default function Chart() {
              return (
                <LineChart
                  width={window.ANYPLOT_SIZE.width}
                  height={window.ANYPLOT_SIZE.height}
                  colors={t.palette}
                  skipAnimation
                  xAxis={[{ scaleType: "point", data: data.map((d) => d[DAY]) }]}
                  series={[{ data: data.map((d) => d[VAL]), label: VAL }]}
                />
              );
            }
        """)
        record = check_js(code, spec_id="line-basic", roles=TIMESERIES_ROLES)
        assert record.status == "pass", record.findings
        assert by_class(record, "layout") == []


class TestMustFailIdioms:
    @pytest.mark.parametrize(
        "snippet",
        [
            "const xs = data.map((d) => d.Quarter);\n",
            'const xs = data.map((d) => d["Quarter"]);\n',
            'const xs = data.map((d) => d?.["Quarter"]);\n',
        ],
    )
    def test_record_member_and_string_subscript_column_reads_fail(self, snippet: str) -> None:
        record = check_js(muix_source(extra=snippet))
        assert record.status == "fail"
        assert by_class(record, "column-literal")

    def test_destructured_record_key_fails_column_literal(self) -> None:
        """Mutation target for column-literal: skipping destructured record keys must turn this red."""
        record = check_js(muix_source(extra="const xs = data.map(({ Quarter }) => Quarter);\n"))
        assert record.status == "fail"
        assert by_class(record, "column-literal")

        standalone = check_js(muix_source(extra="const getQuarter = ({ Quarter }) => Quarter;\n"))
        assert standalone.status == "fail"
        assert by_class(standalone, "column-literal")

    @pytest.mark.parametrize(
        ("library", "plot"),
        [
            (
                "highcharts",
                'Highcharts.chart("container", { colors: t.palette, xAxis: { title: { text: "Quarter" } } });\n',
            ),
            (
                "echarts",
                'const chart = echarts.init(document.getElementById("container"));\n'
                'chart.setOption({ color: t.palette, series: [{ type: "bar", encode: { x: "Quarter", y: SALES } }] });\n',
            ),
        ],
    )
    def test_typed_title_and_echarts_encode_column_strings_fail(self, library: str, plot: str) -> None:
        head = HEADER_JS + "const t = window.ANYPLOT_TOKENS;\n"
        record = check_js(head + JS_COLUMNS_AND_BLOCK + plot, library=library)
        assert record.status == "fail"
        assert by_class(record, "column-literal")

    @pytest.mark.parametrize(
        "snippet",
        [
            "const cols = Object.keys(data[0]);\n",
            "const entries = data.map((d) => Object.entries(d));\n",
            "const cols = data.columns;\n",
            "for (const k in data[0]) { void k; }\n",
        ],
    )
    def test_column_discovery_from_data_or_records_fails(self, snippet: str) -> None:
        record = check_js(muix_source(extra=snippet))
        assert record.status == "fail"
        assert by_class(record, "column-literal")

    @pytest.mark.parametrize(
        "snippet",
        [
            'const q3 = data.filter((d) => d[QUARTER] === "Q3");\n',
            'const h1 = data.filter((d) => ["Q1", "Q2"].includes(d[QUARTER]));\n',
            'const peak = "Q3";\nconst q3 = data.filter((d) => d[QUARTER] === peak);\n',
        ],
    )
    def test_df_comparisons_equality_includes_and_literal_alias_fail(self, snippet: str) -> None:
        record = check_js(muix_source(extra=snippet))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    def test_switch_case_over_record_field_fails_df_comparison(self) -> None:
        """Mutation target for df-comparison: ignoring `switch` cases must turn this red."""
        snippet = textwrap.dedent("""\
            for (const d of data) {
              switch (d[QUARTER]) {
                case "Q3":
                  break;
                default:
                  break;
              }
            }
        """)
        record = check_js(muix_source(extra=snippet))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    def test_subscript_lookup_tracks_container_values_not_index_keys(self) -> None:
        pattern_dispatch = textwrap.dedent("""\
            const PATTERNS = ["stipple", "dash", "brick"];
            const patternByLine: Record<string, string> = {};
            data.forEach((d, idx) => {
              patternByLine[String(d[PRODUCT_LINE])] = PATTERNS[idx % PATTERNS.length];
            });
            const isStipple = patternByLine[String(data[0][PRODUCT_LINE])] === "stipple";
            const nIn = (Number(data[0][SALES]) > 100 ? 1 : 0) + (Number(data[1][SALES]) > 100 ? 1 : 0);
            const bothAbove = nIn === 2;
        """)
        clean = check_js(muix_source(extra=pattern_dispatch))
        assert clean.status == "pass", clean.findings
        assert by_class(clean, "df-comparison") == []

        tainted_store = textwrap.dedent("""\
            const byKey: Record<string, string | number> = {};
            for (const d of data) {
              byKey[String(d[QUARTER])] = d[SALES];
            }
            const hit = byKey["k"] === 245;
        """)
        failed = check_js(muix_source(extra=tainted_store))
        assert failed.status == "fail"
        assert by_class(failed, "df-comparison")

    def test_palette_literal_slice_and_destructuring_fail(self) -> None:
        sliced = check_js(muix_source(extra="const colors = t.palette.slice(0, 3);\n"))
        assert sliced.status == "fail"
        assert by_class(sliced, "palette")

        destructured = check_js(muix_source(extra="const [a, b, c] = t.palette;\n"))
        assert destructured.status == "fail"
        assert by_class(destructured, "palette")

    def test_short_typed_imprint_palette_of_seven_entries_fails(self) -> None:
        """Mutation target for palette: accepting seven of eight entries must turn this red."""
        seven = ", ".join(f'"{c}"' for c in IMPRINT[:7])
        head = MUIX_HEAD.replace(
            "const t = window.ANYPLOT_TOKENS;", f"const t = window.ANYPLOT_TOKENS;\nconst IMPRINT = [{seven}];"
        )
        plot = MUIX_PLOT.replace("colors={t.palette}", "colors={IMPRINT}")
        record = check_js(muix_source(head=head, plot=plot))
        assert record.status == "fail"
        assert any("7 of 8" in f.observed for f in by_class(record, "palette"))

    @pytest.mark.parametrize(
        "colors",
        [
            "lines.map((_, i) => rampAt(t.seqMarks, i / Math.max(lines.length - 1, 1)))",
            'lines.map((_, i) => rampAt(t["divFields"], i / Math.max(lines.length - 1, 1)))',
            "lines.map(() => seqMarks[0][1])",
        ],
    )
    def test_a_token_ramp_read_carries_the_colour_role(self, colors: str) -> None:
        """Ordered groups on steps of one ramp (style guide, "Ordered Categories") or colour by value."""
        head = MUIX_HEAD.replace(
            "const t = window.ANYPLOT_TOKENS;", "const t = window.ANYPLOT_TOKENS;\nconst { seqMarks } = t;"
        )
        plot = MUIX_PLOT.replace("colors={t.palette}", f"colors={{{colors}}}")
        record = check_js(muix_source(head=head, plot=plot))
        assert by_class(record, "palette") == []

    @pytest.mark.parametrize(
        ("head_line", "colors"),
        [
            ("const p = t.palette;", '["#123456"]'),
            ("const { seqMarks } = t;", '["#123456"]'),
            ("const s = t.seqMarks;", '["#123456"]'),
            ("const SEQ_MARKS = t.seqMarks;", '["#123456"]'),
            ("const n = 1;", 'lines.map(() => data.seqMarks ?? "#123456")'),
            ("const n = 1;", 'Array.from({ length: t.palette.length }, () => "#123456")'),
            ("const p = t.palette;", 'Array.from({ length: p.length }, () => "#123456")'),
        ],
    )
    def test_an_alias_a_count_or_another_object_is_no_colour_use(self, head_line: str, colors: str) -> None:
        """Only a read that can colour the marks counts: not an unused alias, `.length`, or `data.seqMarks`."""
        head = MUIX_HEAD.replace("const t = window.ANYPLOT_TOKENS;", f"const t = window.ANYPLOT_TOKENS;\n{head_line}")
        plot = MUIX_PLOT.replace("colors={t.palette}", f"colors={{{colors}}}")
        findings = by_class(check_js(muix_source(head=head, plot=plot)), "palette")
        assert [f.observed for f in findings] == [
            "has no Imprint palette and reads no Imprint ramp, while the spec's `group` role may color the marks"
        ]

    @pytest.mark.parametrize(
        ("head_line", "alias"),
        [("const p = t.palette;", "p"), ("const s = t.seqMarks;", "s"), ("const { palette } = t;", "palette")],
    )
    def test_an_alias_read_counts(self, head_line: str, alias: str) -> None:
        head = MUIX_HEAD.replace("const t = window.ANYPLOT_TOKENS;", f"const t = window.ANYPLOT_TOKENS;\n{head_line}")
        plot = MUIX_PLOT.replace("colors={t.palette}", f"colors={{lines.map((_, i) => {alias}[i])}}")
        assert by_class(check_js(muix_source(head=head, plot=plot)), "palette") == []

    def test_a_declared_but_unread_imprint_list_is_no_use(self) -> None:
        eight = ", ".join(f'"{c}"' for c in IMPRINT)
        head = MUIX_HEAD.replace(
            "const t = window.ANYPLOT_TOKENS;", f"const t = window.ANYPLOT_TOKENS;\nconst IMPRINT = [{eight}];"
        )
        plot = MUIX_PLOT.replace("colors={t.palette}", 'colors={["#123456"]}')
        findings = by_class(check_js(muix_source(head=head, plot=plot)), "palette")
        assert [f.observed for f in findings] == [
            "declares `IMPRINT` but never reads it and reads no Imprint ramp, while the spec's `group` role may "
            "color the marks"
        ]

    def test_short_ramp_or_semantic_colors_without_color_role_pass(self) -> None:
        code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;
            const ZONE_COLORS = ["#009E73", "#DDCC77", "#BD8233", "#AE3030"];
            const CATEGORY = "Category";  // role: category
            const VALUE = "Value";  // role: value

            // Data
            const data = [
              { [CATEGORY]: "Low", [VALUE]: 10 },
              { [CATEGORY]: "High", [VALUE]: 25 },
            ];

            // Plot
            const chart = echarts.init(document.getElementById("container"));
            chart.setOption({
              visualMap: { inRange: { color: t.seq || ["#009E73", "#4467A3"] } },
              series: [{ type: "bar", itemStyle: { color: ZONE_COLORS[0] }, data: data.map((d) => d[VALUE]) }],
            });
        """)
        record = check_js(code, library="echarts", spec_id="bar-basic", roles=BAR_BASIC_ROLES)
        assert record.status == "pass", record.findings
        assert by_class(record, "palette") == []

    @pytest.mark.parametrize(
        ("library", "bad_call"),
        [
            ("chartjs", 'new Chart(canvas, { type: "bar", data: {} });'),
            ("echarts", 'echarts.init(document.getElementById("container"));'),
            ("highcharts", 'Highcharts.chart("container", {});'),
            ("d3", 'd3.select("#container");'),
            ("muix", "const el = <div />;"),
        ],
    )
    def test_plot_or_jsx_calls_inside_block_fail_layout(self, library: str, bad_call: str) -> None:
        if library == "muix":
            block = MUIX_BLOCK.replace("const data = [", f"{bad_call}\nconst data = [", 1)
            record = check_js(muix_source(block=block), library="muix")
        else:
            head = HEADER_JS + "const t = window.ANYPLOT_TOKENS;\n"
            block = JS_COLUMNS_AND_BLOCK.replace("const data = [", f"{bad_call}\nconst data = [", 1)
            plot = "const used = t.palette;\n"
            record = check_js(head + block + plot, library=library)
        assert record.status == "fail"
        assert by_class(record, "layout")

    def test_new_chart_above_data_block_fails_layout(self) -> None:
        head = HEADER_JS + 'const t = window.ANYPLOT_TOKENS;\nnew Chart(ctx, { type: "bar", data: {} });\n'
        plot = "const used = t.palette;\n"
        record = check_js(head + JS_COLUMNS_AND_BLOCK + plot, library="chartjs")
        assert record.status == "fail"
        assert any("above the Data block" in f.observed for f in by_class(record, "layout"))

    def test_for_loop_as_last_statement_of_block_fails_layout(self) -> None:
        """Mutation target for layout: accepting a block whose last statement is not about `data` must turn this red."""
        block = textwrap.dedent("""
            // Data
            const data: Array<Record<string, string | number>> = [];
            for (let i = 0; i < 4; i++) {
              data.push({ [QUARTER]: `Q${i + 1}`, [PRODUCT_LINE]: "Electronics", [SALES]: 100 + i * 20 });
            }

            // Plot
        """)
        record = check_js(muix_source(block=block))
        assert record.status == "fail"
        assert any("not a statement that binds data" in f.observed for f in by_class(record, "layout"))

    def test_theme_token_read_inside_block_fails_layout(self) -> None:
        block = MUIX_BLOCK.replace("const data = [", "const ink = t.ink;\nconst data = [", 1)
        record = check_js(muix_source(block=block))
        assert record.status == "fail"
        assert any("reads the theme token `t`" in f.observed for f in by_class(record, "layout"))

    def test_new_date_object_as_record_value_fails_layout(self) -> None:
        """Mutation target for layout, dates: accepting `new Date(...)` as a record value must turn this red."""
        code = textwrap.dedent("""\
            import { LineChart } from "@mui/x-charts/LineChart";
            const t = window.ANYPLOT_TOKENS;
            const DAY = "Day";  // role: date
            const VAL = "Value";  // role: value

            // Data
            const data = [
              { [DAY]: new Date(2024, 0, 31), [VAL]: 10 },
            ];

            // Plot
            export default function Chart() {
              return <LineChart width={800} height={400} colors={t.palette} skipAnimation series={[{ data: data.map((d) => d[VAL]) }]} />;
            }
        """)
        record = check_js(code, spec_id="line-basic", roles=TIMESERIES_ROLES)
        assert record.status == "fail"
        assert any("`Date` object" in f.observed for f in by_class(record, "layout"))

    def test_shorthand_record_properties_and_shorthand_palette_are_checked(self) -> None:
        bad_shorthand = textwrap.dedent("""\
            import { LineChart } from "@mui/x-charts/LineChart";
            const t = window.ANYPLOT_TOKENS;
            const Day = "Day";  // role: date
            const Value = "Value";  // role: value

            // Data
            const data = (() => {
              const Day = new Date(2024, 0, 31);
              const Value = "";
              return [{ Day, Value }];
            })();

            // Plot
            export default function Chart() {
              return <LineChart width={800} height={400} colors={t.palette} skipAnimation series={[{ data: data.map((d) => d[Value]) }]} />;
            }
        """)
        fail_rec = check_js(bad_shorthand, spec_id="line-basic", roles=TIMESERIES_ROLES)
        assert fail_rec.status == "fail"
        observed = [f.observed for f in by_class(fail_rec, "layout")]
        assert any("`Date` object" in obs for obs in observed)
        assert any('`""`' in obs for obs in observed)

        shorthand_pal = HEADER_JS + textwrap.dedent("""\
            const { palette } = window.ANYPLOT_TOKENS;
            const QUARTER = "Quarter";  // role: category
            const PRODUCT_LINE = "Product line";  // role: group
            const SALES = "Sales (thousand USD)";  // role: value

            // Data
            const data = [
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Electronics", [SALES]: 245 },
            ];

            // Plot
            const opts = { palette };
            Highcharts.chart("container", { colors: opts.palette, series: [{ data: data.map((d) => d[SALES]) }] });
        """)
        pass_rec = check_js(shorthand_pal, library="highcharts")
        assert pass_rec.status == "pass", pass_rec.findings

    @pytest.mark.parametrize(
        ("field_expr", "needle"),
        [
            ("{ [DAY]: Date.UTC(2024, 0, 31), [VAL]: 10 }", "epoch milliseconds"),
            ('{ [DAY]: "2024-01-31T07:00", [VAL]: 10 }', "without a closing `Z`"),
            # The convention (D1) and the smoke probe read only `...Z`: an offset is no UTC timestamp to them.
            ('{ [DAY]: "2024-01-31T07:00:00+02:00", [VAL]: 10 }', "without a closing `Z`"),
            ('{ [DAY]: "2024-01-31T07:00:00.000-0500", [VAL]: 10 }', "without a closing `Z`"),
            ('{ [DAY]: "2024-01-31", [VAL]: NaN }', "`NaN`"),
            ('{ [DAY]: "2024-01-31", [VAL]: undefined }', "`undefined`"),
            ('{ [DAY]: "2024-01-31", [VAL]: Infinity }', "`Infinity`"),
            ('{ [DAY]: "2024-01-31", [VAL]: -Infinity }', "`-Infinity`"),
        ],
    )
    def test_epoch_ms_naive_timestamp_and_non_finite_record_values_fail_layout(
        self, field_expr: str, needle: str
    ) -> None:
        code = textwrap.dedent(f"""\
            import {{ LineChart }} from "@mui/x-charts/LineChart";
            const t = window.ANYPLOT_TOKENS;
            const DAY = "Day";  // role: date
            const VAL = "Value";  // role: value

            // Data
            const data = [
              {field_expr},
            ];

            // Plot
            export default function Chart() {{
              return <LineChart width={{800}} height={{400}} colors={{t.palette}} skipAnimation series={{[{{ data: data.map((d) => d[VAL]) }}]}} />;
            }}
        """)
        record = check_js(code, spec_id="line-basic", roles=TIMESERIES_ROLES)
        assert record.status == "fail"
        assert any(needle in f.observed for f in by_class(record, "layout"))

    def test_empty_string_as_record_value_fails_layout(self) -> None:
        """Mutation target for layout, absent: accepting `""` as a record value must turn this red."""
        code = textwrap.dedent("""\
            import { ScatterChart } from "@mui/x-charts/ScatterChart";
            const t = window.ANYPLOT_TOKENS;
            const X = "X";  // role: x
            const Y = "Y";  // role: y
            const P = "Label";  // role: label

            // Data
            const data = [
              { [X]: 1, [Y]: 2, [P]: "Peak" },
              { [X]: 3, [Y]: 4, [P]: "" },
            ];

            // Plot
            export default function Chart() {
              return <ScatterChart width={800} height={400} colors={t.palette} skipAnimation series={[{ data: data.map((d) => ({ x: d[X], y: d[Y] })) }]} />;
            }
        """)
        record = check_js(code, spec_id="scatter-annotated", roles=SCATTER_LABEL_ROLES)
        assert record.status == "fail"
        assert any('`""`' in f.observed for f in by_class(record, "layout"))

    def test_helper_function_declared_in_block_and_called_below_plot_fails_interface(self) -> None:
        block = textwrap.dedent("""
            // Data
            function scaleVal(v: number) {
              return v * 1.1;
            }
            const data = [
              { [QUARTER]: "Q1", [PRODUCT_LINE]: "Electronics", [SALES]: scaleVal(245) },
              { [QUARTER]: "Q2", [PRODUCT_LINE]: "Clothing", [SALES]: scaleVal(195) },
            ];

            // Plot
        """)
        record = check_js(muix_source(block=block, extra="const bumped = scaleVal(100);\n"))
        assert record.status == "fail"
        assert any("`scaleVal`" in f.observed for f in by_class(record, "interface"))


class TestColumnsAndScopingRules:
    def test_missing_role_comment_on_constants_fails_columns(self) -> None:
        """Mutation target for columns: stopping requiring `// role:` must turn this red."""
        untagged_head = textwrap.dedent("""\
            import { BarChart } from "@mui/x-charts/BarChart";
            const t = window.ANYPLOT_TOKENS;
            const category = "Quarter";
            const group = "Product line";
            const value = "Sales (thousand USD)";
        """)
        block = textwrap.dedent("""
            // Data
            const data = [
              { [category]: "Q1", [group]: "Electronics", [value]: 245 },
            ];

            // Plot
        """)
        plot = textwrap.dedent("""\
            export default function Chart() {
              return <BarChart width={800} height={400} colors={t.palette} skipAnimation series={[{ data: data.map((d) => d[value]) }]} />;
            }
        """)
        record = check_js(untagged_head + block + plot)
        assert record.status == "fail"
        assert any("no column constant for the required roles" in f.observed for f in by_class(record, "columns"))

    def test_unknown_malformed_duplicate_and_below_data_role_constants_fail_columns(self) -> None:
        bad_head = textwrap.dedent("""\
            import { BarChart } from "@mui/x-charts/BarChart";
            const t = window.ANYPLOT_TOKENS;
            const QUARTER = "Quarter";  // role: category (x-axis)
            const PRODUCT_LINE = "Product line";  // role: unknown_role
            const SALES = 123;  // role: value
            const SALES_DUP = "Other";  // role: value

            // Data
            const LATE = "Late";  // role: extra
        """)
        record = check_js(bad_head)
        cols = by_class(record, "columns")
        assert any("writes the role comment" in f.observed for f in cols)
        assert any("unknown role `unknown_role`" in f.observed for f in cols)
        assert any("not a column-name string" in f.observed for f in cols)
        assert any("already has" in f.observed for f in cols)
        assert any("below the // Data marker" in f.observed for f in cols)

    def test_variadic_role_requires_array_of_strings(self) -> None:
        roles = parse_roles(["`x` (numeric) - x", "`y1, y2, ...` (numeric) - series"])
        head_ok = textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;
            const X = "X";  // role: x
            const YS = ["Y1", "Y2"];  // role: y

            // Data
            const data = [{ [X]: 1, Y1: 2, Y2: 3 }];

            // Plot
            Highcharts.chart("container", { colors: t.palette, series: YS.map((k) => ({ name: k, data: data.map((d) => d[k]) })) });
        """)
        assert check_js(head_ok, library="highcharts", spec_id="line-multi", roles=roles).status == "pass"

        head_bad = head_ok.replace('const YS = ["Y1", "Y2"];', 'const YS = "Y1";')
        bad_rec = check_js(head_bad, library="highcharts", spec_id="line-multi", roles=roles)
        assert any("not an array of column-name strings" in f.observed for f in by_class(bad_rec, "columns"))
        line = next(line for line in bad_rec.defect_lines() if "not an array of column-name strings" in line)
        assert "the array of all its columns' names" in line and "one string constant" not in line

    def test_shadowed_library_name_passes_and_library_alias_fails_layout(self) -> None:
        # File defines its own `createRoot` helper -> calling it inside Data block is not ReactDOM's `createRoot`.
        head = MUIX_HEAD + "function createRoot(x: number) { return Math.sqrt(x); }\n"
        block = MUIX_BLOCK.replace("const data = [", "const r = createRoot(9);\nconst data = [", 1)
        assert by_class(check_js(muix_source(head=head, block=block)), "layout") == []

        # Aliasing `d3` as `const D = window.d3` and calling `D.select(...)` inside Data block still fails `layout`.
        alias_code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;
            const D = window.d3;
            const QUARTER = "Quarter";  // role: category
            const PRODUCT_LINE = "Product line";  // role: group
            const SALES = "Sales";  // role: value

            // Data
            D.select("#container");
            const data = [{ [QUARTER]: "Q1", [PRODUCT_LINE]: "A", [SALES]: 1 }];

            // Plot
            const c = t.palette;
        """)
        alias_rec = check_js(alias_code, library="d3")
        assert any("calls `d3.select` inside the Data block" in f.observed for f in by_class(alias_rec, "layout"))

    def test_color_list_built_inside_block_is_data_while_head_color_is_theme_token(self) -> None:
        # Swatch list inside `// Data` is data and passes.
        swatch_block = MUIX_BLOCK.replace(
            "const data = [", 'const swatches = ["#AA0000", "#00AA00"];\nconst first = swatches[0];\nconst data = [', 1
        )
        assert by_class(check_js(muix_source(block=swatch_block)), "layout") == []

        # Hex colour constant in the head is a theme token and reading it inside `// Data` fails.
        color_head = MUIX_HEAD + 'const ACCENT = "#009E73";\n'
        read_block = MUIX_BLOCK.replace("const data = [", "const c = ACCENT;\nconst data = [", 1)
        rec = check_js(muix_source(head=color_head, block=read_block))
        assert any("reads the theme token `ACCENT`" in f.observed for f in by_class(rec, "layout"))

    def test_interface_path_sensitive_rebinding_if_else_vs_partial_if(self) -> None:
        leak_block = MUIX_BLOCK.replace("const data = [", "let helperVal = 42;\nconst data = [", 1)

        both_branches = "let x = 0;\nif (data.length > 1) { helperVal = 1; } else { helperVal = 2; }\nx = helperVal;\n"
        assert by_class(check_js(muix_source(block=leak_block, extra=both_branches)), "interface") == []

        one_branch = "let x = 0;\nif (data.length > 1) { helperVal = 1; }\nx = helperVal;\n"
        assert by_class(check_js(muix_source(block=leak_block, extra=one_branch)), "interface")

    @pytest.mark.parametrize(
        "extra",
        [
            "let x = 0;\n[x = helperVal] = [];\n",
            "let x = 0;\n({ [helperKey]: x } = {});\n",
            "[helperArr[0]] = [1];\n",
            "for (const { [helperKey]: x = helperVal } of [{}]) { void x; }\n",
            "function pick({ [helperKey]: a = helperVal }: Record<string, number>) { return a; }\nvoid pick;\n",
        ],
    )
    def test_interface_catches_block_reads_inside_destructuring_targets_and_nested_params(self, extra: str) -> None:
        leak_block = MUIX_BLOCK.replace(
            "const data = [", 'const helperVal = 42;\nconst helperKey = "k";\nconst helperArr = [0];\nconst data = [', 1
        )
        rec = check_js(muix_source(block=leak_block, extra=extra))
        assert rec.status == "fail"
        assert by_class(rec, "interface")


class TestExistingRulesMustStillWin:
    def test_map_spec_is_excluded_even_without_block_or_with_empty_string(self) -> None:
        map_spec = sorted(MAP_SPECS)[0]
        rec = check_source(
            'const data = [{ place: "" }];\n', map_spec, library="muix", roles=BAR_BASIC_ROLES, shape=None
        )
        assert rec.status == "excluded"
        assert rec.findings == []

    def test_loose_markers_fail_form_check_while_regions_still_finds_block(self) -> None:
        loose_code = muix_source(
            block=MUIX_BLOCK.replace("// Data:", "// --- Data ---").replace("// Plot:", "// --- Plot ---")
        )
        rec = check_js(loose_code)
        assert rec.status == "fail"
        assert by_class(rec, "layout")

        regs = find_regions(loose_code, library="muix")
        assert regs.data_marker is not None and regs.plot_marker is not None

    @pytest.mark.parametrize(
        ("extra", "expected_cls"),
        [
            ('const sub = "Electronics";\n', "sample-literal"),
            ('const stat = "r = 0.91";\n', "statistic-text"),
            ("const cfg = { yAxis: { min: 100, max: 500 } };\n", "data-coordinate"),
        ],
    )
    def test_advisory_findings_keep_passing_status(self, extra: str, expected_cls: str) -> None:
        rec = check_js(muix_source(extra=extra))
        assert rec.status == "pass"
        hits = by_class(rec, expected_cls)
        assert hits and all(f.advisory for f in hits)

    def test_header_lines_and_orientation_directive_never_count_as_markers_roles_or_code(self) -> None:
        header = textwrap.dedent("""\
            // anyplot.ai
            // bar-grouped: Data and Plot role: fake
            // Library: MUI X Charts | React | Node
            // Quality: 91/100 | Updated: 2026-12-09
            //# anyplot-orientation: square
        """)
        head = header + "\n".join(MUIX_HEAD.splitlines()[5:]) + "\n"
        rec = check_js(muix_source(head=head))
        assert rec.status == "pass"
        assert rec.findings == []

    def test_generated_network_and_matrix_shapes_follow_spec_shape_rules(self) -> None:
        # `generated`: skips `data` binding, `columns` required roles, `interface`, and sample/column literal rules.
        gen_code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;

            // Data
            const grid = [["A", "B"], ["C", "D"]];

            // Plot
            const label = "A";
            Highcharts.chart("container", { colors: t.palette, title: { text: label }, series: [{ data: grid.flat() }] });
        """)
        gen_rec = check_js(gen_code, library="highcharts", spec_id="sudoku-basic", shape="generated")
        assert gen_rec.status == "pass", gen_rec.findings
        assert gen_rec.findings == []

        # `network`: allows `nodes` alongside `data` across `// Plot`, while other block names still fail `interface`.
        net_roles = parse_roles(
            [
                "`source` (string) - edge source node",
                "`target` (string) - edge target node",
                "`weight` (numeric) - edge weight",
            ]
        )
        net_code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;
            const SRC = "Source";  // role: source
            const DST = "Target";  // role: target
            const W = "Weight";  // role: weight

            // Data
            const nodes = [{ id: "Hub" }, { id: "Leaf" }];
            const data = [{ [SRC]: "Hub", [DST]: "Leaf", [W]: 3 }];

            // Plot
            Highcharts.chart("container", {
              colors: t.palette,
              series: [{ data: data.map((d) => d[W]), name: String(nodes.length) }],
            });
        """)
        net_rec = check_js(net_code, library="highcharts", spec_id="network-basic", roles=net_roles, shape="network")
        assert net_rec.status == "pass", net_rec.findings

        net_leak = net_code.replace("const nodes =", "const extraHelper = 1;\nconst nodes =").replace(
            "nodes.length", "nodes.length + extraHelper"
        )
        assert by_class(
            check_js(net_leak, library="highcharts", spec_id="network-basic", roles=net_roles, shape="network"),
            "interface",
        )

        # `matrix`: binds `data` without requiring column constants for matrix structure roles.
        mat_roles = parse_roles(["`correlation_matrix` (numeric matrix) - pairwise correlations"])
        mat_code = HEADER_JS + textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;

            // Data
            const data = [[1.0, 0.4], [0.4, 1.0]];

            // Plot
            Highcharts.chart("container", { colors: t.palette, series: [{ data: data.flat() }] });
        """)
        mat_rec = check_js(
            mat_code, library="highcharts", spec_id="heatmap-correlation", roles=mat_roles, shape="matrix"
        )
        assert mat_rec.status == "pass", mat_rec.findings

        mat_no_data = mat_code.replace("const data =", "const matrix =").replace("data.flat()", "[]")
        assert by_class(
            check_js(mat_no_data, library="highcharts", spec_id="heatmap-correlation", roles=mat_roles, shape="matrix"),
            "layout",
        )


class TestCliAndReport:
    def test_library_of_recognizes_five_libraries_and_extensions(self) -> None:
        assert LIBRARIES == ("chartjs", "d3", "echarts", "highcharts", "muix")
        assert library_of(Path("chartjs.js")) == "chartjs"
        assert library_of(Path("muix.tsx")) == "muix"
        assert library_of(Path("muix.js")) is None
        assert library_of(Path("chartjs.tsx")) is None
        assert library_of(Path("other.js")) is None

    def test_cli_check_exit_codes_0_1_and_2(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        spec = tmp_path / "bar-grouped" / "specification.md"
        spec.parent.mkdir()
        spec.write_text(
            "## Data\n- `category` (categorical) - cat\n- `group` (categorical) - grp\n- `value` (numeric) - val\n",
            encoding="utf-8",
        )
        impl = tmp_path / "bar-grouped" / "implementations" / "javascript" / "muix.tsx"
        impl.parent.mkdir(parents=True)
        impl.write_text(muix_source(), encoding="utf-8")

        assert check(impl, spec).status == "pass"

        out_json = tmp_path / "out.json"
        assert main(["check", str(impl), "--spec", str(spec), "--out", str(out_json)]) == 0
        payload = json.loads(out_json.read_text(encoding="utf-8"))
        assert payload["status"] == "pass"
        assert payload["library"] == "muix"
        assert payload["version"] == JAVASCRIPT_CHECKER_VERSION

        impl.write_text(muix_source(extra="const bad = data.map((d) => d.Quarter);\n"), encoding="utf-8")
        capsys.readouterr()
        assert main(["check", str(impl), "--spec", str(spec)]) == 1
        lines = capsys.readouterr().out.strip().splitlines()
        assert json.loads(lines[0])["status"] == "fail"
        assert DEFECT_RE.match(lines[1])

        map_impl = tmp_path / "choropleth-basic" / "implementations" / "javascript" / "d3.js"
        map_spec = tmp_path / "choropleth-basic" / "specification.md"
        map_impl.parent.mkdir(parents=True)
        map_spec.write_text("## Data\n- `region` (categorical) - region\n", encoding="utf-8")
        map_impl.write_text("// map\n", encoding="utf-8")
        assert main(["check", str(map_impl)]) == 0

        assert main(["check", str(tmp_path / "missing.js")]) == 2
        unknown = tmp_path / "bar-grouped" / "implementations" / "javascript" / "unknown.js"
        unknown.write_text("// unknown\n", encoding="utf-8")
        assert main(["check", str(unknown), "--spec", str(spec)]) == 2

    def test_cli_report_per_library_json_and_missing_dir(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        plots = tmp_path / "plots"
        spec_dir = plots / "bar-grouped"
        js_dir = spec_dir / "implementations" / "javascript"
        js_dir.mkdir(parents=True)
        (spec_dir / "specification.md").write_text(
            "## Data\n- `category` (categorical) - cat\n- `group` (categorical) - grp\n- `value` (numeric) - val\n",
            encoding="utf-8",
        )
        (js_dir / "muix.tsx").write_text(muix_source(), encoding="utf-8")
        (js_dir / "highcharts.js").write_text("// unconverted\n", encoding="utf-8")

        all_results = run_report(plots)
        assert len(all_results) == 2
        md = format_report(all_results)
        assert "| highcharts | 1 | 0 | 1 | 0 |" in md
        assert "| muix | 1 | 1 | 0 | 0 |" in md
        assert "| **all** | 2 | 1 | 1 | 0 |" in md

        capsys.readouterr()
        assert main(["report", str(plots), "--library", "muix", "--json"]) == 0
        row = json.loads(capsys.readouterr().out.strip())
        assert set(row) == {
            "file",
            "library",
            "version",
            "status",
            "shape",
            "color_role",
            "block",
            "constants",
            "findings",
            "lines",
        }
        assert row["library"] == "muix"
        assert row["status"] == "pass"

        assert main(["report", str(tmp_path / "no-such-dir")]) == 2


MATRIX_ROLES = parse_roles(
    [
        "`variables` (string) - variable names, the row and column labels",
        "`correlation_matrix` (numeric matrix) - pairwise correlations",
    ]
)

MATRIX_SOURCE = HEADER_JS + textwrap.dedent("""\
    const t = window.ANYPLOT_TOKENS;
    const NAME = "Asset";  // role: variables
    const R = "Correlation";  // role: correlation_matrix

    // Data
    const data = [
      { [NAME]: "Equities", Equities: 1.0, Bonds: -0.35 },
      { [NAME]: "Bonds", Equities: -0.35, Bonds: 1.0 },
    ];

    // Plot
    const variables = data.flatMap((d) => Object.keys(d).filter((k) => k !== NAME));
    Highcharts.chart("container", { colors: t.palette, title: { text: R }, series: [{ data: variables.map((v) => data[0][v]) }] });
""")


class TestScopedRules:
    def test_matrix_reads_variable_names_from_record_keys(self) -> None:
        """In a matrix the variable names are the record keys, so `Object.keys` over a record is the only way to read them."""
        record = check_js(
            MATRIX_SOURCE, library="highcharts", spec_id="heatmap-correlation", roles=MATRIX_ROLES, shape="matrix"
        )
        assert not by_class(record, "column-literal"), record.findings

    def test_table_still_fails_column_discovery_from_record_keys(self) -> None:
        record = check_js(
            MATRIX_SOURCE, library="highcharts", spec_id="heatmap-correlation", roles=MATRIX_ROLES, shape="table"
        )
        assert any("Object.keys" in f.observed for f in by_class(record, "column-literal"))

    def test_empty_string_behind_a_ternary_fails_layout(self) -> None:
        code = textwrap.dedent("""\
            import { ScatterChart } from "@mui/x-charts/ScatterChart";
            const t = window.ANYPLOT_TOKENS;
            const X = "X";  // role: x
            const Y = "Y";  // role: y
            const P = "Label";  // role: label

            // Data
            const data = [1, 2, 3].map((i) => ({ [X]: i, [Y]: i * 2, [P]: i === 2 ? "Peak" : "" }));

            // Plot
            export default function Chart() {
              return <ScatterChart width={800} height={400} colors={t.palette} skipAnimation series={[{ data: data.map((d) => ({ x: d[X], y: d[Y] })) }]} />;
            }
        """)
        record = check_js(code, spec_id="scatter-annotated", roles=SCATTER_LABEL_ROLES)
        assert any('`""`' in f.observed for f in by_class(record, "layout")), record.findings

    def test_epoch_arithmetic_in_a_numeric_field_passes(self) -> None:
        """Epoch milliseconds are a date form only in a datetime field; a duration computed from them is a number."""
        code = textwrap.dedent("""\
            import { LineChart } from "@mui/x-charts/LineChart";
            const t = window.ANYPLOT_TOKENS;
            const DAY = "Day";  // role: date
            const VAL = "Value";  // role: value

            // Data
            const data = [
              { [DAY]: "2024-01-01", [VAL]: (Date.UTC(2024, 0, 2) - Date.UTC(2024, 0, 1)) / 3600000 },
            ];

            // Plot
            export default function Chart() {
              return <LineChart width={800} height={400} colors={t.palette} skipAnimation series={[{ data: data.map((d) => d[VAL]) }]} />;
            }
        """)
        record = check_js(code, spec_id="line-basic", roles=TIMESERIES_ROLES)
        assert not any("epoch" in f.observed for f in by_class(record, "layout")), record.findings

    def test_typeof_test_on_a_record_field_is_not_a_df_comparison(self) -> None:
        code = textwrap.dedent("""\
            import { LineChart } from "@mui/x-charts/LineChart";
            const t = window.ANYPLOT_TOKENS;
            const DAY = "Day";  // role: date
            const VAL = "Value";  // role: value

            // Data
            const data = [{ [DAY]: "2024-01-01", [VAL]: 3 }, { [DAY]: "2024-01-02", [VAL]: null }];

            // Plot
            const shown = data.filter((d) => typeof d[VAL] === "number");
            export default function Chart() {
              return <LineChart width={800} height={400} colors={t.palette} skipAnimation series={[{ data: shown.map((d) => d[VAL]) }]} />;
            }
        """)
        record = check_js(code, spec_id="line-basic", roles=TIMESERIES_ROLES)
        assert not by_class(record, "df-comparison"), record.findings


class TestDefectLines:
    def test_every_rule_class_has_a_javascript_target(self) -> None:
        assert set(JS_TARGETS) == set(RULE_CLASSES)

    def test_defect_lines_speak_javascript_and_keep_core_format(self) -> None:
        code = muix_source().replace("// Data", "// data goes here")
        record = check_js(code)
        lines = record.to_dict()["lines"]
        assert lines, record.findings
        assert all(DEFECT_RE.match(line) for line in lines), lines
        joined = "\n".join(lines)
        assert "// Data and // Plot" in joined
        assert "# Data" not in joined
        assert "binding df" not in joined
