#!/usr/bin/env python3
"""By which route a chart is drawn: facts about one implementation file.

The review asks of every file who draws its data, the library or the file
itself, and a file that does it itself scores at most 79
(``prompts/quality-criteria.md``, "The drawing route"). Most of that is a
judgement. Two things are not, and this script reads them from the source:

- **The facts**, for every Python file: the calls that hand the chart a
  series, the ones that hand it a placeholder, the marks the file draws itself
  around the chart, the classes it derives from another class, and the private
  attributes it reads. The reviewer gets them as a note and weighs them.
- **The signal**: the file draws the data itself, and the source shows it. It
  has two forms. ``no_data``, for pygal only: *no* series of the file holds
  data, and the file draws marks of its own. ``unused``, for every Python
  library: the file never loads the library, or (seaborn) calls nothing of it
  that draws. Nobody judges the signal: the cap holds whatever the review says.

The script knows nothing of the spec. The question is asked of the file, so a
maze or a chessboard needs no exception: a library that is handed its walls or
squares draws it.

The signal is narrow on purpose, because nobody overrules it:

- A placeholder next to real series (an empty series that only adds a legend
  entry) is no signal.
- A mark is an element that can carry a value (``rect``, ``path``, ``circle``,
  ``ellipse``, ``line``, ``polygon``, ``polyline``), never text or a group, so
  a label, a title or a background note a file adds is none.
- A series counts as a placeholder only when its values are written out as
  empty, zero, ``None`` or NaN, in place or under a name that is bound once at
  the top of the file and never changed. Anything the scan cannot read counts
  as data.
- A docstring is no drawing, whatever it says.
- A library counts as used as soon as the scan cannot rule it out: a name it
  does not know as styling, a string that names the module (``import_module``),
  the module handed on as a value.
- A file that does not parse, or is not Python, is not judged.

What a signal cannot see stays with the reviewer: a file that hands pygal its
data invisibly and draws the chart beside it passes here, and so does every
JavaScript, R and Julia file.

Marks are found in three spellings: ``svg.node(parent, "rect")``, an element
tree (``SubElement(parent, "rect")``, ``Element("{ns}rect")``), and markup in a
string or f-string (``"<rect ..."``).

Stdlib only, and the file under review is parsed, never run: ``impl-review.yml``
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
# The library ``no_data`` judges: every mark of pygal comes from a series, and the scan knows how a file adds one.
NO_DATA_LIBRARIES = frozenset({"pygal"})
# The module of a library whose id is not its name.
MODULES = {"letsplot": "lets_plot"}
# What a file can use of seaborn without seaborn drawing anything.
SEABORN_STYLING = frozenset(
    "axes_style blend_palette color_palette crayon_palette cubehelix_palette dark_palette desaturate despine "
    "diverging_palette get_data_home get_dataset_names hls_palette husl_palette light_palette load_dataset "
    "move_legend mpl_palette plotting_context reset_defaults reset_orig saturate set set_color_codes set_context "
    "set_hls_values set_palette set_style set_theme xkcd_palette".split()
)
# A side's status. ``absent``: no file. ``unjudged``: not Python, or it does not parse.
READ, ABSENT, UNJUDGED = "read", "absent", "unjudged"
STATUSES = (READ, ABSENT, UNJUDGED)

MARKS = frozenset({"rect", "path", "circle", "ellipse", "line", "polygon", "polyline"})
_MARKUP_RE = re.compile(r"<(?:[A-Za-z][\w.-]*:)?(?:" + "|".join(sorted(MARKS)) + r")[\s/>]")
NODE, TREE, MARKUP = "svg.node", "element tree", "SVG markup"
KINDS = (NODE, TREE, MARKUP)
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


def facts(source: str, library: str) -> Facts | None:
    """The facts of one Python source, or None when it does not parse."""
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
    return Facts(
        tuple(sorted(series)),
        tuple(sorted(placeholders)),
        tuple(sorted(marks)),
        tuple(sorted(subclasses)),
        tuple(sorted(private)),
        _unused(tree, library, docstrings),
    )


def signal(library: str, found: Facts | None) -> str:
    """Why the source shows that the file draws the data itself (``SIGNAL_TEXT``), or ``NO_SIGNAL``."""
    if found is None:
        return NO_SIGNAL
    if found.unused:
        return UNUSED
    return NO_DATA if library in NO_DATA_LIBRARIES and not found.series and found.marks else NO_SIGNAL


def _side(source: str | None, language: str, library: str) -> dict:
    if source is None:
        return {"status": ABSENT, "signal": NO_SIGNAL}
    found = facts(source, library) if language == "python" else None
    if found is None:
        return {"status": UNJUDGED, "signal": NO_SIGNAL}
    return {
        "status": READ,
        "signal": signal(library, found),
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


def side_lines(title: str, side: dict) -> list[str]:
    """One side of the reviewer's note."""
    if side["status"] == ABSENT:
        return [f"{title}: no file"]
    if side["status"] == UNJUDGED:
        return [f"{title}: not judged (the facts are read from Python files only)"]
    marks = [f"{kind}: {_at(lines)}" for kind, lines in side["marks"].items() if lines]
    return [
        f"{title}:",
        f"- series that hold data: {_at(side['series'])}",
        f"- placeholder series (empty, zero or None): {_at(side['placeholders'])}",
        f"- marks the file draws itself: {'; '.join(marks) or 'none'}",
        f"- classes derived from another class: {_at(side['subclasses'])}",
        f"- private attributes read: {_at(side['private'])}",
        f"- signal THE FILE DRAWS THE DATA: {'yes, ' + SIGNAL_TEXT[side['signal']] if side['signal'] else 'no'}",
    ]


def note(record: dict) -> str:
    """The text the reviewer reads: the facts of both sides, and nothing the file itself says."""
    return "\n".join(
        [
            "Drawing route, read from the source (automation/scripts/draw_route.py).",
            "Counts and line numbers are facts and decide nothing by themselves. A signal that says yes is the answer",
            "for that side (review_route.json). One that says no leaves the question to you.",
            "",
            *side_lines("New implementation", record["new"]),
            "",
            *side_lines("Predecessor", record["prev"]),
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
