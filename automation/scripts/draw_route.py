#!/usr/bin/env python3
"""By which route a chart is drawn: facts about one implementation file.

The review asks of every file who draws its data, the library or the file
itself, and a file that does it itself gets no Library Mastery points
(``prompts/quality-criteria.md``, "The drawing route"). Most of that is a
judgement. Two things are not, and this script reads them from the source:

- **The facts**: the places that hand the chart a series, the ones that hand it
  a placeholder, and the marks the file draws itself around the chart, for
  Python also the classes it derives from another class and the private
  attributes it reads. The reviewer gets them as a note and weighs them.
- **The signal**: the file draws the data itself, and the source shows it. It
  has two forms. ``no_data``: the library takes its data as a series, *no*
  series of the file holds any, and the file draws marks of its own (pygal,
  plotly, Chart.js, Highcharts, ECharts, MUI X). ``unused``, for every library:
  the file never loads it, or (seaborn) calls nothing of it that draws. Nobody
  judges the signal: the points go whatever the review says.

The script knows nothing of the spec. The question is asked of the file, so a
maze or a chessboard needs no exception: a library that is handed its walls or
squares draws it.

The signal is narrow on purpose, because nobody overrules it:

- A placeholder next to real series (an empty series that only adds a legend
  entry) is no signal.
- A Python mark is an element that can carry a value (``rect``, ``path``,
  ``circle``, ``ellipse``, ``line``, ``polygon``, ``polyline``), never text or a
  group, so a label, a title or a background note a file adds is none.
- A Python series counts as a placeholder only when its values are written out
  as empty, zero, ``None`` or NaN, in place or under a name that is bound once
  at the top of the file and never changed.
- A JavaScript series counts as empty only when it is an empty array, written in
  place. A series under a name, a shorthand property, a spread, a later
  assignment or a push counts as data, and so does a MUI X component the scan
  does not know as a frame.
- Anything the scan cannot read counts as data.
- A docstring or a comment is no drawing, whatever it says.
- A library counts as used as soon as the scan cannot rule it out: a name it
  does not know as styling, a string that names the module (``import_module``),
  the module handed on as a value.
- A Python file that does not parse is not judged.

What a signal cannot see stays with the reviewer: a file that hands its library
the data invisibly, or only a side of it (the start and the goal of a maze),
and draws the chart beside it passes here. Where every drawing call takes the
data (matplotlib, bokeh, altair, the ggplot family, makie, d3), only ``unused``
can fire.

Python marks are found in three spellings: ``svg.node(parent, "rect")``, an
element tree (``SubElement(parent, "rect")``, ``Element("{ns}rect")``), and
markup in a string or f-string (``"<rect ..."``). Python is parsed; JavaScript
is read without its comments, strings and regular expressions, so brackets and
names are code; R and Julia are only searched for the library.

Stdlib only, and the file under review is read, never run: ``impl-review.yml``
runs a copy taken at the workflow's own ref, so a PR head cannot choose its own
rules.

Usage::

    draw_route.py --source NEW [--prev PREV] --language L --library B \
        [--out RECORD.json] [--note NOTE.txt]

``--out`` is the record the regen gate reads, ``--note`` the text the reviewer
reads. Both name counts, line numbers and fixed words, never text from the
file. It prints one notice and exits 0.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from pathlib import Path
from typing import NamedTuple


RECORD_VERSION = 1
# The signal of a side: none, or why the source shows that the file draws the data itself.
NO_SIGNAL, NO_DATA, UNUSED = "", "no_data", "unused"
SIGNALS = (NO_SIGNAL, NO_DATA, UNUSED)
SIGNAL_TEXT = {NO_DATA: "no series holds data", UNUSED: "the library is not used"}
# The module of a library whose id is not its name.
MODULES = {"letsplot": "lets_plot"}
# What a file can use of seaborn without seaborn drawing anything.
SEABORN_STYLING = frozenset(
    "axes_style blend_palette color_palette crayon_palette cubehelix_palette dark_palette desaturate despine "
    "diverging_palette get_data_home get_dataset_names hls_palette husl_palette light_palette load_dataset "
    "move_legend mpl_palette plotting_context reset_defaults reset_orig saturate set set_color_codes set_context "
    "set_hls_values set_palette set_style set_theme xkcd_palette".split()
)
# plotly's graph_objects that are no trace, and the figure methods that only annotate.
PLOTLY_FRAMES = frozenset({"Figure", "FigureWidget", "Frame", "Layout", "layout"})
PLOTLY_LAYERS = frozenset(
    f"add_{name}" for name in ("shape", "annotation", "layout_image", "hline", "vline", "hrect", "vrect", "selection")
)
# What a MUI X file can import without MUI X drawing any data: the frame, the axes, the legend, hooks and types.
MUIX_FRAMES = re.compile(
    r"use[A-Z]\w*|ChartContainer|ResponsiveChartContainer|\w+Classes|\w+Props|"
    r"Charts(?:Axis|AxisHighlight|AxisTooltip\w*|Clip\w*|Container|DataProvider|Grid|ItemTooltip\w*|Legend|"
    r"LocalizationProvider|ReferenceLine|Surface|Text|Tooltip\w*|Wrapper|XAxis|YAxis)|"
    r"(?:Continuous|Piecewise)ColorLegend"
)
# The property a JavaScript chart takes its data in, and the name the harness gives its library.
SERIES_PROPERTY = {"chartjs": "datasets", "highcharts": "series", "echarts": "series", "muix": "series"}
# The libraries whose series the scan finds. Elsewhere the drawing calls take the data, and "none" would mislead.
SERIES_LIBRARIES = frozenset({"pygal", "plotly", *SERIES_PROPERTY})
SCRIPT_NAMES = {"chartjs": "Chart", "d3": "d3", "echarts": "echarts", "highcharts": "Highcharts"}
MUIX_MODULE = "@mui/x-charts"
# A side's status. ``absent``: no file. ``unjudged``: Python that does not parse, or a file whose drawing calls all
# take the data, so nothing but the library's absence can be read from it.
READ, ABSENT, UNJUDGED = "read", "absent", "unjudged"
STATUSES = (READ, ABSENT, UNJUDGED)

MARKS = frozenset({"rect", "path", "circle", "ellipse", "line", "polygon", "polyline"})
_MARKUP_RE = re.compile(r"<(?:[A-Za-z][\w.-]*:)?(?:" + "|".join(sorted(MARKS)) + r")[\s/>]")
NODE, TREE, MARKUP, LAYER = "svg.node", "element tree", "SVG markup", "layout shape or annotation"
CANVAS, RENDERER, ELEMENT, GRAPHIC = "canvas call", "renderer call", "SVG element", "graphic element"
KINDS = (NODE, TREE, MARKUP, LAYER, CANVAS, RENDERER, ELEMENT, GRAPHIC)
# The marks a JavaScript file draws itself, and the text that can be one (a word cloud), which only the signal counts.
SCRIPT_MARKS = {
    "chartjs": (
        CANVAS,
        r"\.(?:fillRect|strokeRect|rect|roundRect|arc|arcTo|ellipse|lineTo|bezierCurveTo|quadraticCurveTo|drawImage|"
        r"putImageData)\s*\(",
        r"\.(?:fillText|strokeText)\s*\(",
    ),
    "highcharts": (RENDERER, r"\.(?:rect|path|circle|arc|image|symbol)\s*\(", r"\.(?:text|label)\s*\("),
    "muix": (ELEMENT, r"<(?:rect|path|circle|ellipse|line|polygon|polyline|image)(?=[\s/>])", r"<text(?=[\s/>])"),
    "echarts": (GRAPHIC, r"(?<![\w$.])graphic(?=\s*[:=,(.])", r"(?!)"),
}
# Every way to put data into a chart after it was written down.
SCRIPT_FILLS = re.compile(
    r"\.(?:data|datasets|series)\s*(?:\[[^\]]*\]\s*)?(?:=(?![=>])|\.\s*(?:push|splice|unshift|concat)\s*\()|"
    r"\.(?:addSeries|setData|addPoint|appendData|assign|merge)\s*\("
)
_MUTATORS = frozenset({"append", "extend", "insert"})
# A name can be bound to a name that is bound to a name; a literal nests. Deeper than this is not read.
_DEPTH = 5
LINES_SHOWN = 6


class Facts(NamedTuple):
    """What one file does; every tuple holds line numbers in order."""

    series: tuple[int, ...]
    placeholders: tuple[int, ...]
    marks: tuple[tuple[int, str], ...]
    subclasses: tuple[int, ...]
    private: tuple[int, ...]
    unused: bool
    no_data: bool


def _constants(tree: ast.Module) -> dict[str, ast.expr]:
    """The names the file binds exactly once, at the top level, and never changes afterwards."""
    values: dict[str, ast.expr] = {}
    bound: dict[str, int] = {}

    def count(target: ast.AST) -> None:
        for node in ast.walk(target):
            if isinstance(node, ast.Name):
                bound[node.id] = bound.get(node.id, 0) + 1

    for node in ast.walk(tree):
        match node:
            case ast.Assign(targets=targets):
                for target in targets:
                    count(target)
            case (
                ast.AnnAssign(target=target)
                | ast.AugAssign(target=target)
                | ast.For(target=target)
                | ast.NamedExpr(target=target)
                | ast.comprehension(target=target)
            ):
                count(target)
            case ast.arg(arg=name):
                bound[name] = bound.get(name, 0) + 1
            case ast.With(items=items):
                for item in items:
                    if item.optional_vars is not None:
                        count(item.optional_vars)
            case ast.Call(func=ast.Attribute(value=ast.Name(id=name), attr=attr)) if attr in _MUTATORS:
                bound[name] = bound.get(name, 0) + 1
    for statement in tree.body:
        match statement:
            case ast.Assign(targets=[ast.Name(id=name)], value=value):
                values[name] = value
            case ast.AnnAssign(target=ast.Name(id=name), value=ast.expr() as value):
                values[name] = value
    return {name: value for name, value in values.items() if bound.get(name) == 1}


def _is_placeholder(node: ast.expr, constants: dict[str, ast.expr], depth: int = 0) -> bool:
    """Whether a series' values hold no data: empty, zero, ``None`` or NaN throughout, as the source writes them."""
    if depth > _DEPTH:
        return False
    match node:
        case ast.Name(id=name) if name in constants:
            return _is_placeholder(constants[name], constants, depth + 1)
        case ast.Attribute(value=ast.Name(id="math" | "np" | "numpy"), attr="nan"):
            return True
        case ast.Call(func=ast.Name(id="float"), args=[ast.Constant(value=str(text))]):
            return text.strip().lower() == "nan"
        case ast.Constant(value=value):
            return value is None or (not isinstance(value, (bool, str, bytes)) and value == 0)
        case ast.UnaryOp(operand=operand):
            return _is_placeholder(operand, constants, depth + 1)
        case ast.List(elts=elements) | ast.Tuple(elts=elements):
            return all(_is_placeholder(element, constants, depth + 1) for element in elements)
        case ast.BinOp(left=left, op=ast.Mult(), right=right):
            return any(
                isinstance(side, (ast.List, ast.Tuple)) and _is_placeholder(side, constants, depth + 1)
                for side in (left, right)
            )
        case ast.ListComp(elt=element):
            return isinstance(element, (ast.Constant, ast.Tuple)) and _is_placeholder(element, constants, depth + 1)
        case ast.Dict(keys=keys, values=values):
            # pygal's value form: {"value": 0, "color": ...}
            return any(
                isinstance(key, ast.Constant) and key.value == "value" and _is_placeholder(value, constants, depth + 1)
                for key, value in zip(keys, values, strict=True)
            )
    return False


def _literal_tail(node: ast.expr | None) -> str | None:
    """The element name a tag argument ends in: ``"rect"``, ``"{ns}rect"``, ``f"{{{NS}}}rect"``, ``NS + "rect"``."""
    match node:
        case ast.Constant(value=str(text)):
            return text.rsplit("}", 1)[-1]
        case ast.JoinedStr(values=[*_, ast.Constant(value=str(text))]):
            return text.rsplit("}", 1)[-1]
        case ast.BinOp(op=ast.Add(), right=right):
            return _literal_tail(right)
    return None


def _keyword(call: ast.Call, name: str) -> ast.expr | None:
    return next((keyword.value for keyword in call.keywords if keyword.arg == name), None)


def _argument(call: ast.Call, position: int, name: str) -> ast.expr | None:
    return call.args[position] if len(call.args) > position else _keyword(call, name)


def _called(call: ast.Call) -> str:
    return (
        call.func.attr
        if isinstance(call.func, ast.Attribute)
        else call.func.id
        if isinstance(call.func, ast.Name)
        else ""
    )


def _mark(call: ast.Call) -> str | None:
    """The spelling in which a call draws a mark of its own, or None when it draws none."""
    match call.func:
        case ast.Attribute(attr="node", value=ast.Attribute(attr="svg") | ast.Name(id="svg")):
            tag = _argument(call, 1, "tag")
            # A tag the file computes counts, for the scan cannot read it and only a drawing call has one.
            if tag is not None and (not isinstance(tag, ast.Constant) or tag.value in MARKS):
                return NODE
            return None
        case ast.Attribute(attr="line", value=ast.Attribute(attr="svg") | ast.Name(id="svg")):
            return NODE  # pygal's helper around svg.node(parent, "path")
    name = _called(call)
    if name == "SubElement" and _literal_tail(_argument(call, 1, "tag")) in MARKS:
        return TREE
    if name == "Element" and _literal_tail(_argument(call, 0, "tag")) in MARKS:
        return TREE
    return None


def _docstrings(tree: ast.Module) -> set[int]:
    """The ids of the string nodes that are a module's, class's or function's docstring."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                found.add(id(first.value))
    return found


def _unused(tree: ast.Module, library: str, docstrings: set[int]) -> bool:
    """The file never loads the library's module or, of seaborn, uses nothing that draws.

    Every doubt is a use: an unknown name, a string that names the module, the
    module itself handed on.
    """
    module = MODULES.get(library, library)
    styling = SEABORN_STYLING if library == "seaborn" else frozenset()
    names: set[str] = set()
    attribute_bases: set[int] = set()
    for node in ast.walk(tree):
        match node:
            case ast.Import(names=imported):
                for item in imported:
                    root, _, submodule = item.name.partition(".")
                    if root != module:
                        continue
                    if not styling or submodule:
                        return False
                    names.add(item.asname or root)
            case ast.ImportFrom(module=str(source), names=imported, level=0) if source.split(".")[0] == module:
                if source != module or any(item.name not in styling for item in imported):
                    return False
            case ast.Constant(value=str(text)) if id(node) not in docstrings:
                if text == module or text.startswith(f"{module}."):
                    return False
            case ast.Attribute(value=ast.Name() as base):
                attribute_bases.add(id(base))
    for node in ast.walk(tree):
        match node:
            case ast.Attribute(value=ast.Name(id=name), attr=attr) if name in names and attr not in styling:
                return False
            case ast.Name(id=name) if name in names and id(node) not in attribute_bases:
                return False
    return True


def _pygal_doubt(tree: ast.Module, docstrings: set[int]) -> bool:
    """Whether a pygal file can add a series in a way the scan does not count.

    ``add`` under another name or with unpacked arguments, pygal's call syntax
    (``pygal.Bar()(1, 3, 3, 7)``), ``raw_series``.
    """
    called = {id(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
    charts = {
        target.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Attribute)
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    for node in ast.walk(tree):
        match node:
            case ast.Attribute(attr="raw_series") | ast.Constant(value="add" | "raw_series") if (
                id(node) not in docstrings
            ):
                return True
            case ast.Attribute(attr="add") if id(node) not in called:
                return True
            case ast.Call(func=ast.Call()):
                return True
            case ast.Call(func=ast.Name(id=name)) if name in charts:
                return True
            case ast.Call(func=ast.Attribute(attr="add"), args=args, keywords=keywords):
                if any(isinstance(arg, ast.Starred) for arg in args) or any(item.arg is None for item in keywords):
                    return True
    return False


def _plotly(tree: ast.Module) -> tuple[list[int], list[int], bool]:
    """The traces and the annotation layers a plotly file writes (line numbers), and whether it can hold no trace.

    Every doubt is a trace: a name the scan does not know, figure_factory, a
    ``data`` argument, key or attribute, a figure from anywhere else.
    """
    go: set[str] = set()
    express: set[str] = set()
    traces: list[int] = []
    layers: list[int] = []
    doubt = False
    for node in ast.walk(tree):
        match node:
            case ast.Import(names=imported):
                for item in imported:
                    if item.name.split(".")[0] != "plotly":
                        continue
                    if item.name in ("plotly.graph_objects", "plotly.graph_objs") and item.asname:
                        go.add(item.asname)
                    elif item.name == "plotly.express" and item.asname:
                        express.add(item.asname)
                    elif item.name != "plotly.io":
                        doubt = True
            case ast.ImportFrom(module="plotly", names=imported, level=0):
                for item in imported:
                    if item.name in ("graph_objects", "graph_objs"):
                        go.add(item.asname or item.name)
                    elif item.name == "express":
                        express.add(item.asname or item.name)
                    elif item.name != "io":
                        doubt = True
            case ast.ImportFrom(module=str(source), level=0) if source.split(".")[0] == "plotly":
                doubt = doubt or source != "plotly.subplots"
            case ast.Constant(value="data"):
                doubt = True
            case ast.Attribute(attr="data" | "add_trace" | "add_traces" | "append_trace"):
                doubt = True
            case ast.Attribute(attr=attr) if attr.startswith(("from_json", "read_json")):
                doubt = True
    bases: set[int] = set()
    for node in ast.walk(tree):
        match node:
            case ast.Attribute(value=ast.Name(id=name) as base, attr=attr) if name in go | express:
                bases.add(id(base))
                if attr not in (PLOTLY_FRAMES if name in go else {"colors"}):
                    traces.append(node.lineno)
            case ast.Call(func=ast.Attribute(attr=attr)) if attr.startswith("add_"):
                if attr in PLOTLY_LAYERS:
                    layers.append(node.lineno)
                else:
                    doubt = True
            case ast.Call(func=ast.Attribute(attr="Figure" | "FigureWidget"), args=args, keywords=keywords):
                doubt = doubt or bool(args) or any(item.arg is None for item in keywords)
            case ast.keyword(arg="data" | "frames"):
                doubt = True
            case ast.keyword(arg="shapes" | "annotations" | "images", value=value):
                layers.append(value.lineno)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in go | express and id(node) not in bases:
            doubt = True  # the module handed on as a value
    return traces, layers, not doubt and bool(go) and not traces


def _line(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def _scripts(source: str) -> tuple[str, str]:
    """A JavaScript source without its comments, and one without its strings, templates and regexes as well.

    Both keep every line and position. What ``${…}`` holds stays code. A quote
    that is not closed on its line is no string (the apostrophe of a JSX text).
    """
    bare, code = list(source), list(source)

    def blank(buffer: list[str], start: int, end: int) -> None:
        for k in range(start, min(end, len(buffer))):
            if buffer[k] != "\n":
                buffer[k] = " "

    templates: list[int] = []  # the depth of braces inside each open `${`
    i, last = 0, ""
    in_template = False
    while i < len(source):
        char = source[i]
        if in_template:
            if char == "\\":
                blank(code, i, i + 2)
                i += 2
            elif char == "`":
                in_template, last = False, char
                i += 1
            elif source.startswith("${", i):
                templates.append(0)
                in_template, last = False, "{"
                i += 2
            else:
                blank(code, i, i + 1)
                i += 1
            continue
        if source.startswith("//", i):
            end = source.find("\n", i)
            end = len(source) if end < 0 else end
        elif source.startswith("/*", i):
            end = source.find("*/", i + 2)
            end = len(source) if end < 0 else end + 2
        else:
            end = i
        if end > i:
            blank(bare, i, end)
            blank(code, i, end)
            i = end
            continue
        if char in "\"'" or (char == "/" and (not last or last in "(,=:[!&|?{};+-*%<>~^" or last == "\x00")):
            match = re.compile(
                r"\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*'|/(?:[^/\\\[\n]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/[a-z]*"
            ).match(source, i)
            if match:
                blank(code, i + 1, match.end() - 1)
                i, last = match.end(), char
                continue
        if char == "`":
            in_template = True
        elif templates and char == "{":
            templates[-1] += 1
        elif templates and char == "}":
            if templates[-1] == 0:
                templates.pop()
                in_template = True
                i += 1
                continue
            templates[-1] -= 1
        if not char.isspace():
            last = char
            if char.isalpha() and re.search(
                r"(?:^|[^\w$.])(?:return|typeof|case|of|in)$", source[max(0, i - 8) : i + 1]
            ):
                last = "\x00"  # a word a regular expression can follow
        i += 1
    return "".join(bare), "".join(code)


def _closing(code: str, start: int) -> int:
    """The position after the bracket that closes the one at ``start``, or -1."""
    depth = 0
    for i in range(start, len(code)):
        if code[i] in "([{":
            depth += 1
        elif code[i] in ")]}":
            depth -= 1
            if depth == 0:
                return i + 1
    return -1


def _items(content: str) -> list[str]:
    """The items of an array or object literal's content, split at its top level."""
    items, depth, start = [], 0, 0
    for i, char in enumerate(content):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "," and depth == 0:
            items.append(content[start:i].strip())
            start = i + 1
    return [item for item in [*items, content[start:].strip()] if item]


def _empty_series(content: str, library: str) -> bool:
    """Whether the content of a series array holds no data: nothing at all, or (Chart.js) datasets with ``data: []``."""
    for item in _items(content):
        if library != "chartjs" or not item.startswith("{") or _closing(item, 0) != len(item):
            return False
        for entry in _items(item[1:-1]):
            name = re.match(r"[\w$]+", entry)
            if not name or entry.strip() == "data":
                return False  # a spread, a computed or quoted name, a shorthand
            if name[0] == "data" and not re.fullmatch(r"data\s*:\s*\[\s*\]", entry):
                return False
    return True


def _script_facts(source: str, library: str) -> Facts | None:
    """The facts of one JavaScript source; None for a library whose drawing calls take the data and that is used."""
    bare, code = _scripts(source)
    if library == "muix":
        unused = MUIX_MODULE not in bare
    else:
        unused = library in SCRIPT_NAMES and not re.search(rf"(?<![\w$]){SCRIPT_NAMES[library]}(?![\w$])", code)
    name = SERIES_PROPERTY.get(library)
    if name is None:
        return Facts((), (), (), (), (), True, False) if unused else None
    filled, empty = [], []
    for match in re.finditer(rf"(?<![\w$.]){name}(?![\w$])", code):
        line, rest = _line(code, match.start()), match.end()
        array = re.compile(r"\s*=\s*\{\s*\[" if library == "muix" else r"\s*:\s*\[").match(code, rest)
        if array:
            end = _closing(code, array.end() - 1)
            content = code[array.end() : end - 1] if end > 0 else "?"
            (empty if _empty_series(content, library) else filled).append(line)
        elif not (library == "highcharts" and re.compile(r"\s*:\s*\{").match(code, rest)):
            filled.append(line)  # `plotOptions.series` is the one object of that name, and it holds no data
    # Data the loop above cannot see: a spread, a quoted name, a later fill, the property read into another name
    # (`const list = config.series`), and what a library draws without a series (the regions of an ECharts map).
    hidden = (
        re.search(rf"\.\.\.\s*{name}(?![\w$])", code)
        or re.search(rf"[\"'`](?:{name}|data)[\"'`]\s*[\]:]", bare)
        or SCRIPT_FILLS.search(code)
        or (library in ("chartjs", "highcharts") and re.search(rf"\.\s*{name}(?![\w$])", code))
        or (library == "echarts" and re.search(r"(?<![\w$.])(?:dataset|geo)(?![\w$])", code))
        or (library == "muix" and not _muix_frames_only(bare, code))
    )
    kind, shapes, texts = SCRIPT_MARKS[library]
    marks = [_line(code, match.start()) for match in re.finditer(shapes, code)]
    if library == "highcharts" and "renderer" not in code:
        marks = []
    drawn = bool(marks) or bool(re.search(texts, code))
    said = bool(empty) or library in ("echarts", "muix")  # these two draw a frame without the property as well
    no_data = not unused and said and drawn and not filled and not hidden
    return Facts(tuple(filled), tuple(empty), tuple((line, kind) for line in marks), (), (), unused, no_data)


def _muix_frames_only(bare: str, code: str) -> bool:
    """Whether a file imports nothing of MUI X that draws data; every doubt is a drawing component."""
    imports = re.findall(r"import\s+(type\s+)?([^;\"']*?)\s*from\s*[\"']@mui/x-charts[^\"']*[\"']", bare)
    names: set[str] = set()
    for is_type, clause in imports:
        if is_type:
            continue
        named = re.fullmatch(r"\{([^}]*)\}", clause.strip())
        if not named:
            return False
        for item in named[1].split(","):
            item = item.strip()
            if item and not item.startswith("type ") and (" as " in item or not MUIX_FRAMES.fullmatch(item)):
                return False
            names.add(item)
    if not imports or re.search(r"(?:import|require)\s*\(\s*[\"'`]@mui/x-charts", bare):
        return False
    return not any(_spreads(code, match.end()) for match in re.finditer(r"<([A-Z]\w*)", code) if match[1] in names)


def _spreads(code: str, start: int) -> bool:
    """Whether the JSX tag whose name ends at ``start`` takes a spread, which can hold a series."""
    i = start
    while i < len(code) and code[i] != ">":
        if code[i] == "{":
            if re.compile(r"\{\s*\.\.\.").match(code, i):
                return True
            i = _closing(code, i)
            if i < 0:
                return True
        else:
            i += 1
    return False


def _search_facts(source: str, library: str) -> Facts | None:
    """R and Julia: only whether the library is there at all; None when it is."""
    code = re.sub(r"#=.*?=#", "", source, flags=re.S) if library == "makie" else source
    code = re.sub(r"#[^\n]*", "", code)
    used = r"Makie" if library == "makie" else r"ggplot|qplot|autoplot|geom_|stat_"
    return None if re.search(used, code) else Facts((), (), (), (), (), True, False)


def facts(source: str, library: str, language: str = "python") -> Facts | None:
    """The facts of one source, or None when it is not judged."""
    if language == "javascript":
        return _script_facts(source, library)
    if language != "python":
        return _search_facts(source, library)
    try:
        tree = ast.parse(source)
    except SyntaxError, ValueError:
        return None
    constants = _constants(tree)
    series, placeholders, subclasses, private = [], [], [], []
    marks: list[tuple[int, str]] = []
    docstrings = _docstrings(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            if node.bases:
                subclasses.append(node.lineno)
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_") and not node.attr.startswith("__"):
                private.append(node.lineno)
        elif isinstance(node, ast.Constant):
            if id(node) not in docstrings and isinstance(node.value, str) and _MARKUP_RE.search(node.value):
                marks.append((node.lineno, MARKUP))
        elif isinstance(node, ast.Call):
            kind = _mark(node)
            if kind:
                marks.append((node.lineno, kind))
            # `chart.add(title, values)`: a set's `add` takes one argument.
            if isinstance(node.func, ast.Attribute) and node.func.attr == "add":
                values = _argument(node, 1, "values")
                if values is not None:
                    (placeholders if _is_placeholder(values, constants) else series).append(node.lineno)
    # Every mark of pygal comes from a series, so without one that holds data the marks are the file's.
    no_data = library == "pygal" and not series and bool(marks) and not _pygal_doubt(tree, docstrings)
    if library == "plotly":
        series, layers, no_trace = _plotly(tree)
        marks += [(line, LAYER) for line in layers]
        no_data = no_trace and bool(layers)
    return Facts(
        tuple(sorted(series)),
        tuple(sorted(placeholders)),
        tuple(sorted(marks)),
        tuple(sorted(subclasses)),
        tuple(sorted(private)),
        _unused(tree, library, docstrings),
        no_data,
    )


def signal(found: Facts | None) -> str:
    """Why the source shows that the file draws the data itself (``SIGNAL_TEXT``), or ``NO_SIGNAL``."""
    if found is None:
        return NO_SIGNAL
    return UNUSED if found.unused else NO_DATA if found.no_data else NO_SIGNAL


def _side(source: str | None, language: str, library: str) -> dict:
    if source is None:
        return {"status": ABSENT, "signal": NO_SIGNAL}
    found = facts(source, library, language)
    if found is None:
        return {"status": UNJUDGED, "signal": NO_SIGNAL}
    return {
        "status": READ,
        "signal": signal(found),
        "series": list(found.series),
        "placeholders": list(found.placeholders),
        "marks": {kind: [line for line, k in found.marks if k == kind] for kind in KINDS},
        "subclasses": list(found.subclasses),
        "private": list(found.private),
    }


def build_record(new: str | None, prev: str | None, *, language: str, library: str) -> dict:
    """The record of one check: the facts of the file at the PR head and of its predecessor on main."""
    return {
        "version": RECORD_VERSION,
        "language": language,
        "library": library,
        "new": _side(new, language, library),
        "prev": _side(prev, language, library),
    }


def _at(lines: list[int]) -> str:
    """``3 (lines 12, 40, 41)``, with at most ``LINES_SHOWN`` line numbers."""
    if not lines:
        return "none"
    shown = ", ".join(str(line) for line in lines[:LINES_SHOWN])
    more = ", …" if len(lines) > LINES_SHOWN else ""
    return f"{len(lines)} (line{'s' if len(lines) > 1 else ''} {shown}{more})"


def side_lines(title: str, side: dict, language: str, library: str) -> list[str]:
    """One side of the reviewer's note, with the facts the scan knows how to read for this library."""
    if side["status"] == ABSENT:
        return [f"{title}: no file"]
    if side["status"] == UNJUDGED:
        return [f"{title}: not judged (the source alone says nothing here)"]
    lines = [f"{title}:"]
    if library in SERIES_LIBRARIES:
        lines.append(f"- series that hold data: {_at(side['series'])}")
        lines.append(f"- placeholder series (empty, zero or None): {_at(side['placeholders'])}")
    marks = [f"{kind}: {_at(drawn)}" for kind, drawn in side["marks"].items() if drawn]
    lines.append(f"- marks the file draws itself: {'; '.join(marks) or 'none'}")
    if language == "python":
        lines.append(f"- classes derived from another class: {_at(side['subclasses'])}")
        lines.append(f"- private attributes read: {_at(side['private'])}")
    lines.append(
        f"- signal THE FILE DRAWS THE DATA: {'yes, ' + SIGNAL_TEXT[side['signal']] if side['signal'] else 'no'}"
    )
    return lines


def note(record: dict) -> str:
    """The text the reviewer reads: the facts of both sides, and nothing the file itself says."""
    return "\n".join(
        [
            "Drawing route, read from the source (automation/scripts/draw_route.py).",
            "Counts and line numbers are facts and decide nothing by themselves. A signal that says yes is the answer",
            "for that side (review_route.json). One that says no leaves the question to you.",
            "",
            *side_lines("New implementation", record["new"], record["language"], record["library"]),
            "",
            *side_lines("Predecessor", record["prev"], record["language"], record["library"]),
            "",
        ]
    )


def notice_line(record: dict) -> str:
    """One log line, the same shape as ``canvas_gate`` and ``contract_check``."""

    def brief(side: dict) -> str:
        if side["status"] != READ:
            return side["status"]
        marks = sum(len(lines) for lines in side["marks"].values())
        return f"{'signal' if side['signal'] else 'ok'}/{len(side['series'])}/{len(side['placeholders'])}/{marks}"

    return (
        f"::notice::draw_route library={record['library']} new={brief(record['new'])} prev={brief(record['prev'])} "
        "(verdict/series/placeholders/own marks)"
    )


def _read(path: str | None) -> str | None:
    if not path:
        return None
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError, UnicodeDecodeError:
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0] if __doc__ else None)
    parser.add_argument("--source", required=True, help="the implementation at the PR head")
    parser.add_argument("--prev", help="the predecessor from main; a missing file is a first generation")
    parser.add_argument("--language", required=True)
    parser.add_argument("--library", required=True)
    parser.add_argument("--out", help="write the record as one JSON line")
    parser.add_argument("--note", help="write the reviewer's text")
    args = parser.parse_args(argv)
    record = build_record(_read(args.source), _read(args.prev), language=args.language, library=args.library)
    print(notice_line(record))
    if args.out:
        Path(args.out).write_text(json.dumps(record, sort_keys=True) + "\n", encoding="utf-8")
    if args.note:
        Path(args.note).write_text(note(record), encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary and (record["new"]["signal"] or record["prev"]["signal"]):
        sides = [f"{name}: {SIGNAL_TEXT[record[name]['signal']]}" for name in ("new", "prev") if record[name]["signal"]]
        try:
            with open(summary, "a", encoding="utf-8") as handle:
                handle.write(f"**Drawing route:** the file draws the data ({'; '.join(sides)})\n")
        except OSError as exc:  # the step drops both files on an error, and they are already written
            print(f"::warning::draw_route: the job summary was not written ({exc.__class__.__name__})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
