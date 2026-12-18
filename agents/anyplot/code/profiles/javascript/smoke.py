"""The perturbation smoke run for JavaScript and TSX implementations.

The JavaScript counterpart of `core/smoke_run.py`, `agents/anyplot/code/profiles/r/smoke.py`,
and `agents/anyplot/code/profiles/julia/smoke.py` (`docs/concepts/adaptable-code.md`,
"Perturbation smoke run") for all five JavaScript catalogue libraries (`chartjs`, `d3`,
`echarts`, `highcharts` as `.js`, and `muix` as `.tsx`). It composes the static JavaScript
checker (`form.py`), the language-neutral table perturbations (`core.perturbation`), the
chat's canonical `data.csv` -> `read_kinds` -> `typed_json` data entry path
(`prepare.cell_texts`, `kinds.read_kinds`, `typed_json.typed_json`,
`loader.LOADER_STATEMENT`), the canvas check (`core.canvas`), pixel-exact render identity
(`core.render_identity`), and the execution helpers of `core.smoke_run`.

Three commands (matching `core.smoke_run`, R, and Julia in arguments, JSON records, and exit codes):

* `run SOURCE`: runs the head and `// Data` block once in a blank Chromium page (`probe.mjs`,
  `ANYPLOT_THEME=light`, `TZ=UTC`) with the library's bundle and page globals loaded as
  `automation/js-render/render.mjs` loads them, validates every row and cell of `data` in the
  page, reconstructs a typed pandas `DataFrame`, builds the perturbed tables with
  `core.perturbation.perturbations`, serializes each table through canonical `data.csv` and
  `typed_json` to `data.json` (`ANYPLOT_DATA_JSON`), replaces the `// Data` block with
  `const data = window.ANYPLOT_DATA;`, rewrites every `// role:` constant through
  `perturbation.renames`, and renders each table and theme in a fresh `render.mjs` process
  under `TZ=UTC` (no console errors, exit 0, PNG on canvas). In addition, it renders the
  unmodified `SOURCE` under `TZ=UTC` and `TZ=America/New_York` (`light` theme) and records
  pixel identity between the two time zones as a binding `"zone"` result. Exit 0 on pass or
  skipped, 1 on fail, 2 on `runner_error`.
* `pair --new NEW --prev PREV --out-dir DIR`: renders both JavaScript sources unchanged in
  fresh `render.mjs` processes under `TZ=UTC` and compares the raw PNGs per theme with
  `core.render_identity`. Exit 0 identical, 1 different, 2 error.
* `selfcheck SOURCE`: runs `form.check` and `run` in one command and appends one attempt
  entry to a JSON-lines log. Exit 0 when the static check passes (or is excluded) and the
  smoke run passes or skips for `shape:*` or `no_perturbations:*`.

Usage::

    python -m agents.anyplot.code.profiles.javascript.smoke run plots/line-basic/implementations/javascript/muix.tsx
    python -m agents.anyplot.code.profiles.javascript.smoke pair --new NEW.js --prev PREV.js --out-dir /tmp/pair
    python -m agents.anyplot.code.profiles.javascript.smoke selfcheck plots/line-basic/implementations/javascript/muix.tsx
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
import urllib.parse
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api.types import (
    is_bool_dtype,
    is_datetime64_any_dtype,
    is_integer_dtype,
    is_numeric_dtype,
    is_object_dtype,
    is_string_dtype,
)

from core.adaptability import EXTRA_ROLE, RULE_CLASSES, Record, spec_context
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

from ....data.kinds import ColumnKinds, read_kinds
from ....data.prepare import cell_texts
from ....data.typed_json import typed_json
from ....schemas import ColumnDtype
from ...treesitter import Source, column, first_line, js_named, js_string, js_unwrap, syntax_problems
from .form import (
    DATA_MARKER,
    JAVASCRIPT_CHECKER_VERSION,
    PLOT_MARKER,
    REPO_ROOT,
    check,
    check_source,
    column_constants,
    library_of,
)
from .loader import LOADER_STATEMENT
from .regions import LIBRARIES, TSX_LIBRARIES, find_regions, grammar_for, strings_of


LANGUAGE = "javascript"
DEFAULT_NODE = "node"
TOOL_RUN = "agents.anyplot.code.profiles.javascript.smoke run"
TOOL_PAIR = "agents.anyplot.code.profiles.javascript.smoke pair"
PROBE_SCRIPT = Path(__file__).resolve().with_name("probe.mjs")
RENDER_SCRIPT = REPO_ROOT / "automation" / "js-render" / "render.mjs"
PROBE_FILE = "sample_probe.json"
DATA_JSON_FILE = "data.json"
JS_LOCALE = "C.UTF-8"
UTC_TZ = "UTC"
SECOND_TZ = "America/New_York"
ZONE_NAME = "zone"

_DROPPED_HARNESS_VARS = (
    "ANYPLOT_SANDBOX",
    "ANYPLOT_NO_HTML",
    "ANYPLOT_PAGE_ONLY",
    "ANYPLOT_DATA_JSON",
    "ANYPLOT_IMPORT_ALLOWLIST",
    "ANYPLOT_FIGURE_PACKAGE",
)
_PSEUDO_FILES = frozenset({"<anonymous>", "<stdin>", "about:blank"})
_MAX_ERROR_CHARS = 300
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_CONSOLE_ERRORS_RE = re.compile(r"^render:\s+(?P<count>\d+)\s+console error\(s\) during render\b", re.MULTILINE)
_SNIPPET_THREW_PREFIX = "Error: render: the snippet threw while drawing:"
_ESBUILD_BANNER_RE = re.compile(r"^✘\s*\[ERROR\]\s*(?P<msg>.+)$")
_ESBUILD_INLINE_RE = re.compile(r"^[^\s:]+:\d+:\d+:\s*ERROR:\s*(?P<msg>.+)$")
_STACK_FRAME_RE = re.compile(r"^\s*at\s+")
_LOCATION_RE = re.compile(r"(?<![^\s(\"''])(?P<file>(?:file://)?[^\s:()\"']+):(?P<line>\d+)(?::\d+)?")


class _ProbeRunnerError(Exception):
    """Raised when `probe.mjs` exits 2 for a runner/environment problem rather than a bad sample."""


def script_name(library: str) -> str:
    """Canonical script filename (`muix.tsx` for MUI X, `<library>.js` for the other JavaScript libraries)."""
    return f"{library}.tsx" if library in TSX_LIBRARIES else f"{library}.js"


def js_execution_env(theme: str, *, tz: str = UTC_TZ, data_json: Path | None = None) -> dict[str, str]:
    """`core.smoke_run.execution_env` pinned to `tz` and a UTF-8 locale, without stray sandbox variables."""
    env = execution_env(theme)
    for key in _DROPPED_HARNESS_VARS:
        env.pop(key, None)
    env.update(TZ=tz, LANG=JS_LOCALE, LC_ALL=JS_LOCALE)
    if data_json is not None:
        env["ANYPLOT_DATA_JSON"] = str(data_json.resolve())
    return env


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


def _build_root() -> Path:
    custom = os.environ.get("ANYPLOT_NODE_MODULES")
    return Path(custom).resolve().parent if custom else REPO_ROOT


def _same_file(name: str, script: Path) -> bool:
    if not name or name in _PSEUDO_FILES:
        return False
    candidate = name
    if candidate.startswith("file://"):
        parsed = urllib.parse.urlparse(candidate)
        if parsed.scheme != "file" or not parsed.path:
            return False
        candidate = urllib.parse.unquote(parsed.path)
    target_real = os.path.realpath(script)
    expanded = os.path.expanduser(candidate)
    if os.path.isabs(expanded):
        return os.path.realpath(expanded) == target_real
    if os.path.realpath(os.path.join(script.parent, expanded)) == target_real:
        return True
    return os.path.realpath(os.path.join(_build_root(), expanded)) == target_real


def console_error(stderr: str) -> str | None:
    """Return the console-error summary from `render.mjs` stderr when at least one console error was logged."""
    clean = _ANSI_RE.sub("", stderr)
    match = _CONSOLE_ERRORS_RE.search(clean)
    if match is None or int(match.group("count")) <= 0:
        return None
    tail_lines = clean[match.start() :].splitlines()
    header = tail_lines[0].strip()
    detail = next((line.strip() for line in tail_lines[1:] if line.startswith("  ") and line.strip()), None)
    return _clip_error(f"{header} {detail}" if detail else header)


def js_error(stderr: str, script: Path) -> tuple[str | None, int | None]:
    """Extract the first meaningful error line and, when `stderr` names `script` itself, its 1-based line."""
    clean = _ANSI_RE.sub("", stderr)
    lines = clean.splitlines()

    line: int | None = None
    for raw in lines:
        for loc in _LOCATION_RE.finditer(raw):
            if _same_file(loc["file"], script):
                candidate = int(loc["line"])
                if candidate >= 1:
                    line = candidate
                    break
        if line is not None:
            break

    message: str | None = None
    for idx, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped == _SNIPPET_THREW_PREFIX:
            follow = next((item.strip() for item in lines[idx + 1 :] if item.strip()), None)
            if follow is not None:
                message = follow.replace("SyntaxError: Failed to execute 'write' on 'Document': ", "SyntaxError: ")
                break
        banner = _ESBUILD_BANNER_RE.match(stripped)
        if banner is not None:
            message = f"ERROR: {banner.group('msg').strip()}"
            break
        inline = _ESBUILD_INLINE_RE.match(stripped)
        if inline is not None:
            message = f"ERROR: {inline.group('msg').strip()}"
            break

    if message is None:
        non_frames = [
            stripped
            for raw in lines
            if (stripped := raw.strip())
            and stripped != _SNIPPET_THREW_PREFIX
            and not _STACK_FRAME_RE.match(raw)
            and not stripped.startswith(("Error: Build failed with ", "╵", "╷"))
        ]
        if non_frames:
            preferred = next((item for item in non_frames if item.startswith(("Error:", "render:"))), None)
            message = preferred or non_frames[0]
        else:
            tail = [stripped for raw in lines if (stripped := raw.strip())]
            message = tail[-1] if tail else None

    return _clip_error(message), line


# --- source mutations and canonical table serialization ---------------------------------------


def _parse_js(source: str, library: str | None, *, require_valid: bool = True) -> Source:
    """Parse `source` under `library`'s grammar, or try `javascript` then `tsx` when `library` is omitted."""
    if library is not None:
        src = Source(source, grammar_for(library))
        problems = syntax_problems(src.tree, limit=1)
        if require_valid and problems:
            raise ValueError(f"the source does not parse: {problems[0].message()}")
        return src

    js_src = Source(source, "javascript")
    js_problems = syntax_problems(js_src.tree, limit=1)
    if not js_problems:
        return js_src
    tsx_src = Source(source, "tsx")
    if not syntax_problems(tsx_src.tree, limit=1):
        return tsx_src
    if require_valid:
        raise ValueError(f"the source does not parse: {js_problems[0].message()}")
    return js_src


def _strict_block(src: Source) -> tuple[int, int] | None:
    """1-based `(data_line, plot_line)` of the strict column-0 `// Data` and `// Plot` markers, or None."""
    data_lines: list[int] = []
    plot_lines: list[int] = []
    for node in src.root.children:
        if node.type != "comment" or column(node) != 0:
            continue
        text = src.text(node)
        if not text.startswith("//"):
            continue
        line = first_line(node)
        if DATA_MARKER.match(text):
            data_lines.append(line)
        elif PLOT_MARKER.match(text):
            plot_lines.append(line)
    if not data_lines:
        return None
    after = [line for line in plot_lines if line > data_lines[0]]
    return (data_lines[0], after[0]) if after else None


def js_literal(value: str) -> str:
    """Format `value` as a single-line JavaScript double-quoted string literal."""
    return json.dumps(value, ensure_ascii=False).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def constant_values(source: str, *, library: str | None = None) -> dict[str, str | list[str]]:
    """Map each non-extra `// role:` constant's role to its literal column name or list of column names."""
    src = _parse_js(source, library, require_valid=False)
    if syntax_problems(src.tree, limit=1):
        return {}
    values: dict[str, str | list[str]] = {}
    for constant in column_constants(src):
        if constant.role == EXTRA_ROLE:
            continue
        val = js_unwrap(constant.value)
        single = js_string(src, val)
        if single is not None:
            values[constant.role] = single
            continue
        if val.type == "array":
            arr = strings_of(src, val)
            if arr is not None:
                values[constant.role] = list(arr)
    return values


def replace_block(source: str, replacement: str = LOADER_STATEMENT, *, library: str | None = None) -> str:
    """Replace the statements between the strict `// Data` and `// Plot` markers; both markers stay."""
    src = _parse_js(source, library)
    block = _strict_block(src)
    if block is None:
        raise ValueError("the source has no // Data ... // Plot block")
    start, end = block
    lines = source.splitlines(keepends=True)
    body = replacement if replacement.endswith("\n") else replacement + "\n"
    return "".join(lines[:start]) + body + "\n" + "".join(lines[end - 1 :])


def rewrite_columns(source: str, renames: Mapping[str, str], *, library: str | None = None) -> str:
    """Rewrite every `// role:` constant's string value(s), `// role: extra` included, through `renames`."""
    src = _parse_js(source, library)
    if not renames:
        return source
    edits: list[tuple[int, int, str]] = []
    for constant in column_constants(src):
        val = js_unwrap(constant.value)
        single = js_string(src, val)
        if single is not None:
            if single in renames:
                span = src.node_span(val)
                edits.append((span.start, span.end, js_literal(renames[single])))
            continue
        if val.type == "array" and strings_of(src, val) is not None:
            for item in js_named(val):
                item_node = js_unwrap(item)
                item_text = js_string(src, item_node)
                if item_text is not None and item_text in renames:
                    span = src.node_span(item_node)
                    edits.append((span.start, span.end, js_literal(renames[item_text])))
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
    if is_string_dtype(series.dtype):
        return "text"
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


def table_csv(df: pd.DataFrame, with_time: Mapping[str, bool] | None = None) -> tuple[str, ColumnKinds]:
    """Format `df` as canonical `data.csv` text and compute its `ColumnKinds` via `read_kinds`."""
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
    return csv_text, read_kinds(csv_text, dtypes)


def table_json(df: pd.DataFrame, with_time: Mapping[str, bool] | None = None) -> str:
    """Serialize `df` through the chat's canonical `data.csv` -> `read_kinds` -> `typed_json` entry path."""
    csv_text, kinds = table_csv(df, with_time)
    return typed_json(csv_text, kinds)


def smoke_source(source: str, perturbation: Perturbation, *, library: str | None = None) -> str:
    """Build the JavaScript run form: replace `// Data` with `LOADER_STATEMENT` and rename `// role:` constants."""
    return rewrite_columns(
        replace_block(source, LOADER_STATEMENT, library=library), perturbation.renames, library=library
    )


# --- blank-page JavaScript sample probe -------------------------------------------------------


def _probe_epilogue() -> str:
    """In-scope epilogue capturing `data` onto `window.__anyplotProbe` in classic scripts and TSX modules."""
    return (
        ";\n// --- agents.anyplot.code.profiles.javascript.smoke sample probe ---\n"
        "(() => {\n"
        "  try {\n"
        "    Object.assign(window, { __anyplotProbe: { ok: true, value: data } });\n"
        "  } catch (err) {\n"
        "    Object.assign(window, {\n"
        "      __anyplotProbe: {\n"
        "        ok: false,\n"
        "        unbound: err instanceof ReferenceError,\n"
        "        error: String(err && err.message ? err.message : err),\n"
        "      },\n"
        "    });\n"
        "  }\n"
        "})();\n"
    )


def _series_from_probe(
    kind: str, raw_cells: Sequence[object], *, nullable: bool = False
) -> tuple[pd.Series, bool | None]:
    has_missing = nullable or any(cell is None for cell in raw_cells)
    if kind == "date":
        stamps = pd.Series([None if cell is None else str(cell) for cell in raw_cells], dtype="str")
        return pd.to_datetime(stamps, format="%Y-%m-%d"), False
    if kind == "datetime":
        stamps = pd.Series([None if cell is None else str(cell) for cell in raw_cells], dtype="str")
        return pd.to_datetime(stamps, format="ISO8601", utc=True), True
    if kind == "number":
        # JavaScript has no integer type; typing every numeric column as float64 ensures `missing_number` binds.
        floats = [np.nan if cell is None else float(str(cell)) for cell in raw_cells]
        return pd.Series(floats, dtype=np.dtype("float64")), None
    if kind == "boolean":
        if not raw_cells or has_missing:
            bools: list[bool | pd._libs.missing.NAType] = [pd.NA if cell is None else bool(cell) for cell in raw_cells]
            return pd.Series(bools, dtype=pd.BooleanDtype()), None
        return pd.Series([bool(cell) for cell in raw_cells], dtype=np.dtype("bool")), None
    if kind in ("string", "null"):
        texts: list[str | pd._libs.missing.NAType] = [pd.NA if cell is None else str(cell) for cell in raw_cells]
        return pd.Series(texts, dtype=pd.StringDtype()), None
    raise ValueError(f"unknown probe column kind {kind!r}")


def read_probe(probe_path: Path) -> tuple[pd.DataFrame, dict[str, bool]]:
    """Read `sample_probe.json` into a typed pandas `DataFrame` and datetime `with_time` map."""
    payload = json.loads(probe_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("status") != "pass":
        raise ValueError(f"probe record did not pass: {payload!r}")
    raw_schema = payload.get("schema")
    raw_rows = payload.get("rows")
    if not isinstance(raw_schema, list) or not isinstance(raw_rows, list):
        raise ValueError("malformed probe JSON schema or rows")
    if not raw_schema:
        return pd.DataFrame(), {}

    schema: list[tuple[str, str, bool]] = []
    seen_names: set[str] = set()
    for entry in raw_schema:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("name"), str)
            or not isinstance(entry.get("kind"), str)
        ):
            raise ValueError(f"malformed probe schema entry: {entry!r}")
        name = entry["name"]
        if name in seen_names:
            raise ValueError(f"duplicate column name in probe schema: {name!r}")
        seen_names.add(name)
        schema.append((name, entry["kind"], bool(entry.get("nullable", False))))

    for row in raw_rows:
        if not isinstance(row, list) or len(row) != len(schema):
            width = len(row) if isinstance(row, list) else "non-list"
            raise ValueError(f"probe row has {width} columns, expected {len(schema)}")

    columns_data: dict[str, pd.Series] = {}
    with_time: dict[str, bool] = {}
    for col_idx, (name, kind, nullable) in enumerate(schema):
        cells = [row[col_idx] for row in raw_rows]
        series, time_flag = _series_from_probe(kind, cells, nullable=nullable)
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
    peak_mb: int | None = None
    data: str = ""
    """The perturbed table as JSON, from `_prepare`."""
    code: str = ""
    """The run form of the source, from `_prepare`."""


def _prepare(tasks: Sequence[_Task], source: str, library: str, sample_with_time: Mapping[str, bool]) -> None:
    """Fill each task's table and run form on the calling thread, before the pool starts.

    `smoke_source` parses with tree-sitter, whose parser and grammar are not shared safely across threads, so
    only the subprocess runs on the pool."""
    built: dict[int, tuple[str, str]] = {}
    for task in tasks:
        item = task.perturbation
        if id(item) not in built:
            task_with_time = {item.renames.get(col, col): flag for col, flag in sample_with_time.items()}
            built[id(item)] = (table_json(item.df, task_with_time), smoke_source(source, item, library=library))
        task.data, task.code = built[id(item)]


@dataclass
class _ZoneTask:
    """One execution of the unmodified source under one `TZ` (`UTC` or `America/New_York`) in `light` theme."""

    tz: str
    slug: str
    png: Path | None = None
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
    """The inputs of one JavaScript `run` and the record it builds (`to_dict`)."""

    @property
    def failed(self) -> list[str]:
        return [str(r["name"]) for r in self.results if r["status"] == "fail" and not r["advisory"]]

    def to_dict(self) -> dict[str, object]:
        data = super().to_dict()
        lang = language_of(self.library) or LANGUAGE
        data["tool"] = TOOL_RUN
        data["checker_version"] = JAVASCRIPT_CHECKER_VERSION
        data["language"] = lang
        if self.source is not None:
            data["code_sha256"] = code_sha256(self.source, lang)
        return data


def _resolve_library(source_path: Path, explicit: str | None) -> str | None:
    if explicit is not None:
        return explicit
    detected = library_of(source_path)
    if detected is not None:
        return detected
    if source_path.stem not in LIBRARIES and source_path.stem in LIBRARY_LANGUAGES:
        return source_path.stem
    return None


def run(
    source_path: Path,
    *,
    spec_path: Path | None = None,
    spec_id: str | None = None,
    library: str | None = None,
    themes: Sequence[str] = THEMES,
    timeout: float = DEFAULT_TIMEOUT,
    workers: int | None = None,
    node: str | None = None,
    skip_if_static_fails: bool = False,
    keep: Path | None = None,
) -> SmokeRun:
    """The perturbation smoke run of one JavaScript or TSX implementation; never raises."""
    started = time.monotonic()
    resolved_library = _resolve_library(source_path, library)
    smoke = SmokeRun(source_path, resolved_library, tuple(themes))
    problem = _themes_problem(themes)
    if problem is not None:
        smoke.status, smoke.why, smoke.error = "skipped", "runner_error", problem
        return smoke
    try:
        _run(smoke, spec_path, spec_id, timeout, workers, node, skip_if_static_fails, keep)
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
    node: str | None,
    skip_if_static_fails: bool,
    keep: Path | None,
) -> None:
    library, source_path = smoke.library, smoke.source_path
    try:
        smoke.source = source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        smoke.error = f"cannot read the source: {exc}"
        if library is not None and library not in LIBRARIES and library in LIBRARY_LANGUAGES:
            smoke.why = "not_javascript"
        return
    if library is None:
        smoke.error = f"cannot tell the library from {source_path.name}; pass --library"
        return
    if library not in LIBRARIES:
        if library in LIBRARY_LANGUAGES:
            smoke.why = "not_javascript"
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
    if node is not None and (not node or shutil.which(node) is None):
        smoke.error = f"no Node.js executable at {node!r}"
        return

    record = check_source(smoke.source, smoke.spec_id, library=library, roles=roles, shape=shape)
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

    executable = node or DEFAULT_NODE
    resolved_node = shutil.which(executable) if executable else None
    if resolved_node is None:
        smoke.error = f"no Node.js executable at {executable!r}"
        return
    if not PROBE_SCRIPT.is_file():
        smoke.error = f"missing probe script {PROBE_SCRIPT}"
        return
    if not RENDER_SCRIPT.is_file():
        smoke.error = f"missing render harness {RENDER_SCRIPT}"
        return

    root = Path(tempfile.mkdtemp(prefix="anyplot-js-smoke-")) if keep is None else keep.resolve()
    root.mkdir(parents=True, exist_ok=True)
    try:
        try:
            sample = _probe(smoke.source, record, library, resolved_node, root / "00-sample", timeout)
        except _ProbeRunnerError as exc:
            smoke.status, smoke.why, smoke.error = "skipped", "runner_error", str(exc)
            return
        smoke.sample = sample.as_dict()
        if sample.df is None:
            smoke.status, smoke.why = "fail", "sample_failed"
            return
        if shape == "matrix" and any(
            not is_numeric_dtype(sample.df[col]) or is_bool_dtype(sample.df[col]) for col in sample.df.columns
        ):
            sample.df = None
            sample.error = "smoke_run: matrix data must have numeric columns"
            smoke.sample = sample.as_dict()
            smoke.status, smoke.why = "fail", "sample_failed"
            return
        items = perturbations(sample.df, sample.columns, roles, shape, record.color_role)
        if not items:
            smoke.why = f"no_perturbations:{shape}"
            return
        count = workers or DEFAULT_WORKERS
        tasks = [_Task(index, item, theme) for index, item in enumerate(items, start=1) for theme in smoke.themes]
        zone_index = len(items) + 1
        zone_utc = _ZoneTask(UTC_TZ, f"{zone_index:02d}-zone-utc")
        zone_ny = _ZoneTask(SECOND_TZ, f"{zone_index:02d}-zone-america-new-york")
        source_text = smoke.source
        _prepare(tasks, source_text, library, sample.with_time)

        def run_job(job: _Task | _ZoneTask) -> None:
            if isinstance(job, _Task):
                _execute_task(job, source_text, library, resolved_node, root, timeout)
            else:
                _execute_zone_task(job, source_text, library, resolved_node, root, timeout)

        all_jobs: list[_Task | _ZoneTask] = [*tasks, zone_utc, zone_ny]
        with ThreadPoolExecutor(max_workers=max(1, count)) as pool:
            list(pool.map(run_job, all_jobs))

        smoke.results = [_result(item, [t for t in tasks if t.perturbation is item], source_text) for item in items]
        smoke.results.append(_zone_result(zone_utc, zone_ny, len(sample.df), source_text))
        smoke.status, smoke.why = ("fail", "perturbation_failed") if smoke.failed else ("pass", "-")
    finally:
        if keep is None:
            shutil.rmtree(root, ignore_errors=True)


def _probe(source: str, record: Record, library: str, node: str, directory: Path, timeout: float) -> _Sample:
    """Run the head and `// Data` block in `probe.mjs` and read `data` and its column kinds back."""
    assert record.block is not None
    plot_line = record.block[1]
    directory.mkdir(parents=True, exist_ok=True)
    head = "".join(source.splitlines(keepends=True)[: plot_line - 1])
    if head and not head.endswith(("\n", "\r")):
        head += "\n"
    probe_path = (directory / PROBE_FILE).resolve()
    probe_path.unlink(missing_ok=True)
    script = directory / script_name(library)
    script.write_text(head + _probe_epilogue(), encoding="utf-8")
    orientation = find_regions(source, library=library).orientation

    execution = execute(
        [node, str(PROBE_SCRIPT), script.name, str(probe_path), str(plot_line), orientation],
        directory,
        js_execution_env(PROBE_THEME),
        timeout,
    )
    stopped = execution.stopped(timeout)
    if stopped is not None:
        return _Sample(None, {}, error=stopped)
    # Every sample failure writes its outcome file; an exit without one is the runner's (a missing package fails the
    # probe's imports with exit 1 before its own handler runs), never the chart's.
    if execution.returncode != 0 and not probe_path.is_file():
        error, _ = js_error(execution.stderr, script)
        raise _ProbeRunnerError(error or "JavaScript probe runner failed")

    if probe_path.is_file():
        try:
            payload = json.loads(probe_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return _Sample(None, {}, error=f"unreadable probe output: {exc}")
        if isinstance(payload, dict) and payload.get("status") == "fail":
            raw_line = payload.get("line")
            err_line = raw_line if isinstance(raw_line, int) and 1 <= raw_line < plot_line else None
            err_text = _clip_error(str(payload.get("error") or "")) or "sample probe failed"
            return _Sample(None, {}, error=err_text, line=err_line)

    if execution.returncode != 0 or not probe_path.is_file():
        error, line = js_error(execution.stderr, script)
        return _Sample(
            None,
            {},
            error=error or f"exit code {execution.returncode}",
            line=line if line is not None and 1 <= line < plot_line else None,
        )

    df, with_time = read_probe(probe_path)
    raw_constants = constant_values(source, library=library)
    columns: dict[str, str | list[str]] = {}
    for role in record.constants:
        value = raw_constants.get(role)
        if isinstance(value, str) and value in df.columns:
            columns[role] = value
        elif isinstance(value, list) and value and all(item in df.columns for item in value):
            columns[role] = list(value)
    return _Sample(df, columns, with_time)


def _execute_task(task: _Task, source: str, library: str, node: str, root: Path, timeout: float) -> None:
    item, theme = task.perturbation, task.theme
    directory = root / f"{task.index:02d}-{item.name}-{theme}"
    directory.mkdir(parents=True, exist_ok=True)
    data_path = directory / DATA_JSON_FILE
    data_path.write_text(task.data, encoding="utf-8")
    code = task.code
    script = directory / script_name(library)
    script.write_text(code, encoding="utf-8")
    png = directory / f"plot-{theme}.png"
    png.unlink(missing_ok=True)

    execution = execute(
        [node, str(RENDER_SCRIPT), script.name], directory, js_execution_env(theme, data_json=data_path), timeout
    )
    task.seconds = execution.seconds
    task.peak_mb = execution.peak_mb
    stopped = execution.stopped(timeout)
    if stopped is not None:
        task.error = stopped
        return
    if execution.returncode != 0:
        error, line = js_error(execution.stderr, script)
        task.error = error or f"exit code {execution.returncode}"
        task.line = line_map(source, code).get(line) if line is not None else None
        return
    logged_error = console_error(execution.stderr)
    if logged_error is not None:
        task.error = logged_error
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


def _execute_zone_task(task: _ZoneTask, source: str, library: str, node: str, root: Path, timeout: float) -> None:
    directory = root / task.slug
    directory.mkdir(parents=True, exist_ok=True)
    script = directory / script_name(library)
    script.write_text(source, encoding="utf-8")
    png = directory / f"plot-{PROBE_THEME}.png"
    png.unlink(missing_ok=True)

    execution = execute(
        [node, str(RENDER_SCRIPT), script.name], directory, js_execution_env(PROBE_THEME, tz=task.tz), timeout
    )
    task.seconds = execution.seconds
    task.peak_mb = execution.peak_mb
    stopped = execution.stopped(timeout)
    if stopped is not None:
        task.error = f"TZ={task.tz}: {stopped}"
        return
    if execution.returncode != 0:
        error, line = js_error(execution.stderr, script)
        task.error = f"TZ={task.tz}: {error or f'exit code {execution.returncode}'}"
        task.line = line
        return
    logged_error = console_error(execution.stderr)
    if logged_error is not None:
        task.error = f"TZ={task.tz}: {logged_error}"
        return
    if not png.is_file():
        task.error = f"TZ={task.tz}: no plot-{PROBE_THEME}.png written"
        return
    try:
        verdict = check_png(png, library)
    except (NotAPngError, OSError) as exc:
        task.error = f"TZ={task.tz}: plot-{PROBE_THEME}.png is not a readable PNG: {exc}"
        return
    task.canvas = f"{verdict.width}x{verdict.height}"
    if not verdict.ok:
        (tw, th) = verdict.target
        task.error = f"TZ={task.tz}: canvas {verdict.width}x{verdict.height}, target {tw}x{th} (+-{TOLERANCE} px)"
        return
    task.png = png
    task.passed = True


def _zone_result(utc_task: _ZoneTask, ny_task: _ZoneTask, rows: int, source: str | None) -> dict[str, object]:
    error: str | None = None
    line: int | None = None
    # A render that did not pass is a failure even without an error text: an unset error must never read as identical.
    if not utc_task.passed:
        error, line = utc_task.error or f"TZ={UTC_TZ} render did not finish", utc_task.line
    elif not ny_task.passed:
        error, line = ny_task.error or f"TZ={SECOND_TZ} render did not finish", ny_task.line
    else:
        assert utc_task.png is not None and ny_task.png is not None
        identity = compare(utc_task.png, ny_task.png, bound=0.0, tolerance=0)
        if not identity.same_size:
            error = (
                f"TZ={SECOND_TZ} canvas {identity.new_size[0]}x{identity.new_size[1]} "
                f"differs from TZ={UTC_TZ} {identity.old_size[0]}x{identity.old_size[1]}"
            )
        elif not identity.passed:
            pct = (identity.fraction or 0.0) * 100
            error = f"TZ={SECOND_TZ} render differs from TZ={UTC_TZ} ({identity.differing:,} pixels, {pct:.3f}%)"

    failed = error is not None
    canvas = {PROBE_THEME: ny_task.canvas or utc_task.canvas} if (ny_task.canvas or utc_task.canvas) else None
    peaks = [mb for mb in (utc_task.peak_mb, ny_task.peak_mb) if mb is not None]
    return {
        "name": ZONE_NAME,
        "description": f"unmodified source rendered under TZ={SECOND_TZ} matches TZ={UTC_TZ} pixel for pixel",
        "advisory": False,
        "status": "fail" if failed else "pass",
        "rows": rows,
        "theme": PROBE_THEME if failed else None,
        "error": error,
        "line": line if failed else None,
        "code": source_line(source or "", line) if failed else None,
        "canvas": canvas,
        "stale_labels": [],
        "seconds": round(utc_task.seconds + ny_task.seconds, 1),
        "peak_mb": max(peaks, default=None),
    }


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


# --- pair: two renders in one environment -----------------------------------------------------


@dataclass
class _Side:
    """One source of a pair: its hash, one render per theme, and the first error."""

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
    path: Path, library: str, themes: Sequence[str], node: str, root: Path, out: Path, timeout: float
) -> _Side:
    """Render `path` unchanged once per theme under `TZ=UTC` and copy each raw PNG to `out/plot-{theme}.png`."""
    side = _Side()
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        side.error = f"cannot read {path}: {exc}"
        return side
    side.code_sha256 = code_sha256(source, LANGUAGE)
    out.mkdir(parents=True, exist_ok=True)

    def render(theme: str) -> tuple[str, dict[str, object], str | None, int | None]:
        directory = root / theme
        directory.mkdir(parents=True, exist_ok=True)
        script = directory / script_name(library)
        script.write_text(source, encoding="utf-8")
        png = directory / f"plot-{theme}.png"
        png.unlink(missing_ok=True)
        execution = execute([node, str(RENDER_SCRIPT), script.name], directory, js_execution_env(theme), timeout)
        seconds = round(execution.seconds, 1)
        error: str | None = None
        line: int | None = None
        size: list[int] | None = None
        stopped = execution.stopped(timeout)
        if stopped is not None:
            error = stopped
        elif execution.returncode != 0:
            error, line = js_error(execution.stderr, script)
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
        render_record: dict[str, object] = {
            "status": status,
            "size": size,
            "seconds": seconds,
            "peak_mb": execution.peak_mb,
        }
        return theme, render_record, error, line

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
    node: str | None = None,
) -> dict[str, object]:
    """Render the new JavaScript source, then the predecessor, in one environment and compare per theme."""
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
            error=f"{resolved_library!r} is not one of the JavaScript libraries {', '.join(LIBRARIES)}"
        ).as_dict()
        return record
    problem = _themes_problem(resolved_themes)
    if problem is not None:
        record["new"] = _Side(error=problem).as_dict()
        return record
    executable = node or DEFAULT_NODE
    resolved_node = shutil.which(executable) if executable else None
    if resolved_node is None:
        record["new"] = _Side(error=f"no Node.js executable at {executable!r}").as_dict()
        return record
    if not RENDER_SCRIPT.is_file():
        record["new"] = _Side(error=f"missing render harness {RENDER_SCRIPT}").as_dict()
        return record

    for side in ("new", "prev"):
        shutil.rmtree(out_dir / side, ignore_errors=True)
    root = Path(tempfile.mkdtemp(prefix="anyplot-js-pair-"))
    try:
        new = _render_side(
            new_path, resolved_library, resolved_themes, resolved_node, root / "new", out_dir / "new", timeout
        )
        prev = _render_side(
            prev_path, resolved_library, resolved_themes, resolved_node, root / "prev", out_dir / "prev", timeout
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
    """Run the static form check and the smoke run of one JavaScript catalogue file; return `(exit_code, lines)`."""
    if library_of(source_path) is None:
        return 2, [f"::error::selfcheck cannot tell the library from {source_path.name}"]
    try:
        source = source_path.read_text(encoding="utf-8")
        record = check(source_path)
    except (OSError, UnicodeDecodeError, IndexError, ValueError) as exc:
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
        prog="python -m agents.anyplot.code.profiles.javascript.smoke",
        description="Run a JavaScript or TSX implementation on perturbed tables.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="the perturbation smoke run of one JavaScript source")
    run_parser.add_argument("source", type=Path)
    run_parser.add_argument("--spec", type=Path, default=None, help="default: SOURCE.parents[2]/specification.md")
    run_parser.add_argument("--spec-id", default=None, help="default: the spec file's directory name")
    run_parser.add_argument("--library", default=None, help="default: SOURCE's stem")
    run_parser.add_argument("--out", type=Path, default=None, help="write the JSON record here")
    run_parser.add_argument("--themes", type=_themes, default=THEMES, help="default: light,dark")
    run_parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds per execution")
    run_parser.add_argument("--workers", type=int, default=None, help="parallel executions (default 4)")
    run_parser.add_argument("--node", default=None, help="Node.js executable (default: node on PATH)")
    run_parser.add_argument("--skip-if-static-fails", action="store_true", help="skip when the static check fails")
    run_parser.add_argument("--keep", type=Path, default=None, help="keep each execution's directory here")

    pair_parser = sub.add_parser("pair", help="render two JavaScript sources in one environment and compare them")
    pair_parser.add_argument("--new", type=Path, required=True, dest="new_source")
    pair_parser.add_argument("--prev", type=Path, required=True, dest="prev_source")
    pair_parser.add_argument("--out-dir", type=Path, required=True)
    pair_parser.add_argument("--library", default=None)
    pair_parser.add_argument("--out", type=Path, default=None)
    pair_parser.add_argument("--themes", type=_themes, default=THEMES)
    pair_parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    pair_parser.add_argument("--node", default=None, help="Node.js executable (default: node on PATH)")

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
            node=args.node,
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
                node=args.node,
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
