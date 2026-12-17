"""Static adaptable-code form checker for R (ggplot2) implementations.

The R counterpart of `core/adaptability.py`, built over tree-sitter (`treesitter.py`)
and `core.spec_roles` so both languages share `Record`, `Finding`, `RULE_CLASSES`, and
the JSON/report format without adding tree-sitter or `agents/` imports to `core/`.

The convention (`prompts/adaptable-code.md`, `prompts/library/ggplot2.md`) expects:

1. Layout (`layout`): exactly one block between column-0 `# Data` and `# Plot` strict
   markers (`core.adaptability.DATA_MARKER`, `PLOT_MARKER`), ending in a top-level
   statement binding `df` (`df <- …`, `df = …` or `… -> df`; skipped for the `generated`
   shape), with no plotting/styling call (`ggplot`, `geom_*`, `theme`, `scale_*`,
   `ggsave`) inside the block or run above it (function bodies and the theme setup calls
   `theme_set`, `theme_update` and `theme_replace` excepted), and no theme token (a
   `THEME`-derived name or a head name holding a hex color, such as the palette) read
   inside the block; files with syntax errors also fail here.
2. Columns (`columns`): for `table` and `network` specs, every required non-computed
   column-valued role has one string constant (`c(...)` of strings for variadic roles)
   above `# Data` with `# role: <role>`; no `# role:` comment names an unknown or
   malformed role (`# role: extra` is allowed).
3. Interface (`interface`): below `# Plot` (skipped for `generated`), no object bound
   inside the Data block other than `df` (and `nodes` for `network`) is read before
   every path rebinds it. A lookup R resolves elsewhere is no read: a call of a name
   the block binds to a non-function, a name in a `formula =` argument or in
   `after_stat()`, and a name inside a data mask that is a column of a frame.
4. Literals below `# Plot`:
   - `column-literal`: a column name of the sample written below `# Plot` instead of its
     constant—quoted string, `df$Col` / `.data$Col`, or bare column symbol inside
     `aes(...)`, `vars(...)`, `facet_wrap(...)`, `facet_grid(...)`, or a dplyr/tidyr
     verb;
   - `df-comparison`: `df`, a name derived from `df`, `.data`, or a bare column inside an
     NSE verb compared with a non-exempt literal (`==`, `!=`, `%in%`), including through
     a single-assigned literal alias;
   - advisory (`sample-literal`, `statistic-text`, `data-coordinate`): sample values,
     literal statistics, and literal data coordinates derived cheaply from `coupling.py`.
5. Palette (`palette`): when the spec has a required colour-driving role, the code reads the
   `IMPRINT` vector or an Imprint ramp (`core.adaptability.is_ramp_name`: `SEQ_MARKS`,
   `DIV_MID_MARKS`); a vector declared and never read is no use. A declared palette lists all
   eight colors in canonical order (`core.palette`); across any spec, no literal slice of
   the palette (`IMPRINT[1:3]`, `c(1, 2)`, `head(...)`). A single position
   (`IMPRINT[1]`, the semantic red `IMPRINT[5]`) stays allowed, as in Python.

`count-literal` and `constants` remain unimplemented here and do not affect `status`.

Usage as CLI::

    python -m agents.anyplot.code.profiles.r.form check plots/area-basic/implementations/r/ggplot2.R
    python -m agents.anyplot.code.profiles.r.form report plots/ [--json] [--sample 10]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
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
    COMMENTS,
    R_ASSIGNMENTS,
    Argument,
    Source,
    Visit,
    column,
    comments,
    first_line,
    last_line,
    r_argument,
    r_arguments,
    r_assignment,
    r_callee,
    r_identifier,
    r_is_lookup,
    r_number,
    r_operator,
    r_string_value,
    r_unwrap,
    statements,
    syntax_problems,
    visits,
    walk,
)
from .coupling import (
    ANNOTATE_KEYWORDS,
    COLOR_SCALE,
    COLOR_SCALE_KEYWORDS,
    COORD_LIMITS,
    DATE_CALLS,
    LIMIT_CALLS,
    REFERENCE_LINES,
    SCALE_LIMITS,
)
from .coupling import RANGE_CALLS as _COUPLING_RANGE_CALLS
from .regions import HEX_COLOR, IMPRINT_NAMES, LEFT_ASSIGNMENTS, SAVE_NAMES, Regions, find_regions


LIBRARY = "ggplot2"
R_CHECKER_VERSION = 2
"""Stamped into every R record instead of the Python checker's version, so the two evolve apart; bump it when
an R rule changes what a file gets. Version 2: rule 5 accepts a ramp read and needs the palette read."""
REPO_ROOT = Path(__file__).resolve().parents[5]
PLOTS_DIR = REPO_ROOT / "plots"

_SNIPPET_CHARS = 60
_PIPE_OPS = frozenset({"|>", "%>%"})
_COMPARISON_OPS = frozenset({"==", "!=", "%in%"})
_SLICE_CALLS = frozenset({"c", "seq", "seq_len", "seq.int"})
_STATISTIC = re.compile(r"(?<![\w.])(?:r|R|R²|R\^2|ρ|τ|p|n|μ|σ)\s*(?:=|≈|~|<|>|≤|≥)\s*[-−+]?\.?\d")
_DATE_TEXT = re.compile(r"^\d{4}-\d{2}(?:-\d{2})?(?:[ T]\d{2}:\d{2}(?::\d{2})?)?$")
_PROPERTY_KEY = re.compile(r"^[a-z_][a-z0-9_]*$")

NSE_AESTHETIC_CALLS = frozenset({"aes", "vars", "facet_wrap", "facet_grid"})
TABLE_DPLYR_VERBS = frozenset(
    {
        "filter",
        "mutate",
        "transmute",
        "summarise",
        "summarize",
        "reframe",
        "arrange",
        "select",
        "rename",
        "relocate",
        "group_by",
        "count",
        "add_count",
        "tally",
        "add_tally",
        "distinct",
        "pull",
        "slice_min",
        "slice_max",
        "slice_head",
        "slice_tail",
        "slice",
        "pivot_longer",
        "pivot_wider",
        "drop_na",
        "separate",
        "separate_wider_delim",
        "unite",
        "complete",
        "expand",
        "fill",
        "nest",
        "unnest",
        "subset",
        "transform",
    }
)
HELPER_DPLYR_VERBS = frozenset({"across", "if_any", "if_all", "c_across", "pick", "case_when", "case_match"})
DPLYR_VERBS = TABLE_DPLYR_VERBS | HELPER_DPLYR_VERBS
NSE_CALLS = NSE_AESTHETIC_CALLS | DPLYR_VERBS

ENV_PRONOUN_CALLS = frozenset({"all_of", "any_of"})
STAT_HELPER_CALLS = frozenset({"after_stat", "after_scale", "stage"})
THEME_SETUP_CALLS = frozenset({"theme_set", "theme_update", "theme_replace"})
THEME_CALL = frozenset({"theme"})
TITLE_CALLS = frozenset({"labs", "xlab", "ylab", "ggtitle"})
COUNT_VERBS = frozenset({"count", "add_count", "tally", "add_tally"})
FORMULA_AESTHETICS = frozenset({"x", "y"})
FUNCTION_FACTORIES = frozenset(
    {
        "approxfun",
        "splinefun",
        "ecdf",
        "stepfun",
        "Vectorize",
        "Negate",
        "colorRamp",
        "colorRampPalette",
        "partial",
        "compose",
        "col_numeric",
        "col_factor",
        "col_bin",
        "col_quantile",
        "gradient_n_pal",
        "div_gradient_pal",
        "seq_gradient_pal",
        "rescale_pal",
        "hue_pal",
        "brewer_pal",
        "viridis_pal",
        "manual_pal",
        "area_pal",
    }
)
FRAME_BUILDERS = frozenset(
    {
        "tibble",
        "tibble_row",
        "data_frame",
        "data.frame",
        "as_tibble",
        "as.data.frame",
        "tribble",
        "expand.grid",
        "expand_grid",
        "crossing",
        "mutate",
        "transmute",
        "summarise",
        "summarize",
        "rename",
    }
)
FRAME_COMBINERS = frozenset(
    {
        "rbind",
        "cbind",
        "bind_rows",
        "bind_cols",
        "merge",
        "left_join",
        "right_join",
        "inner_join",
        "full_join",
        "semi_join",
        "anti_join",
        "as.data.frame",
        "as_tibble",
    }
)
FRAME_RETURNING_VERBS = TABLE_DPLYR_VERBS | FRAME_BUILDERS | FRAME_COMBINERS | frozenset({"ungroup"})
FRAME_CONTROL_ARGS = frozenset(
    {"row.names", "check.rows", "check.names", "fix.empty.names", "stringsAsFactors", "rownames", "KEEP.OUT.ATTRS"}
)
_COMBINER_CONTROL_ARGS = FRAME_CONTROL_ARGS | frozenset(
    {
        "by",
        "suffix",
        "copy",
        "keep",
        "na_matches",
        "multiple",
        "unmatched",
        "relationship",
        ".id",
        ".name_repair",
        "deparse.level",
        "make.row.names",
        "factor.exclude",
        "all",
        "all.x",
        "all.y",
        "sort",
        "incomparables",
        "no.dups",
    }
)

R_STYLE_KEYWORDS = STYLE_KEYWORDS | frozenset(
    {
        "orientation",
        "direction",
        "guide",
        "scales",
        "space",
        "dir",
        "linetype",
        "fontface",
        "face",
        "lineend",
        "linejoin",
        "clip",
        "oob",
        "na.rm",
        "inherit.aes",
        "show.legend",
        "device",
        "filename",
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
    frame_columns: set[str]
    """Columns of every frame the block builds, df's lineage or not: what a data mask can resolve."""


@dataclass
class _RSource:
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
    """Check one R catalogue file; the spec defaults to `plots/<spec>/specification.md` next to it."""
    impl_path = Path(path)
    resolved_spec = Path(spec_path) if spec_path is not None else impl_path.parents[2] / "specification.md"
    resolved_id, roles, shape = spec_context(resolved_spec, spec_id)
    return check_source(impl_path.read_text(encoding="utf-8"), resolved_id, roles=roles, shape=shape)


def check_source(
    source: str, spec_id: str, *, roles: Sequence[DataRole] | None = None, shape: Shape | None = None
) -> Record:
    """Check an R implementation source string against `spec_id`'s roles and data shape."""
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
        version=R_CHECKER_VERSION,
    )
    if resolved_shape == "excluded":
        return record

    src = Source(source, "r")
    problems = syntax_problems(src.tree, limit=1)
    if problems:
        record.findings.append(Finding("layout", problems[0].line, "does not parse", problems[0].message()))
        return record

    rsrc = _build_source(src)
    record.block = rsrc.block
    constants = column_constants(src)
    record.constants = {constant.role: constant.name for constant in constants if constant.role != EXTRA_ROLE}

    record.findings.extend(_check_layout(rsrc, resolved_shape))
    record.findings.extend(_check_columns(rsrc, constants, resolved_roles, resolved_shape))
    sample = _extract_sample(rsrc, constants) if rsrc.block is not None else None
    if sample is not None and resolved_shape != "generated":
        record.findings.extend(_check_interface(rsrc, resolved_shape, sample))
    record.findings.extend(_check_literals(rsrc, constants, sample))
    record.findings.extend(_check_palette(rsrc, color))
    return record


def _build_source(src: Source) -> _RSource:
    markers: dict[str, list[int]] = {"data": [], "plot": [], "constants": []}
    for node in src.root.children:
        if node.type != "comment" or column(node) != 0:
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
    return _RSource(source=src, regions=find_regions(src), top=statements(src.root), markers=markers, block=block)


def _snippet(src: Source, node: Node) -> str:
    text = " ".join(src.text(node).split())
    return text if len(text) <= _SNIPPET_CHARS else text[: _SNIPPET_CHARS - 1] + "…"


# rule 1: layout ------------------------------------------------------------------------------


def _is_banned_plot_call(src: Source, node: Node, *, inside_block: bool) -> str | None:
    if node.type != "call":
        return None
    callee = r_callee(src, node)
    if callee is None:
        return None
    base = callee.rsplit(":", 1)[-1]
    if base in {"ggplot", "theme", "ggsave"} or base.startswith(("geom_", "scale_")):
        return callee
    if inside_block and (base == "theme_set" or base.startswith("theme_")):
        return callee
    return None


def _head_plot_call(src: Source, stmt: Node) -> tuple[Node, str] | None:
    """The first plotting call a head statement runs: `(node, callee)`, or None.

    A function body runs only when called, and the theme setup calls (`theme_set`) are the
    library's setup, like `seaborn.set_theme` for the Python checker, so neither is entered.
    """
    stack = [stmt]
    while stack:
        node = stack.pop()
        if node.type == "function_definition":
            continue
        if node.type == "call":
            if (r_callee(src, node) or "").rsplit(":", 1)[-1] in THEME_SETUP_CALLS:
                continue
            callee = _is_banned_plot_call(src, node, inside_block=False)
            if callee is not None:
                return node, callee
        stack.extend(reversed(node.children))
    return None


def _theme_tokens(rsrc: _RSource) -> set[str]:
    """`THEME`, names the head derives from it, and head names holding a hex color, such as the palette."""
    src = rsrc.source
    tokens = {"THEME"} | {token.name for token in rsrc.regions.theme_tokens}
    changed = True
    while changed:
        changed = False
        for stmt in rsrc.head():
            asg = r_assignment(src, stmt)
            if asg is None or asg.name is None or asg.name in tokens or r_unwrap(asg.target).type != "identifier":
                continue
            hexes = any(
                node.type == "string" and HEX_COLOR.fullmatch(r_string_value(src, node) or "") is not None
                for node in walk(asg.value)
            )
            if hexes or _lookup_names_in(src, asg.value) & tokens:
                tokens.add(asg.name)
                changed = True
    return tokens


def _binds_df(src: Source, stmt: Node) -> bool:
    asg = r_assignment(src, stmt)
    return asg is not None and asg.name == "df" and (asg.operator in LEFT_ASSIGNMENTS or asg.operator == "->")


def _check_layout(rsrc: _RSource, shape: Shape) -> list[Finding]:
    src = rsrc.source
    found: list[Finding] = []
    data = rsrc.markers["data"]

    if not data:
        found.append(
            Finding(
                "layout",
                None,
                "the file has no column-0 # Data marker",
                "the data generation is not marked as one block",
            )
        )
    elif rsrc.block is None:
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
    # Further `# Plot` comments are section comments: the block closes at the first one
    # after `# Data`, as in core/adaptability.py, and the convention leaves other comments free.

    for stmt in rsrc.head():
        head_call = _head_plot_call(src, stmt)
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

    if rsrc.block is None:
        return found

    body = rsrc.block_body()
    if not body:
        found.append(Finding("layout", rsrc.block[0], "opens an empty Data block", "nothing between the markers"))
        return found

    tokens = _theme_tokens(rsrc)
    for stmt in body:
        for visit in visits(stmt):
            node = visit.node
            callee = _is_banned_plot_call(src, node, inside_block=True)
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
            if r_is_lookup(visit):
                name = r_identifier(src, node)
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
                    "the block does not end in one tidy tibble df",
                )
            )
    return found


# rule 2: columns -----------------------------------------------------------------------------


def column_constants(src: Source) -> list[Constant]:
    """Top-level single-name assignments with a `# role:` comment on one of their lines."""
    by_line: dict[int, str] = {}
    for node in comments(src.root):
        if column(node) > 0:
            match = ROLE_COMMENT.match(src.text(node))
            if match:
                by_line[first_line(node)] = match.group("rest").split("#", 1)[0].strip()

    constants: list[Constant] = []
    for stmt in statements(src.root):
        asg = r_assignment(src, stmt)
        if asg is None or asg.operator not in LEFT_ASSIGNMENTS or asg.target.type != "identifier" or asg.name is None:
            continue
        role = next((by_line[line] for line in range(first_line(stmt), last_line(stmt) + 1) if line in by_line), None)
        if role is not None:
            constants.append(Constant(name=asg.name, role=role, value=asg.value, line=first_line(stmt)))
    return constants


_column_constants = column_constants


def r_string_vector(src: Source, node: Node) -> tuple[str, ...] | None:
    """Strings of an unnamed `c("a", "b", ...)` vector literal, or None."""
    node = r_unwrap(node)
    if node.type != "call" or r_callee(src, node) != "c":
        return None
    arguments = r_arguments(src, node)
    if not arguments:
        return None
    values: list[str] = []
    for argument in arguments:
        if argument.name is not None or argument.value is None:
            return None
        text = r_string_value(src, r_unwrap(argument.value))
        if text is None:
            return None
        values.append(text)
    return tuple(values)


_r_string_vector = r_string_vector


def _check_columns(
    rsrc: _RSource, constants: Sequence[_Constant], roles: Sequence[DataRole], shape: Shape
) -> list[Finding]:
    src = rsrc.source
    found: list[Finding] = []
    by_name = {role.name: role for role in roles}
    seen: dict[str, _Constant] = {}
    data = rsrc.markers["data"]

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
        value_node = r_unwrap(constant.value)
        if variadic:
            ok = _r_string_vector(src, value_node) is not None
        else:
            ok = r_string_value(src, value_node) is not None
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
                    rsrc.block[0] if rsrc.block else None,
                    f"has no column constant for the required role{'s' if len(missing) > 1 else ''} "
                    + ", ".join(f"`{name}`" for name in missing),
                    "column names are typed where they are used instead of once, above the block",
                )
            )
    return found


# sample extraction ---------------------------------------------------------------------------


def _unwrap_bang_bang(src: Source, node: Node) -> str | None:
    """Unwrap `!!NAME` to the identifier `NAME`, else None."""
    first = r_unwrap(node)
    if first.type != "unary_operator" or r_operator(src, first) != "!":
        return None
    rhs1 = first.child_by_field_name("rhs")
    if rhs1 is None:
        return None
    second = r_unwrap(rhs1)
    if second.type != "unary_operator" or r_operator(src, second) != "!":
        return None
    rhs2 = second.child_by_field_name("rhs")
    if rhs2 is None:
        return None
    return r_identifier(src, r_unwrap(rhs2))


def _collect_builder_columns(src: Source, call: Node, top_strings: Mapping[str, str], columns: set[str]) -> None:
    callee = (r_callee(src, call) or "").rsplit(":", 1)[-1]
    if callee not in FRAME_BUILDERS:
        return
    for arg in r_arguments(src, call):
        if arg.name is not None:
            if not arg.name.startswith(".") and arg.name not in FRAME_CONTROL_ARGS:
                columns.add(arg.name)
            continue
        if arg.value is None:
            continue
        val = r_unwrap(arg.value)
        if val.type == "binary_operator" and r_operator(src, val) == ":=":
            lhs = val.child_by_field_name("lhs")
            if lhs is None:
                continue
            lhs_u = r_unwrap(lhs)
            if lhs_u.type == "string":
                text = r_string_value(src, lhs_u)
                if text:
                    columns.add(text)
            elif lhs_u.type == "identifier":
                ident = r_identifier(src, lhs_u)
                if ident:
                    columns.add(ident)
            else:
                ident = _unwrap_bang_bang(src, lhs_u)
                if ident and ident in top_strings:
                    columns.add(top_strings[ident])
        elif callee == "tribble" and val.type == "unary_operator" and r_operator(src, val) == "~":
            rhs = val.child_by_field_name("rhs")
            if rhs is not None:
                rhs_u = r_unwrap(rhs)
                col = r_identifier(src, rhs_u) or r_string_value(src, rhs_u)
                if col:
                    columns.add(col)


def _trace_frame_expr(src: Source, expr: Node, top_strings: Mapping[str, str], cols: set[str], deps: set[str]) -> None:
    """Collect columns constructed in `expr` and upstream frame variables combined or piped into it."""
    stack = [expr]
    while stack:
        node = r_unwrap(stack.pop())
        if node.type == "identifier":
            ident = r_identifier(src, node)
            if ident:
                deps.add(ident)
        elif node.type in ("subset", "subset2"):
            fn = node.child_by_field_name("function")
            if fn is not None:
                stack.append(fn)
        elif node.type == "binary_operator" and r_operator(src, node) in _PIPE_OPS:
            lhs = node.child_by_field_name("lhs")
            rhs = node.child_by_field_name("rhs")
            if lhs is not None:
                stack.append(lhs)
            if rhs is not None:
                stack.append(rhs)
        elif node.type == "call":
            callee = (r_callee(src, node) or "").rsplit(":", 1)[-1]
            if callee in FRAME_BUILDERS:
                _collect_builder_columns(src, node, top_strings, cols)
            if callee in FRAME_COMBINERS:
                for arg in r_arguments(src, node):
                    if arg.value is None or (arg.name is not None and arg.name in _COMBINER_CONTROL_ARGS):
                        continue
                    arg_u = r_unwrap(arg.value)
                    if arg_u.type == "call" and (r_callee(src, arg_u) or "").rsplit(":", 1)[-1] == "list":
                        stack.extend(inner.value for inner in r_arguments(src, arg_u) if inner.value is not None)
                    else:
                        stack.append(arg.value)
            elif callee in TABLE_DPLYR_VERBS or callee == "ungroup":
                args = r_arguments(src, node)
                data_arg = r_argument(args, ".data") or r_argument(args, "data")
                if data_arg is None and not _is_piped_rhs(src, node):
                    positional = [a for a in args if a.name is None]
                    data_arg = positional[0] if positional else None
                if data_arg is not None and data_arg.value is not None:
                    stack.append(data_arg.value)


def _record_frame_stmt(
    src: Source,
    stmt: Node,
    top_strings: Mapping[str, str],
    frame_cols: dict[str, set[str]],
    frame_deps: dict[str, set[str]],
) -> None:
    for node in walk(stmt):
        asg = r_assignment(src, node)
        if asg is None or asg.name is None:
            continue
        cols = frame_cols.setdefault(asg.name, set())
        deps = frame_deps.setdefault(asg.name, set())
        target = r_unwrap(asg.target)
        if target.type == "extract_operator":
            lhs, op, rhs = (
                target.child_by_field_name("lhs"),
                target.child_by_field_name("operator"),
                target.child_by_field_name("rhs"),
            )
            if lhs is not None and op is not None and rhs is not None and src.text(op) == "$":
                frame_name = r_identifier(src, r_unwrap(lhs))
                if frame_name is not None:
                    col = r_identifier(src, rhs) or r_string_value(src, rhs)
                    if col:
                        frame_cols.setdefault(frame_name, set()).add(col)
        elif target.type in ("subset", "subset2"):
            fn = target.child_by_field_name("function")
            if fn is not None:
                frame_name = r_identifier(src, r_unwrap(fn))
                if frame_name is not None:
                    for arg in r_arguments(src, target):
                        if arg.value is not None:
                            text = r_string_value(src, r_unwrap(arg.value))
                            if text:
                                frame_cols.setdefault(frame_name, set()).add(text)
        elif target.type == "call" and (r_callee(src, target) or "") in ("names", "colnames"):
            vec = _r_string_vector(src, asg.value)
            if vec is not None:
                cols.update(vec)
            else:
                single = r_string_value(src, r_unwrap(asg.value))
                if single:
                    cols.add(single)
        if target.type == "identifier":
            _trace_frame_expr(src, asg.value, top_strings, cols, deps)


def _extract_sample(rsrc: _RSource, constants: Sequence[_Constant]) -> _Sample:
    src = rsrc.source
    columns: set[str] = set()
    top_strings: dict[str, str] = {}

    for stmt in rsrc.top:
        if rsrc.block is not None and first_line(stmt) >= rsrc.block[1]:
            break
        asg = r_assignment(src, stmt)
        if asg is not None and asg.operator in LEFT_ASSIGNMENTS and asg.target.type == "identifier" and asg.name:
            text = r_string_value(src, r_unwrap(asg.value))
            if text is not None:
                top_strings[asg.name] = text

    for constant in constants:
        val = r_unwrap(constant.value)
        single = r_string_value(src, val)
        if single is not None:
            columns.add(single)
        elif (vec := _r_string_vector(src, val)) is not None:
            columns.update(vec)

    strings: set[str] = set()
    frame_cols: dict[str, set[str]] = {}
    frame_deps: dict[str, set[str]] = {}
    for stmt in rsrc.block_body():
        _record_frame_stmt(src, stmt, top_strings, frame_cols, frame_deps)
        for node in walk(stmt):
            if node.type == "call" and r_callee(src, node) == "c":
                for arg in r_arguments(src, node):
                    if arg.value is not None:
                        text = r_string_value(src, r_unwrap(arg.value))
                        if text is not None:
                            strings.add(text)
            elif node.type == "binary_operator" and r_operator(src, node) in (R_ASSIGNMENTS | {"==", "!="}):
                rhs = node.child_by_field_name("rhs")
                if rhs is not None:
                    text = r_string_value(src, r_unwrap(rhs))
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
    frame_columns = set().union(*frame_cols.values()) if frame_cols else set()
    return _Sample(columns=columns, strings=cleaned_strings, frame_columns=frame_columns)


# rule 3: interface ---------------------------------------------------------------------------


def _collect_block_bindings(src: Source, stmt: Node) -> set[str]:
    """Names bound at top-level evaluation inside `stmt` (not inside nested function definitions unless `<<-`)."""
    bound: set[str] = set()
    stack = [stmt]
    while stack:
        node = stack.pop()
        if node.type == "function_definition":
            for inner in walk(node):
                if inner.type == "binary_operator":
                    asg = r_assignment(src, inner)
                    if asg is not None and asg.is_super and asg.name is not None:
                        bound.add(asg.name)
            continue
        if node.type == "binary_operator":
            asg = r_assignment(src, node)
            if asg is not None and asg.name is not None:
                bound.add(asg.name)
        elif node.type == "for_statement":
            variable = node.child_by_field_name("variable")
            if variable is not None:
                name = r_identifier(src, variable)
                if name is not None:
                    bound.add(name)
        stack.extend(reversed(node.children))
    return bound


def _function_params(src: Source, fn_node: Node) -> tuple[frozenset[str], list[Node]]:
    """Parameter names and default-value nodes of a `function_definition`."""
    params: set[str] = set()
    defaults: list[Node] = []
    param_list = fn_node.child_by_field_name("parameters")
    if param_list is not None:
        for child in param_list.named_children:
            if child.type != "parameter":
                continue
            name_node = child.child_by_field_name("name")
            if name_node is not None:
                name = r_identifier(src, name_node)
                if name is not None:
                    params.add(name)
            default = child.child_by_field_name("default")
            if default is not None:
                defaults.append(default)
    return frozenset(params), defaults


def _free_lookups(src: Source, root: Node, bound: frozenset[str] = frozenset()) -> Iterator[tuple[str, Node]]:
    """`(name, node)` of identifier lookups in `root` not shadowed by `bound` or enclosing function scopes."""
    stack: list[tuple[Node, Node | None, str | None, frozenset[str]]] = [(root, root.parent, None, bound)]
    while stack:
        node, parent, field, current = stack.pop()
        if node.type == "function_definition":
            params, defaults = _function_params(src, node)
            body = node.child_by_field_name("body")
            if body is not None:
                inner_bound = current | params
                if body.type == "braced_expression":
                    stmts = [c for c in body.named_children if c.type not in COMMENTS and c.type != "comma"]
                    yield from _scan_sequence(src, stmts, inner_bound)
                else:
                    stack.append((body, node, "body", inner_bound))
            for default in reversed(defaults):
                stack.append((default, default.parent, "default", current))
            continue

        if node.type == "for_statement":
            var = node.child_by_field_name("variable")
            var_name = r_identifier(src, var) if var is not None else None
            body = node.child_by_field_name("body")
            seq = node.child_by_field_name("sequence")
            if body is not None:
                stack.append((body, node, "body", current | ({var_name} if var_name else frozenset())))
            if seq is not None:
                stack.append((seq, node, "sequence", current))
            continue

        if node.type == "braced_expression":
            stmts = [c for c in node.named_children if c.type not in COMMENTS and c.type != "comma"]
            yield from _scan_sequence(src, stmts, current)
            continue

        if node.type == "identifier":
            if r_is_lookup(Visit(node, parent, field)):
                ident = r_identifier(src, node)
                if ident is not None and ident not in current:
                    yield ident, node
            continue

        children = node.children
        for index in reversed(range(len(children))):
            stack.append((children[index], node, node.field_name_for_child(index), current))


def _scan_sequence(src: Source, stmts: Sequence[Node], bound: frozenset[str]) -> Iterator[tuple[str, Node]]:
    current = bound
    for stmt in stmts:
        yield from _step_reads(src, stmt, current)
        current = _advance_bound(src, stmt, current, track_super=False)


def _step_reads(src: Source, stmt: Node, bound: frozenset[str]) -> Iterator[tuple[str, Node]]:
    if stmt.type == "if_statement":
        cond = stmt.child_by_field_name("condition")
        cons = stmt.child_by_field_name("consequence")
        alt = stmt.child_by_field_name("alternative")
        if cond is not None:
            yield from _free_lookups(src, cond, bound)
        if cons is not None:
            yield from _step_reads(src, cons, bound)
        if alt is not None:
            yield from _step_reads(src, alt, bound)
        return
    if stmt.type == "for_statement":
        seq = stmt.child_by_field_name("sequence")
        body = stmt.child_by_field_name("body")
        var = stmt.child_by_field_name("variable")
        var_name = r_identifier(src, var) if var is not None else None
        if seq is not None:
            yield from _free_lookups(src, seq, bound)
        if body is not None:
            yield from _step_reads(src, body, bound | ({var_name} if var_name else frozenset()))
        return
    if stmt.type == "while_statement":
        cond = stmt.child_by_field_name("condition")
        body = stmt.child_by_field_name("body")
        if cond is not None:
            yield from _free_lookups(src, cond, bound)
        if body is not None:
            yield from _step_reads(src, body, bound)
        return
    if stmt.type == "braced_expression":
        inner = [c for c in stmt.named_children if c.type not in COMMENTS and c.type != "comma"]
        yield from _scan_sequence(src, inner, bound)
        return
    asg = r_assignment(src, stmt)
    if asg is not None:
        yield from _free_lookups(src, asg.value, bound)
        if r_unwrap(asg.target).type != "identifier":
            yield from _free_lookups(src, asg.target, bound)
        return
    yield from _free_lookups(src, stmt, bound)


def _advance_bound(src: Source, stmt: Node, bound: frozenset[str], *, track_super: bool) -> frozenset[str]:
    if stmt.type == "if_statement":
        cons = stmt.child_by_field_name("consequence")
        alt = stmt.child_by_field_name("alternative")
        if cons is not None and alt is not None:
            return _advance_bound(src, cons, bound, track_super=track_super) & _advance_bound(
                src, alt, bound, track_super=track_super
            )
        return bound
    if stmt.type in ("for_statement", "while_statement"):
        return bound
    if stmt.type == "braced_expression":
        current = bound
        for child in stmt.named_children:
            if child.type not in COMMENTS and child.type != "comma":
                current = _advance_bound(src, child, current, track_super=track_super)
        return current
    asg = r_assignment(src, stmt)
    if asg is not None and asg.name is not None:
        if (track_super or not asg.is_super) and r_unwrap(asg.target).type == "identifier":
            return bound | {asg.name}
    return bound


def _reads_before_rebinding(
    src: Source, stmts: Sequence[Node], names: set[str], resolves_elsewhere: Callable[[str, Node], bool]
) -> dict[str, int]:
    hits: dict[str, int] = {}
    bound: frozenset[str] = frozenset()
    for stmt in stmts:
        for name, node in _step_reads(src, stmt, bound):
            if name in names and name not in hits and not resolves_elsewhere(name, node):
                hits[name] = first_line(node)
        bound = _advance_bound(src, stmt, bound, track_super=True)
    return hits


def _block_functions(src: Source, body: Sequence[Node]) -> set[str]:
    """Names the Data block binds to a function: a definition or a call that returns one (`splinefun()`)."""
    names: set[str] = set()
    for stmt in body:
        for node in walk(stmt):
            asg = r_assignment(src, node)
            if asg is None or asg.name is None:
                continue
            value = r_unwrap(asg.value)
            if value.type == "function_definition" or (
                value.type == "call" and (r_callee(src, value) or "").rsplit(":", 1)[-1] in FUNCTION_FACTORIES
            ):
                names.add(asg.name)
    return names


def _string_values(src: Source, node: Node) -> tuple[str, ...]:
    unwrapped = r_unwrap(node)
    single = r_string_value(src, unwrapped)
    if single is not None:
        return (single,)
    return _r_string_vector(src, unwrapped) or ()


def _columns_made_below(src: Source, below: Sequence[Node]) -> set[str]:
    """Columns the plot code creates: builder and verb arguments, `count()`'s `n`, `pivot_longer()`'s outputs."""
    columns: set[str] = set()
    frame_cols: dict[str, set[str]] = {}
    for stmt in below:
        _record_frame_stmt(src, stmt, {}, frame_cols, {})
        for node in walk(stmt):
            if node.type != "call":
                continue
            callee = (r_callee(src, node) or "").rsplit(":", 1)[-1]
            args = r_arguments(src, node)
            if callee in FRAME_BUILDERS:
                _collect_builder_columns(src, node, {}, columns)
            elif callee in COUNT_VERBS:
                name_arg = r_argument(args, "name")
                given = _string_values(src, name_arg.value) if name_arg and name_arg.value is not None else ()
                columns.update(given or ("n",))
            elif callee == "pivot_longer":
                for key, default in (("names_to", "name"), ("values_to", "value")):
                    arg = r_argument(args, key)
                    given = _string_values(src, arg.value) if arg and arg.value is not None else ()
                    columns.update(given or (default,))
    for cols in frame_cols.values():
        columns |= cols
    return columns


def _in_formula_argument(src: Source, node: Node) -> bool:
    """Whether `node` sits in a formula passed as `formula =`, as ggplot2's smoothers take one."""
    passed_tilde = False
    cur = node.parent
    while cur is not None and cur.type != "function_definition":
        if r_operator(src, cur) == "~":
            passed_tilde = True
        elif cur.type == "argument" and passed_tilde:
            name_node = cur.child_by_field_name("name")
            return name_node is not None and r_identifier(src, name_node) == "formula"
        cur = cur.parent
    return False


def _inside_call(src: Source, node: Node, callees: frozenset[str]) -> bool:
    cur = node.parent
    while cur is not None and cur.type != "function_definition":
        if cur.type == "call" and (r_callee(src, cur) or "").rsplit(":", 1)[-1] in callees:
            return True
        cur = cur.parent
    return False


def _resolves_past_the_block(src: Source, node: Node, name: str, functions: set[str], columns: set[str]) -> bool:
    """Whether R resolves this lookup of a name the Data block binds to something other than that binding.

    A call skips bindings that are not functions; `x` and `y` in a `formula =` argument are
    the smoother's aesthetics and names inside `after_stat()` computed stat variables; inside
    a data mask (`aes()`, a dplyr verb) a column of the data comes first. The mask set is
    every frame's columns, not the one frame the call reads: a block scalar that shares its
    name with a column made elsewhere is missed, which is rarer than `count()`'s `n`.
    """
    parent = node.parent
    if parent is not None and parent.type == "call" and parent.child_by_field_name("function") == node:
        return name not in functions
    if (name in FORMULA_AESTHETICS and _in_formula_argument(src, node)) or _inside_call(src, node, STAT_HELPER_CALLS):
        return True
    return name in columns and _enclosing_nse_call(src, node) is not None


def _check_interface(rsrc: _RSource, shape: Shape, sample: _Sample) -> list[Finding]:
    src = rsrc.source
    body = rsrc.block_body()
    bound: set[str] = set()
    for stmt in body:
        bound |= _collect_block_bindings(src, stmt)
    bound -= {"df", "_"}
    if shape == "network":
        bound.discard("nodes")
    if not bound:
        return []
    below = rsrc.below()
    functions = _block_functions(src, body)
    columns = sample.columns | sample.frame_columns | _columns_made_below(src, below)
    reads = _reads_before_rebinding(
        src, below, bound, lambda name, node: _resolves_past_the_block(src, node, name, functions, columns)
    )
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


def _in_output_call(src: Source, node: Node) -> bool:
    cur: Node | None = node
    while cur is not None:
        if cur.type == "call" and r_callee(src, cur) in SAVE_NAMES:
            return True
        cur = cur.parent
    return False


def _lookup_names_in(src: Source, node: Node) -> set[str]:
    unwrapped = r_unwrap(node)
    if unwrapped.type == "identifier":
        name = r_identifier(src, unwrapped)
        return {name} if name is not None else set()
    return {
        name for visit in visits(node) if r_is_lookup(visit) and (name := r_identifier(src, visit.node)) is not None
    }


def _r_frames(src: Source, below: Sequence[Node]) -> set[str]:
    frames = {"df", ".data"}
    for stmt in below:
        for node in walk(stmt):
            asg = r_assignment(src, node)
            if asg is None or asg.name is None:
                continue
            if _expr_is_frame(src, asg.value, frames):
                frames.add(asg.name)
    return frames


def _expr_is_frame(src: Source, expr: Node, frames: set[str]) -> bool:
    expr = r_unwrap(expr)
    if expr.type == "identifier":
        return (r_identifier(src, expr) or "") in frames
    if expr.type == "subset":
        fn = expr.child_by_field_name("function")
        return fn is not None and _expr_is_frame(src, fn, frames)
    if expr.type == "binary_operator" and r_operator(src, expr) in _PIPE_OPS:
        lhs = expr.child_by_field_name("lhs")
        rhs = expr.child_by_field_name("rhs")
        if lhs is not None and _expr_is_frame(src, lhs, frames):
            if rhs is None or r_unwrap(rhs).type != "call":
                return True
            callee = (r_callee(src, r_unwrap(rhs)) or "").rsplit(":", 1)[-1]
            return callee in FRAME_RETURNING_VERBS
    if expr.type == "call":
        callee = (r_callee(src, expr) or "").rsplit(":", 1)[-1]
        if callee in FRAME_RETURNING_VERBS:
            args = r_arguments(src, expr)
            data_arg = r_argument(args, ".data") or r_argument(args, "data", 0)
            if data_arg is not None and data_arg.value is not None:
                return _expr_is_frame(src, data_arg.value, frames)
            return any(bool(_lookup_names_in(src, a.value) & frames) for a in args if a.value is not None)
    return False


def _df_derived(src: Source, below: Sequence[Node]) -> set[str]:
    derived = {"df"}
    for stmt in below:
        for node in walk(stmt):
            asg = r_assignment(src, node)
            if asg is not None and asg.name is not None and (_lookup_names_in(src, asg.value) & derived):
                derived.add(asg.name)
            elif node.type == "for_statement":
                seq = node.child_by_field_name("sequence")
                var = node.child_by_field_name("variable")
                if seq is not None and var is not None and (_lookup_names_in(src, seq) & derived):
                    name = r_identifier(src, var)
                    if name is not None:
                        derived.add(name)
    return derived


def _is_literal_node(src: Source, node: Node) -> bool:
    node = r_unwrap(node)
    if r_string_value(src, node) is not None or r_number(src, node) is not None:
        return True
    if node.type == "call":
        callee = (r_callee(src, node) or "").rsplit(":", 1)[-1]
        if callee == "c":
            args = r_arguments(src, node)
            return bool(args) and all(a.value is not None and _is_literal_node(src, a.value) for a in args)
        if callee in DATE_CALLS:
            args = r_arguments(src, node)
            return bool(args) and args[0].value is not None and r_string_value(src, r_unwrap(args[0].value)) is not None
    return False


def _literal_aliases(src: Source, below: Sequence[Node]) -> dict[str, Node]:
    counts: Counter[str] = Counter()
    values: dict[str, Node] = {}
    for stmt in below:
        asg = r_assignment(src, stmt)
        if asg is not None and asg.name is not None:
            counts[asg.name] += 1
            if (
                asg.target.type == "identifier"
                and asg.operator in LEFT_ASSIGNMENTS
                and _is_literal_node(src, asg.value)
            ):
                values[asg.name] = r_unwrap(asg.value)
        else:
            for name in _collect_block_bindings(src, stmt):
                counts[name] += 1
    return {name: val for name, val in values.items() if counts[name] == 1}


def _r_literal_values(src: Source, value: Node, *, include_strings: bool) -> list[float | str]:
    found: list[float | str] = []
    stack = [value]
    while stack:
        node = r_unwrap(stack.pop())
        num = r_number(src, node)
        if num is not None:
            found.append(num)
            continue
        if node.type == "string":
            text = r_string_value(src, node)
            if text is not None:
                if _DATE_TEXT.match(text):
                    found.append("date")
                elif include_strings and text.strip():
                    found.append(text)
            continue
        if node.type == "binary_operator" and r_operator(src, node) == ":":
            lhs = node.child_by_field_name("lhs")
            rhs = node.child_by_field_name("rhs")
            if (
                lhs is not None
                and rhs is not None
                and r_number(src, lhs) is not None
                and r_number(src, rhs) is not None
            ):
                found.extend([r_number(src, lhs) or 0.0, r_number(src, rhs) or 0.0])
            continue
        if node.type != "call":
            continue
        callee = (r_callee(src, node) or "").rsplit(":", 1)[-1]
        args = [a.value for a in r_arguments(src, node) if a.value is not None]
        if callee in DATE_CALLS and args and _strings_only(src, args[0]):
            found.append("date")
        elif callee in _COUPLING_RANGE_CALLS:
            stack.extend(reversed(args))
    return found


def _strings_only(src: Source, value: Node) -> bool:
    node = r_unwrap(value)
    if node.type == "string":
        return r_string_value(src, node) is not None
    return _r_string_vector(src, node) is not None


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


def _is_piped_rhs(src: Source, call: Node) -> bool:
    parent = call.parent
    return (
        parent is not None
        and parent.type == "binary_operator"
        and r_operator(src, parent) in _PIPE_OPS
        and parent.child_by_field_name("rhs") == call
    )


def _is_table_argument(src: Source, ident_node: Node, verb_call: Node) -> bool:
    cur: Node | None = ident_node
    while cur is not None and cur != verb_call:
        parent = cur.parent
        if parent is not None and parent.type == "argument":
            arg_list = parent.parent
            if arg_list is not None and arg_list.parent == verb_call:
                name_node = parent.child_by_field_name("name")
                if name_node is not None:
                    arg_name = r_identifier(src, name_node) or r_string_value(src, name_node)
                    return arg_name in (".data", "data")
                if _is_piped_rhs(src, verb_call):
                    return False
                args = r_arguments(src, verb_call)
                if any(a.name in (".data", "data") for a in args):
                    return False
                positional = [a for a in args if a.name is None]
                return bool(positional) and positional[0].node == parent
        cur = parent
    return False


def _enclosing_nse_call(src: Source, node: Node) -> tuple[Node, str] | None:
    """Return `(call_node, stripped_callee)` if `node` is evaluated inside an NSE data mask."""
    cur: Node | None = node.parent
    while cur is not None:
        if cur.type == "function_definition":
            # Stop at named helper definitions; inline lambdas passed to NSE verbs stay in the mask.
            if cur.parent is not None and cur.parent.type == "binary_operator":
                return None
        if cur.type == "subset2":
            fn = cur.child_by_field_name("function")
            if fn is not None and r_identifier(src, r_unwrap(fn)) in (".data", ".env"):
                return None
        elif cur.type == "extract_operator":
            lhs = cur.child_by_field_name("lhs")
            if lhs is not None and r_identifier(src, r_unwrap(lhs)) == ".env":
                return None
        elif cur.type == "call":
            callee = (r_callee(src, cur) or "").rsplit(":", 1)[-1]
            if callee in ENV_PRONOUN_CALLS or callee in STAT_HELPER_CALLS:
                return None
            if callee in NSE_CALLS:
                if callee in TABLE_DPLYR_VERBS and _is_table_argument(src, node, cur):
                    return None
                return cur, callee
        cur = cur.parent
    return None


def _is_shadowed_by_function(src: Source, node: Node, name: str) -> bool:
    cur: Node | None = node.parent
    while cur is not None:
        if cur.type == "function_definition":
            params, _ = _function_params(src, cur)
            if name in params:
                return True
            body = cur.child_by_field_name("body")
            if body is not None:
                for inner in walk(body):
                    if inner.type == "binary_operator":
                        asg = r_assignment(src, inner)
                        if asg is not None and not asg.is_super and asg.name == name:
                            return True
        cur = cur.parent
    return False


def _comparison_literal(src: Source, node: Node, aliases: Mapping[str, Node]) -> str | None:
    unwrapped = r_unwrap(node)
    if unwrapped.type == "identifier":
        ident = r_identifier(src, unwrapped)
        if ident is not None and ident in aliases:
            literal = aliases[ident]
            shown = f"{ident} = {_snippet(src, literal)}"
        else:
            return None
    else:
        literal = unwrapped
        shown = _snippet(src, unwrapped)

    text = r_string_value(src, literal)
    if text is not None:
        return shown if text.strip() else None

    vec = _r_string_vector(src, literal)
    if vec is not None:
        return shown if any(entry.strip() for entry in vec) else None

    values = _r_literal_values(src, literal, include_strings=True)
    if values and not _exempt(values):
        return shown
    return None


def _axes_hidden(rsrc: _RSource) -> bool:
    for node in walk(rsrc.source.root):
        if node.type == "call" and (r_callee(rsrc.source, node) or "").rsplit(":", 1)[-1] == "theme_void":
            return True
    return False


def _without_padding(src: Source, value: Node) -> list[float | str]:
    """Literal values of `value`, stripping `<= PADDING` literals when paired with a computed bound."""
    unwrapped = r_unwrap(value)
    if unwrapped.type == "call" and (r_callee(src, unwrapped) or "").rsplit(":", 1)[-1] == "c":
        elements = [a.value for a in r_arguments(src, unwrapped) if a.value is not None]
        if any(not _r_literal_values(src, el, include_strings=False) for el in elements):
            filtered: list[float | str] = []
            for el in elements:
                num = r_number(src, el)
                if num is not None and abs(num) <= PADDING:
                    continue
                filtered.extend(_r_literal_values(src, el, include_strings=False))
            return filtered
    return _r_literal_values(src, value, include_strings=False)


def _coordinate_finding(src: Source, call: Node, *, allow_multi_limit: bool) -> Finding | None:
    callee = (r_callee(src, call) or "").rsplit(":", 1)[-1]
    if not callee:
        return None
    arguments = r_arguments(src, call)
    candidates: list[Node] = []
    strings = False

    if callee in LIMIT_CALLS:
        values = [a.value for a in arguments if a.value is not None]
        if (
            allow_multi_limit
            and len(values) > 1
            and any(not _r_literal_values(src, v, include_strings=False) for v in values)
        ):
            for v in values:
                num = r_number(src, v)
                if num is None or abs(num) > PADDING:
                    candidates.append(v)
        else:
            candidates.extend(values)
    elif callee.startswith("coord_"):
        candidates.extend(a.value for a in arguments if a.name in COORD_LIMITS and a.value is not None)
    elif callee.startswith("scale_"):
        is_color = COLOR_SCALE.match(callee) is not None
        keywords = COLOR_SCALE_KEYWORDS if is_color else SCALE_LIMITS
        strings = not is_color and ("discrete" in callee or "manual" in callee)
        candidates.extend(a.value for a in arguments if a.name in keywords and a.value is not None)
    elif callee == "annotate":
        candidates.extend(a.value for a in arguments if a.name in ANNOTATE_KEYWORDS and a.value is not None)
    elif callee in REFERENCE_LINES:
        keyword = REFERENCE_LINES[callee]
        candidates.extend(a.value for a in arguments if a.name == keyword and a.value is not None)

    if not candidates:
        return None
    values_found: list[float | str] = []
    for cand in candidates:
        if strings:
            values_found.extend(_r_literal_values(src, cand, include_strings=True))
        else:
            values_found.extend(_without_padding(src, cand))
    if not values_found:
        return None
    if not any(isinstance(v, str) and v != "date" for v in values_found) and _exempt(values_found):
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


def _argument_callee(src: Source, argument: Node) -> str:
    """The callee an `argument` node belongs to, without its namespace, else ""."""
    arg_list = argument.parent
    call = arg_list.parent if arg_list is not None else None
    if call is None or call.type != "call":
        return ""
    return (r_callee(src, call) or "").rsplit(":", 1)[-1]


def _is_annotate_geom(src: Source, visit: Visit) -> bool:
    """Whether a string is the geom of `annotate()`: its first positional argument or `geom =`."""
    argument = visit.parent
    if argument is None or argument.type != "argument" or visit.field == "name":
        return False
    if _argument_callee(src, argument) != "annotate":
        return False
    name_node = argument.child_by_field_name("name")
    if name_node is not None:
        return r_identifier(src, name_node) == "geom"
    call = argument.parent.parent if argument.parent is not None else None
    if call is None:
        return False
    positional = [arg for arg in r_arguments(src, call) if arg.name is None]
    return bool(positional) and positional[0].node == argument


def _touches_df(
    src: Source, operand: Node, derived: set[str], constant_names: set[str], sample_columns: set[str], *, in_nse: bool
) -> bool:
    lookups = _lookup_names_in(src, operand)
    if lookups & (derived | {".data"}):
        return True
    return in_nse and bool((lookups - constant_names) & sample_columns)


def _check_literals(rsrc: _RSource, constants: Sequence[_Constant], sample: _Sample | None) -> list[Finding]:
    src = rsrc.source
    below = rsrc.below()
    found: list[Finding] = []
    constant_names = {c.name for c in constants}
    frames = _r_frames(src, below) if sample is not None else {"df", ".data"}
    derived = _df_derived(src, below) if sample is not None else {"df"}
    aliases = _literal_aliases(src, below) if sample is not None else {}
    coordinates = not _axes_hidden(rsrc)
    seen_coords: set[int] = set()

    for stmt in below:
        for visit in visits(stmt):
            node = visit.node
            if _in_output_call(src, node):
                continue

            if node.type == "string":
                text = r_string_value(src, node)
                if text is None or "anyplot.ai" in text:
                    continue
                # A theme setting and the geom name of annotate() are option values, never columns.
                if _inside_call(src, node, THEME_CALL) or _is_annotate_geom(src, visit):
                    continue
                is_arg_key = False
                if visit.parent is not None and visit.parent.type == "argument":
                    if visit.field == "name":
                        if text in R_STYLE_KEYWORDS:
                            continue
                        is_arg_key = True
                    else:
                        name_node = visit.parent.child_by_field_name("name")
                        if name_node is not None:
                            arg_name = r_identifier(src, name_node) or r_string_value(src, name_node)
                            # In labs() every argument names an aesthetic whose title is typed.
                            if arg_name in R_STYLE_KEYWORDS and _argument_callee(src, visit.parent) not in TITLE_CALLS:
                                continue
                if visit.parent is not None and visit.parent.type == "extract_operator" and visit.field == "rhs":
                    continue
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
                        and not (is_arg_key and _PROPERTY_KEY.match(text))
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

            elif node.type == "extract_operator" and sample is not None:
                lhs, op, rhs = (
                    node.child_by_field_name("lhs"),
                    node.child_by_field_name("operator"),
                    node.child_by_field_name("rhs"),
                )
                if lhs is not None and op is not None and rhs is not None and src.text(op) == "$":
                    if _expr_is_frame(src, lhs, frames):
                        col = r_identifier(src, rhs) or r_string_value(src, rhs)
                        if col in sample.columns:
                            found.append(
                                Finding(
                                    "column-literal",
                                    first_line(node),
                                    f"reads `{src.text(node)}` instead of indexing through the column constant",
                                    "a bare `$` column lookup breaks when the user's column has another name",
                                )
                            )

            elif node.type == "identifier" and sample is not None and r_is_lookup(visit):
                if visit.parent is not None and visit.parent.type == "call" and visit.field == "function":
                    continue
                ident = r_identifier(src, node)
                if ident is None or ident not in sample.columns or ident in constant_names:
                    continue
                if _is_shadowed_by_function(src, node, ident):
                    continue
                nse = _enclosing_nse_call(src, node)
                if nse is not None:
                    _, nse_callee = nse
                    found.append(
                        Finding(
                            "column-literal",
                            first_line(node),
                            f"uses the bare column name `{ident}` in `{nse_callee}(...)`",
                            f"`{_snippet(src, visit.parent or node)}` uses non-standard evaluation instead of `.data[[CONSTANT]]`",
                        )
                    )

            elif node.type == "binary_operator" and sample is not None:
                op_str = r_operator(src, node)
                if op_str in _COMPARISON_OPS:
                    lhs = node.child_by_field_name("lhs")
                    rhs = node.child_by_field_name("rhs")
                    if lhs is None or rhs is None:
                        continue
                    in_nse = _enclosing_nse_call(src, node) is not None
                    lhs_df = _touches_df(src, lhs, derived, constant_names, sample.columns, in_nse=in_nse)
                    rhs_df = _touches_df(src, rhs, derived, constant_names, sample.columns, in_nse=in_nse)
                    if lhs_df == rhs_df or not (lhs_df or rhs_df):
                        continue
                    other = rhs if lhs_df else lhs
                    shown = _comparison_literal(src, other, aliases)
                    if shown is not None:
                        found.append(
                            Finding(
                                "df-comparison",
                                first_line(node),
                                f"compares df with the literal {shown}",
                                f"`{_snippet(src, node)}` selects a sample value",
                            )
                        )

            elif node.type == "call" and coordinates:
                coord = _coordinate_finding(src, node, allow_multi_limit=True)
                if coord is not None and (coord.line or 0) not in seen_coords:
                    seen_coords.add(coord.line or 0)
                    found.append(coord)

    return found


# rule 5: palette -----------------------------------------------------------------------------


def _colour_reads(src: Source) -> set[str]:
    """The names the file reads for their colours: every lookup but the lone argument of `length(...)` and an
    alias's right side (`p <- IMPRINT_PALETTE`), which counts only when `p` does (`alias_closure`)."""
    aliases: list[tuple[str, list[str]]] = []
    skipped: set[int] = set()
    for node in walk(src.root):
        assignment = r_assignment(src, node)
        if assignment is None:
            continue
        target, value = r_unwrap(assignment.target), r_unwrap(assignment.value)
        name = r_identifier(src, value) if value.type == "identifier" else None
        bound = r_identifier(src, target) if target.type == "identifier" else None
        if name is not None and bound is not None:
            aliases.append((name, [bound]))
            skipped.add(value.id)
    direct = {
        src.text(visit.node)
        for visit in visits(src.root)
        if r_is_lookup(visit) and visit.node.id not in skipped and not _counted_only(src, visit.node)
    }
    return alias_closure(direct, aliases)


def _counted_only(src: Source, node: Node) -> bool:
    """Whether an identifier is the whole argument of `length(...)`, which counts entries and colours nothing."""
    argument = node.parent
    call = argument.parent.parent if argument is not None and argument.parent is not None else None
    return (
        argument is not None
        and argument.type == "argument"
        and call is not None
        and call.type == "call"
        and (r_callee(src, call) or "").rsplit(":", 1)[-1] == "length"
    )


def _is_literal_palette_slice(src: Source, arguments: list[Argument]) -> bool:
    """Whether a palette subscript is a literal slice (`1:3`, `c(1, 2)`, `seq_len(3)`).

    A single position (`IMPRINT_PALETTE[1]`, `[5]`, `[-1]`) is no slice: ggplot2.md uses
    position 1 for a single series and position 5 as the semantic red, and the Python
    checker has no index rule.
    """
    values = [arg.value for arg in arguments if arg.value is not None]
    if len(values) != 1:
        return False
    val = r_unwrap(values[0])
    if val.type == "binary_operator" and r_operator(src, val) == ":":
        lhs, rhs = val.child_by_field_name("lhs"), val.child_by_field_name("rhs")
        return lhs is not None and rhs is not None and r_number(src, lhs) is not None and r_number(src, rhs) is not None
    if val.type == "call":
        callee = (r_callee(src, val) or "").rsplit(":", 1)[-1]
        if callee in _SLICE_CALLS:
            inner = [a.value for a in r_arguments(src, val) if a.value is not None]
            return bool(inner) and all(r_number(src, item) is not None for item in inner)
    return False


def _check_palette(rsrc: _RSource, color: DataRole | None) -> list[Finding]:
    src = rsrc.source
    found: list[Finding] = []
    canonical = [entry.upper() for entry in IMPRINT]
    palette = rsrc.regions.imprint or next(
        (p for p in rsrc.regions.palettes if p.entries[0].upper() == canonical[0] and not is_ramp_name(p.name)), None
    )
    palette_names = set(IMPRINT_NAMES) | ({palette.name} if palette is not None else set())
    role = color.name if color is not None else None

    if color is not None:
        reads = _colour_reads(src)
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

    for node in walk(src.root):
        if node.type in ("subset", "subset2"):
            fn = node.child_by_field_name("function")
            if fn is None:
                continue
            target_name = r_identifier(src, r_unwrap(fn))
            if target_name not in palette_names:
                continue
            if _is_literal_palette_slice(src, r_arguments(src, node)):
                found.append(
                    Finding(
                        "palette",
                        first_line(node),
                        f"slices the palette to a fixed size with `{_snippet(src, node)}`",
                        "a literal slice sized to the sample's groups",
                    )
                )
        elif node.type == "call":
            callee = (r_callee(src, node) or "").rsplit(":", 1)[-1]
            if callee in ("head", "tail"):
                args = r_arguments(src, node)
                first_arg = r_argument(args, "x", 0)
                if first_arg is None or first_arg.value is None:
                    continue
                target_name = r_identifier(src, r_unwrap(first_arg.value))
                if target_name not in palette_names:
                    continue
                n_arg = r_argument(args, "n", 1)
                if n_arg is None or (n_arg.value is not None and r_number(src, n_arg.value) is not None):
                    found.append(
                        Finding(
                            "palette",
                            first_line(node),
                            f"slices the palette to a fixed size with `{_snippet(src, node)}`",
                            "a literal slice sized to the sample's groups",
                        )
                    )
    return found


# report and CLI ------------------------------------------------------------------------------


def run_report(plots: Path) -> list[tuple[Path, Record]]:
    """Run `check` over every `*/implementations/r/ggplot2.R` under `plots`."""
    paths = sorted(plots.glob("*/implementations/r/ggplot2.R"))
    return [(path, check(path)) for path in paths]


def format_report(results: Sequence[tuple[Path, Record]]) -> str:
    """Summarize pass/fail/excluded counts and per-rule-class findings across the R catalogue."""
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
        prog="python -m agents.anyplot.code.profiles.r.form",
        description="Check R (ggplot2) implementations against the adaptable-code rules.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    check_cmd = sub.add_parser("check", help="check one implementation file")
    check_cmd.add_argument("source", type=Path)
    check_cmd.add_argument("--spec", type=Path, default=None, help="specification.md (default: the catalogue's)")
    check_cmd.add_argument("--spec-id", default=None)
    check_cmd.add_argument("--out", type=Path, default=None, help="write the record as JSON here")

    report_cmd = sub.add_parser("report", help="check every R implementation under plots/")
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
