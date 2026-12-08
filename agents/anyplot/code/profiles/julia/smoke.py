"""The perturbation smoke run for Julia (Makie) implementations.

The Julia counterpart of `core/smoke_run.py` and `agents/anyplot/code/profiles/r/smoke.py`
(`docs/concepts/adaptable-code.md`, "Perturbation smoke run"). It composes the static Julia
checker (`form.py`), the language-neutral table perturbations (`core.perturbation`), the
chat's canonical `data.csv` writer and typed `CSV.read` loader (`prepare.cell_texts`,
`kinds.read_kinds`, `loader.loader_statement`), the canvas check (`core.canvas`), and the
execution helpers of `core.smoke_run`.

Because a fresh Julia process takes several seconds to load `CairoMakie`, `DataFrames`, and
`CSV` and compile Makie's pipeline, this harness runs one Julia worker process per source
(never two sources in one process):

* `run SOURCE`: starts one Julia runner for `SOURCE`, runs the head and `# Data` block as
  the first task under `ANYPLOT_THEME=light` to write `df` and its column element types to
  tab-separated files, reconstructs a typed pandas `DataFrame`, builds the perturbed tables
  with `core.perturbation.perturbations`, writes each table as canonical `data.csv`,
  replaces the `# Data` block with `loader_statement(...)`, rewrites every `# role:`
  constant through `perturbation.renames`, and evaluates each task in a fresh `Module()`
  inside `cd(dir)` after `Makie.set_theme!()`. A hung or dead runner is killed by process
  group, charged to the running task, and replaced by a fresh runner for the remaining
  tasks. Exit 0 on pass or skipped, 1 on fail, 2 on `runner_error`. A known limit of the
  shared process: background work a task leaves running (`@async`, a `Timer`) is charged
  to whichever later task it hangs or kills, where a fresh process per execution (Python,
  R) would charge the task that started it; no catalogue file starts such work.
* `pair --new NEW --prev PREV --out-dir DIR`: renders each Julia source unchanged in its
  own runner process (so the two sources never share Julia or Makie state) and compares the
  raw PNGs per theme with `core.render_identity`. Exit 0 identical, 1 different, 2 error.
* `selfcheck SOURCE`: runs `form.check` and `run` in one command and appends one attempt
  entry to a JSON-lines log. Exit 0 when the static check passes (or is excluded) and the
  smoke run passes or skips for `shape:*` or `no_perturbations:*`.

Usage::

    python -m agents.anyplot.code.profiles.julia.smoke run plots/box-basic/implementations/julia/makie.jl
    python -m agents.anyplot.code.profiles.julia.smoke pair --new NEW.jl --prev PREV.jl --out-dir /tmp/pair
    python -m agents.anyplot.code.profiles.julia.smoke selfcheck plots/box-basic/implementations/julia/makie.jl
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_integer_dtype, is_numeric_dtype, is_object_dtype
from tree_sitter import Node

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
    MEMORY_LIMIT_MB,
    MEMORY_POLL_SECONDS,
    PROBE_THEME,
    RECORD_VERSION,
    SELFCHECK_SKIP_PREFIXES,
    SKIPPED_SHAPES,
    THEMES,
    code_sha256,
    execution_env,
    kill_group,
    language_of,
    pair_exit_code,
    pair_summary,
    session_memory_mb,
    source_line,
)
from core.smoke_run import SmokeRun as CoreSmokeRun
from core.utils import line_map

from ....data.kinds import ColumnKind, read_kinds
from ....data.prepare import cell_texts
from ....schemas import ColumnDtype
from ...treesitter import Source, column, first_line, jl_named, jl_string, jl_unwrap, syntax_problems
from .form import JULIA_CHECKER_VERSION, LIBRARY, REPO_ROOT, check, check_source, column_constants, jl_string_vector
from .loader import DATA_FILE, julia_literal, loader_statement


LIBRARIES = (LIBRARY,)
LANGUAGE = "julia"
DEFAULT_JULIA = "julia"
DEFAULT_PROJECT = REPO_ROOT
TOOL_RUN = "agents.anyplot.code.profiles.julia.smoke run"
TOOL_PAIR = "agents.anyplot.code.profiles.julia.smoke pair"
TYPES_FILE = "sample_types.tsv"
ROWS_FILE = "sample_rows.tsv"
RUNNER_FILE = "_anyplot_julia_runner.jl"
RUNNER_STARTUP_TIMEOUT = 60.0
RESULT_POLL_SECONDS = 0.02
JULIA_LOCALE = "C.UTF-8"

_INT64_MIN = -(2**63)
_INT64_MAX = 2**63 - 1
_MAX_ERROR_CHARS = 300
_MISSING_TOKEN = r"\N"
_UNESCAPE_MAP = {"\\": "\\", "t": "\t", "n": "\n", "r": "\r"}
_UNESCAPE_RE = re.compile(r"\\([\\tnr])")
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_ERROR_HEADER = re.compile(r"^ERROR:\s*(?:LoadError:\s*)?(?P<rest>.*)$")
_AT_FRAME = re.compile(r"^\s*@\s+(?:[A-Za-z_][\w.]*\s+)?(?P<file>\S+?):(?P<line>\d+)(?:\s|$)")
_IN_EXPRESSION = re.compile(r"^\s*in expression starting at (?P<file>\S+?):(?P<line>\d+)\s*$")

RUNNER_SCRIPT = r"""# In-process single-source task runner for agents.anyplot.code.profiles.julia.smoke.
const _CMD_IO = stdin
redirect_stdin(devnull)

const _RESULTS_PATH = ARGS[1]
const _RES_IO = open(_RESULTS_PATH, "a")
const _ORIG_ENV = Dict{String, String}(String(k) => String(v) for (k, v) in ENV)

import CairoMakie
import Makie
import CSV
import DataFrames
import Dates
import TimeZones

function _json_escape(s::AbstractString)
    buf = IOBuffer()
    write(buf, '"')
    for ch in s
        if ch == '"'
            write(buf, "\\\"")
        elseif ch == '\\'
            write(buf, "\\\\")
        elseif ch == '\n'
            write(buf, "\\n")
        elseif ch == '\r'
            write(buf, "\\r")
        elseif ch == '\t'
            write(buf, "\\t")
        elseif UInt32(ch) < 0x20
            write(buf, "\\u", lpad(string(UInt32(ch), base = 16), 4, '0'))
        else
            write(buf, ch)
        end
    end
    write(buf, '"')
    return String(take!(buf))
end

function _reset_env!(theme::String)
    for k in collect(keys(ENV))
        if !haskey(_ORIG_ENV, k)
            delete!(ENV, k)
        end
    end
    for (k, v) in _ORIG_ENV
        if get(ENV, k, nothing) != v
            ENV[k] = v
        end
    end
    ENV["ANYPLOT_THEME"] = theme
    return nothing
end

function _matches_target(file::String, target::String, target_real::String)
    file == target && return true
    isfile(file) && realpath(file) == target_real && return true
    return false
end

function _extract_error(err, bt, target::String, target_real::String)
    line = nothing
    for sf in stacktrace(bt)
        sf.from_c && continue
        sf.line <= 0 && continue
        if _matches_target(String(sf.file), target, target_real)
            line = Int(sf.line)
            break
        end
    end
    inner = err
    while inner isa LoadError
        if line === nothing && inner.line > 0 && _matches_target(String(inner.file), target, target_real)
            line = Int(inner.line)
        end
        inner = inner.error
    end
    raw = try
        sprint(showerror, inner)
    catch
        string(typeof(inner))
    end
    raw_lines = [strip(l) for l in split(raw, '\n') if !isempty(strip(l))]
    msg = isempty(raw_lines) ? string(typeof(inner)) : String(raw_lines[1])
    if msg == "ParseError:"
        for l in raw_lines[2:end]
            idx = findfirst("── ", l)
            if idx !== nothing
                detail = strip(l[last(idx) + 1 : end])
                if !isempty(detail)
                    msg = "ParseError: " * detail
                end
                break
            end
        end
    elseif startswith(msg, "Failed to resolve ") && endswith(msg, ":")
        due = nothing
        for l in raw_lines[2:end]
            if startswith(l, "Due to ERROR:")
                due = String(l)
            end
        end
        if due !== nothing
            msg = msg * " " * due
        end
    end
    return msg, line
end

function _main()
    write(_RES_IO, "{\"event\":\"ready\"}\n")
    flush(_RES_IO)
    while !eof(_CMD_IO)
        raw = readline(_CMD_IO)
        isempty(raw) && eof(_CMD_IO) && break
        parts = split(raw, '\t')
        length(parts) == 4 || continue
        task_id = parse(Int, parts[1])
        theme = String(parts[2])
        dir = String(hex2bytes(parts[3]))
        script = String(hex2bytes(parts[4]))
        target = abspath(script)
        target_real = isfile(target) ? realpath(target) : target

        t0 = time_ns()
        ok = false
        err_msg = nothing
        err_line = nothing
        try
            Makie.set_theme!()
            _reset_env!(theme)
            cd(dir) do
                Base.include(Module(), target)
            end
            ok = true
        catch err
            bt = catch_backtrace()
            err_msg, err_line = _extract_error(err, bt, target, target_real)
        end
        elapsed = (time_ns() - t0) / 1e9
        # This task's output reaches the generation's files before its result line: a dead runner's message is read
        # from what its own task wrote after that point, never from an earlier task's buffered lines.
        # A task may have closed or redirected the streams; a failed flush must not cost the result line.
        try
            flush(stdout)
        catch
        end
        try
            flush(stderr)
        catch
        end
        err_json = err_msg === nothing ? "null" : _json_escape(err_msg)
        line_json = err_line === nothing ? "null" : string(err_line)
        sec_json = string(round(elapsed; digits = 4))
        ok_json = ok ? "true" : "false"
        write(
            _RES_IO,
            string(
                "{\"id\":",
                task_id,
                ",\"ok\":",
                ok_json,
                ",\"error\":",
                err_json,
                ",\"line\":",
                line_json,
                ",\"seconds\":",
                sec_json,
                "}\n",
            ),
        )
        flush(_RES_IO)
    end
    close(_RES_IO)
end

_main()
"""


def library_of(path: Path) -> str | None:
    """The Julia library a catalogue implementation file belongs to (its stem), or None."""
    return path.stem if path.stem in LIBRARIES else None


def julia_execution_env(theme: str) -> dict[str, str]:
    """`core.smoke_run.execution_env` with a UTF-8 locale so non-ASCII column names and paths round-trip."""
    return {**execution_env(theme), "LANG": JULIA_LOCALE, "LC_ALL": JULIA_LOCALE}


def _themes_problem(themes: Sequence[str]) -> str | None:
    """Why `themes` cannot drive a run (empty, or a name outside `THEMES`), or None."""
    if not themes or any(theme not in THEMES for theme in themes):
        return f"themes must be a nonempty subset of {', '.join(THEMES)}, not {list(themes)!r}"
    return None


def _clip_error(message: str | None) -> str | None:
    if message is None:
        return None
    clean = _ANSI_RE.sub("", message).strip()
    if not clean:
        return None
    return clean[: _MAX_ERROR_CHARS - 1] + "…" if len(clean) > _MAX_ERROR_CHARS else clean


def _same_file(name: str, script: Path) -> bool:
    expanded = os.path.expanduser(name)
    candidate = expanded if os.path.isabs(expanded) else os.path.join(script.parent, expanded)
    return os.path.realpath(candidate) == os.path.realpath(script)


def julia_error(stderr: str, script: Path) -> tuple[str | None, int | None]:
    """Extract Julia's first error line and innermost frame line in `script` from raw `stderr`."""
    clean = _ANSI_RE.sub("", stderr)
    lines = clean.splitlines()
    message: str | None = None
    frame_line: int | None = None
    expr_line: int | None = None

    for idx, raw in enumerate(lines):
        stripped = raw.strip()
        if message is None:
            header = _ERROR_HEADER.match(stripped)
            if header is not None:
                rest = header.group("rest").strip()
                while rest.startswith("LoadError:"):
                    rest = rest.removeprefix("LoadError:").strip()
                if rest == "ParseError:":
                    for follow in lines[idx + 1 : idx + 12]:
                        if "── " in follow:
                            detail = follow.split("── ", 1)[1].strip()
                            if detail:
                                rest = f"ParseError: {detail}"
                            break
                elif rest.startswith("Failed to resolve ") and rest.endswith(":"):
                    due: str | None = None
                    for follow in lines[idx + 1 :]:
                        follow_stripped = follow.strip()
                        if follow_stripped.startswith("Due to ERROR:"):
                            due = follow_stripped
                        elif (
                            _AT_FRAME.match(follow)
                            or _IN_EXPRESSION.match(follow)
                            or follow_stripped.startswith("Stacktrace:")
                        ):
                            break
                    if due is not None:
                        rest = f"{rest} {due}"
                message = rest or "ERROR"
        if frame_line is None:
            at = _AT_FRAME.match(raw)
            if at is not None and _same_file(at.group("file"), script):
                frame_line = int(at.group("line"))
        expr = _IN_EXPRESSION.match(raw)
        if expr is not None and _same_file(expr.group("file"), script):
            expr_line = int(expr.group("line"))

    if message is None:
        tail = [stripped for raw in lines if (stripped := raw.strip())]
        message = tail[-1] if tail else None
    return _clip_error(message), frame_line if frame_line is not None else expr_line


# --- source mutations and canonical table serialization ---------------------------------------


def _strict_block(src: Source) -> tuple[int, int] | None:
    """1-based `(data_line, plot_line)` of the strict column-0 `# Data` and `# Plot` markers, or None."""
    data_lines: list[int] = []
    plot_lines: list[int] = []
    for node in src.root.children:
        if node.type != "line_comment" or column(node) != 0:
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
    src = Source(source, "julia")
    if syntax_problems(src.tree, limit=1):
        return {}
    values: dict[str, str | list[str]] = {}
    for constant in column_constants(src):
        if constant.role == EXTRA_ROLE:
            continue
        unwrapped = jl_unwrap(constant.value)
        single = jl_string(src, unwrapped)
        if single is not None:
            values[constant.role] = single
            continue
        vec = jl_string_vector(src, unwrapped)
        if vec is not None:
            values[constant.role] = list(vec)
    return values


def _vector_literal_node(node: Node) -> Node | None:
    """The `vector_expression` inside `[...]` or `String[...]` / `AbstractString[...]`."""
    unwrapped = jl_unwrap(node)
    if unwrapped.type == "vector_expression":
        return unwrapped
    if unwrapped.type == "index_expression":
        named = jl_named(unwrapped)
        if len(named) == 2 and named[1].type == "vector_expression":
            return named[1]
    return None


def replace_block(source: str, replacement: str) -> str:
    """Replace the statements between the strict `# Data` and `# Plot` markers; both markers stay."""
    src = Source(source, "julia")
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
    src = Source(source, "julia")
    problems = syntax_problems(src.tree, limit=1)
    if problems:
        raise ValueError(f"the source does not parse: {problems[0].message()}")
    if not renames:
        return source
    edits: list[tuple[int, int, str]] = []
    for constant in column_constants(src):
        val = jl_unwrap(constant.value)
        single = jl_string(src, val)
        if single is not None:
            if single in renames:
                span = src.node_span(val)
                edits.append((span.start, span.end, julia_literal(renames[single])))
            continue
        if jl_string_vector(src, val) is not None:
            vec_node = _vector_literal_node(val)
            if vec_node is None:
                continue
            for item in jl_named(vec_node):
                item_node = jl_unwrap(item)
                item_text = jl_string(src, item_node)
                if item_text is not None and item_text in renames:
                    span = src.node_span(item_node)
                    edits.append((span.start, span.end, julia_literal(renames[item_text])))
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
    """Format `df` as canonical `data.csv` text and compute its Julia loader column kinds via `read_kinds`."""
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
    """Build the Julia run form: replace `# Data` with `loader_statement` and rename `# role:` constants."""
    columns = [str(name) for name in perturbation.df.columns]
    statement = loader_statement(columns, dict(kinds))
    return rewrite_columns(replace_block(source, statement), perturbation.renames)


# --- Julia sample probe -----------------------------------------------------------------------


def _probe_epilogue(types_path: Path, rows_path: Path) -> str:
    """Julia epilogue that writes `df`'s column element types and escaped cells using packages in `Project.toml`."""
    types_lit = julia_literal(str(types_path))
    rows_lit = julia_literal(str(rows_path))
    return (
        "\n\n# --- agents.anyplot.code.profiles.julia.smoke sample probe ---\n"
        "import DataFrames as _AnyplotDF, Dates as _AnyplotDates, TimeZones as _AnyplotTZ\n"
        "let\n"
        "    _esc(s::Base.AbstractString) = Base.replace(\n"
        '        Base.replace(Base.replace(Base.replace(Base.String(s), "\\\\" => "\\\\\\\\"), "\\t" => "\\\\t"), "\\n" => "\\\\n"),\n'
        '        "\\r" => "\\\\r",\n'
        "    )\n"
        "    if !Base.isdefined(@__MODULE__, :df)\n"
        '        Base.error("smoke_run: the Data block binds no df")\n'
        "    end\n"
        "    tbl = Base.getfield(@__MODULE__, :df)\n"
        "    if !(tbl isa _AnyplotDF.AbstractDataFrame)\n"
        '        Base.error("smoke_run: df is a $(Base.typeof(tbl)), not a DataFrame")\n'
        "    end\n"
        "    nms = _AnyplotDF.names(tbl)\n"
        "    if Base.length(Base.Set(nms)) != Base.length(nms)\n"
        '        Base.error("smoke_run: df must have unique column names")\n'
        "    end\n"
        "    n_rows = _AnyplotDF.nrow(tbl)\n"
        "    n_cols = Base.length(nms)\n"
        "    meta = Base.Vector{Base.String}(Base.undef, n_cols)\n"
        "    cols = Base.Vector{Base.Vector{Base.String}}(Base.undef, n_cols)\n"
        "    for i in 1:n_cols\n"
        "        col = tbl[!, i]\n"
        "        raw_t = Base.eltype(col)\n"
        '        nullable = Base.Missing <: raw_t ? "1" : "0"\n'
        "        t = Base.nonmissingtype(raw_t)\n"
        "        nonmissing = [v for v in col if !Base.ismissing(v)]\n"
        "        kind = if t === Base.Bottom\n"
        '            "missing"\n'
        "        elseif t <: Base.Bool\n"
        '            "boolean"\n'
        "        elseif t <: Base.Integer && Base.all(v -> !(v isa Base.Bool), nonmissing)\n"
        '            "integer"\n'
        "        elseif t <: Base.Real && Base.all(v -> !(v isa Base.Bool), nonmissing)\n"
        '            "float"\n'
        "        elseif t <: _AnyplotDates.Date\n"
        '            "Date"\n'
        "        elseif t <: _AnyplotDates.DateTime\n"
        '            "DateTime"\n'
        "        elseif t <: _AnyplotTZ.ZonedDateTime\n"
        '            "ZonedDateTime"\n'
        "        elseif !Base.isempty(nonmissing) && !Base.isconcretetype(t) && !(t <: Base.AbstractString)\n"
        "            if Base.all(v -> v isa Base.Bool, nonmissing)\n"
        '                "boolean"\n'
        "            elseif Base.all(v -> v isa Base.Integer && !(v isa Base.Bool), nonmissing)\n"
        '                "integer"\n'
        "            elseif Base.all(v -> v isa Base.Real && !(v isa Base.Bool), nonmissing)\n"
        '                "float"\n'
        "            elseif Base.all(v -> v isa _AnyplotDates.Date, nonmissing)\n"
        '                "Date"\n'
        "            elseif Base.all(v -> v isa _AnyplotDates.DateTime, nonmissing)\n"
        '                "DateTime"\n'
        "            elseif Base.all(v -> v isa _AnyplotTZ.ZonedDateTime, nonmissing)\n"
        '                "ZonedDateTime"\n'
        "            else\n"
        '                "text"\n'
        "            end\n"
        "        else\n"
        '            "text"\n'
        "        end\n"
        '        meta[i] = Base.string(_esc(nms[i]), "\\t", _esc(kind), "\\t", nullable, "\\t", _esc(Base.string(raw_t)))\n'
        "        cell_vec = Base.Vector{Base.String}(Base.undef, n_rows)\n"
        "        for r in 1:n_rows\n"
        "            v = col[r]\n"
        "            if Base.ismissing(v)\n"
        '                cell_vec[r] = "\\\\N"\n'
        '            elseif kind == "boolean"\n'
        '                cell_vec[r] = v ? "TRUE" : "FALSE"\n'
        '            elseif kind == "integer"\n'
        "                cell_vec[r] = Base.string(v, base = 10)\n"
        '            elseif kind == "float"\n'
        "                cell_vec[r] = Base.string(Base.Float64(v))\n"
        '            elseif kind == "Date"\n'
        '                cell_vec[r] = _AnyplotDates.format(v, _AnyplotDates.dateformat"yyyy-mm-dd")\n'
        '            elseif kind == "DateTime"\n'
        '                cell_vec[r] = _AnyplotDates.format(v, _AnyplotDates.dateformat"yyyy-mm-ddTHH:MM:SS.sss")\n'
        '            elseif kind == "ZonedDateTime"\n'
        "                utc_dt = _AnyplotDates.DateTime(v, _AnyplotTZ.UTC)\n"
        '                cell_vec[r] = _AnyplotDates.format(utc_dt, _AnyplotDates.dateformat"yyyy-mm-ddTHH:MM:SS.sss") * "Z"\n'
        "            else\n"
        "                cell_vec[r] = _esc(Base.string(v))\n"
        "            end\n"
        "        end\n"
        "        cols[i] = cell_vec\n"
        "    end\n"
        f'    Base.open({types_lit}, "w") do io\n'
        "        for m in meta\n"
        '            Base.write(io, m, "\\n")\n'
        "        end\n"
        "    end\n"
        f'    Base.open({rows_lit}, "w") do io\n'
        "        if n_cols > 0\n"
        "            for r in 1:n_rows\n"
        '                Base.write(io, Base.join((cols[c][r] for c in 1:n_cols), "\\t"), "\\n")\n'
        "            end\n"
        "        end\n"
        "    end\n"
        "end\n"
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


def _series_from_probe(kind: str, raw_cells: Sequence[str], *, nullable: bool = False) -> tuple[pd.Series, bool | None]:
    has_missing = nullable or any(cell == _MISSING_TOKEN for cell in raw_cells)
    if kind == "Date":
        stamps = pd.Series([None if cell == _MISSING_TOKEN else cell for cell in raw_cells], dtype="str")
        return pd.to_datetime(stamps, format="%Y-%m-%d"), False
    if kind == "DateTime":
        stamps = pd.Series([None if cell == _MISSING_TOKEN else cell for cell in raw_cells], dtype="str")
        return pd.to_datetime(stamps, format="ISO8601"), True
    if kind == "ZonedDateTime":
        stamps = pd.Series([None if cell == _MISSING_TOKEN else cell for cell in raw_cells], dtype="str")
        return pd.to_datetime(stamps, format="ISO8601", utc=True), True
    if kind == "integer":
        parsed = [None if cell == _MISSING_TOKEN else int(cell) for cell in raw_cells]
        if all(val is None or (_INT64_MIN <= val <= _INT64_MAX) for val in parsed):
            if not raw_cells or has_missing:
                ints: list[int | pd._libs.missing.NAType] = [pd.NA if val is None else val for val in parsed]
                return pd.Series(ints, dtype=pd.Int64Dtype()), None
            return pd.Series([val for val in parsed if val is not None], dtype=np.dtype("int64")), None
    if kind == "float":
        floats = [np.nan if cell == _MISSING_TOKEN else float(cell) for cell in raw_cells]
        return pd.Series(floats, dtype=np.dtype("float64")), None
    if kind == "boolean":
        if not raw_cells or has_missing:
            bools: list[bool | pd._libs.missing.NAType] = [
                pd.NA if cell == _MISSING_TOKEN else (cell == "TRUE") for cell in raw_cells
            ]
            return pd.Series(bools, dtype=pd.BooleanDtype()), None
        return pd.Series([cell == "TRUE" for cell in raw_cells], dtype=np.dtype("bool")), None
    if kind == "missing" or not raw_cells or has_missing:
        texts: list[str | pd._libs.missing.NAType] = [
            pd.NA if cell == _MISSING_TOKEN else _unescape(cell) for cell in raw_cells
        ]
        return pd.Series(texts, dtype=pd.StringDtype()), None
    return pd.Series([_unescape(cell) for cell in raw_cells], dtype="str"), None


def read_probe(types_path: Path, rows_path: Path) -> tuple[pd.DataFrame, dict[str, bool]]:
    """Read the probe's element-type and cell TSV files into a typed `DataFrame` and datetime `with_time` map."""
    meta_lines = _split_lines(types_path.read_text(encoding="utf-8"))
    row_lines = _split_lines(rows_path.read_text(encoding="utf-8"))
    schema: list[tuple[str, str, bool]] = []
    for line in meta_lines:
        parts = line.split("\t")
        if len(parts) < 2:
            raise ValueError(f"malformed probe type row: {line!r}")
        nullable = parts[2] == "1" if len(parts) >= 3 else False
        schema.append((_unescape(parts[0]), _unescape(parts[1]), nullable))
    if not schema:
        return pd.DataFrame(), {}

    matrix = [line.split("\t") for line in row_lines]
    for row in matrix:
        if len(row) != len(schema):
            raise ValueError(f"probe row has {len(row)} columns, expected {len(schema)}")

    columns_data: dict[str, pd.Series] = {}
    with_time: dict[str, bool] = {}
    for col_idx, (name, kind, nullable) in enumerate(schema):
        raw_cells = [row[col_idx] for row in matrix]
        series, time_flag = _series_from_probe(kind, raw_cells, nullable=nullable)
        columns_data[name] = series
        if time_flag is not None:
            with_time[name] = time_flag
    return pd.DataFrame(columns_data), with_time


# --- persistent per-source Julia runner -------------------------------------------------------


class RunnerStartupError(Exception):
    """Raised when the Julia runner process itself cannot start and reach `ready`."""


def _read_from(path: Path | None, offset: int) -> str:
    """The text a runner's stderr file gained after `offset` bytes: what one task wrote, not the whole generation."""
    if path is None or not path.is_file():
        return ""
    with path.open("rb") as handle:
        handle.seek(offset)
        return handle.read().decode("utf-8", errors="replace")


@dataclass
class TaskOutcome:
    """What the runner produced for one evaluated script."""

    has_result: bool
    ok: bool
    error: str | None
    line: int | None
    seconds: float
    peak_mb: int | None = None


class Runner:
    """One Julia worker process for one source, restarted automatically after a timeout or crash."""

    def __init__(
        self,
        julia: str,
        project: Path,
        root: Path,
        *,
        memory_limit_mb: int | None = MEMORY_LIMIT_MB,
        startup_timeout: float | None = None,
    ) -> None:
        self._julia = julia
        self._project = project.resolve()
        self._root = root.resolve()
        self._memory_limit_mb = memory_limit_mb
        self._startup_timeout = startup_timeout
        self._runner_script = self._root / RUNNER_FILE
        self._generation = 0
        self._next_id = 0
        self._tasks_in_generation = 0
        self._process: subprocess.Popen[bytes] | None = None
        self._out_handle: object | None = None
        self._err_handle: object | None = None
        self._results_handle: TextIO | None = None
        self._stderr_path: Path | None = None
        self._buffer = ""

    def __enter__(self) -> Runner:
        self._root.mkdir(parents=True, exist_ok=True)
        self._runner_script.write_text(RUNNER_SCRIPT, encoding="utf-8")
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.stop()

    def stop(self) -> None:
        """Terminate the active runner process group, wait for it, and close its files."""
        proc = self._process
        self._process = None
        if proc is not None:
            if proc.stdin is not None:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
            kill_group(proc.pid)
            try:
                proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                pass
        for attr in ("_results_handle", "_out_handle", "_err_handle"):
            handle = getattr(self, attr)
            setattr(self, attr, None)
            if handle is not None:
                try:
                    handle.close()
                except OSError:
                    pass
        self._buffer = ""
        self._tasks_in_generation = 0

    def _read_lines(self) -> list[str]:
        handle = self._results_handle
        if handle is None:
            return []
        chunk = handle.read()
        if chunk:
            self._buffer += chunk
        lines: list[str] = []
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            if line:
                lines.append(line)
        return lines

    def _ensure_started(self, task_timeout: float) -> None:
        if self._process is not None and self._process.poll() is None:
            return
        self.stop()
        self._generation += 1
        gen = self._generation
        stdout_path = self._root / f"runner-{gen:02d}-stdout.txt"
        stderr_path = self._root / f"runner-{gen:02d}-stderr.txt"
        results_path = self._root / f"runner-{gen:02d}-results.jsonl"
        results_path.write_text("", encoding="utf-8")
        self._stderr_path = stderr_path

        out_handle = stdout_path.open("wb")
        err_handle = stderr_path.open("wb")
        res_handle = results_path.open("r", encoding="utf-8", errors="replace")
        self._out_handle = out_handle
        self._err_handle = err_handle
        self._results_handle = res_handle

        argv = [
            self._julia,
            "--startup-file=no",
            f"--project={self._project}",
            str(self._runner_script),
            str(results_path),
        ]
        try:
            proc = subprocess.Popen(
                argv,
                cwd=self._root,
                env=julia_execution_env(PROBE_THEME),
                stdin=subprocess.PIPE,
                stdout=out_handle,
                stderr=err_handle,
                start_new_session=True,
            )
        except OSError as exc:
            self.stop()
            raise RunnerStartupError(f"cannot start Julia runner: {exc}") from exc
        self._process = proc

        limit = (
            self._startup_timeout if self._startup_timeout is not None else max(task_timeout, RUNNER_STARTUP_TIMEOUT)
        )
        deadline = time.monotonic() + limit
        while True:
            for raw_line in self._read_lines():
                try:
                    payload = json.loads(raw_line)
                except json.JSONDecodeError:
                    continue
                if isinstance(payload, dict) and payload.get("event") == "ready":
                    return
            returncode = proc.poll()
            if returncode is not None:
                for raw_line in self._read_lines():
                    try:
                        payload = json.loads(raw_line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(payload, dict) and payload.get("event") == "ready":
                        return
                stderr = stderr_path.read_text(encoding="utf-8", errors="replace")
                self.stop()
                err_msg, _ = julia_error(stderr, self._runner_script)
                detail = err_msg or f"exit code {returncode}"
                raise RunnerStartupError(f"Julia runner failed to start: {detail}")
            if time.monotonic() >= deadline:
                self.stop()
                raise RunnerStartupError(f"Julia runner timed out starting after {limit:g} s")
            time.sleep(min(RESULT_POLL_SECONDS, max(0.0, deadline - time.monotonic())))

    def execute_task(self, theme: str, directory: Path, script: Path, timeout: float) -> TaskOutcome:
        """Send one script evaluation to the runner and wait up to `timeout` seconds for its result line."""
        self._next_id += 1
        task_id = self._next_id
        dir_hex = str(directory.resolve()).encode("utf-8").hex()
        script_hex = str(script.resolve()).encode("utf-8").hex()
        request = f"{task_id}\t{theme}\t{dir_hex}\t{script_hex}\n".encode("utf-8")

        wrote = False
        last_stderr = ""
        stderr_offset = 0
        for _ in range(2):
            self._ensure_started(timeout)
            assert self._process is not None and self._process.stdin is not None
            # The stderr file belongs to the whole runner generation; a dead runner's message must come from what
            # this task wrote, not from an earlier task's warning or start-up noise.
            stderr_path_now = self._stderr_path
            stderr_offset = (
                stderr_path_now.stat().st_size if stderr_path_now is not None and stderr_path_now.is_file() else 0
            )
            try:
                self._process.stdin.write(request)
                self._process.stdin.flush()
                wrote = True
                break
            except OSError:
                can_retry = self._tasks_in_generation > 0
                last_stderr = (
                    self._stderr_path.read_text(encoding="utf-8", errors="replace")
                    if self._stderr_path is not None and self._stderr_path.is_file()
                    else ""
                )
                self.stop()
                if not can_retry:
                    break
        if not wrote:
            err_msg, err_line = julia_error(last_stderr, script)
            return TaskOutcome(
                has_result=False,
                ok=False,
                error=err_msg or "runner closed stdin before accepting the task",
                line=err_line,
                seconds=0.0,
            )

        assert self._process is not None

        self._tasks_in_generation += 1
        proc = self._process
        stderr_path = self._stderr_path
        started = time.monotonic()
        deadline = started + timeout
        next_mem_poll = started
        peak: int | None = None

        while True:
            for raw_line in self._read_lines():
                try:
                    payload = json.loads(raw_line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(payload, dict) or payload.get("id") != task_id:
                    continue
                used = session_memory_mb(proc.pid)
                if used is not None:
                    peak = used if peak is None else max(peak, used)
                    if self._memory_limit_mb and used > self._memory_limit_mb:
                        self.stop()
                        return TaskOutcome(
                            has_result=False,
                            ok=False,
                            error=f"used more than {self._memory_limit_mb:,} MB of memory ({peak:,} MB measured)",
                            line=None,
                            seconds=time.monotonic() - started,
                            peak_mb=peak,
                        )
                ok = bool(payload.get("ok"))
                raw_err = payload.get("error")
                raw_line_no = payload.get("line")
                return TaskOutcome(
                    has_result=True,
                    ok=ok,
                    error=_clip_error(str(raw_err)) if raw_err is not None else None,
                    line=raw_line_no if isinstance(raw_line_no, int) else None,
                    seconds=time.monotonic() - started,
                    peak_mb=peak,
                )

            now = time.monotonic()
            if now >= next_mem_poll:
                next_mem_poll = now + MEMORY_POLL_SECONDS
                used = session_memory_mb(proc.pid)
                if used is not None:
                    peak = used if peak is None else max(peak, used)
                    if self._memory_limit_mb and used > self._memory_limit_mb:
                        self.stop()
                        return TaskOutcome(
                            has_result=False,
                            ok=False,
                            error=f"used more than {self._memory_limit_mb:,} MB of memory ({peak:,} MB measured)",
                            line=None,
                            seconds=time.monotonic() - started,
                            peak_mb=peak,
                        )

            returncode = proc.poll()
            if returncode is not None:
                for raw_line in self._read_lines():
                    try:
                        payload = json.loads(raw_line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(payload, dict) and payload.get("id") == task_id:
                        ok = bool(payload.get("ok"))
                        raw_err = payload.get("error")
                        raw_line_no = payload.get("line")
                        self.stop()
                        return TaskOutcome(
                            has_result=True,
                            ok=ok,
                            error=_clip_error(str(raw_err)) if raw_err is not None else None,
                            line=raw_line_no if isinstance(raw_line_no, int) else None,
                            seconds=time.monotonic() - started,
                            peak_mb=peak,
                        )
                self.stop()  # first: a straggler in the runner's session may still be writing to its stderr
                stderr = _read_from(stderr_path, stderr_offset)
                err_msg, err_line = julia_error(stderr, script)
                if not re.search(r"^ERROR:", stderr, re.MULTILINE):
                    # No Julia error header: an exit(), a kill or a crash. A crash names its signal or fatal error;
                    # otherwise the last line, and any line it names, would come from a stray warning.
                    crash = re.search(r"^(?:signal \(\d+\)|fatal:).*$", stderr, re.MULTILINE)
                    err_msg = f"runner exited with code {returncode} without a result line" + (
                        f": {crash.group(0).strip()}" if crash else ""
                    )
                    err_line = err_line if crash else None
                return TaskOutcome(
                    has_result=False,
                    ok=False,
                    error=err_msg or f"runner exited with code {returncode} without a result line",
                    line=err_line,
                    seconds=time.monotonic() - started,
                    peak_mb=peak,
                )

            now = time.monotonic()
            if now >= deadline:
                self.stop()
                return TaskOutcome(
                    has_result=False,
                    ok=False,
                    error=f"timed out after {timeout:g} s",
                    line=None,
                    seconds=now - started,
                    peak_mb=peak,
                )
            time.sleep(min(RESULT_POLL_SECONDS, max(0.0, deadline - now)))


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
    peak_mb: int | None = None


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
    """The inputs of one Julia `run` and the record it builds (`to_dict`)."""

    @property
    def failed(self) -> list[str]:
        return [str(r["name"]) for r in self.results if r["status"] == "fail" and not r["advisory"]]

    def to_dict(self) -> dict[str, object]:
        data = super().to_dict()
        data["tool"] = TOOL_RUN
        data["checker_version"] = JULIA_CHECKER_VERSION
        data["language"] = language_of(self.library) or LANGUAGE
        return data


def _resolve_project(project: Path | None) -> tuple[Path | None, str | None]:
    candidate = project if project is not None else DEFAULT_PROJECT
    resolved = candidate.resolve()
    if not (resolved / "Project.toml").is_file():
        return None, f"no Project.toml in {str(candidate)!r}"
    return resolved, None


def run(
    source_path: Path,
    *,
    spec_path: Path | None = None,
    spec_id: str | None = None,
    library: str | None = None,
    themes: Sequence[str] = THEMES,
    timeout: float = DEFAULT_TIMEOUT,
    workers: int | None = None,
    julia: str | None = None,
    project: Path | None = None,
    skip_if_static_fails: bool = False,
    keep: Path | None = None,
) -> SmokeRun:
    """The perturbation smoke run of one Julia implementation; never raises.

    `workers` is accepted for CLI and signature parity with the Python and R smoke runs;
    Julia runs every task of one source sequentially in one worker process.
    """
    _ = workers
    started = time.monotonic()
    resolved_library = (
        library or library_of(source_path) or (source_path.stem if source_path.stem in LIBRARY_LANGUAGES else None)
    )
    smoke = SmokeRun(source_path, resolved_library, tuple(themes))
    problem = _themes_problem(themes)
    if problem is not None:
        smoke.status, smoke.why, smoke.error = "skipped", "runner_error", problem
        return smoke
    try:
        _run(smoke, spec_path, spec_id, timeout, julia, project, skip_if_static_fails, keep)
    except Exception as exc:  # the record is written whatever happens; callers read status and why
        smoke.status, smoke.why, smoke.error = "skipped", "runner_error", f"{type(exc).__name__}: {exc}"
    smoke.seconds = time.monotonic() - started
    return smoke


def _run(
    smoke: SmokeRun,
    spec_path: Path | None,
    spec_id: str | None,
    timeout: float,
    julia: str | None,
    project: Path | None,
    skip_if_static_fails: bool,
    keep: Path | None,
) -> None:
    library, source_path = smoke.library, smoke.source_path
    try:
        smoke.source = source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        smoke.error = f"cannot read the source: {exc}"
        if library is not None and library not in LIBRARIES and library in LIBRARY_LANGUAGES:
            smoke.why = "not_julia"
        return
    if library is None:
        smoke.error = f"cannot tell the library from {source_path.name}; pass --library"
        return
    if library not in LIBRARIES:
        if library in LIBRARY_LANGUAGES:
            smoke.why = "not_julia"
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
    if julia is not None and (not julia or shutil.which(julia) is None):
        smoke.error = f"no Julia executable at {julia!r}"
        return
    if project is not None:
        _, project_err = _resolve_project(project)
        if project_err is not None:
            smoke.error = project_err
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

    executable = julia or DEFAULT_JULIA
    resolved_julia = shutil.which(executable) if executable else None
    if resolved_julia is None:
        smoke.error = f"no Julia executable at {executable!r}"
        return
    resolved_project, project_err = _resolve_project(project)
    if resolved_project is None:
        smoke.error = project_err
        return

    root = Path(tempfile.mkdtemp(prefix="anyplot-julia-smoke-")) if keep is None else keep.resolve()
    root.mkdir(parents=True, exist_ok=True)
    try:
        with Runner(resolved_julia, resolved_project, root) as runner:
            sample = _probe(smoke.source, record, library, runner, root / "00-sample", timeout)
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
            tasks = [_Task(index, item, theme) for index, item in enumerate(items, start=1) for theme in smoke.themes]
            for task in tasks:
                _execute_task(task, smoke.source, library, runner, sample.with_time, root, timeout)
            smoke.results = [
                _result(item, [t for t in tasks if t.perturbation is item], smoke.source) for item in items
            ]
            smoke.status, smoke.why = ("fail", "perturbation_failed") if smoke.failed else ("pass", "-")
    except RunnerStartupError as exc:
        smoke.status, smoke.why, smoke.error = "skipped", "runner_error", str(exc)
    finally:
        if keep is None:
            shutil.rmtree(root, ignore_errors=True)


def _probe(source: str, record: Record, library: str, runner: Runner, directory: Path, timeout: float) -> _Sample:
    """Run the head and `# Data` block in `runner` as the first task and read `df` and its types back."""
    assert record.block is not None
    plot_line = record.block[1]
    directory.mkdir(parents=True, exist_ok=True)
    head = "".join(source.splitlines(keepends=True)[: plot_line - 1])
    types_path = (directory / TYPES_FILE).resolve()
    rows_path = (directory / ROWS_FILE).resolve()
    types_path.unlink(missing_ok=True)
    rows_path.unlink(missing_ok=True)
    script = directory / f"{library}.jl"
    script.write_text(head + _probe_epilogue(types_path, rows_path), encoding="utf-8")
    outcome = runner.execute_task(PROBE_THEME, directory, script, timeout)
    if not outcome.has_result or not outcome.ok or not types_path.is_file() or not rows_path.is_file():
        return _Sample(
            None,
            {},
            error=outcome.error or "sample probe produced no output files",
            line=outcome.line if outcome.line is not None and outcome.line < plot_line else None,
        )
    df, with_time = read_probe(types_path, rows_path)
    raw_constants = constant_values(source)
    columns: dict[str, str | list[str]] = {}
    for role in record.constants:
        value = raw_constants.get(role)
        if isinstance(value, str) and value in df.columns:
            columns[role] = value
        elif isinstance(value, list) and value and all(item in df.columns for item in value):
            columns[role] = list(value)
    return _Sample(df, columns, with_time)


def _execute_task(
    task: _Task,
    source: str,
    library: str,
    runner: Runner,
    sample_with_time: Mapping[str, bool],
    root: Path,
    timeout: float,
) -> None:
    item, theme = task.perturbation, task.theme
    directory = root / f"{task.index:02d}-{item.name}-{theme}"
    directory.mkdir(parents=True, exist_ok=True)
    task_with_time = {item.renames.get(col, col): flag for col, flag in sample_with_time.items()}
    csv_text, kinds = table_csv(item.df, task_with_time)
    (directory / DATA_FILE).write_text(csv_text, encoding="utf-8")
    code = smoke_source(source, item, kinds)
    script = directory / f"{library}.jl"
    script.write_text(code, encoding="utf-8")
    png = directory / f"plot-{theme}.png"
    png.unlink(missing_ok=True)

    outcome = runner.execute_task(theme, directory, script, timeout)
    task.seconds = outcome.seconds
    task.peak_mb = outcome.peak_mb
    if not outcome.has_result or not outcome.ok:
        task.error = outcome.error or "task ended without a passing result line"
        task.line = line_map(source, code).get(outcome.line) if outcome.line is not None else None
        return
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
        "peak_mb": max((task.peak_mb for task in tasks if task.peak_mb is not None), default=None),
    }


# --- pair: each source in its own runner process ----------------------------------------------


@dataclass
class _Side:
    """One source of a pair: its hash, one render per theme and the first error."""

    code_sha256: str | None = None
    renders: dict[str, dict[str, object]] = field(default_factory=dict)
    error: str | None = None
    line: int | None = None

    @property
    def ok(self) -> bool:
        return (
            self.error is None
            and bool(self.renders)
            and all(render["status"] == "ok" for render in self.renders.values())
        )

    def as_dict(self) -> dict[str, object]:
        return {"code_sha256": self.code_sha256, "renders": self.renders, "error": self.error, "line": self.line}


def _render_side(
    path: Path, library: str, themes: Sequence[str], runner: Runner, root: Path, out: Path, timeout: float
) -> _Side:
    """Render `path` unchanged once per theme in `runner` and copy each raw PNG to `out/plot-{theme}.png`."""
    side = _Side()
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        side.error = f"cannot read {path}: {exc}"
        return side
    side.code_sha256 = code_sha256(source, LANGUAGE)
    out.mkdir(parents=True, exist_ok=True)

    try:
        for theme in themes:
            directory = root / theme
            directory.mkdir(parents=True, exist_ok=True)
            script = directory / f"{library}.jl"
            script.write_text(source, encoding="utf-8")
            png = directory / f"plot-{theme}.png"
            png.unlink(missing_ok=True)

            outcome = runner.execute_task(theme, directory, script, timeout)
            seconds = round(outcome.seconds, 1)
            error: str | None = None
            line: int | None = None
            size: list[int] | None = None
            if not outcome.has_result or not outcome.ok:
                error = outcome.error or "task ended without a passing result line"
                line = outcome.line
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
            side.renders[theme] = {"status": status, "size": size, "seconds": seconds, "peak_mb": outcome.peak_mb}
            if error is not None and side.error is None:
                side.error, side.line = f"{theme}: {error}", line
    except RunnerStartupError as exc:
        for theme in themes:
            if theme not in side.renders:
                side.renders[theme] = {"status": "fail", "size": None, "seconds": 0.0, "peak_mb": None}
                if side.error is None:
                    side.error = f"{theme}: {exc}"
        if side.error is None:
            side.error = str(exc)
    return side


def pair(
    new_path: Path,
    prev_path: Path,
    out_dir: Path,
    *,
    library: str | None = None,
    themes: Sequence[str] = THEMES,
    timeout: float = DEFAULT_TIMEOUT,
    julia: str | None = None,
    project: Path | None = None,
) -> dict[str, object]:
    """Render the new Julia source and the predecessor, each in its own runner process, and compare per theme."""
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
            error=f"{resolved_library!r} is not one of the Julia libraries {', '.join(LIBRARIES)}"
        ).as_dict()
        return record
    problem = _themes_problem(resolved_themes)
    if problem is not None:
        record["new"] = _Side(error=problem).as_dict()
        return record
    executable = julia or DEFAULT_JULIA
    resolved_julia = shutil.which(executable) if executable else None
    if resolved_julia is None:
        record["new"] = _Side(error=f"no Julia executable at {executable!r}").as_dict()
        return record
    resolved_project, project_err = _resolve_project(project)
    if resolved_project is None:
        record["new"] = _Side(error=project_err).as_dict()
        return record

    for side in ("new", "prev"):
        shutil.rmtree(out_dir / side, ignore_errors=True)
    root = Path(tempfile.mkdtemp(prefix="anyplot-julia-pair-"))
    try:
        with Runner(resolved_julia, resolved_project, root / "new-runner") as new_runner:
            new = _render_side(
                new_path, resolved_library, resolved_themes, new_runner, root / "new", out_dir / "new", timeout
            )
        with Runner(resolved_julia, resolved_project, root / "prev-runner") as prev_runner:
            prev = _render_side(
                prev_path, resolved_library, resolved_themes, prev_runner, root / "prev", out_dir / "prev", timeout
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
    """Run the static form check and the smoke run of one Julia catalogue file; return `(exit_code, lines)`."""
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
        "code_sha256": code_sha256(source, LANGUAGE),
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
        prog="python -m agents.anyplot.code.profiles.julia.smoke",
        description="Run a Julia (Makie) implementation on perturbed tables.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="the perturbation smoke run of one Julia source")
    run_parser.add_argument("source", type=Path)
    run_parser.add_argument("--spec", type=Path, default=None, help="default: SOURCE.parents[2]/specification.md")
    run_parser.add_argument("--spec-id", default=None, help="default: the spec file's directory name")
    run_parser.add_argument("--library", default=None, help="default: SOURCE's stem")
    run_parser.add_argument("--out", type=Path, default=None, help="write the JSON record here")
    run_parser.add_argument("--themes", type=_themes, default=THEMES, help="default: light,dark")
    run_parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds per execution")
    run_parser.add_argument(
        "--workers", type=int, default=None, help="accepted for CLI parity; tasks of one source run in one process"
    )
    run_parser.add_argument("--julia", default=None, help="Julia executable (default: julia on PATH)")
    run_parser.add_argument(
        "--project", type=Path, default=None, help="Julia project directory holding Project.toml (default: repo root)"
    )
    run_parser.add_argument("--skip-if-static-fails", action="store_true", help="skip when the static check fails")
    run_parser.add_argument("--keep", type=Path, default=None, help="keep each execution's directory here")

    pair_parser = sub.add_parser("pair", help="render two Julia sources in isolated runners and compare them")
    pair_parser.add_argument("--new", type=Path, required=True, dest="new_source")
    pair_parser.add_argument("--prev", type=Path, required=True, dest="prev_source")
    pair_parser.add_argument("--out-dir", type=Path, required=True)
    pair_parser.add_argument("--library", default=None)
    pair_parser.add_argument("--out", type=Path, default=None)
    pair_parser.add_argument("--themes", type=_themes, default=THEMES)
    pair_parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    pair_parser.add_argument("--julia", default=None, help="Julia executable (default: julia on PATH)")
    pair_parser.add_argument(
        "--project", type=Path, default=None, help="Julia project directory holding Project.toml (default: repo root)"
    )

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
            julia=args.julia,
            project=args.project,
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
                julia=args.julia,
                project=args.project,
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
