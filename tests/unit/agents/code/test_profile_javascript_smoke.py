"""Tests for agents/anyplot/code/profiles/javascript/smoke.py: JavaScript smoke run, pair, and selfcheck."""

from __future__ import annotations

import functools
import json
import os
import re
import shutil
import subprocess
import textwrap
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from tree_sitter import Tree

from agents.anyplot.code import treesitter
from agents.anyplot.code.profiles.javascript import smoke as js_smoke
from agents.anyplot.code.profiles.javascript.form import JAVASCRIPT_CHECKER_VERSION, REPO_ROOT
from agents.anyplot.code.profiles.javascript.loader import LOADER_STATEMENT
from agents.anyplot.code.profiles.javascript.smoke import (
    PROBE_FILE,
    PROBE_SCRIPT,
    RENDER_SCRIPT,
    SECOND_TZ,
    TOOL_PAIR,
    TOOL_RUN,
    UTC_TZ,
    ZONE_NAME,
    SmokeRun,
    console_error,
    constant_values,
    js_error,
    js_execution_env,
    main,
    pair,
    read_probe,
    replace_block,
    rewrite_columns,
    run,
    script_name,
    selfcheck,
    smoke_source,
    table_csv,
    table_json,
)
from agents.anyplot.code.treesitter import Source, syntax_problems
from core.adaptability import CHECKER_VERSION
from core.perturbation import Perturbation, perturbations
from core.smoke_run import Execution, code_sha256, kill_group, pair_exit_code
from core.smoke_run import SmokeRun as CoreSmokeRun
from core.spec_roles import parse_roles


LIGHT = ("light",)

SPEC = """# bar-grouped: Grouped Bar Chart

## Data

- `category` (categorical) - Labels for each group of bars on the x-axis
- `group` (categorical) - The different series being compared
- `value` (numeric) - Heights of the bars

## Notes

- Minimal spec for the JavaScript smoke-run tests.
"""

TYPED_SPEC = """# typed-table: Typed Table Fixture

## Data

- `category` (categorical) - Category labels
- `code` (categorical) - Numeric-looking string codes
- `group` (categorical) - Series labels
- `value` (numeric) - Continuous measure
- `active` (categorical) - Boolean flag
- `day` (temporal) - Calendar date
- `stamp` (temporal) - UTC timestamp

## Notes

- Exercises every JavaScript probe column kind through perturbations and typed_json round-trip.
"""

DATE_SPEC = """# line-basic: Basic Line Plot

## Data

- `x` (temporal) - Observation date
- `y` (numeric) - Recorded value

## Notes

- Minimal date spec for time-zone render identity tests.
"""

FAST_D3_PASSING = textwrap.dedent("""\
    const t = window.ANYPLOT_TOKENS;
    const { width, height } = window.ANYPLOT_SIZE;

    const CATEGORY = "Quarter"; // role: category
    const GROUP = "Product line"; // role: group
    const VALUE = "Sales (thousand USD)"; // role: value

    // Data: replace this block with your own records
    const data = [
      { [CATEGORY]: "Q1", [GROUP]: "Electronics", [VALUE]: 245.5 },
      { [CATEGORY]: "Q2", [GROUP]: "Electronics", [VALUE]: 312.0 },
      { [CATEGORY]: "Q3", [GROUP]: "Electronics", [VALUE]: 287.25 },
      { [CATEGORY]: "Q4", [GROUP]: "Electronics", [VALUE]: 425.0 },
      { [CATEGORY]: "Q1", [GROUP]: "Clothing", [VALUE]: 178.0 },
      { [CATEGORY]: "Q2", [GROUP]: "Clothing", [VALUE]: 195.5 },
      { [CATEGORY]: "Q3", [GROUP]: "Clothing", [VALUE]: 285.0 },
      { [CATEGORY]: "Q4", [GROUP]: "Clothing", [VALUE]: 310.0 },
      { [CATEGORY]: "Q1", [GROUP]: "Home", [VALUE]: 125.0 },
      { [CATEGORY]: "Q2", [GROUP]: "Home", [VALUE]: 210.0 },
      { [CATEGORY]: "Q3", [GROUP]: "Home", [VALUE]: 195.0 },
      { [CATEGORY]: "Q4", [GROUP]: "Home", [VALUE]: 165.0 },
    ];

    // Plot: reads only data and the constants above
    const present = data.filter((d) => d[CATEGORY] !== null && d[GROUP] !== null && Number.isFinite(d[VALUE]));
    if (present.length === 0) {
      throw new Error("no finite rows to draw");
    }
    const groups = [...new Set(present.map((d) => d[GROUP]))];
    const colorOf = new Map(groups.map((g, i) => [g, t.palette[i % t.palette.length]]));
    const maxVal = Math.max(...present.map((d) => d[VALUE]));
    const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
    svg.append("rect").attr("width", width).attr("height", height).attr("fill", t.pageBg);
    const barW = Math.max(4, Math.floor((width - 120) / present.length));
    svg
      .selectAll("rect.mark")
      .data(present)
      .join("rect")
      .attr("class", "mark")
      .attr("x", (_, i) => 60 + i * barW)
      .attr("y", (d) => height - 80 - (maxVal > 0 ? (d[VALUE] / maxVal) * (height - 160) : 0))
      .attr("width", Math.max(2, barW - 2))
      .attr("height", (d) => Math.max(2, maxVal > 0 ? (d[VALUE] / maxVal) * (height - 160) : 2))
      .attr("fill", (d) => colorOf.get(d[GROUP]));
    svg
      .append("text")
      .attr("x", 60)
      .attr("y", 44)
      .attr("fill", t.ink)
      .text(`bar-grouped · javascript · d3 · anyplot.ai (${VALUE})`);
    """)

TYPED_D3_PASSING = textwrap.dedent("""\
    const t = window.ANYPLOT_TOKENS;
    const { width, height } = window.ANYPLOT_SIZE;

    const CATEGORY = "Category"; // role: category
    const CODE = "FiscalYear"; // role: code
    const GROUP = "Group"; // role: group
    const VALUE = "Temperature (°C)"; // role: value
    const ACTIVE = "Active"; // role: active
    const DAY = "Day"; // role: day
    const STAMP = "Stamp"; // role: stamp
    const NOTE = "ExtraNote"; // role: extra

    // Data: replace this block with your own records
    const data = [
      {
        [CATEGORY]: "Q1",
        [CODE]: "2018",
        [GROUP]: "North",
        [VALUE]: 10,
        [ACTIVE]: true,
        [DAY]: "2024-01-01",
        [STAMP]: "2024-01-01T00:00:00.000Z",
        [NOTE]: "alpha",
      },
      {
        [CATEGORY]: "Q2",
        [CODE]: "001",
        [GROUP]: "North",
        [VALUE]: 20,
        [ACTIVE]: false,
        [DAY]: "2024-01-01",
        [STAMP]: "2024-01-02T00:00:00.000Z",
        [NOTE]: null,
      },
      {
        [CATEGORY]: "Q1",
        [CODE]: "2019",
        [GROUP]: "South",
        [VALUE]: 15,
        [ACTIVE]: true,
        [DAY]: "2024-01-02",
        [STAMP]: "2024-01-03T00:00:00.000Z",
        [NOTE]: "NA",
      },
      {
        [CATEGORY]: "Q2",
        [CODE]: "2020",
        [GROUP]: "South",
        [VALUE]: 31,
        [ACTIVE]: false,
        [DAY]: "2024-01-04",
        [STAMP]: "2024-01-04T00:00:00.000Z",
        [NOTE]: "beta",
      },
      {
        [CATEGORY]: "Q1",
        [CODE]: "2021",
        [GROUP]: "West",
        [VALUE]: 12,
        [ACTIVE]: true,
        [DAY]: "2024-01-07",
        [STAMP]: "2024-01-05T00:00:00.000Z",
        [NOTE]: "gamma",
      },
      {
        [CATEGORY]: "Q2",
        [CODE]: "2022",
        [GROUP]: "West",
        [VALUE]: 19,
        [ACTIVE]: false,
        [DAY]: "2024-01-10",
        [STAMP]: "2024-01-06T00:00:00.000Z",
        [NOTE]: "delta",
      },
    ];

    // Plot: verify every round-tripped column type and draw on the canvas
    for (const row of data) {
      if (row[CATEGORY] !== null && typeof row[CATEGORY] !== "string") throw new Error("category not string");
      if (row[CODE] !== null && typeof row[CODE] !== "string") throw new Error("numeric-looking code coerced");
      if (row[GROUP] !== null && typeof row[GROUP] !== "string") throw new Error("group not string");
      if (row[VALUE] !== null && typeof row[VALUE] !== "number") throw new Error("value not number");
      if (row[ACTIVE] !== null && typeof row[ACTIVE] !== "boolean") throw new Error("active not boolean");
      if (row[DAY] !== null && !/^\\d{4}-\\d{2}-\\d{2}$/.test(row[DAY])) {
        throw new Error(`day lost YYYY-MM-DD shape: ${row[DAY]}`);
      }
      if (row[STAMP] !== null && !/^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}\\.\\d{3}Z$/.test(row[STAMP])) {
        throw new Error(`stamp lost UTC ISO shape: ${row[STAMP]}`);
      }
      if (row[NOTE] !== null && typeof row[NOTE] !== "string") throw new Error("extra note not string");
    }
    const groups = [...new Set(data.map((d) => d[GROUP]).filter((v) => v !== null))];
    const colors = groups.map((_, i) => t.palette[i % t.palette.length]);
    const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
    svg.append("rect").attr("width", width).attr("height", height).attr("fill", t.pageBg);
    svg.append("circle").attr("cx", 200).attr("cy", 200).attr("r", 40).attr("fill", colors[0] || t.palette[0]);
    svg.append("text").attr("x", 80).attr("y", 60).attr("fill", t.ink).text(VALUE);
    """)

FAST_MUIX_PASSING = textwrap.dedent("""\
    import { BarChart } from "@mui/x-charts/BarChart";
    import Box from "@mui/material/Box";
    import Typography from "@mui/material/Typography";

    const t = window.ANYPLOT_TOKENS;

    const CATEGORY = "Quarter"; // role: category
    const GROUP = "Product line"; // role: group
    const VALUE = "Sales (thousand USD)"; // role: value

    // Data: replace this block with your own records
    const data = [
      { [CATEGORY]: "Q1", [GROUP]: "Electronics", [VALUE]: 245 },
      { [CATEGORY]: "Q2", [GROUP]: "Electronics", [VALUE]: 312 },
      { [CATEGORY]: "Q3", [GROUP]: "Electronics", [VALUE]: 287 },
      { [CATEGORY]: "Q4", [GROUP]: "Electronics", [VALUE]: 425 },
      { [CATEGORY]: "Q1", [GROUP]: "Clothing", [VALUE]: 178 },
      { [CATEGORY]: "Q2", [GROUP]: "Clothing", [VALUE]: 195 },
      { [CATEGORY]: "Q3", [GROUP]: "Clothing", [VALUE]: 285 },
      { [CATEGORY]: "Q4", [GROUP]: "Clothing", [VALUE]: 310 },
      { [CATEGORY]: "Q1", [GROUP]: "Home", [VALUE]: 125 },
      { [CATEGORY]: "Q2", [GROUP]: "Home", [VALUE]: 210 },
      { [CATEGORY]: "Q3", [GROUP]: "Home", [VALUE]: 195 },
      { [CATEGORY]: "Q4", [GROUP]: "Home", [VALUE]: 165 },
    ];

    // Plot: reads only data and the constants above
    const valid = data.filter((d) => d[CATEGORY] !== null && d[GROUP] !== null);
    const categories = [...new Set(valid.map((d) => String(d[CATEGORY])))];
    const groups = [...new Set(valid.map((d) => String(d[GROUP])))];
    const series = groups.map((grp, idx) => ({
      id: `grp-${idx}`,
      label: grp,
      color: t.palette[idx % t.palette.length],
      data: categories.map((cat) => {
        const hit = valid.find((row) => row[CATEGORY] === cat && row[GROUP] === grp);
        const raw = hit ? hit[VALUE] : null;
        return typeof raw === "number" && Number.isFinite(raw) ? raw : null;
      }),
    }));

    export default function Chart() {
      const { width, height } = window.ANYPLOT_SIZE;
      return (
        <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
          <Typography sx={{ fontSize: 20, color: t.ink, px: 3, pt: 1 }}>
            bar-grouped · javascript · muix · anyplot.ai
          </Typography>
          <BarChart
            width={width}
            height={height - 48}
            skipAnimation
            xAxis={[{ scaleType: "band", data: categories, label: CATEGORY }]}
            yAxis={[{ label: VALUE }]}
            series={series}
          />
        </Box>
      );
    }
    """)


@functools.lru_cache(maxsize=1)
def _has_node_and_chromium() -> bool:
    node = shutil.which("node")
    if node is None or not (REPO_ROOT / "node_modules").exists():
        return False
    check_js = (
        "import('playwright').then(async ({ chromium }) => {"
        " const fs = await import('node:fs');"
        " process.exit(fs.existsSync(chromium.executablePath()) ? 0 : 1);"
        "}).catch(() => process.exit(1));"
    )
    try:
        proc = subprocess.run([node, "-e", check_js], cwd=REPO_ROOT, capture_output=True, timeout=15)
    except OSError, subprocess.TimeoutExpired:
        return False
    return proc.returncode == 0


def _skip_node(require_env: str | None) -> bool:
    """Whether execution tests should skip: never when `ANYPLOT_REQUIRE_NODE=1`."""
    if require_env == "1":
        return False
    return not _has_node_and_chromium()


needs_node = pytest.mark.skipif(
    _skip_node(os.environ.get("ANYPLOT_REQUIRE_NODE")), reason="needs node and Playwright chromium"
)


def _catalogue(
    root: Path,
    source: str,
    *,
    library: str = "d3",
    ext: str | None = None,
    spec_id: str = "bar-grouped",
    spec_text: str = SPEC,
) -> Path:
    suffix = ext if ext is not None else (".tsx" if library == "muix" else ".js")
    spec_dir = root / "plots" / spec_id
    impl = spec_dir / "implementations" / "javascript" / f"{library}{suffix}"
    impl.parent.mkdir(parents=True, exist_ok=True)
    (spec_dir / "specification.md").write_text(spec_text, encoding="utf-8")
    impl.write_text(source, encoding="utf-8")
    return impl


def _result(smoke: SmokeRun, name: str) -> dict[str, object]:
    (found,) = [item for item in smoke.results if item["name"] == name]
    return found


def _processes_naming(path: Path) -> list[int]:
    """The PIDs whose command line or working directory is inside `path`: a child the harness failed to kill."""
    proc_root = Path("/proc")
    if not proc_root.is_dir():
        return []
    resolved = path.resolve()
    needle = str(resolved).encode()
    found: list[int] = []
    for entry in proc_root.iterdir():
        if not entry.name.isdigit():
            continue
        matched = False
        try:
            cmdline = (entry / "cmdline").read_bytes()
            matched = needle in cmdline
        except OSError:
            pass
        if not matched:
            try:
                cwd = Path(os.readlink(entry / "cwd"))
                matched = cwd.is_relative_to(resolved)
            except OSError:
                pass
        if matched:
            found.append(int(entry.name))
    return found


def _fresh_js_render(source: str, library: str, directory: Path, theme: str = "light") -> bytes:
    directory.mkdir(parents=True, exist_ok=True)
    script = directory / script_name(library)
    script.write_text(source, encoding="utf-8")
    proc = subprocess.run(
        ["node", str(RENDER_SCRIPT), script.name],
        cwd=directory,
        env=js_execution_env(theme, tz=UTC_TZ),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return (directory / f"plot-{theme}.png").read_bytes()


# --- Pure tests (run without Node or Chromium) ------------------------------------------------


class TestRunFormAndConstants:
    def test_probe_script_parses_cleanly_as_javascript(self) -> None:
        assert syntax_problems(Source(PROBE_SCRIPT.read_text(encoding="utf-8"), "javascript").tree) == []

    def test_require_node_switch_disables_skip_even_without_node(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(js_smoke.shutil, "which", lambda _name: None)
        _has_node_and_chromium.cache_clear()
        try:
            assert _skip_node(None) is True
            assert _skip_node("0") is True
            assert _skip_node("1") is False
        finally:
            _has_node_and_chromium.cache_clear()

    def test_script_name_uses_tsx_for_muix_and_js_for_umd_libraries(self) -> None:
        assert script_name("muix") == "muix.tsx"
        for lib in ("chartjs", "d3", "echarts", "highcharts"):
            assert script_name(lib) == f"{lib}.js"

    def test_replace_block_swaps_only_lines_between_strict_markers_in_js_and_tsx(self) -> None:
        rewritten_js = replace_block(FAST_D3_PASSING, LOADER_STATEMENT, library="d3")
        assert "// Data: replace this block with your own records\n" in rewritten_js
        assert f"\n{LOADER_STATEMENT}\n\n// Plot: reads only data and the constants above\n" in rewritten_js
        assert "Electronics" not in rewritten_js
        assert 'const CATEGORY = "Quarter"; // role: category' in rewritten_js
        assert syntax_problems(Source(rewritten_js, "javascript").tree) == []

        rewritten_tsx = replace_block(FAST_MUIX_PASSING)
        assert f"\n{LOADER_STATEMENT}\n\n// Plot: reads only data and the constants above\n" in rewritten_tsx
        assert "Electronics" not in rewritten_tsx
        assert "<BarChart" in rewritten_tsx
        assert syntax_problems(Source(rewritten_tsx, "tsx").tree) == []

    @pytest.mark.parametrize(
        ("code", "match"),
        [
            ("const x = 1;\n// Plot\nconst y = 2;\n", "no // Data ... // Plot block"),
            ("// Plot\nconst x = 1;\n// Data\nconst data = [{ a: 1 }];\n", "no // Data ... // Plot block"),
            ("// --- Data ---\nconst data = [{ a: 1 }];\n// Plot\n", "no // Data ... // Plot block"),
            ("const x = (\n", "does not parse"),
        ],
    )
    def test_replace_block_rejects_missing_markers_or_bad_syntax(self, code: str, match: str) -> None:
        with pytest.raises(ValueError, match=match):
            replace_block(code, LOADER_STATEMENT)

    def test_rewrite_columns_renames_single_array_tsx_const_and_extra_constants(self) -> None:
        source = textwrap.dedent("""\
            const TITLE = "Quarter";
            const CATEGORY = 'Quarter'; // role: category
            const SERIES = [ // role: y
              `North`,
              "KeepMe",
            ];
            export const TYPED = ["East", "West"] as const; // role: z
            const HELPER = "Helper col"; // role: extra
            // Data
            const data = [{ Quarter: "Q1" }];
            // Plot
            const label: string = "Quarter";
            """)
        renames = {
            "Quarter": "Column 1 renamed",
            "North": 'Value "1" (k EUR)\u2028',
            "East": "East 2",
            "Helper col": "Column 4 renamed",
        }
        rewritten = rewrite_columns(source, renames, library="muix")
        assert 'const TITLE = "Quarter";' in rewritten
        assert 'const CATEGORY = "Column 1 renamed"; // role: category' in rewritten
        assert '  "Value \\"1\\" (k EUR)\\u2028",' in rewritten
        assert '  "KeepMe",' in rewritten
        assert 'export const TYPED = ["East 2", "West"] as const; // role: z' in rewritten
        assert 'const HELPER = "Column 4 renamed"; // role: extra' in rewritten
        assert 'const label: string = "Quarter";' in rewritten
        assert syntax_problems(Source(rewritten, "tsx").tree) == []
        assert rewrite_columns(source, {}, library="muix") == source
        assert constant_values(rewritten, library="muix") == {
            "category": "Column 1 renamed",
            "y": ['Value "1" (k EUR)\u2028', "KeepMe"],
            "z": ["East 2", "West"],
        }
        dup = 'const A = "First"; // role: x\nconst B = "Second"; // role: x\n'
        assert constant_values(dup) == {"x": "Second"}

    def test_smoke_source_replaces_block_with_window_loader_and_renames_constants(self) -> None:
        roles = parse_roles(["`category` (categorical) - x", "`group` (categorical) - g", "`value` (numeric) - y"])
        df = pd.DataFrame(
            {
                "Quarter": ["Q1", "Q2", "Q1", "Q2"],
                "Product line": ["A", "A", "B", "B"],
                "Sales (thousand USD)": [10.0, 20.0, 15.0, 25.0],
            }
        )
        cols = {"category": "Quarter", "group": "Product line", "value": "Sales (thousand USD)"}
        items = perturbations(df, cols, roles, "table", "group")
        renamed = next(item for item in items if item.name == "renamed")

        for lib, raw, grammar in (("d3", FAST_D3_PASSING, "javascript"), ("muix", FAST_MUIX_PASSING, "tsx")):
            code = smoke_source(raw, renamed, library=lib)
            assert LOADER_STATEMENT in code
            assert "Electronics" not in code
            for old_name, new_name in renamed.renames.items():
                assert f'"{old_name}"' not in code
                assert f'"{new_name}"' in code
            assert syntax_problems(Source(code, grammar).tree) == []


class TestProbeKindsAndChatJsonSerialization:
    def test_read_probe_maps_all_js_kinds_to_perturbation_dtypes_and_round_trips_typed_json(
        self, tmp_path: Path
    ) -> None:
        probe_path = tmp_path / PROBE_FILE
        probe_path.write_text(
            json.dumps(
                {
                    "status": "pass",
                    "schema": [
                        {"name": "txt", "kind": "string", "nullable": False},
                        {"name": "num_text", "kind": "string", "nullable": True},
                        {"name": "all_null", "kind": "null", "nullable": True},
                        {"name": "whole_num", "kind": "number", "nullable": False},
                        {"name": "flt_na", "kind": "number", "nullable": True},
                        {"name": "bool_clean", "kind": "boolean", "nullable": False},
                        {"name": "bool_na", "kind": "boolean", "nullable": True},
                        {"name": "day", "kind": "date", "nullable": False},
                        {"name": "stamp", "kind": "datetime", "nullable": True},
                    ],
                    "rows": [
                        ["NA", "2018", None, 10, 1.5, True, True, "2024-01-01", "2024-01-01T00:00:00.000Z"],
                        ["a\tb\nc", "001", None, 20, None, False, None, "2024-01-02", "2024-01-02T00:00:00.000Z"],
                        ["plain", None, None, 30, 4.25, True, False, "2024-01-06", None],
                    ],
                }
            ),
            encoding="utf-8",
        )
        df, with_time = read_probe(probe_path)
        assert with_time == {"day": False, "stamp": True}
        assert df["txt"].dtype == pd.StringDtype() and df["txt"].tolist() == ["NA", "a\tb\nc", "plain"]
        assert df["num_text"].dtype == pd.StringDtype()
        assert df["num_text"].iloc[0] == "2018" and df["num_text"].iloc[1] == "001" and pd.isna(df["num_text"].iloc[2])
        assert df["all_null"].dtype == pd.StringDtype() and df["all_null"].isna().all()
        # Whole numbers in JS still map to float64 so `missing_number` binds.
        assert df["whole_num"].dtype == np.dtype("float64")
        assert df["flt_na"].dtype == np.dtype("float64") and np.isnan(df["flt_na"].iloc[1])
        assert df["bool_clean"].dtype == np.dtype("bool") and df["bool_clean"].tolist() == [True, False, True]
        assert df["bool_na"].dtype == pd.BooleanDtype() and pd.isna(df["bool_na"].iloc[1])
        assert pd.api.types.is_datetime64_any_dtype(df["day"].dtype) and df["day"].dt.tz is None
        assert pd.api.types.is_datetime64_any_dtype(df["stamp"].dtype) and df["stamp"].dt.tz is not None

        _, kinds = table_csv(df, with_time)
        assert kinds.kinds == {
            "txt": "text",
            "num_text": "text",
            "all_null": "text",
            "whole_num": "number",
            "flt_na": "number",
            "bool_clean": "boolean",
            "bool_na": "boolean",
            "day": "date",
            "stamp": "datetime",
        }
        payload = json.loads(table_json(df, with_time))
        assert payload["columns"] == list(df.columns)
        # Numeric-looking strings stay strings, midnight UTC timestamps keep `.000Z`, missing cells become null.
        assert payload["data"][0] == [
            "NA",
            "2018",
            None,
            10.0,
            1.5,
            True,
            True,
            "2024-01-01",
            "2024-01-01T00:00:00.000Z",
        ]
        assert payload["data"][1][1] == "001"
        assert payload["data"][1][2] is None and payload["data"][1][4] is None and payload["data"][1][6] is None

        # Verify `missing_number` binds on an integer-valued JS number column and `more_rows` keeps `YYYY-MM-DD`
        # even when irregular dates produce a fractional (2.5-day) median gap.
        roles = parse_roles(["`x` (temporal) - day", "`y` (numeric) - whole"])
        sub_df = df[["day", "whole_num"]].copy()
        items = perturbations(sub_df, {"x": "day", "y": "whole_num"}, roles, "table")
        missing_num = next(item for item in items if item.name == "missing_number")
        assert missing_num.advisory is False
        more_rows = next(item for item in items if item.name == "more_rows")
        more_payload = json.loads(table_json(more_rows.df, {"day": False}))
        assert all(isinstance(row[0], str) and len(row[0]) == 10 for row in more_payload["data"])

    @pytest.mark.parametrize(
        ("bad_payload", "match"),
        [
            ({"status": "fail", "error": "bad"}, "did not pass"),
            ({"status": "pass", "schema": "nope", "rows": []}, "malformed probe JSON"),
            ({"status": "pass", "schema": [{"name": "a"}], "rows": []}, "malformed probe schema entry"),
            (
                {
                    "status": "pass",
                    "schema": [{"name": "a", "kind": "number"}, {"name": "a", "kind": "number"}],
                    "rows": [],
                },
                "duplicate column name",
            ),
            ({"status": "pass", "schema": [{"name": "a", "kind": "number"}], "rows": [[1, 2]]}, "expected 1"),
            (
                {"status": "pass", "schema": [{"name": "a", "kind": "symbol"}], "rows": [["x"]]},
                "unknown probe column kind",
            ),
        ],
    )
    def test_read_probe_rejects_malformed_records(
        self, tmp_path: Path, bad_payload: dict[str, object], match: str
    ) -> None:
        probe_path = tmp_path / PROBE_FILE
        probe_path.write_text(json.dumps(bad_payload), encoding="utf-8")
        with pytest.raises(ValueError, match=match):
            read_probe(probe_path)


class TestErrorAndConsoleParsing:
    def test_console_error_detects_nonzero_harness_console_summary(self) -> None:
        assert console_error("") is None
        assert console_error("render: d3 light landscape -> /tmp/plot-light.png\n") is None
        assert console_error("render: 0 console error(s) during render:\n") is None

        single = (
            "\x1b[33mrender: 1 console error(s) during render:\x1b[39m\n"
            '  Error: <path> attribute d: Expected number, "MNaN,10"\n'
            "render: muix light landscape -> /tmp/plot-light.png\n"
        )
        assert console_error(single) == (
            'render: 1 console error(s) during render: Error: <path> attribute d: Expected number, "MNaN,10"'
        )

    def test_js_error_strips_wrapper_ignores_foreign_frames_and_extracts_script_lines(self, tmp_path: Path) -> None:
        script = tmp_path / "muix.tsx"
        script.write_text("const x = 1;\n", encoding="utf-8")

        # Runtime throw in Chromium names `<anonymous>`, `about:blank`, and `render.mjs`: none is `muix.tsx`.
        runtime_stderr = (
            "Error: render: the snippet threw while drawing:\n"
            "TypeError: mi[0].getTime is not a function\n"
            "    at y0 (<anonymous>:47:14185)\n"
            "    at about:blank:12:3\n"
            f"    at main (file://{RENDER_SCRIPT}:2346:13)\n"
        )
        assert js_error(runtime_stderr, script) == ("TypeError: mi[0].getTime is not a function", None)

        # Timestamp text in a plain error message is never mistaken for `file:line`.
        time_stderr = "Error: render: the snippet threw while drawing:\nError: 12:30:00 is outside schedule\n"
        assert js_error(time_stderr, script) == ("Error: 12:30:00 is outside schedule", None)

        # esbuild reports paths relative to REPO_ROOT; `_same_file` resolves them back to `script`.
        rel_to_repo = os.path.relpath(script, REPO_ROOT)
        esbuild_stderr = (
            '✘ [ERROR] Expected ";" but found ")"\n\n'
            f"    {rel_to_repo}:17:9:\n"
            "      17 │ const x = )\n"
            "         ╵          ^\n"
        )
        assert js_error(esbuild_stderr, script) == ('ERROR: Expected ";" but found ")"', 17)

        # `file://` URL naming the script itself is also resolved.
        d3_script = tmp_path / "d3.js"
        d3_script.write_text("const a = 1;\n", encoding="utf-8")
        file_url_stderr = f"ReferenceError: bad is not defined\n    at helper (file://{d3_script}:9:3)\n"
        assert js_error(file_url_stderr, d3_script) == ("ReferenceError: bad is not defined", 9)


class TestRecordsSkipsAndSelfcheckWithoutNode:
    def test_js_execution_env_scrubs_runner_and_sandbox_vars_and_pins_tz_and_utf8(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("GITHUB_TOKEN", "secret")
        monkeypatch.setenv("ACTIONS_RUNTIME_TOKEN", "secret")
        monkeypatch.setenv("PYTHONPATH", "/tmp/evil")
        monkeypatch.setenv("ANYPLOT_SANDBOX", "1")
        monkeypatch.setenv("ANYPLOT_PAGE_ONLY", "1")
        monkeypatch.setenv("ANYPLOT_NO_HTML", "1")
        monkeypatch.setenv("ANYPLOT_DATA_JSON", "/tmp/stale.json")
        monkeypatch.setenv("ANYPLOT_FIGURE_PACKAGE", "/tmp/plotly")
        monkeypatch.setenv("LANG", "C")
        monkeypatch.setenv("LC_ALL", "C")

        data_file = tmp_path / "data.json"
        env = js_execution_env("dark", tz=SECOND_TZ, data_json=data_file)
        for dropped in (
            "GITHUB_TOKEN",
            "ACTIONS_RUNTIME_TOKEN",
            "PYTHONPATH",
            "ANYPLOT_SANDBOX",
            "ANYPLOT_PAGE_ONLY",
            "ANYPLOT_NO_HTML",
            "ANYPLOT_FIGURE_PACKAGE",
        ):
            assert dropped not in env
        assert env["ANYPLOT_THEME"] == "dark"
        assert env["TZ"] == SECOND_TZ
        assert (env["LANG"], env["LC_ALL"]) == ("C.UTF-8", "C.UTF-8")
        assert env["ANYPLOT_DATA_JSON"] == str(data_file.resolve())
        assert "ANYPLOT_DATA_JSON" not in js_execution_env("light")

    def test_record_keys_and_code_sha256_language_match_contract(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        seen_languages: list[str | None] = []
        real_hash = code_sha256

        def spy_hash(text: str, language: str | None = None) -> str:
            seen_languages.append(language)
            return real_hash(text, language)

        monkeypatch.setattr(js_smoke, "code_sha256", spy_hash)
        impl = _catalogue(tmp_path, FAST_D3_PASSING, library="d3", spec_id="choropleth-basic")
        smoke = run(impl, themes=LIGHT)
        record = smoke.to_dict()

        py_keys = set(CoreSmokeRun(impl, "matplotlib", LIGHT).to_dict())
        assert set(record) == py_keys
        assert record["v"] == 1
        assert record["tool"] == TOOL_RUN
        assert record["checker_version"] == JAVASCRIPT_CHECKER_VERSION
        assert (record["language"], record["library"]) == ("javascript", "d3")
        assert record["code_sha256"] == real_hash(FAST_D3_PASSING, "javascript")
        assert seen_languages == ["javascript"]
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "shape:excluded", 0)
        assert JAVASCRIPT_CHECKER_VERSION >= 1 and CHECKER_VERSION >= 1

    @pytest.mark.parametrize(
        ("spec_id", "why"), [("maze-circular", "shape:generated"), ("choropleth-basic", "shape:excluded")]
    )
    def test_generated_and_excluded_shapes_skip_without_node(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, spec_id: str, why: str
    ) -> None:
        monkeypatch.setattr(js_smoke.shutil, "which", lambda _name: None)
        impl = _catalogue(tmp_path, FAST_MUIX_PASSING, library="muix", spec_id=spec_id)
        smoke = run(impl, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.sample, smoke.exit_code()) == ("skipped", why, None, 0)

    def test_network_shape_no_block_and_static_failed_skip_without_node(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(js_smoke.shutil, "which", lambda _name: None)

        no_block = FAST_D3_PASSING.replace("// Data:", "// --- Data ---")
        smoke_nb = run(_catalogue(tmp_path / "nb", no_block), themes=LIGHT)
        assert (smoke_nb.status, smoke_nb.why, smoke_nb.exit_code()) == ("skipped", "no_block", 0)

        bad_palette = FAST_D3_PASSING.replace("t.palette[i % t.palette.length]", '"#123456"')
        smoke_sf = run(_catalogue(tmp_path / "sf", bad_palette), themes=LIGHT, skip_if_static_fails=True)
        assert (smoke_sf.status, smoke_sf.why, smoke_sf.exit_code()) == ("skipped", "static_failed", 0)
        assert smoke_sf.to_dict()["static_status"] == "fail"

        impl_net = _catalogue(tmp_path / "net", FAST_D3_PASSING)
        monkeypatch.setattr(js_smoke, "spec_context", lambda *_args, **_kwargs: ("net-spec", [], "network"))
        smoke_net = run(impl_net, themes=LIGHT)
        assert (smoke_net.status, smoke_net.why, smoke_net.sample, smoke_net.exit_code()) == (
            "skipped",
            "shape:network",
            None,
            0,
        )

    @pytest.mark.parametrize("filename", ["matplotlib.py", "ggplot2.R", "makie.jl"])
    def test_non_javascript_library_skips_with_not_javascript(self, tmp_path: Path, filename: str) -> None:
        other = tmp_path / filename
        other.write_text("# foreign implementation\n", encoding="utf-8")
        smoke = run(other, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "not_javascript", 0)

    @pytest.mark.parametrize(
        ("file_name", "library", "node_bin", "hide_default_node", "message"),
        [
            ("missing.js", "d3", None, False, "cannot read the source"),
            ("plot.js", None, None, False, "pass --library"),
            ("muix.js", None, None, False, "pass --library"),
            ("plot.js", "excel", None, False, "unknown library"),
            ("d3.js", "d3", "/nonexistent/node", False, "no Node.js executable"),
            ("d3.js", "d3", None, True, "no Node.js executable"),
        ],
    )
    def test_runner_errors_exit_with_code_2(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        file_name: str,
        library: str | None,
        node_bin: str | None,
        hide_default_node: bool,
        message: str,
    ) -> None:
        if hide_default_node:
            monkeypatch.setattr(js_smoke.shutil, "which", lambda _name: None)
        spec = _catalogue(tmp_path, FAST_D3_PASSING).parents[2] / "specification.md"
        source = tmp_path / file_name
        if file_name != "missing.js":
            source.write_text(FAST_D3_PASSING, encoding="utf-8")
        smoke = run(source, spec_path=spec, library=library, node=node_bin, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "runner_error", 2)
        assert message in str(smoke.error)

    @pytest.mark.parametrize("themes", [(), ("light", "sepia")])
    def test_no_theme_or_unknown_theme_is_a_runner_error_never_a_pass(
        self, tmp_path: Path, themes: tuple[str, ...]
    ) -> None:
        impl = _catalogue(tmp_path, FAST_D3_PASSING)
        smoke = run(impl, themes=themes)
        assert (smoke.status, smoke.why, smoke.exit_code(), smoke.results) == ("skipped", "runner_error", 2, [])
        record = pair(impl, impl, tmp_path / "pair", themes=themes)
        assert record["status"] == "error" and "nonempty subset" in str(record["new"])

    def test_probe_exit_without_an_outcome_file_is_a_runner_error(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """A missing package fails the probe's imports with exit 1 and no outcome file: the runner's fault, not the chart's."""
        impl = _catalogue(tmp_path, FAST_D3_PASSING)
        monkeypatch.setattr(js_smoke.shutil, "which", lambda _name: "/usr/bin/node")
        monkeypatch.setattr(
            js_smoke,
            "execute",
            lambda *_args, **_kwargs: Execution(
                returncode=1, stderr="Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'playwright'", seconds=0.1
            ),
        )
        smoke = run(impl)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "runner_error", 2)
        assert "Cannot find package" in str(smoke.error)

    @pytest.mark.parametrize("unfinished", ["utc", "ny"])
    def test_zone_render_that_did_not_finish_fails_without_an_error_text(self, unfinished: str) -> None:
        utc = js_smoke._ZoneTask(tz="UTC", slug="zone-utc", passed=unfinished != "utc")
        ny = js_smoke._ZoneTask(tz="America/New_York", slug="zone-ny", passed=unfinished != "ny")
        result = js_smoke._zone_result(utc, ny, rows=3, source=None)
        assert result["status"] == "fail"
        assert "did not finish" in str(result["error"])

    def test_zone_binds_and_advisory_missing_nullable_stays_separate_in_summary_and_record(
        self, tmp_path: Path
    ) -> None:
        impl = _catalogue(tmp_path, FAST_D3_PASSING)
        smoke = SmokeRun(
            impl,
            "d3",
            LIGHT,
            spec_id="bar-grouped",
            source=FAST_D3_PASSING,
            results=[
                {
                    "name": "renamed",
                    "description": "renamed",
                    "advisory": False,
                    "status": "pass",
                    "rows": 12,
                    "theme": None,
                    "error": None,
                    "line": None,
                    "code": None,
                    "canvas": {"light": "3200x1800"},
                    "stale_labels": [],
                    "seconds": 0.6,
                    "peak_mb": 190,
                },
                {
                    "name": "missing_nullable",
                    "description": "advisory missing",
                    "advisory": True,
                    "status": "fail",
                    "rows": 12,
                    "theme": "light",
                    "error": "TypeError: Cannot read properties of null",
                    "line": None,
                    "code": None,
                    "canvas": None,
                    "stale_labels": [],
                    "seconds": 0.5,
                    "peak_mb": 185,
                },
                {
                    "name": ZONE_NAME,
                    "description": "zone check",
                    "advisory": False,
                    "status": "pass",
                    "rows": 12,
                    "theme": None,
                    "error": None,
                    "line": None,
                    "code": None,
                    "canvas": {"light": "3200x1800"},
                    "stale_labels": [],
                    "seconds": 1.1,
                    "peak_mb": 195,
                },
            ],
        )
        smoke.status, smoke.why = ("fail", "perturbation_failed") if smoke.failed else ("pass", "-")
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("pass", "-", 0)
        assert (smoke.failed, smoke.advisory_failed) == ([], ["missing_nullable"])
        summary_text = "\n".join(smoke.summary())
        assert "zone               pass" in summary_text
        assert "missing_nullable   fail (advisory)" in summary_text

    def test_pair_rejects_non_js_library_and_missing_node(self, tmp_path: Path) -> None:
        non_js = pair(tmp_path / "matplotlib.py", tmp_path / "prev.py", tmp_path / "out", themes=LIGHT)
        assert (non_js["tool"], non_js["status"], non_js["why"], pair_exit_code(non_js)) == (
            TOOL_PAIR,
            "error",
            "new_render_failed",
            2,
        )
        no_bin = pair(
            tmp_path / "d3.js", tmp_path / "prev.js", tmp_path / "out2", themes=LIGHT, node="/nonexistent/node"
        )
        assert (no_bin["status"], pair_exit_code(no_bin)) == ("error", 2)

    def test_selfcheck_logs_attempts_and_exit_codes_without_node(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        seen_languages: list[str | None] = []
        real_hash = code_sha256

        def spy_hash(text: str, language: str | None = None) -> str:
            seen_languages.append(language)
            return real_hash(text, language)

        monkeypatch.setattr(js_smoke, "code_sha256", spy_hash)
        impl = _catalogue(tmp_path, FAST_MUIX_PASSING, library="muix")
        log = tmp_path / "log.jsonl"
        static_out = tmp_path / "static.json"
        smoke_out = tmp_path / "smoke.json"
        passing = SmokeRun(impl, "muix", LIGHT, spec_id="bar-grouped", source=FAST_MUIX_PASSING, status="pass", why="-")

        code, lines = selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: passing)
        assert code == 0 and lines[-1] == "selfcheck attempt 1: pass"
        assert "javascript" in seen_languages
        entry = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
        assert (entry["attempt"], entry["static"], entry["smoke"], entry["smoke_why"]) == (1, "pass", "pass", "-")
        assert json.loads(static_out.read_text(encoding="utf-8"))["version"] == JAVASCRIPT_CHECKER_VERSION
        assert json.loads(smoke_out.read_text(encoding="utf-8"))["checker_version"] == JAVASCRIPT_CHECKER_VERSION

        skipped_shape = SmokeRun(impl, "muix", LIGHT, status="skipped", why="shape:generated")
        assert (
            selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: skipped_shape)[0] == 0
        )

        skipped_block = SmokeRun(impl, "muix", LIGHT, status="skipped", why="no_block")
        assert (
            selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: skipped_block)[0] == 1
        )

        err_run = SmokeRun(impl, "muix", LIGHT, status="skipped", why="runner_error")
        assert selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: err_run)[0] == 2

        assert selfcheck(tmp_path / "unknown.js", log=log)[0] == 2

    def test_cli_writes_json_and_returns_expected_exit_codes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        out = tmp_path / "out" / "smoke.json"
        excluded = _catalogue(tmp_path, FAST_D3_PASSING, spec_id="choropleth-basic")
        assert main(["run", str(excluded), "--themes", "light,dark", "--workers", "2", "--out", str(out)]) == 0
        payload = json.loads(out.read_text(encoding="utf-8"))
        assert (payload["status"], payload["why"], payload["language"]) == ("skipped", "shape:excluded", "javascript")
        assert payload["themes"] == ["light", "dark"]
        assert "skipped (shape:excluded)" in capsys.readouterr().out

        assert main(["run", str(tmp_path / "missing.js"), "--library", "d3", "--out", str(out)]) == 2
        assert json.loads(out.read_text(encoding="utf-8"))["why"] == "runner_error"

        with pytest.raises(SystemExit) as bad_theme_exc:
            main(["run", str(excluded), "--themes", "sepia"])
        assert bad_theme_exc.value.code == 2
        capsys.readouterr()

        pair_out = tmp_path / "out" / "pair.json"
        monkeypatch.setattr(
            js_smoke,
            "pair",
            lambda *_a, **_kw: {
                "v": 1,
                "tool": TOOL_PAIR,
                "library": "d3",
                "themes": ["light"],
                "new": {"code_sha256": "a", "renders": {"light": {"status": "ok"}}, "error": None, "line": None},
                "prev": {"code_sha256": "a", "renders": {"light": {"status": "ok"}}, "error": None, "line": None},
                "identity": {"light": {"passed": True, "fraction": 0.0, "same_size": True}},
                "status": "identical",
                "why": "-",
            },
        )
        assert (
            main(
                [
                    "pair",
                    "--new",
                    str(excluded),
                    "--prev",
                    str(excluded),
                    "--out-dir",
                    str(tmp_path / "pair_dir"),
                    "--themes",
                    "light",
                    "--out",
                    str(pair_out),
                ]
            )
            == 0
        )
        assert json.loads(pair_out.read_text(encoding="utf-8"))["status"] == "identical"
        assert "identical (-)" in capsys.readouterr().out

        impl = _catalogue(tmp_path / "sc", FAST_MUIX_PASSING, library="muix")
        monkeypatch.setattr(
            js_smoke,
            "run",
            lambda path: SmokeRun(
                path, "muix", LIGHT, spec_id="bar-grouped", source=FAST_MUIX_PASSING, status="pass", why="-"
            ),
        )
        assert (
            main(
                [
                    "selfcheck",
                    str(impl),
                    "--log",
                    str(tmp_path / "sc" / "log.jsonl"),
                    "--static-out",
                    str(tmp_path / "sc" / "static.json"),
                    "--smoke-out",
                    str(tmp_path / "sc" / "smoke.json"),
                ]
            )
            == 0
        )
        assert "selfcheck attempt 1: pass" in capsys.readouterr().out


# --- Execution tests (skip without Node/Chromium unless ANYPLOT_REQUIRE_NODE=1) ---------------


class TestExecutionWithNode:
    @needs_node
    def test_typed_d3_probe_and_perturbations_round_trip_under_c_locale(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("LANG", "C")
        monkeypatch.setenv("LC_ALL", "C")
        impl = _catalogue(tmp_path, TYPED_D3_PASSING, library="d3", spec_id="typed-table", spec_text=TYPED_SPEC)
        monkeypatch.chdir(tmp_path)
        keep_dir = Path("kept_rel")
        smoke = run(impl, themes=LIGHT, workers=4, keep=keep_dir)
        record = smoke.to_dict()
        assert record["static_status"] == "pass"
        assert (smoke.status, smoke.why, smoke.exit_code(), smoke.failed) == ("pass", "-", 0, [])
        assert record["sample"] == {
            "status": "pass",
            "rows": 6,
            "columns": {
                "category": "Category",
                "code": "FiscalYear",
                "group": "Group",
                "value": "Temperature (°C)",
                "active": "Active",
                "day": "Day",
                "stamp": "Stamp",
            },
            "error": None,
            "line": None,
        }
        names = [str(r["name"]) for r in smoke.results]
        for expected_name in ("renamed", "scaled", "missing_number", "missing_nullable", ZONE_NAME):
            assert expected_name in names
        assert _result(smoke, "renamed")["canvas"] == {"light": "3200x1800"}
        assert _result(smoke, ZONE_NAME)["status"] == "pass"

        kept_scripts = list((tmp_path / keep_dir).glob("*-renamed-light/d3.js"))
        assert len(kept_scripts) == 1
        kept_code = kept_scripts[0].read_text(encoding="utf-8")
        assert LOADER_STATEMENT in kept_code
        assert "[CATEGORY]:" not in kept_code
        kept_data = json.loads((kept_scripts[0].parent / "data.json").read_text(encoding="utf-8"))
        assert len(kept_data["columns"]) == 8 and len(kept_data["data"]) == 6

    @needs_node
    def test_muix_tsx_smoke_run_selfcheck_and_pair_pass(self, tmp_path: Path) -> None:
        impl = _catalogue(tmp_path, FAST_MUIX_PASSING, library="muix")
        code, lines = selfcheck(
            impl,
            log=tmp_path / "selfcheck.jsonl",
            static_out=tmp_path / "static.json",
            smoke_out=tmp_path / "smoke.json",
            runner=lambda path: run(path, themes=("light", "dark"), workers=4),
        )
        assert code == 0, "\n".join(lines)
        smoke_payload = json.loads((tmp_path / "smoke.json").read_text(encoding="utf-8"))
        assert (smoke_payload["status"], smoke_payload["why"], smoke_payload["failed"]) == ("pass", "-", [])
        assert any(r["name"] == ZONE_NAME and r["status"] == "pass" for r in smoke_payload["results"])

        # `pair` on identical, dark-different, and failing MUI X TSX sources, plus byte identity to `render.mjs`.
        fresh_light = _fresh_js_render(FAST_MUIX_PASSING, "muix", tmp_path / "fresh_muix", "light")
        same = pair(impl, impl, tmp_path / "pair_same", themes=("light", "dark"))
        assert (same["status"], same["why"], pair_exit_code(same)) == ("identical", "-", 0)
        assert (tmp_path / "pair_same" / "new" / "plot-light.png").read_bytes() == fresh_light

        dark_changed = tmp_path / "dark_mod" / "muix.tsx"
        dark_changed.parent.mkdir()
        dark_changed.write_text(
            FAST_MUIX_PASSING.replace(
                "bgcolor: t.pageBg", 'bgcolor: window.ANYPLOT_THEME === "dark" ? "#002244" : t.pageBg'
            ),
            encoding="utf-8",
        )
        diff_rec = pair(dark_changed, impl, tmp_path / "pair_diff", themes=("light", "dark"))
        assert (diff_rec["status"], diff_rec["why"], pair_exit_code(diff_rec)) == ("different", "identity_dark", 1)

        broken = tmp_path / "broken" / "muix.tsx"
        broken.parent.mkdir()
        broken.write_text(
            'export default function Chart() { throw new Error("broken predecessor"); }\n', encoding="utf-8"
        )
        err_rec = pair(impl, broken, tmp_path / "pair_err", themes=LIGHT)
        assert (err_rec["status"], err_rec["why"], pair_exit_code(err_rec)) == ("error", "prev_render_failed", 2)

    @needs_node
    @pytest.mark.parametrize(
        ("bad_block", "expected"),
        [
            (
                'const data = [{ [CATEGORY]: new Date("2024-01-01T00:00:00Z"), [GROUP]: "A", [VALUE]: 1 }];',
                "Date object",
            ),
            ('const data = [{ [CATEGORY]: "Q1", [GROUP]: "A", [VALUE]: NaN }];', "NaN"),
            ('const data = [{ [CATEGORY]: "Q1", [GROUP]: "A", [VALUE]: Infinity }];', "Infinity"),
            ('const data = [{ [CATEGORY]: "Q1", [GROUP]: undefined, [VALUE]: 1 }];', "undefined"),
            (
                'const data = [{ [CATEGORY]: "Q1", [GROUP]: "A", [VALUE]: 1 }, { [CATEGORY]: "Q2", [GROUP]: "A" }];',
                'missing key "Sales (thousand USD)"',
            ),
            (
                'const data = [{ [CATEGORY]: "Q1", [GROUP]: "A" }, { [CATEGORY]: "Q2", [GROUP]: "A", [VALUE]: 2 }];',
                'data[0] is missing key "Sales (thousand USD)"',
            ),
            ('const data = [{ [CATEGORY]: "", [GROUP]: "A", [VALUE]: 1 }];', 'is ""'),
            ('const data = [{ [CATEGORY]: { nested: 1 }, [GROUP]: "A", [VALUE]: 1 }];', "not a scalar"),
            (
                'const data = [{ [CATEGORY]: "Q1", [GROUP]: "A", [VALUE]: 1 }, { [CATEGORY]: 2, [GROUP]: "A", [VALUE]: 3 }];',
                "mixes string and number",
            ),
            ("const other = [{ a: 1 }];", "binds no data"),
            ("const data = 42;", "not an Array"),
            ("const data = [];", "0 rows"),
        ],
    )
    def test_probe_rejects_bad_cell_kinds_and_row_shapes(self, tmp_path: Path, bad_block: str, expected: str) -> None:
        source = replace_block(FAST_D3_PASSING, bad_block, library="d3")
        smoke = run(_catalogue(tmp_path, source, library="d3"), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.results, smoke.exit_code()) == ("fail", "sample_failed", [], 1)
        assert smoke.sample is not None and smoke.sample["status"] == "fail"
        assert expected in str(smoke.sample["error"])

    @needs_node
    def test_probe_reports_exact_throwing_line_for_js_and_tsx_data_blocks(self, tmp_path: Path) -> None:
        js_throw = replace_block(
            FAST_D3_PASSING,
            'const failNow = () => {\n  throw new Error("broken d3 sample");\n};\nconst data = failNow();',
            library="d3",
        )
        js_expected = next(idx for idx, line in enumerate(js_throw.splitlines(), start=1) if "broken d3 sample" in line)
        js_res = run(_catalogue(tmp_path / "js", js_throw, library="d3"), themes=LIGHT)
        assert (js_res.status, js_res.why, js_res.exit_code()) == ("fail", "sample_failed", 1)
        assert js_res.sample is not None
        assert "broken d3 sample" in str(js_res.sample["error"])
        assert js_res.sample["line"] == js_expected

        tsx_throw = replace_block(
            FAST_MUIX_PASSING,
            'const failTsx = (): never => {\n  throw new Error("broken muix sample");\n};\nconst data = failTsx();',
            library="muix",
        )
        tsx_expected = next(
            idx for idx, line in enumerate(tsx_throw.splitlines(), start=1) if "broken muix sample" in line
        )
        tsx_res = run(_catalogue(tmp_path / "tsx", tsx_throw, library="muix"), themes=LIGHT)
        assert (tsx_res.status, tsx_res.why, tsx_res.exit_code()) == ("fail", "sample_failed", 1)
        assert tsx_res.sample is not None
        assert "broken muix sample" in str(tsx_res.sample["error"])
        assert tsx_res.sample["line"] == tsx_expected

    @needs_node
    def test_draws_nothing_visible_with_console_error_fails_even_when_render_exits_zero(self, tmp_path: Path) -> None:
        # Mounts an empty 1600x900 <svg> so `render.mjs` exits 0 and writes a 3200x1800 PNG, while logging a console
        # error as `area-basic` does when NaN path data draws nothing visible.
        silent_nan_draw = textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;
            const { width, height } = window.ANYPLOT_SIZE;

            const CATEGORY = "Quarter"; // role: category
            const GROUP = "Product line"; // role: group
            const VALUE = "Sales (thousand USD)"; // role: value

            // Data
            const data = [
              { [CATEGORY]: "Q1", [GROUP]: "Electronics", [VALUE]: 10 },
              { [CATEGORY]: "Q2", [GROUP]: "Clothing", [VALUE]: 20 },
            ];

            // Plot
            const colors = data.map((_, i) => t.palette[i % t.palette.length]);
            void colors;
            const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
            svg.append("path");
            console.error('Error: <path> attribute d: Expected number, "MNaN,NaN"');
            """)
        smoke = run(_catalogue(tmp_path, silent_nan_draw, library="d3"), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        assert "renamed" in smoke.failed
        renamed = _result(smoke, "renamed")
        assert renamed["status"] == "fail"
        assert "console error(s) during render" in str(renamed["error"])

    @needs_node
    def test_zone_render_fails_local_time_date_parsing_and_passes_utc_date_parsing(self, tmp_path: Path) -> None:
        local_date_source = textwrap.dedent("""\
            const t = window.ANYPLOT_TOKENS;
            const { width, height } = window.ANYPLOT_SIZE;

            const DATE = "Date"; // role: x
            const VALUE = "Value"; // role: y

            // Data
            const data = [
              { [DATE]: "2024-07-01", [VALUE]: 10 },
              { [DATE]: "2024-07-02", [VALUE]: 14 },
              { [DATE]: "2024-07-03", [VALUE]: 12 },
              { [DATE]: "2024-07-04", [VALUE]: 18 },
            ];

            // Plot
            const valid = data.filter((d) => d[DATE] !== null && Number.isFinite(d[VALUE]));
            const first = new Date(`${valid[0][DATE]}T00:00:00`);
            const fmt = new Intl.DateTimeFormat("en-US", {
              year: "numeric",
              month: "short",
              day: "numeric",
              hour: "2-digit",
              timeZoneName: "shortOffset",
            });
            const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
            svg.append("rect").attr("width", width).attr("height", height).attr("fill", t.pageBg);
            svg.append("circle").attr("cx", 200).attr("cy", 200).attr("r", 30).attr("fill", t.palette[0]);
            svg
              .append("text")
              .attr("x", 120)
              .attr("y", 120)
              .attr("fill", t.ink)
              .style("font-size", "36px")
              .text(`${VALUE}: ${fmt.format(first)}`);
            """)
        local_smoke = run(
            _catalogue(tmp_path / "local", local_date_source, library="d3", spec_id="line-basic", spec_text=DATE_SPEC),
            themes=LIGHT,
        )
        # Every perturbed table runs under TZ=UTC and passes; only the binding zone check fails.
        assert (local_smoke.status, local_smoke.why, local_smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        assert local_smoke.failed == [ZONE_NAME]
        zone_fail = _result(local_smoke, ZONE_NAME)
        assert zone_fail["status"] == "fail" and zone_fail["advisory"] is False
        assert f"TZ={SECOND_TZ} render differs from TZ={UTC_TZ}" in str(zone_fail["error"])

        utc_date_source = local_date_source.replace(
            "new Date(`${valid[0][DATE]}T00:00:00`)", "new Date(valid[0][DATE])"
        ).replace('timeZoneName: "shortOffset",', 'timeZone: "UTC", timeZoneName: "shortOffset",')
        utc_smoke = run(
            _catalogue(tmp_path / "utc", utc_date_source, library="d3", spec_id="line-basic", spec_text=DATE_SPEC),
            themes=LIGHT,
        )
        assert (utc_smoke.status, utc_smoke.why, utc_smoke.exit_code(), utc_smoke.failed) == ("pass", "-", 0, [])
        assert _result(utc_smoke, ZONE_NAME)["status"] == "pass"

    @needs_node
    def test_hung_render_is_killed_on_timeout_and_subsequent_renders_still_run(self, tmp_path: Path) -> None:
        hang_on_single_group = FAST_D3_PASSING.replace(
            "const groups = [...new Set(present.map((d) => d[GROUP]))];",
            "const groups = [...new Set(present.map((d) => d[GROUP]))];\nif (groups.length === 1) { while (true) {} }",
        )
        keep = tmp_path / "keep_hang"
        # `workers=1` schedules renders sequentially, proving `single_group`'s hang never blocks later renders.
        # The limit holds for the healthy renders too: they take half a second, several on a runner that is busy.
        smoke = run(
            _catalogue(tmp_path, hang_on_single_group, library="d3"), themes=LIGHT, workers=1, timeout=10.0, keep=keep
        )
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        assert smoke.failed == ["single_group"]
        single = _result(smoke, "single_group")
        assert single["status"] == "fail" and "timed out after 10 s" in str(single["error"])
        for later in ("fewer_rows", "more_rows", "scaled", "missing_number", ZONE_NAME):
            assert _result(smoke, later)["status"] == "pass"
            assert _result(smoke, later)["canvas"] == {"light": "3200x1800"}
        leftover = _processes_naming(keep.resolve())
        try:
            assert leftover == []
        finally:
            for pid in leftover:
                kill_group(pid)

    @needs_node
    def test_advisory_missing_nullable_binding_missing_number_dark_theme_and_kept_dir_hygiene(
        self, tmp_path: Path
    ) -> None:
        # 1. `missing_nullable` stays advisory while `missing_number` binds.
        reject_null_cat = FAST_D3_PASSING.replace(
            "const present = data.filter(",
            'if (data.some((d) => d[CATEGORY] === null || d[GROUP] === null)) throw new Error("null category");\n'
            "const present = data.filter(",
        )
        adv_smoke = run(_catalogue(tmp_path / "adv", reject_null_cat, library="d3"), themes=LIGHT)
        assert (adv_smoke.status, adv_smoke.why, adv_smoke.exit_code()) == ("pass", "-", 0)
        assert (adv_smoke.failed, adv_smoke.advisory_failed) == ([], ["missing_nullable"])

        reject_null_num = FAST_D3_PASSING.replace(
            "const present = data.filter(",
            'if (data.some((d) => d[VALUE] === null)) throw new Error("null number");\nconst present = data.filter(',
        )
        num_smoke = run(_catalogue(tmp_path / "num", reject_null_num, library="d3"), themes=LIGHT)
        assert (num_smoke.status, num_smoke.why, num_smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        assert num_smoke.failed == ["missing_number"]

        # 2. Dark-theme failure is reported when running both themes.
        dark_fail = FAST_D3_PASSING.replace(
            "const present = data.filter(",
            'if (window.ANYPLOT_THEME === "dark") throw new Error("dark theme broken");\nconst present = data.filter(',
        )
        dark_smoke = run(_catalogue(tmp_path / "dark", dark_fail, library="d3"), themes=("light", "dark"))
        assert (dark_smoke.status, dark_smoke.why, dark_smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        renamed_dark = _result(dark_smoke, "renamed")
        assert renamed_dark["status"] == "fail" and renamed_dark["theme"] == "dark"
        assert "dark theme broken" in str(renamed_dark["error"])

        # 3. Kept directory unlinks stale PNGs from an earlier passing run.
        keep = tmp_path / "kept_reuse"
        first = run(_catalogue(tmp_path / "k1", FAST_D3_PASSING, library="d3"), themes=LIGHT, keep=keep)
        assert first.status == "pass"
        no_mount = replace_block(
            FAST_D3_PASSING.split("// Plot")[0] + "// Plot\nconst noop = data.length;\nvoid noop;\n",
            'const data = [{ [CATEGORY]: "Q1", [GROUP]: "A", [VALUE]: 10 }];',
            library="d3",
        )
        second = run(_catalogue(tmp_path / "k2", no_mount, library="d3"), themes=LIGHT, keep=keep)
        assert second.status == "fail"
        assert "did not draw into #container" in str(_result(second, "renamed")["error"])

    @needs_node
    def test_non_numeric_matrix_and_no_perturbations_cases(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        matrix_spec = "# heatmap-correlation: Correlation Matrix\n\n## Data\n\n- `correlation_matrix` (matrix) - m\n"
        impl_mat = _catalogue(
            tmp_path / "mat", FAST_D3_PASSING, library="d3", spec_id="heatmap-correlation", spec_text=matrix_spec
        )
        smoke_mat = run(impl_mat, themes=LIGHT)
        assert (smoke_mat.status, smoke_mat.why, smoke_mat.exit_code()) == ("fail", "sample_failed", 1)
        assert smoke_mat.sample is not None and "numeric columns" in str(smoke_mat.sample["error"])

        monkeypatch.setattr(js_smoke, "perturbations", lambda *_args, **_kwargs: [])
        smoke_empty = run(_catalogue(tmp_path / "nop", FAST_D3_PASSING, library="d3"), themes=LIGHT)
        assert (smoke_empty.status, smoke_empty.why, smoke_empty.exit_code()) == (
            "skipped",
            "no_perturbations:table",
            0,
        )
        assert smoke_empty.sample is not None and smoke_empty.sample["status"] == "pass"

    @needs_node
    def test_missing_umd_bundle_in_probe_reports_runner_error_exit_code_2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        empty_modules = tmp_path / "empty_node_modules"
        empty_modules.mkdir()
        monkeypatch.setenv("ANYPLOT_NODE_MODULES", str(empty_modules))
        smoke = run(_catalogue(tmp_path / "bundle", FAST_D3_PASSING, library="d3"), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.sample, smoke.exit_code()) == ("skipped", "runner_error", None, 2)
        assert "bundle missing" in str(smoke.error)


RENDER_SETUP_COPIES = ("DEVICE_SCALE_FACTOR", "ORIENTATIONS", "IMPRINT_PALETTE", "themeTokens", "BUNDLES")
"""The page setup `probe.mjs` copies from `render.mjs`, so a sample sees the page a render sees."""


def _top_level_definition(text: str, name: str) -> str:
    """A column-0 `const NAME` or `function NAME` up to its closing column-0 line, without comments or blanks."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith((f"const {name} =", f"function {name}(")))
    end = start
    if not lines[start].endswith(";"):  # a one-line `const NAME = 2;` ends where it starts
        end = next(i for i in range(start + 1, len(lines)) if lines[i] in ("}", "};", "];"))
    body = "\n".join(lines[start : end + 1])
    return "".join(re.sub(r"//[^\n]*", "", body).split())


class TestProbeCopiesRenderSetup:
    @pytest.mark.parametrize("name", RENDER_SETUP_COPIES)
    def test_probe_copy_matches_render(self, name: str) -> None:
        render = (REPO_ROOT / "automation/js-render/render.mjs").read_text(encoding="utf-8")
        probe = PROBE_SCRIPT.read_text(encoding="utf-8")
        assert _top_level_definition(probe, name) == _top_level_definition(render, name)

    def test_probe_page_takes_render_page_options(self) -> None:
        probe = PROBE_SCRIPT.read_text(encoding="utf-8")
        render = (REPO_ROOT / "automation/js-render/render.mjs").read_text(encoding="utf-8")
        for line in (
            'await page.emulateMedia({ reducedMotion: "reduce", colorScheme: theme });',
            "viewport: { width: css.cssWidth, height: css.cssHeight },",
            "deviceScaleFactor: DEVICE_SCALE_FACTOR,",
            '"--no-sandbox", "--force-color-profile=srgb"',
        ):
            assert line in probe and line in render, line


class TestPoolThreads:
    def test_run_forms_are_built_before_the_pool_and_never_on_its_threads(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """tree-sitter parses (`smoke_source`) on the calling thread; the pool threads only run Node."""
        _guard_parse(monkeypatch)
        real = js_smoke.smoke_source
        monkeypatch.setattr(js_smoke, "execute", lambda *_a, **_k: Execution(returncode=1, stderr="", seconds=0.1))
        df = pd.DataFrame({"Quarter": ["Q1"], "Product line": ["A"], "Sales (thousand USD)": [1.0]})
        item = Perturbation("renamed", "renamed columns", df, {})
        tasks = [js_smoke._Task(1, item, theme) for theme in ("light", "dark")]
        js_smoke._prepare(tasks, FAST_D3_PASSING, "d3", {})
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda t: js_smoke._execute_task(t, FAST_D3_PASSING, "d3", "node", tmp_path, 5.0), tasks))
        expected = real(FAST_D3_PASSING, item, library="d3")
        assert [t.code for t in tasks] == [expected, expected]
        assert (tmp_path / "01-renamed-dark" / script_name("d3")).read_text(encoding="utf-8") == expected
        assert all(t.error for t in tasks)

    @needs_node
    def test_a_whole_run_parses_on_the_calling_thread_only(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _guard_parse(monkeypatch)
        smoke = run(_catalogue(tmp_path, FAST_D3_PASSING), themes=LIGHT, workers=2)
        assert (smoke.status, smoke.failed) == ("pass", [])


def _guard_parse(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every tree-sitter parse off the calling thread fail the test."""
    caller = threading.get_ident()
    real = treesitter.parse

    def guarded(code: str, grammar: treesitter.Grammar) -> Tree:
        assert threading.get_ident() == caller, "tree-sitter parsed on a pool thread"
        return real(code, grammar)

    monkeypatch.setattr(treesitter, "parse", guarded)
