"""Static adaptable-code form checker for JavaScript and TSX implementations.

The JavaScript counterpart of `core/adaptability.py`, `agents/anyplot/code/profiles/r/form.py`,
and `agents/anyplot/code/profiles/julia/form.py`, built over tree-sitter (`treesitter.py`) and
`core.spec_roles` for all five JavaScript catalogue libraries (`chartjs`, `d3`, `echarts`,
`highcharts` under the `javascript` grammar, and `muix` under the `tsx` grammar).

The convention (`prompts/adaptable-code.md`, `prompts/library/{chartjs,d3,echarts,highcharts,muix}.md`)
expects:

1. Layout (`layout`):
   - clean syntax without tree-sitter `ERROR` or `MISSING` nodes;
   - exactly one block between column-0 `// Data` and `// Plot` strict markers, closing at the
     first `// Plot` after `// Data`, ending in a top-level statement that binds `data` (a
     `const`, `let` or `var` declaration of `data`, an assignment or store into `data`, or a
     method call on `data` such as `data.sort(...)`; a loop is not enough; skipped for the
     `generated` shape);
   - no plot, setup, DOM or JSX call inside the block, and no plot, DOM or JSX call executed at
     the top level above it (function bodies and a library's setup or colour-helper calls above
     the block pass; a function defined by the file shadows a library name of the same name, and
     a qualified call counts as a library's only on that library's global or an alias of it);
   - no theme token (`window.ANYPLOT_TOKENS`, `window.ANYPLOT_THEME`, `window.ANYPLOT_SIZE`, a
     head name derived from them, or a head name holding a colour) read inside the block;
   - inside the block's records: dates as ISO strings (`"YYYY-MM-DD"` or UTC timestamps ending
     in `Z`), never `Date` objects, never epoch milliseconds in a `datetime`-role field, and never
     timestamps with a time and no `Z`, naive or with an offset; absent values as `null`, never `""`, `NaN`,
     `undefined`, `Infinity` or `-Infinity`.
2. Columns (`columns`): for `table` and `network` specs, every required non-computed
   column-valued role has one string constant (an array of strings for variadic roles) above
   `// Data` with `// role: <role>`; no `// role:` comment names an unknown or malformed role
   (`// role: extra` is allowed), and constants defined below `// Data` are reported even when
   the file has no complete block.
3. Interface (`interface`): below `// Plot` (skipped for `generated`), no module-scope name the
   Data block binds other than `data` (and `nodes` for `network`) is read before every execution
   path rebinds it, including functions declared in the block. Block-scoped bindings (`const`,
   `let`, `class` inside a block or loop, and parameters or `var` inside a function or IIFE) do
   not leak to module scope. Object property names, member properties after `.`, and JSX
   attribute names are not variable reads. A function body below `// Plot` is checked against
   the bindings at its definition, not at its call: a known limit, because a module variable
   rebound between the function's definition and its call still counts as a read.
4. Literals below `// Plot`:
   - `column-literal`: a sample column name written below `// Plot` instead of its constant
     (`d.Col`, `d["Col"]`, `d?.["Col"]`, record destructuring `({ Col }) => ...` or
     `const { Col } = d`, library field positions such as ECharts `encode`/`dimensions` and
     Highcharts `keys`, and typed label or title strings), plus column discovery from the data
     (`data.columns`, `Object.keys(row)`, `Object.entries(row)`, `for (const k in row)`);
   - `df-comparison`: `data`, a name derived from `data`, a field read `d[COL]` or a record of
     `data` compared with a non-exempt literal (`===`, `!==`, `==`, `!=`, `switch (d[COL])`
     cases, and `["A", "B"].includes(d[COL])`), including through a single-assigned literal
     alias bound below `// Plot`;
   - advisory (`sample-literal`, `statistic-text`, `data-coordinate`): sample values, literal
     statistics in strings/templates/JSX text, and literal data coordinates from `coupling.py`.
5. Palette (`palette`): when the spec has a required colour-driving role, the code reads the
   tokens' palette (`t.palette`, whole or indexed), a typed `IMPRINT` list, or a token ramp
   (`t.seqMarks`, `t.seqFields`, `t.divMarks`, `t.divFields`) or a ramp-named constant
   (`core.adaptability.is_ramp_name`). A ramp carries colour by value and ordered groups; a list
   that is declared but never read is no use. Any typed Imprint list shorter than eight or out
   of canonical order fails; in any spec, no literal fixed slice (`t.palette.slice(0, 3)`)
   and no multi-element destructuring (`const [a, b, c] = t.palette`). Single literal positions
   (`t.palette[0]`, `t.palette[4]`), open slices (`t.palette.slice(1)`), and dynamic slices
   (`t.palette.slice(0, groups.length)`) pass.

`count-literal` and `constants` are not implemented yet and do not affect `status`.

Usage as CLI::

    python -m agents.anyplot.code.profiles.javascript.form check plots/bar-spine/implementations/javascript/highcharts.js
    python -m agents.anyplot.code.profiles.javascript.form report plots/ [--library muix] [--json] [--sample 10]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from tree_sitter import Node

from core.adaptability import (
    CRITICAL_VALUES,
    DEFECT_ARROW,
    EXTRA_ROLE,
    FIXED_DOMAINS,
    MIN_SAMPLE_CHARS,
    NEUTRAL_VALUES,
    PADDING,
    PROSE_WORDS,
    RAMP_TOKENS,
    ROLE_NAME,
    RULE_CLASSES,
    RULE_ORDER,
    STYLE_KEYWORDS,
    STYLE_WORDS,
    Finding,
    Record,
    is_ramp_name,
    missing_palette_finding,
    sample_findings,
    spec_context,
)
from core.palette import IMPRINT
from core.spec_roles import MAP_SPECS, DataRole, Shape, color_role, is_structure_role, mark_computed, spec_shape

from ...treesitter import (
    COMMENTS,
    JS_FUNCTIONS,
    JS_TYPE_NODES,
    JS_TYPE_WRAPPERS,
    JsBinding,
    JsReference,
    Source,
    Visit,
    column,
    comments,
    first_line,
    js_arguments,
    js_bindings,
    js_callee,
    js_dotted,
    js_is_reference,
    js_named,
    js_number,
    js_object,
    js_pattern_names,
    js_property,
    js_references,
    js_resolve,
    js_string,
    js_unwrap,
    last_line,
    statements,
    syntax_problems,
)
from .coupling import (
    BAND_CONTAINERS,
    BAND_KEYS,
    COLOR_CONTAINERS,
    COLOR_KEYS,
    DATE_CONSTRUCTORS,
    DOMAIN_METHODS,
    LIMIT_KEYS,
    MARK_CONTAINERS,
    MARK_KEYS,
    PIXEL_METHODS,
    REFERENCE_ATTRIBUTES,
    REFERENCE_ELEMENTS,
    SCALE_NAME,
    TICK_METHODS,
    containers,
    pair_key,
)
from .regions import (
    DATA_NAME,
    DECLARATIONS,
    HEX_COLOR,
    IMPRINT_NAMES,
    LIBRARIES,
    TOKEN_GLOBALS,
    TSX_LIBRARIES,
    WINDOW,
    Regions,
    declarator,
    find_regions,
    global_read,
    grammar_for,
    strings_of,
)


JAVASCRIPT_CHECKER_VERSION = 2
"""Stamped into every JavaScript record instead of the Python, R or Julia checker's version, so each evolves apart;
bump it when a JavaScript rule changes what a file gets. Version 2: rule 5 accepts a token ramp read."""

REPO_ROOT = Path(__file__).resolve().parents[5]
PLOTS_DIR = REPO_ROOT / "plots"

_MARKER_TAIL = r"(?:\s*:.*|\s+[-–—].*)?\s*$"
DATA_MARKER = re.compile(r"^// Data" + _MARKER_TAIL)
PLOT_MARKER = re.compile(r"^// Plot" + _MARKER_TAIL)
CONSTANTS_MARKER = re.compile(r"^// Constants" + _MARKER_TAIL)
ROLE_COMMENT = re.compile(r"^//\s*role\s*:\s*(?P<rest>.*?)\s*$")

_SNIPPET_CHARS = 60
_STATISTIC = re.compile(r"(?<![\w.])(?:r|R|R²|R\^2|ρ|τ|p|n|μ|σ)\s*(?:=|≈|~|<|>|≤|≥)\s*[-−+]?\.?\d")
_DATE_TEXT = re.compile(r"^\d{4}-\d{2}(?:-\d{2})?(?:[ Tt]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:[Zz]|[+-]\d{2}:?\d{2})?)?$")
_NON_UTC_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:[+-]\d{2}(?::?\d{2})?)?$")
"""A timestamp with a time and no `Z`: naive, or with a UTC offset. The convention keeps `Z` alone, because the
smoke probe (`probe.mjs`, `isIsoUtcTimestamp`) reads only `...Z` strings as dates and a user's table arrives so."""
_PROPERTY_KEY = re.compile(r"^[a-z_][a-zA-Z0-9_]*$")
_HOOK_NAME = re.compile(r"^use[A-Z]\w*$")
_D3_RANDOM_MEMBER = re.compile(r"^random[A-Z]\w*$")
_D3_INTERPOLATE_MEMBER = re.compile(r"^interpolate[A-Z]\w*$")

LIBRARY_OBJECT_NAMES = frozenset({"Chart", "d3", "echarts", "Highcharts", "React", "ReactDOM", "document", "window"})

CHARTJS_SETUP_MEMBERS = frozenset({"register", "unregister", "defaults"})
ECHARTS_SETUP_MEMBERS = frozenset(
    {"registerTheme", "registerMap", "registerLocale", "use", "color", "graphic", "format"}
)
ECHARTS_PLOT_MEMBERS = frozenset({"init", "connect", "disconnect", "dispose", "getInstanceByDom"})
HIGHCHARTS_SETUP_MEMBERS = frozenset({"setOptions", "color", "theme", "dateFormat", "numberFormat"})
HIGHCHARTS_PLOT_MEMBERS = frozenset({"chart", "stockChart", "mapChart", "ganttChart"})

MUI_STYLE_HELPERS = frozenset(
    {
        "styled",
        "createTheme",
        "alpha",
        "darken",
        "lighten",
        "emphasize",
        "decomposeColor",
        "recomposeColor",
        "rgbToHex",
        "hslToRgb",
    }
)
REACT_MOUNT_CALLS = frozenset({"createRoot", "hydrateRoot", "createElement"})

D3_COLOR_HELPERS = frozenset({"color", "rgb", "hsl", "lab", "hcl", "lch", "cubehelix", "quantize", "piecewise"})
D3_DATA_HELPERS = frozenset(
    {
        # d3-array / statistics / grouping / binning
        "range",
        "ticks",
        "tickIncrement",
        "tickStep",
        "nice",
        "min",
        "minIndex",
        "max",
        "maxIndex",
        "extent",
        "sum",
        "mean",
        "median",
        "medianIndex",
        "cumsum",
        "quantile",
        "quantileIndex",
        "quantileSorted",
        "rank",
        "variance",
        "deviation",
        "fsum",
        "fcumsum",
        "least",
        "leastIndex",
        "greatest",
        "greatestIndex",
        "bisect",
        "bisectLeft",
        "bisectRight",
        "bisectCenter",
        "bisector",
        "quickselect",
        "ascending",
        "descending",
        "group",
        "groups",
        "flatGroup",
        "index",
        "indexes",
        "rollup",
        "rollups",
        "flatRollup",
        "groupSort",
        "count",
        "cross",
        "merge",
        "pairs",
        "permute",
        "shuffle",
        "shuffler",
        "transpose",
        "zip",
        "every",
        "some",
        "filter",
        "map",
        "reduce",
        "reverse",
        "sort",
        "subset",
        "superset",
        "disjoint",
        "difference",
        "intersection",
        "union",
        "InternMap",
        "InternSet",
        "bin",
        "histogram",
        "thresholdFreedmanDiaconis",
        "thresholdScott",
        "thresholdSturges",
        # d3-format / d3-time / d3-time-format / d3-polygon pure computation helpers
        "format",
        "formatPrefix",
        "formatSpecifier",
        "precisionFixed",
        "precisionPrefix",
        "precisionRound",
        "timeParse",
        "utcParse",
        "isoParse",
        "timeFormat",
        "utcFormat",
        "isoFormat",
        "timeSecond",
        "utcSecond",
        "timeSeconds",
        "utcSeconds",
        "timeMinute",
        "utcMinute",
        "timeMinutes",
        "utcMinutes",
        "timeHour",
        "utcHour",
        "timeHours",
        "utcHours",
        "timeDay",
        "utcDay",
        "timeDays",
        "utcDays",
        "timeWeek",
        "utcWeek",
        "timeWeeks",
        "utcWeeks",
        "timeSunday",
        "utcSunday",
        "timeMonday",
        "utcMonday",
        "timeMonth",
        "utcMonth",
        "timeMonths",
        "utcMonths",
        "timeYear",
        "utcYear",
        "timeYears",
        "utcYears",
        "polygonArea",
        "polygonCentroid",
        "polygonHull",
        "polygonContains",
        "polygonLength",
    }
)
"""D3 functions allowed inside `// Data`; `d3.random*` is matched alongside this set."""

PLOT_OBJECT_METHODS = frozenset({"setOption", "append", "attr", "selectAll", "classed"})
"""Chart and D3 selection methods that belong to plot code rather than standard JavaScript collections."""

_EQUALITY_OPS = frozenset({"===", "!==", "==", "!="})
_JSX_NODES = frozenset({"jsx_element", "jsx_self_closing_element", "jsx_fragment"})
_EPOCH_DATE_CALLS = frozenset(
    {"Date.UTC", "Date.now", "Date.parse", "window.Date.UTC", "window.Date.now", "window.Date.parse"}
)
_EPOCH_METHODS = frozenset({"getTime", "valueOf"})
_ARITH_OPS = frozenset({"+", "-", "*", "/", "%"})
_RECORD_ARRAY_PRESERVING = frozenset({"slice", "filter", "sort", "toSorted", "reverse", "toReversed", "concat"})
_RECORD_FIND_METHODS = frozenset({"find", "findLast", "at", "shift", "pop"})
_RECORD_CALLBACK_FIRST = frozenset(
    {"map", "forEach", "filter", "find", "findIndex", "findLast", "findLastIndex", "some", "every", "flatMap"}
)
_RECORD_CALLBACK_PAIR = frozenset({"sort", "toSorted"})
_RECORD_CALLBACK_REDUCE = frozenset({"reduce", "reduceRight"})
_D3_RECORD_ACCESSOR_CALLS = frozenset(
    {
        "min",
        "minIndex",
        "max",
        "maxIndex",
        "extent",
        "sum",
        "fsum",
        "cumsum",
        "fcumsum",
        "count",
        "mean",
        "median",
        "medianIndex",
        "quantileIndex",
        "deviation",
        "variance",
        "least",
        "leastIndex",
        "greatest",
        "greatestIndex",
        "group",
        "groups",
        "flatGroup",
        "index",
        "indexes",
    }
)
_D3_ROLLUP_CALLS = frozenset({"rollup", "rollups", "flatRollup"})
_D3_QUANTILE_CALLS = frozenset({"quantile", "quantileSorted"})
_D3_GENERATOR_FACTORIES = frozenset({"line", "lineRadial", "area", "areaRadial", "pie", "bin", "histogram"})
_D3_GENERATOR_ACCESSOR_METHODS = frozenset(
    {
        "x",
        "x0",
        "x1",
        "y",
        "y0",
        "y1",
        "defined",
        "value",
        "angle",
        "startAngle",
        "endAngle",
        "padAngle",
        "radius",
        "innerRadius",
        "outerRadius",
    }
)

JS_STYLE_KEYS = STYLE_KEYWORDS | frozenset(
    {
        "scaleType",
        "position",
        "layout",
        "verticalAlign",
        "textAlign",
        "textAnchor",
        "dominantBaseline",
        "alignmentBaseline",
        "fontWeight",
        "fontStyle",
        "fontFamily",
        "lineCap",
        "lineJoin",
        "strokeLinecap",
        "strokeLinejoin",
        "strokeDasharray",
        "fillRule",
        "clipRule",
        "pointerEvents",
        "cursor",
        "display",
        "flexDirection",
        "alignItems",
        "justifyContent",
        "boxSizing",
        "whiteSpace",
        "overflow",
        "stack",
        "stacking",
        "stackStrategy",
        "curve",
        "step",
        "symbolSize",
        "trigger",
        "axisPointer",
        "nameLocation",
        "colorScheme",
        "domainLimit",
    }
)
"""Object property and JSX attribute names whose string values configure chart or CSS styling rather than data."""

_LABEL_OR_FIELD_CONTAINERS = frozenset({"encode", "title", "subtitle"})
_LABEL_OR_FIELD_KEYS = frozenset(
    {"text", "subtext", "label", "name", "dimensions", "keys", "dataKey", "xField", "yField"}
)


# What each rule class expects, in JavaScript's words. Core's targets name Python's `#` markers and `df`; the
# defect lines reach the review and the repair prompt, so a JavaScript file must be told about `// Data` and
# `data`. Same keys as `RULE_CLASSES`, pinned by a test.
JS_TARGETS: dict[str, str] = {
    "layout": (
        "one block between column-0 // Data and // Plot markers that ends by binding data, with no plotting, styling "
        "or theme token inside and no plotting call above it"
    ),
    "columns": (
        "one constant per required column role above the Data block, each with a trailing // role: <role> comment "
        "naming a spec role: the column's name, or the array of all its columns' names for a role that stands for "
        "several columns (feature_1, feature_2, ...)"
    ),
    "interface": "read only data below the Data block and derive everything else from it",
    "column-literal": "use the column constant instead of the column name",
    "sample-literal": "derive the value from data instead of typing a sample value",
    "data-coordinate": (
        "derive limits, ticks, reference lines and text positions from data, or name the value in // Constants"
    ),
    "statistic-text": "compute the statistic from data in a template literal",
    "df-comparison": "select by a rule over data (the maximum, the latest record) or compare with a // Constants threshold",
    "count-literal": "count from data (data.length, new Set(...).size) instead of typing the count",
    "palette": (
        "list all eight palette positions in canonical order and look colors up per category "
        "(t.palette[i], one color per group in order), or color by value or ordered groups with a token ramp"
    ),
    "constants": "keep only values that hold for any data in // Constants",
}


def _target_clause(text: str) -> str:
    """A target as core's defect line writes it (`core.adaptability._clause`)."""
    return " ".join(str(text).replace(DEFECT_ARROW, "->").split()).rstrip(". ")


@dataclass
class JsRecord(Record):
    """`core.adaptability.Record` carrying the JavaScript `library` dimension and JavaScript's target texts."""

    library: str = ""

    def defect_lines(self) -> list[str]:
        """Core's defect lines with each target in JavaScript's words; the line format stays core's."""
        lines: list[str] = []
        for cls, line in zip(self.classes(), super().defect_lines(), strict=True):
            core_target = f" {DEFECT_ARROW} {_target_clause(RULE_CLASSES[cls].target)}."
            js_target = f" {DEFECT_ARROW} {_target_clause(JS_TARGETS[cls])}."
            if core_target not in line:
                raise ValueError(f"core's defect line for {cls!r} lost its target: {line!r}")
            lines.append(line.replace(core_target, js_target, 1))
        return lines

    def to_dict(self) -> dict[str, object]:
        return {"library": self.library, **super().to_dict()}


@dataclass(frozen=True)
class Constant:
    name: str
    role: str
    value: Node
    line: int


@dataclass
class _Sample:
    columns: set[str]
    strings: set[str]


@dataclass
class _JsSource:
    source: Source
    library: str
    regions: Regions
    top: list[Node]
    markers: dict[str, list[int]]
    block: tuple[int, int] | None
    bindings: list[JsBinding]
    references: list[JsReference]
    by_name: dict[str, list[JsBinding]]
    ref_by_id: dict[int, JsReference]

    def head(self) -> list[Node]:
        data = self.markers["data"]
        if not data:
            return []
        start = data[0]
        return [stmt for stmt in self.top if first_line(stmt) < start]

    def block_body(self) -> list[Node]:
        if self.block is None:
            return []
        start, end = self.block
        return [stmt for stmt in self.top if start < first_line(stmt) < end]

    def below(self) -> list[Node]:
        if self.block is None:
            return list(self.top)
        end = self.block[1]
        return [stmt for stmt in self.top if first_line(stmt) > end]

    def resolve(self, ident: Node) -> JsBinding | None:
        if ident.id in self.ref_by_id:
            return self.ref_by_id[ident.id].binding
        return js_resolve(self.by_name.get(self.source.text(ident), []), ident)


def library_of(path: Path | str) -> str | None:
    """The JavaScript library a catalogue file belongs to (`chartjs.js` -> `chartjs`, `muix.tsx` -> `muix`), or None."""
    impl = Path(path)
    stem = impl.stem
    if stem in TSX_LIBRARIES:
        return stem if impl.suffix == ".tsx" else None
    if stem in LIBRARIES:
        return stem if impl.suffix == ".js" else None
    return None


def check(path: Path | str, spec_path: Path | str | None = None, *, spec_id: str | None = None) -> Record:
    """Check one JavaScript or TSX catalogue file; the spec defaults to `plots/<spec>/specification.md` next to it."""
    impl_path = Path(path)
    library = library_of(impl_path)
    if library is None:
        raise ValueError(
            f"cannot determine JavaScript library from {impl_path.name!r}; expected one of {', '.join(LIBRARIES)}"
        )
    resolved_spec = Path(spec_path) if spec_path is not None else impl_path.parents[2] / "specification.md"
    resolved_id, roles, shape = spec_context(resolved_spec, spec_id)
    return check_source(impl_path.read_text(encoding="utf-8"), resolved_id, library=library, roles=roles, shape=shape)


def check_source(
    source: str, spec_id: str, *, library: str, roles: Sequence[DataRole] | None = None, shape: Shape | None = None
) -> Record:
    """Check a JavaScript or TSX implementation source string against `spec_id`'s roles and data shape."""
    grammar = grammar_for(library)
    if roles is None:
        spec_file = PLOTS_DIR / spec_id / "specification.md"
        if spec_file.is_file():
            _, resolved_roles, resolved_shape = spec_context(spec_file, spec_id)
            if shape is not None:
                resolved_shape = shape
        else:
            resolved_roles = []
            resolved_shape = shape if shape is not None else spec_shape(spec_id, ())
    else:
        resolved_roles = mark_computed(roles, spec_id)
        resolved_shape = shape if shape is not None else spec_shape(spec_id, resolved_roles)

    if spec_id in MAP_SPECS and shape is None:
        resolved_shape = "excluded"

    color = color_role(resolved_roles)
    record = JsRecord(
        shape=resolved_shape,
        color_role=color.name if color else None,
        block=None,
        constants={},
        version=JAVASCRIPT_CHECKER_VERSION,
        library=library,
    )
    if resolved_shape == "excluded":
        return record

    src = Source(source, grammar)
    problems = syntax_problems(src.tree, limit=1)
    if problems:
        record.findings.append(Finding("layout", problems[0].line, "does not parse", problems[0].message()))
        return record

    jsrc = _build_source(src, library)
    record.block = jsrc.block
    constants = column_constants(src)
    record.constants = {constant.role: constant.name for constant in constants if constant.role != EXTRA_ROLE}

    record.findings.extend(_check_layout(jsrc, constants, resolved_roles, resolved_shape))
    record.findings.extend(_check_columns(jsrc, constants, resolved_roles, resolved_shape))
    sample = _extract_sample(jsrc, constants, resolved_shape) if jsrc.block is not None else None
    if sample is not None and resolved_shape != "generated":
        record.findings.extend(_check_interface(jsrc, resolved_shape))
    record.findings.extend(_check_literals(jsrc, constants, sample, resolved_shape))
    record.findings.extend(_check_palette(jsrc, color))
    return record


def _build_source(src: Source, library: str) -> _JsSource:
    markers: dict[str, list[int]] = {"data": [], "plot": [], "constants": []}
    for node in src.root.children:
        if node.type != "comment" or column(node) != 0:
            continue
        text = src.text(node)
        if not text.startswith("//"):
            continue
        line = first_line(node)
        if DATA_MARKER.match(text):
            markers["data"].append(line)
        elif PLOT_MARKER.match(text):
            markers["plot"].append(line)
        elif CONSTANTS_MARKER.match(text):
            markers["constants"].append(line)
    data = markers["data"]
    plot_after = [line for line in markers["plot"] if data and line > data[0]]
    block = (data[0], plot_after[0]) if data and plot_after else None
    bindings = js_bindings(src, src.root)
    refs = js_references(src, src.root, bindings)
    by_name: dict[str, list[JsBinding]] = {}
    for binding in bindings:
        by_name.setdefault(binding.name, []).append(binding)
    ref_by_id = {ref.visit.node.id: ref for ref in refs}
    return _JsSource(
        source=src,
        library=library,
        regions=find_regions(src, library=library),
        top=statements(src.root),
        markers=markers,
        block=block,
        bindings=bindings,
        references=refs,
        by_name=by_name,
        ref_by_id=ref_by_id,
    )


def _snippet(src: Source, node: Node) -> str:
    text = " ".join(src.text(node).split())
    return text if len(text) <= _SNIPPET_CHARS else text[: _SNIPPET_CHARS - 1] + "…"


def _field_in_parent(node: Node) -> str | None:
    parent = node.parent
    if parent is None:
        return None
    for idx, child in enumerate(parent.children):
        if child.id == node.id:
            return parent.field_name_for_child(idx)
    return None


def _iter_code_visits(root: Node, *, enter_functions: bool = True) -> Iterator[Visit]:
    """Iterative pre-order walk skipping TypeScript type-only subtrees (and optionally function bodies)."""
    stack: list[Visit] = [Visit(root, root.parent, _field_in_parent(root))]
    while stack:
        visit = stack.pop()
        node = visit.node
        if node.type in JS_TYPE_NODES:
            continue
        if not enter_functions and node.id != root.id and node.type in JS_FUNCTIONS:
            continue
        yield visit
        children = node.children
        named_seen = 0
        pushed: list[Visit] = []
        for idx, child in enumerate(children):
            if node.type in JS_TYPE_WRAPPERS and child.is_named and child.type not in COMMENTS:
                named_seen += 1
                if named_seen > 1:
                    continue
            pushed.append(Visit(child, node, node.field_name_for_child(idx)))
        stack.extend(reversed(pushed))


# rule 1: layout ------------------------------------------------------------------------------


@dataclass(frozen=True)
class _ImportBinding:
    package: str
    imported: str


def _import_bindings(jsrc: _JsSource) -> dict[int, _ImportBinding]:
    """Map `JsBinding.node.id` of each top-level import to `(specifier, exported_name)`."""
    src = jsrc.source
    out: dict[int, _ImportBinding] = {}
    for binding in jsrc.bindings:
        if binding.kind != "import":
            continue
        stmt = binding.declaration
        spec_node = stmt.child_by_field_name("source")
        spec = js_string(src, spec_node) if spec_node is not None else None
        if spec is None:
            continue
        imported = binding.name
        parent = binding.node.parent
        if parent is not None and parent.type == "import_specifier":
            orig = parent.child_by_field_name("name")
            if orig is not None:
                imported = js_string(src, orig) or src.text(orig)
        elif parent is not None and parent.type == "namespace_import":
            imported = "*"
        out[binding.node.id] = _ImportBinding(spec, imported)
    return out


def _library_aliases(jsrc: _JsSource, imports: Mapping[int, _ImportBinding]) -> dict[int, str]:
    """Map `JsBinding.node.id` of module-level aliases (`const D = d3`, `import * as React from "react"`) to global name."""
    src = jsrc.source
    aliases: dict[int, str] = {}
    for bid, imp in imports.items():
        if imp.package == "react" and imp.imported in ("*", "React"):
            aliases[bid] = "React"
        elif imp.package in ("react-dom", "react-dom/client") and imp.imported in ("*", "ReactDOM"):
            aliases[bid] = "ReactDOM"

    for binding in jsrc.bindings:
        if binding.scope.id != src.root.id or binding.kind not in ("const", "let", "var"):
            continue
        decl = binding.declaration
        if decl.type != "variable_declarator":
            continue
        name_node = decl.child_by_field_name("name")
        val_node = decl.child_by_field_name("value")
        if name_node is None or val_node is None or name_node.type != "identifier":
            continue
        val = js_unwrap(val_node)
        if val.type == "identifier":
            tname = src.text(val)
            resolved = jsrc.resolve(val)
            if resolved is None and tname in LIBRARY_OBJECT_NAMES:
                aliases[binding.node.id] = tname
            elif resolved is not None and resolved.node.id in aliases:
                aliases[binding.node.id] = aliases[resolved.node.id]
        elif val.type in ("member_expression", "subscript_expression"):
            gname = global_read(src, val)
            if gname in LIBRARY_OBJECT_NAMES:
                aliases[binding.node.id] = gname
    return aliases


def _resolve_root_global(jsrc: _JsSource, expr: Node, aliases: Mapping[int, str]) -> tuple[str | None, list[str]]:
    """Resolve `Chart.register`, `window.Chart.register`, or `C.register` to `(global_name, [member, ...])`."""
    src = jsrc.source
    parts: list[str] = []
    cur = js_unwrap(expr)
    for _ in range(100):
        if cur.type in ("member_expression", "subscript_expression"):
            prop = js_property(src, cur)
            inner = js_object(cur)
            if prop is None or inner is None:
                return None, []
            parts.append(prop)
            cur = js_unwrap(inner)
        else:
            break
    if cur.type != "identifier":
        return None, []
    root_name = src.text(cur)
    binding = jsrc.resolve(cur)
    if binding is None:
        if root_name not in LIBRARY_OBJECT_NAMES:
            return None, []
        global_name = root_name
    elif binding.node.id in aliases:
        global_name = aliases[binding.node.id]
    else:
        return None, []

    members = list(reversed(parts))
    if global_name == WINDOW and members and members[0] in LIBRARY_OBJECT_NAMES:
        return members[0], members[1:]
    return global_name, members


def _classify_call(
    jsrc: _JsSource,
    node: Node,
    *,
    inside_block: bool,
    imports: Mapping[int, _ImportBinding],
    aliases: Mapping[int, str],
) -> str | None:
    """Return a display callee name when `node` is a banned plot/setup/DOM call in its zone, else None."""
    src = jsrc.source
    if node.type not in ("call_expression", "new_expression"):
        return None
    target = node.child_by_field_name("function" if node.type == "call_expression" else "constructor")
    if target is None:
        return None
    target_u = js_unwrap(target)
    shown_prefix = "new " if node.type == "new_expression" else ""

    # Unqualified identifier call: hooks, createRoot, MUI style helpers, or `new Chart(...)`.
    if target_u.type == "identifier":
        name = src.text(target_u)
        binding = jsrc.resolve(target_u)
        if binding is None:
            if name == "Chart":
                return f"{shown_prefix}Chart"
            if name in REACT_MOUNT_CALLS or _HOOK_NAME.match(name):
                return f"{shown_prefix}{name}"
            return None
        if binding.node.id in aliases and aliases[binding.node.id] == "Chart":
            return f"{shown_prefix}{name}"
        imp = imports.get(binding.node.id)
        if imp is not None:
            if imp.imported in MUI_STYLE_HELPERS:
                return f"{shown_prefix}{name}" if inside_block else None
            if (
                imp.package in ("react", "react-dom", "react-dom/client")
                or imp.package.startswith(("@mui/",))
                or _HOOK_NAME.match(imp.imported)
                or imp.imported in REACT_MOUNT_CALLS
            ):
                return f"{shown_prefix}{name}"
        return None

    # Qualified call: `d3.select(...)`, `Highcharts.setOptions(...)`, `document.createElement(...)`, `chart.setOption(...)`.
    global_name, members = _resolve_root_global(jsrc, target_u, aliases)
    if global_name is not None:
        label = shown_prefix + ".".join([global_name, *members])
        first = members[0] if members else ""
        if global_name == "document":
            return label
        if global_name == WINDOW:
            if first in TOKEN_GLOBALS:
                return None
            return label
        if global_name == "Chart":
            if not members:
                return label
            if first in CHARTJS_SETUP_MEMBERS:
                return label if inside_block else None
            return label
        if global_name == "echarts":
            if first in ECHARTS_SETUP_MEMBERS:
                return label if inside_block else None
            if first in ECHARTS_PLOT_MEMBERS or not members:
                return label
            return label if inside_block else None
        if global_name == "Highcharts":
            if first in HIGHCHARTS_SETUP_MEMBERS:
                return label if inside_block else None
            if first in HIGHCHARTS_PLOT_MEMBERS or not members:
                return label
            return label if inside_block else None
        if global_name == "d3":
            if not members:
                return label
            if first in D3_DATA_HELPERS or _D3_RANDOM_MEMBER.match(first):
                return None
            if first in D3_COLOR_HELPERS or _D3_INTERPOLATE_MEMBER.match(first):
                return label if inside_block else None
            return label
        if global_name in ("React", "ReactDOM"):
            return label

    if node.type == "call_expression" and target_u.type in ("member_expression", "subscript_expression"):
        prop = js_property(src, target_u)
        if prop in PLOT_OBJECT_METHODS:
            return f".{prop}"
    return None


def _holds_color_value(
    jsrc: _JsSource, expr: Node, imports: Mapping[int, _ImportBinding], aliases: Mapping[int, str]
) -> bool:
    src = jsrc.source
    for visit in _iter_code_visits(expr, enter_functions=False):
        node = js_unwrap(visit.node)
        if node.type in ("string", "template_string"):
            text = js_string(src, node)
            if text is not None and HEX_COLOR.fullmatch(text) is not None:
                return True
        elif node.type in ("call_expression", "new_expression"):
            target = node.child_by_field_name("function" if node.type == "call_expression" else "constructor")
            if target is None:
                continue
            tu = js_unwrap(target)
            if tu.type == "identifier":
                b = jsrc.resolve(tu)
                imp = imports.get(b.node.id) if b is not None else None
                if imp is not None and imp.imported in (
                    "alpha",
                    "darken",
                    "lighten",
                    "emphasize",
                    "rgbToHex",
                    "hslToRgb",
                ):
                    return True
            else:
                gname, members = _resolve_root_global(jsrc, tu, aliases)
                first = members[0] if members else ""
                if (
                    (gname == "Highcharts" and first == "color")
                    or (gname == "echarts" and first == "color")
                    or (gname == "d3" and (first in D3_COLOR_HELPERS or _D3_INTERPOLATE_MEMBER.match(first)))
                ):
                    return True
    return False


def _head_declarators(stmt: Node) -> list[Node]:
    inner = stmt
    if inner.type == "export_statement":
        decl = inner.child_by_field_name("declaration")
        if decl is None:
            return []
        inner = decl
    if inner.type not in DECLARATIONS:
        return []
    return [child for child in js_named(inner) if child.type == "variable_declarator"]


def _theme_tokens(jsrc: _JsSource, imports: Mapping[int, _ImportBinding], aliases: Mapping[int, str]) -> set[str]:
    """Head names bound to `window.ANYPLOT_*`, derived from them, or holding a colour."""
    src = jsrc.source
    data = jsrc.markers["data"]
    start = data[0] if data else 0
    regions = jsrc.regions
    imprint = regions.imprint
    tokens: set[str] = set()
    for token in regions.theme_tokens:
        if token.span.first_line < start:
            tokens.update(part.strip() for part in token.name.split(",") if part.strip())
    for pal in regions.palettes:
        if pal.span.first_line < start:
            tokens.add(pal.name)
    if imprint is not None and imprint.span.first_line < start:
        tokens.add(imprint.name)

    head_stmts = jsrc.head()
    changed = True
    while changed:
        changed = False
        for stmt in head_stmts:
            for decl in _head_declarators(stmt):
                name_node = decl.child_by_field_name("name")
                val_node = decl.child_by_field_name("value")
                if name_node is None or val_node is None:
                    continue
                bound_names = {src.text(n) for n in js_pattern_names(src, name_node)}
                if not bound_names or bound_names <= tokens:
                    continue
                reads_token = False
                for visit in _iter_code_visits(val_node, enter_functions=False):
                    vnode = visit.node
                    if (
                        vnode.type in ("member_expression", "subscript_expression")
                        and global_read(src, vnode) in TOKEN_GLOBALS
                    ):
                        reads_token = True
                        break
                    if vnode.type in ("identifier", "shorthand_property_identifier") and js_is_reference(visit):
                        ref_b = jsrc.resolve(vnode)
                        if src.text(vnode) in tokens and (ref_b is None or ref_b.scope.id == src.root.id):
                            reads_token = True
                            break
                if reads_token or _holds_color_value(jsrc, val_node, imports, aliases):
                    tokens |= bound_names
                    changed = True
    return tokens


def _root_target_identifier(node: Node) -> Node | None:
    cur = js_unwrap(node)
    for _ in range(100):
        if cur.type == "identifier":
            return cur
        if cur.type in ("member_expression", "subscript_expression"):
            inner = js_object(cur)
            if inner is None:
                return None
            cur = js_unwrap(inner)
        else:
            return None
    return None


def _binds_data(src: Source, stmt: Node) -> bool:
    """Whether `stmt` declares `data`, assigns/stores into `data`, or calls a method on `data`."""
    inner = stmt
    if inner.type == "export_statement":
        decl = inner.child_by_field_name("declaration")
        if decl is None:
            return False
        inner = decl
    if inner.type in DECLARATIONS:
        for decl in js_named(inner):
            if decl.type != "variable_declarator":
                continue
            name_node = decl.child_by_field_name("name")
            val_node = decl.child_by_field_name("value")
            if name_node is not None and val_node is not None:
                if any(src.text(n) == DATA_NAME for n in js_pattern_names(src, name_node)):
                    return True
        return False
    if inner.type != "expression_statement":
        return False
    named = js_named(inner)
    if not named:
        return False
    expr = js_unwrap(named[0])
    if expr.type in ("assignment_expression", "augmented_assignment_expression"):
        left = expr.child_by_field_name("left")
        if left is None:
            return False
        if any(src.text(n) == DATA_NAME for n in js_pattern_names(src, left)):
            return True
        root_ident = _root_target_identifier(left)
        return root_ident is not None and src.text(root_ident) == DATA_NAME
    if expr.type == "call_expression":
        fn = expr.child_by_field_name("function")
        if fn is None:
            return False
        fn_u = js_unwrap(fn)
        if fn_u.type in ("member_expression", "subscript_expression"):
            obj = js_object(fn_u)
            if obj is not None:
                obj_u = js_unwrap(obj)
                return obj_u.type == "identifier" and src.text(obj_u) == DATA_NAME
    return False


@dataclass
class _BlockFlow:
    single_values: dict[int, Node]
    date_bindings: set[int]
    date_arrays: set[int]
    date_fields: dict[int, set[str]]
    date_field_vars: dict[int, set[str]]
    epoch_bindings: set[int]
    record_objects: set[int]


def _returned_expressions(fn_node: Node) -> list[Node]:
    """Top-level returned expressions of an arrow or function body (not crossing nested functions)."""
    body = fn_node.child_by_field_name("body")
    if body is None:
        return []
    body_u = js_unwrap(body)
    if body_u.type != "statement_block":
        return [body_u]
    out: list[Node] = []
    stack = [body_u]
    while stack:
        cur = stack.pop()
        if cur.id != body_u.id and cur.type in JS_FUNCTIONS:
            continue
        if cur.type == "return_statement":
            vals = js_named(cur)
            if vals:
                out.append(js_unwrap(vals[0]))
            continue
        stack.extend(reversed(cur.children))
    return out


def _collect_record_objects_in_expr(
    jsrc: _JsSource, expr: Node, carrier_bindings: set[int], record_objects: set[int], seen_exprs: set[int]
) -> None:
    src = jsrc.source
    stack = [expr]
    while stack:
        cur = stack.pop()
        if cur.id in seen_exprs:
            continue
        seen_exprs.add(cur.id)
        node = js_unwrap(cur)
        if node.type == "object":
            record_objects.add(node.id)
            continue
        if node.type == "array":
            for item in reversed(js_named(node)):
                item_u = js_unwrap(item)
                if item_u.type == "spread_element":
                    inner = js_named(item_u)
                    if inner:
                        stack.append(inner[0])
                else:
                    stack.append(item_u)
            continue
        if node.type == "identifier":
            b = jsrc.resolve(node)
            if b is not None:
                carrier_bindings.add(b.node.id)
            continue
        if node.type == "ternary_expression":
            for field_name in ("alternative", "consequence"):
                branch = node.child_by_field_name(field_name)
                if branch is not None:
                    stack.append(branch)
            continue
        if node.type == "call_expression":
            fn = node.child_by_field_name("function")
            args = js_arguments(node)
            if fn is None:
                continue
            fn_u = js_unwrap(fn)
            # IIFE: `(() => { ... return expr; })()`
            if fn_u.type in JS_FUNCTIONS:
                stack.extend(reversed(_returned_expressions(fn_u)))
                continue
            callee = js_callee(src, node) or ""
            if callee == "Array.from" and len(args) >= 2:
                cb = js_unwrap(args[1])
                if cb.type in JS_FUNCTIONS:
                    stack.extend(reversed(_returned_expressions(cb)))
                continue
            if fn_u.type in ("member_expression", "subscript_expression"):
                prop = js_property(src, fn_u)
                obj = js_object(fn_u)
                if prop in ("map", "flatMap") and args:
                    cb = js_unwrap(args[0])
                    if cb.type in JS_FUNCTIONS:
                        stack.extend(reversed(_returned_expressions(cb)))
                elif prop in _RECORD_ARRAY_PRESERVING and obj is not None:
                    if prop == "concat":
                        stack.extend(reversed(args))
                    stack.append(obj)


def _is_direct_new_date(src: Source, expr: Node) -> bool:
    node = js_unwrap(expr)
    return node.type == "new_expression" and (js_callee(src, node) in ("Date", "window.Date"))


def _expr_is_date_object(jsrc: _JsSource, expr: Node, flow: _BlockFlow) -> bool:
    src = jsrc.source
    stack = [expr]
    while stack:
        node = js_unwrap(stack.pop())
        if _is_direct_new_date(src, node):
            return True
        if node.type in ("identifier", "shorthand_property_identifier"):
            b = jsrc.resolve(node)
            if b is not None and b.node.id in flow.date_bindings:
                return True
            continue
        if node.type == "subscript_expression":
            obj = js_object(node)
            if obj is not None:
                obj_u = js_unwrap(obj)
                if obj_u.type == "identifier":
                    b = jsrc.resolve(obj_u)
                    if b is not None and b.node.id in flow.date_arrays:
                        return True
        if node.type in ("member_expression", "subscript_expression"):
            prop = js_property(src, node)
            obj = js_object(node)
            if prop is not None and obj is not None:
                obj_u = js_unwrap(obj)
                if obj_u.type == "identifier":
                    b = jsrc.resolve(obj_u)
                    if b is not None and prop in flow.date_field_vars.get(b.node.id, ()):
                        return True
                elif obj_u.type == "subscript_expression":
                    arr = js_object(obj_u)
                    if arr is not None and js_unwrap(arr).type == "identifier":
                        ab = jsrc.resolve(js_unwrap(arr))
                        if ab is not None and prop in flow.date_fields.get(ab.node.id, ()):
                            return True
            continue
        if node.type == "ternary_expression":
            alt = node.child_by_field_name("alternative")
            cons = node.child_by_field_name("consequence")
            if alt is not None:
                stack.append(alt)
            if cons is not None:
                stack.append(cons)
            continue
        if node.type == "binary_expression":
            op = node.child_by_field_name("operator")
            if op is not None and src.text(op) in ("??", "||"):
                right = node.child_by_field_name("right")
                left = node.child_by_field_name("left")
                if right is not None:
                    stack.append(right)
                if left is not None:
                    stack.append(left)
    return False


def _expr_is_epoch_ms(jsrc: _JsSource, expr: Node, flow: _BlockFlow) -> bool:
    src = jsrc.source
    stack = [expr]
    while stack:
        node = js_unwrap(stack.pop())
        if node.type in ("identifier", "shorthand_property_identifier"):
            b = jsrc.resolve(node)
            if b is not None and b.node.id in flow.epoch_bindings:
                return True
            continue
        if node.type == "call_expression":
            callee = js_callee(src, node) or ""
            if callee in _EPOCH_DATE_CALLS:
                return True
            args = js_arguments(node)
            if callee in ("Number", "window.Number") and len(args) == 1 and _expr_is_date_object(jsrc, args[0], flow):
                return True
            if callee in ("Math.round", "Math.floor", "Math.ceil", "Math.trunc") and len(args) == 1:
                stack.append(args[0])
                continue
            fn = node.child_by_field_name("function")
            if fn is not None:
                fn_u = js_unwrap(fn)
                if (
                    fn_u.type in ("member_expression", "subscript_expression")
                    and js_property(src, fn_u) in _EPOCH_METHODS
                ):
                    return True
            continue
        if node.type == "unary_expression":
            op = node.child_by_field_name("operator")
            arg = node.child_by_field_name("argument")
            if op is not None and arg is not None and src.text(op) in ("+", "-"):
                if src.text(op) == "+" and _expr_is_date_object(jsrc, arg, flow):
                    return True
                stack.append(arg)
            continue
        if node.type == "binary_expression":
            op = node.child_by_field_name("operator")
            left = node.child_by_field_name("left")
            right = node.child_by_field_name("right")
            op_text = src.text(op) if op is not None else ""
            if left is None or right is None:
                continue
            if op_text == "+" and (
                js_unwrap(left).type in ("string", "template_string")
                or js_unwrap(right).type in ("string", "template_string")
            ):
                continue
            if op_text in _ARITH_OPS or op_text in ("??", "||"):
                stack.append(left)
                stack.append(right)
            continue
        if node.type == "ternary_expression":
            for field_name in ("consequence", "alternative"):
                branch = node.child_by_field_name(field_name)
                if branch is not None:
                    stack.append(branch)
    return False


def _build_block_flow(jsrc: _JsSource, body: Sequence[Node], constant_names: frozenset[str]) -> _BlockFlow:
    src = jsrc.source
    block_start = jsrc.block[0] if jsrc.block else 0
    block_end = jsrc.block[1] if jsrc.block else 0

    reassigned_ids: set[int] = set()
    for stmt in body:
        for visit in _iter_code_visits(stmt, enter_functions=True):
            node = visit.node
            if node.type in ("assignment_expression", "augmented_assignment_expression"):
                left = node.child_by_field_name("left")
                if left is not None:
                    for pat_ident in js_pattern_names(src, left):
                        b = jsrc.resolve(pat_ident)
                        if b is not None:
                            reassigned_ids.add(b.node.id)
            elif node.type == "update_expression":
                arg = node.child_by_field_name("argument")
                if arg is not None and js_unwrap(arg).type == "identifier":
                    b = jsrc.resolve(js_unwrap(arg))
                    if b is not None:
                        reassigned_ids.add(b.node.id)

    single_values: dict[int, Node] = {}
    for binding in jsrc.bindings:
        ln = first_line(binding.node)
        if not (block_start < ln < block_end):
            continue
        if binding.node.id in reassigned_ids:
            continue
        if binding.declaration.type == "variable_declarator":
            name_node = binding.declaration.child_by_field_name("name")
            val_node = binding.declaration.child_by_field_name("value")
            if name_node is not None and val_node is not None and name_node.type == "identifier":
                single_values[binding.node.id] = js_unwrap(val_node)

    # Identify record object literals inside the block: those using a column constant key `[COL]: ...`
    # or flowing into `data`.
    record_objects: set[int] = set()
    carrier_bindings: set[int] = {
        b.node.id
        for b in jsrc.bindings
        if b.name == DATA_NAME and b.scope.id == src.root.id and block_start < first_line(b.node) < block_end
    }
    seen_exprs: set[int] = set()
    changed = True
    while changed:
        changed = False
        before_c = len(carrier_bindings)
        before_r = len(record_objects)
        for stmt in body:
            for visit in _iter_code_visits(stmt, enter_functions=True):
                node = visit.node
                if node.type == "object":
                    for child in js_named(node):
                        if child.type == "pair":
                            key = child.child_by_field_name("key")
                            if key is not None and key.type == "computed_property_name":
                                kn = js_named(key)
                                if (
                                    kn
                                    and js_unwrap(kn[0]).type == "identifier"
                                    and src.text(js_unwrap(kn[0])) in constant_names
                                ):
                                    record_objects.add(node.id)
                elif node.type == "variable_declarator":
                    name_node = node.child_by_field_name("name")
                    val_node = node.child_by_field_name("value")
                    if name_node is not None and val_node is not None and name_node.type == "identifier":
                        if name_node.id in carrier_bindings or src.text(name_node) == DATA_NAME:
                            _collect_record_objects_in_expr(
                                jsrc, val_node, carrier_bindings, record_objects, seen_exprs
                            )
                elif node.type == "assignment_expression":
                    left = node.child_by_field_name("left")
                    right = node.child_by_field_name("right")
                    if left is not None and right is not None and js_unwrap(left).type == "identifier":
                        lb = jsrc.resolve(js_unwrap(left))
                        if (lb is not None and lb.node.id in carrier_bindings) or src.text(
                            js_unwrap(left)
                        ) == DATA_NAME:
                            _collect_record_objects_in_expr(jsrc, right, carrier_bindings, record_objects, seen_exprs)
                elif node.type == "call_expression":
                    fn = node.child_by_field_name("function")
                    if fn is not None and js_unwrap(fn).type in ("member_expression", "subscript_expression"):
                        prop = js_property(src, js_unwrap(fn))
                        obj = js_object(js_unwrap(fn))
                        if prop in ("push", "unshift") and obj is not None and js_unwrap(obj).type == "identifier":
                            ob = jsrc.resolve(js_unwrap(obj))
                            if (ob is not None and ob.node.id in carrier_bindings) or src.text(
                                js_unwrap(obj)
                            ) == DATA_NAME:
                                for arg in js_arguments(node):
                                    _collect_record_objects_in_expr(
                                        jsrc, arg, carrier_bindings, record_objects, seen_exprs
                                    )
        if len(carrier_bindings) > before_c or len(record_objects) > before_r:
            changed = True

    flow = _BlockFlow(
        single_values=single_values,
        date_bindings=set(),
        date_arrays=set(),
        date_fields={},
        date_field_vars={},
        epoch_bindings=set(),
        record_objects=record_objects,
    )

    # Fixed-point propagation for Date locals, Date arrays, helper object Date fields, and epoch-ms locals.
    changed = True
    while changed:
        changed = False
        for bid, val in single_values.items():
            if bid not in flow.date_bindings and _expr_is_date_object(jsrc, val, flow):
                flow.date_bindings.add(bid)
                changed = True
            if bid not in flow.epoch_bindings and _expr_is_epoch_ms(jsrc, val, flow):
                flow.epoch_bindings.add(bid)
                changed = True
            if val.type == "array":
                items = [js_unwrap(it) for it in js_named(val) if it.type != "spread_element"]
                if items and all(_expr_is_date_object(jsrc, it, flow) for it in items) and bid not in flow.date_arrays:
                    flow.date_arrays.add(bid)
                    changed = True
            elif val.type == "call_expression":
                callee = js_callee(src, val) or ""
                args = js_arguments(val)
                cb: Node | None = None
                if callee == "Array.from" and len(args) >= 2 and js_unwrap(args[1]).type in JS_FUNCTIONS:
                    cb = js_unwrap(args[1])
                else:
                    fn = val.child_by_field_name("function")
                    if fn is not None and js_unwrap(fn).type in ("member_expression", "subscript_expression"):
                        if (
                            js_property(src, js_unwrap(fn)) in ("map", "flatMap")
                            and args
                            and js_unwrap(args[0]).type in JS_FUNCTIONS
                        ):
                            cb = js_unwrap(args[0])
                if cb is not None:
                    rets = _returned_expressions(cb)
                    if rets and all(_expr_is_date_object(jsrc, r, flow) for r in rets) and bid not in flow.date_arrays:
                        flow.date_arrays.add(bid)
                        changed = True
                    for ret in rets:
                        if ret.type == "object":
                            for part in js_named(ret):
                                if part.type == "shorthand_property_identifier":
                                    rb = jsrc.resolve(part)
                                    if rb is not None and rb.node.id in flow.date_bindings:
                                        fields = flow.date_fields.setdefault(bid, set())
                                        if src.text(part) not in fields:
                                            fields.add(src.text(part))
                                            changed = True
                                elif part.type == "pair":
                                    pk = pair_key(src, part)
                                    pv = part.child_by_field_name("value")
                                    if pk is not None and pv is not None and _expr_is_date_object(jsrc, pv, flow):
                                        fields = flow.date_fields.setdefault(bid, set())
                                        if pk not in fields:
                                            fields.add(pk)
                                            changed = True

        for stmt in body:
            for visit in _iter_code_visits(stmt, enter_functions=True):
                node = visit.node
                if node.type == "call_expression":
                    fn = node.child_by_field_name("function")
                    args = js_arguments(node)
                    if fn is None or not args:
                        continue
                    fn_u = js_unwrap(fn)
                    if fn_u.type not in ("member_expression", "subscript_expression"):
                        continue
                    prop = js_property(src, fn_u)
                    obj = js_object(fn_u)
                    if obj is None or js_unwrap(obj).type != "identifier":
                        continue
                    ob = jsrc.resolve(js_unwrap(obj))
                    if ob is None:
                        continue
                    if prop in ("push", "unshift"):
                        if (
                            all(_expr_is_date_object(jsrc, a, flow) for a in args)
                            and ob.node.id not in flow.date_arrays
                        ):
                            flow.date_arrays.add(ob.node.id)
                            changed = True
                    elif prop in ("map", "forEach", "filter", "flatMap"):
                        cb_node = js_unwrap(args[0])
                        if cb_node.type in JS_FUNCTIONS:
                            first_param = _first_parameter_ident(src, cb_node)
                            if first_param is not None:
                                if ob.node.id in flow.date_arrays and first_param.id not in flow.date_bindings:
                                    flow.date_bindings.add(first_param.id)
                                    changed = True
                                if ob.node.id in flow.date_fields:
                                    target_fields = flow.date_field_vars.setdefault(first_param.id, set())
                                    new_fields = flow.date_fields[ob.node.id] - target_fields
                                    if new_fields:
                                        target_fields |= new_fields
                                        changed = True
                elif node.type == "for_in_statement":
                    left = node.child_by_field_name("left")
                    right = node.child_by_field_name("right")
                    if left is not None and right is not None and js_unwrap(right).type == "identifier":
                        rb = jsrc.resolve(js_unwrap(right))
                        if rb is not None and rb.node.id in flow.date_arrays:
                            for pat_id in js_pattern_names(src, left):
                                if pat_id.id not in flow.date_bindings:
                                    flow.date_bindings.add(pat_id.id)
                                    changed = True
    return flow


def _first_parameter_ident(src: Source, fn_node: Node) -> Node | None:
    params = fn_node.child_by_field_name("parameters")
    if params is not None:
        named = js_named(params)
        if not named:
            return None
        first = named[0]
        names = js_pattern_names(src, first)
        return (
            names[0]
            if len(names) == 1 and first.type in ("identifier", "required_parameter", "optional_parameter")
            else None
        )
    single = fn_node.child_by_field_name("parameter")
    if single is not None and single.type == "identifier":
        return single
    return None


def _leaf_value_branches(jsrc: _JsSource, expr: Node, flow: _BlockFlow, seen: set[int] | None = None) -> list[Node]:
    """Leaf value nodes reachable through ternaries, `??`/`||`, and single-assigned block locals."""
    src = jsrc.source
    visited = seen if seen is not None else set()
    out: list[Node] = []
    stack = [expr]
    while stack:
        node = js_unwrap(stack.pop())
        if node.id in visited:
            continue
        visited.add(node.id)
        if node.type in ("identifier", "shorthand_property_identifier"):
            b = jsrc.resolve(node)
            if b is not None and b.node.id in flow.single_values:
                stack.append(flow.single_values[b.node.id])
                continue
        if node.type == "ternary_expression":
            for field_name in ("consequence", "alternative"):
                branch = node.child_by_field_name(field_name)
                if branch is not None:
                    stack.append(branch)
            continue
        if node.type == "binary_expression":
            op = node.child_by_field_name("operator")
            if op is not None and src.text(op) in ("??", "||"):
                left = node.child_by_field_name("left")
                right = node.child_by_field_name("right")
                if left is not None:
                    stack.append(left)
                if right is not None:
                    stack.append(right)
                continue
        out.append(node)
    return out


def _bad_absent_token(jsrc: _JsSource, leaf: Node) -> str | None:
    src = jsrc.source
    node = js_unwrap(leaf)
    if node.type in ("string", "template_string") and js_string(src, node) == "":
        return '""'
    if node.type == "undefined":
        return "undefined"
    if node.type in ("identifier", "shorthand_property_identifier") and jsrc.resolve(node) is None:
        name = src.text(node)
        if name in ("NaN", "undefined", "Infinity"):
            return name
    if node.type == "unary_expression":
        op = node.child_by_field_name("operator")
        arg = node.child_by_field_name("argument")
        if op is not None and arg is not None:
            op_text = src.text(op)
            arg_u = js_unwrap(arg)
            if op_text == "void":
                return "undefined"
            if (
                op_text in ("-", "+")
                and arg_u.type == "identifier"
                and jsrc.resolve(arg_u) is None
                and src.text(arg_u) == "Infinity"
            ):
                return f"{op_text}Infinity"
    if node.type in ("member_expression", "subscript_expression"):
        dotted = js_dotted(src, node)
        if dotted == "Number.NaN":
            return "Number.NaN"
        if dotted == "Number.POSITIVE_INFINITY":
            return "Number.POSITIVE_INFINITY"
        if dotted == "Number.NEGATIVE_INFINITY":
            return "Number.NEGATIVE_INFINITY"
    return None


def _check_record_values(
    jsrc: _JsSource, body: Sequence[Node], constants: Sequence[Constant], roles: Sequence[DataRole]
) -> list[Finding]:
    src = jsrc.source
    roles_by_name = {role.name: role for role in roles}
    datetime_const_names: set[str] = set()
    datetime_col_strings: set[str] = set()
    constant_names: set[str] = set()
    for constant in constants:
        constant_names.add(constant.name)
        role = roles_by_name.get(constant.role)
        if role is not None and "datetime" in role.kinds:
            datetime_const_names.add(constant.name)
            vals = strings_of(src, constant.value)
            if vals:
                datetime_col_strings.update(vals)

    flow = _build_block_flow(jsrc, body, frozenset(constant_names))
    found: list[Finding] = []
    seen_kinds: set[str] = set()

    for stmt in body:
        for visit in _iter_code_visits(stmt, enter_functions=True):
            obj = visit.node
            if obj.type != "object" or obj.id not in flow.record_objects:
                continue
            for part in js_named(obj):
                is_datetime_field = False
                val_node: Node | None = None
                if part.type == "pair":
                    key = part.child_by_field_name("key")
                    val_node = part.child_by_field_name("value")
                    if key is not None:
                        if key.type == "computed_property_name":
                            kn = js_named(key)
                            if kn and js_unwrap(kn[0]).type == "identifier":
                                cname = src.text(js_unwrap(kn[0]))
                                is_datetime_field = cname in datetime_const_names
                        elif key.type == "property_identifier":
                            is_datetime_field = src.text(key) in datetime_col_strings
                        elif key.type in ("string", "template_string"):
                            ks = js_string(src, key)
                            is_datetime_field = ks in datetime_col_strings if ks is not None else False
                elif part.type == "shorthand_property_identifier":
                    val_node = part
                    is_datetime_field = src.text(part) in datetime_col_strings
                if val_node is None:
                    continue

                line = first_line(part)
                if "date-object" not in seen_kinds and _expr_is_date_object(jsrc, val_node, flow):
                    seen_kinds.add("date-object")
                    found.append(
                        Finding(
                            "layout",
                            line,
                            f"stores a `Date` object in a record (`{_snippet(src, part)}`)",
                            "dates in records must be ISO strings (`YYYY-MM-DD` or UTC `...Z`), never `Date` objects",
                        )
                    )
                elif is_datetime_field and "epoch-ms" not in seen_kinds and _expr_is_epoch_ms(jsrc, val_node, flow):
                    seen_kinds.add("epoch-ms")
                    found.append(
                        Finding(
                            "layout",
                            line,
                            f"stores epoch milliseconds in a datetime field (`{_snippet(src, part)}`)",
                            "dates in records must be ISO strings, never epoch milliseconds",
                        )
                    )

                for leaf in _leaf_value_branches(jsrc, val_node, flow):
                    if leaf.type in ("string", "template_string"):
                        text = js_string(src, leaf)
                        if text is not None and _NON_UTC_TIMESTAMP.match(text) and "naive-ts" not in seen_kinds:
                            seen_kinds.add("naive-ts")
                            found.append(
                                Finding(
                                    "layout",
                                    first_line(leaf),
                                    f"stores the timestamp {text!r} without a closing `Z`",
                                    "dates in records are `YYYY-MM-DD` or UTC `...Z`; JavaScript parses a naive "
                                    "timestamp as local time, and the smoke probe reads no offset as a date",
                                )
                            )
                    bad = _bad_absent_token(jsrc, leaf)
                    if bad is not None and f"absent:{bad}" not in seen_kinds:
                        seen_kinds.add(f"absent:{bad}")
                        found.append(
                            Finding(
                                "layout",
                                line,
                                f"stores `{bad}` as a record value (`{_snippet(src, part)}`)",
                                "absent values in records must be `null`",
                            )
                        )
    return found


def _check_layout(
    jsrc: _JsSource, constants: Sequence[Constant], roles: Sequence[DataRole], shape: Shape
) -> list[Finding]:
    src = jsrc.source
    found: list[Finding] = []
    data = jsrc.markers["data"]

    if not data:
        found.append(
            Finding(
                "layout",
                None,
                "the file has no column-0 // Data marker",
                "the data generation is not marked as one block",
            )
        )
    elif jsrc.block is None:
        found.append(
            Finding(
                "layout",
                data[0],
                "opens the Data block with no column-0 // Plot marker after it",
                "the plot code is not separated from the data generation",
            )
        )
    if len(data) > 1:
        found.append(
            Finding(
                "layout",
                data[1],
                f"opens a second // Data block ({len(data)} markers)",
                "the data generation is split over several blocks",
            )
        )

    imports = _import_bindings(jsrc)
    aliases = _library_aliases(jsrc, imports)

    for stmt in jsrc.head():
        for visit in _iter_code_visits(stmt, enter_functions=False):
            node = visit.node
            if node.type in _JSX_NODES:
                found.append(
                    Finding(
                        "layout",
                        first_line(node),
                        f"renders JSX `{_snippet(src, node)}` above the Data block",
                        "plot code above the data generation",
                    )
                )
                break
            banned = _classify_call(jsrc, node, inside_block=False, imports=imports, aliases=aliases)
            if banned is not None:
                found.append(
                    Finding(
                        "layout",
                        first_line(node),
                        f"calls `{banned}` above the Data block",
                        "plot code above the data generation",
                    )
                )
                break

    if jsrc.block is None:
        return found

    body = jsrc.block_body()
    runtime_body = [stmt for stmt in body if stmt.type not in JS_TYPE_NODES]
    if not runtime_body:
        found.append(Finding("layout", jsrc.block[0], "opens an empty Data block", "nothing between the markers"))
        return found

    tokens = _theme_tokens(jsrc, imports, aliases)
    start = data[0]
    for stmt in runtime_body:
        for visit in _iter_code_visits(stmt, enter_functions=True):
            node = visit.node
            if node.type in _JSX_NODES:
                found.append(
                    Finding(
                        "layout",
                        first_line(node),
                        f"renders JSX `{_snippet(src, node)}` inside the Data block",
                        "a plotting, styling or JSX element in the data generation",
                    )
                )
                break
            banned = _classify_call(jsrc, node, inside_block=True, imports=imports, aliases=aliases)
            if banned is not None:
                found.append(
                    Finding(
                        "layout",
                        first_line(node),
                        f"calls `{banned}` inside the Data block",
                        "a plotting, styling or setup call in the data generation",
                    )
                )
                break
            if node.type in ("member_expression", "subscript_expression"):
                gname = global_read(src, node)
                if gname in TOKEN_GLOBALS:
                    found.append(
                        Finding(
                            "layout",
                            first_line(node),
                            f"reads `window.{gname}` inside the Data block",
                            "styling in the data generation",
                        )
                    )
                    break
                groot, gmembers = _resolve_root_global(jsrc, node, aliases)
                if groot == "Chart" and gmembers and gmembers[0] == "defaults":
                    found.append(
                        Finding(
                            "layout",
                            first_line(node),
                            "touches `Chart.defaults` inside the Data block",
                            "a plotting, styling or setup call in the data generation",
                        )
                    )
                    break
            if node.type in ("identifier", "shorthand_property_identifier") and node.id in jsrc.ref_by_id:
                ref = jsrc.ref_by_id[node.id]
                if ref.name in tokens and (
                    ref.binding is None
                    or (ref.binding.scope.id == src.root.id and first_line(ref.binding.node) < start)
                ):
                    found.append(
                        Finding(
                            "layout",
                            first_line(node),
                            f"reads the theme token `{ref.name}` inside the Data block",
                            "styling in the data generation",
                        )
                    )
                    break

    if shape != "generated":
        found.extend(_check_record_values(jsrc, runtime_body, constants, roles))
        last = runtime_body[-1]
        if not _binds_data(src, last):
            found.append(
                Finding(
                    "layout",
                    first_line(last),
                    f"ends the Data block with `{_snippet(src, last)}`, not a statement that binds data",
                    "the block does not end in one array of records `data`",
                )
            )
    return found


# rule 2: columns -----------------------------------------------------------------------------


def column_constants(src: Source) -> list[Constant]:
    """Top-level single-name declarations (or plain assignments) carrying a trailing `// role:` comment."""
    by_line: dict[int, str] = {}
    for node in comments(src.root):
        if column(node) > 0 and src.text(node).startswith("//"):
            match = ROLE_COMMENT.match(src.text(node))
            if match:
                by_line[first_line(node)] = match.group("rest").split("//", 1)[0].strip()

    constants: list[Constant] = []
    for stmt in statements(src.root):
        found_decl = declarator(stmt)
        if found_decl is not None:
            name_node = found_decl.child_by_field_name("name")
            val_node = found_decl.child_by_field_name("value")
            if name_node is not None and val_node is not None and name_node.type == "identifier":
                role = next(
                    (by_line[line] for line in range(first_line(stmt), last_line(stmt) + 1) if line in by_line), None
                )
                if role is not None:
                    constants.append(Constant(src.text(name_node), role, val_node, first_line(stmt)))
            continue
        if stmt.type == "expression_statement" and js_named(stmt):
            expr = js_unwrap(js_named(stmt)[0])
            if expr.type == "assignment_expression":
                left = expr.child_by_field_name("left")
                right = expr.child_by_field_name("right")
                if left is not None and right is not None and js_unwrap(left).type == "identifier":
                    role = next(
                        (by_line[line] for line in range(first_line(stmt), last_line(stmt) + 1) if line in by_line),
                        None,
                    )
                    if role is not None:
                        constants.append(Constant(src.text(js_unwrap(left)), role, right, first_line(stmt)))
    return constants


def _check_columns(
    jsrc: _JsSource, constants: Sequence[Constant], roles: Sequence[DataRole], shape: Shape
) -> list[Finding]:
    src = jsrc.source
    found: list[Finding] = []
    by_name = {role.name: role for role in roles}
    seen: dict[str, Constant] = {}
    data = jsrc.markers["data"]

    for constant in constants:
        role_text = constant.role
        if not ROLE_NAME.match(role_text):
            found.append(
                Finding(
                    "columns",
                    constant.line,
                    f"writes the role comment of `{constant.name}` as `// role: {role_text}`",
                    "a role comment is `// role: <role>` with the role name alone",
                )
            )
            continue
        role = by_name.get(role_text)
        if role_text != EXTRA_ROLE and role is None:
            known = ", ".join(sorted(by_name)) or "none"
            found.append(
                Finding(
                    "columns",
                    constant.line,
                    f"names the unknown role `{role_text}` (spec roles: {known})",
                    f"`{constant.name}` is tagged with a role the spec does not declare",
                )
            )
            continue
        variadic = role is not None and role.variadic
        value_node = js_unwrap(constant.value)
        if variadic:
            ok = value_node.type == "array" and strings_of(src, value_node) is not None
        else:
            ok = js_string(src, value_node) is not None
        if not ok:
            wanted = "an array of column-name strings" if variadic else "a column-name string"
            found.append(
                Finding(
                    "columns",
                    constant.line,
                    f"assigns `{constant.name}` the value `{_snippet(src, value_node)}`, not {wanted}",
                    "the agent rewrites the constant's string from its bindings",
                )
            )
        if data and constant.line > data[0]:
            found.append(
                Finding(
                    "columns",
                    constant.line,
                    f"defines the column constant `{constant.name}` below the // Data marker",
                    "column constants belong above the Data block",
                )
            )
        if role_text != EXTRA_ROLE:
            if role_text in seen:
                found.append(
                    Finding(
                        "columns",
                        constant.line,
                        f"tags `{constant.name}` with the role `{role_text}` that `{seen[role_text].name}` already has",
                        "two constants for one role",
                    )
                )
            else:
                seen[role_text] = constant

    if shape in ("table", "network"):
        missing = [
            role.name
            for role in roles
            if role.required and not role.computed and not is_structure_role(role, shape) and role.name not in seen
        ]
        if missing:
            found.append(
                Finding(
                    "columns",
                    jsrc.block[0] if jsrc.block else None,
                    f"has no column constant for the required role{'s' if len(missing) > 1 else ''} "
                    + ", ".join(f"`{name}`" for name in missing),
                    "column names are typed where they are used instead of once, above the block",
                )
            )
    return found


# sample extraction ---------------------------------------------------------------------------


def _extract_sample(jsrc: _JsSource, constants: Sequence[Constant], shape: Shape) -> _Sample:
    src = jsrc.source
    columns: set[str] = set()
    top_strings: dict[str, str] = {}

    for stmt in jsrc.top:
        if jsrc.block is not None and first_line(stmt) >= jsrc.block[1]:
            break
        found_decl = declarator(stmt)
        if found_decl is None:
            continue
        name_node = found_decl.child_by_field_name("name")
        val_node = found_decl.child_by_field_name("value")
        if name_node is not None and val_node is not None and name_node.type == "identifier":
            text = js_string(src, js_unwrap(val_node))
            if text is not None:
                top_strings[src.text(name_node)] = text

    constant_names: set[str] = set()
    for constant in constants:
        constant_names.add(constant.name)
        vals = strings_of(src, constant.value)
        if vals:
            columns.update(vals)

    body = [stmt for stmt in jsrc.block_body() if stmt.type not in JS_TYPE_NODES]
    flow = _build_block_flow(jsrc, body, frozenset(constant_names)) if shape != "generated" else None
    record_ids = flow.record_objects if flow is not None else set()

    strings: set[str] = set()
    for stmt in body:
        for visit in _iter_code_visits(stmt, enter_functions=True):
            node = visit.node
            if node.type == "object" and node.id in record_ids:
                for part in js_named(node):
                    if part.type == "pair":
                        key = part.child_by_field_name("key")
                        if key is not None:
                            if key.type == "computed_property_name":
                                kn = js_named(key)
                                if kn:
                                    k_expr = js_unwrap(kn[0])
                                    if k_expr.type == "identifier" and src.text(k_expr) in top_strings:
                                        columns.add(top_strings[src.text(k_expr)])
                                    else:
                                        ks = js_string(src, k_expr)
                                        if ks is not None:
                                            columns.add(ks)
                            elif key.type == "property_identifier":
                                columns.add(src.text(key))
                            elif key.type in ("string", "template_string"):
                                ks = js_string(src, key)
                                if ks is not None:
                                    columns.add(ks)
                    elif part.type == "shorthand_property_identifier":
                        columns.add(src.text(part))
            elif node.type in ("string", "template_string"):
                text = js_string(src, node)
                if text is None:
                    continue
                parent = visit.parent
                if parent is not None and parent.type == "pair" and visit.field == "key":
                    if parent.parent is not None and parent.parent.id in record_ids:
                        continue
                    if _PROPERTY_KEY.match(text):
                        continue
                strings.add(text)

    cleaned_strings = {
        text
        for text in strings - columns
        if text.strip() and not HEX_COLOR.fullmatch(text) and not _DATE_TEXT.match(text)
    }
    return _Sample(columns=columns, strings=cleaned_strings)


# rule 3: interface ---------------------------------------------------------------------------


def _block_module_bindings(jsrc: _JsSource) -> set[str]:
    """Module-scope names bound by the Data block (`const`/`let`/`class`/`function` at root, `var` outside functions)."""
    src = jsrc.source
    if jsrc.block is None:
        return set()
    start, end = jsrc.block
    bound: set[str] = set()
    for binding in jsrc.bindings:
        ln = first_line(binding.node)
        if start < ln < end and binding.scope.id == src.root.id:
            bound.add(binding.name)
    for stmt in jsrc.block_body():
        for visit in _iter_code_visits(stmt, enter_functions=False):
            node = visit.node
            if node.type == "assignment_expression":
                left = node.child_by_field_name("left")
                if left is not None:
                    for pat in js_pattern_names(src, left):
                        b = jsrc.resolve(pat)
                        if b is None or b.scope.id == src.root.id:
                            bound.add(src.text(pat))
    return bound


def _plain_assignment_target_ids(src: Source, root: Node) -> set[int]:
    """Identifier node IDs standing in pure write-only LHS positions (`x = 1`, `[a, b] = pair`, `for (x of xs)`)."""
    ids: set[int] = set()
    for visit in _iter_code_visits(root, enter_functions=True):
        node = visit.node
        if node.type == "assignment_expression":
            left = node.child_by_field_name("left")
            if left is not None:
                ids.update(n.id for n in js_pattern_names(src, left))
        elif node.type == "for_in_statement" and node.child_by_field_name("kind") is None:
            left = node.child_by_field_name("left")
            if left is not None:
                ids.update(n.id for n in js_pattern_names(src, left))
    return ids


def _function_hoisted_locals(src: Source, fn_body: Node) -> set[str]:
    """`var` names and top-level `function_declaration` names hoisted within `fn_body` (not crossing nested functions)."""
    names: set[str] = set()
    if fn_body.type == "statement_block":
        for child in js_named(fn_body):
            if child.type in ("function_declaration", "generator_function_declaration"):
                nm = child.child_by_field_name("name")
                if nm is not None:
                    names.add(src.text(nm))
    stack = [fn_body]
    while stack:
        cur = stack.pop()
        if cur.id != fn_body.id and cur.type in JS_FUNCTIONS:
            continue
        if cur.type == "variable_declaration":
            for decl in js_named(cur):
                if decl.type == "variable_declarator":
                    nm = decl.child_by_field_name("name")
                    if nm is not None:
                        names.update(src.text(n) for n in js_pattern_names(src, nm))
        elif cur.type == "for_in_statement":
            kind = cur.child_by_field_name("kind")
            left = cur.child_by_field_name("left")
            if kind is not None and left is not None and src.text(kind) == "var":
                names.update(src.text(n) for n in js_pattern_names(src, left))
        stack.extend(reversed(cur.children))
    return names


def _block_hoisted_functions(src: Source, stmts: Sequence[Node]) -> set[str]:
    names: set[str] = set()
    for stmt in stmts:
        inner = stmt
        if inner.type == "export_statement":
            decl = inner.child_by_field_name("declaration")
            if decl is None:
                continue
            inner = decl
        if inner.type in ("function_declaration", "generator_function_declaration"):
            nm = inner.child_by_field_name("name")
            if nm is not None:
                names.add(src.text(nm))
    return names


@dataclass(frozen=True)
class _SetStateTask:
    mod_b: frozenset[str]
    loc_b: frozenset[str]


@dataclass(frozen=True)
class _RestoreLocTask:
    loc_b: frozenset[str]


@dataclass(frozen=True)
class _AddLocTask:
    names: frozenset[str]


@dataclass(frozen=True)
class _AddBindingTask:
    names: frozenset[str]
    to_loc: bool


@dataclass(frozen=True)
class _AssignNamesTask:
    names: frozenset[str]
    in_function: bool


@dataclass(frozen=True)
class _ExprTask:
    node: Node


@dataclass(frozen=True)
class _FnTask:
    fn_node: Node
    mod_b: frozenset[str]
    loc_b: frozenset[str]


@dataclass(frozen=True)
class _BlockSeqTask:
    seq: Sequence[Node]
    in_function: bool
    in_block: bool


@dataclass(frozen=True)
class _StmtTask:
    stmt: Node
    in_function: bool
    in_block: bool


@dataclass(frozen=True)
class _IfAfterConsTask:
    base_mod: frozenset[str]
    base_loc: frozenset[str]
    alt_node: Node | None
    in_function: bool


@dataclass(frozen=True)
class _IfJoinTask:
    cons_mod: frozenset[str]
    base_loc: frozenset[str]


@dataclass(frozen=True)
class _TryAfterBodyTask:
    base_mod: frozenset[str]
    base_loc: frozenset[str]
    handler: Node | None
    finalizer: Node | None
    in_function: bool
    has_body: bool


@dataclass(frozen=True)
class _TryAfterHandlerTask:
    paths: tuple[frozenset[str], ...]
    base_mod: frozenset[str]
    base_loc: frozenset[str]
    finalizer: Node | None
    in_function: bool


@dataclass(frozen=True)
class _TryAfterFinalizerTask:
    joined: frozenset[str]
    base_loc: frozenset[str]


type _FlowTask = (
    _SetStateTask
    | _RestoreLocTask
    | _AddLocTask
    | _AddBindingTask
    | _AssignNamesTask
    | _ExprTask
    | _FnTask
    | _BlockSeqTask
    | _StmtTask
    | _IfAfterConsTask
    | _IfJoinTask
    | _TryAfterBodyTask
    | _TryAfterHandlerTask
    | _TryAfterFinalizerTask
)


def _reads_before_rebinding(jsrc: _JsSource, stmts: Sequence[Node], targets: set[str]) -> dict[str, int]:
    src = jsrc.source
    binding_ids = {b.node.id for b in jsrc.bindings}
    write_only_ids = {nid for stmt in stmts for nid in _plain_assignment_target_ids(src, stmt)}
    hits: dict[str, int] = {}

    def record_hit(name: str, node: Node, mod_b: frozenset[str], loc_b: frozenset[str]) -> None:
        if name in targets and name not in mod_b and name not in loc_b and name not in hits:
            hits[name] = first_line(node)

    def scan_expr_returning_fns(root: Node | None, mod_b: frozenset[str], loc_b: frozenset[str]) -> list[Node]:
        if root is None:
            return []
        nested_fns: list[Node] = []
        stack: list[Visit] = [Visit(root, root.parent, _field_in_parent(root))]
        while stack:
            visit = stack.pop()
            node = visit.node
            if node.type in JS_TYPE_NODES:
                continue
            if node.type in JS_FUNCTIONS:
                nested_fns.append(node)
                continue
            if (
                node.type in ("identifier", "shorthand_property_identifier")
                and node.id not in binding_ids
                and node.id not in write_only_ids
                and js_is_reference(visit)
            ):
                if (
                    visit.parent is not None
                    and visit.parent.type == "export_specifier"
                    and visit.parent.parent is not None
                ):
                    if (
                        visit.parent.parent.parent is not None
                        and visit.parent.parent.parent.child_by_field_name("source") is not None
                    ):
                        continue
                record_hit(src.text(node), node, mod_b, loc_b)
                continue
            children = node.children
            named_seen = 0
            pushed: list[Visit] = []
            for idx, child in enumerate(children):
                if node.type in JS_TYPE_WRAPPERS and child.is_named and child.type not in COMMENTS:
                    named_seen += 1
                    if named_seen > 1:
                        continue
                pushed.append(Visit(child, node, node.field_name_for_child(idx)))
            stack.extend(reversed(pushed))
        return nested_fns

    state_mod: frozenset[str] = frozenset()
    state_loc: frozenset[str] = frozenset()
    tasks: list[_FlowTask] = [_BlockSeqTask(list(stmts), False, False)]

    def push_expr(node: Node | None) -> None:
        if node is not None:
            tasks.append(_ExprTask(node))

    def run_expr_now(node: Node | None, mod_b: frozenset[str], loc_b: frozenset[str]) -> None:
        if node is None:
            return
        fns = scan_expr_returning_fns(node, mod_b, loc_b)
        for fn_node in reversed(fns):
            tasks.append(_FnTask(fn_node, mod_b, loc_b))

    while tasks:
        task = tasks.pop()

        if isinstance(task, _SetStateTask):
            state_mod = task.mod_b
            state_loc = task.loc_b
            continue

        if isinstance(task, _RestoreLocTask):
            state_loc = task.loc_b
            continue

        if isinstance(task, _AddLocTask):
            state_loc = state_loc | task.names
            continue

        if isinstance(task, _AddBindingTask):
            if task.to_loc:
                state_loc = state_loc | task.names
            else:
                state_mod = state_mod | task.names
            continue

        if isinstance(task, _AssignNamesTask):
            if task.names and not task.in_function and not (task.names & state_loc):
                state_mod = state_mod | task.names
            continue

        if isinstance(task, _ExprTask):
            run_expr_now(task.node, state_mod, state_loc)
            continue

        if isinstance(task, _FnTask):
            fn_node = task.fn_node
            tasks.append(_SetStateTask(state_mod, state_loc))
            state_mod = task.mod_b
            inner_loc = set(task.loc_b)
            fn_name = fn_node.child_by_field_name("name")
            if fn_name is not None and fn_node.type in ("function_expression", "generator_function"):
                inner_loc.add(src.text(fn_name))
            state_loc = frozenset(inner_loc)

            body = fn_node.child_by_field_name("body")
            hoisted_fn = frozenset(_function_hoisted_locals(src, body)) if body is not None else frozenset()
            if body is not None:
                if body.type == "statement_block":
                    tasks.append(_BlockSeqTask(js_named(body), True, True))
                else:
                    push_expr(body)
                if hoisted_fn:
                    tasks.append(_AddLocTask(hoisted_fn))

            params = fn_node.child_by_field_name("parameters")
            if params is not None:
                for param in reversed(js_named(params)):
                    pnames = frozenset(src.text(n) for n in js_pattern_names(src, param))
                    if pnames:
                        tasks.append(_AddLocTask(pnames))
                    push_expr(param)
            else:
                single = fn_node.child_by_field_name("parameter")
                if single is not None:
                    pnames = frozenset(src.text(n) for n in js_pattern_names(src, single))
                    if pnames:
                        tasks.append(_AddLocTask(pnames))
                    push_expr(single)
            continue

        if isinstance(task, _BlockSeqTask):
            hoisted = frozenset(_block_hoisted_functions(src, task.seq))
            if task.in_block or task.in_function:
                state_loc = state_loc | hoisted
            else:
                state_mod = state_mod | hoisted
            for s in reversed(task.seq):
                tasks.append(_StmtTask(s, task.in_function, task.in_block))
            continue

        if isinstance(task, _IfAfterConsTask):
            cons_mod = state_mod
            if task.alt_node is None:
                state_mod = task.base_mod
                state_loc = task.base_loc
            else:
                alt_inner = (
                    js_named(task.alt_node)[0]
                    if task.alt_node.type == "else_clause" and js_named(task.alt_node)
                    else task.alt_node
                )
                state_mod = task.base_mod
                state_loc = task.base_loc
                tasks.append(_IfJoinTask(cons_mod, task.base_loc))
                tasks.append(_StmtTask(alt_inner, task.in_function, True))
            continue

        if isinstance(task, _IfJoinTask):
            state_mod = task.cons_mod & state_mod
            state_loc = task.base_loc
            continue

        if isinstance(task, _TryAfterBodyTask):
            paths: list[frozenset[str]] = [state_mod] if task.has_body else []
            if task.handler is not None:
                h_param = task.handler.child_by_field_name("parameter")
                h_body = task.handler.child_by_field_name("body")
                c_loc = task.base_loc | (
                    frozenset(src.text(n) for n in js_pattern_names(src, h_param)) if h_param else frozenset()
                )
                if h_body is not None:
                    state_mod = task.base_mod
                    state_loc = c_loc
                    tasks.append(
                        _TryAfterHandlerTask(
                            tuple(paths), task.base_mod, task.base_loc, task.finalizer, task.in_function
                        )
                    )
                    tasks.append(_StmtTask(h_body, task.in_function, True))
                    continue
            joined = frozenset.intersection(*paths) if paths else task.base_mod
            if task.finalizer is not None:
                f_body = task.finalizer.child_by_field_name("body") or task.finalizer
                state_mod = task.base_mod
                state_loc = task.base_loc
                tasks.append(_TryAfterFinalizerTask(joined, task.base_loc))
                tasks.append(_StmtTask(f_body, task.in_function, True))
            else:
                state_mod = joined
                state_loc = task.base_loc
            continue

        if isinstance(task, _TryAfterHandlerTask):
            all_paths = [*task.paths, state_mod]
            joined = frozenset.intersection(*all_paths) if all_paths else task.base_mod
            if task.finalizer is not None:
                f_body = task.finalizer.child_by_field_name("body") or task.finalizer
                state_mod = task.base_mod
                state_loc = task.base_loc
                tasks.append(_TryAfterFinalizerTask(joined, task.base_loc))
                tasks.append(_StmtTask(f_body, task.in_function, True))
            else:
                state_mod = joined
                state_loc = task.base_loc
            continue

        if isinstance(task, _TryAfterFinalizerTask):
            state_mod = task.joined | state_mod
            state_loc = task.base_loc
            continue

        if isinstance(task, _StmtTask):
            stmt = task.stmt
            in_function = task.in_function
            in_block = task.in_block
            if stmt.type in JS_TYPE_NODES:
                continue
            inner = stmt
            if inner.type == "export_statement":
                decl = inner.child_by_field_name("declaration")
                if decl is not None:
                    inner = decl
                else:
                    val = inner.child_by_field_name("value")
                    run_expr_now(val if val is not None else inner, state_mod, state_loc)
                    continue

            kind = inner.type
            if kind in DECLARATIONS:
                is_var = kind == "variable_declaration"
                to_loc = in_function or (in_block and not is_var)
                decls = [d for d in js_named(inner) if d.type == "variable_declarator"]
                for decl in reversed(decls):
                    nm = decl.child_by_field_name("name")
                    val = decl.child_by_field_name("value")
                    if nm is not None and (val is not None or is_var):
                        d_names = frozenset(src.text(n) for n in js_pattern_names(src, nm))
                        if d_names:
                            tasks.append(_AddBindingTask(d_names, to_loc))
                    push_expr(val)
                    if nm is not None:
                        pat_exprs: list[Node] = []
                        for pat_visit in _iter_code_visits(nm, enter_functions=True):
                            pnode = pat_visit.node
                            if pnode.type == "computed_property_name":
                                pat_exprs.append(pnode)
                            elif pnode.type in ("assignment_pattern", "object_assignment_pattern"):
                                rhs = pnode.child_by_field_name("right")
                                if rhs is not None:
                                    pat_exprs.append(rhs)
                        for pe in reversed(pat_exprs):
                            push_expr(pe)
                continue

            if kind in ("function_declaration", "generator_function_declaration"):
                nm = inner.child_by_field_name("name")
                if nm is not None:
                    tasks.append(_AddBindingTask(frozenset({src.text(nm)}), in_function or in_block))
                tasks.append(_FnTask(inner, state_mod, state_loc))
                continue

            if kind in ("class_declaration", "abstract_class_declaration"):
                nm = inner.child_by_field_name("name")
                if nm is not None:
                    tasks.append(_AddBindingTask(frozenset({src.text(nm)}), in_function or in_block))
                for child in reversed(js_named(inner)):
                    if child.type != "identifier":
                        push_expr(child)
                continue

            if kind == "statement_block":
                tasks.append(_RestoreLocTask(state_loc))
                tasks.append(_BlockSeqTask(js_named(inner), in_function, True))
                continue

            if kind == "if_statement":
                cond = inner.child_by_field_name("condition")
                cons = inner.child_by_field_name("consequence")
                alt = inner.child_by_field_name("alternative")
                tasks.append(_IfAfterConsTask(state_mod, state_loc, alt, in_function))
                if cons is not None:
                    tasks.append(_StmtTask(cons, in_function, True))
                push_expr(cond)
                continue

            if kind == "for_statement":
                init = inner.child_by_field_name("initializer")
                cond = inner.child_by_field_name("condition")
                inc = inner.child_by_field_name("increment")
                body = inner.child_by_field_name("body")
                tasks.append(_SetStateTask(state_mod, state_loc))
                if body is not None:
                    tasks.append(_StmtTask(body, in_function, True))
                push_expr(inc)
                push_expr(cond)
                if init is not None:
                    if init.type in DECLARATIONS:
                        tasks.append(_StmtTask(init, in_function, True))
                    else:
                        push_expr(init)
                continue

            if kind == "for_in_statement":
                left = inner.child_by_field_name("left")
                right = inner.child_by_field_name("right")
                head_kind = inner.child_by_field_name("kind")
                body = inner.child_by_field_name("body")
                tasks.append(_SetStateTask(state_mod, state_loc))
                if body is not None:
                    tasks.append(_StmtTask(body, in_function, True))
                if left is not None and head_kind is not None:
                    l_names = frozenset(src.text(n) for n in js_pattern_names(src, left))
                    if l_names:
                        tasks.append(_AddLocTask(l_names))
                push_expr(left)
                push_expr(right)
                continue

            if kind in ("while_statement", "do_statement"):
                cond = inner.child_by_field_name("condition")
                body = inner.child_by_field_name("body")
                tasks.append(_SetStateTask(state_mod, state_loc))
                if kind == "while_statement":
                    if body is not None:
                        tasks.append(_StmtTask(body, in_function, True))
                    push_expr(cond)
                else:
                    push_expr(cond)
                    if body is not None:
                        tasks.append(_StmtTask(body, in_function, True))
                continue

            if kind == "switch_statement":
                val = inner.child_by_field_name("value")
                body = inner.child_by_field_name("body")
                tasks.append(_SetStateTask(state_mod, state_loc))
                if body is not None:
                    for clause in reversed(js_named(body)):
                        cval = clause.child_by_field_name("value")
                        cbody = [c for c in js_named(clause) if cval is None or c.id != cval.id]
                        tasks.append(_BlockSeqTask(cbody, in_function, True))
                        push_expr(cval)
                push_expr(val)
                continue

            if kind == "try_statement":
                t_body = inner.child_by_field_name("body")
                handler = inner.child_by_field_name("handler")
                finalizer = inner.child_by_field_name("finalizer")
                tasks.append(
                    _TryAfterBodyTask(state_mod, state_loc, handler, finalizer, in_function, t_body is not None)
                )
                if t_body is not None:
                    tasks.append(_StmtTask(t_body, in_function, True))
                continue

            if kind == "expression_statement" and js_named(inner):
                expr = js_unwrap(js_named(inner)[0])
                if expr.type == "assignment_expression":
                    left = expr.child_by_field_name("left")
                    right = expr.child_by_field_name("right")
                    if left is not None:
                        if left.type not in ("member_expression", "subscript_expression"):
                            l_names = frozenset(src.text(n) for n in js_pattern_names(src, left))
                            if l_names:
                                tasks.append(_AssignNamesTask(l_names, in_function))
                        push_expr(left)
                    push_expr(right)
                    continue

            run_expr_now(inner, state_mod, state_loc)

    return hits


def _check_interface(jsrc: _JsSource, shape: Shape) -> list[Finding]:
    bound = _block_module_bindings(jsrc)
    bound -= {DATA_NAME, "_"}
    if shape == "network":
        bound.discard("nodes")
    if not bound:
        return []
    reads = _reads_before_rebinding(jsrc, jsrc.below(), bound)
    return [
        Finding(
            "interface",
            line,
            f"reads `{name}`, which the Data block binds",
            f"`{name}` is defined in the Data block instead of derived from data below it",
        )
        for name, line in sorted(reads.items(), key=lambda item: item[1])
    ]


# rule 4: literals below the Data block -------------------------------------------------------


@dataclass
class _PlotDataFlow:
    record_array_bindings: set[int]
    record_bindings: set[int]
    derived_bindings: set[int]
    data_properties: set[str]
    d3_has_record_data: bool


def _check_record_kind(jsrc: _JsSource, expr: Node, flow: _PlotDataFlow, *, want_array: bool) -> bool:
    src = jsrc.source
    todo: list[tuple[bool, Node]] = [(want_array, expr)]
    while todo:
        is_arr, cur = todo.pop()
        node = js_unwrap(cur)
        if is_arr:
            if node.type == "identifier":
                b = jsrc.resolve(node)
                ok = src.text(node) == DATA_NAME if b is None else b.node.id in flow.record_array_bindings
                if not ok:
                    return False
                continue
            if node.type == "array":
                items = js_named(node)
                if not items:
                    return False
                for it in items:
                    if it.type == "spread_element":
                        inner = js_named(it)
                        if not inner:
                            return False
                        todo.append((True, inner[0]))
                    else:
                        todo.append((False, it))
                continue
            if node.type == "call_expression":
                callee = js_callee(src, node) or ""
                args = js_arguments(node)
                if callee == "Array.from" and len(args) == 1:
                    todo.append((True, args[0]))
                    continue
                fn = node.child_by_field_name("function")
                if fn is not None and js_unwrap(fn).type in ("member_expression", "subscript_expression"):
                    prop = js_property(src, js_unwrap(fn))
                    obj = js_object(js_unwrap(fn))
                    if prop in _RECORD_ARRAY_PRESERVING and obj is not None:
                        todo.append((True, obj))
                        continue
            return False
        else:
            if node.type == "identifier":
                b = jsrc.resolve(node)
                if b is None or b.node.id not in flow.record_bindings:
                    return False
                continue
            if node.type == "subscript_expression":
                obj = js_object(node)
                if obj is None:
                    return False
                todo.append((True, obj))
                continue
            if node.type == "call_expression":
                fn = node.child_by_field_name("function")
                if fn is not None and js_unwrap(fn).type in ("member_expression", "subscript_expression"):
                    prop = js_property(src, js_unwrap(fn))
                    obj = js_object(js_unwrap(fn))
                    if prop in _RECORD_FIND_METHODS and obj is not None:
                        todo.append((True, obj))
                        continue
            return False
    return True


def _expr_is_record_array(jsrc: _JsSource, expr: Node, flow: _PlotDataFlow) -> bool:
    return _check_record_kind(jsrc, expr, flow, want_array=True)


def _expr_is_record(jsrc: _JsSource, expr: Node, flow: _PlotDataFlow) -> bool:
    return _check_record_kind(jsrc, expr, flow, want_array=False)


def _expr_touches_data(jsrc: _JsSource, expr: Node, flow: _PlotDataFlow) -> bool:
    """Whether `expr`'s value derives from `data` (excluding `typeof ...`, head constant lookups, and pure-literal tags)."""
    src = jsrc.source
    stack = [expr]
    while stack:
        node = js_unwrap(stack.pop())
        if node.type in (*JS_FUNCTIONS, *JS_TYPE_NODES):
            continue
        if node.type == "unary_expression":
            op = node.child_by_field_name("operator")
            if op is not None and src.text(op) == "typeof":
                continue
            arg = node.child_by_field_name("argument")
            if arg is not None:
                stack.append(arg)
            continue
        if node.type == "binary_expression":
            right = node.child_by_field_name("right")
            left = node.child_by_field_name("left")
            if right is not None:
                stack.append(right)
            if left is not None:
                stack.append(left)
            continue
        if node.type == "ternary_expression":
            alt = node.child_by_field_name("alternative")
            cons = node.child_by_field_name("consequence")
            if alt is not None:
                stack.append(alt)
            if cons is not None:
                stack.append(cons)
            continue
        if node.type == "array":
            for it in reversed(js_named(node)):
                if it.type == "spread_element":
                    inner = js_named(it)
                    if inner:
                        stack.append(inner[0])
                else:
                    stack.append(it)
            continue
        if node.type == "template_string":
            for ch in reversed(node.children):
                if ch.type == "template_substitution":
                    inner = js_named(ch)
                    if inner:
                        stack.append(inner[0])
            continue
        if node.type == "subscript_expression":
            prop = js_property(src, node)
            obj = js_object(node)
            if obj is not None:
                if prop in ("length", "size") and not _expr_is_record(jsrc, obj, flow):
                    continue
                stack.append(obj)
            continue
        if node.type == "member_expression":
            prop = js_property(src, node)
            obj = js_object(node)
            if obj is not None:
                if prop is not None and not _expr_is_record(jsrc, obj, flow):
                    if prop in ("length", "size"):
                        continue
                    if prop not in flow.data_properties and not _expr_is_record_array(jsrc, obj, flow):
                        continue
                stack.append(obj)
            continue
        if node.type in ("call_expression", "new_expression"):
            fn = node.child_by_field_name("function" if node.type == "call_expression" else "constructor")
            args = js_arguments(node)
            if fn is not None and js_unwrap(fn).type in ("member_expression", "subscript_expression"):
                fn_u = js_unwrap(fn)
                prop = js_property(src, fn_u)
                obj = js_object(fn_u)
                if obj is not None:
                    if prop in ("filter", "find", "findLast", "slice", "get") or (prop == "at" and len(args) == 1):
                        stack.append(obj)
                        continue
                    for arg in reversed(args):
                        arg_u = js_unwrap(arg)
                        if arg_u.type == "spread_element":
                            inner = js_named(arg_u)
                            if inner:
                                stack.append(inner[0])
                        elif arg_u.type not in JS_FUNCTIONS:
                            stack.append(arg_u)
                    stack.append(obj)
                    continue
            for arg in reversed(args):
                arg_u = js_unwrap(arg)
                if arg_u.type == "spread_element":
                    inner = js_named(arg_u)
                    if inner:
                        stack.append(inner[0])
                elif arg_u.type not in JS_FUNCTIONS:
                    stack.append(arg_u)
            if fn is not None and js_unwrap(fn).type not in JS_FUNCTIONS:
                stack.append(fn)
            continue
        if node.type in ("identifier", "shorthand_property_identifier"):
            b = jsrc.resolve(node)
            if b is None:
                if src.text(node) == DATA_NAME:
                    return True
            elif b.node.id in flow.derived_bindings:
                return True
            continue
        if node.type == "object":
            for part in reversed(js_named(node)):
                if part.type == "pair":
                    pv = part.child_by_field_name("value")
                    if pv is not None:
                        stack.append(pv)
                elif part.type in ("shorthand_property_identifier", "spread_element"):
                    if part.type == "spread_element":
                        inner = js_named(part)
                        if inner:
                            stack.append(inner[0])
                    else:
                        stack.append(part)
            continue
        for idx in range(len(node.children) - 1, -1, -1):
            child = node.children[idx]
            if not child.is_named or child.type in (*COMMENTS, *JS_FUNCTIONS, *JS_TYPE_NODES):
                continue
            field = node.field_name_for_child(idx)
            if node.type == "pair" and field == "key":
                continue
            stack.append(child)
    return False


def _parameter_roots(fn_node: Node) -> list[Node]:
    params = fn_node.child_by_field_name("parameters")
    if params is not None:
        return js_named(params)
    single = fn_node.child_by_field_name("parameter")
    return [single] if single is not None else []


def _mark_param_bindings(src: Source, param_node: Node, target: set[int]) -> bool:
    names = [n.id for n in js_pattern_names(src, param_node)]
    before = len(target)
    target.update(names)
    return len(target) > before


def _is_d3_generator_chain(src: Source, expr: Node) -> bool:
    cur = js_unwrap(expr)
    for _ in range(100):
        if cur.type != "call_expression":
            return False
        callee = js_callee(src, cur) or ""
        if callee.startswith("d3.") and callee.split(".", 1)[1] in _D3_GENERATOR_FACTORIES:
            return True
        fn = cur.child_by_field_name("function")
        if fn is None or js_unwrap(fn).type not in ("member_expression", "subscript_expression"):
            return False
        obj = js_object(js_unwrap(fn))
        if obj is None:
            return False
        cur = js_unwrap(obj)
    return False


def _generator_chain_bound_to_non_records(jsrc: _JsSource, chain_call: Node, flow: _PlotDataFlow) -> bool:
    cur = chain_call
    for _ in range(100):
        parent = cur.parent
        while parent is not None and parent.type in ("parenthesized_expression", *JS_TYPE_WRAPPERS):
            cur = parent
            parent = cur.parent
        if parent is None:
            return False
        if (
            parent.type in ("member_expression", "subscript_expression")
            and js_object(parent) is not None
            and js_unwrap(js_object(parent) or cur).id == js_unwrap(cur).id
            and parent.parent is not None
            and parent.parent.type == "call_expression"
            and parent.parent.child_by_field_name("function") == parent
        ):
            cur = parent.parent
            continue
        if parent.type == "call_expression" and parent.child_by_field_name("function") == cur:
            outer_args = js_arguments(parent)
            return bool(outer_args) and not _expr_is_record_array(jsrc, outer_args[0], flow)
        return False
    return False


def _build_plot_data_flow(jsrc: _JsSource, below: Sequence[Node], shape: Shape) -> _PlotDataFlow:
    src = jsrc.source
    initial_names = {DATA_NAME, *({"nodes"} if shape == "network" else set())}
    init_ids = {b.node.id for b in jsrc.bindings if b.name in initial_names and b.scope.id == src.root.id}
    flow = _PlotDataFlow(
        record_array_bindings=set(init_ids),
        record_bindings=set(),
        derived_bindings=set(init_ids),
        data_properties=set(),
        d3_has_record_data=False,
    )

    fn_by_binding_id: dict[int, Node] = {}
    for stmt in below:
        for visit in _iter_code_visits(stmt, enter_functions=True):
            vnode = visit.node
            if vnode.type in ("function_declaration", "generator_function_declaration"):
                nm = vnode.child_by_field_name("name")
                if nm is not None:
                    fn_by_binding_id[nm.id] = vnode
            elif vnode.type == "variable_declarator":
                nm = vnode.child_by_field_name("name")
                val = vnode.child_by_field_name("value")
                if (
                    nm is not None
                    and val is not None
                    and nm.type == "identifier"
                    and js_unwrap(val).type in JS_FUNCTIONS
                ):
                    fn_by_binding_id[nm.id] = js_unwrap(val)

    def resolve_callable(arg: Node) -> Node | None:
        u = js_unwrap(arg)
        if u.type in JS_FUNCTIONS:
            return u
        if u.type == "identifier":
            b = jsrc.resolve(u)
            if b is not None:
                return fn_by_binding_id.get(b.node.id)
        return None

    changed = True
    while changed:
        changed = False
        for stmt in below:
            for visit in _iter_code_visits(stmt, enter_functions=True):
                node = visit.node
                if node.type == "variable_declarator":
                    nm = node.child_by_field_name("name")
                    val = node.child_by_field_name("value")
                    if nm is None or val is None:
                        continue
                    if nm.type == "identifier":
                        if _expr_is_record_array(jsrc, val, flow) and nm.id not in flow.record_array_bindings:
                            flow.record_array_bindings.add(nm.id)
                            flow.derived_bindings.add(nm.id)
                            changed = True
                        if _expr_is_record(jsrc, val, flow) and nm.id not in flow.record_bindings:
                            flow.record_bindings.add(nm.id)
                            flow.derived_bindings.add(nm.id)
                            changed = True
                    if _expr_touches_data(jsrc, val, flow):
                        changed |= _mark_param_bindings(src, nm, flow.derived_bindings)

                elif node.type == "assignment_expression":
                    left = node.child_by_field_name("left")
                    right = node.child_by_field_name("right")
                    if left is not None and right is not None and _expr_touches_data(jsrc, right, flow):
                        targets = list(js_pattern_names(src, left))
                        root_target = _root_target_identifier(left)
                        if root_target is not None:
                            targets.append(root_target)
                        for pat in targets:
                            b = jsrc.resolve(pat)
                            if b is not None and b.node.id not in flow.derived_bindings:
                                flow.derived_bindings.add(b.node.id)
                                changed = True

                elif node.type == "for_in_statement":
                    left = node.child_by_field_name("left")
                    right = node.child_by_field_name("right")
                    if left is None or right is None:
                        continue
                    is_of = any(not ch.is_named and src.text(ch) == "of" for ch in node.children)
                    if is_of and _expr_is_record_array(jsrc, right, flow):
                        for pat in js_pattern_names(src, left):
                            if pat.type == "identifier" and pat.id not in flow.record_bindings:
                                flow.record_bindings.add(pat.id)
                                changed = True
                    if _expr_touches_data(jsrc, right, flow):
                        for pat in js_pattern_names(src, left):
                            b = jsrc.resolve(pat)
                            bid = b.node.id if b is not None else pat.id
                            if bid not in flow.derived_bindings:
                                flow.derived_bindings.add(bid)
                                changed = True

                elif node.type == "object":
                    for part in js_named(node):
                        if part.type == "pair":
                            pk = pair_key(src, part)
                            pv = part.child_by_field_name("value")
                            if pk is not None and pv is not None and _expr_touches_data(jsrc, pv, flow):
                                if pk not in flow.data_properties:
                                    flow.data_properties.add(pk)
                                    changed = True
                        elif part.type == "shorthand_property_identifier":
                            if _expr_touches_data(jsrc, part, flow) and src.text(part) not in flow.data_properties:
                                flow.data_properties.add(src.text(part))
                                changed = True

                elif node.type == "call_expression":
                    fn = node.child_by_field_name("function")
                    args = js_arguments(node)
                    if fn is None or not args:
                        continue
                    fn_u = js_unwrap(fn)
                    callee = js_callee(src, node) or ""

                    if callee == "Array.from" and len(args) >= 2:
                        cb = resolve_callable(args[1])
                        if cb is not None:
                            params = _parameter_roots(cb)
                            if params and _expr_is_record_array(jsrc, args[0], flow):
                                changed |= _mark_param_bindings(src, params[0], flow.record_bindings)
                            if params and _expr_touches_data(jsrc, args[0], flow):
                                changed |= _mark_param_bindings(src, params[0], flow.derived_bindings)

                    if callee.startswith("d3."):
                        d3_member = callee.split(".", 1)[1]
                        if d3_member in _D3_RECORD_ACCESSOR_CALLS and _expr_is_record_array(jsrc, args[0], flow):
                            for extra_arg in args[1:]:
                                cb = resolve_callable(extra_arg)
                                if cb is not None:
                                    params = _parameter_roots(cb)
                                    if params:
                                        changed |= _mark_param_bindings(src, params[0], flow.record_bindings)
                                        changed |= _mark_param_bindings(src, params[0], flow.derived_bindings)
                        elif (
                            d3_member in _D3_QUANTILE_CALLS
                            and len(args) >= 3
                            and _expr_is_record_array(jsrc, args[0], flow)
                        ):
                            cb = resolve_callable(args[2])
                            if cb is not None:
                                params = _parameter_roots(cb)
                                if params:
                                    changed |= _mark_param_bindings(src, params[0], flow.record_bindings)
                                    changed |= _mark_param_bindings(src, params[0], flow.derived_bindings)
                        elif (
                            d3_member in _D3_ROLLUP_CALLS
                            and len(args) >= 3
                            and _expr_is_record_array(jsrc, args[0], flow)
                        ):
                            red_cb = resolve_callable(args[1])
                            if red_cb is not None:
                                red_params = _parameter_roots(red_cb)
                                if red_params:
                                    changed |= _mark_param_bindings(src, red_params[0], flow.record_array_bindings)
                                    changed |= _mark_param_bindings(src, red_params[0], flow.derived_bindings)
                            for key_arg in args[2:]:
                                key_cb = resolve_callable(key_arg)
                                if key_cb is not None:
                                    key_params = _parameter_roots(key_cb)
                                    if key_params:
                                        changed |= _mark_param_bindings(src, key_params[0], flow.record_bindings)
                                        changed |= _mark_param_bindings(src, key_params[0], flow.derived_bindings)
                        elif d3_member == "groupSort" and len(args) >= 3 and _expr_is_record_array(jsrc, args[0], flow):
                            acc_cb = resolve_callable(args[1])
                            if acc_cb is not None:
                                for gp in _parameter_roots(acc_cb)[:2]:
                                    changed |= _mark_param_bindings(src, gp, flow.record_array_bindings)
                                    changed |= _mark_param_bindings(src, gp, flow.derived_bindings)
                            key_cb = resolve_callable(args[2])
                            if key_cb is not None:
                                key_params = _parameter_roots(key_cb)
                                if key_params:
                                    changed |= _mark_param_bindings(src, key_params[0], flow.record_bindings)
                                    changed |= _mark_param_bindings(src, key_params[0], flow.derived_bindings)

                    if fn_u.type in ("member_expression", "subscript_expression"):
                        prop = js_property(src, fn_u)
                        obj = js_object(fn_u)
                        if prop == "data" and args and _expr_is_record_array(jsrc, args[0], flow):
                            if not flow.d3_has_record_data:
                                flow.d3_has_record_data = True
                                changed = True
                        elif prop == "datum" and args and _expr_is_record(jsrc, args[0], flow):
                            if not flow.d3_has_record_data:
                                flow.d3_has_record_data = True
                                changed = True
                        if (
                            obj is not None
                            and prop in _D3_GENERATOR_ACCESSOR_METHODS
                            and _is_d3_generator_chain(src, obj)
                            and not _generator_chain_bound_to_non_records(jsrc, node, flow)
                        ):
                            cb = resolve_callable(args[0])
                            if cb is not None:
                                params = _parameter_roots(cb)
                                if params:
                                    changed |= _mark_param_bindings(src, params[0], flow.record_bindings)
                                    changed |= _mark_param_bindings(src, params[0], flow.derived_bindings)
                        if obj is not None:
                            if (
                                prop in ("push", "unshift") and any(_expr_touches_data(jsrc, a, flow) for a in args)
                            ) or (prop == "set" and len(args) >= 2 and _expr_touches_data(jsrc, args[1], flow)):
                                root_obj = _root_target_identifier(obj)
                                if root_obj is not None:
                                    ob = jsrc.resolve(root_obj)
                                    if ob is not None and ob.node.id not in flow.derived_bindings:
                                        flow.derived_bindings.add(ob.node.id)
                                        changed = True
                            is_rec_arr = _expr_is_record_array(jsrc, obj, flow)
                            touches = is_rec_arr or _expr_touches_data(jsrc, obj, flow)
                            if prop in _RECORD_CALLBACK_FIRST:
                                cb = resolve_callable(args[0])
                                if cb is not None:
                                    params = _parameter_roots(cb)
                                    if params:
                                        if is_rec_arr:
                                            changed |= _mark_param_bindings(src, params[0], flow.record_bindings)
                                        if touches:
                                            changed |= _mark_param_bindings(src, params[0], flow.derived_bindings)
                            elif prop in _RECORD_CALLBACK_PAIR:
                                cb = resolve_callable(args[0])
                                if cb is not None:
                                    for p in _parameter_roots(cb)[:2]:
                                        if is_rec_arr:
                                            changed |= _mark_param_bindings(src, p, flow.record_bindings)
                                        if touches:
                                            changed |= _mark_param_bindings(src, p, flow.derived_bindings)
                            elif prop in _RECORD_CALLBACK_REDUCE:
                                cb = resolve_callable(args[0])
                                if cb is not None:
                                    params = _parameter_roots(cb)
                                    idxs = (0, 1) if len(args) == 1 else (1,)
                                    for idx in idxs:
                                        if idx < len(params):
                                            if is_rec_arr:
                                                changed |= _mark_param_bindings(src, params[idx], flow.record_bindings)
                                            if touches:
                                                changed |= _mark_param_bindings(src, params[idx], flow.derived_bindings)
                            elif flow.d3_has_record_data and prop in ("attr", "style", "text", "html", "each", "datum"):
                                for arg in args:
                                    cb = resolve_callable(arg)
                                    if cb is not None:
                                        params = _parameter_roots(cb)
                                        if params:
                                            changed |= _mark_param_bindings(src, params[0], flow.record_bindings)
                                            changed |= _mark_param_bindings(src, params[0], flow.derived_bindings)
    return flow


def _is_literal_expr(src: Source, node: Node) -> bool:
    stack = [node]
    while stack:
        cur = js_unwrap(stack.pop())
        if js_string(src, cur) is not None or js_number(src, cur) is not None:
            continue
        if cur.type == "array":
            items = [it for it in js_named(cur) if it.type != "spread_element"]
            if not items or len(items) != len(js_named(cur)):
                return False
            stack.extend(items)
            continue
        if cur.type in ("new_expression", "call_expression"):
            callee = js_callee(src, cur) or ""
            args = js_arguments(cur)
            if callee in DATE_CONSTRUCTORS and args:
                if not all(js_string(src, js_unwrap(a)) is not None or js_number(src, a) is not None for a in args):
                    return False
                continue
            if callee == "Set" and len(args) == 1:
                stack.append(args[0])
                continue
        return False
    return True


def _literal_aliases(jsrc: _JsSource, below: Sequence[Node]) -> dict[int, tuple[str, int, Node]]:
    """Single-assigned literal bindings below `// Plot`, keyed by `JsBinding.node.id` -> `(name, line, value_node)`."""
    src = jsrc.source
    if not below:
        return {}
    plot_start = first_line(below[0])
    reassigned: set[int] = set()
    for stmt in below:
        for visit in _iter_code_visits(stmt, enter_functions=True):
            node = visit.node
            if node.type in ("assignment_expression", "augmented_assignment_expression"):
                left = node.child_by_field_name("left")
                if left is not None:
                    for pat in js_pattern_names(src, left):
                        b = jsrc.resolve(pat)
                        if b is not None:
                            reassigned.add(b.node.id)
            elif node.type == "update_expression":
                arg = node.child_by_field_name("argument")
                if arg is not None and js_unwrap(arg).type == "identifier":
                    b = jsrc.resolve(js_unwrap(arg))
                    if b is not None:
                        reassigned.add(b.node.id)

    aliases: dict[int, tuple[str, int, Node]] = {}
    for binding in jsrc.bindings:
        ln = first_line(binding.node)
        if ln < plot_start or binding.node.id in reassigned:
            continue
        if binding.declaration.type == "variable_declarator":
            nm = binding.declaration.child_by_field_name("name")
            val = binding.declaration.child_by_field_name("value")
            if nm is not None and val is not None and nm.type == "identifier" and _is_literal_expr(src, val):
                aliases[binding.node.id] = (binding.name, ln, js_unwrap(val))
    return aliases


def _js_literal_values(src: Source, value: Node, *, include_strings: bool) -> list[float | str]:
    found: list[float | str] = []
    stack = [value]
    while stack:
        node = js_unwrap(stack.pop())
        num = js_number(src, node)
        if num is not None:
            found.append(num)
            continue
        if node.type in ("string", "template_string"):
            text = js_string(src, node)
            if text is not None:
                if _DATE_TEXT.match(text):
                    found.append("date")
                elif include_strings and text.strip():
                    found.append(text)
            continue
        if node.type == "array":
            items = [it for it in js_named(node) if it.type != "spread_element"]
            stack.extend(reversed(items))
            continue
        if node.type in ("new_expression", "call_expression"):
            callee = js_callee(src, node) or ""
            args = js_arguments(node)
            if callee in DATE_CONSTRUCTORS and args:
                if all(js_number(src, a) is not None or js_string(src, js_unwrap(a)) is not None for a in args):
                    found.append("date")
            elif callee == "Set" and len(args) == 1:
                stack.append(args[0])
    return found


def _exempt(values: Sequence[float | str]) -> bool:
    if any(value == "date" for value in values):
        return False
    numbers = [float(value) for value in values if not isinstance(value, str)]
    if not numbers:
        return True
    if all(value in NEUTRAL_VALUES or abs(value) in CRITICAL_VALUES for value in numbers):
        return True
    low, high = min(numbers), max(numbers)
    for lo, hi, headroom in FIXED_DOMAINS:
        pad = headroom * (hi - lo)
        if lo - pad <= low <= lo + pad and hi - pad <= high <= hi + pad:
            return True
    return False


def _without_padding(src: Source, value: Node) -> list[float | str]:
    unwrapped = js_unwrap(value)
    if unwrapped.type == "array":
        elements = [item for item in js_named(unwrapped) if item.type != "spread_element"]
        if len(elements) > 1 and any(
            not _js_literal_values(src, el, include_strings=False) and js_unwrap(el).type not in ("null", "undefined")
            for el in elements
        ):
            filtered: list[float | str] = []
            for el in elements:
                num = js_number(src, el)
                if num is not None and abs(num) <= PADDING:
                    continue
                filtered.extend(_js_literal_values(src, el, include_strings=False))
            return filtered
    return _js_literal_values(src, value, include_strings=False)


def _comparison_literal(
    jsrc: _JsSource, node: Node, aliases: Mapping[int, tuple[str, int, Node]], at_line: int
) -> str | None:
    src = jsrc.source
    unwrapped = js_unwrap(node)
    if unwrapped.type == "identifier":
        b = jsrc.resolve(unwrapped)
        alias = aliases.get(b.node.id) if b is not None else None
        if alias is not None and alias[1] <= at_line:
            literal = alias[2]
            shown = f"{alias[0]} = {_snippet(src, literal)}"
        else:
            return None
    else:
        literal = unwrapped
        shown = _snippet(src, unwrapped)

    text = js_string(src, literal)
    if text is not None:
        return shown if text.strip() else None

    values = _js_literal_values(src, literal, include_strings=True)
    if not values:
        return None
    if any(isinstance(v, str) and v != "date" for v in values):
        return shown
    if not _exempt(values):
        return shown
    return None


def _object_pattern_keys(src: Source, pattern: Node) -> list[tuple[str, Node]]:
    """`(property_key, node)` for every property destructured by an `object_pattern`."""
    keys: list[tuple[str, Node]] = []
    for part in js_named(pattern):
        if part.type == "shorthand_property_identifier_pattern":
            keys.append((src.text(part), part))
        elif part.type == "object_assignment_pattern":
            left = part.child_by_field_name("left")
            if left is not None and left.type in ("identifier", "shorthand_property_identifier_pattern"):
                keys.append((src.text(left), left))
        elif part.type == "pair_pattern":
            key = part.child_by_field_name("key")
            if key is not None:
                if key.type == "property_identifier":
                    keys.append((src.text(key), key))
                elif key.type in ("string", "template_string"):
                    ks = js_string(src, key)
                    if ks is not None:
                        keys.append((ks, key))
    return keys


def _object_pattern_reads_record(jsrc: _JsSource, pattern: Node, flow: _PlotDataFlow) -> bool:
    """Whether `pattern` destructures a record of `data` or is a standalone record-destructuring helper."""
    src = jsrc.source
    cur: Node = pattern
    while cur.parent is not None and cur.parent.type in (
        "assignment_pattern",
        "required_parameter",
        "optional_parameter",
        "parenthesized_expression",
    ):
        cur = cur.parent
    parent = cur.parent
    if parent is None:
        return False
    if parent.type == "variable_declarator":
        val = parent.child_by_field_name("value")
        return val is not None and _expr_is_record(jsrc, val, flow)
    if parent.type == "assignment_expression" and parent.child_by_field_name("left") == cur:
        val = parent.child_by_field_name("right")
        return val is not None and _expr_is_record(jsrc, val, flow)
    if parent.type == "for_in_statement" and parent.child_by_field_name("left") == cur:
        right = parent.child_by_field_name("right")
        return right is not None and _expr_is_record_array(jsrc, right, flow)

    fn_node: Node | None = None
    if parent.type == "formal_parameters" and parent.parent is not None and parent.parent.type in JS_FUNCTIONS:
        fn_node = parent.parent
    elif parent.type in JS_FUNCTIONS:
        fn_node = parent
    if fn_node is None:
        return False

    # Check if any bound identifier inside `pattern` was already marked as a record binding.
    if any(n.id in flow.record_bindings for n in js_pattern_names(src, pattern)):
        return True

    # If the function is passed directly as a call argument (e.g. `LEGEND.forEach(({ type }) => ...)`),
    # trust the call receiver's record-array flow rather than guessing.
    fn_holder = fn_node
    while fn_holder.parent is not None and fn_holder.parent.type in ("parenthesized_expression", *JS_TYPE_WRAPPERS):
        fn_holder = fn_holder.parent
    if fn_holder.parent is not None and fn_holder.parent.type == "arguments":
        return False

    # Exclude React components (uppercase function name or JSX in body).
    fn_name: str | None = None
    if fn_node.type in ("function_declaration", "function_expression"):
        nm = fn_node.child_by_field_name("name")
        if nm is not None:
            fn_name = src.text(nm)
    elif fn_holder.parent is not None and fn_holder.parent.type == "variable_declarator":
        nm = fn_holder.parent.child_by_field_name("name")
        if nm is not None and nm.type == "identifier":
            fn_name = src.text(nm)
    if fn_name and fn_name[:1].isupper():
        return False
    if any(v.node.type in _JSX_NODES for v in _iter_code_visits(fn_node, enter_functions=False)):
        return False

    # Standalone non-component helper destructuring `( { Quarter } ) => Quarter`.
    return True


def _is_exempt_string_context(src: Source, visit: Visit, *, for_column: bool) -> bool:
    """Whether a string literal sits in a module import, DOM selector, CSS block, or style option value."""
    node, parent = visit.node, visit.parent
    if parent is None:
        return False
    if parent.type == "import_statement":
        return True

    # Enclosing object pair or JSX attribute.
    if parent.type == "pair" and visit.field == "value":
        key = pair_key(src, parent)
        if key is not None:
            around = containers(src, parent)
            if key in JS_STYLE_KEYS and not (key in _LABEL_OR_FIELD_KEYS or around & _LABEL_OR_FIELD_CONTAINERS):
                return True
            if "sx" in around or "style" in around:
                if key not in _LABEL_OR_FIELD_KEYS:
                    return True
    if parent.type == "pair" and visit.field == "key":
        around = containers(src, parent)
        text = js_string(src, node) or ""
        if ("sx" in around or "style" in around) and (text.startswith(("&", ".", "#", "@")) or ":" in text):
            return True
    if parent.type == "jsx_attribute":
        named = js_named(parent)
        if len(named) == 2 and named[0].id != node.id:
            attr_name = src.text(named[0])
            if attr_name in JS_STYLE_KEYS or attr_name in (
                "id",
                "className",
                "role",
                "xmlns",
                "viewBox",
                "d",
                "fill",
                "stroke",
                "transform",
            ):
                return True

    # Direct arguments to DOM / D3 selector and tag-creation calls (`document.getElementById("container")`, `.append("rect")`).
    if parent.type == "arguments" and parent.parent is not None and parent.parent.type == "call_expression":
        call = parent.parent
        callee = js_callee(src, call) or ""
        args = js_arguments(call)
        if callee in (
            "document.getElementById",
            "document.createElement",
            "document.createElementNS",
            "document.querySelector",
            "document.querySelectorAll",
            "d3.select",
            "d3.selectAll",
            "d3.create",
            "d3.format",
            "d3.timeFormat",
            "d3.utcFormat",
        ):
            return True
        if (
            callee in ("Highcharts.chart", "Highcharts.stockChart", "Highcharts.mapChart")
            and args
            and args[0].id == node.id
        ):
            return True
        fn = call.child_by_field_name("function")
        if fn is not None and js_unwrap(fn).type in ("member_expression", "subscript_expression"):
            prop = js_property(src, js_unwrap(fn))
            if prop in ("select", "selectAll", "append", "classed", "toLocaleDateString", "toLocaleString"):
                return True
            if prop in ("attr", "style") and args:
                if args[0].id == node.id:
                    return True
                first_s = js_string(src, js_unwrap(args[0]))
                if first_s is not None and len(args) >= 2 and args[1].id == node.id:
                    if not for_column or first_s not in ("title", "aria-label", "label"):
                        return True
    return False


def _axes_hidden(jsrc: _JsSource) -> bool:
    """Detect charts with all axes explicitly hidden (schematic/void layouts)."""
    src = jsrc.source
    saw_x_hidden = saw_y_hidden = False
    for visit in _iter_code_visits(src.root, enter_functions=True):
        node = visit.node
        if node.type == "pair":
            key = pair_key(src, node)
            val = node.child_by_field_name("value")
            if key is None or val is None:
                continue
            around = containers(src, node)
            val_u = js_unwrap(val)
            if key in ("display", "show", "visible") and val_u.type == "false":
                if "x" in around or "xAxis" in around:
                    saw_x_hidden = True
                if "y" in around or "yAxis" in around:
                    saw_y_hidden = True
            elif key == "position" and js_string(src, val_u) == "none":
                if "xAxis" in around:
                    saw_x_hidden = True
                if "yAxis" in around:
                    saw_y_hidden = True
    return saw_x_hidden and saw_y_hidden


def _coordinate_findings_in_stmt(src: Source, stmt: Node, seen_lines: set[int]) -> list[Finding]:
    found: list[Finding] = []

    def emit(anchor: Node, candidates: Sequence[Node]) -> None:
        line = first_line(anchor)
        if line in seen_lines:
            return
        vals: list[float | str] = []
        for cand in candidates:
            vals.extend(_without_padding(src, cand))
        if not vals or _exempt(vals):
            return
        seen_lines.add(line)
        shown = ", ".join(str(int(v)) if isinstance(v, float) and v == int(v) else str(v) for v in vals[:4])
        if len(vals) > 4:
            shown += ", …"
        found.append(
            Finding(
                "data-coordinate",
                line,
                f"places data coordinates by the literal{'s' if len(vals) > 1 else ''} {shown}",
                f"`{_snippet(src, anchor)}` fixes the axis to the sample's range",
            )
        )

    handled_pairs: set[int] = set()
    for visit in _iter_code_visits(stmt, enter_functions=True):
        node = visit.node
        if node.type == "call_expression":
            fn = node.child_by_field_name("function")
            args = js_arguments(node)
            if fn is None or not args:
                continue
            fn_u = js_unwrap(fn)
            method = js_property(src, fn_u) if fn_u.type in ("member_expression", "subscript_expression") else None
            if method in DOMAIN_METHODS or method in TICK_METHODS:
                emit(node, args)
            elif method in PIXEL_METHODS:
                emit(node, args[:1])
            elif fn_u.type == "identifier" and SCALE_NAME.match(src.text(fn_u)) and len(args) == 1:
                emit(node, args)
        elif node.type == "object":
            # Group paired bounds on the same object (`{ min: 0, max: 100 }`, `{ from: -1, to: 1 }`) so fixed domains exempt together.
            bound_pairs: list[Node] = []
            bound_vals: list[Node] = []
            for part in js_named(node):
                if part.type != "pair":
                    continue
                key = pair_key(src, part)
                val = part.child_by_field_name("value")
                if key is None or val is None:
                    continue
                around = containers(src, part)
                is_coord = (
                    (key in COLOR_KEYS and bool(around & COLOR_CONTAINERS))
                    or (key in MARK_KEYS and bool(around & MARK_CONTAINERS))
                    or (key in BAND_KEYS and bool(around & BAND_CONTAINERS))
                    or (
                        key in LIMIT_KEYS
                        and not (around & (COLOR_CONTAINERS | MARK_CONTAINERS | BAND_CONTAINERS | {"sx", "style"}))
                    )
                )
                if is_coord:
                    handled_pairs.add(part.id)
                    bound_pairs.append(part)
                    bound_vals.append(val)
            if bound_pairs:
                if len(bound_vals) > 1 and any(
                    not _js_literal_values(src, v, include_strings=False)
                    and js_unwrap(v).type not in ("null", "undefined")
                    for v in bound_vals
                ):
                    kept = [v for v in bound_vals if (num := js_number(src, v)) is None or abs(num) > PADDING]
                    if kept:
                        emit(bound_pairs[0], kept)
                else:
                    emit(bound_pairs[0], bound_vals)
        elif node.type == "pair" and node.id not in handled_pairs:
            key = pair_key(src, node)
            val = node.child_by_field_name("value")
            if key is None or val is None:
                continue
            around = containers(src, node)
            if (
                (key in COLOR_KEYS and (around & COLOR_CONTAINERS))
                or (key in MARK_KEYS and (around & MARK_CONTAINERS))
                or (key in BAND_KEYS and (around & BAND_CONTAINERS))
                or (
                    key in LIMIT_KEYS
                    and not (around & (COLOR_CONTAINERS | MARK_CONTAINERS | BAND_CONTAINERS | {"sx", "style"}))
                )
            ):
                emit(node, [val])
        elif node.type == "jsx_attribute":
            elem = node.parent
            nm = elem.child_by_field_name("name") if elem is not None else None
            named = js_named(node)
            if nm is not None and src.text(nm) in REFERENCE_ELEMENTS and len(named) == 2:
                if src.text(named[0]) in REFERENCE_ATTRIBUTES:
                    val = named[1]
                    inner = js_named(val) if val.type == "jsx_expression" else [val]
                    emit(node, inner)
    return found


def _check_literals(
    jsrc: _JsSource, constants: Sequence[Constant], sample: _Sample | None, shape: Shape
) -> list[Finding]:
    src = jsrc.source
    below = jsrc.below()
    found: list[Finding] = []
    flow = _build_plot_data_flow(jsrc, below, shape) if sample is not None else None
    aliases = _literal_aliases(jsrc, below) if sample is not None else {}
    coordinates = not _axes_hidden(jsrc)
    seen_coords: set[int] = set()
    seen_literal_strings: set[int] = set()
    # In a matrix the variable names are the record keys and are data, not columns: reading them from the
    # records is the only way, as Python's matrix files read `df.index`.
    discovery = shape != "matrix"

    for stmt in below:
        if coordinates:
            found.extend(_coordinate_findings_in_stmt(src, stmt, seen_coords))

        for visit in _iter_code_visits(stmt, enter_functions=True):
            node = visit.node

            # Column reads via property or string subscript on a record, plus `data.columns`.
            if node.type in ("member_expression", "subscript_expression") and sample is not None and flow is not None:
                prop = js_property(src, node)
                obj = js_object(node)
                if prop is not None and obj is not None:
                    if prop == "columns" and _expr_is_record_array(jsrc, obj, flow):
                        if node.type == "subscript_expression":
                            idx = node.child_by_field_name("index")
                            if idx is not None:
                                seen_literal_strings.add(js_unwrap(idx).id)
                        if discovery:
                            found.append(
                                Finding(
                                    "column-literal",
                                    first_line(node),
                                    f"discovers columns from `{_snippet(src, node)}` instead of using column constants",
                                    "records have no `.columns` contract when the user's table is substituted",
                                )
                            )
                    elif prop in sample.columns and _expr_is_record(jsrc, obj, flow):
                        if node.type == "subscript_expression":
                            idx = node.child_by_field_name("index")
                            if idx is not None:
                                seen_literal_strings.add(js_unwrap(idx).id)
                        found.append(
                            Finding(
                                "column-literal",
                                first_line(node),
                                f"reads `{_snippet(src, node)}` instead of indexing through the column constant",
                                "a literal field lookup breaks when the user's column has another name",
                            )
                        )

            # Destructuring a record: `({ Quarter }) => ...`, `const { Quarter } = d`.
            elif node.type == "object_pattern" and sample is not None and flow is not None:
                if _object_pattern_reads_record(jsrc, node, flow):
                    for key_name, key_node in _object_pattern_keys(src, node):
                        if key_name in sample.columns:
                            seen_literal_strings.add(key_node.id)
                            found.append(
                                Finding(
                                    "column-literal",
                                    first_line(key_node),
                                    f"destructures `{key_name}` from a record (`{_snippet(src, node)}`)",
                                    "destructuring a literal column key breaks when the user's column has another name",
                                )
                            )

            # `for (const k in row)` column discovery over a record.
            elif node.type == "for_in_statement" and sample is not None and flow is not None:
                is_in = any(not ch.is_named and src.text(ch) == "in" for ch in node.children)
                right = node.child_by_field_name("right")
                if discovery and is_in and right is not None and _expr_is_record(jsrc, right, flow):
                    found.append(
                        Finding(
                            "column-literal",
                            first_line(node),
                            f"iterates record keys with `for (... in {_snippet(src, right)})`",
                            "column discovery from the record replaces the explicit column constants",
                        )
                    )

            # Calls: `Object.keys(row)` / `Object.entries(row)` and `.includes(...)` / `.has(...)` / `.indexOf(...)` comparisons.
            elif node.type == "call_expression" and sample is not None and flow is not None:
                callee = js_callee(src, node) or ""
                args = js_arguments(node)
                if callee in ("Object.keys", "Object.entries") and args and _expr_is_record(jsrc, args[0], flow):
                    if discovery:
                        found.append(
                            Finding(
                                "column-literal",
                                first_line(node),
                                f"discovers record columns with `{_snippet(src, node)}`",
                                "column discovery from the record replaces the explicit column constants",
                            )
                        )
                else:
                    fn = node.child_by_field_name("function")
                    if (
                        fn is not None
                        and len(args) == 1
                        and js_unwrap(fn).type in ("member_expression", "subscript_expression")
                    ):
                        prop = js_property(src, js_unwrap(fn))
                        obj = js_object(js_unwrap(fn))
                        if obj is not None and prop in ("includes", "has", "indexOf"):
                            # Case 1: `["Q1", "Q2"].includes(d[QUARTER])` or `alias.includes(d[QUARTER])`.
                            if (
                                prop in ("includes", "has")
                                and _expr_touches_data(jsrc, args[0], flow)
                                and not _expr_touches_data(jsrc, obj, flow)
                            ):
                                shown = _comparison_literal(jsrc, obj, aliases, first_line(node))
                                if shown is not None:
                                    found.append(
                                        Finding(
                                            "df-comparison",
                                            first_line(node),
                                            f"compares data with the literal {shown}",
                                            f"`{_snippet(src, node)}` selects a sample value",
                                        )
                                    )
                            # Case 2: `quarters.includes("Q3")` or `quarters.indexOf("Q3")`.
                            elif _expr_touches_data(jsrc, obj, flow) and not _expr_touches_data(jsrc, args[0], flow):
                                shown = _comparison_literal(jsrc, args[0], aliases, first_line(node))
                                if shown is not None:
                                    found.append(
                                        Finding(
                                            "df-comparison",
                                            first_line(node),
                                            f"compares data with the literal {shown}",
                                            f"`{_snippet(src, node)}` selects a sample value",
                                        )
                                    )

            # Binary equality comparisons: `d[QUARTER] === "Q3"`, `d[QUARTER] === peak`.
            elif node.type == "binary_expression" and sample is not None and flow is not None:
                op = node.child_by_field_name("operator")
                left = node.child_by_field_name("left")
                right = node.child_by_field_name("right")
                if op is not None and left is not None and right is not None and src.text(op) in _EQUALITY_OPS:
                    lhs_df = _expr_touches_data(jsrc, left, flow)
                    rhs_df = _expr_touches_data(jsrc, right, flow)
                    if lhs_df != rhs_df:
                        other = right if lhs_df else left
                        shown = _comparison_literal(jsrc, other, aliases, first_line(node))
                        if shown is not None:
                            found.append(
                                Finding(
                                    "df-comparison",
                                    first_line(node),
                                    f"compares data with the literal {shown}",
                                    f"`{_snippet(src, node)}` selects a sample value",
                                )
                            )

            # `switch (d[QUARTER]) { case "Q3": ... }`
            elif node.type == "switch_statement" and sample is not None and flow is not None:
                sw_val = node.child_by_field_name("value")
                sw_body = node.child_by_field_name("body")
                if sw_val is not None and sw_body is not None and _expr_touches_data(jsrc, sw_val, flow):
                    for clause in js_named(sw_body):
                        if clause.type != "switch_case":
                            continue
                        cval = clause.child_by_field_name("value")
                        if cval is not None and not _expr_touches_data(jsrc, cval, flow):
                            shown = _comparison_literal(jsrc, cval, aliases, first_line(clause))
                            if shown is not None:
                                found.append(
                                    Finding(
                                        "df-comparison",
                                        first_line(clause),
                                        f"compares data with the literal {shown}",
                                        f"`case {_snippet(src, cval)}:` in `switch {_snippet(src, sw_val)}` selects a sample value",
                                    )
                                )

            # String, template, and JSX text literals: `column-literal`, `sample-literal`, `statistic-text`.
            elif node.type in ("string", "template_string", "jsx_text"):
                if node.id in seen_literal_strings:
                    continue
                if node.type == "jsx_text":
                    raw_jsx = " ".join(src.text(node).split())
                    if raw_jsx and "anyplot.ai" not in raw_jsx and _STATISTIC.search(raw_jsx):
                        found.append(
                            Finding(
                                "statistic-text",
                                first_line(node),
                                f"states the statistic {raw_jsx[:_SNIPPET_CHARS]!r} as text",
                                "a number from the sample typed into a label",
                            )
                        )
                    continue

                text = js_string(src, node)
                if text is None:
                    fragments = "\x00".join(src.text(c) for c in node.children if c.type == "string_fragment")
                    if "anyplot.ai" not in fragments and _STATISTIC.search(fragments):
                        found.append(
                            Finding(
                                "statistic-text",
                                first_line(node),
                                f"states the statistic {_snippet(src, node)!r} as text",
                                "a number from the sample typed into a label",
                            )
                        )
                    continue

                if "anyplot.ai" in text:
                    continue

                if sample is not None and shape != "generated":
                    if text in sample.columns and not _is_exempt_string_context(src, visit, for_column=True):
                        found.append(
                            Finding(
                                "column-literal",
                                first_line(node),
                                f"types the column name {text!r}",
                                f"`{_snippet(src, visit.parent or node)}` repeats a column name below the Data block",
                            )
                        )
                    elif (
                        text in sample.strings
                        and len(text.strip()) >= MIN_SAMPLE_CHARS
                        and text.strip().lower() not in (PROSE_WORDS | STYLE_WORDS)
                        and not _is_exempt_string_context(src, visit, for_column=False)
                        and not (
                            visit.parent is not None
                            and visit.parent.type == "pair"
                            and visit.field == "key"
                            and _PROPERTY_KEY.match(text)
                        )
                    ):
                        found.append(
                            Finding(
                                "sample-literal",
                                first_line(node),
                                f"uses the literal {text!r}, a value the Data block defines",
                                f"`{_snippet(src, visit.parent or node)}` below the Data block",
                            )
                        )

                if _STATISTIC.search(text):
                    found.append(
                        Finding(
                            "statistic-text",
                            first_line(node),
                            f"states the statistic {text!r} as text",
                            "a number from the sample typed into a label",
                        )
                    )

    return found


# rule 5: palette -----------------------------------------------------------------------------


def _tokens_object_bindings(jsrc: _JsSource) -> set[int]:
    """`JsBinding.node.id` of bindings initialized to `window.ANYPLOT_TOKENS`."""
    src = jsrc.source
    ids: set[int] = set()
    changed = True
    while changed:
        changed = False
        for binding in jsrc.bindings:
            if binding.node.id in ids or binding.declaration.type != "variable_declarator":
                continue
            nm = binding.declaration.child_by_field_name("name")
            val = binding.declaration.child_by_field_name("value")
            if nm is None or val is None or nm.type != "identifier":
                continue
            val_u = js_unwrap(val)
            if global_read(src, val_u) == "ANYPLOT_TOKENS":
                ids.add(binding.node.id)
                changed = True
            elif val_u.type == "identifier":
                rb = jsrc.resolve(val_u)
                if rb is not None and rb.node.id in ids:
                    ids.add(binding.node.id)
                    changed = True
    return ids


_PALETTE_KEY = frozenset({"palette"})


def _palette_array_bindings(
    jsrc: _JsSource, token_obj_ids: frozenset[int], typed_ids: frozenset[int], keys: frozenset[str] = _PALETTE_KEY
) -> set[int]:
    """`JsBinding.node.id` of variables holding the palette array (`const p = t.palette`, `const { palette } = t`, `IMPRINT`),
    or with `keys=RAMP_TOKENS` and the ramp-named bindings as `typed_ids`, a token ramp (`const s = t.seqMarks`)."""
    src = jsrc.source
    ids = set(typed_ids)
    changed = True
    while changed:
        changed = False
        for binding in jsrc.bindings:
            if binding.node.id in ids or binding.declaration.type != "variable_declarator":
                continue
            nm = binding.declaration.child_by_field_name("name")
            val = binding.declaration.child_by_field_name("value")
            if nm is None or val is None:
                continue
            val_u = js_unwrap(val)
            if nm.type == "identifier":
                if _is_palette_expr(jsrc, val_u, token_obj_ids, frozenset(ids), keys):
                    ids.add(binding.node.id)
                    changed = True
            elif nm.type == "object_pattern":
                is_tok_source = global_read(src, val_u) == "ANYPLOT_TOKENS" or (
                    val_u.type == "identifier"
                    and (rb := jsrc.resolve(val_u)) is not None
                    and rb.node.id in token_obj_ids
                )
                if is_tok_source:
                    for key_name, key_node in _object_pattern_keys(src, nm):
                        if key_name in keys:
                            if key_node.id == binding.node.id:
                                ids.add(binding.node.id)
                                changed = True
                            elif key_node.parent is not None and key_node.parent.type == "pair_pattern":
                                pv = key_node.parent.child_by_field_name("value")
                                if pv is not None and binding.node.id in {n.id for n in js_pattern_names(src, pv)}:
                                    ids.add(binding.node.id)
                                    changed = True
    return ids


def _is_palette_expr(
    jsrc: _JsSource,
    node: Node,
    token_obj_ids: frozenset[int],
    palette_ids: frozenset[int],
    keys: frozenset[str] = _PALETTE_KEY,
) -> bool:
    """Whether `node` holds the tokens' palette (or, with `keys=RAMP_TOKENS`, a token ramp): a binding of
    `palette_ids`, or the key read on the tokens object (`t.palette`, `window.ANYPLOT_TOKENS.seqMarks`)."""
    src = jsrc.source
    cur = js_unwrap(node)
    if cur.type in ("identifier", "shorthand_property_identifier"):
        b = jsrc.resolve(cur)
        return b is not None and b.node.id in palette_ids
    if cur.type in ("member_expression", "subscript_expression") and js_property(src, cur) in keys:
        obj = js_object(cur)
        if obj is None:
            return False
        obj_u = js_unwrap(obj)
        if global_read(src, obj_u) == "ANYPLOT_TOKENS":
            return True
        if obj_u.type == "identifier":
            rb = jsrc.resolve(obj_u)
            return rb is not None and rb.node.id in token_obj_ids
    return False


def _typed_imprint_palettes(jsrc: _JsSource) -> list[tuple[str, tuple[str, ...], int, int]]:
    """Top-level typed Imprint colour arrays outside `// Data`: `(name, entries, line, binding_node_id)`."""
    src = jsrc.source
    canonical_green = IMPRINT[0].upper()
    block = jsrc.block
    found: list[tuple[str, tuple[str, ...], int, int]] = []

    for stmt in jsrc.top:
        for decl in _head_declarators(stmt):
            nm = decl.child_by_field_name("name")
            val = decl.child_by_field_name("value")
            if nm is None or val is None or nm.type != "identifier":
                continue
            val_u = js_unwrap(val)
            if val_u.type != "array":
                continue
            line = first_line(decl)
            if block is not None and block[0] < line < block[1]:
                continue
            entries = strings_of(src, val_u)
            if entries is None or not all(HEX_COLOR.fullmatch(e) for e in entries):
                continue
            name = src.text(nm)
            if (name in IMPRINT_NAMES) or (
                len(entries) >= 2 and entries[0].upper() == canonical_green and not is_ramp_name(name)
            ):
                found.append((name, entries, line, nm.id))
    return found


def _check_palette(jsrc: _JsSource, color: DataRole | None) -> list[Finding]:
    src = jsrc.source
    found: list[Finding] = []
    canonical = [entry.upper() for entry in IMPRINT]
    role = color.name if color is not None else None

    typed_palettes = _typed_imprint_palettes(jsrc)
    typed_ids = frozenset(bid for _, _, _, bid in typed_palettes)
    for pal_name, entries_raw, pal_line, _ in typed_palettes:
        entries = [e.upper() for e in entries_raw]
        if entries != canonical and color is not None:
            what = (
                f"lists {len(entries)} of 8 positions"
                if entries == canonical[: len(entries)]
                else "lists the Imprint colors out of canonical order"
            )
            found.append(
                Finding("palette", pal_line, f"`{pal_name}` {what}", f"a palette sized to the sample's `{role}` values")
            )

    token_obj_ids = frozenset(_tokens_object_bindings(jsrc))
    palette_ids = frozenset(_palette_array_bindings(jsrc, token_obj_ids, typed_ids))
    ramp_named = frozenset(
        binding.node.id
        for binding in jsrc.bindings
        if binding.declaration.type == "variable_declarator" and is_ramp_name(src.text(binding.node))
    )
    ramp_ids = frozenset(_palette_array_bindings(jsrc, token_obj_ids, ramp_named, RAMP_TOKENS))

    reads_palette = reads_ramp = False
    block = jsrc.block
    for visit in _iter_code_visits(src.root, enter_functions=True):
        node = visit.node
        line = first_line(node)
        in_block = block is not None and block[0] < line < block[1]

        if not in_block and _colours_with(src, visit, palette_ids | ramp_ids):
            if _is_palette_expr(jsrc, node, token_obj_ids, palette_ids):
                reads_palette = True
            elif _is_palette_expr(jsrc, node, token_obj_ids, ramp_ids, RAMP_TOKENS):
                reads_ramp = True

        # `t.palette.slice(0, 3)`: a literal end bound fixes the palette size.
        if node.type == "call_expression":
            fn = node.child_by_field_name("function")
            args = js_arguments(node)
            if fn is not None and js_unwrap(fn).type in ("member_expression", "subscript_expression"):
                fn_u = js_unwrap(fn)
                if js_property(src, fn_u) == "slice":
                    obj = js_object(fn_u)
                    if obj is not None and _is_palette_expr(jsrc, obj, token_obj_ids, palette_ids):
                        if len(args) >= 2 and js_number(src, args[1]) is not None:
                            found.append(
                                Finding(
                                    "palette",
                                    line,
                                    f"slices the palette to a fixed size with `{_snippet(src, node)}`",
                                    "a literal slice sized to the sample's groups",
                                )
                            )

        # `const [a, b, c] = t.palette` or `[a, b] = t.palette`: destructuring multiple fixed positions.
        elif node.type == "variable_declarator":
            nm = node.child_by_field_name("name")
            val = node.child_by_field_name("value")
            if nm is not None and val is not None and js_unwrap(nm).type == "array_pattern":
                if _is_palette_expr(jsrc, val, token_obj_ids, palette_ids):
                    names = js_pattern_names(src, nm)
                    if len(names) >= 2 or len(js_named(js_unwrap(nm))) >= 2:
                        found.append(
                            Finding(
                                "palette",
                                line,
                                f"destructures `{_snippet(src, val)}` into {len(names)} names with `{_snippet(src, node)}`",
                                "fixed names sized to the sample's groups",
                            )
                        )
        elif node.type == "assignment_expression":
            left = node.child_by_field_name("left")
            right = node.child_by_field_name("right")
            if left is not None and right is not None and js_unwrap(left).type == "array_pattern":
                if _is_palette_expr(jsrc, right, token_obj_ids, palette_ids):
                    names = js_pattern_names(src, left)
                    if len(names) >= 2 or len(js_named(js_unwrap(left))) >= 2:
                        found.append(
                            Finding(
                                "palette",
                                line,
                                f"destructures `{_snippet(src, right)}` into {len(names)} names with `{_snippet(src, node)}`",
                                "fixed names sized to the sample's groups",
                            )
                        )

    if color is not None and color.required and not (reads_palette or reads_ramp):
        declared = typed_palettes[0] if typed_palettes else None
        observed, cause = missing_palette_finding(color.name, declared[0] if declared else None)
        found.append(Finding("palette", declared[2] if declared else None, observed, cause))

    return found


def _colours_with(src: Source, visit: Visit, binding_ids: frozenset[int]) -> bool:
    """Whether a palette or ramp expression at `visit` is a use that can colour the marks.

    Not one: a binding's own name, an alias (`const p = t.palette`: the alias's own reads count) and a count
    (`t.palette.length`). The caller checks that the node holds a palette or a ramp at all."""
    node, parent = visit.node, visit.parent
    if node.id in binding_ids:
        return False
    if node.type == "identifier" and not js_is_reference(visit):
        return False
    if parent is None:
        return True
    if parent.type == "variable_declarator" and visit.field == "value":
        name = parent.child_by_field_name("name")
        if name is not None and name.type in ("identifier", "object_pattern"):
            return False
    if parent.type == "member_expression" and visit.field == "object":
        return js_property(src, parent) != "length"
    return True


# report and CLI ------------------------------------------------------------------------------


def _implementations(plots: Path, library: str | None = None) -> list[Path]:
    chosen = (library,) if library is not None else LIBRARIES
    paths: list[Path] = []
    for lib in chosen:
        ext = "tsx" if lib in TSX_LIBRARIES else "js"
        paths.extend(plots.glob(f"*/implementations/javascript/{lib}.{ext}"))
    return sorted(path for path in paths if library_of(path) is not None)


def run_report(plots: Path, library: str | None = None) -> list[tuple[Path, Record]]:
    """Run `check` over every matching JavaScript/TSX implementation under `plots/`."""
    results: list[tuple[Path, Record]] = []
    specs: dict[Path, tuple[str, list[DataRole], Shape]] = {}
    for path in _implementations(plots, library):
        lib = library_of(path)
        if lib is None:
            continue
        spec_path = path.parents[2] / "specification.md"
        if spec_path not in specs:
            specs[spec_path] = spec_context(spec_path)
        spec_id, roles, shape = specs[spec_path]
        results.append(
            (path, check_source(path.read_text(encoding="utf-8"), spec_id, library=lib, roles=roles, shape=shape))
        )
    return results


def format_report(results: Sequence[tuple[Path, Record]]) -> str:
    """Summarize per-library and total pass/fail/excluded counts and per-rule-class findings."""
    by_library: dict[str, Counter[str]] = {}
    classes: dict[str, Counter[str]] = {cls: Counter() for cls in RULE_ORDER}
    spec_shapes: dict[str, Shape] = {}
    for path, record in results:
        lib = record.library if isinstance(record, JsRecord) and record.library else (library_of(path) or path.stem)
        by_library.setdefault(lib, Counter())[record.status] += 1
        for cls in record.classes():
            classes[cls][lib] += 1
        if len(path.parents) >= 3:
            spec_shapes.setdefault(path.parents[2].name, record.shape)
        else:
            spec_shapes.setdefault(str(path), record.shape)

    libraries = [lib for lib in LIBRARIES if lib in by_library]
    out = ["| Library | Files | Pass | Fail | Excluded |", "|---|---|---|---|---|"]
    totals: Counter[str] = Counter()
    for lib in libraries:
        counts = by_library[lib]
        total = sum(counts.values())
        totals.update(counts)
        out.append(f"| {lib} | {total} | {counts['pass']} | {counts['fail']} | {counts['excluded']} |")
    out.append(f"| **all** | {sum(totals.values())} | {totals['pass']} | {totals['fail']} | {totals['excluded']} |")

    out += ["", "Files with a finding, per rule class:", ""]
    lib_headers = (" | ".join(libraries) + " | ") if libraries else ""
    out.append(f"| Rule | Class | {lib_headers}All |")
    out.append("|---|---|" + "---|" * len(libraries) + "---|")
    for cls in RULE_ORDER:
        rule = RULE_CLASSES[cls]
        label = f"{cls} (advisory)" if rule.advisory else cls
        cells = [str(classes[cls][lib]) for lib in libraries]
        mid = (" | ".join(cells) + " | ") if cells else ""
        out.append(f"| {rule.rule} | {label} | {mid}{sum(classes[cls].values())} |")
    if spec_shapes:
        shapes = Counter(spec_shapes.values())
        out += ["", "Specs per shape: " + ", ".join(f"{k} {v}" for k, v in sorted(shapes.items()))]
    return "\n".join(out)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point supporting `check` and `report`."""
    parser = argparse.ArgumentParser(
        prog="python -m agents.anyplot.code.profiles.javascript.form",
        description="Check JavaScript and TSX implementations against the adaptable-code rules.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    check_cmd = sub.add_parser("check", help="check one implementation file")
    check_cmd.add_argument("source", type=Path)
    check_cmd.add_argument("--spec", type=Path, default=None, help="specification.md (default: the catalogue's)")
    check_cmd.add_argument("--spec-id", default=None)
    check_cmd.add_argument("--out", type=Path, default=None, help="write the record as JSON here")

    report_cmd = sub.add_parser("report", help="check every JavaScript implementation under plots/")
    report_cmd.add_argument("plots", type=Path)
    report_cmd.add_argument("--library", default=None, choices=LIBRARIES)
    report_cmd.add_argument("--sample", type=int, default=0, help="print N random findings per rule class")
    report_cmd.add_argument("--seed", type=int, default=1)
    report_cmd.add_argument("--json", action="store_true", help="print every record as JSON lines")
    args = parser.parse_args(argv)

    if args.command == "check":
        try:
            record = check(args.source, args.spec, spec_id=args.spec_id)
        except (OSError, ValueError) as exc:
            print(f"::error::adaptability check cannot read its input: {exc}")
            return 2
        payload = json.dumps(record.to_dict(), ensure_ascii=False)
        if args.out is not None:
            try:
                args.out.write_text(payload + "\n", encoding="utf-8")
            except OSError as exc:
                print(f"::error::adaptability check cannot write --out: {exc}")
                return 2
        print(payload)
        for line in record.defect_lines():
            print(line)
        return 1 if record.status == "fail" else 0

    if not args.plots.is_dir():
        print(f"::error::adaptability report directory not found: {args.plots}")
        return 2
    try:
        results = run_report(args.plots, args.library)
    except OSError as exc:
        print(f"::error::adaptability report cannot read its input: {exc}")
        return 2
    if args.json:
        for path, record in results:
            lib = record.library if isinstance(record, JsRecord) and record.library else (library_of(path) or path.stem)
            print(json.dumps({"file": str(path), "library": lib, **record.to_dict()}, ensure_ascii=False))
        return 0
    print(format_report(results))
    if args.sample:
        root = args.plots.resolve().parent
        resolved = [(path.resolve(), record) for path, record in results]
        for cls, lines in sample_findings(resolved, args.sample, args.seed, root).items():
            print(f"\n## {cls} ({len(lines)} sampled)\n")
            for line in lines:
                print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
