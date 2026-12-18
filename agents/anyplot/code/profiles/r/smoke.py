"""The perturbation smoke run for R (ggplot2) implementations.

The R counterpart of `core/smoke_run.py` (`docs/concepts/adaptable-code.md`,
"Perturbation smoke run"). It composes the static R checker (`form.py`), the
language-neutral table perturbations (`core.perturbation`), the chat's canonical
`data.csv` writer and typed `readr::read_csv` loader (`prepare.cell_texts`,
`kinds.read_kinds`, `loader.loader_statement`), the canvas check (`core.canvas`),
and the execution helpers of `core.smoke_run`.

Three commands (matching `core.smoke_run`'s arguments, JSON records and exit codes):

* `run SOURCE`: runs the head and `# Data` block once under `ANYPLOT_THEME=light`
  with a base-R-only epilogue that writes `df` and each column's R class to tab-
  separated files, reconstructs a typed pandas `DataFrame`, builds the perturbed
  tables with `core.perturbation.perturbations`, writes each table as canonical
  `data.csv`, replaces the `# Data` block with `loader_statement(...)`, rewrites
  every `# role:` constant through `perturbation.renames`, and runs `Rscript`
  once per theme in a fresh directory. Exit 0 on pass or skipped, 1 on fail, 2 on
  `runner_error`.
* `pair --new NEW --prev PREV --out-dir DIR`: renders both R sources unchanged in
  one environment and compares the raw PNGs per theme with `core.render_identity`.
  Exit 0 identical, 1 different, 2 error.
* `selfcheck SOURCE`: runs `form.check` and `run` in one command and appends one
  attempt entry to a JSON-lines log. Exit 0 when the static check passes (or is
  excluded) and the smoke run passes or skips for `shape:*` or `no_perturbations:*`.

Usage::

    python -m agents.anyplot.code.profiles.r.smoke run plots/line-basic/implementations/r/ggplot2.R
    python -m agents.anyplot.code.profiles.r.smoke pair --new NEW.R --prev PREV.R --out-dir /tmp/pair
    python -m agents.anyplot.code.profiles.r.smoke selfcheck plots/line-basic/implementations/r/ggplot2.R
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_integer_dtype, is_numeric_dtype, is_object_dtype

from core.adaptability import DATA_MARKER, EXTRA_ROLE, PLOT_MARKER, RULE_CLASSES, Record, spec_context
from core.canvas import TOLERANCE, NotAPngError, check_png, png_size
from core.constants import LIBRARY_LANGUAGES
from core.perturbation import Perturbation, perturbations
from core.render_identity import compare
from core.smoke_run import (
    DEFAULT_SELFCHECK_LOG,
    DEFAULT_SELFCHECK_SMOKE,
    DEFAULT_SELFCHECK_STATIC,
    DEFAULT_TIMEOUT,
    DEFAULT_WORKERS,
    PROBE_THEME,
    RECORD_VERSION,
    SELFCHECK_SKIP_PREFIXES,
    SKIPPED_SHAPES,
    THEMES,
    code_sha256,
    execute,
    execution_env,
    language_of,
    pair_exit_code,
    pair_summary,
    source_line,
)
from core.smoke_run import SmokeRun as CoreSmokeRun
from core.utils import line_map

from ....data.kinds import ColumnKind, read_kinds
from ....data.prepare import cell_texts
from ....schemas import ColumnDtype
from ...treesitter import Source, column, first_line, r_arguments, r_string_value, r_unwrap, syntax_problems
from .form import LIBRARY, R_CHECKER_VERSION, check, check_source, column_constants, r_string_vector
from .loader import DATA_FILE, loader_statement, r_literal


LIBRARIES = (LIBRARY,)
LANGUAGE = "r"
DEFAULT_RSCRIPT = "Rscript"
TOOL_RUN = "agents.anyplot.code.profiles.r.smoke run"
TOOL_PAIR = "agents.anyplot.code.profiles.r.smoke pair"
CLASSES_FILE = "sample_classes.tsv"
ROWS_FILE = "sample_rows.tsv"
_MAX_ERROR_CHARS = 300
_MISSING_TOKEN = r"\N"
_UNESCAPE_MAP = {"\\": "\\", "t": "\t", "n": "\n", "r": "\r"}
_UNESCAPE_RE = re.compile(r"\\([\\tnr])")
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_ERROR_START = re.compile(r"^Error(?:\s+in\b|\s*:)")
_ERROR_STOP = re.compile(r"^(?:Backtrace:|Calls:|Execution halted\b|In addition:|Warning messages?:)")
_FILE_LINE = re.compile(r"(?P<file>[^\s:#\"'()]+)[#:](?P<line>\d+)(?::\d+)?")


def library_of(path: Path) -> str | None:
    """The R library a catalogue implementation file belongs to (its stem), or None."""
    return path.stem if path.stem in LIBRARIES else None


R_LOCALE = "C.UTF-8"


def r_execution_env(theme: str) -> dict[str, str]:
    """`core.smoke_run.execution_env` with a UTF-8 locale, as the chat's R run and the pipeline's runner have.

    Without one, R in the C locale writes a column name such as `Temperature (°C)` with its
    bytes escaped, the probe's names stop matching the constants, and every table fails for a
    reason the file does not have.
    """
    return {**execution_env(theme), "LANG": R_LOCALE, "LC_ALL": R_LOCALE}


def _themes_problem(themes: Sequence[str]) -> str | None:
    """Why `themes` cannot drive a run (empty, or a name outside `THEMES`), or None."""
    if not themes or any(theme not in THEMES for theme in themes):
        return f"themes must be a nonempty subset of {', '.join(THEMES)}, not {list(themes)!r}"
    return None


def _same_file(name: str, script: Path) -> bool:
    return os.path.realpath(os.path.join(script.parent, name)) == os.path.realpath(script)


def r_error(stderr: str, script: Path) -> tuple[str | None, int | None]:
    """Extract R's first error message (`Error in ...` / `Error: ...`) and, when present, its line in `script`."""
    clean = _ANSI_RE.sub("", stderr)
    lines = clean.splitlines()
    starts = [idx for idx, text in enumerate(lines) if _ERROR_START.match(text.strip())]
    start = starts[0] if starts else None
    scope = "\n".join(lines[: starts[1]]) if len(starts) > 1 else clean

    # Rscript prints no line for a runtime or a parse error unless source references are kept,
    # so only a `file:line` that names the script itself counts; a bare `Error: 12:30:00 ...`
    # is message text, not a position.
    line: int | None = None
    for match in _FILE_LINE.finditer(scope):
        if _same_file(match["file"], script):
            line = int(match["line"])

    message: str | None = None
    if start is not None:
        parts = [lines[start].strip()]
        for raw in lines[start + 1 :]:
            stripped = raw.strip()
            if not stripped or _ERROR_STOP.match(stripped):
                break
            parts.append(stripped)
        message = " ".join(parts)
    else:
        tail = [stripped for raw in lines if (stripped := raw.strip()) and stripped != "Execution halted"]
        if not tail:
            tail = [stripped for raw in lines if (stripped := raw.strip())]
        message = tail[-1] if tail else None

    if message is not None and len(message) > _MAX_ERROR_CHARS:
        message = message[: _MAX_ERROR_CHARS - 1] + "…"
    return message, line


# --- source mutations and canonical table serialization ---------------------------------------


def _strict_block(src: Source) -> tuple[int, int] | None:
    """1-based `(data_line, plot_line)` of the strict column-0 `# Data` and `# Plot` markers, or None."""
    data_lines: list[int] = []
    plot_lines: list[int] = []
    for node in src.root.children:
        if node.type != "comment" or column(node) != 0:
            continue
        text = src.text(node)
        line = first_line(node)
        if DATA_MARKER.match(text):
            data_lines.append(line)
        elif PLOT_MARKER.match(text):
            plot_lines.append(line)
    if not data_lines:
        return None
    after = [line for line in plot_lines if line > data_lines[0]]
    return (data_lines[0], after[0]) if after else None


def constant_values(source: str) -> dict[str, str | list[str]]:
    """Map each non-extra `# role:` constant's role to its literal column name or list of column names."""
    src = Source(source, "r")
    if syntax_problems(src.tree, limit=1):
        return {}
    values: dict[str, str | list[str]] = {}
    for constant in column_constants(src):
        if constant.role == EXTRA_ROLE:
            continue
        unwrapped = r_unwrap(constant.value)
        single = r_string_value(src, unwrapped)
        if single is not None:
            values[constant.role] = single
            continue
        vec = r_string_vector(src, unwrapped)
        if vec is not None:
            values[constant.role] = list(vec)
    return values


def replace_block(source: str, replacement: str) -> str:
    """Replace the statements between the strict `# Data` and `# Plot` markers; both markers stay."""
    src = Source(source, "r")
    problems = syntax_problems(src.tree, limit=1)
    if problems:
        raise ValueError(f"the source does not parse: {problems[0].message()}")
    block = _strict_block(src)
    if block is None:
        raise ValueError("the source has no # Data ... # Plot block")
    start, end = block
    lines = source.splitlines(keepends=True)
    body = replacement if replacement.endswith("\n") else replacement + "\n"
    return "".join(lines[:start]) + body + "\n" + "".join(lines[end - 1 :])


def rewrite_columns(source: str, renames: Mapping[str, str]) -> str:
    """Rewrite every `# role:` constant's string value(s), `# role: extra` included, through `renames`."""
    src = Source(source, "r")
    problems = syntax_problems(src.tree, limit=1)
    if problems:
        raise ValueError(f"the source does not parse: {problems[0].message()}")
    if not renames:
        return source
    edits: list[tuple[int, int, str]] = []
    for constant in column_constants(src):
        val = r_unwrap(constant.value)
        single = r_string_value(src, val)
        if single is not None:
            if single in renames:
                span = src.node_span(val)
                edits.append((span.start, span.end, r_literal(renames[single])))
            continue
        if r_string_vector(src, val) is not None:
            for arg in r_arguments(src, val):
                if arg.value is None:
                    continue
                item_node = r_unwrap(arg.value)
                item_text = r_string_value(src, item_node)
                if item_text is not None and item_text in renames:
                    span = src.node_span(item_node)
                    edits.append((span.start, span.end, r_literal(renames[item_text])))
    for start, end, text in sorted(edits, reverse=True):
        source = source[:start] + text + source[end:]
    return source


def _column_dtype(series: pd.Series) -> ColumnDtype:
    if is_bool_dtype(series.dtype):
        return "boolean"
    if is_integer_dtype(series.dtype):
        return "integer"
    if is_numeric_dtype(series.dtype):
        return "number"
    if is_datetime64_any_dtype(series.dtype):
        return "datetime"
    if is_object_dtype(series.dtype):
        inferred = pd.api.types.infer_dtype(series, skipna=True)
        if inferred == "boolean":
            return "boolean"
        if inferred == "integer":
            return "integer"
        if inferred in ("floating", "mixed-integer-float", "decimal"):
            return "number"
        if inferred in ("date", "datetime", "datetime64"):
            return "datetime"
    return "text"


def table_csv(df: pd.DataFrame, with_time: Mapping[str, bool] | None = None) -> tuple[str, dict[str, ColumnKind]]:
    """Format `df` as canonical `data.csv` text and compute its `readr` column kinds via `read_kinds`."""
    carried_time = with_time or {}
    dtypes: dict[str, ColumnDtype] = {}
    formatted: dict[str, pd.Series] = {}
    for raw_name in df.columns:
        name = str(raw_name)
        series = df[raw_name]
        dtype = _column_dtype(series)
        dtypes[name] = dtype
        flag: bool | None = carried_time.get(name)
        if flag is None and dtype == "datetime" and is_datetime64_any_dtype(series.dtype) and series.dt.tz is not None:
            flag = True
        formatted[name] = cell_texts(series, flag)
    csv_text = pd.DataFrame(formatted).to_csv(index=False, lineterminator="\n")
    kinds = read_kinds(csv_text, dtypes).kinds
    return csv_text, kinds


def smoke_source(source: str, perturbation: Perturbation, kinds: Mapping[str, str]) -> str:
    """Build the R run form: replace `# Data` with `loader_statement` and rename `# role:` constants."""
    columns = [str(name) for name in perturbation.df.columns]
    statement = loader_statement(columns, dict(kinds))
    return rewrite_columns(replace_block(source, statement), perturbation.renames)


# --- base-R sample probe ----------------------------------------------------------------------


def _probe_epilogue(classes_path: Path, rows_path: Path) -> str:
    """Base-R epilogue that writes `df`'s column classes and escaped cells without external packages."""
    return (
        "\n\n# --- agents.anyplot.code.profiles.r.smoke sample probe ---\n"
        "base::local({\n"
        "  esc <- function(x) {\n"
        "    x <- base::enc2utf8(x)\n"
        '    x <- base::gsub("\\\\", "\\\\\\\\", x, fixed = TRUE)\n'
        '    x <- base::gsub("\\t", "\\\\t", x, fixed = TRUE)\n'
        '    x <- base::gsub("\\n", "\\\\n", x, fixed = TRUE)\n'
        '    base::gsub("\\r", "\\\\r", x, fixed = TRUE)\n'
        "  }\n"
        '  if (!base::exists("df", envir = base::globalenv(), inherits = FALSE)) {\n'
        '    base::stop("smoke_run: the Data block binds no df", call. = FALSE)\n'
        "  }\n"
        '  tbl <- base::get("df", envir = base::globalenv(), inherits = FALSE)\n'
        "  if (!base::is.data.frame(tbl)) {\n"
        "    base::stop(\n"
        '      base::sprintf("smoke_run: df is a %s, not a data.frame", base::paste(base::class(tbl), collapse = "/")),\n'
        "      call. = FALSE\n"
        "    )\n"
        "  }\n"
        "  nms <- base::names(tbl)\n"
        "  if (base::is.null(nms) || base::anyDuplicated(nms) > 0L) {\n"
        '    base::stop("smoke_run: df must have unique column names", call. = FALSE)\n'
        "  }\n"
        "  n_rows <- base::nrow(tbl)\n"
        "  meta <- base::character(base::length(nms))\n"
        '  cols <- base::vector("list", base::length(nms))\n'
        "  for (i in base::seq_along(nms)) {\n"
        "    col <- tbl[[i]]\n"
        "    cls <- base::class(col)\n"
        '    if ("Date" %in% cls) {\n'
        '      kind <- "Date"\n'
        '      txt <- if (n_rows > 0L) base::format(col, "%Y-%m-%d") else base::character(0L)\n'
        '    } else if (base::any(base::c("POSIXct", "POSIXlt", "POSIXt") %in% cls)) {\n'
        '      kind <- "POSIXct"\n'
        '      txt <- if (n_rows > 0L) base::format(base::as.POSIXct(col), "%Y-%m-%dT%H:%M:%OS6Z", tz = "UTC") else base::character(0L)\n'
        "    } else if (base::is.logical(col)) {\n"
        '      kind <- "logical"\n'
        '      txt <- if (n_rows > 0L) base::ifelse(col, "TRUE", "FALSE") else base::character(0L)\n'
        "    } else if (base::is.integer(col)) {\n"
        '      kind <- "integer"\n'
        '      txt <- if (n_rows > 0L) base::sprintf("%d", col) else base::character(0L)\n'
        '    } else if ("integer64" %in% cls) {\n'
        '      kind <- "integer64"\n'
        "      txt <- if (n_rows > 0L) base::as.character(col) else base::character(0L)\n"
        "    } else if (base::is.factor(col)) {\n"
        '      kind <- "factor"\n'
        "      txt <- if (n_rows > 0L) esc(base::as.character(col)) else base::character(0L)\n"
        "    } else if (base::is.character(col)) {\n"
        '      kind <- "character"\n'
        "      txt <- if (n_rows > 0L) esc(col) else base::character(0L)\n"
        "    } else if (base::is.numeric(col)) {\n"
        '      kind <- "double"\n'
        '      txt <- if (n_rows > 0L) base::sprintf("%.17g", col) else base::character(0L)\n'
        "    } else if (base::is.list(col)) {\n"
        '      kind <- "list"\n'
        '      txt <- if (n_rows > 0L) esc(base::vapply(col, function(el) base::paste(base::as.character(el), collapse = ";"), "")) else base::character(0L)\n'
        "    } else {\n"
        '      kind <- base::paste(cls, collapse = "/")\n'
        "      txt <- if (n_rows > 0L) esc(base::as.character(col)) else base::character(0L)\n"
        "    }\n"
        '    meta[[i]] <- base::paste(esc(nms[[i]]), esc(kind), esc(base::paste(cls, collapse = "/")), sep = "\\t")\n'
        '    cols[[i]] <- if (n_rows > 0L) base::ifelse(base::is.na(col), "\\\\N", txt) else base::character(0L)\n'
        "  }\n"
        f"  base::writeLines(meta, {r_literal(str(classes_path))}, useBytes = TRUE)\n"
        "  rows <- if (n_rows == 0L || base::length(cols) == 0L) {\n"
        "    base::character(0L)\n"
        "  } else {\n"
        '    base::do.call(base::paste, base::c(cols, base::list(sep = "\\t")))\n'
        "  }\n"
        f"  base::writeLines(rows, {r_literal(str(rows_path))}, useBytes = TRUE)\n"
        "})\n"
    )


def _unescape(text: str) -> str:
    if "\\" not in text:
        return text
    return _UNESCAPE_RE.sub(lambda match: _UNESCAPE_MAP[match.group(1)], text)


def _split_lines(text: str) -> list[str]:
    if not text:
        return []
    if text.endswith("\n"):
        text = text[:-1]
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")] if text != "" else [""]


def _series_from_probe(kind: str, raw_cells: Sequence[str]) -> tuple[pd.Series, bool | None]:
    has_missing = any(cell == _MISSING_TOKEN for cell in raw_cells)
    if kind == "Date":
        stamps = pd.Series([None if cell == _MISSING_TOKEN else cell for cell in raw_cells], dtype="str")
        return pd.to_datetime(stamps, format="%Y-%m-%d"), False
    if kind == "POSIXct":
        stamps = pd.Series([None if cell == _MISSING_TOKEN else cell for cell in raw_cells], dtype="str")
        return pd.to_datetime(stamps, format="ISO8601", utc=True), True
    if kind in ("integer", "integer64"):
        if not raw_cells or has_missing:
            ints: list[int | pd._libs.missing.NAType] = [
                pd.NA if cell == _MISSING_TOKEN else int(cell) for cell in raw_cells
            ]
            return pd.Series(ints, dtype=pd.Int64Dtype()), None
        return pd.Series([int(cell) for cell in raw_cells], dtype=np.dtype("int64")), None
    if kind == "double":
        floats = [np.nan if cell == _MISSING_TOKEN else float(cell) for cell in raw_cells]
        return pd.Series(floats, dtype=np.dtype("float64")), None
    if kind == "logical":
        if not raw_cells or has_missing:
            bools: list[bool | pd._libs.missing.NAType] = [
                pd.NA if cell == _MISSING_TOKEN else (cell == "TRUE") for cell in raw_cells
            ]
            return pd.Series(bools, dtype=pd.BooleanDtype()), None
        return pd.Series([cell == "TRUE" for cell in raw_cells], dtype=np.dtype("bool")), None
    if not raw_cells or has_missing:
        texts: list[str | pd._libs.missing.NAType] = [
            pd.NA if cell == _MISSING_TOKEN else _unescape(cell) for cell in raw_cells
        ]
        return pd.Series(texts, dtype=pd.StringDtype()), None
    return pd.Series([_unescape(cell) for cell in raw_cells], dtype="str"), None


def read_probe(classes_path: Path, rows_path: Path) -> tuple[pd.DataFrame, dict[str, bool]]:
    """Read the probe's class and cell TSV files into a typed `DataFrame` and datetime `with_time` map."""
    meta_lines = _split_lines(classes_path.read_text(encoding="utf-8"))
    row_lines = _split_lines(rows_path.read_text(encoding="utf-8"))
    schema: list[tuple[str, str]] = []
    for line in meta_lines:
        parts = line.split("\t")
        if len(parts) < 2:
            raise ValueError(f"malformed probe class row: {line!r}")
        schema.append((_unescape(parts[0]), _unescape(parts[1])))
    if not schema:
        return pd.DataFrame(), {}

    matrix = [line.split("\t") for line in row_lines]
    for row in matrix:
        if len(row) != len(schema):
            raise ValueError(f"probe row has {len(row)} columns, expected {len(schema)}")

    columns_data: dict[str, pd.Series] = {}
    with_time: dict[str, bool] = {}
    for col_idx, (name, kind) in enumerate(schema):
        raw_cells = [row[col_idx] for row in matrix]
        series, time_flag = _series_from_probe(kind, raw_cells)
        columns_data[name] = series
        if time_flag is not None:
            with_time[name] = time_flag
    return pd.DataFrame(columns_data), with_time


# --- the smoke run ----------------------------------------------------------------------------


@dataclass
class _Task:
    """One execution of one perturbed table in one theme, and what it found."""

    index: int
    perturbation: Perturbation
    theme: str
    passed: bool = False
    error: str | None = None
    line: int | None = None
    canvas: str | None = None
    seconds: float = 0.0
    data: str = ""
    """The perturbed table as CSV, from `_prepare`."""
    code: str = ""
    """The run form of the source, from `_prepare`."""


def _prepare(tasks: Sequence[_Task], source: str, sample_with_time: Mapping[str, bool]) -> None:
    """Fill each task's table and run form on the calling thread, before the pool starts.

    `smoke_source` parses with tree-sitter, whose parser and grammar are not shared safely across threads, so
    only the subprocess runs on the pool."""
    built: dict[int, tuple[str, str]] = {}
    for task in tasks:
        item = task.perturbation
        if id(item) not in built:
            task_with_time = {item.renames.get(col, col): flag for col, flag in sample_with_time.items()}
            csv_text, kinds = table_csv(item.df, task_with_time)
            built[id(item)] = (csv_text, smoke_source(source, item, kinds))
        task.data, task.code = built[id(item)]


@dataclass
class _Sample:
    df: pd.DataFrame | None
    columns: dict[str, str | list[str]]
    with_time: dict[str, bool] = field(default_factory=dict)
    error: str | None = None
    line: int | None = None

    def as_dict(self) -> dict[str, object]:
        return {
            "status": "pass" if self.df is not None else "fail",
            "rows": len(self.df) if self.df is not None else None,
            "columns": dict(self.columns),
            "error": self.error,
            "line": self.line,
        }


@dataclass
class SmokeRun(CoreSmokeRun):
    """The inputs of one R `run` and the record it builds (`to_dict`)."""

    @property
    def failed(self) -> list[str]:
        return [str(r["name"]) for r in self.results if r["status"] == "fail" and not r["advisory"]]

    def to_dict(self) -> dict[str, object]:
        data = super().to_dict()
        data["tool"] = TOOL_RUN
        data["checker_version"] = R_CHECKER_VERSION
        data["language"] = language_of(self.library) or LANGUAGE
        return data


def run(
    source_path: Path,
    *,
    spec_path: Path | None = None,
    spec_id: str | None = None,
    library: str | None = None,
    themes: Sequence[str] = THEMES,
    timeout: float = DEFAULT_TIMEOUT,
    workers: int | None = None,
    rscript: str | None = None,
    skip_if_static_fails: bool = False,
    keep: Path | None = None,
) -> SmokeRun:
    """The perturbation smoke run of one R implementation; never raises."""
    started = time.monotonic()
    resolved_library = (
        library or library_of(source_path) or (source_path.stem if source_path.stem in LIBRARY_LANGUAGES else None)
    )
    smoke = SmokeRun(source_path, resolved_library, tuple(themes))
    problem = _themes_problem(themes)
    if problem is not None:
        # With no theme there is no execution, and a perturbation without one must never read as a pass.
        smoke.status, smoke.why, smoke.error = "skipped", "runner_error", problem
        return smoke
    try:
        _run(smoke, spec_path, spec_id, timeout, workers, rscript, skip_if_static_fails, keep)
    except Exception as exc:  # the record is written whatever happens; callers read status and why
        smoke.status, smoke.why, smoke.error = "skipped", "runner_error", f"{type(exc).__name__}: {exc}"
    smoke.seconds = time.monotonic() - started
    return smoke


def _run(
    smoke: SmokeRun,
    spec_path: Path | None,
    spec_id: str | None,
    timeout: float,
    workers: int | None,
    rscript: str | None,
    skip_if_static_fails: bool,
    keep: Path | None,
) -> None:
    library, source_path = smoke.library, smoke.source_path
    try:
        smoke.source = source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        smoke.error = f"cannot read the source: {exc}"
        if library is not None and library not in LIBRARIES and library in LIBRARY_LANGUAGES:
            smoke.why = "not_r"
        return
    if library is None:
        smoke.error = f"cannot tell the library from {source_path.name}; pass --library"
        return
    if library not in LIBRARIES:
        if library in LIBRARY_LANGUAGES:
            smoke.why = "not_r"
        else:
            smoke.error = f"unknown library {library!r}"
        return
    if spec_path is None:
        if len(source_path.parents) < 3:
            smoke.error = "cannot find the spec next to the source; pass --spec"
            return
        spec_path = source_path.parents[2] / "specification.md"
    try:
        smoke.spec_id, roles, shape = spec_context(spec_path, spec_id)
    except (OSError, UnicodeDecodeError) as exc:
        smoke.error = f"cannot read the spec: {exc}"
        return
    if rscript is not None and (not rscript or shutil.which(rscript) is None):
        smoke.error = f"no Rscript interpreter at {rscript!r}"
        return

    record = check_source(smoke.source, smoke.spec_id, roles=roles, shape=shape)
    smoke.record = record
    if skip_if_static_fails and record.status == "fail":
        smoke.why = "static_failed"
        return
    if shape in SKIPPED_SHAPES:
        smoke.why = f"shape:{shape}"
        return
    if record.block is None:
        smoke.why = "no_block"
        return

    executable = rscript or DEFAULT_RSCRIPT
    resolved_rscript = shutil.which(executable) if executable else None
    if resolved_rscript is None:
        smoke.error = f"no Rscript interpreter at {executable!r}"
        return

    root = Path(tempfile.mkdtemp(prefix="anyplot-r-smoke-")) if keep is None else keep.resolve()
    root.mkdir(parents=True, exist_ok=True)
    try:
        sample = _probe(smoke.source, record, library, resolved_rscript, root / "00-sample", timeout)
        smoke.sample = sample.as_dict()
        if sample.df is None:
            smoke.status, smoke.why = "fail", "sample_failed"
            return
        if shape == "matrix" and any(
            not is_numeric_dtype(sample.df[col]) or is_bool_dtype(sample.df[col]) for col in sample.df.columns
        ):
            sample.df = None
            sample.error = "smoke_run: matrix df must have numeric columns"
            smoke.sample = sample.as_dict()
            smoke.status, smoke.why = "fail", "sample_failed"
            return
        items = perturbations(sample.df, sample.columns, roles, shape, record.color_role)
        if not items:
            smoke.why = f"no_perturbations:{shape}"
            return
        count = workers or DEFAULT_WORKERS
        tasks = [_Task(index, item, theme) for index, item in enumerate(items, start=1) for theme in smoke.themes]
        _prepare(tasks, smoke.source or "", sample.with_time)
        with ThreadPoolExecutor(max_workers=max(1, count)) as pool:
            list(
                pool.map(
                    lambda task: _execute_task(task, smoke.source or "", library, resolved_rscript, root, timeout),
                    tasks,
                )
            )
        smoke.results = [_result(item, [t for t in tasks if t.perturbation is item], smoke.source) for item in items]
        smoke.status, smoke.why = ("fail", "perturbation_failed") if smoke.failed else ("pass", "-")
    finally:
        if keep is None:
            shutil.rmtree(root, ignore_errors=True)


def _probe(source: str, record: Record, library: str, rscript: str, directory: Path, timeout: float) -> _Sample:
    """Run the head and `# Data` block with `Rscript` and read `df` and its classes back."""
    assert record.block is not None
    plot_line = record.block[1]
    directory.mkdir(parents=True, exist_ok=True)
    head = "".join(source.splitlines(keepends=True)[: plot_line - 1])
    classes_path = (directory / CLASSES_FILE).resolve()
    rows_path = (directory / ROWS_FILE).resolve()
    # As with the PNGs: a kept directory's earlier sample must not stand in for this one.
    classes_path.unlink(missing_ok=True)
    rows_path.unlink(missing_ok=True)
    script = directory / f"{library}.R"
    script.write_text(head + _probe_epilogue(classes_path, rows_path), encoding="utf-8")
    execution = execute([rscript, script.name], directory, r_execution_env(PROBE_THEME), timeout)
    if execution.timed_out:
        return _Sample(None, {}, error=f"timed out after {timeout:g} s")
    if execution.returncode != 0 or not classes_path.is_file() or not rows_path.is_file():
        error, line = r_error(execution.stderr, script)
        return _Sample(
            None,
            {},
            error=error or f"exit code {execution.returncode}",
            line=line if line is not None and line < plot_line else None,
        )
    df, with_time = read_probe(classes_path, rows_path)
    raw_constants = constant_values(source)
    columns: dict[str, str | list[str]] = {}
    for role in record.constants:
        value = raw_constants.get(role)
        if isinstance(value, str) and value in df.columns:
            columns[role] = value
        elif isinstance(value, list) and value and all(item in df.columns for item in value):
            columns[role] = list(value)
    return _Sample(df, columns, with_time)


def _execute_task(task: _Task, source: str, library: str, rscript: str, root: Path, timeout: float) -> None:
    item, theme = task.perturbation, task.theme
    directory = root / f"{task.index:02d}-{item.name}-{theme}"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / DATA_FILE).write_text(task.data, encoding="utf-8")
    code = task.code
    script = directory / f"{library}.R"
    script.write_text(code, encoding="utf-8")
    # A kept directory may hold the PNG of an earlier run, which must not pass for this one.
    (directory / f"plot-{theme}.png").unlink(missing_ok=True)
    execution = execute([rscript, script.name], directory, r_execution_env(theme), timeout)
    task.seconds = execution.seconds
    if execution.timed_out:
        task.error = f"timed out after {timeout:g} s"
        return
    if execution.returncode != 0:
        error, line = r_error(execution.stderr, script)
        task.error = error or f"exit code {execution.returncode}"
        task.line = line_map(source, code).get(line) if line is not None else None
        return
    png = directory / f"plot-{theme}.png"
    if not png.is_file():
        task.error = f"no plot-{theme}.png written"
        return
    try:
        verdict = check_png(png, library)
    except (NotAPngError, OSError) as exc:
        task.error = f"plot-{theme}.png is not a readable PNG: {exc}"
        return
    task.canvas = f"{verdict.width}x{verdict.height}"
    if not verdict.ok:
        (tw, th) = verdict.target
        task.error = f"canvas {verdict.width}x{verdict.height}, target {tw}x{th} (+-{TOLERANCE} px)"
        return
    task.passed = True


def _result(item: Perturbation, tasks: Sequence[_Task], source: str | None) -> dict[str, object]:
    failing = next((task for task in tasks if not task.passed), None)
    canvas = {task.theme: task.canvas for task in tasks if task.canvas is not None}
    return {
        "name": item.name,
        "description": item.description,
        "advisory": item.advisory,
        "status": "fail" if failing else "pass",
        "rows": len(item.df),
        "theme": failing.theme if failing else None,
        "error": failing.error if failing else None,
        "line": failing.line if failing else None,
        "code": source_line(source or "", failing.line) if failing else None,
        "canvas": canvas or None,
        "stale_labels": [],
        "seconds": round(sum(task.seconds for task in tasks), 1),
    }


# --- pair: two renders in one environment -----------------------------------------------------


@dataclass
class _Side:
    """One source of a pair: its hash, one render per theme and the first error."""

    code_sha256: str | None = None
    renders: dict[str, dict[str, object]] = field(default_factory=dict)
    error: str | None = None
    line: int | None = None

    @property
    def ok(self) -> bool:
        return bool(self.renders) and all(render["status"] == "ok" for render in self.renders.values())

    def as_dict(self) -> dict[str, object]:
        return {"code_sha256": self.code_sha256, "renders": self.renders, "error": self.error, "line": self.line}


def _render_side(
    path: Path, library: str, themes: Sequence[str], rscript: str, root: Path, out: Path, timeout: float
) -> _Side:
    """Render `path` unchanged once per theme and copy each raw PNG to `out/plot-{theme}.png`."""
    side = _Side()
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        side.error = f"cannot read {path}: {exc}"
        return side
    side.code_sha256 = code_sha256(source)
    out.mkdir(parents=True, exist_ok=True)

    def render(theme: str) -> tuple[str, dict[str, object], str | None, int | None]:
        directory = root / theme
        directory.mkdir(parents=True, exist_ok=True)
        script = directory / f"{library}.R"
        script.write_text(source, encoding="utf-8")
        (directory / f"plot-{theme}.png").unlink(missing_ok=True)
        execution = execute([rscript, script.name], directory, r_execution_env(theme), timeout)
        seconds = round(execution.seconds, 1)
        png = directory / f"plot-{theme}.png"
        error: str | None = None
        line: int | None = None
        size: list[int] | None = None
        if execution.timed_out:
            error = f"timed out after {timeout:g} s"
        elif execution.returncode != 0:
            error, line = r_error(execution.stderr, script)
            error = error or f"exit code {execution.returncode}"
        elif not png.is_file():
            error = f"no plot-{theme}.png written"
        else:
            try:
                size = list(png_size(png))
            except (NotAPngError, OSError) as exc:
                error = f"plot-{theme}.png is not a readable PNG: {exc}"
        if error is None:
            shutil.copyfile(png, out / f"plot-{theme}.png")
        status = "ok" if error is None else "fail"
        return theme, {"status": status, "size": size, "seconds": seconds}, error, line

    with ThreadPoolExecutor(max_workers=max(1, len(themes))) as pool:
        rendered = list(pool.map(render, themes))
    for theme, render_record, error, line in rendered:
        side.renders[theme] = render_record
        if error is not None and side.error is None:
            side.error, side.line = f"{theme}: {error}", line
    return side


def pair(
    new_path: Path,
    prev_path: Path,
    out_dir: Path,
    *,
    library: str | None = None,
    themes: Sequence[str] = THEMES,
    timeout: float = DEFAULT_TIMEOUT,
    rscript: str | None = None,
) -> dict[str, object]:
    """Render the new R source, then the predecessor, in one environment and compare the raw renders per theme."""
    resolved_library = library or library_of(new_path)
    resolved_themes = tuple(themes)
    record: dict[str, object] = {
        "v": RECORD_VERSION,
        "tool": TOOL_PAIR,
        "library": resolved_library,
        "themes": list(resolved_themes),
        "new": None,
        "prev": None,
        "identity": None,
        "status": "error",
        "why": "new_render_failed",
    }
    if resolved_library not in LIBRARIES:
        record["new"] = _Side(
            error=f"{resolved_library!r} is not one of the R libraries {', '.join(LIBRARIES)}"
        ).as_dict()
        return record
    problem = _themes_problem(resolved_themes)
    if problem is not None:
        record["new"] = _Side(error=problem).as_dict()
        return record
    executable = rscript or DEFAULT_RSCRIPT
    resolved_rscript = shutil.which(executable) if executable else None
    if resolved_rscript is None:
        record["new"] = _Side(error=f"no Rscript interpreter at {executable!r}").as_dict()
        return record
    for side in ("new", "prev"):
        shutil.rmtree(out_dir / side, ignore_errors=True)
    root = Path(tempfile.mkdtemp(prefix="anyplot-r-pair-"))
    try:
        new = _render_side(
            new_path, resolved_library, resolved_themes, resolved_rscript, root / "new", out_dir / "new", timeout
        )
        prev = _render_side(
            prev_path, resolved_library, resolved_themes, resolved_rscript, root / "prev", out_dir / "prev", timeout
        )
    finally:
        shutil.rmtree(root, ignore_errors=True)
    record["new"], record["prev"] = new.as_dict(), prev.as_dict()
    if not new.ok:
        return record
    if not prev.ok:
        record["why"] = "prev_render_failed"
        return record
    identity = {
        theme: compare(out_dir / "prev" / f"plot-{theme}.png", out_dir / "new" / f"plot-{theme}.png")
        for theme in resolved_themes
    }
    record["identity"] = {theme: result.to_dict() for theme, result in identity.items()}
    failing = [theme for theme, result in identity.items() if not result.passed]
    if any(not result.same_size for result in identity.values()):
        why = "size_changed"
    elif not failing:
        why = "-"
    elif len(failing) == 1:
        why = f"identity_{failing[0]}"
    else:
        why = "identity_both"
    record["status"], record["why"] = ("identical", "-") if why == "-" else ("different", why)
    return record


# --- selfcheck: static check plus smoke run ---------------------------------------------------


def selfcheck(
    source_path: Path,
    *,
    log: Path = DEFAULT_SELFCHECK_LOG,
    static_out: Path = DEFAULT_SELFCHECK_STATIC,
    smoke_out: Path = DEFAULT_SELFCHECK_SMOKE,
    runner: Callable[[Path], SmokeRun] | None = None,
) -> tuple[int, list[str]]:
    """Run the static form check and the smoke run of one R catalogue file; return `(exit_code, lines)`."""
    if library_of(source_path) is None:
        return 2, [f"::error::selfcheck cannot tell the library from {source_path.name}"]
    try:
        source = source_path.read_text(encoding="utf-8")
        record = check(source_path)
    except (OSError, UnicodeDecodeError, IndexError) as exc:
        return 2, [f"::error::selfcheck cannot read its input: {exc}"]
    static_out.parent.mkdir(parents=True, exist_ok=True)
    smoke_out.parent.mkdir(parents=True, exist_ok=True)
    static_out.write_text(json.dumps(record.to_dict(), ensure_ascii=False) + "\n", encoding="utf-8")
    smoke = (runner or run)(source_path)
    smoke_out.write_text(json.dumps(smoke.to_dict(), ensure_ascii=False) + "\n", encoding="utf-8")

    classes = record.classes()
    binding = [cls for cls in classes if not RULE_CLASSES[cls].advisory]
    advisory = [cls for cls in classes if RULE_CLASSES[cls].advisory]
    attempt = _attempts(log) + 1
    entry = {
        "at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "attempt": attempt,
        "code_sha256": code_sha256(source),
        "static": record.status,
        "classes": binding,
        "advisory": advisory,
        "smoke": smoke.status,
        "smoke_why": smoke.why,
        "failed": smoke.failed,
        "advisory_failed": smoke.advisory_failed,
    }
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    static_ok = record.status in ("pass", "excluded")
    smoke_ok = smoke.status == "pass" or (smoke.status == "skipped" and smoke.why.startswith(SELFCHECK_SKIP_PREFIXES))
    if smoke.why == "runner_error":
        code = 2
    else:
        code = 0 if static_ok and smoke_ok else 1
    head = f"static: {record.status}" + (f" ({', '.join(binding)})" if binding else "")
    if advisory:
        head += f"; advisory: {', '.join(advisory)}"
    lines = [head, *record.defect_lines(), *smoke.summary()]
    lines.append(f"selfcheck attempt {attempt}: {'pass' if code == 0 else 'fail'}")
    return code, lines


def _attempts(log: Path) -> int:
    try:
        return sum(1 for line in log.read_text(encoding="utf-8").splitlines() if line.strip())
    except OSError, UnicodeDecodeError:
        return 0


# --- CLI --------------------------------------------------------------------------------------


def _themes(text: str) -> tuple[str, ...]:
    themes = tuple(dict.fromkeys(part.strip() for part in text.split(",") if part.strip()))
    unknown = [theme for theme in themes if theme not in THEMES]
    if not themes or unknown:
        raise argparse.ArgumentTypeError(f"themes are a comma-separated subset of {','.join(THEMES)}")
    return themes


def _write_json(path: Path | None, payload: Mapping[str, object]) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m agents.anyplot.code.profiles.r.smoke",
        description="Run an R (ggplot2) implementation on perturbed tables.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="the perturbation smoke run of one R source")
    run_parser.add_argument("source", type=Path)
    run_parser.add_argument("--spec", type=Path, default=None, help="default: SOURCE.parents[2]/specification.md")
    run_parser.add_argument("--spec-id", default=None, help="default: the spec file's directory name")
    run_parser.add_argument("--library", default=None, help="default: SOURCE's stem")
    run_parser.add_argument("--out", type=Path, default=None, help="write the JSON record here")
    run_parser.add_argument("--themes", type=_themes, default=THEMES, help="default: light,dark")
    run_parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds per execution")
    run_parser.add_argument("--workers", type=int, default=None, help="parallel executions (default 4)")
    run_parser.add_argument("--rscript", default=None, help="Rscript executable (default: Rscript on PATH)")
    run_parser.add_argument("--skip-if-static-fails", action="store_true", help="skip when the static check fails")
    run_parser.add_argument("--keep", type=Path, default=None, help="keep each execution's directory here")

    pair_parser = sub.add_parser("pair", help="render two R sources in one environment and compare them")
    pair_parser.add_argument("--new", type=Path, required=True, dest="new_source")
    pair_parser.add_argument("--prev", type=Path, required=True, dest="prev_source")
    pair_parser.add_argument("--out-dir", type=Path, required=True)
    pair_parser.add_argument("--library", default=None)
    pair_parser.add_argument("--out", type=Path, default=None)
    pair_parser.add_argument("--themes", type=_themes, default=THEMES)
    pair_parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    pair_parser.add_argument("--rscript", default=None)

    check_parser = sub.add_parser("selfcheck", help="the generator's self-check: static check plus smoke run")
    check_parser.add_argument("source", type=Path)
    check_parser.add_argument("--log", type=Path, default=DEFAULT_SELFCHECK_LOG)
    check_parser.add_argument("--static-out", type=Path, default=DEFAULT_SELFCHECK_STATIC)
    check_parser.add_argument("--smoke-out", type=Path, default=DEFAULT_SELFCHECK_SMOKE)

    args = parser.parse_args(argv)
    if args.command == "run":
        smoke = run(
            args.source,
            spec_path=args.spec,
            spec_id=args.spec_id,
            library=args.library,
            themes=args.themes,
            timeout=args.timeout,
            workers=args.workers,
            rscript=args.rscript,
            skip_if_static_fails=args.skip_if_static_fails,
            keep=args.keep,
        )
        _write_json(args.out, smoke.to_dict())
        print("\n".join(smoke.summary()))
        return smoke.exit_code()
    if args.command == "pair":
        try:
            record = pair(
                args.new_source,
                args.prev_source,
                args.out_dir,
                library=args.library,
                themes=args.themes,
                timeout=args.timeout,
                rscript=args.rscript,
            )
        except Exception as exc:  # the record is written whatever happens
            record = {"v": RECORD_VERSION, "tool": TOOL_PAIR, "status": "error", "why": "new_render_failed"}
            record["error"] = f"{type(exc).__name__}: {exc}"
        _write_json(args.out, record)
        print(pair_summary(record))
        return pair_exit_code(record)
    code, lines = selfcheck(args.source, log=args.log, static_out=args.static_out, smoke_out=args.smoke_out)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
