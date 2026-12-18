"""Static adaptable-code form checker for Julia (Makie) implementations.

The Julia counterpart of `core/adaptability.py` and `agents/anyplot/code/profiles/r/form.py`,
built over tree-sitter (`treesitter.py`) and `core.spec_roles` so Python, R and Julia share
`Record`, `Finding`, `RULE_CLASSES`, and the JSON/report format without adding tree-sitter or
`agents/` imports to `core/`.

The convention (`prompts/adaptable-code.md`, `prompts/library/makie.md`) expects:

1. Layout (`layout`): exactly one block between column-0 `# Data` and `# Plot` strict markers
   (`core.adaptability.DATA_MARKER`, `PLOT_MARKER`), closing at the first `# Plot` after
   `# Data`, ending in a top-level statement that binds `df` (`df = ...`, a store into `df`, or
   an in-place call on it such as `sort!(df, QUARTER)`; skipped for the `generated` shape),
   with no Makie figure, layout, plotting or save call inside the block or run at the top level
   above it (function bodies and the theme setup calls `set_theme!` and `update_theme!` above
   the block excepted; a qualified call counts only under a Makie module, and a function the
   file defines itself shadows Makie's name), and no theme token (`THEME`, a name derived from
   it, or a head name holding a colour) read inside the block; files with syntax problems also
   fail here.
2. Columns (`columns`): for `table` and `network` specs, every required non-computed
   column-valued role has one string constant (a vector of strings for variadic roles) above
   `# Data`, `const` or plain, with `# role: <role>`; no `# role:` comment names an unknown or
   malformed role (`# role: extra` is allowed).
3. Interface (`interface`): below `# Plot` (skipped for `generated`), no top-level name the
   Data block binds other than `df` (and `nodes` for `network`) is read before every path
   rebinds it, including functions defined in the block. Bodies of top-level `for`, `while`,
   `let`, `try`, `do` blocks, comprehensions, generators and functions are local scopes and do
   not leak unless declared `global`. Keyword names, named-tuple field names, struct field names
   and property names after `.` are not variable reads. A function's body is checked against the
   bindings where the function is defined, not where it is called: a known limit, because a
   global that the plot code rebinds between the definition and the call still counts as a read.
4. Literals below `# Plot`:
   - `column-literal`: a column name of the sample written below `# Plot` instead of its
     constant—a string or Symbol in a column position (`df[!, "Quarter"]`, `df[!, :Quarter]`,
     DataFrames column selectors), a property (`df.Quarter`, `row.Quarter`), or any other string
     equal to a column name, except a style keyword's value and the `save` call
     (`xlabel = "Quarter"`, `Legend(..., "Quarter")`, `Dict("Quarter" => ...)`);
   - `df-comparison`: `df`, a name derived from `df`, a column of `df` or a row of `eachrow(df)`
     compared with a non-exempt literal (`==`, `!=`, `.==`, `.!=`, `===`, `!==`, `.===`, `.!==`,
     `in`, `∈`, `∉`, `.∈`, `.∉`, `isequal`, and 1-argument partial forms `==("Q3")`,
     `in(("Q1", "Q2"))`), including through a single-assigned literal alias;
   - advisory (`sample-literal`, `statistic-text`, `data-coordinate`): sample values, literal
     statistics, and literal data coordinates derived cheaply from `coupling.py`.
5. Palette (`palette`): when the spec has a required colour-driving role, the code reads the
   `IMPRINT` vector or an Imprint ramp (`core.adaptability.is_ramp_name`: `ANYPLOT_SEQ_MARKS`,
   `IMPRINT_SEQ_MARKS`); a vector declared and never read is no use. A declared palette lists all
   eight entries in canonical order (`core.palette.IMPRINT`), as `colorant"..."` or plain hex
   strings; across any spec, no literal
   slice (`IMPRINT_PALETTE[1:3]`, `IMPRINT_PALETTE[[1, 3]]`, `first(IMPRINT_PALETTE, 3)`) or
   multi-name destructuring (`a, b, c = IMPRINT_PALETTE`). Single literal positions
   (`IMPRINT_PALETTE[1]`, `IMPRINT_PALETTE[5]`), dynamic slices (`IMPRINT_PALETTE[1:n]`) and
   ranges that stop at `end` (`IMPRINT_PALETTE[2:end]`) pass.

`count-literal` and `constants` remain unimplemented here and do not affect `status`.

Usage as CLI::

    python -m agents.anyplot.code.profiles.julia.form check plots/area-basic/implementations/julia/makie.jl
    python -m agents.anyplot.code.profiles.julia.form report plots/ [--json] [--sample 10]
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
    CONSTANTS_MARKER,
    CRITICAL_VALUES,
    DATA_MARKER,
    EXTRA_ROLE,
    FIXED_DOMAINS,
    MIN_SAMPLE_CHARS,
    NEUTRAL_VALUES,
    PADDING,
    PLOT_MARKER,
    PROSE_WORDS,
    ROLE_COMMENT,
    ROLE_NAME,
    RULE_CLASSES,
    RULE_ORDER,
    STYLE_KEYWORDS,
    STYLE_WORDS,
    Finding,
    Record,
    alias_closure,
    is_ramp_name,
    missing_palette_finding,
    sample_findings,
    spec_context,
)
from core.palette import IMPRINT
from core.spec_roles import DataRole, Shape, color_role, is_structure_role, mark_computed, spec_shape

from ...treesitter import (
    JL_ASSIGNMENTS,
    JlAssignment,
    Source,
    Visit,
    column,
    comments,
    first_line,
    jl_argument,
    jl_arguments,
    jl_assignment,
    jl_callee,
    jl_macro_string,
    jl_named,
    jl_number,
    jl_parameters,
    jl_string,
    jl_unwrap,
    last_line,
    statements,
    syntax_problems,
    visits,
    walk,
)
from .coupling import ANNOTATION_CALLS, COLOR_KEYWORDS, DATE_CALLS, LIMIT_CALLS, LIMIT_KEYWORDS, RANGE_CALLS, base_name
from .regions import (
    BINDING_WRAPPERS,
    CONSTANT_NAMES,
    HEX_COLOR,
    IMPRINT_NAMES,
    SAVE_NAMES,
    Regions,
    find_regions,
    strings_of,
)


LIBRARY = "makie"
JULIA_CHECKER_VERSION = 2
"""Stamped into every Julia record instead of the Python or R checker's version, so each evolves apart; bump it when
a Julia rule changes what a file gets. Version 2: rule 5 accepts a ramp read and needs the palette read."""
REPO_ROOT = Path(__file__).resolve().parents[5]
PLOTS_DIR = REPO_ROOT / "plots"

_SNIPPET_CHARS = 60
_STATISTIC = re.compile(r"(?<![\w.])(?:r|R|R²|R\^2|ρ|τ|p|n|μ|σ)\s*(?:=|≈|~|<|>|≤|≥)\s*[-−+]?\.?\d")
_DATE_TEXT = re.compile(r"^\d{4}-\d{2}(?:-\d{2})?(?:[ T]\d{2}:\d{2}(?::\d{2})?)?$")
_PROPERTY_KEY = re.compile(r"^[a-z_][a-z0-9_]*$")
_INDEX_BOUNDS = CONSTANT_NAMES | frozenset(
    {"begin", "end", "im", "undef", "Inf16", "Inf32", "Inf64", "NaN16", "NaN32", "NaN64"}
)

THEME_SETUP_CALLS = frozenset({"set_theme!", "update_theme!"})
"""Library theme setup calls allowed at the top level above `# Data`, banned inside `# Data`."""

MAKIE_LAYOUT_CALLS = frozenset(
    {
        "Figure",
        "Axis",
        "Axis3",
        "PolarAxis",
        "LScene",
        "Scene",
        "Legend",
        "Colorbar",
        "Label",
        "GridLayout",
        "Box",
        "save",
        "display",
        "axislegend",
        "LineElement",
        "MarkerElement",
        "PolyElement",
        "colsize!",
        "rowsize!",
        "colgap!",
        "rowgap!",
        "resize_to_layout!",
        "hidedecorations!",
        "hidespines!",
        "hidexdecorations!",
        "hideydecorations!",
        "hidezdecorations!",
        "xlims!",
        "ylims!",
        "zlims!",
        "limits!",
        "linkxaxes!",
        "linkyaxes!",
        "linkaxes!",
        "translate!",
        "rotate!",
        "scale!",
        "with_theme",
    }
)
"""Makie figure, axis, layout, legend, scene-transform and output calls."""

MAKIE_PLOT_STEMS = frozenset(
    {
        # Observed across the 325 catalogue Makie files
        "arc",
        "arrows",
        "arrows2d",
        "band",
        "barplot",
        "boxplot",
        "bracket",
        "contour",
        "contour3d",
        "contourf",
        "density",
        "errorbars",
        "heatmap",
        "hexbin",
        "hist",
        "hlines",
        "hspan",
        "image",
        "lines",
        "linesegments",
        "meshscatter",
        "pie",
        "plot",
        "poly",
        "rangebars",
        "scatter",
        "scatterlines",
        "series",
        "stairs",
        "stem",
        "stephist",
        "streamplot",
        "surface",
        "text",
        "violin",
        "vlines",
        "voronoiplot",
        "vspan",
        "wireframe",
        # Additional Makie 0.24 plotting recipes
        "ablines",
        "annotation",
        "arrows3d",
        "beeswarm",
        "crossbar",
        "datashader",
        "ecdfplot",
        "mesh",
        "qqnorm",
        "qqplot",
        "rainclouds",
        "spy",
        "tooltip",
        "tricontourf",
        "triplot",
        "volume",
        "volumeslices",
        "voxels",
        "waterfall",
    }
)
"""Makie plotting recipe stems; both `<stem>` and `<stem>!` are plotting calls."""

MAKIE_PLOT_CALLS = MAKIE_PLOT_STEMS | frozenset(f"{stem}!" for stem in MAKIE_PLOT_STEMS)

MAKIE_MODULES = frozenset({"Makie", "CairoMakie", "GLMakie", "WGLMakie"})
"""A qualified call is Makie's only under one of these modules: `GeometryBasics.mesh` builds a mesh and
`LinearAlgebra.rotate!` rotates vectors, although their base names are Makie plotting and layout calls."""

COLOR_CONSTRUCTORS = frozenset(
    {"RGB", "RGBA", "RGBf", "RGBAf", "HSL", "HSLA", "HSV", "HSVA", "LCHab", "Lab", "Gray", "cgrad"}
)
"""Colour and colormap constructors whose head bindings act as theme/colour tokens."""

_BINARY_COMPARISON_OPS = frozenset(
    {"==", "!=", "≠", ".==", ".!=", ".≠", "===", "!==", ".===", ".!==", "in", "∈", "∉", ".∈", ".∉"}
)
_CALL_COMPARISON_OPS = frozenset({"==", "!=", "≠", "===", "!==", "isequal", "in", "∈", "∉"})
_PALETTE_SLICE_CALLS = frozenset({"first", "last", "view", "getindex"})
_NON_DATA_SPACES = frozenset({"relative", "pixel", "clip"})

FRAME_BUILDERS = frozenset({"DataFrame"})
FRAME_COMBINERS = frozenset(
    {"vcat", "hcat", "innerjoin", "leftjoin", "rightjoin", "outerjoin", "semijoin", "antijoin", "crossjoin"}
)
DATAFRAMES_TABLE_VERBS = frozenset(
    {
        "groupby",
        "combine",
        "select",
        "select!",
        "transform",
        "transform!",
        "subset",
        "subset!",
        "unstack",
        "stack",
        "rename",
        "rename!",
        "dropmissing",
        "dropmissing!",
        "disallowmissing",
        "disallowmissing!",
        "allowmissing",
        "allowmissing!",
        "completecases",
        "nonunique",
    }
)
"""Functions whose first positional argument is always a table/GroupedDataFrame and remaining positional args select columns."""

FRAME_CONDITIONED_VERBS = frozenset({"sort", "sort!", "unique", "unique!"})
"""Base/DataFrames functions whose second positional argument selects columns only when the first argument is a frame."""

ROW_ITER_CALLS = frozenset({"eachrow"})
ROW_PREDICATE_CALLS = frozenset({"filter", "filter!"})

JULIA_STYLE_KEYWORDS = STYLE_KEYWORDS | frozenset(
    {
        "direction",
        "space",
        "justification",
        "halign",
        "valign",
        "tellwidth",
        "tellheight",
        "spinewidth",
        "xtickalign",
        "ytickalign",
        "xscale",
        "yscale",
        "px_per_unit",
    }
)


@dataclass(frozen=True)
class Constant:
    name: str
    role: str
    value: Node
    line: int


_Constant = Constant


@dataclass
class _Sample:
    columns: set[str]
    strings: set[str]


@dataclass
class _JuliaSource:
    source: Source
    regions: Regions
    top: list[Node]
    markers: dict[str, list[int]]
    block: tuple[int, int] | None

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


def check(path: Path | str, spec_path: Path | str | None = None, *, spec_id: str | None = None) -> Record:
    """Check one Julia catalogue file; the spec defaults to `plots/<spec>/specification.md` next to it."""
    impl_path = Path(path)
    resolved_spec = Path(spec_path) if spec_path is not None else impl_path.parents[2] / "specification.md"
    resolved_id, roles, shape = spec_context(resolved_spec, spec_id)
    return check_source(impl_path.read_text(encoding="utf-8"), resolved_id, roles=roles, shape=shape)


def check_source(
    source: str, spec_id: str, *, roles: Sequence[DataRole] | None = None, shape: Shape | None = None
) -> Record:
    """Check a Julia implementation source string against `spec_id`'s roles and data shape."""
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

    color = color_role(resolved_roles)
    record = Record(
        shape=resolved_shape,
        color_role=color.name if color else None,
        block=None,
        constants={},
        version=JULIA_CHECKER_VERSION,
    )
    if resolved_shape == "excluded":
        return record

    src = Source(source, "julia")
    problems = syntax_problems(src.tree, limit=1)
    if problems:
        record.findings.append(Finding("layout", problems[0].line, "does not parse", problems[0].message()))
        return record

    jsrc = _build_source(src)
    record.block = jsrc.block
    constants = column_constants(src)
    record.constants = {constant.role: constant.name for constant in constants if constant.role != EXTRA_ROLE}

    record.findings.extend(_check_layout(jsrc, resolved_shape))
    record.findings.extend(_check_columns(jsrc, constants, resolved_roles, resolved_shape))
    sample = _extract_sample(jsrc, constants) if jsrc.block is not None else None
    if sample is not None and resolved_shape != "generated":
        record.findings.extend(_check_interface(jsrc, resolved_shape))
    record.findings.extend(_check_literals(jsrc, constants, sample, resolved_shape))
    record.findings.extend(_check_palette(jsrc, color))
    return record


def _build_source(src: Source) -> _JuliaSource:
    markers: dict[str, list[int]] = {"data": [], "plot": [], "constants": []}
    for node in src.root.children:
        if node.type != "line_comment" or column(node) != 0:
            continue
        text = src.text(node)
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
    return _JuliaSource(source=src, regions=find_regions(src), top=statements(src.root), markers=markers, block=block)


def _snippet(src: Source, node: Node) -> str:
    text = " ".join(src.text(node).split())
    return text if len(text) <= _SNIPPET_CHARS else text[: _SNIPPET_CHARS - 1] + "…"


def _unwrap_binding_stmt(node: Node) -> Node:
    """Unwrap `const ...` or `global ...` or `local ...` when it wraps a single inner expression."""
    if node.type in BINDING_WRAPPERS or node.type == "local_statement":
        named = jl_named(node)
        if len(named) == 1:
            return named[0]
    return node


def _top_jl_assignment(src: Source, stmt: Node) -> JlAssignment | None:
    return jl_assignment(src, _unwrap_binding_stmt(stmt))


def _symbol_name(src: Source, node: Node) -> str | None:
    """Name of a `:sym` quote expression or `Symbol("sym")` call, else None."""
    node = jl_unwrap(node)
    if node.type == "quote_expression":
        named = jl_named(node)
        if len(named) == 1 and named[0].type == "identifier":
            return src.text(named[0])
        return None
    if node.type == "call_expression" and jl_callee(src, node) == "Symbol":
        args = [a for a in jl_arguments(src, node) if a.position is not None and not a.splat]
        if len(args) == 1:
            return jl_string(src, jl_unwrap(args[0].value))
    return None


def _pair_parts(src: Source, node: Node) -> tuple[Node, Node] | None:
    """`(lhs, rhs)` of a `lhs => rhs` binary expression, else None."""
    node = jl_unwrap(node)
    if node.type != "binary_expression":
        return None
    named = jl_named(node)
    if len(named) == 3 and named[1].type == "operator" and src.text(named[1]) == "=>":
        return named[0], named[2]
    return None


def _binary_parts(src: Source, node: Node) -> tuple[Node, str, Node] | None:
    """`(lhs, op_text, rhs)` of a 3-part `binary_expression`, else None."""
    if node.type != "binary_expression":
        return None
    named = jl_named(node)
    if len(named) == 3 and named[1].type == "operator":
        return named[0], src.text(named[1]), named[2]
    return None


def _target_ident_ids(src: Source, target: Node) -> set[int]:
    """Node IDs of bound identifier leaves in a destructuring/typed assignment or loop target."""
    ids: set[int] = set()
    stack = [target]
    while stack:
        cur = jl_unwrap(stack.pop())
        if cur.type == "identifier":
            ids.add(cur.id)
        elif cur.type == "typed_expression":
            named = jl_named(cur)
            if named and not src.text(cur).startswith("::"):
                stack.append(named[0])
        elif cur.type in ("open_tuple", "tuple_expression"):
            for item in jl_named(cur):
                if item.type != "assignment":
                    stack.append(item)
        elif cur.type == "splat_expression":
            named = jl_named(cur)
            if named:
                stack.append(named[0])
    return ids


def _target_names(src: Source, target: Node) -> list[str]:
    """Bound variable names in a destructuring/typed target."""
    names: list[str] = []
    stack = [target]
    while stack:
        cur = jl_unwrap(stack.pop())
        if cur.type == "identifier":
            names.append(src.text(cur))
        elif cur.type == "typed_expression":
            named = jl_named(cur)
            if named and not src.text(cur).startswith("::"):
                stack.append(named[0])
        elif cur.type in ("open_tuple", "tuple_expression"):
            for item in reversed(jl_named(cur)):
                if item.type != "assignment":
                    stack.append(item)
        elif cur.type == "splat_expression":
            named = jl_named(cur)
            if named:
                stack.append(named[0])
    return names


def _in_uninterpolated_quote(node: Node) -> bool:
    cur = node.parent
    while cur is not None:
        if cur.type == "interpolation_expression":
            return False
        if cur.type == "quote_expression":
            return True
        cur = cur.parent
    return False


def _is_signature_binding(src: Source, node: Node) -> bool:
    """Whether `node` is a function/parameter/macro/type/import binding site rather than an evaluated lookup."""
    parent = node.parent
    if parent is None:
        return True
    ptype = parent.type
    if ptype in (
        "using_statement",
        "import_statement",
        "selected_import",
        "import_alias",
        "import_path",
        "macro_identifier",
        "type_head",
        "module_definition",
        "macro_definition",
    ):
        return True
    if ptype in ("prefixed_string_literal", "prefixed_command_literal"):
        return True
    if ptype in ("local_statement", "global_statement"):
        return True
    if ptype == "catch_clause":
        named = jl_named(parent)
        return bool(named) and named[0].id == node.id

    # Walk up to check if `node` sits in the bound target of an assignment, for_binding, or parameter list.
    cur: Node | None = node
    while cur is not None and cur.parent is not None:
        anc = cur.parent
        atype = anc.type
        if atype == "assignment":
            grand = anc.parent
            if grand is not None and grand.type in ("argument_list", "tuple_expression", "macro_argument_list"):
                named = jl_named(anc)
                return bool(named) and cur.id == named[0].id
            asg = jl_assignment(src, anc)
            if asg is not None:
                if asg.function:
                    if cur.id == asg.target.id:
                        # Inside `f(a, b = d) = body`, `f` and parameter names are bindings; defaults `d` are reads.
                        return _in_param_name_or_callee(src, node, asg.target)
                    return False
                if not asg.mutation and cur.id == asg.target.id:
                    return node.id in _target_ident_ids(src, asg.target)
            return False
        if atype == "for_binding":
            named = jl_named(anc)
            if named and cur.id == named[0].id:
                return node.id in _target_ident_ids(src, named[0])
            return False
        if atype == "signature" and anc.parent is not None and anc.parent.type == "function_definition":
            return _in_param_name_or_callee(src, node, anc)
        if atype == "arrow_function_expression":
            named = jl_named(anc)
            if named and cur.id == named[0].id:
                param_ids = {p_node.id for _, p_node in jl_parameters(src, anc)}
                return node.id in param_ids
            return False
        if atype == "do_clause":
            if cur.type != "block":
                param_ids = {p_node.id for _, p_node in jl_parameters(src, anc)}
                return node.id in param_ids
            return False
        if atype == "let_statement":
            named = jl_named(anc)
            if named and cur.type != "block" and cur.type == "identifier":
                return True
        if atype in ("block", "compound_statement", "call_expression", "broadcast_call_expression"):
            # Stop climbing once we cross an expression boundary that isn't part of a target or signature.
            if atype in ("call_expression", "broadcast_call_expression"):
                sig_anc = anc.parent
                if sig_anc is None or sig_anc.type not in (
                    "signature",
                    "where_expression",
                    "typed_expression",
                    "assignment",
                ):
                    return False
            else:
                return False
        cur = anc
    return False


def _in_param_name_or_callee(src: Source, ident: Node, sig_root: Node) -> bool:
    """Inside a function signature `f(a::T, b = default; kw = kw_default)`, return True for `f`, `a`, `b`, `kw`."""
    param_ids = {
        p_node.id
        for _, p_node in jl_parameters(
            src,
            sig_root.parent
            if sig_root.type == "signature" and sig_root.parent is not None
            else (
                sig_root.parent if sig_root.parent is not None and sig_root.parent.type in JL_ASSIGNMENTS else sig_root
            ),
        )
    }
    if ident.id in param_ids:
        return True
    # Check the function callee identifier itself (`foo` in `function foo(...)` or `foo(...) = ...`).
    head = sig_root
    if head.type == "signature":
        named = jl_named(head)
        head = named[0] if named else head
    while head.type in ("where_expression", "typed_expression"):
        inner = jl_named(head)
        if not inner:
            break
        head = inner[0]
    if head.type == "call_expression" and head.children:
        fn_node = head.children[0]
        if fn_node.type == "identifier" and fn_node.id == ident.id:
            return True
    return False


def jl_is_lookup(src: Source, visit: Visit) -> bool:
    """Whether `visit.node` is an identifier variable/function lookup."""
    node, parent = visit.node, visit.parent
    if node.type != "identifier" or parent is None:
        return False
    name = src.text(node)
    if name in _INDEX_BOUNDS:
        return False
    if parent.type == "field_expression":
        named = jl_named(parent)
        if len(named) == 2 and named[1].id == node.id:
            return False
    if _in_uninterpolated_quote(node):
        return False
    return not _is_signature_binding(src, node)


def _lookup_ident_nodes(src: Source, node: Node) -> list[Node]:
    unwrapped = jl_unwrap(node)
    if unwrapped.type == "identifier":
        return [] if src.text(unwrapped) in _INDEX_BOUNDS else [unwrapped]
    return [visit.node for visit in visits(node) if visit.node.id != node.id and jl_is_lookup(src, visit)]


def _lookup_names_in(src: Source, node: Node) -> set[str]:
    return {src.text(ident) for ident in _lookup_ident_nodes(src, node)}


# rule 1: layout ------------------------------------------------------------------------------


def _is_banned_plot_call(
    src: Source,
    node: Node,
    *,
    inside_block: bool,
    own: frozenset[str] = frozenset(),
    modules: frozenset[str] = MAKIE_MODULES,
) -> str | None:
    """The callee of `node` when it is a Makie figure, layout, plotting or save call, else None.

    `own` holds the functions the file defines itself: a top-level `density(v) = ...` shadows Makie's `density`, so
    calling it plots nothing. `modules` holds Makie's module names with the file's aliases for them."""
    if node.type not in ("call_expression", "broadcast_call_expression"):
        return None
    callee = jl_callee(src, node)
    if callee is None:
        return None
    if callee in SAVE_NAMES:
        return callee
    if "." in callee:
        if callee.split(".", 1)[0] not in modules:
            return None
    elif callee in own:
        return None
    base = base_name(callee)
    if base in MAKIE_LAYOUT_CALLS or base in MAKIE_PLOT_CALLS:
        return callee
    if inside_block and (base in THEME_SETUP_CALLS or base == "Theme"):
        return callee
    return None


def _definition_head(src: Source, node: Node) -> Node | None:
    """The call that names a function in its definition (`f(x)` in `f(x) = ...` and `function f(x)::T ... end`)."""
    head: Node | None = None
    if node.type == "function_definition":
        signature = next((child for child in node.named_children if child.type == "signature"), None)
        named = jl_named(signature) if signature is not None else []
        head = named[0] if named else None
    elif node.type in JL_ASSIGNMENTS:
        asg = jl_assignment(src, node)
        head = asg.target if asg is not None and asg.function else None
    while head is not None and head.type in ("typed_expression", "where_expression"):
        named = jl_named(head)
        head = named[0] if named else None
    return head if head is not None and head.type == "call_expression" else None


def _own_functions(jsrc: _JuliaSource) -> frozenset[str]:
    """Unqualified names of the functions the file defines at its top level; `function Makie.plot!(...)` adds a
    method to Makie's function and shadows nothing."""
    names: set[str] = set()
    for stmt in jsrc.top:
        head = _definition_head(jsrc.source, _unwrap_binding_stmt(stmt))
        name = jl_callee(jsrc.source, head) if head is not None else None
        if name is not None and "." not in name:
            names.add(name)
    return frozenset(names)


def _makie_modules(jsrc: _JuliaSource) -> frozenset[str]:
    """`MAKIE_MODULES` with the file's top-level aliases for them (`import Makie as M`, `const M = CairoMakie`)."""
    src = jsrc.source
    aliases: set[str] = set()
    for stmt in jsrc.top:
        if stmt.type == "import_statement":
            for alias in (child for child in jl_named(stmt) if child.type == "import_alias"):
                named = jl_named(alias)
                if len(named) == 2 and src.text(named[0]) in MAKIE_MODULES:
                    aliases.add(src.text(named[1]))
            continue
        asg = _top_jl_assignment(src, stmt)
        if asg is not None and asg.operator == "=" and len(asg.names) == 1 and not asg.mutation:
            value = jl_unwrap(asg.value)
            if value.type == "identifier" and src.text(value) in MAKIE_MODULES:
                aliases.add(asg.names[0])
    return MAKIE_MODULES | aliases


def _is_function_node(src: Source, node: Node) -> bool:
    if node.type in ("function_definition", "arrow_function_expression", "macro_definition"):
        return True
    if node.type in JL_ASSIGNMENTS:
        asg = jl_assignment(src, node)
        return asg is not None and asg.function
    return False


def _head_plot_call(
    src: Source, stmt: Node, own: frozenset[str] = frozenset(), modules: frozenset[str] = MAKIE_MODULES
) -> tuple[Node, str] | None:
    """First banned plotting/layout/figure/save call executed at top level in `stmt`, or None."""
    stack = [stmt]
    while stack:
        node = stack.pop()
        if _is_function_node(src, node):
            continue
        if node.type in ("call_expression", "broadcast_call_expression"):
            callee = jl_callee(src, node)
            if base_name(callee) in THEME_SETUP_CALLS:
                continue
            banned = _is_banned_plot_call(src, node, inside_block=False, own=own, modules=modules)
            if banned is not None:
                return node, banned
        stack.extend(reversed(node.children))
    return None


def _holds_color_value(src: Source, expr: Node) -> bool:
    stack = [expr]
    while stack:
        node = jl_unwrap(stack.pop())
        if _is_function_node(src, node):
            continue
        if node.type == "prefixed_string_literal":
            macro = jl_macro_string(src, node)
            if macro is not None and macro[0] == "colorant":
                return True
        elif node.type == "string_literal":
            text = jl_string(src, node)
            if text is not None and HEX_COLOR.fullmatch(text) is not None:
                return True
        elif node.type in ("call_expression", "broadcast_call_expression"):
            if base_name(jl_callee(src, node)) in COLOR_CONSTRUCTORS:
                return True
        stack.extend(node.children)
    return False


def _theme_tokens(jsrc: _JuliaSource) -> set[str]:
    """`THEME`, names derived from it in the head, and head names holding a colour (palettes, `BRAND`, `colorant"..."`)."""
    src = jsrc.source
    data = jsrc.markers["data"]
    start = data[0] if data else 0
    # `find_regions` reads every top-level statement; a colour vector inside the block is data (a swatch column),
    # so only the head's palettes and tokens count, as in Python's `_theme_tokens`.
    regions = jsrc.regions
    imprint = regions.imprint
    tokens = (
        {"THEME"}
        | {token.name for token in regions.theme_tokens if token.span.first_line < start}
        | {pal.name for pal in regions.palettes if pal.span.first_line < start}
        | ({imprint.name} if imprint is not None and imprint.span.first_line < start else set())
    )
    changed = True
    while changed:
        changed = False
        for stmt in jsrc.head():
            asg = _top_jl_assignment(src, stmt)
            if asg is None or asg.function or asg.mutation or not asg.names:
                continue
            names = set(asg.names)
            if names <= tokens:
                continue
            if _holds_color_value(src, asg.value) or (_lookup_names_in(src, asg.value) & tokens):
                tokens |= names
                changed = True
    return tokens


def _binds_df(src: Source, stmt: Node) -> bool:
    """`df = ...`, a store into df (`df[!, "x"] = ...`, `df[!, X] .= ...`), or an in-place call on df
    (`sort!(df, QUARTER)`, `transform!(df, ...)`), as Python's `_binds_df` accepts `df.sort_values(..., inplace=True)`."""
    asg = _top_jl_assignment(src, stmt)
    if asg is not None:
        return not asg.function and "df" in asg.names
    call = jl_unwrap(_unwrap_binding_stmt(stmt))
    if call.type != "call_expression" or not (jl_callee(src, call) or "").endswith("!"):
        return False
    first = next((arg for arg in jl_arguments(src, call) if arg.position == 0 and not arg.splat), None)
    if first is None:
        return False
    target = jl_unwrap(first.value)
    return target.type == "identifier" and src.text(target) == "df"


def _check_layout(jsrc: _JuliaSource, shape: Shape) -> list[Finding]:
    src = jsrc.source
    found: list[Finding] = []
    data = jsrc.markers["data"]

    if not data:
        found.append(
            Finding(
                "layout",
                None,
                "the file has no column-0 # Data marker",
                "the data generation is not marked as one block",
            )
        )
    elif jsrc.block is None:
        found.append(
            Finding(
                "layout",
                data[0],
                "opens the Data block with no column-0 # Plot marker after it",
                "the plot code is not separated from the data generation",
            )
        )
    if len(data) > 1:
        found.append(
            Finding(
                "layout",
                data[1],
                f"opens a second # Data block ({len(data)} markers)",
                "the data generation is split over several blocks",
            )
        )

    own = _own_functions(jsrc)
    modules = _makie_modules(jsrc)
    for stmt in jsrc.head():
        head_call = _head_plot_call(src, stmt, own, modules)
        if head_call is not None:
            call_node, call_name = head_call
            found.append(
                Finding(
                    "layout",
                    first_line(call_node),
                    f"calls `{call_name}` above the Data block",
                    "plot code above the data generation",
                )
            )

    if jsrc.block is None:
        return found

    body = jsrc.block_body()
    if not body:
        found.append(Finding("layout", jsrc.block[0], "opens an empty Data block", "nothing between the markers"))
        return found

    tokens = _theme_tokens(jsrc)
    for stmt in body:
        # The call that names a function in its own definition calls nothing.
        heads = {head.id for visit in visits(stmt) if (head := _definition_head(src, visit.node)) is not None}
        for visit in visits(stmt):
            node = visit.node
            callee = (
                None
                if node.id in heads
                else _is_banned_plot_call(src, node, inside_block=True, own=own, modules=modules)
            )
            if callee is not None:
                found.append(
                    Finding(
                        "layout",
                        first_line(node),
                        f"calls `{callee}` inside the Data block",
                        "a plotting, styling or setup call in the data generation",
                    )
                )
                break
            if jl_is_lookup(src, visit):
                name = src.text(node)
                if name in tokens:
                    found.append(
                        Finding(
                            "layout",
                            first_line(node),
                            f"reads the theme token `{name}` inside the Data block",
                            "styling in the data generation",
                        )
                    )
                    break

    if shape != "generated":
        last = body[-1]
        if not _binds_df(src, last):
            found.append(
                Finding(
                    "layout",
                    first_line(last),
                    f"ends the Data block with `{_snippet(src, last)}`, not a statement that binds df",
                    "the block does not end in one tidy DataFrame df",
                )
            )
    return found


# rule 2: columns -----------------------------------------------------------------------------


def jl_string_vector(src: Source, node: Node) -> tuple[str, ...] | None:
    """Strings of a `["a", "b"]` or `String["a", "b"]` vector literal, or None."""
    node = jl_unwrap(node)
    if node.type == "index_expression":
        named = jl_named(node)
        if len(named) == 2 and named[0].type == "identifier" and src.text(named[0]) in ("String", "AbstractString"):
            node = named[1]
        else:
            return None
    if node.type != "vector_expression":
        return None
    return strings_of(src, node)


_jl_string_vector = jl_string_vector


def column_constants(src: Source) -> list[Constant]:
    """Top-level single-name assignments (`const`, `global`, or plain) with a `# role:` comment on one of their lines."""
    by_line: dict[int, str] = {}
    for node in comments(src.root):
        if node.type == "line_comment" and column(node) > 0:
            match = ROLE_COMMENT.match(src.text(node))
            if match:
                by_line[first_line(node)] = match.group("rest").split("#", 1)[0].strip()

    constants: list[Constant] = []
    for stmt in statements(src.root):
        asg = _top_jl_assignment(src, stmt)
        if asg is None or asg.operator != "=" or asg.mutation or asg.function or len(asg.names) != 1:
            continue
        target = jl_unwrap(asg.target)
        if target.type not in ("identifier", "typed_expression"):
            continue
        role = next((by_line[line] for line in range(first_line(stmt), last_line(stmt) + 1) if line in by_line), None)
        if role is not None:
            constants.append(Constant(name=asg.names[0], role=role, value=asg.value, line=first_line(stmt)))
    return constants


_column_constants = column_constants


def _check_columns(
    jsrc: _JuliaSource, constants: Sequence[_Constant], roles: Sequence[DataRole], shape: Shape
) -> list[Finding]:
    src = jsrc.source
    found: list[Finding] = []
    by_name = {role.name: role for role in roles}
    seen: dict[str, _Constant] = {}
    data = jsrc.markers["data"]

    for constant in constants:
        role_text = constant.role
        if not ROLE_NAME.match(role_text):
            found.append(
                Finding(
                    "columns",
                    constant.line,
                    f"writes the role comment of `{constant.name}` as `# role: {role_text}`",
                    "a role comment is `# role: <role>` with the role name alone",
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
        value_node = jl_unwrap(constant.value)
        if variadic:
            ok = _jl_string_vector(src, value_node) is not None
        else:
            ok = jl_string(src, value_node) is not None
        if not ok:
            wanted = "a vector of column-name strings" if variadic else "a column-name string"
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
                    f"defines the column constant `{constant.name}` below the # Data marker",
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


def _resolve_col_key(src: Source, node: Node, top_strings: Mapping[str, str]) -> str | None:
    node = jl_unwrap(node)
    text = jl_string(src, node)
    if text is not None:
        return text
    sym = _symbol_name(src, node)
    if sym is not None:
        return sym
    if node.type == "identifier":
        return top_strings.get(src.text(node))
    return None


def _collect_dataframe_columns(src: Source, call: Node, top_strings: Mapping[str, str], columns: set[str]) -> None:
    callee = base_name(jl_callee(src, call))
    if callee != "DataFrame":
        return
    args = jl_arguments(src, call)
    positional = [a for a in args if a.position is not None]
    for arg in args:
        if arg.name is not None:
            if arg.name != "copycols":
                columns.add(arg.name)
            continue
        val = jl_unwrap(arg.value)
        pair = _pair_parts(src, val)
        if pair is not None:
            col = _resolve_col_key(src, pair[0], top_strings)
            if col:
                columns.add(col)
        elif val.type == "vector_expression":
            for item in jl_named(val):
                item_u = jl_unwrap(item)
                inner_pair = _pair_parts(src, item_u)
                if inner_pair is not None:
                    col = _resolve_col_key(src, inner_pair[0], top_strings)
                    if col:
                        columns.add(col)
                elif item_u.type == "tuple_expression":
                    for field_item in jl_named(item_u):
                        if field_item.type == "assignment":
                            fnamed = jl_named(field_item)
                            if fnamed and fnamed[0].type == "identifier":
                                columns.add(src.text(fnamed[0]))
    if len(positional) == 2:
        names_arg = jl_unwrap(positional[1].value)
        if names_arg.type == "vector_expression":
            for item in jl_named(names_arg):
                col = _resolve_col_key(src, item, top_strings)
                if col:
                    columns.add(col)


def _trace_frame_expr(src: Source, expr: Node, top_strings: Mapping[str, str], cols: set[str], deps: set[str]) -> None:
    stack = [expr]
    while stack:
        node = jl_unwrap(stack.pop())
        if node.type == "identifier":
            deps.add(src.text(node))
        elif node.type == "index_expression":
            named = jl_named(node)
            if named:
                stack.append(named[0])
        elif node.type == "binary_expression":
            parts = _binary_parts(src, node)
            if parts is not None and parts[1] == "|>":
                stack.append(parts[0])
                stack.append(parts[2])
        elif node.type == "call_expression":
            callee = base_name(jl_callee(src, node))
            if callee in FRAME_BUILDERS:
                _collect_dataframe_columns(src, node, top_strings, cols)
            elif callee in FRAME_COMBINERS:
                for arg in jl_arguments(src, node):
                    if arg.position is not None:
                        stack.append(arg.value)
            elif callee in DATAFRAMES_TABLE_VERBS or callee in FRAME_CONDITIONED_VERBS or callee == "copy":
                pos = [a for a in jl_arguments(src, node) if a.position is not None]
                if pos:
                    stack.append(pos[0].value)
            elif callee in ROW_PREDICATE_CALLS:
                pos = [a for a in jl_arguments(src, node) if a.position is not None]
                if len(pos) >= 2:
                    stack.append(pos[1].value)


def _field_member_name(src: Source, field_node: Node) -> str | None:
    """Member name `col` in `x.col`, `x."col"`, or `x.:col`, else None."""
    named = jl_named(field_node)
    if len(named) != 2:
        return None
    rhs = named[1]
    if rhs.type == "identifier":
        return src.text(rhs)
    if rhs.type == "string_literal":
        return jl_string(src, rhs)
    if rhs.type == "quote_expression":
        return _symbol_name(src, rhs)
    return None


def _record_frame_stmt(
    src: Source,
    stmt: Node,
    top_strings: Mapping[str, str],
    frame_cols: dict[str, set[str]],
    frame_deps: dict[str, set[str]],
) -> None:
    for node in walk(stmt):
        if node.type in JL_ASSIGNMENTS:
            if node.parent is not None and node.parent.type in (
                "argument_list",
                "tuple_expression",
                "macro_argument_list",
            ):
                continue
            asg = jl_assignment(src, node)
            if asg is None or asg.function or not asg.names:
                continue
            target = jl_unwrap(asg.target)
            if asg.mutation and len(asg.names) == 1:
                fname = asg.names[0]
                if target.type == "index_expression":
                    tnamed = jl_named(target)
                    if len(tnamed) == 2 and tnamed[1].type == "vector_expression":
                        indices = jl_named(tnamed[1])
                        if len(indices) >= 2:
                            col = _resolve_col_key(src, indices[1], top_strings)
                            if col:
                                frame_cols.setdefault(fname, set()).add(col)
                elif target.type == "field_expression":
                    col = _field_member_name(src, target)
                    if col:
                        frame_cols.setdefault(fname, set()).add(col)
            elif not asg.mutation:
                for name in asg.names:
                    cols = frame_cols.setdefault(name, set())
                    deps = frame_deps.setdefault(name, set())
                    _trace_frame_expr(src, asg.value, top_strings, cols, deps)
        elif node.type == "call_expression":
            callee = base_name(jl_callee(src, node))
            if callee == "append!":
                pos = [a for a in jl_arguments(src, node) if a.position is not None]
                if len(pos) >= 2 and jl_unwrap(pos[0].value).type == "identifier":
                    fname = src.text(jl_unwrap(pos[0].value))
                    cols = frame_cols.setdefault(fname, set())
                    deps = frame_deps.setdefault(fname, set())
                    for extra in pos[1:]:
                        _trace_frame_expr(src, extra.value, top_strings, cols, deps)
            elif callee in ("insertcols!", "transform!", "rename!"):
                pos = [a for a in jl_arguments(src, node) if a.position is not None]
                if pos and jl_unwrap(pos[0].value).type == "identifier":
                    fname = src.text(jl_unwrap(pos[0].value))
                    for extra in pos[1:]:
                        pair = _pair_parts(src, extra.value)
                        if pair is not None:
                            rhs_pair = _pair_parts(src, pair[1])
                            target_node = (
                                rhs_pair[1] if rhs_pair is not None else (pair[1] if callee == "rename!" else pair[0])
                            )
                            col = _resolve_col_key(src, target_node, top_strings)
                            if col:
                                frame_cols.setdefault(fname, set()).add(col)


def _extract_sample(jsrc: _JuliaSource, constants: Sequence[_Constant]) -> _Sample:
    src = jsrc.source
    columns: set[str] = set()
    top_strings: dict[str, str] = {}

    for stmt in jsrc.top:
        if jsrc.block is not None and first_line(stmt) >= jsrc.block[1]:
            break
        asg = _top_jl_assignment(src, stmt)
        if asg is not None and not asg.mutation and not asg.function and asg.operator == "=" and len(asg.names) == 1:
            text = jl_string(src, jl_unwrap(asg.value))
            if text is not None:
                top_strings[asg.names[0]] = text

    for constant in constants:
        val = jl_unwrap(constant.value)
        single = jl_string(src, val)
        if single is not None:
            columns.add(single)
        elif (vec := _jl_string_vector(src, val)) is not None:
            columns.update(vec)

    strings: set[str] = set()
    frame_cols: dict[str, set[str]] = {}
    frame_deps: dict[str, set[str]] = {}
    for stmt in jsrc.block_body():
        _record_frame_stmt(src, stmt, top_strings, frame_cols, frame_deps)
        for node in walk(stmt):
            if node.type in ("vector_expression", "tuple_expression"):
                for item in jl_named(node):
                    item_u = jl_unwrap(item)
                    text = jl_string(src, item_u)
                    if text is not None:
                        strings.add(text)
            elif node.type == "call_expression":
                callee = base_name(jl_callee(src, node))
                if callee == "fill":
                    pos = [a for a in jl_arguments(src, node) if a.position is not None]
                    if pos:
                        text = jl_string(src, jl_unwrap(pos[0].value))
                        if text is not None:
                            strings.add(text)
                elif callee == "Dict":
                    for arg in jl_arguments(src, node):
                        if arg.position is not None:
                            pair = _pair_parts(src, arg.value)
                            if pair is not None:
                                for side in pair:
                                    text = jl_string(src, jl_unwrap(side))
                                    if text is not None:
                                        strings.add(text)
            elif node.type in JL_ASSIGNMENTS:
                if node.parent is not None and node.parent.type in (
                    "argument_list",
                    "tuple_expression",
                    "macro_argument_list",
                ):
                    continue
                asg = jl_assignment(src, node)
                if asg is not None:
                    text = jl_string(src, jl_unwrap(asg.value))
                    if text is not None:
                        strings.add(text)
            elif node.type == "binary_expression":
                parts = _binary_parts(src, node)
                if parts is not None and parts[1] in ("==", "!=", ".==", ".!="):
                    for side in (parts[0], parts[2]):
                        text = jl_string(src, jl_unwrap(side))
                        if text is not None:
                            strings.add(text)

    seen_frames = {"df"}
    queue = ["df"]
    while queue:
        cur_frame = queue.pop()
        columns.update(frame_cols.get(cur_frame, ()))
        for dep in frame_deps.get(cur_frame, ()):
            if dep not in seen_frames:
                seen_frames.add(dep)
                queue.append(dep)

    cleaned_strings = {text for text in strings - columns if text.strip() and not HEX_COLOR.fullmatch(text)}
    return _Sample(columns=columns, strings=cleaned_strings)


# rule 3: interface ---------------------------------------------------------------------------


_LOCAL_SCOPE_NODES = frozenset(
    {
        "for_statement",
        "while_statement",
        "let_statement",
        "try_statement",
        "do_clause",
        "comprehension_expression",
        "generator",
        "function_definition",
        "arrow_function_expression",
        "macro_definition",
        "struct_definition",
    }
)


def _global_names_in_local_scope(src: Source, scope_node: Node) -> set[str]:
    """Names declared `global` inside a local scope (excluding nested modules)."""
    names: set[str] = set()
    stack = list(reversed(scope_node.children))
    while stack:
        node = stack.pop()
        if node.type == "module_definition":
            continue
        if node.type == "global_statement":
            for child in jl_named(node):
                if child.type == "identifier":
                    names.add(src.text(child))
                elif child.type in JL_ASSIGNMENTS:
                    asg = jl_assignment(src, child)
                    if asg is not None and not asg.mutation:
                        names.update(asg.names)
            continue
        stack.extend(reversed(node.children))
    return names


def _defined_head_name(src: Source, node: Node) -> str | None:
    if node.type == "function_definition":
        sig = next((c for c in node.named_children if c.type == "signature"), None)
        head = jl_named(sig)[0] if sig is not None and jl_named(sig) else None
        while head is not None and head.type in ("where_expression", "typed_expression"):
            inner = jl_named(head)
            head = inner[0] if inner else None
        return jl_callee(src, head) if head is not None and head.type == "call_expression" else None
    if node.type in ("struct_definition", "abstract_definition", "primitive_definition"):
        head = next((c for c in node.named_children if c.type == "type_head"), None)
        first = jl_named(head)[0] if head is not None and jl_named(head) else None
        while first is not None and first.type in ("binary_expression", "parametrized_type_expression"):
            first = jl_named(first)[0] if jl_named(first) else None
        return src.text(first) if first is not None and first.type == "identifier" else None
    return None


def _collect_block_bindings(src: Source, stmt: Node) -> set[str]:
    """Names bound at module scope inside `stmt` (local scopes do not leak unless declared `global`)."""
    bound: set[str] = set()
    stack: list[tuple[Node, Node | None]] = [(stmt, stmt.parent)]
    while stack:
        node, parent = stack.pop()
        kind = node.type
        if kind == "local_statement":
            continue
        if kind in _LOCAL_SCOPE_NODES:
            def_name = _defined_head_name(src, node)
            if def_name is not None:
                bound.add(def_name)
            bound |= _global_names_in_local_scope(src, node)
            continue
        if kind in JL_ASSIGNMENTS:
            if parent is not None and parent.type in ("argument_list", "tuple_expression", "macro_argument_list"):
                continue
            asg = jl_assignment(src, node)
            if asg is not None:
                if asg.function:
                    bound.update(asg.names)
                    bound |= _global_names_in_local_scope(src, asg.value)
                    continue
                if not asg.mutation:
                    bound.update(asg.names)
                stack.append((asg.value, node))
                continue
        if kind == "selected_import":
            bound.update(src.text(c) for c in jl_named(node)[1:] if c.type == "identifier")
            continue
        if kind == "import_alias":
            named = jl_named(node)
            if named and named[-1].type == "identifier":
                bound.add(src.text(named[-1]))
            continue
        if kind in ("using_statement", "import_statement"):
            for child in jl_named(node):
                if child.type == "identifier":
                    bound.add(src.text(child))
                elif child.type == "import_path":
                    parts = [p for p in jl_named(child) if p.type == "identifier"]
                    if parts:
                        bound.add(src.text(parts[-1]))
            continue
        for child in reversed(node.children):
            stack.append((child, node))
    return bound


def _function_local_names(src: Source, body: Node) -> tuple[set[str], set[str]]:
    """`(locals_assigned, globals_declared)` inside a function body (not crossing nested functions)."""
    locals_set: set[str] = set()
    globals_set: set[str] = set()
    stack: list[tuple[Node, Node | None]] = [(body, body.parent)]
    while stack:
        node, parent = stack.pop()
        if node.id != body.id and _is_function_node(src, node):
            def_name = _defined_head_name(src, node)
            if def_name is not None:
                locals_set.add(def_name)
            elif node.type in JL_ASSIGNMENTS:
                asg = jl_assignment(src, node)
                if asg is not None:
                    locals_set.update(asg.names)
            continue
        if node.type == "global_statement":
            for child in jl_named(node):
                if child.type == "identifier":
                    globals_set.add(src.text(child))
                elif child.type in JL_ASSIGNMENTS:
                    asg = jl_assignment(src, child)
                    if asg is not None:
                        globals_set.update(asg.names)
                        stack.append((asg.value, child))
            continue
        if node.type == "local_statement":
            for child in jl_named(node):
                if child.type == "identifier":
                    locals_set.add(src.text(child))
                elif child.type in JL_ASSIGNMENTS:
                    asg = jl_assignment(src, child)
                    if asg is not None:
                        locals_set.update(asg.names)
                        stack.append((asg.value, child))
            continue
        if node.type in JL_ASSIGNMENTS:
            if parent is not None and parent.type in ("argument_list", "tuple_expression", "macro_argument_list"):
                continue
            asg = jl_assignment(src, node)
            if asg is not None and not asg.mutation:
                locals_set.update(asg.names)
        for child in reversed(node.children):
            stack.append((child, node))
    return locals_set - globals_set, globals_set


def _where_type_params(src: Source, where_node: Node) -> set[str]:
    """Type-parameter names bound by a `where T` or `where {T, Lo <: S <: Hi}` clause."""
    named = jl_named(where_node)
    if len(named) < 2:
        return set()
    rhs = jl_unwrap(named[1])
    items = jl_named(rhs) if rhs.type == "curly_expression" else [rhs]
    params: set[str] = set()
    for raw in items:
        item = jl_unwrap(raw)
        if item.type == "identifier":
            params.add(src.text(item))
        elif item.type == "binary_expression":
            parts = _binary_parts(src, item)
            if parts is not None and parts[1] in ("<:", ">:"):
                lhs = jl_unwrap(parts[0])
                if lhs.type == "identifier":
                    params.add(src.text(lhs))
                elif lhs.type == "binary_expression":
                    inner = _binary_parts(src, lhs)
                    if inner is not None and inner[1] == "<:":
                        mid = jl_unwrap(inner[2])
                        if mid.type == "identifier":
                            params.add(src.text(mid))
    return params


def _function_signature_info(src: Source, fn_node: Node) -> tuple[set[str], list[tuple[Node, frozenset[str]]]]:
    """`(where_type_params, [(default_node, prior_param_names), ...])` for named, short, or anonymous functions."""
    where_params: set[str] = set()
    arg_list: Node | None = None
    head: Node | None = None
    if fn_node.type == "function_definition":
        sig = next((c for c in fn_node.named_children if c.type == "signature"), None)
        head = jl_named(sig)[0] if sig is not None and jl_named(sig) else None
    elif fn_node.type in JL_ASSIGNMENTS:
        asg = jl_assignment(src, fn_node)
        if asg is not None and asg.function:
            head = jl_unwrap(asg.target)
    while head is not None and head.type in ("where_expression", "typed_expression"):
        if head.type == "where_expression":
            where_params |= _where_type_params(src, head)
        inner = jl_named(head)
        head = inner[0] if inner else None
    if head is not None:
        if head.type == "call_expression":
            arg_list = next((c for c in head.children if c.type == "argument_list"), None)
        elif head.type == "argument_list":
            arg_list = head
    defaults: list[tuple[Node, frozenset[str]]] = []
    if arg_list is not None:
        seen_params: set[str] = set(where_params)
        for child in jl_named(arg_list):
            if child.type == "assignment":
                named = jl_named(child)
                if len(named) >= 2:
                    defaults.append((named[-1], frozenset(seen_params)))
                    seen_params.update(_target_names(src, named[0]))
            else:
                seen_params.update(_target_names(src, child))
    return where_params, defaults


def _free_lookups(
    src: Source, root: Node, module_bound: frozenset[str] = frozenset(), local_bound: frozenset[str] = frozenset()
) -> Iterator[tuple[str, Node]]:
    """`(name, node)` of identifier lookups in `root` not bound by `module_bound` or `local_bound`."""
    stack: list[tuple[Node, Node | None, str | None, frozenset[str], frozenset[str]]] = [
        (root, root.parent, None, module_bound, local_bound)
    ]
    while stack:
        node, parent, field, mod_b, loc_b = stack.pop()
        kind = node.type

        if kind == "function_definition":
            params = {name for name, _ in jl_parameters(src, node)}
            where_params, defaults = _function_signature_info(src, node)
            body = next((c for c in node.named_children if c.type == "block"), None)
            for default, prior_params in defaults:
                yield from _free_lookups(src, default, mod_b, loc_b | prior_params)
            if body is not None:
                fn_locals, fn_globals = _function_local_names(src, body)
                inner_local = frozenset((loc_b | params | where_params | fn_locals) - fn_globals)
                yield from _scan_sequence(src, jl_named(body), mod_b, inner_local, local_scope=True)
            continue

        if kind == "struct_definition":
            # A field declaration (`width::Float64`, `n`) names a field, never a variable: only its type and the
            # struct's other members (inner constructors) are scanned. The type head names types.
            body = next((child for child in node.named_children if child.type == "block"), None)
            for member in jl_named(body) if body is not None else []:
                if member.type == "identifier":
                    continue
                if member.type == "typed_expression":
                    for type_node in jl_named(member)[1:]:
                        stack.append((type_node, member, None, mod_b, loc_b))
                    continue
                stack.append((member, body, None, mod_b, loc_b))
            continue

        if kind in JL_ASSIGNMENTS:
            if parent is None or parent.type not in ("argument_list", "tuple_expression", "macro_argument_list"):
                asg = jl_assignment(src, node)
                if asg is not None and asg.function:
                    params = {name for name, _ in jl_parameters(src, node)}
                    where_params, defaults = _function_signature_info(src, node)
                    for default, prior_params in defaults:
                        yield from _free_lookups(src, default, mod_b, loc_b | prior_params)
                    fn_locals, fn_globals = _function_local_names(src, asg.value)
                    inner_local = frozenset((loc_b | params | where_params | fn_locals) - fn_globals)
                    yield from _free_lookups(src, asg.value, mod_b, inner_local)
                    continue

        if kind == "arrow_function_expression":
            params = {name for name, _ in jl_parameters(src, node)}
            named = jl_named(node)
            if len(named) >= 2:
                body = named[-1]
                fn_locals, fn_globals = _function_local_names(src, body)
                inner_local = frozenset((loc_b | params | fn_locals) - fn_globals)
                yield from _free_lookups(src, body, mod_b, inner_local)
            continue

        if kind == "do_clause":
            params = {name for name, _ in jl_parameters(src, node)}
            body = next((c for c in node.named_children if c.type == "block"), None)
            if body is not None:
                yield from _scan_sequence(src, jl_named(body), mod_b, loc_b | frozenset(params), local_scope=True)
            continue

        if kind in ("comprehension_expression", "generator"):
            named = jl_named(node)
            if named:
                inner_local = loc_b
                for clause in named[1:]:
                    if clause.type == "for_clause":
                        for fb in jl_named(clause):
                            if fb.type == "for_binding":
                                fb_named = jl_named(fb)
                                if len(fb_named) >= 2:
                                    yield from _free_lookups(src, fb_named[-1], mod_b, inner_local)
                                    inner_local = inner_local | frozenset(_target_names(src, fb_named[0]))
                    elif clause.type == "if_clause":
                        conds = jl_named(clause)
                        if conds:
                            yield from _free_lookups(src, conds[0], mod_b, inner_local)
                yield from _free_lookups(src, named[0], mod_b, inner_local)
            continue

        if kind in (
            "for_statement",
            "while_statement",
            "let_statement",
            "if_statement",
            "compound_statement",
            "try_statement",
        ):
            yield from _step_reads(src, node, mod_b, loc_b, local_scope=True)
            continue

        if kind == "identifier":
            if jl_is_lookup(src, Visit(node, parent, field)):
                ident = src.text(node)
                if ident not in mod_b and ident not in loc_b:
                    yield ident, node
            continue

        children = node.children
        for index in reversed(range(len(children))):
            stack.append((children[index], node, node.field_name_for_child(index), mod_b, loc_b))


def _scan_sequence(
    src: Source, stmts: Sequence[Node], module_bound: frozenset[str], local_bound: frozenset[str], *, local_scope: bool
) -> Iterator[tuple[str, Node]]:
    cur_mod, cur_loc = module_bound, local_bound
    for stmt in stmts:
        yield from _step_reads(src, stmt, cur_mod, cur_loc, local_scope=local_scope)
        cur_mod, cur_loc = _advance_bound(src, stmt, cur_mod, cur_loc, local_scope=local_scope)


def _step_reads(
    src: Source, stmt: Node, module_bound: frozenset[str], local_bound: frozenset[str], *, local_scope: bool = False
) -> Iterator[tuple[str, Node]]:
    kind = stmt.type
    if kind == "if_statement":
        cond = stmt.child_by_field_name("condition")
        body = next((c for c in jl_named(stmt) if c.type == "block"), None)
        alts = [c for c in jl_named(stmt) if c.type in ("elseif_clause", "else_clause")]
        if cond is not None:
            yield from _free_lookups(src, cond, module_bound, local_bound)
        if body is not None:
            yield from _scan_sequence(src, jl_named(body), module_bound, local_bound, local_scope=local_scope)
        for alt in alts:
            yield from _step_reads(src, alt, module_bound, local_bound, local_scope=local_scope)
        return
    if kind == "elseif_clause":
        cond = stmt.child_by_field_name("condition")
        body = next((c for c in jl_named(stmt) if c.type == "block"), None)
        if cond is not None:
            yield from _free_lookups(src, cond, module_bound, local_bound)
        if body is not None:
            yield from _scan_sequence(src, jl_named(body), module_bound, local_bound, local_scope=local_scope)
        return
    if kind == "else_clause":
        body = next((c for c in jl_named(stmt) if c.type == "block"), None)
        if body is not None:
            yield from _scan_sequence(src, jl_named(body), module_bound, local_bound, local_scope=local_scope)
        return
    if kind == "for_statement":
        inner_loc = local_bound
        for child in jl_named(stmt):
            if child.type == "for_binding":
                fb_named = jl_named(child)
                if len(fb_named) >= 2:
                    yield from _free_lookups(src, fb_named[-1], module_bound, inner_loc)
                    inner_loc = inner_loc | frozenset(_target_names(src, fb_named[0]))
            elif child.type == "block":
                yield from _scan_sequence(src, jl_named(child), module_bound, inner_loc, local_scope=True)
        return
    if kind == "while_statement":
        cond = stmt.child_by_field_name("condition")
        body = next((c for c in jl_named(stmt) if c.type == "block"), None)
        if cond is not None:
            yield from _free_lookups(src, cond, module_bound, local_bound)
        if body is not None:
            yield from _scan_sequence(src, jl_named(body), module_bound, local_bound, local_scope=True)
        return
    if kind == "let_statement":
        inner_loc = local_bound
        for child in jl_named(stmt):
            if child.type == "assignment":
                asg = jl_assignment(src, child)
                if asg is not None:
                    yield from _free_lookups(src, asg.value, module_bound, inner_loc)
                    inner_loc = inner_loc | frozenset(asg.names)
            elif child.type == "identifier":
                inner_loc = inner_loc | {src.text(child)}
            elif child.type == "block":
                yield from _scan_sequence(src, jl_named(child), module_bound, inner_loc, local_scope=True)
        return
    if kind == "try_statement":
        for child in jl_named(stmt):
            if child.type == "block":
                yield from _scan_sequence(src, jl_named(child), module_bound, local_bound, local_scope=True)
            elif child.type == "catch_clause":
                cnamed = jl_named(child)
                catch_var = (
                    frozenset({src.text(cnamed[0])}) if cnamed and cnamed[0].type == "identifier" else frozenset()
                )
                cbody = next((c for c in cnamed if c.type == "block"), None)
                if cbody is not None:
                    yield from _scan_sequence(
                        src, jl_named(cbody), module_bound, local_bound | catch_var, local_scope=True
                    )
            elif child.type == "finally_clause":
                fbody = next((c for c in jl_named(child) if c.type == "block"), None)
                if fbody is not None:
                    yield from _scan_sequence(src, jl_named(fbody), module_bound, local_bound, local_scope=True)
        return
    if kind in ("compound_statement", "block"):
        inner_stmts = jl_named(stmt)
        if len(inner_stmts) == 1 and inner_stmts[0].type == "block":
            inner_stmts = jl_named(inner_stmts[0])
        yield from _scan_sequence(src, inner_stmts, module_bound, local_bound, local_scope=local_scope)
        return

    inner_stmt = _unwrap_binding_stmt(stmt)
    asg = jl_assignment(src, inner_stmt)
    if asg is not None and not asg.function:
        if stmt.type == "global_statement" and local_scope:
            unshadowed_loc = local_bound - frozenset(asg.names)
            yield from _free_lookups(src, asg.value, module_bound, unshadowed_loc)
            if asg.mutation or inner_stmt.type == "compound_assignment_expression":
                yield from _free_lookups(src, asg.target, module_bound, unshadowed_loc)
            return
        yield from _free_lookups(src, asg.value, module_bound, local_bound)
        if asg.mutation or inner_stmt.type == "compound_assignment_expression":
            yield from _free_lookups(src, asg.target, module_bound, local_bound)
        return
    yield from _free_lookups(src, stmt, module_bound, local_bound)


def _advance_bound(
    src: Source, stmt: Node, module_bound: frozenset[str], local_bound: frozenset[str], *, local_scope: bool
) -> tuple[frozenset[str], frozenset[str]]:
    kind = stmt.type
    if kind == "if_statement":
        body = next((c for c in jl_named(stmt) if c.type == "block"), None)
        alts = [c for c in jl_named(stmt) if c.type in ("elseif_clause", "else_clause")]
        if body is not None and alts and alts[-1].type == "else_clause":
            branch_blocks: list[Node] = [body]
            for alt in alts:
                alt_body = next((c for c in jl_named(alt) if c.type == "block"), None)
                if alt_body is None:
                    return module_bound, local_bound
                branch_blocks.append(alt_body)
            outcomes = [
                _advance_bound(src, blk, module_bound, local_bound, local_scope=local_scope) for blk in branch_blocks
            ]
            mod_inter = frozenset.intersection(*(m for m, _ in outcomes))
            loc_inter = frozenset.intersection(*(loc for _, loc in outcomes))
            return mod_inter, loc_inter
        return module_bound, local_bound
    if kind == "else_clause":
        body = next((c for c in jl_named(stmt) if c.type == "block"), None)
        return (
            _advance_bound(src, body, module_bound, local_bound, local_scope=local_scope)
            if body is not None
            else (module_bound, local_bound)
        )
    if kind in ("for_statement", "while_statement", "let_statement", "try_statement"):
        return module_bound, local_bound
    if kind in ("compound_statement", "block"):
        inner_stmts = jl_named(stmt)
        if len(inner_stmts) == 1 and inner_stmts[0].type == "block":
            inner_stmts = jl_named(inner_stmts[0])
        cur_mod, cur_loc = module_bound, local_bound
        for child in inner_stmts:
            cur_mod, cur_loc = _advance_bound(src, child, cur_mod, cur_loc, local_scope=local_scope)
        return cur_mod, cur_loc
    if kind == "local_statement":
        added: set[str] = set()
        for child in jl_named(stmt):
            if child.type == "identifier":
                added.add(src.text(child))
            elif child.type in JL_ASSIGNMENTS:
                asg = jl_assignment(src, child)
                if asg is not None and not asg.mutation:
                    added.update(asg.names)
        return module_bound, local_bound | frozenset(added)
    if kind == "global_statement":
        declared: set[str] = set()
        assigned: set[str] = set()
        for child in jl_named(stmt):
            if child.type == "identifier":
                declared.add(src.text(child))
            elif child.type in JL_ASSIGNMENTS:
                asg = jl_assignment(src, child)
                if asg is not None:
                    declared.update(asg.names)
                    if not asg.mutation and child.type == "assignment":
                        assigned.update(asg.names)
        return module_bound | frozenset(assigned), local_bound - frozenset(declared)

    inner = _unwrap_binding_stmt(stmt)
    if inner.type == "function_definition":
        fname = _defined_head_name(src, inner)
        if fname is None:
            return module_bound, local_bound
        return (module_bound, local_bound | {fname}) if local_scope else (module_bound | {fname}, local_bound)
    asg = jl_assignment(src, inner)
    if asg is not None and not asg.mutation and inner.type == "assignment":
        added_names = frozenset(asg.names)
        return (module_bound, local_bound | added_names) if local_scope else (module_bound | added_names, local_bound)
    return module_bound, local_bound


def _reads_before_rebinding(src: Source, stmts: Sequence[Node], names: set[str]) -> dict[str, int]:
    hits: dict[str, int] = {}
    mod_b: frozenset[str] = frozenset()
    loc_b: frozenset[str] = frozenset()
    for stmt in stmts:
        for name, node in _step_reads(src, stmt, mod_b, loc_b, local_scope=False):
            if name in names and name not in hits:
                hits[name] = first_line(node)
        mod_b, loc_b = _advance_bound(src, stmt, mod_b, loc_b, local_scope=False)
    return hits


def _check_interface(jsrc: _JuliaSource, shape: Shape) -> list[Finding]:
    src = jsrc.source
    body = jsrc.block_body()
    bound: set[str] = set()
    for stmt in body:
        bound |= _collect_block_bindings(src, stmt)
    bound -= {"df", "_"}
    if shape == "network":
        bound.discard("nodes")
    if not bound:
        return []
    reads = _reads_before_rebinding(src, jsrc.below(), bound)
    return [
        Finding(
            "interface",
            line,
            f"reads `{name}`, which the Data block binds",
            f"`{name}` is defined in the Data block instead of derived from df below it",
        )
        for name, line in sorted(reads.items(), key=lambda item: item[1])
    ]


# rule 4: literals below the Data block -------------------------------------------------------


def _is_save_call(src: Source, node: Node, modules: frozenset[str]) -> bool:
    """A `save(...)` call, also through a module or the file's alias for it (`CM.save` after
    `import CairoMakie as CM`)."""
    if node.type != "call_expression":
        return False
    callee = jl_callee(src, node)
    if callee is None:
        return False
    if callee in SAVE_NAMES:
        return True
    return "." in callee and base_name(callee) == "save" and callee.split(".", 1)[0] in modules


def _in_output_call(src: Source, node: Node, modules: frozenset[str] = MAKIE_MODULES) -> bool:
    cur: Node | None = node
    while cur is not None:
        if _is_save_call(src, cur, modules):
            return True
        cur = cur.parent
    return False


def _is_scope_node(src: Source, node: Node) -> bool:
    if node.type in _LOCAL_SCOPE_NODES or node.type == "catch_clause":
        return True
    if node.type in JL_ASSIGNMENTS:
        if node.parent is not None and node.parent.type in ("argument_list", "tuple_expression", "macro_argument_list"):
            return False
        asg = jl_assignment(src, node)
        return asg is not None and asg.function
    return False


def _binding_scope_id(src: Source, node: Node) -> int:
    if node.parent is not None and node.parent.type == "global_statement":
        return 0
    if node.parent is not None and node.parent.type == "let_statement":
        return node.parent.id
    anc = node.parent
    while anc is not None:
        if _is_scope_node(src, anc):
            return anc.id
        anc = anc.parent
    return 0


def _enclosing_scopes_for_lookup(src: Source, ident_node: Node) -> list[int]:
    """Lexical scope IDs (innermost first, ending in module scope `0`) visible at `ident_node`."""
    name = src.text(ident_node)
    scopes: list[int] = []
    cur: Node = ident_node
    anc = cur.parent
    while anc is not None:
        if anc.type == "for_statement":
            if cur.type == "for_binding":
                earlier = {
                    n
                    for child in jl_named(anc)
                    if child.type == "for_binding" and child.start_byte < cur.start_byte and jl_named(child)
                    for n in _target_names(src, jl_named(child)[0])
                }
                if name in earlier:
                    scopes.append(anc.id)
            elif cur.type == "block":
                scopes.append(anc.id)
        elif anc.type in ("comprehension_expression", "generator"):
            named = jl_named(anc)
            if cur.type == "for_clause":
                earlier = {
                    n
                    for clause in named[1:]
                    if clause.type == "for_clause"
                    for fb in jl_named(clause)
                    if fb.type == "for_binding" and fb.end_byte <= ident_node.start_byte and jl_named(fb)
                    for n in _target_names(src, jl_named(fb)[0])
                }
                if name in earlier:
                    scopes.append(anc.id)
            else:
                scopes.append(anc.id)
        elif anc.type == "let_statement":
            if cur.type == "block":
                scopes.append(anc.id)
            else:
                earlier_let: set[str] = set()
                for child in jl_named(anc):
                    if child.start_byte >= cur.start_byte or child.type == "block":
                        break
                    if child.type == "identifier":
                        earlier_let.add(src.text(child))
                    elif child.type == "assignment":
                        lasg = jl_assignment(src, child)
                        if lasg is not None:
                            earlier_let.update(lasg.names)
                if name in earlier_let:
                    scopes.append(anc.id)
        elif anc.type == "while_statement":
            if cur.type == "block":
                scopes.append(anc.id)
        elif anc.type == "function_definition" and cur.type == "signature":
            where_p, defaults = _function_signature_info(src, anc)
            prior_ok = name in where_p or any(
                def_node.start_byte <= ident_node.start_byte and ident_node.end_byte <= def_node.end_byte and name in pr
                for def_node, pr in defaults
            )
            if prior_ok:
                scopes.append(anc.id)
        elif _is_scope_node(src, anc):
            if anc.type in JL_ASSIGNMENTS:
                asg = jl_assignment(src, anc)
                if asg is not None and asg.function and cur.id == asg.target.id:
                    where_p, defaults = _function_signature_info(src, anc)
                    prior_ok = name in where_p or any(
                        def_node.start_byte <= ident_node.start_byte
                        and ident_node.end_byte <= def_node.end_byte
                        and name in pr
                        for def_node, pr in defaults
                    )
                    if prior_ok:
                        scopes.append(anc.id)
                else:
                    scopes.append(anc.id)
            else:
                scopes.append(anc.id)
        cur = anc
        anc = cur.parent
    scopes.append(0)
    return scopes


@dataclass
class _PlotScopes:
    locals_by_scope: dict[int, set[str]]
    globals_by_scope: dict[int, set[str]]
    frames_by_scope: dict[int, set[str]]
    rows_by_scope: dict[int, set[str]]
    derived_by_scope: dict[int, set[str]]

    def resolve_scope(self, src: Source, ident_node: Node) -> int:
        name = src.text(ident_node)
        for sid in _enclosing_scopes_for_lookup(src, ident_node):
            if name in self.globals_by_scope.get(sid, ()):
                continue
            if name in self.locals_by_scope.get(sid, ()):
                return sid
        return 0

    def is_frame_ident(self, src: Source, ident_node: Node) -> bool:
        return src.text(ident_node) in self.frames_by_scope.get(self.resolve_scope(src, ident_node), ())

    def is_row_ident(self, src: Source, ident_node: Node) -> bool:
        return src.text(ident_node) in self.rows_by_scope.get(self.resolve_scope(src, ident_node), ())

    def is_derived_ident(self, src: Source, ident_node: Node) -> bool:
        return src.text(ident_node) in self.derived_by_scope.get(self.resolve_scope(src, ident_node), ())


def _touches_df(src: Source, expr: Node, scopes: _PlotScopes) -> bool:
    return any(scopes.is_derived_ident(src, ident) for ident in _lookup_ident_nodes(src, expr))


def _expr_is_frame(src: Source, expr: Node, scopes: _PlotScopes) -> bool:
    expr = jl_unwrap(expr)
    if expr.type == "identifier":
        return scopes.is_frame_ident(src, expr)
    if expr.type == "index_expression":
        named = jl_named(expr)
        if len(named) == 2 and named[1].type == "vector_expression":
            indices = jl_named(named[1])
            # `df[rows, :]` or `gdf[1]` returns a SubDataFrame/DataFrame when slicing all columns or indexing a group.
            if len(indices) == 1:
                return _expr_is_frame(src, named[0], scopes)
            if len(indices) >= 2:
                col_idx = jl_unwrap(indices[1])
                if col_idx.type == "operator" and src.text(col_idx) in (":", "!"):
                    return _expr_is_frame(src, named[0], scopes)
                if col_idx.type in ("vector_expression", "range_expression"):
                    return _expr_is_frame(src, named[0], scopes)
        return False
    if expr.type == "binary_expression":
        parts = _binary_parts(src, expr)
        if parts is not None and parts[1] == "|>" and _expr_is_frame(src, parts[0], scopes):
            rhs = jl_unwrap(parts[2])
            if rhs.type == "call_expression":
                callee = base_name(jl_callee(src, rhs))
                return (
                    callee in DATAFRAMES_TABLE_VERBS
                    or callee in FRAME_CONDITIONED_VERBS
                    or callee in ROW_PREDICATE_CALLS
                    or callee in FRAME_COMBINERS
                    or callee == "copy"
                )
            return True
    if expr.type == "call_expression":
        callee = base_name(jl_callee(src, expr))
        pos = [a for a in jl_arguments(src, expr) if a.position is not None]
        if callee in FRAME_BUILDERS:
            return True
        if callee in FRAME_COMBINERS:
            return any(_expr_is_frame(src, a.value, scopes) for a in pos)
        if callee in DATAFRAMES_TABLE_VERBS or callee in FRAME_CONDITIONED_VERBS or callee in ("copy", "first", "last"):
            return bool(pos) and _expr_is_frame(src, pos[0].value, scopes)
        if callee in ROW_PREDICATE_CALLS:
            return len(pos) >= 2 and _expr_is_frame(src, pos[1].value, scopes)
    return False


def _expr_is_eachrow(src: Source, expr: Node, scopes: _PlotScopes) -> bool:
    expr = jl_unwrap(expr)
    if expr.type == "call_expression":
        callee = base_name(jl_callee(src, expr))
        pos = [a for a in jl_arguments(src, expr) if a.position is not None]
        if callee in ROW_ITER_CALLS and pos:
            return _expr_is_frame(src, pos[0].value, scopes)
        if callee == "enumerate" and pos:
            return _expr_is_eachrow(src, pos[0].value, scopes)
    return False


def _pair_callable_nodes(src: Source, expr: Node) -> list[Node]:
    """Callable AST nodes (`->` or anonymous `function`) inside a DataFrames `cols => fn` or `cols => ByRow(fn) => dst`."""
    unwrapped = jl_unwrap(expr)
    if unwrapped.type == "vector_expression":
        out: list[Node] = []
        for item in jl_named(unwrapped):
            if item.type != "assignment":
                out.extend(_pair_callable_nodes(src, item))
        return out
    pair = _pair_parts(src, unwrapped)
    if pair is None:
        return []
    rhs = jl_unwrap(pair[1])
    inner_pair = _pair_parts(src, rhs)
    callable_expr = jl_unwrap(inner_pair[0]) if inner_pair is not None else rhs
    if callable_expr.type == "call_expression" and base_name(jl_callee(src, callable_expr)) == "ByRow":
        bpos = [ba.value for ba in jl_arguments(src, callable_expr) if ba.position is not None]
        if bpos:
            callable_expr = jl_unwrap(bpos[0])
    if callable_expr.type in ("arrow_function_expression", "function_definition"):
        return [callable_expr]
    return []


def _piped_lhs(src: Source, call_node: Node) -> Node | None:
    cur = call_node
    parent = cur.parent
    while parent is not None and parent.type == "parenthesized_expression":
        cur = parent
        parent = cur.parent
    if parent is not None and parent.type == "binary_expression":
        parts = _binary_parts(src, parent)
        if parts is not None and parts[1] == "|>" and jl_unwrap(parts[2]).id == jl_unwrap(call_node).id:
            return parts[0]
    return None


def _build_plot_scopes(src: Source, below: Sequence[Node], shape: Shape) -> _PlotScopes:
    initial = {"df", *({"nodes"} if shape == "network" else set())}
    scopes = _PlotScopes(
        locals_by_scope={},
        globals_by_scope={},
        frames_by_scope={0: set(initial)},
        rows_by_scope={},
        derived_by_scope={0: set(initial)},
    )

    for stmt in below:
        for node in walk(stmt):
            kind = node.type
            if kind == "global_statement":
                encl_sid = _binding_scope_id(src, node)
                gnames: set[str] = set()
                for child in jl_named(node):
                    if child.type == "identifier":
                        gnames.add(src.text(child))
                    elif child.type in JL_ASSIGNMENTS:
                        gasg = jl_assignment(src, child)
                        if gasg is not None:
                            gnames.update(gasg.names)
                if encl_sid != 0 and gnames:
                    scopes.globals_by_scope.setdefault(encl_sid, set()).update(gnames)
                if gnames:
                    scopes.locals_by_scope.setdefault(0, set()).update(gnames)
            elif kind == "local_statement":
                lsid = _binding_scope_id(src, node)
                for child in jl_named(node):
                    if child.type == "identifier":
                        scopes.locals_by_scope.setdefault(lsid, set()).add(src.text(child))
                    elif child.type in JL_ASSIGNMENTS:
                        lasg = jl_assignment(src, child)
                        if lasg is not None and not lasg.mutation:
                            scopes.locals_by_scope.setdefault(lsid, set()).update(lasg.names)
            elif kind == "for_binding":
                fb_named = jl_named(node)
                if fb_named:
                    fsid = _binding_scope_id(src, node)
                    scopes.locals_by_scope.setdefault(fsid, set()).update(_target_names(src, fb_named[0]))
            elif kind == "let_statement":
                for child in jl_named(node):
                    if child.type == "block":
                        break
                    if child.type == "identifier":
                        scopes.locals_by_scope.setdefault(node.id, set()).add(src.text(child))
                    elif child.type == "assignment":
                        lasg = jl_assignment(src, child)
                        if lasg is not None:
                            scopes.locals_by_scope.setdefault(node.id, set()).update(lasg.names)
            elif kind == "catch_clause":
                cnamed = jl_named(node)
                if cnamed and cnamed[0].type == "identifier":
                    scopes.locals_by_scope.setdefault(node.id, set()).add(src.text(cnamed[0]))
            elif kind in ("function_definition", "arrow_function_expression", "do_clause"):
                pnames = {pname for pname, _ in jl_parameters(src, node)}
                if kind == "function_definition":
                    where_p, _ = _function_signature_info(src, node)
                    pnames |= where_p
                    fname = _defined_head_name(src, node)
                    if fname is not None:
                        scopes.locals_by_scope.setdefault(_binding_scope_id(src, node), set()).add(fname)
                if pnames:
                    scopes.locals_by_scope.setdefault(node.id, set()).update(pnames)
            elif kind in JL_ASSIGNMENTS:
                if node.parent is not None and node.parent.type in (
                    "argument_list",
                    "tuple_expression",
                    "macro_argument_list",
                ):
                    continue
                asg = jl_assignment(src, node)
                if asg is None:
                    continue
                if asg.function:
                    pnames = {pname for pname, _ in jl_parameters(src, node)}
                    where_p, _ = _function_signature_info(src, node)
                    scopes.locals_by_scope.setdefault(node.id, set()).update(pnames | where_p)
                    scopes.locals_by_scope.setdefault(_binding_scope_id(src, node), set()).update(asg.names)
                elif not asg.mutation and asg.names:
                    scopes.locals_by_scope.setdefault(_binding_scope_id(src, node), set()).update(asg.names)

    def _add_all(bucket: dict[int, set[str]], sid: int, items: set[str]) -> bool:
        if not items:
            return False
        target_set = bucket.setdefault(sid, set())
        before = len(target_set)
        target_set |= items
        return len(target_set) > before

    changed = True
    while changed:
        changed = False
        for stmt in below:
            for node in walk(stmt):
                if node.type in JL_ASSIGNMENTS:
                    if node.parent is not None and node.parent.type in (
                        "argument_list",
                        "tuple_expression",
                        "macro_argument_list",
                    ):
                        continue
                    asg = jl_assignment(src, node)
                    if asg is None or asg.function or not asg.names:
                        continue
                    sid = _binding_scope_id(src, node)
                    if not asg.mutation and len(asg.names) == 1:
                        bname = asg.names[0]
                        if _expr_is_frame(src, asg.value, scopes):
                            changed |= _add_all(scopes.frames_by_scope, sid, {bname})
                            changed |= _add_all(scopes.derived_by_scope, sid, {bname})
                        val_u = jl_unwrap(asg.value)
                        if val_u.type == "call_expression" and base_name(jl_callee(src, val_u)) in ("first", "last"):
                            vpos = [a for a in jl_arguments(src, val_u) if a.position is not None]
                            if vpos and _expr_is_eachrow(src, vpos[0].value, scopes):
                                changed |= _add_all(scopes.rows_by_scope, sid, {bname})
                                changed |= _add_all(scopes.derived_by_scope, sid, {bname})
                        elif val_u.type == "index_expression":
                            inamed = jl_named(val_u)
                            if inamed and _expr_is_eachrow(src, inamed[0], scopes):
                                changed |= _add_all(scopes.rows_by_scope, sid, {bname})
                                changed |= _add_all(scopes.derived_by_scope, sid, {bname})
                    if _touches_df(src, asg.value, scopes):
                        changed |= _add_all(scopes.derived_by_scope, sid, set(asg.names))

                elif node.type == "for_binding":
                    fb_named = jl_named(node)
                    if len(fb_named) >= 2:
                        fsid = _binding_scope_id(src, node)
                        iter_expr = jl_unwrap(fb_named[-1])
                        if _touches_df(src, iter_expr, scopes):
                            changed |= _add_all(scopes.derived_by_scope, fsid, set(_target_names(src, fb_named[0])))
                        if _expr_is_eachrow(src, iter_expr, scopes):
                            target = jl_unwrap(fb_named[0])
                            if target.type == "identifier":
                                changed |= _add_all(scopes.rows_by_scope, fsid, {src.text(target)})
                            elif target.type in ("tuple_expression", "open_tuple"):
                                items = jl_named(target)
                                if len(items) == 2 and items[1].type == "identifier":
                                    changed |= _add_all(scopes.rows_by_scope, fsid, {src.text(items[1])})

                elif node.type in ("call_expression", "broadcast_call_expression"):
                    pos = [a for a in jl_arguments(src, node) if a.position is not None]
                    piped = _piped_lhs(src, node) if node.type == "call_expression" else None
                    inputs = [a.value for a in pos] + ([piped] if piped is not None else [])
                    if not inputs:
                        continue
                    # Direct call or broadcast call of an inline lambda: `(x -> ...)(df[!, COL])`.
                    if node.children:
                        callee_node = jl_unwrap(node.children[0])
                        if callee_node.type in ("arrow_function_expression", "function_definition") and any(
                            _touches_df(src, e, scopes) for e in inputs
                        ):
                            pnames = {pname for pname, _ in jl_parameters(src, callee_node)}
                            changed |= _add_all(scopes.derived_by_scope, callee_node.id, pnames)
                            if any(_expr_is_eachrow(src, e, scopes) for e in inputs):
                                changed |= _add_all(scopes.rows_by_scope, callee_node.id, pnames)

                    if any(_touches_df(src, e, scopes) for e in inputs):
                        callables: list[Node] = []
                        direct_callables: list[Node] = []
                        for a in pos:
                            fn_arg = jl_unwrap(a.value)
                            if fn_arg.type in ("arrow_function_expression", "function_definition"):
                                callables.append(fn_arg)
                                direct_callables.append(fn_arg)
                            else:
                                callables.extend(_pair_callable_nodes(src, fn_arg))
                        do_node = next((c for c in node.named_children if c.type == "do_clause"), None)
                        if do_node is not None:
                            callables.append(do_node)
                        for fn_node in callables:
                            pnames = {pname for pname, _ in jl_parameters(src, fn_node)}
                            changed |= _add_all(scopes.derived_by_scope, fn_node.id, pnames)

                        callee = base_name(jl_callee(src, node))
                        any_eachrow = any(_expr_is_eachrow(src, e, scopes) for e in inputs)
                        if callee in ROW_PREDICATE_CALLS:
                            if (
                                len(pos) >= 2
                                and _pair_parts(src, pos[0].value) is None
                                and _expr_is_frame(src, pos[1].value, scopes)
                            ):
                                fn_arg = jl_unwrap(pos[0].value)
                                if fn_arg.type in ("arrow_function_expression", "function_definition"):
                                    pnames = {pname for pname, _ in jl_parameters(src, fn_arg)}
                                    changed |= _add_all(scopes.rows_by_scope, fn_arg.id, pnames)
                            elif (
                                len(pos) == 1
                                and piped is not None
                                and _pair_parts(src, pos[0].value) is None
                                and _expr_is_frame(src, piped, scopes)
                            ):
                                fn_arg = jl_unwrap(pos[0].value)
                                if fn_arg.type in ("arrow_function_expression", "function_definition"):
                                    pnames = {pname for pname, _ in jl_parameters(src, fn_arg)}
                                    changed |= _add_all(scopes.rows_by_scope, fn_arg.id, pnames)
                            elif do_node is not None and (
                                (len(pos) == 1 and _expr_is_frame(src, pos[0].value, scopes))
                                or (not pos and piped is not None and _expr_is_frame(src, piped, scopes))
                            ):
                                pnames = {pname for pname, _ in jl_parameters(src, do_node)}
                                changed |= _add_all(scopes.rows_by_scope, do_node.id, pnames)
                        elif any_eachrow:
                            for fn_node in [*direct_callables, *([do_node] if do_node is not None else [])]:
                                pnames = {pname for pname, _ in jl_parameters(src, fn_node)}
                                changed |= _add_all(scopes.rows_by_scope, fn_node.id, pnames)
    return scopes


def _is_literal_node(src: Source, node: Node) -> bool:
    node = jl_unwrap(node)
    if jl_string(src, node) is not None or jl_number(src, node) is not None:
        return True
    if node.type in ("tuple_expression", "vector_expression"):
        items = [item for item in jl_named(node) if item.type != "assignment"]
        return bool(items) and all(_is_literal_node(src, item) for item in items)
    if node.type == "call_expression":
        callee = jl_callee(src, node) or ""
        pos = [a.value for a in jl_arguments(src, node) if a.position is not None]
        if callee in DATE_CALLS and pos:
            return all(jl_string(src, jl_unwrap(v)) is not None or jl_number(src, v) is not None for v in pos)
        if base_name(callee) in ("Ref", "Set") and len(pos) == 1:
            return _is_literal_node(src, pos[0])
    return False


def _literal_aliases(src: Source, below: Sequence[Node]) -> dict[str, tuple[int, Node]]:
    counts: Counter[str] = Counter()
    values: dict[str, tuple[int, Node]] = {}
    for stmt in below:
        inner = _unwrap_binding_stmt(stmt)
        asg = jl_assignment(src, inner)
        if (
            asg is not None
            and not asg.mutation
            and not asg.function
            and asg.operator == "="
            and len(asg.names) == 1
            and jl_unwrap(asg.target).type == "identifier"
            and _is_literal_node(src, asg.value)
        ):
            values[asg.names[0]] = (first_line(stmt), jl_unwrap(asg.value))
        for visit in visits(stmt):
            vnode, vparent = visit.node, visit.parent
            if vnode.type in JL_ASSIGNMENTS:
                if vparent is not None and vparent.type in ("argument_list", "tuple_expression", "macro_argument_list"):
                    continue
                vasg = jl_assignment(src, vnode)
                if vasg is not None:
                    for bname in vasg.names:
                        counts[bname] += 1
                    for pname, _ in jl_parameters(src, vnode):
                        counts[pname] += 1
            elif vnode.type in ("function_definition", "arrow_function_expression", "do_clause"):
                fname = _defined_head_name(src, vnode)
                if fname is not None:
                    counts[fname] += 1
                for pname, _ in jl_parameters(src, vnode):
                    counts[pname] += 1
            elif vnode.type == "for_binding":
                fb_named = jl_named(vnode)
                if fb_named:
                    for bname in _target_names(src, fb_named[0]):
                        counts[bname] += 1
    return {name: pair for name, pair in values.items() if counts[name] == 1}


def _jl_literal_values(src: Source, value: Node, *, include_strings: bool) -> list[float | str]:
    found: list[float | str] = []
    stack = [value]
    while stack:
        node = jl_unwrap(stack.pop())
        num = jl_number(src, node)
        if num is not None:
            found.append(num)
            continue
        if node.type == "string_literal":
            text = jl_string(src, node)
            if text is not None:
                if _DATE_TEXT.match(text):
                    found.append("date")
                elif include_strings and text.strip():
                    found.append(text)
            continue
        if node.type in ("tuple_expression", "vector_expression", "matrix_row"):
            items = [item for item in jl_named(node) if item.type != "assignment"]
            stack.extend(reversed(items))
            continue
        if node.type == "range_expression":
            parts = jl_named(node)
            if parts and all(jl_number(src, p) is not None for p in parts):
                stack.extend(reversed(parts))
            continue
        if node.type != "call_expression":
            continue
        callee = jl_callee(src, node) or ""
        pos = [a.value for a in jl_arguments(src, node) if a.position is not None]
        if (
            callee in DATE_CALLS
            and pos
            and all(jl_number(src, p) is not None or jl_string(src, jl_unwrap(p)) is not None for p in pos)
        ):
            found.append("date")
        elif base_name(callee) in RANGE_CALLS or base_name(callee) in ("Ref", "Set"):
            stack.extend(reversed(pos))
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


def _comparison_literal(src: Source, node: Node, aliases: Mapping[str, tuple[int, Node]], at_line: int) -> str | None:
    unwrapped = jl_unwrap(node)
    if unwrapped.type == "identifier":
        ident = src.text(unwrapped)
        alias = aliases.get(ident)
        if alias is not None and alias[0] < at_line:
            literal = alias[1]
            shown = f"{ident} = {_snippet(src, literal)}"
        else:
            return None
    else:
        literal = unwrapped
        shown = _snippet(src, unwrapped)

    text = jl_string(src, literal)
    if text is not None:
        return shown if text.strip() else None

    values = _jl_literal_values(src, literal, include_strings=True)
    if not values:
        return None
    if any(isinstance(v, str) and v != "date" for v in values):
        return shown
    if not _exempt(values):
        return shown
    return None


def _partial_comparison_touches_df(src: Source, pred_call: Node, scopes: _PlotScopes) -> bool:
    """Whether a 1-arg predicate `==("Q3")` or `in(("Q1", "Q2"))` is applied to a `df`-derived value."""
    cur: Node | None = pred_call
    while cur is not None and cur.parent is not None:
        parent = cur.parent
        ptype = parent.type
        if ptype == "parenthesized_expression":
            cur = parent
            continue
        if ptype == "unary_expression":
            op = next((c for c in parent.children if c.type == "operator"), None)
            if op is not None and src.text(op) == "!":
                cur = parent
                continue
            return False
        if ptype == "binary_expression":
            pair = _pair_parts(src, parent)
            if pair is not None:
                cur = parent
                continue
            return False
        if (
            ptype in ("call_expression", "broadcast_call_expression")
            and parent.children
            and parent.children[0].id == cur.id
        ):
            return any(_touches_df(src, a.value, scopes) for a in jl_arguments(src, parent))
        if (
            ptype == "argument_list"
            and parent.parent is not None
            and parent.parent.type in ("call_expression", "broadcast_call_expression")
        ):
            outer_call = parent.parent
            if base_name(jl_callee(src, outer_call)) == "ByRow":
                cur = outer_call
                continue
            for arg in jl_arguments(src, outer_call):
                if arg.value.id != cur.id and _touches_df(src, arg.value, scopes):
                    return True
            outer_parent = outer_call.parent
            if outer_parent is not None and outer_parent.type == "binary_expression":
                parts = _binary_parts(src, outer_parent)
                if parts is not None and parts[1] == "|>" and parts[2].id == outer_call.id:
                    return _touches_df(src, parts[0], scopes)
            return False
        break
    return False


def _column_selector_symbols(src: Source, expr: Node, *, pair_lhs_only: bool = False) -> Iterator[tuple[str, Node]]:
    """Yield `(sym_name, sym_node)` for Symbol literals inside a DataFrame column-selector expression."""
    stack: list[tuple[Node, bool]] = [(expr, pair_lhs_only)]
    while stack:
        node, lhs_only = stack.pop()
        node = jl_unwrap(node)
        sym = _symbol_name(src, node)
        if sym is not None:
            yield sym, node
            continue
        pair = _pair_parts(src, node)
        if pair is not None:
            if lhs_only:
                stack.append((pair[0], True))
            else:
                # In `src => fn => dst`, `pair[0]` is source column(s); `pair[1]` may be `fn => dst` or `dst`.
                inner_pair = _pair_parts(src, pair[1])
                if inner_pair is not None:
                    stack.append((inner_pair[1], False))
                else:
                    stack.append((pair[1], False))
                stack.append((pair[0], True))
            continue
        if node.type in ("vector_expression", "tuple_expression"):
            for item in reversed(jl_named(node)):
                if item.type != "assignment":
                    stack.append((item, lhs_only))
        elif node.type == "call_expression":
            callee = base_name(jl_callee(src, node))
            if callee in ("Not", "Between", "Cols", "All", "order"):
                for arg in reversed(jl_arguments(src, node)):
                    if arg.position is not None:
                        stack.append((arg.value, lhs_only))


def _dataframes_selector_nodes(src: Source, call: Node, scopes: _PlotScopes) -> list[tuple[Node, bool]]:
    """Column-selector `(arg_node, pair_lhs_only)` pairs in a DataFrames call."""
    callee = base_name(jl_callee(src, call))
    args = jl_arguments(src, call)
    pos = [a for a in args if a.position is not None]
    out: list[tuple[Node, bool]] = []

    if callee == "groupby":
        if len(pos) >= 2:
            out.append((pos[1].value, False))
    elif callee in ("combine", "select", "select!", "transform", "transform!"):
        for a in pos[1:]:
            out.append((a.value, False))
    elif callee in ("subset", "subset!", "rename", "rename!"):
        for a in pos[1:]:
            out.append((a.value, True))
    elif callee in ("unstack", "stack"):
        for a in pos[1:]:
            out.append((a.value, False))
    elif callee in (
        "dropmissing",
        "dropmissing!",
        "disallowmissing",
        "disallowmissing!",
        "allowmissing",
        "allowmissing!",
        "completecases",
        "nonunique",
    ):
        if len(pos) >= 2:
            out.append((pos[1].value, False))
    elif callee in FRAME_CONDITIONED_VERBS:
        if len(pos) >= 2 and _expr_is_frame(src, pos[0].value, scopes):
            out.append((pos[1].value, False))
    elif callee in ROW_PREDICATE_CALLS:
        if pos and _pair_parts(src, pos[0].value) is not None:
            out.append((pos[0].value, True))
    elif callee in FRAME_COMBINERS:
        on_arg = jl_argument(args, "on")
        if on_arg is not None:
            out.append((on_arg.value, False))
    elif callee in ("getproperty", "hasproperty", "columnindex"):
        if len(pos) >= 2 and _expr_is_frame(src, pos[0].value, scopes):
            out.append((pos[1].value, False))
    return out


def _axes_hidden(jsrc: _JuliaSource) -> bool:
    src = jsrc.source
    dec = spines = False
    for node in walk(src.root):
        if node.type == "call_expression":
            callee = base_name(jl_callee(src, node))
            if callee == "hidedecorations!":
                dec = True
            elif callee == "hidespines!":
                spines = True
    return dec and spines


def _without_padding(src: Source, value: Node) -> list[float | str]:
    unwrapped = jl_unwrap(value)
    if unwrapped.type in ("tuple_expression", "vector_expression"):
        elements = [item for item in jl_named(unwrapped) if item.type != "assignment"]
        if any(
            not _jl_literal_values(src, el, include_strings=False)
            and not (jl_unwrap(el).type == "identifier" and src.text(jl_unwrap(el)) == "nothing")
            for el in elements
        ):
            filtered: list[float | str] = []
            for el in elements:
                num = jl_number(src, el)
                if num is not None and abs(num) <= PADDING:
                    continue
                filtered.extend(_jl_literal_values(src, el, include_strings=False))
            return filtered
    return _jl_literal_values(src, value, include_strings=False)


def _coordinate_finding(src: Source, call: Node) -> Finding | None:
    callee = base_name(jl_callee(src, call))
    if not callee:
        return None
    arguments = jl_arguments(src, call)
    positional = [a.value for a in arguments if a.position is not None]
    candidates: list[Node] = []

    if callee in LIMIT_CALLS:
        vals = (
            positional[1:]
            if positional
            and jl_unwrap(positional[0]).type
            not in ("tuple_expression", "integer_literal", "float_literal", "unary_expression")
            else positional
        )
        if len(vals) > 1 and any(
            not _jl_literal_values(src, v, include_strings=False)
            and not (jl_unwrap(v).type == "identifier" and src.text(jl_unwrap(v)) == "nothing")
            for v in vals
        ):
            for v in vals:
                num = jl_number(src, v)
                if num is None or abs(num) > PADDING:
                    candidates.append(v)
        else:
            candidates.extend(vals)
    elif callee in ANNOTATION_CALLS:
        space_arg = jl_argument(arguments, "space")
        if space_arg is None or (_symbol_name(src, space_arg.value) or "") not in _NON_DATA_SPACES:
            vals = positional[1:] if positional and jl_unwrap(positional[0]).type == "identifier" else positional
            vals = [v for v in vals if jl_unwrap(v).type != "string_literal"]
            candidates.extend(vals)
            pos_kw = jl_argument(arguments, "position")
            if pos_kw is not None:
                candidates.append(pos_kw.value)

    for arg in arguments:
        if arg.name in LIMIT_KEYWORDS or arg.name in COLOR_KEYWORDS:
            candidates.append(arg.value)

    if not candidates:
        return None
    values_found: list[float | str] = []
    for cand in candidates:
        values_found.extend(_without_padding(src, cand))
    if not values_found or _exempt(values_found):
        return None
    shown = ", ".join(str(int(v) if isinstance(v, float) and v == int(v) else v) for v in values_found[:4])
    if len(values_found) > 4:
        shown += ", …"
    return Finding(
        "data-coordinate",
        first_line(call),
        f"places data coordinates by the literal{'s' if len(values_found) > 1 else ''} {shown}",
        f"`{_snippet(src, call)}` fixes the axis to the sample's range",
    )


def _enclosing_keyword_name(src: Source, visit: Visit) -> str | None:
    parent = visit.parent
    if parent is not None and parent.type == "assignment":
        grand = parent.parent
        if grand is not None and grand.type in ("argument_list", "tuple_expression"):
            named = jl_named(parent)
            if len(named) >= 2 and named[0].type == "identifier" and visit.node.id == named[-1].id:
                return src.text(named[0])
    return None


def _is_dict_pair_key(src: Source, node: Node) -> bool:
    parent = node.parent
    if parent is None or parent.type != "binary_expression":
        return False
    pair = _pair_parts(src, parent)
    if pair is None or pair[0].id != node.id:
        return False
    grand = parent.parent
    return (
        grand is not None
        and grand.type == "argument_list"
        and grand.parent is not None
        and base_name(jl_callee(src, grand.parent)) == "Dict"
    )


def _mark_seen_selector(seen: set[int], node: Node) -> None:
    seen.add(node.id)
    for sub in walk(node):
        if sub.type in ("quote_expression", "string_literal"):
            seen.add(sub.id)


def _check_literals(
    jsrc: _JuliaSource, constants: Sequence[_Constant], sample: _Sample | None, shape: Shape
) -> list[Finding]:
    src = jsrc.source
    below = jsrc.below()
    found: list[Finding] = []
    scopes = (
        _build_plot_scopes(src, below, shape)
        if sample is not None
        else _PlotScopes({}, {}, {0: {"df"}}, {}, {0: {"df"}})
    )
    aliases = _literal_aliases(src, below) if sample is not None else {}
    coordinates = not _axes_hidden(jsrc)
    modules = _makie_modules(jsrc)
    seen_coords: set[int] = set()
    seen_symbol_nodes: set[int] = set()

    for stmt in below:
        for visit in visits(stmt):
            node = visit.node
            if _in_output_call(src, node, modules):
                continue

            if node.type == "field_expression" and sample is not None:
                named = jl_named(node)
                if len(named) == 2:
                    lhs = jl_unwrap(named[0])
                    is_frame_or_row = _expr_is_frame(src, lhs, scopes) or (
                        lhs.type == "identifier" and scopes.is_row_ident(src, lhs)
                    )
                    if is_frame_or_row:
                        col = _field_member_name(src, node)
                        if col in sample.columns:
                            _mark_seen_selector(seen_symbol_nodes, named[1])
                            found.append(
                                Finding(
                                    "column-literal",
                                    first_line(node),
                                    f"reads `{src.text(node)}` instead of indexing through the column constant",
                                    "a property column lookup breaks when the user's column has another name",
                                )
                            )

            elif node.type == "index_expression" and sample is not None:
                named = jl_named(node)
                if len(named) == 2 and named[1].type == "vector_expression":
                    lhs = jl_unwrap(named[0])
                    indices = jl_named(named[1])
                    col_expr: Node | None = None
                    if _expr_is_frame(src, lhs, scopes):
                        col_expr = indices[1] if len(indices) >= 2 else (indices[0] if len(indices) == 1 else None)
                    elif lhs.type == "identifier" and scopes.is_row_ident(src, lhs) and len(indices) == 1:
                        col_expr = indices[0]
                    if col_expr is not None:
                        for sym_name, sym_node in _column_selector_symbols(src, col_expr):
                            if sym_name in sample.columns and sym_node.id not in seen_symbol_nodes:
                                _mark_seen_selector(seen_symbol_nodes, sym_node)
                                found.append(
                                    Finding(
                                        "column-literal",
                                        first_line(sym_node),
                                        f"reads `{_snippet(src, node)}` with Symbol `:{sym_name}` instead of the column constant",
                                        "a literal Symbol column selector breaks when the user's column has another name",
                                    )
                                )

            elif node.type == "string_literal":
                if node.id in seen_symbol_nodes:
                    continue
                text = jl_string(src, node)
                if text is None:
                    literal_content = "\x00".join(src.text(c) for c in node.children if c.type == "content")
                    if _STATISTIC.search(literal_content) and "%" not in literal_content:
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
                kw_name = _enclosing_keyword_name(src, visit)
                if kw_name is not None and kw_name in JULIA_STYLE_KEYWORDS:
                    continue
                is_dict_key = _is_dict_pair_key(src, node)
                if sample is not None:
                    if text in sample.columns:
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
                        and not (is_dict_key and _PROPERTY_KEY.match(text))
                    ):
                        found.append(
                            Finding(
                                "sample-literal",
                                first_line(node),
                                f"uses the literal {text!r}, a value the Data block defines",
                                f"`{_snippet(src, visit.parent or node)}` below the Data block",
                            )
                        )
                if _STATISTIC.search(text) and "%" not in text:
                    found.append(
                        Finding(
                            "statistic-text",
                            first_line(node),
                            f"states the statistic {text!r} as text",
                            "a number from the sample typed into a label",
                        )
                    )

            elif node.type == "binary_expression" and sample is not None:
                parts = _binary_parts(src, node)
                if parts is not None and parts[1] in _BINARY_COMPARISON_OPS:
                    lhs, _, rhs = parts
                    lhs_df = _touches_df(src, lhs, scopes)
                    rhs_df = _touches_df(src, rhs, scopes)
                    if lhs_df != rhs_df and (lhs_df or rhs_df):
                        other = rhs if lhs_df else lhs
                        shown = _comparison_literal(src, other, aliases, first_line(node))
                        if shown is not None:
                            found.append(
                                Finding(
                                    "df-comparison",
                                    first_line(node),
                                    f"compares df with the literal {shown}",
                                    f"`{_snippet(src, node)}` selects a sample value",
                                )
                            )

            elif node.type in ("call_expression", "broadcast_call_expression"):
                if sample is not None and node.type == "call_expression":
                    for sel_node, lhs_only in _dataframes_selector_nodes(src, node, scopes):
                        for sym_name, sym_node in _column_selector_symbols(src, sel_node, pair_lhs_only=lhs_only):
                            if sym_name in sample.columns and sym_node.id not in seen_symbol_nodes:
                                _mark_seen_selector(seen_symbol_nodes, sym_node)
                                found.append(
                                    Finding(
                                        "column-literal",
                                        first_line(sym_node),
                                        f"passes Symbol `:{sym_name}` to `{base_name(jl_callee(src, node))}(...)` instead of the column constant",
                                        "a literal Symbol column selector breaks when the user's column has another name",
                                    )
                                )

                if sample is not None:
                    callee_name = base_name(jl_callee(src, node))
                    if callee_name in _CALL_COMPARISON_OPS:
                        pos_args = [a for a in jl_arguments(src, node) if a.position is not None and not a.splat]
                        if len(pos_args) == 2:
                            lhs, rhs = pos_args[0].value, pos_args[1].value
                            lhs_df = _touches_df(src, lhs, scopes)
                            rhs_df = _touches_df(src, rhs, scopes)
                            if lhs_df != rhs_df and (lhs_df or rhs_df):
                                other = rhs if lhs_df else lhs
                                shown = _comparison_literal(src, other, aliases, first_line(node))
                                if shown is not None:
                                    found.append(
                                        Finding(
                                            "df-comparison",
                                            first_line(node),
                                            f"compares df with the literal {shown}",
                                            f"`{_snippet(src, node)}` selects a sample value",
                                        )
                                    )
                        elif len(pos_args) == 1 and node.type == "call_expression":
                            shown = _comparison_literal(src, pos_args[0].value, aliases, first_line(node))
                            if shown is not None and _partial_comparison_touches_df(src, node, scopes):
                                found.append(
                                    Finding(
                                        "df-comparison",
                                        first_line(node),
                                        f"compares df with the literal {shown}",
                                        f"`{_snippet(src, visit.parent or node)}` selects a sample value",
                                    )
                                )

                if coordinates:
                    coord = _coordinate_finding(src, node)
                    if coord is not None and (coord.line or 0) not in seen_coords:
                        seen_coords.add(coord.line or 0)
                        found.append(coord)

    return found


# rule 5: palette -----------------------------------------------------------------------------


def _is_literal_index_bound(src: Source, node: Node) -> bool:
    node = jl_unwrap(node)
    if jl_number(src, node) is not None:
        return True
    return node.type == "identifier" and src.text(node) in ("begin", "end")


def _is_end(src: Source, node: Node) -> bool:
    node = jl_unwrap(node)
    return node.type == "identifier" and src.text(node) == "end"


def _read_names(src: Source) -> set[str]:
    """The names the file reads for their colours: every identifier lookup but those on an assignment's left side
    (`const X = ...`, `const X::Vector{String} = ...`) and the lone argument of `length(...)`, which counts entries
    and colours nothing. An alias's right side (`p = IMPRINT_PALETTE`, `a, b = IMPRINT_PALETTE`) counts only when
    one of its names does (`alias_closure`)."""
    targets = {
        node.id
        for visit in visits(src.root)
        if visit.node.type == "assignment" and jl_named(visit.node)
        for node in walk(jl_named(visit.node)[0])
    }
    aliases: list[tuple[str, tuple[str, ...]]] = []
    for visit in visits(src.root):
        if visit.parent is not None and visit.parent.type in (
            "argument_list",
            "tuple_expression",
            "macro_argument_list",
        ):
            continue  # a keyword argument or a named tuple's field passes the value on: a use
        assignment = jl_assignment(src, visit.node)
        if assignment is None or assignment.mutation or assignment.function or assignment.operator != "=":
            continue
        value = jl_unwrap(assignment.value)
        if value.type == "identifier" and assignment.names:
            aliases.append((src.text(value), assignment.names))
            targets.add(value.id)
    reads: set[str] = set()
    for visit in visits(src.root):
        node, parent = visit.node, visit.parent
        if node.id in targets:
            continue
        if (
            parent is not None
            and parent.type == "argument_list"
            and len(jl_named(parent)) == 1
            and parent.parent is not None
            and parent.parent.type == "call_expression"
            and jl_callee(src, parent.parent) == "length"
        ):
            continue
        if jl_is_lookup(src, visit):
            reads.add(src.text(node))
    return alias_closure(reads, aliases)


def _is_literal_palette_slice_expr(src: Source, expr: Node) -> bool:
    """Whether a subscript index expression selects a fixed multi-element slice (`1:3`, `[1, 3]`).

    A range that stops at `end` is open: `IMPRINT_PALETTE[2:end]` drops a position whatever the data, as Python's
    `IMPRINT[1:]` and R's `IMPRINT_PALETTE[-1]` do, and both pass there."""
    val = jl_unwrap(expr)
    if val.type == "range_expression":
        parts = jl_named(val)
        if parts and _is_end(src, parts[-1]):
            return False
        return len(parts) >= 2 and all(_is_literal_index_bound(src, p) for p in parts)
    if val.type in ("vector_expression", "tuple_expression"):
        items = [item for item in jl_named(val) if item.type != "assignment"]
        return bool(items) and all(_is_literal_index_bound(src, item) for item in items)
    if val.type == "call_expression":
        callee = base_name(jl_callee(src, val))
        if callee in ("collect", "range"):
            args = jl_arguments(src, val)
            return (
                bool(args)
                and not any(a.splat for a in args)
                and all(
                    _is_literal_index_bound(src, a.value) or _is_literal_palette_slice_expr(src, a.value) for a in args
                )
            )
    return False


def _check_palette(jsrc: _JuliaSource, color: DataRole | None) -> list[Finding]:
    src = jsrc.source
    found: list[Finding] = []
    canonical = [entry.upper() for entry in IMPRINT]
    palette = jsrc.regions.imprint or next(
        (p for p in jsrc.regions.palettes if p.entries[0].upper() == canonical[0] and not is_ramp_name(p.name)), None
    )
    palette_names = set(IMPRINT_NAMES) | ({palette.name} if palette is not None else set())
    role = color.name if color is not None else None

    if color is not None:
        reads = _read_names(src)
        palette_read = palette is not None and bool(reads & palette_names)
        if color.required and not palette_read and not any(is_ramp_name(name) for name in reads):
            observed, cause = missing_palette_finding(color.name, palette.name if palette is not None else None)
            line = palette.span.first_line if palette is not None else None
            found.append(Finding("palette", line, observed, cause))
        if palette is not None:
            entries = [entry.upper() for entry in palette.entries]
            if entries != canonical:
                what = (
                    f"lists {len(entries)} of 8 positions"
                    if entries == canonical[: len(entries)]
                    else "lists the Imprint colors out of canonical order"
                )
                cause = (
                    f"a palette sized to the sample's `{role}` values"
                    if role is not None
                    else "the Imprint palette must list all 8 positions in canonical order"
                )
                found.append(Finding("palette", palette.span.first_line, f"`{palette.name}` {what}", cause))

    for visit in visits(src.root):
        node, parent = visit.node, visit.parent
        if node.type == "index_expression":
            named = jl_named(node)
            if len(named) == 2 and named[1].type == "vector_expression":
                target = jl_unwrap(named[0])
                if target.type == "identifier" and src.text(target) in palette_names:
                    indices = jl_named(named[1])
                    if len(indices) == 1 and _is_literal_palette_slice_expr(src, indices[0]):
                        found.append(
                            Finding(
                                "palette",
                                first_line(node),
                                f"slices the palette to a fixed size with `{_snippet(src, node)}`",
                                "a literal slice sized to the sample's groups",
                            )
                        )
        elif node.type == "call_expression":
            callee = base_name(jl_callee(src, node))
            if callee in _PALETTE_SLICE_CALLS:
                args = jl_arguments(src, node)
                pos = [a for a in args if a.position is not None]
                if len(pos) >= 2:
                    first_val = jl_unwrap(pos[0].value)
                    if first_val.type == "identifier" and src.text(first_val) in palette_names:
                        second_val = pos[1].value
                        is_fixed = (
                            jl_number(src, second_val) is not None
                            if callee in ("first", "last")
                            else _is_literal_palette_slice_expr(src, second_val)
                        )
                        if is_fixed:
                            found.append(
                                Finding(
                                    "palette",
                                    first_line(node),
                                    f"slices the palette to a fixed size with `{_snippet(src, node)}`",
                                    "a literal slice sized to the sample's groups",
                                )
                            )
        elif node.type in JL_ASSIGNMENTS:
            if parent is not None and parent.type in ("argument_list", "tuple_expression", "macro_argument_list"):
                continue
            asg = jl_assignment(src, node)
            if asg is not None and not asg.mutation and not asg.function:
                rhs = jl_unwrap(asg.value)
                lhs = jl_unwrap(asg.target)
                if (
                    rhs.type == "identifier"
                    and src.text(rhs) in palette_names
                    and (lhs.type in ("open_tuple", "tuple_expression") or len(asg.names) >= 2)
                ):
                    found.append(
                        Finding(
                            "palette",
                            first_line(node),
                            f"destructures `{src.text(rhs)}` into {len(asg.names)} names with `{_snippet(src, node)}`",
                            "fixed names sized to the sample's groups",
                        )
                    )
    return found


# report and CLI ------------------------------------------------------------------------------


def run_report(plots: Path) -> list[tuple[Path, Record]]:
    """Run `check` over every `*/implementations/julia/makie.jl` under `plots`."""
    paths = sorted(plots.glob("*/implementations/julia/makie.jl"))
    return [(path, check(path)) for path in paths]


def format_report(results: Sequence[tuple[Path, Record]]) -> str:
    """Summarize pass/fail/excluded counts and per-rule-class findings across the Julia catalogue."""
    counts: Counter[str] = Counter()
    classes: dict[str, int] = dict.fromkeys(RULE_ORDER, 0)
    shapes: Counter[str] = Counter()
    for _, record in results:
        counts[record.status] += 1
        shapes[record.shape] += 1
        for cls in record.classes():
            classes[cls] += 1
    total = sum(counts.values())
    out = [
        "| Library | Files | Pass | Fail | Excluded |",
        "|---|---|---|---|---|",
        f"| {LIBRARY} | {total} | {counts['pass']} | {counts['fail']} | {counts['excluded']} |",
        f"| **all** | {total} | {counts['pass']} | {counts['fail']} | {counts['excluded']} |",
        "",
        "Files with a finding, per rule class:",
        "",
        f"| Rule | Class | {LIBRARY} | All |",
        "|---|---|---|---|",
    ]
    for cls in RULE_ORDER:
        rule = RULE_CLASSES[cls]
        label = f"{cls} (advisory)" if rule.advisory else cls
        count = classes[cls]
        out.append(f"| {rule.rule} | {label} | {count} | {count} |")
    if shapes:
        out += ["", "Specs per shape: " + ", ".join(f"{k} {v}" for k, v in sorted(shapes.items()))]
    return "\n".join(out)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point supporting `check` and `report`."""
    parser = argparse.ArgumentParser(
        prog="python -m agents.anyplot.code.profiles.julia.form",
        description="Check Julia (Makie) implementations against the adaptable-code rules.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    check_cmd = sub.add_parser("check", help="check one implementation file")
    check_cmd.add_argument("source", type=Path)
    check_cmd.add_argument("--spec", type=Path, default=None, help="specification.md (default: the catalogue's)")
    check_cmd.add_argument("--spec-id", default=None)
    check_cmd.add_argument("--out", type=Path, default=None, help="write the record as JSON here")

    report_cmd = sub.add_parser("report", help="check every Julia implementation under plots/")
    report_cmd.add_argument("plots", type=Path)
    report_cmd.add_argument("--sample", type=int, default=0, help="print N random findings per rule class")
    report_cmd.add_argument("--seed", type=int, default=1)
    report_cmd.add_argument("--json", action="store_true", help="print every record as JSON lines")
    args = parser.parse_args(argv)

    if args.command == "check":
        try:
            record = check(args.source, args.spec, spec_id=args.spec_id)
        except OSError as exc:
            print(f"::error::adaptability check cannot read its input: {exc}")
            return 2
        payload = json.dumps(record.to_dict(), ensure_ascii=False)
        if args.out is not None:
            args.out.write_text(payload + "\n", encoding="utf-8")
        print(payload)
        for line in record.defect_lines():
            print(line)
        return 1 if record.status == "fail" else 0

    if not args.plots.is_dir():
        print(f"::error::adaptability report directory not found: {args.plots}")
        return 2
    try:
        results = run_report(args.plots)
    except OSError as exc:
        print(f"::error::adaptability report cannot read its input: {exc}")
        return 2
    if args.json:
        for path, record in results:
            print(json.dumps({"file": str(path), **record.to_dict()}, ensure_ascii=False))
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
