"""Tests for agents/anyplot/code/profiles/r/smoke.py: R perturbation smoke run, pair, and selfcheck."""

from __future__ import annotations

import functools
import json
import os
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
from agents.anyplot.code.profiles.r import smoke as r_smoke
from agents.anyplot.code.profiles.r.form import R_CHECKER_VERSION
from agents.anyplot.code.profiles.r.smoke import (
    CLASSES_FILE,
    ROWS_FILE,
    TOOL_PAIR,
    TOOL_RUN,
    SmokeRun,
    constant_values,
    main,
    pair,
    r_error,
    read_probe,
    replace_block,
    rewrite_columns,
    run,
    selfcheck,
    smoke_source,
    table_csv,
)
from agents.anyplot.code.treesitter import Source, syntax_problems
from core.adaptability import CHECKER_VERSION
from core.palette import IMPRINT
from core.perturbation import Perturbation, perturbations
from core.smoke_run import Execution, code_sha256, pair_exit_code
from core.smoke_run import SmokeRun as CoreSmokeRun
from core.spec_roles import parse_roles


LIGHT = ("light",)

SPEC = """# bar-grouped: Grouped Bar Chart

## Data

- `category` (categorical) - Labels for each group of bars on the x-axis
- `group` (categorical) - The different series being compared
- `value` (numeric) - Heights of the bars

## Notes

- Minimal spec for the R smoke-run tests.
"""

TYPED_SPEC = """# typed-table: Typed Table Fixture

## Data

- `category` (categorical) - Category labels
- `group` (categorical) - Series labels
- `value` (numeric) - Continuous measure
- `count` (numeric) - Integer count
- `active` (categorical) - Boolean flag
- `day` (temporal) - Calendar date
- `stamp` (temporal) - Timestamp

## Notes

- Exercises every R probe class through perturbations and readr round-trip.
"""

PALETTE_R = 'IMPRINT_PALETTE <- c("' + '", "'.join(IMPRINT) + '")\n'

BASE_R_PASSING = (
    textwrap.dedent("""\
        THEME <- Sys.getenv("ANYPLOT_THEME", "light")
        PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
        """)
    + PALETTE_R
    + textwrap.dedent("""\
        CATEGORY <- "Quarter"  # role: category
        GROUP <- "Product line"  # role: group
        VALUE <- "Sales (thousand USD)"  # role: value

        # Data: replace this block with your own table
        df <- data.frame(
          "Quarter" = rep(c("Q1", "Q2", "Q3", "Q4"), times = 3),
          "Product line" = rep(c("Electronics", "Clothing", "Home"), each = 4),
          "Sales (thousand USD)" = c(245.5, 312.0, 287.25, 425.0, 178.0, 195.5, 285.0, 310.0, 125.0, 210.0, 195.0, 165.0),
          check.names = FALSE,
          stringsAsFactors = FALSE
        )

        # Plot: reads only df and the constants above
        vals <- df[[VALUE]]
        cats <- df[[CATEGORY]]
        grps <- df[[GROUP]]
        stopifnot(!is.null(vals), !is.null(cats), !is.null(grps), is.numeric(vals), nrow(df) >= 1L)
        grDevices::png(sprintf("plot-%s.png", THEME), width = 3200, height = 1800, bg = PAGE_BG)
        graphics::plot.new()
        graphics::rect(0.1, 0.1, 0.9, 0.9, col = IMPRINT_PALETTE[1])
        grDevices::dev.off()
        """)
)

TYPED_R_PASSING = (
    textwrap.dedent("""\
        THEME <- Sys.getenv("ANYPLOT_THEME", "light")
        PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
        """)
    + PALETTE_R
    + textwrap.dedent("""\
        CATEGORY <- "Category"  # role: category
        GROUP <- "Group"  # role: group
        VALUE <- "Value"  # role: value
        COUNT <- "Count"  # role: count
        ACTIVE <- "Active"  # role: active
        DAY <- "Day"  # role: day
        STAMP <- "Stamp"  # role: stamp

        # Data: replace this block with your own table
        df <- data.frame(
          Category = factor(c("Q1", "Q2", "Q1", "Q2", "Q1", "Q2")),
          Group = c("North", "North", "South", "South", "West", "West"),
          Value = c(10.5, 20.25, 15.0, 30.75, 12.0, 18.5),
          Count = 1:6,
          Active = c(TRUE, FALSE, TRUE, FALSE, TRUE, FALSE),
          Day = as.Date(c("2024-01-01", "2024-01-01", "2024-01-02", "2024-01-04", "2024-01-07", "2024-01-10")),
          Stamp = as.POSIXct(
            c(
              "2024-01-01 00:00:00",
              "2024-01-02 00:00:00",
              "2024-01-03 00:00:00",
              "2024-01-04 00:00:00",
              "2024-01-05 00:00:00",
              "2024-01-06 00:00:00"
            ),
            tz = "UTC"
          ),
          check.names = FALSE,
          stringsAsFactors = FALSE
        )

        # Plot: verify every round-tripped column class and draw on the canvas
        stopifnot(
          is.character(df[[CATEGORY]]) || is.factor(df[[CATEGORY]]),
          is.character(df[[GROUP]]),
          is.numeric(df[[VALUE]]),
          is.numeric(df[[COUNT]]),
          is.logical(df[[ACTIVE]]),
          inherits(df[[DAY]], "Date"),
          inherits(df[[STAMP]], "POSIXct")
        )
        grDevices::png(sprintf("plot-%s.png", THEME), width = 3200, height = 1800, bg = PAGE_BG)
        graphics::plot.new()
        graphics::points(seq_len(nrow(df)) / (nrow(df) + 1), rep(0.5, nrow(df)), col = IMPRINT_PALETTE[1])
        grDevices::dev.off()
        """)
)


@functools.lru_cache(maxsize=8)
def _has_r(*packages: str) -> bool:
    rscript = shutil.which("Rscript")
    if rscript is None:
        return False
    if not packages:
        return True
    checks = " && ".join(f'requireNamespace("{pkg}", quietly = TRUE)' for pkg in packages)
    # This runs while pytest collects the file: a slow or broken R must skip, not break collection.
    try:
        proc = subprocess.run(
            [rscript, "-e", f"quit(status = if ({checks}) 0L else 1L)"], capture_output=True, timeout=30
        )
    except OSError, subprocess.TimeoutExpired:
        return False
    return proc.returncode == 0


# Where a job installs R and its packages, it sets this so a missing piece fails the tests
# instead of skipping them silently, as ANYPLOT_REQUIRE_LIBRARIES does for the Python libraries.
R_REQUIRED = os.environ.get("ANYPLOT_REQUIRE_R") == "1"
needs_rscript = pytest.mark.skipif(not R_REQUIRED and not _has_r(), reason="needs Rscript")
needs_readr = pytest.mark.skipif(not R_REQUIRED and not _has_r("readr"), reason="needs Rscript and readr")
needs_ggplot2 = pytest.mark.skipif(
    not R_REQUIRED and not _has_r("ggplot2", "readr", "ragg"), reason="needs Rscript, ggplot2, readr, ragg"
)


def _catalogue(
    root: Path,
    source: str,
    *,
    library: str = "ggplot2",
    ext: str = ".R",
    spec_id: str = "bar-grouped",
    spec_text: str = SPEC,
) -> Path:
    spec_dir = root / "plots" / spec_id
    impl = spec_dir / "implementations" / "r" / f"{library}{ext}"
    impl.parent.mkdir(parents=True, exist_ok=True)
    (spec_dir / "specification.md").write_text(spec_text, encoding="utf-8")
    impl.write_text(source, encoding="utf-8")
    return impl


def _result(smoke: SmokeRun, name: str) -> dict[str, object]:
    (found,) = [item for item in smoke.results if item["name"] == name]
    return found


# --- Pure tests (run without Rscript) ---------------------------------------------------------


class TestRunFormAndConstants:
    def test_replace_block_swaps_only_lines_between_strict_markers(self) -> None:
        rewritten = replace_block(BASE_R_PASSING, 'df <- readr::read_csv("data.csv")')
        assert "# Data: replace this block with your own table\n" in rewritten
        assert '\ndf <- readr::read_csv("data.csv")\n\n# Plot: reads only df and the constants above\n' in rewritten
        assert "data.frame(" not in rewritten
        assert 'CATEGORY <- "Quarter"  # role: category' in rewritten
        assert 'grDevices::png(sprintf("plot-%s.png", THEME)' in rewritten
        assert syntax_problems(Source(rewritten, "r").tree) == []

    @pytest.mark.parametrize(
        ("code", "match"),
        [
            ("x <- 1\n# Plot\ny <- 2\n", "no # Data ... # Plot block"),
            ("# Plot\nx <- 1\n# Data\ndf <- data.frame(a = 1)\n", "no # Data ... # Plot block"),
            ("x <- (\n", "does not parse"),
        ],
    )
    def test_replace_block_rejects_missing_markers_or_bad_syntax(self, code: str, match: str) -> None:
        with pytest.raises(ValueError, match=match):
            replace_block(code, 'df <- readr::read_csv("data.csv")')

    def test_rewrite_columns_renames_single_vector_and_extra_constants_only(self) -> None:
        source = textwrap.dedent("""\
            TITLE <- "Quarter"
            CATEGORY <- "Quarter"  # role: category
            SERIES <- c(  # role: y
              "North",
              "KeepMe"
            )
            HELPER <- "Helper col"  # role: extra
            # Data
            df <- data.frame(Quarter = "Q1")
            # Plot
            labs(x = "Quarter")
            """)
        renames = {"Quarter": "Column 1 renamed", "North": 'Value "1" (k EUR)', "Helper col": "Column 4 renamed"}
        rewritten = rewrite_columns(source, renames)
        assert 'TITLE <- "Quarter"' in rewritten
        assert 'CATEGORY <- "Column 1 renamed"  # role: category' in rewritten
        assert '  "Value \\"1\\" (k EUR)",' in rewritten
        assert '  "KeepMe"' in rewritten
        assert "# role: y" in rewritten
        assert 'HELPER <- "Column 4 renamed"  # role: extra' in rewritten
        assert 'labs(x = "Quarter")' in rewritten
        assert syntax_problems(Source(rewritten, "r").tree) == []
        assert rewrite_columns(source, {}) == source
        assert constant_values(rewritten) == {"category": "Column 1 renamed", "y": ['Value "1" (k EUR)', "KeepMe"]}
        dup = 'A <- "First"  # role: x\nB <- "Second"  # role: x\n'
        assert constant_values(dup) == {"x": "Second"}

    def test_smoke_source_replaces_block_with_readr_loader_and_renames_constants(self) -> None:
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
        code = smoke_source(BASE_R_PASSING, renamed, kinds)

        assert "data.frame(" not in code
        assert 'df <- readr::read_csv(\n  "data.csv",' in code
        assert 'na = ""' in code
        for old_name, new_name in renamed.renames.items():
            assert f'"{old_name}"' not in code
            assert f'"{new_name}"' in code
            assert new_name in csv_text
        assert syntax_problems(Source(code, "r").tree) == []


class TestProbeAndCsvTypes:
    def test_read_probe_maps_every_r_class_to_perturbation_dtypes_and_unescapes(self, tmp_path: Path) -> None:
        classes = tmp_path / CLASSES_FILE
        rows = tmp_path / ROWS_FILE
        classes.write_text(
            "\n".join(
                [
                    "txt\tcharacter\tcharacter",
                    "txt_na\tcharacter\tcharacter",
                    "fac\tfactor\tfactor",
                    "int_clean\tinteger\tinteger",
                    "int_na\tinteger\tinteger",
                    "int64_col\tinteger64\tinteger64",
                    "dbl\tdouble\tnumeric",
                    "lgl_clean\tlogical\tlogical",
                    "lgl_na\tlogical\tlogical",
                    "dt\tDate\tDate",
                    "ts\tPOSIXct\tPOSIXct/POSIXt",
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
                            "Q1",
                            "10",
                            "10",
                            "3000000000",
                            "1.5",
                            "TRUE",
                            "TRUE",
                            "2024-01-01",
                            "2024-01-01T00:00:00.000000Z",
                        ]
                    ),
                    "\t".join(
                        [
                            r"a\tb\nc",
                            r"\N",
                            "Q2",
                            "-5",
                            r"\N",
                            "42",
                            r"\N",
                            "FALSE",
                            r"\N",
                            r"\N",
                            "2024-01-02T08:30:15.125000Z",
                        ]
                    ),
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        df, with_time = read_probe(classes, rows)
        assert with_time == {"dt": False, "ts": True}
        assert pd.api.types.is_string_dtype(df["txt"].dtype)
        assert df["txt"].tolist() == ["NA", "a\tb\nc"]
        assert df["txt_na"].iloc[0] == r"\n" and pd.isna(df["txt_na"].iloc[1])
        assert pd.api.types.is_string_dtype(df["fac"].dtype)
        assert df["int_clean"].dtype == np.dtype("int64")
        assert df["int_na"].dtype == pd.Int64Dtype() and pd.isna(df["int_na"].iloc[1])
        assert df["int64_col"].dtype == np.dtype("int64") and df["int64_col"].iloc[0] == 3_000_000_000
        assert df["dbl"].dtype == np.dtype("float64") and np.isnan(df["dbl"].iloc[1])
        assert df["lgl_clean"].dtype == np.dtype("bool") and df["lgl_clean"].tolist() == [True, False]
        assert df["lgl_na"].dtype == pd.BooleanDtype() and pd.isna(df["lgl_na"].iloc[1])
        assert pd.api.types.is_datetime64_any_dtype(df["dt"].dtype) and df["dt"].dt.tz is None
        assert pd.api.types.is_datetime64_any_dtype(df["ts"].dtype) and df["ts"].dt.tz is not None

        csv_text, kinds = table_csv(df, with_time)
        assert kinds == {
            "txt": "text",
            "txt_na": "text",
            "fac": "text",
            "int_clean": "integer",
            "int_na": "integer",
            "int64_col": "big-integer",
            "dbl": "number",
            "lgl_clean": "boolean",
            "lgl_na": "boolean",
            "dt": "date",
            "ts": "datetime",
        }
        assert "2024-01-01T00:00:00+00:00" in csv_text
        assert ",True," in csv_text and ",False," in csv_text

    def test_read_probe_handles_empty_rows_and_single_empty_string_column(self, tmp_path: Path) -> None:
        classes = tmp_path / CLASSES_FILE
        rows = tmp_path / ROWS_FILE
        classes.write_text("only\tcharacter\tcharacter\n", encoding="utf-8")
        rows.write_text("", encoding="utf-8")
        empty_df, _ = read_probe(classes, rows)
        assert list(empty_df.columns) == ["only"] and len(empty_df) == 0

        rows.write_text("\na\n", encoding="utf-8")
        one_col, _ = read_probe(classes, rows)
        assert one_col["only"].tolist() == ["", "a"]


class TestErrorExtraction:
    def test_r_error_extracts_base_and_rlang_messages_and_lines(self, tmp_path: Path) -> None:
        script = tmp_path / "ggplot2.R"
        script.write_text("x <- 1\n", encoding="utf-8")

        msg, line = r_error('Error in 1 + "a" : non-numeric argument to binary operator\nExecution halted\n', script)
        assert (msg, line) == ('Error in 1 + "a" : non-numeric argument to binary operator', None)

        rlang_stderr = (
            "\nAttaching package: 'dplyr'\n\n"
            "\x1b[1mError in `mutate()`:\x1b[22m\n"
            'i In argument: `b = .data[["missing"]]`.\n'
            'Caused by error in `.data[["missing"]]`:\n'
            "! Column `missing` not found in `.data`.\n"
            "Backtrace:\n"
            "  1. dplyr::mutate(...)\n"
            "Execution halted\n"
        )
        msg2, line2 = r_error(rlang_stderr, script)
        assert line2 is None
        assert msg2 == (
            'Error in `mutate()`: i In argument: `b = .data[["missing"]]`. '
            'Caused by error in `.data[["missing"]]`: ! Column `missing` not found in `.data`.'
        )

        with_line, found_line = r_error(f"Error in fn() at {script.name}:14:3:\n  bad value\nCalls: fn\n", script)
        assert found_line == 14 and with_line == f"Error in fn() at {script.name}:14:3: bad value"

        # The two forms Rscript 4.3 prints for a parse error and a stop(): neither carries a line.
        parse_msg, parse_line = r_error("Error: unexpected '}' in:\n\"y <- (2 +\nz <- }\"\nExecution halted\n", script)
        assert parse_line is None and parse_msg is not None and parse_msg.startswith("Error: unexpected '}' in:")
        time_msg, time_line = r_error("Error: 12:30:00 is not a valid time\nExecution halted\n", script)
        assert (time_msg, time_line) == ("Error: 12:30:00 is not a valid time", None)


class TestRecordsSkipsAndSelfcheckWithoutR:
    def test_r_execution_env_scrubs_runner_variables_and_pins_a_utf8_locale(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("GITHUB_TOKEN", "x")
        monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_TOKEN", "x")
        monkeypatch.setenv("LANG", "C")
        monkeypatch.setenv("LC_ALL", "C")
        env = r_smoke.r_execution_env("dark")
        assert "GITHUB_TOKEN" not in env and "ACTIONS_ID_TOKEN_REQUEST_TOKEN" not in env
        assert (env["LANG"], env["LC_ALL"], env["ANYPLOT_THEME"]) == ("C.UTF-8", "C.UTF-8", "dark")

    def test_record_keys_match_python_smoke_run_with_r_metadata(self, tmp_path: Path) -> None:
        impl = _catalogue(tmp_path, BASE_R_PASSING, spec_id="choropleth-basic")
        smoke = run(impl, themes=LIGHT)
        record = smoke.to_dict()
        py_keys = set(CoreSmokeRun(impl, "matplotlib", LIGHT).to_dict())
        assert set(record) == py_keys
        assert record["v"] == 1
        assert record["tool"] == TOOL_RUN
        assert record["checker_version"] == R_CHECKER_VERSION
        assert R_CHECKER_VERSION != CHECKER_VERSION
        assert record["language"] == "r"
        assert record["library"] == "ggplot2"
        assert record["code_sha256"] == code_sha256(BASE_R_PASSING)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "shape:excluded", 0)

    @pytest.mark.parametrize(
        ("spec_id", "why"), [("maze-circular", "shape:generated"), ("choropleth-basic", "shape:excluded")]
    )
    def test_generated_and_excluded_shapes_skip_without_r(self, tmp_path: Path, spec_id: str, why: str) -> None:
        impl = _catalogue(tmp_path, BASE_R_PASSING, spec_id=spec_id)
        smoke = run(impl, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.sample, smoke.exit_code()) == ("skipped", why, None, 0)

    def test_network_shape_skips_without_r(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        impl = _catalogue(tmp_path, BASE_R_PASSING)
        monkeypatch.setattr(r_smoke, "spec_context", lambda *_args, **_kwargs: ("net-spec", [], "network"))
        smoke = run(impl, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.sample, smoke.exit_code()) == ("skipped", "shape:network", None, 0)

    def test_no_strict_data_block_and_static_failed_skip_without_r(self, tmp_path: Path) -> None:
        no_block = BASE_R_PASSING.replace("# Data:", "# --- Data ---")
        smoke = run(_catalogue(tmp_path / "nb", no_block), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "no_block", 0)

        bad_palette = BASE_R_PASSING.replace(PALETTE_R, 'IMPRINT_PALETTE <- c("#009E73", "#C475FD")\n')
        skipped = run(_catalogue(tmp_path / "sf", bad_palette), themes=LIGHT, skip_if_static_fails=True)
        assert (skipped.status, skipped.why, skipped.exit_code()) == ("skipped", "static_failed", 0)
        assert skipped.to_dict()["static_status"] == "fail"

    def test_non_r_library_skips_with_not_r(self, tmp_path: Path) -> None:
        py_file = tmp_path / "matplotlib.py"
        py_file.write_text("import matplotlib\n", encoding="utf-8")
        smoke = run(py_file, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "not_r", 0)

    @pytest.mark.parametrize(
        ("file_name", "library", "rscript", "message"),
        [
            ("missing.R", "ggplot2", None, "cannot read the source"),
            ("plot.R", None, None, "pass --library"),
            ("plot.R", "excel", None, "unknown library"),
            ("plot.R", "ggplot2", "/nonexistent/Rscript", "no Rscript interpreter"),
        ],
    )
    def test_runner_errors_exit_with_code_2(
        self, tmp_path: Path, file_name: str, library: str | None, rscript: str | None, message: str
    ) -> None:
        spec = _catalogue(tmp_path, BASE_R_PASSING).parents[2] / "specification.md"
        source = tmp_path / file_name
        if file_name == "plot.R":
            source.write_text(BASE_R_PASSING, encoding="utf-8")
        smoke = run(source, spec_path=spec, library=library, rscript=rscript, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "runner_error", 2)
        assert message in str(smoke.error)

    @pytest.mark.parametrize("themes", [(), ("light", "sepia")])
    def test_no_theme_or_an_unknown_one_is_a_runner_error_never_a_pass(
        self, tmp_path: Path, themes: tuple[str, ...]
    ) -> None:
        impl = _catalogue(tmp_path, BASE_R_PASSING)
        smoke = run(impl, themes=themes)
        assert (smoke.status, smoke.why, smoke.exit_code(), smoke.results) == ("skipped", "runner_error", 2, [])
        record = pair(impl, impl, tmp_path / "pair", themes=themes)
        assert record["status"] == "error" and "nonempty subset" in str(record["new"])

    def test_advisory_missing_nullable_failure_does_not_fail_smoke_run_record(self, tmp_path: Path) -> None:
        impl = _catalogue(tmp_path, BASE_R_PASSING)
        smoke = SmokeRun(
            impl,
            "ggplot2",
            LIGHT,
            spec_id="bar-grouped",
            source=BASE_R_PASSING,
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
                },
                {
                    "name": "missing_nullable",
                    "description": "advisory missing",
                    "advisory": True,
                    "status": "fail",
                    "rows": 12,
                    "theme": "light",
                    "error": "Error: NA in category",
                    "line": None,
                    "code": None,
                    "canvas": None,
                    "stale_labels": [],
                    "seconds": 0.1,
                },
            ],
        )
        smoke.status, smoke.why = ("fail", "perturbation_failed") if smoke.failed else ("pass", "-")
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("pass", "-", 0)
        assert smoke.failed == []
        assert smoke.advisory_failed == ["missing_nullable"]

    def test_pair_rejects_non_r_library_and_missing_rscript(self, tmp_path: Path) -> None:
        non_r = pair(tmp_path / "matplotlib.py", tmp_path / "prev.py", tmp_path / "out", themes=LIGHT)
        assert (non_r["tool"], non_r["status"], non_r["why"], pair_exit_code(non_r)) == (
            TOOL_PAIR,
            "error",
            "new_render_failed",
            2,
        )

        no_bin = pair(
            tmp_path / "ggplot2.R", tmp_path / "prev.R", tmp_path / "out2", themes=LIGHT, rscript="/nonexistent/Rscript"
        )
        assert (no_bin["status"], pair_exit_code(no_bin)) == ("error", 2)

    def test_selfcheck_logs_attempts_and_exit_codes_without_r(self, tmp_path: Path) -> None:
        impl = _catalogue(tmp_path, BASE_R_PASSING)
        log = tmp_path / "log.jsonl"
        static_out = tmp_path / "static.json"
        smoke_out = tmp_path / "smoke.json"
        passing = SmokeRun(impl, "ggplot2", LIGHT, spec_id="bar-grouped", source=BASE_R_PASSING, status="pass", why="-")

        code, lines = selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: passing)
        assert code == 0 and lines[-1] == "selfcheck attempt 1: pass"
        entry = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
        assert (entry["attempt"], entry["static"], entry["smoke"], entry["smoke_why"]) == (1, "pass", "pass", "-")
        assert json.loads(static_out.read_text(encoding="utf-8"))["version"] == R_CHECKER_VERSION
        assert json.loads(smoke_out.read_text(encoding="utf-8"))["checker_version"] == R_CHECKER_VERSION

        skipped_shape = SmokeRun(impl, "ggplot2", LIGHT, status="skipped", why="shape:generated")
        assert (
            selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: skipped_shape)[0] == 0
        )

        skipped_block = SmokeRun(impl, "ggplot2", LIGHT, status="skipped", why="no_block")
        assert (
            selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: skipped_block)[0] == 1
        )

        err_run = SmokeRun(impl, "ggplot2", LIGHT, status="skipped", why="runner_error")
        assert selfcheck(impl, log=log, static_out=static_out, smoke_out=smoke_out, runner=lambda _: err_run)[0] == 2

        assert selfcheck(tmp_path / "unknown.R", log=log)[0] == 2

    def test_cli_writes_json_and_returns_expected_exit_codes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = tmp_path / "out" / "smoke.json"
        excluded = _catalogue(tmp_path, BASE_R_PASSING, spec_id="choropleth-basic")
        assert main(["run", str(excluded), "--out", str(out)]) == 0
        payload = json.loads(out.read_text(encoding="utf-8"))
        assert (payload["status"], payload["why"], payload["language"]) == ("skipped", "shape:excluded", "r")
        assert "skipped (shape:excluded)" in capsys.readouterr().out

        assert main(["run", str(tmp_path / "missing.R"), "--library", "ggplot2", "--out", str(out)]) == 2
        assert json.loads(out.read_text(encoding="utf-8"))["why"] == "runner_error"


# --- Execution tests (skip when Rscript or packages are absent) -------------------------------


class TestExecutionWithR:
    @needs_readr
    def test_typed_probe_and_perturbations_round_trip_through_rscript(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        impl = _catalogue(tmp_path, TYPED_R_PASSING, spec_id="typed-table", spec_text=TYPED_SPEC)
        monkeypatch.chdir(tmp_path)
        keep_dir = Path("kept_rel")
        smoke = run(impl, themes=LIGHT, keep=keep_dir)
        record = smoke.to_dict()
        assert (smoke.status, smoke.why, smoke.exit_code(), smoke.failed) == ("pass", "-", 0, [])
        assert record["sample"] == {
            "status": "pass",
            "rows": 6,
            "columns": {
                "category": "Category",
                "group": "Group",
                "value": "Value",
                "count": "Count",
                "active": "Active",
                "day": "Day",
                "stamp": "Stamp",
            },
            "error": None,
            "line": None,
        }
        names = [str(r["name"]) for r in smoke.results]
        assert "renamed" in names and "scaled" in names and "missing_number" in names and "missing_nullable" in names
        assert _result(smoke, "renamed")["canvas"] == {"light": "3200x1800"}
        kept_scripts = list((tmp_path / keep_dir).glob("*-renamed-light/ggplot2.R"))
        assert len(kept_scripts) == 1
        kept_code = kept_scripts[0].read_text(encoding="utf-8")
        assert 'readr::read_csv(\n  "data.csv",' in kept_code
        assert "data.frame(" not in kept_code

    @needs_readr
    def test_single_group_crash_is_caught_by_smoke_run(self, tmp_path: Path) -> None:
        unguarded = BASE_R_PASSING.replace(
            "grDevices::png(", 'if (length(unique(grps)) < 2L) stop("expected at least two groups")\ngrDevices::png('
        )
        smoke = run(_catalogue(tmp_path, unguarded), themes=LIGHT)
        assert smoke.to_dict()["static_status"] == "pass"
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        assert "single_group" in smoke.failed
        assert "expected at least two groups" in str(_result(smoke, "single_group")["error"])

    @needs_readr
    def test_nonzero_exit_after_writing_valid_png_still_fails(self, tmp_path: Path) -> None:
        post_fail = BASE_R_PASSING + '\nstop("boom after saving png")\n'
        smoke = run(_catalogue(tmp_path, post_fail), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        renamed = _result(smoke, "renamed")
        assert renamed["status"] == "fail"
        assert "Error: boom after saving png" in str(renamed["error"])

    @needs_readr
    def test_wrong_canvas_size_fails_execution(self, tmp_path: Path) -> None:
        wrong_size = BASE_R_PASSING.replace("width = 3200, height = 1800", "width = 3000, height = 1700")
        smoke = run(_catalogue(tmp_path, wrong_size), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        renamed = _result(smoke, "renamed")
        assert renamed["status"] == "fail"
        assert renamed["error"] == "canvas 3000x1700, target 3200x1800 (+-16 px)"

    @needs_readr
    def test_exit_zero_without_writing_png_fails_execution(self, tmp_path: Path) -> None:
        lines = [line for line in BASE_R_PASSING.splitlines() if not line.startswith(("grDevices::", "graphics::"))]
        no_png = "\n".join(lines) + "\n"
        smoke = run(_catalogue(tmp_path, no_png), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        renamed = _result(smoke, "renamed")
        assert renamed["status"] == "fail"
        assert renamed["error"] == "no plot-light.png written"

    @needs_readr
    def test_a_kept_directory_never_passes_on_an_earlier_runs_png(self, tmp_path: Path) -> None:
        keep = tmp_path / "kept"
        first = run(_catalogue(tmp_path / "a", BASE_R_PASSING), themes=LIGHT, keep=keep)
        assert first.status == "pass"
        lines = [line for line in BASE_R_PASSING.splitlines() if not line.startswith(("grDevices::", "graphics::"))]
        second = run(_catalogue(tmp_path / "b", "\n".join(lines) + "\n"), themes=LIGHT, keep=keep)
        assert second.status == "fail"
        assert _result(second, "renamed")["error"] == "no plot-light.png written"

    @needs_readr
    def test_dark_theme_failure_is_reported_under_both_themes(self, tmp_path: Path) -> None:
        dark_fail = BASE_R_PASSING.replace(
            "grDevices::png(", 'if (THEME == "dark") stop("dark theme broken")\ngrDevices::png('
        )
        smoke = run(_catalogue(tmp_path, dark_fail), themes=("light", "dark"))
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "perturbation_failed", 1)
        renamed = _result(smoke, "renamed")
        assert renamed["status"] == "fail" and renamed["theme"] == "dark"
        assert "Error: dark theme broken" in str(renamed["error"])

    @needs_readr
    def test_missing_nullable_failure_is_advisory_in_real_execution(self, tmp_path: Path) -> None:
        reject_nullable_na = BASE_R_PASSING.replace(
            "grDevices::png(", 'if (anyNA(cats) || anyNA(grps)) stop("no missing categories allowed")\ngrDevices::png('
        )
        smoke = run(_catalogue(tmp_path, reject_nullable_na), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("pass", "-", 0)
        assert smoke.failed == []
        assert smoke.advisory_failed == ["missing_nullable"]
        assert "no missing categories allowed" in str(_result(smoke, "missing_nullable")["error"])

    @needs_rscript
    @pytest.mark.parametrize(
        ("bad_block", "expected"),
        [
            ("other <- data.frame(a = 1:3)\n", "binds no df"),
            ("df <- 42\n", "not a data.frame"),
            ('stop("broken sample")\ndf <- data.frame(a = 1:3)\n', "Error: broken sample"),
        ],
    )
    def test_probe_failures_report_sample_failed(self, tmp_path: Path, bad_block: str, expected: str) -> None:
        source = replace_block(BASE_R_PASSING, bad_block)
        smoke = run(_catalogue(tmp_path, source), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.results, smoke.exit_code()) == ("fail", "sample_failed", [], 1)
        assert smoke.sample is not None and smoke.sample["status"] == "fail"
        assert expected in str(smoke.sample["error"])

    @needs_rscript
    def test_probe_that_outlives_the_timeout_is_killed_and_reported(self, tmp_path: Path) -> None:
        source = BASE_R_PASSING.replace("df <- data.frame(", "Sys.sleep(30)\ndf <- data.frame(", 1)
        smoke = run(_catalogue(tmp_path, source), themes=LIGHT, timeout=2)
        assert (smoke.status, smoke.why) == ("fail", "sample_failed")
        assert smoke.sample is not None and "timed out" in str(smoke.sample["error"])

    @needs_readr
    def test_missing_cells_in_the_sample_round_trip_through_the_probe(self, tmp_path: Path) -> None:
        source = BASE_R_PASSING.replace('"Clothing", "Home"), each = 4)', '"Clothing", NA), each = 4)').replace(
            "c(245.5, 312.0,", "c(NA, 312.0,"
        )
        assert source != BASE_R_PASSING
        smoke = run(_catalogue(tmp_path, source), themes=LIGHT)
        assert smoke.sample is not None and smoke.sample["status"] == "pass" and smoke.sample["rows"] == 12
        assert (smoke.status, smoke.failed) == ("pass", [])

    @needs_readr
    def test_non_ascii_column_name_passes_when_the_parent_locale_is_c(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # The run must not depend on the caller's locale: R in the C locale escapes `°` in names.
        monkeypatch.setenv("LANG", "C")
        monkeypatch.setenv("LC_ALL", "C")
        source = BASE_R_PASSING.replace("Sales (thousand USD)", "Temperature (°C)")
        smoke = run(_catalogue(tmp_path, source), themes=LIGHT)
        assert (smoke.status, smoke.failed) == ("pass", [])
        assert smoke.sample is not None and smoke.sample["columns"]["value"] == "Temperature (°C)"

    @needs_rscript
    def test_no_perturbations_skips_after_successful_probe(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(r_smoke, "perturbations", lambda *_args, **_kwargs: [])
        smoke = run(_catalogue(tmp_path, BASE_R_PASSING), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "no_perturbations:table", 0)
        assert smoke.sample is not None and smoke.sample["status"] == "pass"

    @needs_rscript
    def test_pair_compares_identical_different_and_failing_r_renders(self, tmp_path: Path) -> None:
        new_file = tmp_path / "new" / "ggplot2.R"
        prev_file = tmp_path / "prev" / "ggplot2.R"
        new_file.parent.mkdir()
        prev_file.parent.mkdir()
        new_file.write_text(BASE_R_PASSING, encoding="utf-8")
        prev_file.write_text(BASE_R_PASSING, encoding="utf-8")

        same = pair(new_file, prev_file, tmp_path / "pair_same", themes=LIGHT)
        assert (same["status"], same["why"], pair_exit_code(same)) == ("identical", "-", 0)
        assert (tmp_path / "pair_same" / "new" / "plot-light.png").is_file()

        prev_file.write_text(BASE_R_PASSING.replace("#FAF8F1", "#000000"), encoding="utf-8")
        diff = pair(new_file, prev_file, tmp_path / "pair_diff", themes=LIGHT)
        assert (diff["status"], diff["why"], pair_exit_code(diff)) == ("different", "identity_light", 1)

        prev_file.write_text(BASE_R_PASSING.replace("#1A1A17", "#000000"), encoding="utf-8")
        dark_diff = pair(new_file, prev_file, tmp_path / "pair_dark_diff", themes=("light", "dark"))
        assert (dark_diff["status"], dark_diff["why"], pair_exit_code(dark_diff)) == ("different", "identity_dark", 1)

        prev_file.write_text('stop("broken predecessor")\n', encoding="utf-8")
        broken = pair(new_file, prev_file, tmp_path / "pair_err", themes=LIGHT)
        assert (broken["status"], broken["why"], pair_exit_code(broken)) == ("error", "prev_render_failed", 2)

    @needs_rscript
    def test_non_numeric_matrix_df_fails_sample_instead_of_runner_error(self, tmp_path: Path) -> None:
        matrix_spec = "# heatmap-correlation: Correlation Matrix\n\n## Data\n\n- `correlation_matrix` (matrix) - m\n"
        impl = _catalogue(tmp_path, BASE_R_PASSING, spec_id="heatmap-correlation", spec_text=matrix_spec)
        smoke = run(impl, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("fail", "sample_failed", 1)
        assert smoke.sample is not None and "numeric columns" in str(smoke.sample["error"])

    @needs_ggplot2
    def test_ggplot2_and_ragg_smoke_run_passes(self, tmp_path: Path) -> None:
        ggplot_code = (
            textwrap.dedent("""\
                library(ggplot2)
                library(ragg)

                THEME <- Sys.getenv("ANYPLOT_THEME", "light")
                PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
                INK <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
                """)
            + PALETTE_R
            + textwrap.dedent("""\
                QUARTER <- "Quarter"  # role: category
                PRODUCT_LINE <- "Product line"  # role: group
                SALES <- "Sales (thousand USD)"  # role: value

                # Data: replace this block with your own table
                df <- tibble::tibble(
                  !!QUARTER := rep(c("Q1", "Q2", "Q3", "Q4"), times = 3),
                  !!PRODUCT_LINE := rep(c("Electronics", "Clothing", "Home"), each = 4),
                  !!SALES := c(245, 312, 287, 425, 178, 195, 285, 310, 125, 210, 195, 165)
                )

                # Plot: reads only df and the constants above
                p <- ggplot(df, aes(x = .data[[QUARTER]], y = .data[[SALES]], fill = .data[[PRODUCT_LINE]])) +
                  geom_col(position = position_dodge(width = 0.8), width = 0.75, na.rm = TRUE) +
                  scale_fill_manual(values = IMPRINT_PALETTE, na.value = INK) +
                  labs(x = QUARTER, y = SALES, fill = PRODUCT_LINE, title = "bar-grouped · r · ggplot2 · anyplot.ai") +
                  theme_minimal(base_size = 8) +
                  theme(plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG))

                ggsave(
                  filename = sprintf("plot-%s.png", THEME),
                  plot = p,
                  device = ragg::agg_png,
                  width = 8,
                  height = 4.5,
                  units = "in",
                  dpi = 400
                )
                """)
        )
        smoke = run(_catalogue(tmp_path, ggplot_code), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.exit_code(), smoke.failed) == ("pass", "-", 0, [])


class TestPoolThreads:
    def test_run_forms_are_built_before_the_pool_and_never_on_its_threads(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """tree-sitter parses (`smoke_source`) on the calling thread; the pool threads only run Rscript."""
        _guard_parse(monkeypatch)
        real = r_smoke.smoke_source
        monkeypatch.setattr(r_smoke, "execute", lambda *_a, **_k: Execution(returncode=1, stderr="", seconds=0.1))
        df = pd.DataFrame({"Quarter": ["Q1"], "Product line": ["A"], "Sales (thousand USD)": [1.0]})
        item = Perturbation("renamed", "renamed columns", df, {})
        tasks = [r_smoke._Task(1, item, theme) for theme in ("light", "dark")]
        r_smoke._prepare(tasks, BASE_R_PASSING, {})
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(
                pool.map(lambda t: r_smoke._execute_task(t, BASE_R_PASSING, "ggplot2", "Rscript", tmp_path, 5.0), tasks)
            )
        _, kinds = table_csv(df, {})
        expected = real(BASE_R_PASSING, item, kinds)
        assert [t.code for t in tasks] == [expected, expected]
        assert (tmp_path / "01-renamed-dark" / "ggplot2.R").read_text(encoding="utf-8") == expected
        assert all(t.error for t in tasks)

    @needs_rscript
    def test_a_whole_run_parses_on_the_calling_thread_only(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _guard_parse(monkeypatch)
        smoke = run(_catalogue(tmp_path, BASE_R_PASSING), themes=LIGHT, workers=2)
        assert (smoke.status, smoke.failed) == ("pass", [])


def _guard_parse(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every tree-sitter parse off the calling thread fail the test."""
    caller = threading.get_ident()
    real = treesitter.parse

    def guarded(code: str, grammar: treesitter.Grammar) -> Tree:
        assert threading.get_ident() == caller, "tree-sitter parsed on a pool thread"
        return real(code, grammar)

    monkeypatch.setattr(treesitter, "parse", guarded)
