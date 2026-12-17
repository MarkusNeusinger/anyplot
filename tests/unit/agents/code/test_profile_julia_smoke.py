"""Tests for agents/anyplot/code/profiles/julia/smoke.py: Julia perturbation smoke run, pair, and selfcheck."""

from __future__ import annotations

import functools
import json
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from agents.anyplot.code.profiles.julia import smoke as jl_smoke
from agents.anyplot.code.profiles.julia.form import JULIA_CHECKER_VERSION, REPO_ROOT
from agents.anyplot.code.profiles.julia.smoke import (
    ROWS_FILE,
    RUNNER_SCRIPT,
    TOOL_PAIR,
    TOOL_RUN,
    TYPES_FILE,
    Runner,
    RunnerStartupError,
    SmokeRun,
    constant_values,
    julia_error,
    main,
    pair,
    read_probe,
    replace_block,
    rewrite_columns,
    run,
    selfcheck,
    smoke_source,
    table_csv,
)
from agents.anyplot.code.treesitter import Source, syntax_problems
from core.palette import IMPRINT
from core.perturbation import perturbations
from core.smoke_run import SmokeRun as CoreSmokeRun
from core.smoke_run import code_sha256, pair_exit_code
from core.spec_roles import parse_roles


LIGHT = ("light",)

SPEC = """# bar-grouped: Grouped Bar Chart

## Data

- `category` (categorical) - Labels for each group of bars on the x-axis
- `group` (categorical) - The different series being compared
- `value` (numeric) - Heights of the bars

## Notes

- Minimal spec for the Julia smoke-run tests.
"""

TYPED_SPEC = """# typed-table: Typed Table Fixture

## Data

- `category` (categorical) - Category labels
- `group` (categorical) - Series labels
- `value` (numeric) - Continuous measure
- `count` (numeric) - Integer count
- `big` (numeric) - Wide 64-bit integer count
- `active` (categorical) - Boolean flag
- `day` (temporal) - Calendar date
- `stamp` (temporal) - Timestamp
- `zoned` (temporal) - Timestamp with a time zone

## Notes

- Exercises every Julia probe element type through perturbations and CSV.read round-trip.
"""

PALETTE_JL = (
    "const IMPRINT_PALETTE = [\n    "
    + ", ".join(f'colorant"{c}"' for c in IMPRINT[:4])
    + ",\n    "
    + ", ".join(f'colorant"{c}"' for c in IMPRINT[4:])
    + ",\n]\n"
)

FAST_MAKIE_PASSING = (
    textwrap.dedent("""\
        using CairoMakie
        using Colors
        using DataFrames
        import PNGFiles

        const THEME = get(ENV, "ANYPLOT_THEME", "light")
        const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
        """)
    + PALETTE_JL
    + textwrap.dedent("""\
        const CATEGORY = "Quarter"               # role: category
        const GROUP = "Product line"             # role: group
        const VALUE = "Sales (thousand USD)"     # role: value

        # Data: replace this block with your own table
        df = DataFrame(
            CATEGORY => repeat(["Q1", "Q2", "Q3", "Q4"], 3),
            GROUP => repeat(["Electronics", "Clothing", "Home"]; inner = 4),
            VALUE => [245.5, 312.0, 287.25, 425.0, 178.0, 195.5, 285.0, 310.0, 125.0, 210.0, 195.0, 165.0],
        )

        # Plot: reads only df and the constants above
        vals = df[!, VALUE]
        cats = df[!, CATEGORY]
        grps = df[!, GROUP]
        @assert nrow(df) >= 1
        @assert eltype(vals) <: Union{Missing, Real}
        @assert length(cats) == nrow(df) && length(grps) == nrow(df)
        canvas = fill(PAGE_BG, 1800, 3200)
        canvas[1, 1] = IMPRINT_PALETTE[1]
        PNGFiles.save("plot-$(THEME).png", canvas)
        """)
)

TYPED_MAKIE_PASSING = (
    textwrap.dedent("""\
        using CairoMakie
        using Colors
        using DataFrames
        using Dates
        using TimeZones
        import PNGFiles

        const THEME = get(ENV, "ANYPLOT_THEME", "light")
        const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
        """)
    + PALETTE_JL
    + textwrap.dedent("""\
        const CATEGORY = "Category"              # role: category
        const GROUP = "Group"                    # role: group
        const VALUE = "Temperature (°C)"         # role: value
        const COUNT = "Count"                    # role: count
        const BIG = "BigCount"                   # role: big
        const ACTIVE = "Active"                  # role: active
        const DAY = "Day"                        # role: day
        const STAMP = "Stamp"                    # role: stamp
        const ZONED = "Zoned"                    # role: zoned
        const NOTE = "ExtraNote"                 # role: extra

        # Data: replace this block with your own table
        df = DataFrame(
            CATEGORY => ["Q1", "Q2", "Q1", "Q2", "Q1", "Q2"],
            GROUP => ["North", "North", "South", "South", "West", "West"],
            VALUE => [10.5, 20.25, 15.0, 30.75, 12.0, 18.5],
            COUNT => [1, 2, 3, 4, 5, 6],
            BIG => Int64[3_000_000_000, 3_000_000_010, 3_000_000_020, 3_000_000_030, 3_000_000_040, 3_000_000_050],
            ACTIVE => [true, false, true, false, true, false],
            DAY => Date.(["2024-01-01", "2024-01-01", "2024-01-02", "2024-01-04", "2024-01-07", "2024-01-10"]),
            STAMP => DateTime.(
                [
                    "2024-01-01T00:00:00",
                    "2024-01-02T00:00:00",
                    "2024-01-03T00:00:00",
                    "2024-01-04T00:00:00",
                    "2024-01-05T00:00:00",
                    "2024-01-06T00:00:00",
                ]
            ),
            ZONED => ZonedDateTime.(DateTime(2024, 1, 1, 9) .+ Hour.(0:5), tz"Europe/Zurich"),
            NOTE => Union{Missing, String}["alpha", missing, "NA", "beta", "gamma", "delta"],
        )

        # Plot: verify every round-tripped column type and draw on the canvas
        @assert Base.nonmissingtype(eltype(df[!, CATEGORY])) <: AbstractString
        @assert Base.nonmissingtype(eltype(df[!, GROUP])) <: AbstractString
        @assert Base.nonmissingtype(eltype(df[!, VALUE])) <: AbstractFloat
        @assert Base.nonmissingtype(eltype(df[!, COUNT])) <: Real
        @assert Base.nonmissingtype(eltype(df[!, BIG])) <: Real
        @assert Base.nonmissingtype(eltype(df[!, ACTIVE])) <: Bool
        @assert Base.nonmissingtype(eltype(df[!, DAY])) <: Date
        @assert Base.nonmissingtype(eltype(df[!, STAMP])) <: DateTime
        @assert Base.nonmissingtype(eltype(df[!, ZONED])) <: DateTime
        @assert Base.nonmissingtype(eltype(df[!, NOTE])) <: AbstractString
        canvas = fill(PAGE_BG, 1800, 3200)
        PNGFiles.save("plot-$(THEME).png", canvas)
        """)
)


@functools.lru_cache(maxsize=1)
def _has_julia() -> bool:
    executable = shutil.which("julia")
    if executable is None or not (REPO_ROOT / "Project.toml").is_file():
        return False
    try:
        proc = subprocess.run(
            [
                executable,
                "--startup-file=no",
                f"--project={REPO_ROOT}",
                "-e",
                "import CairoMakie, CSV, DataFrames, Dates, TimeZones",
            ],
            capture_output=True,
            timeout=45,
        )
    except OSError, subprocess.TimeoutExpired:
        return False
    return proc.returncode == 0


def _skip_julia(require_env: str | None) -> bool:
    """Whether execution tests should skip: never when `ANYPLOT_REQUIRE_JULIA=1`."""
    if require_env == "1":
        return False
    return not _has_julia()


JULIA_REQUIRED = os.environ.get("ANYPLOT_REQUIRE_JULIA") == "1"
needs_julia = pytest.mark.skipif(_skip_julia(os.environ.get("ANYPLOT_REQUIRE_JULIA")), reason="needs julia 1.13")


def _catalogue(
    root: Path,
    source: str,
    *,
    library: str = "makie",
    ext: str = ".jl",
    spec_id: str = "bar-grouped",
    spec_text: str = SPEC,
) -> Path:
    spec_dir = root / "plots" / spec_id
    impl = spec_dir / "implementations" / "julia" / f"{library}{ext}"
    impl.parent.mkdir(parents=True, exist_ok=True)
    (spec_dir / "specification.md").write_text(spec_text, encoding="utf-8")
    impl.write_text(source, encoding="utf-8")
    return impl


def _result(smoke: SmokeRun, name: str) -> dict[str, object]:
    (found,) = [item for item in smoke.results if item["name"] == name]
    return found


def _processes_naming(path: Path) -> list[int]:
    """The PIDs whose command line names `path`: a runner the harness failed to kill (a zombie has none)."""
    needle = str(path).encode()
    found: list[int] = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            cmdline = (entry / "cmdline").read_bytes()
        except OSError:
            continue
        if needle in cmdline:
            found.append(int(entry.name))
    return found


def _fresh_julia_render(source: str, directory: Path, theme: str = "light") -> bytes:
    directory.mkdir(parents=True, exist_ok=True)
    script = directory / "makie.jl"
    script.write_text(source, encoding="utf-8")
    proc = subprocess.run(
        ["julia", "--startup-file=no", f"--project={REPO_ROOT}", script.name],
        cwd=directory,
        env=jl_smoke.julia_execution_env(theme),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return (directory / f"plot-{theme}.png").read_bytes()


# --- Pure tests (run without Julia) -----------------------------------------------------------


class TestRunFormAndConstants:
    def test_embedded_runner_script_parses_cleanly_as_julia(self) -> None:
        assert syntax_problems(Source(RUNNER_SCRIPT, "julia").tree) == []

    def test_require_julia_switch_disables_skip_even_without_julia(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(jl_smoke.shutil, "which", lambda _name: None)
        _has_julia.cache_clear()
        try:
            assert _skip_julia(None) is True
            assert _skip_julia("0") is True
            assert _skip_julia("1") is False
        finally:
            _has_julia.cache_clear()

    def test_replace_block_swaps_only_lines_between_strict_markers(self) -> None:
        rewritten = replace_block(
            FAST_MAKIE_PASSING, 'import CSV, DataFrames\ndf = CSV.read("data.csv", DataFrames.DataFrame)'
        )
        assert "# Data: replace this block with your own table\n" in rewritten
        assert (
            '\nimport CSV, DataFrames\ndf = CSV.read("data.csv", DataFrames.DataFrame)\n\n'
            "# Plot: reads only df and the constants above\n" in rewritten
        )
        assert "repeat([" not in rewritten
        assert 'const CATEGORY = "Quarter"               # role: category' in rewritten
        assert 'PNGFiles.save("plot-$(THEME).png", canvas)' in rewritten
        assert syntax_problems(Source(rewritten, "julia").tree) == []

    @pytest.mark.parametrize(
        ("code", "match"),
        [
            ("x = 1\n# Plot\ny = 2\n", "no # Data ... # Plot block"),
            ("# Plot\nx = 1\n# Data\ndf = DataFrame(a = [1])\n", "no # Data ... # Plot block"),
            ("x = (\n", "does not parse"),
        ],
    )
    def test_replace_block_rejects_missing_markers_or_bad_syntax(self, code: str, match: str) -> None:
        with pytest.raises(ValueError, match=match):
            replace_block(code, "df = nothing")

    def test_rewrite_columns_renames_single_vector_typed_vector_and_extra_constants(self) -> None:
        source = textwrap.dedent("""\
            const TITLE = "Quarter"
            const CATEGORY = "Quarter"  # role: category
            const SERIES = [  # role: y
                "North",
                "KeepMe",
            ]
            TYPED_SERIES = String["East", "West"]  # role: z
            const HELPER = "Helper col"  # role: extra
            # Data
            df = DataFrame(Quarter = ["Q1"])
            # Plot
            Axis(fig[1, 1]; xlabel = "Quarter")
            """)
        renames = {
            "Quarter": "Column 1 renamed",
            "North": 'Value "1" ($k EUR)',
            "East": "East 2",
            "Helper col": "Column 4 renamed",
        }
        rewritten = rewrite_columns(source, renames)
        assert 'const TITLE = "Quarter"' in rewritten
        assert 'const CATEGORY = "Column 1 renamed"  # role: category' in rewritten
        assert '    "Value \\"1\\" (\\$k EUR)",' in rewritten
        assert '    "KeepMe",' in rewritten
        assert 'TYPED_SERIES = String["East 2", "West"]  # role: z' in rewritten
        assert 'const HELPER = "Column 4 renamed"  # role: extra' in rewritten
        assert 'Axis(fig[1, 1]; xlabel = "Quarter")' in rewritten
        assert syntax_problems(Source(rewritten, "julia").tree) == []
        assert rewrite_columns(source, {}) == source
        assert constant_values(rewritten) == {
            "category": "Column 1 renamed",
            "y": ['Value "1" ($k EUR)', "KeepMe"],
            "z": ["East 2", "West"],
        }
        dup = 'const A = "First"  # role: x\nconst B = "Second"  # role: x\n'
        assert constant_values(dup) == {"x": "Second"}

    def test_smoke_source_replaces_block_with_csv_loader_and_renames_constants(self) -> None:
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
        csv_text, kinds = table_csv(renamed.df)
        code = smoke_source(FAST_MAKIE_PASSING, renamed, kinds)

        assert "repeat([" not in code
        assert "import CSV, DataFrames\n" in code
        assert 'df = CSV.read(\n    "data.csv",\n    DataFrames.DataFrame;' in code
        assert 'missingstring = ""' in code
        for old_name, new_name in renamed.renames.items():
            assert f'"{old_name}"' not in code
            assert f'"{new_name}"' in code
            assert new_name in csv_text
        assert syntax_problems(Source(code, "julia").tree) == []


class TestProbeTypesAndProtocol:
    def test_read_probe_maps_every_julia_eltype_to_perturbation_dtypes_and_unescapes(self, tmp_path: Path) -> None:
        types = tmp_path / TYPES_FILE
        rows = tmp_path / ROWS_FILE
        types.write_text(
            "\n".join(
                [
                    "txt\ttext\t0\tString",
                    "txt_union\ttext\t1\tUnion{Missing, String}",
                    "all_missing\tmissing\t1\tMissing",
                    "int_clean\tinteger\t0\tInt64",
                    "int_union_nomiss\tinteger\t1\tUnion{Missing, Int64}",
                    "int_na\tinteger\t1\tUnion{Missing, Int64}",
                    "big_int\tinteger\t0\tInt64",
                    "huge_uint\tinteger\t0\tUInt64",
                    "flt\tfloat\t1\tUnion{Missing, Float64}",
                    "bool_clean\tboolean\t0\tBool",
                    "bool_na\tboolean\t1\tUnion{Missing, Bool}",
                    "dt\tDate\t1\tUnion{Missing, Date}",
                    "ts\tDateTime\t0\tDateTime",
                    "zdt\tZonedDateTime\t0\tZonedDateTime",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        rows.write_text(
            "\n".join(
                [
                    "\t".join(
                        [
                            "NA",
                            r"\\n",
                            r"\N",
                            "10",
                            "7",
                            "10",
                            "3000000000",
                            "18446744073709551615",
                            "1.5",
                            "TRUE",
                            "TRUE",
                            "2024-01-01",
                            "2024-01-01T00:00:00.000",
                            "2024-01-01T07:00:00.000Z",
                        ]
                    ),
                    "\t".join(
                        [
                            r"a\tb\nc",
                            r"\N",
                            r"\N",
                            "-5",
                            "8",
                            r"\N",
                            "42",
                            "1",
                            r"\N",
                            "FALSE",
                            r"\N",
                            r"\N",
                            "2024-01-02T00:00:00.000",
                            "2024-01-02T08:30:15.250Z",
                        ]
                    ),
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        df, with_time = read_probe(types, rows)
        assert with_time == {"dt": False, "ts": True, "zdt": True}
        assert pd.api.types.is_string_dtype(df["txt"].dtype)
        assert df["txt"].tolist() == ["NA", "a\tb\nc"]
        assert df["txt_union"].dtype == pd.StringDtype()
        assert df["txt_union"].iloc[0] == r"\n" and pd.isna(df["txt_union"].iloc[1])
        assert df["all_missing"].dtype == pd.StringDtype() and df["all_missing"].isna().all()
        assert df["int_clean"].dtype == np.dtype("int64")
        assert df["int_union_nomiss"].dtype == pd.Int64Dtype()
        assert df["int_na"].dtype == pd.Int64Dtype() and pd.isna(df["int_na"].iloc[1])
        assert df["big_int"].dtype == np.dtype("int64") and df["big_int"].iloc[0] == 3_000_000_000
        assert pd.api.types.is_string_dtype(df["huge_uint"].dtype)
        assert df["flt"].dtype == np.dtype("float64") and np.isnan(df["flt"].iloc[1])
        assert df["bool_clean"].dtype == np.dtype("bool") and df["bool_clean"].tolist() == [True, False]
        assert df["bool_na"].dtype == pd.BooleanDtype() and pd.isna(df["bool_na"].iloc[1])
        assert pd.api.types.is_datetime64_any_dtype(df["dt"].dtype) and df["dt"].dt.tz is None
        assert pd.api.types.is_datetime64_any_dtype(df["ts"].dtype) and df["ts"].dt.tz is None
        assert pd.api.types.is_datetime64_any_dtype(df["zdt"].dtype) and df["zdt"].dt.tz is not None

        csv_text, kinds = table_csv(df, with_time)
        assert kinds == {
            "txt": "text",
            "txt_union": "text",
            "all_missing": "text",
            "int_clean": "integer",
            "int_union_nomiss": "integer",
            "int_na": "integer",
            "big_int": "big-integer",
            "huge_uint": "text",
            "flt": "number",
            "bool_clean": "boolean",
            "bool_na": "boolean",
            "dt": "date",
            "ts": "datetime",
            "zdt": "datetime",
        }
        assert "2024-01-01T00:00:00" in csv_text
        assert "2024-01-01T07:00:00+00:00" in csv_text
        assert ",True," in csv_text and ",False," in csv_text

    def test_read_probe_handles_empty_rows_and_malformed_inputs(self, tmp_path: Path) -> None:
        types = tmp_path / TYPES_FILE
        rows = tmp_path / ROWS_FILE
        types.write_text("only\ttext\t0\tString\n", encoding="utf-8")
        rows.write_text("", encoding="utf-8")
        empty_df, _ = read_probe(types, rows)
        assert list(empty_df.columns) == ["only"] and len(empty_df) == 0

        rows.write_text("\na\n", encoding="utf-8")
        one_col, _ = read_probe(types, rows)
        assert one_col["only"].tolist() == ["", "a"]

        rows.write_text("a\tb\n", encoding="utf-8")
        with pytest.raises(ValueError, match="expected 1"):
            read_probe(types, rows)

        types.write_text("bad_meta_without_tab\n", encoding="utf-8")
        with pytest.raises(ValueError, match="malformed probe type row"):
            read_probe(types, rows)

    def test_julia_error_extracts_loaderror_parseerror_and_innermost_script_frame(self, tmp_path: Path) -> None:
        script = tmp_path / "makie.jl"
        script.write_text("x = 1\n", encoding="utf-8")

        stderr = (
            "\x1b[31mERROR:\x1b[39m LoadError: BoundsError: attempt to access 2-element Vector{Int64} at index [9]\n"
            "Stacktrace:\n"
            " [1] throw_boundserror(A::Vector{Int64}, I::Tuple{Int64})\n"
            "   @ Base ./essentials.jl:14\n"
            " [2] helper(v::Vector{Int64})\n"
            f"   @ Main {script}:18\n"
            " [3] top-level scope\n"
            f"   @ {script}:42\n"
            f"in expression starting at {script}:42\n"
        )
        msg, line = julia_error(stderr, script)
        assert msg == "BoundsError: attempt to access 2-element Vector{Int64} at index [9]"
        assert line == 18

        parse_stderr = (
            "ERROR: LoadError: ParseError:\n"
            f"# Error @ {script}:12:5\n"
            "b = (\n"
            "#   └ ── Expected `)` or `,`\n"
            f"in expression starting at {script}:12\n"
        )
        p_msg, p_line = julia_error(parse_stderr, script)
        assert (p_msg, p_line) == ("ParseError: Expected `)` or `,`", 12)

        resolve_stderr = (
            "ERROR: LoadError: Failed to resolve arg1:\n"
            "[ComputeEdge] arg1 = ...\n"
            "Due to ERROR: InexactError: Int64(NaN)\n"
            "Stacktrace:\n"
            " [1] hexbin!(ax::Axis)\n"
            f"   @ Main {script}:73\n"
            f"in expression starting at {script}:73\n"
        )
        r_msg, r_line = julia_error(resolve_stderr, script)
        assert (r_msg, r_line) == ("Failed to resolve arg1: Due to ERROR: InexactError: Int64(NaN)", 73)

    def test_runner_result_line_protocol_handles_mock_worker_without_julia(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project_dir = tmp_path / "proj"
        project_dir.mkdir()
        (project_dir / "Project.toml").write_text("", encoding="utf-8")

        fake_julia = tmp_path / "fake-julia"
        fake_julia.write_text(
            f"#!{sys.executable}\n"
            + textwrap.dedent("""\
                import json, sys, time
                results_path = sys.argv[-1]
                with open(results_path, "a", encoding="utf-8") as res:
                    res.write('{"event":"ready"}\\n')
                    res.flush()
                    for raw in sys.stdin:
                        parts = raw.rstrip("\\n").split("\\t")
                        tid = int(parts[0])
                        script = bytes.fromhex(parts[3]).decode("utf-8")
                        mode = open(script, encoding="utf-8").read().strip()
                        if mode == "ok":
                            # Emit an unrelated id first, then split the real result across two flushes.
                            res.write(json.dumps({"id": 9999, "ok": False, "error": "wrong id", "line": 1}) + "\\n")
                            half = json.dumps({"id": tid, "ok": True, "error": None, "line": None, "seconds": 0.01})
                            res.write(half[:10])
                            res.flush()
                            time.sleep(0.03)
                            res.write(half[10:] + "\\n")
                            res.flush()
                        elif mode == "crash":
                            sys.stderr.write(f"ERROR: LoadError: boom\\nin expression starting at {script}:7\\n")
                            sys.stderr.flush()
                            sys.exit(1)
                """),
            encoding="utf-8",
        )
        fake_julia.chmod(0o755)
        monkeypatch.setattr(jl_smoke, "RUNNER_SCRIPT", "# mock\n")

        t1_dir = tmp_path / "t1"
        t1_dir.mkdir()
        s1 = t1_dir / "makie.jl"
        s1.write_text("ok\n", encoding="utf-8")

        t2_dir = tmp_path / "t2"
        t2_dir.mkdir()
        s2 = t2_dir / "makie.jl"
        s2.write_text("crash\n", encoding="utf-8")

        t3_dir = tmp_path / "t3"
        t3_dir.mkdir()
        s3 = t3_dir / "makie.jl"
        s3.write_text("ok\n", encoding="utf-8")

        with Runner(str(fake_julia), project_dir, tmp_path / "work") as runner:
            out1 = runner.execute_task("light", t1_dir, s1, 5.0)
            assert out1.has_result is True and out1.ok is True and out1.error is None

            out2 = runner.execute_task("light", t2_dir, s2, 5.0)
            assert out2.has_result is False and out2.ok is False
            assert out2.error == "boom" and out2.line == 7

            # After the crash, the runner automatically spawns generation 2 for the remaining task.
            out3 = runner.execute_task("dark", t3_dir, s3, 5.0)
            assert out3.has_result is True and out3.ok is True

        bad_julia = tmp_path / "bad-julia"
        bad_julia.write_text(
            f"#!{sys.executable}\nimport sys\nsys.stderr.write('ERROR: missing pkg\\n')\nsys.exit(1)\n"
        )
        bad_julia.chmod(0o755)
        with pytest.raises(RunnerStartupError, match="missing pkg"):
            with Runner(str(bad_julia), project_dir, tmp_path / "bad-work") as bad_runner:
                bad_runner.execute_task("light", t1_dir, s1, 5.0)

    def test_runner_enforces_memory_limit_and_restarts_for_next_task(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project_dir = tmp_path / "proj"
        project_dir.mkdir()
        (project_dir / "Project.toml").write_text("", encoding="utf-8")

        fake_julia = tmp_path / "mem-julia"
        fake_julia.write_text(
            f"#!{sys.executable}\n"
            + textwrap.dedent("""\
                import json, sys, time
                results_path = sys.argv[-1]
                with open(results_path, "a", encoding="utf-8") as res:
                    res.write('{"event":"ready"}\\n')
                    res.flush()
                    for raw in sys.stdin:
                        parts = raw.rstrip("\\n").split("\\t")
                        tid = int(parts[0])
                        script = bytes.fromhex(parts[3]).decode("utf-8")
                        mode = open(script, encoding="utf-8").read().strip()
                        if mode == "slow":
                            time.sleep(0.15)
                        res.write(json.dumps({"id": tid, "ok": True, "error": None, "line": None, "seconds": 0.01}) + "\\n")
                        res.flush()
                """),
            encoding="utf-8",
        )
        fake_julia.chmod(0o755)
        monkeypatch.setattr(jl_smoke, "RUNNER_SCRIPT", "# mock\n")

        current_mb = 1024
        monkeypatch.setattr(jl_smoke, "session_memory_mb", lambda _pid: current_mb)

        d1 = tmp_path / "m1"
        d1.mkdir()
        s1 = d1 / "makie.jl"
        s1.write_text("slow\n", encoding="utf-8")

        d2 = tmp_path / "m2"
        d2.mkdir()
        s2 = d2 / "makie.jl"
        s2.write_text("fast\n", encoding="utf-8")

        d3 = tmp_path / "m3"
        d3.mkdir()
        s3 = d3 / "makie.jl"
        s3.write_text("fast\n", encoding="utf-8")

        with Runner(str(fake_julia), project_dir, tmp_path / "mem-work", memory_limit_mb=512) as runner:
            over_poll = runner.execute_task("light", d1, s1, 5.0)
            assert over_poll.has_result is False and over_poll.ok is False
            assert over_poll.peak_mb == 1024
            assert over_poll.error == "used more than 512 MB of memory (1,024 MB measured)"

            current_mb = 256
            recovered = runner.execute_task("light", d2, s2, 5.0)
            assert recovered.has_result is True and recovered.ok is True and recovered.peak_mb == 256

            current_mb = 2048
            over_finish = runner.execute_task("dark", d3, s3, 5.0)
            assert over_finish.has_result is False and over_finish.ok is False
            assert over_finish.peak_mb == 2048
            assert over_finish.error == "used more than 512 MB of memory (2,048 MB measured)"

    def test_runner_handles_closed_stdin_on_retry_and_pair_startup_abort_after_first_theme(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project_dir = tmp_path / "proj"
        project_dir.mkdir()
        (project_dir / "Project.toml").write_text("", encoding="utf-8")

        # Worker that emits `ready` and immediately closes stdin on generation 2 as well.
        close_stdin_julia = tmp_path / "close-stdin-julia"
        close_stdin_julia.write_text(
            f"#!{sys.executable}\n"
            + textwrap.dedent("""\
                import json, os, sys, time
                results_path = sys.argv[-1]
                with open(results_path, "a", encoding="utf-8") as res:
                    res.write('{"event":"ready"}\\n')
                    res.flush()
                    if results_path.endswith("runner-01-results.jsonl"):
                        raw = sys.stdin.readline()
                        tid = int(raw.split("\\t")[0])
                        res.write(json.dumps({"id": tid, "ok": True, "error": None, "line": None, "seconds": 0.0}) + "\\n")
                        res.flush()
                    os.close(0)
                    sys.exit(0)
                """),
            encoding="utf-8",
        )
        close_stdin_julia.chmod(0o755)
        monkeypatch.setattr(jl_smoke, "RUNNER_SCRIPT", "# mock\n")

        t_dir = tmp_path / "task"
        t_dir.mkdir()
        script = t_dir / "makie.jl"
        script.write_text("x = 1\n", encoding="utf-8")
        big_req_dir = tmp_path / ("d" * 120)
        big_req_dir.mkdir()
        big_script = big_req_dir / "makie.jl"
        big_script.write_text("x = 1\n", encoding="utf-8")

        with Runner(str(close_stdin_julia), project_dir, tmp_path / "retry-work") as runner:
            first = runner.execute_task("light", t_dir, script, 5.0)
            assert first.ok is True
            # The mock exits right after its first result. Whether the harness saw the result line or the exit
            # first, the runner is still set or already stopped; either way the next write meets a closed stdin
            # (the old generation's, or the restarted one's below), which is what this test forces.
            if runner._process is not None:
                runner._process.wait(timeout=5.0)
            orig_ensure = runner._ensure_started

            def _ensure_dead(timeout: float) -> None:
                orig_ensure(timeout)
                assert runner._process is not None
                runner._process.wait(timeout=5.0)

            monkeypatch.setattr(runner, "_ensure_started", _ensure_dead)
            second = runner.execute_task("dark", big_req_dir, big_script, 5.0)
            assert second.has_result is False and second.ok is False

        # Verify `pair` when `"light"` writes a valid PNG and `"dark"` raises `RunnerStartupError`:
        # `pair` must return an error record instead of raising FileNotFoundError.
        src = tmp_path / "src_pair" / "makie.jl"
        src.parent.mkdir()
        src.write_text("x = 1\n", encoding="utf-8")

        # Valid 1x1 PNG header/bytes via PIL so png_size succeeds on light, then RunnerStartupError on dark.
        from PIL import Image

        calls = 0

        def _fake_execute_task(
            _self: Runner, theme: str, directory: Path, _script: Path, _timeout: float
        ) -> jl_smoke.TaskOutcome:
            nonlocal calls
            calls += 1
            if theme == "light":
                Image.new("RGB", (3200, 1800), (250, 248, 241)).save(directory / "plot-light.png")
                return jl_smoke.TaskOutcome(has_result=True, ok=True, error=None, line=None, seconds=0.1, peak_mb=100)
            raise RunnerStartupError("worker crashed restarting for dark")

        monkeypatch.setattr(Runner, "execute_task", _fake_execute_task)
        monkeypatch.setattr(jl_smoke.shutil, "which", lambda _exe: str(close_stdin_julia))
        pair_rec = pair(src, src, tmp_path / "pair_partial", themes=("light", "dark"), project=project_dir)
        assert (pair_rec["status"], pair_rec["why"], pair_exit_code(pair_rec)) == ("error", "new_render_failed", 2)
        new_side = pair_rec["new"]
        assert isinstance(new_side, dict)
        assert "dark: worker crashed restarting for dark" in str(new_side["error"])
        renders = new_side["renders"]
        assert isinstance(renders, dict) and renders["dark"]["status"] == "fail"


class TestRecordsSkipsAndSelfcheckWithoutJulia:
    def test_julia_execution_env_scrubs_runner_variables_and_pins_a_utf8_locale(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("GITHUB_TOKEN", "x")
        monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_TOKEN", "x")
        monkeypatch.setenv("PYTHONPATH", "/tmp/evil")
        monkeypatch.setenv("LANG", "C")
        monkeypatch.setenv("LC_ALL", "C")
        env = jl_smoke.julia_execution_env("dark")
        assert "GITHUB_TOKEN" not in env and "ACTIONS_ID_TOKEN_REQUEST_TOKEN" not in env and "PYTHONPATH" not in env
        assert (env["LANG"], env["LC_ALL"], env["ANYPLOT_THEME"]) == ("C.UTF-8", "C.UTF-8", "dark")

    def test_record_keys_match_python_smoke_run_with_julia_metadata(self, tmp_path: Path) -> None:
        impl = _catalogue(tmp_path, FAST_MAKIE_PASSING, spec_id="choropleth-basic")
        smoke = run(impl, themes=LIGHT)
        record = smoke.to_dict()
        py_keys = set(CoreSmokeRun(impl, "matplotlib", LIGHT).to_dict())
        assert set(record) == py_keys
        assert record["v"] == 1
        assert record["tool"] == TOOL_RUN
        assert record["checker_version"] == JULIA_CHECKER_VERSION
        assert record["language"] == "julia"
        assert record["library"] == "makie"
        assert record["code_sha256"] == code_sha256(FAST_MAKIE_PASSING, "julia")
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "shape:excluded", 0)

    def test_the_record_hashes_by_the_julia_rule_so_a_header_rewrite_keeps_it_fresh(self, tmp_path: Path) -> None:
        """adapt_record hashes a Julia file without its header; the smoke record must hash the same way."""
        header = "# anyplot.ai\n# choropleth-basic: Choropleth\n# Quality: pending | Created: 2026-12-08\n"
        scored = header.replace("pending", "88/100")
        impl = _catalogue(tmp_path, header + FAST_MAKIE_PASSING, spec_id="choropleth-basic")
        record = run(impl, themes=LIGHT).to_dict()
        assert record["code_sha256"] == code_sha256(scored + FAST_MAKIE_PASSING, "julia")
        assert record["code_sha256"] != code_sha256(header + FAST_MAKIE_PASSING)

    @needs_julia
    def test_the_pair_sides_hash_by_the_julia_rule(self, tmp_path: Path) -> None:
        header = "# anyplot.ai\n# bar-grouped: Grouped Bar Chart\n# Quality: pending | Created: 2026-12-08\n"
        source = _catalogue(tmp_path / "src", header + FAST_MAKIE_PASSING)
        record = pair(source, source, tmp_path / "out", themes=LIGHT)
        expected = code_sha256(header.replace("pending", "88/100") + FAST_MAKIE_PASSING, "julia")
        assert record["new"]["code_sha256"] == record["prev"]["code_sha256"] == expected

    @pytest.mark.parametrize(
        ("spec_id", "why"), [("maze-circular", "shape:generated"), ("choropleth-basic", "shape:excluded")]
    )
    def test_generated_and_excluded_shapes_skip_without_julia(self, tmp_path: Path, spec_id: str, why: str) -> None:
        impl = _catalogue(tmp_path, FAST_MAKIE_PASSING, spec_id=spec_id)
        smoke = run(impl, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.sample, smoke.exit_code()) == ("skipped", why, None, 0)

    def test_network_shape_skips_without_julia(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        impl = _catalogue(tmp_path, FAST_MAKIE_PASSING)
        monkeypatch.setattr(jl_smoke, "spec_context", lambda *_args, **_kwargs: ("net-spec", [], "network"))
        smoke = run(impl, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.sample, smoke.exit_code()) == ("skipped", "shape:network", None, 0)

    def test_no_strict_data_block_and_static_failed_skip_without_julia(self, tmp_path: Path) -> None:
        no_block = FAST_MAKIE_PASSING.replace("# Data:", "# --- Data ---")
        smoke = run(_catalogue(tmp_path / "nb", no_block), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "no_block", 0)

        bad_palette = FAST_MAKIE_PASSING.replace(
            PALETTE_JL, 'const IMPRINT_PALETTE = [colorant"#009E73", colorant"#C475FD"]\n'
        )
        skipped = run(_catalogue(tmp_path / "sf", bad_palette), themes=LIGHT, skip_if_static_fails=True)
        assert (skipped.status, skipped.why, skipped.exit_code()) == ("skipped", "static_failed", 0)
        assert skipped.to_dict()["static_status"] == "fail"

    def test_non_julia_library_skips_with_not_julia(self, tmp_path: Path) -> None:
        py_file = tmp_path / "matplotlib.py"
        py_file.write_text("import matplotlib\n", encoding="utf-8")
        smoke = run(py_file, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "not_julia", 0)

    @pytest.mark.parametrize(
        ("file_name", "library", "julia_bin", "bad_project", "message"),
        [
            ("missing.jl", "makie", None, False, "cannot read the source"),
            ("plot.jl", None, None, False, "pass --library"),
            ("plot.jl", "excel", None, False, "unknown library"),
            ("plot.jl", "makie", "/nonexistent/julia", False, "no Julia executable"),
            ("plot.jl", "makie", None, True, "no Project.toml"),
        ],
    )
    def test_runner_errors_exit_with_code_2(
        self,
        tmp_path: Path,
        file_name: str,
        library: str | None,
        julia_bin: str | None,
        bad_project: bool,
        message: str,
    ) -> None:
        spec = _catalogue(tmp_path, FAST_MAKIE_PASSING).parents[2] / "specification.md"
        source = tmp_path / file_name
        if file_name == "plot.jl":
            source.write_text(FAST_MAKIE_PASSING, encoding="utf-8")
        empty_proj = tmp_path / "no_proj"
        empty_proj.mkdir()
        smoke = run(
            source,
            spec_path=spec,
            library=library,
            julia=julia_bin,
            project=empty_proj if bad_project else None,
            themes=LIGHT,
        )
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "runner_error", 2)
        assert message in str(smoke.error)

    @pytest.mark.parametrize("themes", [(), ("light", "sepia")])
    def test_no_theme_or_an_unknown_one_is_a_runner_error_never_a_pass(
        self, tmp_path: Path, themes: tuple[str, ...]
    ) -> None:
        impl = _catalogue(tmp_path, FAST_MAKIE_PASSING)
        smoke = run(impl, themes=themes)
        assert (smoke.status, smoke.why, smoke.exit_code(), smoke.results) == ("skipped", "runner_error", 2, [])
        record = pair(impl, impl, tmp_path / "pair", themes=themes)
        assert record["status"] == "error" and "nonempty subset" in str(record["new"])

    def test_an_advisory_failure_is_listed_apart_from_the_failed_tables(self, tmp_path: Path) -> None:
        """The record's lists; the status `run` derives from them is pinned in a real execution (case 5 below)."""
        impl = _catalogue(tmp_path, FAST_MAKIE_PASSING)
        smoke = SmokeRun(
            impl,
            "makie",
            LIGHT,
            spec_id="bar-grouped",
            source=FAST_MAKIE_PASSING,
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
                    "seconds": 0.1,
                    "peak_mb": 420,
                },
                {
                    "name": "missing_nullable",
                    "description": "advisory missing",
                    "advisory": True,
                    "status": "fail",
                    "rows": 12,
                    "theme": "light",
                    "error": "TypeError: non-boolean (Missing) used in boolean context",
                    "line": None,
                    "code": None,
                    "canvas": None,
                    "stale_labels": [],
                    "seconds": 0.1,
                    "peak_mb": 420,
                },
            ],
        )
        assert smoke.failed == []
        assert smoke.advisory_failed == ["missing_nullable"]
        record = smoke.to_dict()
        assert (record["failed"], record["advisory_failed"]) == ([], ["missing_nullable"])

    def test_pair_rejects_non_julia_library_missing_julia_and_missing_project(self, tmp_path: Path) -> None:
        non_jl = pair(tmp_path / "matplotlib.py", tmp_path / "prev.py", tmp_path / "out", themes=LIGHT)
        assert (non_jl["tool"], non_jl["status"], non_jl["why"], pair_exit_code(non_jl)) == (
            TOOL_PAIR,
            "error",
            "new_render_failed",
            2,
        )

        no_bin = pair(
            tmp_path / "makie.jl", tmp_path / "prev.jl", tmp_path / "out2", themes=LIGHT, julia="/nonexistent/julia"
        )
        assert (no_bin["status"], pair_exit_code(no_bin)) == ("error", 2)

        empty_proj = tmp_path / "empty_proj"
        empty_proj.mkdir()
        # An existing executable stands in for Julia, so the project check is reached on a machine without Julia too.
        no_proj = pair(
            tmp_path / "makie.jl",
            tmp_path / "prev.jl",
            tmp_path / "out3",
            themes=LIGHT,
            julia=sys.executable,
            project=empty_proj,
        )
        assert (no_proj["status"], pair_exit_code(no_proj)) == ("error", 2)
        assert "no Project.toml" in str(no_proj["new"])

    def test_selfcheck_logs_attempts_and_exit_codes_without_julia(self, tmp_path: Path) -> None:
        impl = _catalogue(tmp_path, FAST_MAKIE_PASSING)
        log = tmp_path / "log.jsonl"
        static_out = tmp_path / "static.json"
        smoke_out = tmp_path / "smoke.json"
        passing = SmokeRun(
            impl, "makie", LIGHT, spec_id="bar-grouped", source=FAST_MAKIE_PASSING, status="pass", why="-"
        )

        code, lines = selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: passing)
        assert code == 0 and lines[-1] == "selfcheck attempt 1: pass"
        entry = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
        assert (entry["attempt"], entry["static"], entry["smoke"], entry["smoke_why"]) == (1, "pass", "pass", "-")
        assert json.loads(static_out.read_text(encoding="utf-8"))["version"] == JULIA_CHECKER_VERSION
        assert json.loads(smoke_out.read_text(encoding="utf-8"))["checker_version"] == JULIA_CHECKER_VERSION

        skipped_shape = SmokeRun(impl, "makie", LIGHT, status="skipped", why="shape:generated")
        assert (
            selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: skipped_shape)[0] == 0
        )

        skipped_block = SmokeRun(impl, "makie", LIGHT, status="skipped", why="no_block")
        assert (
            selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: skipped_block)[0] == 1
        )

        err_run = SmokeRun(impl, "makie", LIGHT, status="skipped", why="runner_error")
        assert selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: err_run)[0] == 2

        assert selfcheck(tmp_path / "unknown.jl", log=log)[0] == 2

    def test_cli_writes_json_and_returns_expected_exit_codes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        out = tmp_path / "out" / "smoke.json"
        excluded = _catalogue(tmp_path, FAST_MAKIE_PASSING, spec_id="choropleth-basic")
        assert (
            main(
                [
                    "run",
                    str(excluded),
                    "--themes",
                    "light,dark",
                    "--workers",
                    "2",
                    "--project",
                    str(REPO_ROOT),
                    "--out",
                    str(out),
                ]
            )
            == 0
        )
        payload = json.loads(out.read_text(encoding="utf-8"))
        assert (payload["status"], payload["why"], payload["language"]) == ("skipped", "shape:excluded", "julia")
        assert payload["themes"] == ["light", "dark"]
        assert "skipped (shape:excluded)" in capsys.readouterr().out

        assert main(["run", str(tmp_path / "missing.jl"), "--library", "makie", "--out", str(out)]) == 2
        assert json.loads(out.read_text(encoding="utf-8"))["why"] == "runner_error"

        with pytest.raises(SystemExit) as bad_theme_exc:
            main(["run", str(excluded), "--themes", "sepia"])
        assert bad_theme_exc.value.code == 2
        capsys.readouterr()

        pair_out = tmp_path / "out" / "pair.json"
        monkeypatch.setattr(
            jl_smoke,
            "pair",
            lambda *_a, **_kw: {
                "v": 1,
                "tool": TOOL_PAIR,
                "library": "makie",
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

        impl = _catalogue(tmp_path / "sc", FAST_MAKIE_PASSING)
        monkeypatch.setattr(
            jl_smoke,
            "run",
            lambda path: SmokeRun(
                path, "makie", LIGHT, spec_id="bar-grouped", source=FAST_MAKIE_PASSING, status="pass", why="-"
            ),
        )
        sc_log = tmp_path / "sc" / "log.jsonl"
        sc_static = tmp_path / "sc" / "static.json"
        sc_smoke = tmp_path / "sc" / "smoke.json"
        assert (
            main(
                [
                    "selfcheck",
                    str(impl),
                    "--log",
                    str(sc_log),
                    "--static-out",
                    str(sc_static),
                    "--smoke-out",
                    str(sc_smoke),
                ]
            )
            == 0
        )
        assert "selfcheck attempt 1: pass" in capsys.readouterr().out


# --- Execution tests (skip when julia is absent unless ANYPLOT_REQUIRE_JULIA=1) ---------------


class TestExecutionWithJulia:
    @needs_julia
    def test_typed_probe_and_perturbations_round_trip_through_julia(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("LANG", "C")
        monkeypatch.setenv("LC_ALL", "C")
        impl = _catalogue(tmp_path, TYPED_MAKIE_PASSING, spec_id="typed-table", spec_text=TYPED_SPEC)
        monkeypatch.chdir(tmp_path)
        keep_dir = Path("kept_rel")
        smoke = run(impl, themes=LIGHT, workers=4, keep=keep_dir)
        record = smoke.to_dict()
        assert (smoke.status, smoke.why, smoke.exit_code(), smoke.failed) == ("pass", "-", 0, [])
        assert record["sample"] == {
            "status": "pass",
            "rows": 6,
            "columns": {
                "category": "Category",
                "group": "Group",
                "value": "Temperature (°C)",
                "count": "Count",
                "big": "BigCount",
                "active": "Active",
                "day": "Day",
                "stamp": "Stamp",
                "zoned": "Zoned",
            },
            "error": None,
            "line": None,
        }
        names = [str(r["name"]) for r in smoke.results]
        assert "renamed" in names and "scaled" in names and "missing_number" in names and "missing_nullable" in names
        renamed = _result(smoke, "renamed")
        assert renamed["canvas"] == {"light": "3200x1800"}
        kept_scripts = list((tmp_path / keep_dir).glob("*-renamed-light/makie.jl"))
        assert len(kept_scripts) == 1
        kept_code = kept_scripts[0].read_text(encoding="utf-8")
        assert "import CSV, DataFrames, Dates, TimeZones\n" in kept_code
        assert 'CSV.read(\n        "data.csv",' in kept_code
        assert "Date.([" not in kept_code
        # 09:00 to 14:00 in Zurich in winter is 08:00 to 13:00 UTC: the probe hands a zoned stamp over as UTC, as the
        # chat's table does, so the local 14:00 of the last row never appears.
        kept_csv = (kept_scripts[0].parent / "data.csv").read_text(encoding="utf-8")
        assert all(f"2024-01-01T{hour:02d}:00:00+00:00" in kept_csv for hour in range(8, 14))
        assert "2024-01-01T14:00:00" not in kept_csv

    @needs_julia
    def test_cairomakie_barplot_smoke_run_passes(self, tmp_path: Path) -> None:
        makie_code = (
            textwrap.dedent("""\
                using CairoMakie
                using Colors
                using DataFrames

                const THEME = get(ENV, "ANYPLOT_THEME", "light")
                const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
                const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
                """)
            + PALETTE_JL
            + textwrap.dedent("""\
                const QUARTER = "Quarter"               # role: category
                const PRODUCT_LINE = "Product line"     # role: group
                const SALES = "Sales (thousand USD)"    # role: value

                # Data: replace this block with your own table
                df = DataFrame(
                    QUARTER => repeat(["Q1", "Q2", "Q3", "Q4"], 3),
                    PRODUCT_LINE => repeat(["Electronics", "Clothing", "Home"]; inner = 4),
                    SALES => [245.0, 312.0, 287.0, 425.0, 178.0, 195.0, 285.0, 310.0, 125.0, 210.0, 195.0, 165.0],
                )

                # Plot: reads only df and the constants above
                valid = dropmissing(df, [QUARTER, PRODUCT_LINE, SALES])
                quarters = unique(valid[!, QUARTER])
                lines = unique(valid[!, PRODUCT_LINE])
                x = [findfirst(==(q), quarters) for q in valid[!, QUARTER]]
                grp = [findfirst(==(l), lines) for l in valid[!, PRODUCT_LINE]]
                colors = [IMPRINT_PALETTE[mod1(g, length(IMPRINT_PALETTE))] for g in grp]
                fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
                ax = Axis(
                    fig[1, 1];
                    title = "bar-grouped · julia · makie · anyplot.ai",
                    titlecolor = INK,
                    xlabel = QUARTER,
                    ylabel = SALES,
                    backgroundcolor = PAGE_BG,
                    xticks = (1:length(quarters), quarters),
                )
                barplot!(ax, x, Float64.(valid[!, SALES]); dodge = grp, color = colors)
                save("plot-$(THEME).png", fig; px_per_unit = 2)
                """)
        )
        smoke = run(_catalogue(tmp_path, makie_code), themes=LIGHT)
        assert smoke.to_dict()["static_status"] == "pass"
        assert (smoke.status, smoke.why, smoke.exit_code(), smoke.failed) == ("pass", "-", 0, [])

    @needs_julia
    def test_theme_leak_is_prevented_by_theme_reset_between_tasks(self, tmp_path: Path) -> None:
        themed_source = textwrap.dedent("""\
            using CairoMakie
            using Colors

            set_theme!(
                Theme(
                    fontsize = 36,
                    backgroundcolor = colorant"#FF0000",
                    Axis = (backgroundcolor = colorant"#FF0000", xgridwidth = 8),
                )
            )
            fig = Figure(size = (800, 450))
            ax = Axis(fig[1, 1]; title = "themed task")
            lines!(ax, [1.0, 2.0, 3.0], [2.0, 5.0, 3.0])
            save("plot-light.png", fig; px_per_unit = 1)
            """)
        clean_source = textwrap.dedent("""\
            using CairoMakie

            fig = Figure(size = (800, 450))
            ax = Axis(fig[1, 1]; title = "clean task")
            lines!(ax, [1.0, 2.0, 3.0], [2.0, 5.0, 3.0])
            save("plot-light.png", fig; px_per_unit = 1)
            """)
        fresh_bytes = _fresh_julia_render(clean_source, tmp_path / "fresh")

        dir1 = tmp_path / "task1"
        dir2 = tmp_path / "task2"
        dir1.mkdir()
        dir2.mkdir()
        script1 = dir1 / "makie.jl"
        script2 = dir2 / "makie.jl"
        script1.write_text(themed_source, encoding="utf-8")
        script2.write_text(clean_source, encoding="utf-8")

        julia_bin = shutil.which("julia")
        assert julia_bin is not None
        with Runner(julia_bin, REPO_ROOT, tmp_path / "runner") as runner:
            out1 = runner.execute_task("light", dir1, script1, 120.0)
            out2 = runner.execute_task("light", dir2, script2, 120.0)
        assert out1.ok is True and out2.ok is True
        assert (dir2 / "plot-light.png").read_bytes() == fresh_bytes

    @needs_julia
    def test_hung_task_is_killed_on_timeout_and_later_tasks_still_run(self, tmp_path: Path) -> None:
        # A busy loop never yields, so only the kill ends it: a runner the harness left alive would spin on.
        hang_on_single_group = FAST_MAKIE_PASSING.replace(
            "canvas = fill(", "if length(unique(skipmissing(grps))) == 1\n    while true end\nend\ncanvas = fill("
        )
        keep = tmp_path / "keep"
        smoke = run(_catalogue(tmp_path, hang_on_single_group), themes=LIGHT, timeout=8.0, keep=keep)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        assert smoke.failed == ["single_group"]
        single = _result(smoke, "single_group")
        assert single["status"] == "fail" and "timed out after 8 s" in str(single["error"])
        # Tasks after the hung runner must run in a newly started runner and pass.
        for later in ("fewer_rows", "more_rows", "scaled"):
            assert _result(smoke, later)["status"] == "pass"
            assert _result(smoke, later)["canvas"] == {"light": "3200x1800"}
        assert _processes_naming(keep.resolve()) == []

    @needs_julia
    def test_dead_runner_is_charged_to_running_task_never_passes_and_later_tasks_still_run(
        self, tmp_path: Path
    ) -> None:
        # Write a valid PNG before calling exit(1), so a harness that ignored the missing result line
        # and checked only the PNG on disk would falsely mark `single_group` as passed.
        # The exit must not be reported as stderr noise: neither as the `ERROR:` line earlier renders left in the
        # runner's shared stderr, nor as the plain warning the exiting render printed itself.
        exit_after_png = (
            FAST_MAKIE_PASSING
            + "\nif length(unique(skipmissing(grps))) == 1\n"
            + '    println(stderr, "Warning: a note before the exit")\n'
            + "    exit(1)\nend\n"
            + 'println(stderr, "ERROR: a message an earlier render left")\n'
        )
        smoke = run(_catalogue(tmp_path, exit_after_png), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        assert smoke.failed == ["single_group"]
        single = _result(smoke, "single_group")
        assert single["status"] == "fail"
        # The message names the exit, not a warning an earlier render left in the runner's stderr.
        assert "runner exited with code 1 without a result line" in str(single["error"])
        for later in ("fewer_rows", "more_rows", "scaled"):
            assert _result(smoke, later)["status"] == "pass"
            assert _result(smoke, later)["canvas"] == {"light": "3200x1800"}

    @needs_julia
    def test_pair_isolates_predecessor_with_set_theme_from_new_source_and_compares_renders(
        self, tmp_path: Path
    ) -> None:
        predecessor_source = textwrap.dedent("""\
                using CairoMakie
                using Colors

                const THEME = get(ENV, "ANYPLOT_THEME", "light")
                set_theme!(
                    Theme(
                        fontsize = 32,
                        backgroundcolor = colorant"#FF0000",
                        Axis = (backgroundcolor = colorant"#FF0000",),
                    )
                )
                Colors.color_names["linen"] = (255, 0, 0)
                fig = Figure(size = (1600, 900), backgroundcolor = :linen)
                ax = Axis(fig[1, 1]; title = "pair predecessor")
                lines!(ax, [1.0, 2.0, 3.0], [1.0, 4.0, 2.0])
                save("plot-$(THEME).png", fig; px_per_unit = 2)
                """)
        new_source = textwrap.dedent("""\
            using CairoMakie

            const THEME = get(ENV, "ANYPLOT_THEME", "light")
            const BG = THEME == "light" ? :linen : :black
            fig = Figure(size = (1600, 900), backgroundcolor = BG)
            ax = Axis(fig[1, 1]; title = "pair clean")
            lines!(ax, [1.0, 2.0, 3.0], [1.0, 4.0, 2.0])
            save("plot-$(THEME).png", fig; px_per_unit = 2)
            """)
        fresh_clean = _fresh_julia_render(new_source, tmp_path / "fresh_clean")

        new_file = tmp_path / "new" / "makie.jl"
        prev_file = tmp_path / "prev" / "makie.jl"
        new_file.parent.mkdir()
        prev_file.parent.mkdir()
        new_file.write_text(new_source, encoding="utf-8")
        prev_file.write_text(predecessor_source, encoding="utf-8")

        res_forward = pair(new_file, prev_file, tmp_path / "out_forward", themes=LIGHT)
        assert (res_forward["status"], res_forward["why"], pair_exit_code(res_forward)) == (
            "different",
            "identity_light",
            1,
        )
        assert (tmp_path / "out_forward" / "new" / "plot-light.png").read_bytes() == fresh_clean

        res_reverse = pair(prev_file, new_file, tmp_path / "out_reverse", themes=LIGHT)
        assert (res_reverse["status"], res_reverse["why"], pair_exit_code(res_reverse)) == (
            "different",
            "identity_light",
            1,
        )
        assert (tmp_path / "out_reverse" / "prev" / "plot-light.png").read_bytes() == fresh_clean

        fast_pair_source = textwrap.dedent("""\
            using Colors
            import PNGFiles

            const THEME = get(ENV, "ANYPLOT_THEME", "light")
            const BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
            PNGFiles.save("plot-$(THEME).png", fill(BG, 1800, 3200))
            """)
        fast_file = tmp_path / "fast" / "makie.jl"
        fast_file.parent.mkdir()
        fast_file.write_text(fast_pair_source, encoding="utf-8")

        same = pair(fast_file, fast_file, tmp_path / "out_same", themes=("light", "dark"))
        assert (same["status"], same["why"], pair_exit_code(same)) == ("identical", "-", 0)

        dark_diff_file = tmp_path / "dark_diff" / "makie.jl"
        dark_diff_file.parent.mkdir()
        dark_diff_file.write_text(fast_pair_source.replace("#1A1A17", "#001133"), encoding="utf-8")
        dark_diff = pair(fast_file, dark_diff_file, tmp_path / "out_dark_diff", themes=("light", "dark"))
        assert (dark_diff["status"], dark_diff["why"], pair_exit_code(dark_diff)) == ("different", "identity_dark", 1)

        broken_file = tmp_path / "broken" / "makie.jl"
        broken_file.parent.mkdir()
        broken_file.write_text('error("broken predecessor")\n', encoding="utf-8")
        broken = pair(fast_file, broken_file, tmp_path / "out_broken", themes=LIGHT)
        assert (broken["status"], broken["why"], pair_exit_code(broken)) == ("error", "prev_render_failed", 2)

    @needs_julia
    def test_exception_line_mapping_canvas_size_missing_png_kept_dir_dark_theme_and_advisory(
        self, tmp_path: Path
    ) -> None:
        # 1. Exception thrown after writing a valid PNG still fails and maps line back to original source.
        post_fail = FAST_MAKIE_PASSING + '\nerror("boom after saving png")\n'
        expected_line = len(post_fail.splitlines())
        smoke_post = run(_catalogue(tmp_path / "post", post_fail), themes=LIGHT)
        assert (smoke_post.status, smoke_post.why, smoke_post.exit_code()) == ("fail", "perturbation_failed", 1)
        renamed_post = _result(smoke_post, "renamed")
        assert renamed_post["status"] == "fail"
        assert renamed_post["line"] == expected_line
        assert "boom after saving png" in str(renamed_post["error"])

        # 2. Wrong canvas size fails execution.
        wrong_size = FAST_MAKIE_PASSING.replace("fill(PAGE_BG, 1800, 3200)", "fill(PAGE_BG, 1700, 3000)")
        smoke_size = run(_catalogue(tmp_path / "size", wrong_size), themes=LIGHT)
        assert (smoke_size.status, smoke_size.why, smoke_size.exit_code()) == ("fail", "perturbation_failed", 1)
        assert _result(smoke_size, "renamed")["error"] == "canvas 3000x1700, target 3200x1800 (+-16 px)"

        # 3. A kept directory never passes on an earlier run's stale PNG.
        keep = tmp_path / "kept"
        first = run(_catalogue(tmp_path / "a", FAST_MAKIE_PASSING), themes=LIGHT, keep=keep)
        assert first.status == "pass"
        no_save = (
            "\n".join(line for line in FAST_MAKIE_PASSING.splitlines() if not line.startswith("PNGFiles.save(")) + "\n"
        )
        second = run(_catalogue(tmp_path / "b", no_save), themes=LIGHT, keep=keep)
        assert second.status == "fail"
        assert _result(second, "renamed")["error"] == "no plot-light.png written"

        # 4. Dark theme failure is reported under both themes.
        dark_fail = FAST_MAKIE_PASSING.replace(
            "canvas = fill(", 'if THEME == "dark"\n    error("dark theme broken")\nend\ncanvas = fill('
        )
        smoke_dark = run(_catalogue(tmp_path / "dark", dark_fail), themes=("light", "dark"))
        assert (smoke_dark.status, smoke_dark.why, smoke_dark.exit_code()) == ("fail", "perturbation_failed", 1)
        renamed_dark = _result(smoke_dark, "renamed")
        assert renamed_dark["status"] == "fail" and renamed_dark["theme"] == "dark"
        assert "dark theme broken" in str(renamed_dark["error"])

        # 5. missing_nullable failure stays advisory in real execution.
        reject_nullable = FAST_MAKIE_PASSING.replace(
            "canvas = fill(",
            'if any(ismissing, cats) || any(ismissing, grps)\n    error("no missing categories allowed")\nend\ncanvas = fill(',
        )
        smoke_adv = run(_catalogue(tmp_path / "adv", reject_nullable), themes=LIGHT)
        assert (smoke_adv.status, smoke_adv.why, smoke_adv.exit_code()) == ("pass", "-", 0)
        assert smoke_adv.failed == []
        assert smoke_adv.advisory_failed == ["missing_nullable"]
        assert "no missing categories allowed" in str(_result(smoke_adv, "missing_nullable")["error"])

    @needs_julia
    def test_a_file_that_closes_stdout_still_delivers_its_result(self, tmp_path: Path) -> None:
        """The result line has a stream of its own: closing the plot's stdout does not cost the task its result."""
        closes_stdout = FAST_MAKIE_PASSING + "close(stdout)\n"
        smoke = run(_catalogue(tmp_path, closes_stdout), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("pass", "-", 0), smoke.results

    @needs_julia
    def test_an_error_inside_a_helper_points_at_the_helper_not_its_call(self, tmp_path: Path) -> None:
        """The runner reports the innermost frame in the file: the line that raised, which the repair loop needs."""
        helper_fail = FAST_MAKIE_PASSING + '\nfunction check_rows(n)\n    error("helper says no")\nend\ncheck_rows(1)\n'
        lines = helper_fail.splitlines()
        raising = next(number for number, text in enumerate(lines, start=1) if 'error("helper says no")' in text)
        calling = next(number for number, text in enumerate(lines, start=1) if text == "check_rows(1)")
        smoke = run(_catalogue(tmp_path, helper_fail), themes=LIGHT)
        renamed = _result(smoke, "renamed")
        assert renamed["status"] == "fail" and "helper says no" in str(renamed["error"])
        assert renamed["line"] == raising != calling

    @needs_julia
    @pytest.mark.parametrize(
        ("bad_block", "expected"),
        [
            ("other = DataFrame(a = [1, 2, 3])\n", "binds no df"),
            ("df = 42\n", "not a DataFrame"),
            ('error("broken sample")\ndf = DataFrame(a = [1, 2, 3])\n', "broken sample"),
        ],
    )
    def test_probe_failures_report_sample_failed(self, tmp_path: Path, bad_block: str, expected: str) -> None:
        source = replace_block(FAST_MAKIE_PASSING, bad_block)
        smoke = run(_catalogue(tmp_path, source), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.results, smoke.exit_code()) == ("fail", "sample_failed", [], 1)
        assert smoke.sample is not None and smoke.sample["status"] == "fail"
        assert expected in str(smoke.sample["error"])

    @needs_julia
    def test_non_numeric_matrix_and_no_perturbations_cases(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        matrix_spec = "# heatmap-correlation: Correlation Matrix\n\n## Data\n\n- `correlation_matrix` (matrix) - m\n"
        impl_mat = _catalogue(
            tmp_path / "mat", FAST_MAKIE_PASSING, spec_id="heatmap-correlation", spec_text=matrix_spec
        )
        smoke_mat = run(impl_mat, themes=LIGHT)
        assert (smoke_mat.status, smoke_mat.why, smoke_mat.exit_code()) == ("fail", "sample_failed", 1)
        assert smoke_mat.sample is not None and "numeric columns" in str(smoke_mat.sample["error"])

        monkeypatch.setattr(jl_smoke, "perturbations", lambda *_args, **_kwargs: [])
        smoke_empty = run(_catalogue(tmp_path / "nop", FAST_MAKIE_PASSING), themes=LIGHT)
        assert (smoke_empty.status, smoke_empty.why, smoke_empty.exit_code()) == (
            "skipped",
            "no_perturbations:table",
            0,
        )
        assert smoke_empty.sample is not None and smoke_empty.sample["status"] == "pass"
