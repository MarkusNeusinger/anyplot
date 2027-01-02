"""The length of an emptied catalogue title, for the files that size the title's font by it.

The normalisers write `""` over the catalogue title, and many files choose its font size by its length, as in
`22 * 67 / len(title)`. The length of the empty text is 0: a division by zero in Python, an infinite size elsewhere. So
the length counts as at least that of the catalogue text, `max(len(title), 74)`. The form then draws an empty or a short
title in the size of the catalogue's own, never in a larger one, and makes a longer one smaller as the file says.

The length is changed where the code reads it, whatever it does with it: in the catalogue a title's length only ever
decides the title's size. Inside a maximum the number joins the others, and is left out where one of them is as large.

Only a name bound to the catalogue text itself is followed, so none of this covers a title that the file puts together:
one made from parts, such as `paste0(station, " · ...")`, has the length it has without the emptied part, and one written
as an f-string is not emptied and has its own, so a short new title in its place can come out larger.

This module reads Python; `title_length_treesitter.py` does the same for the other languages.
"""

import ast
from collections.abc import Iterable

from .regions import SourceIndex


TextEdit = tuple[int, int, str]  # replace code[start:end] with the text
LengthEdits = tuple[list[TextEdit], list[str]]  # the edits and the changes they make


def at_least(place: tuple[int, int], lines: str, least: int, greatest: str, others: list[float] | None) -> LengthEdits:
    """The edit for the length that stands at `place`, its start and end in the code; `others` are the numbers beside
    it when it stands in a maximum already."""
    if others is not None and any(other >= least for other in others):
        return [], []
    start, end = place
    edits = [(end, end, f", {least}" if others is not None else f", {least})")]
    if others is None:
        edits.insert(0, (start, start, f"{greatest}("))
    return edits, [f"kept the length of the emptied title at {lines}"]


def python_title_lengths(tree: ast.Module, index: SourceIndex, titles: Iterable[ast.Constant]) -> LengthEdits:
    """The edits that keep the lengths of the names bound to `titles`, the texts a step empties in a Python file, and
    the changes they make."""
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    least: dict[str, int] = {}
    for title in titles:
        parent = parents[title]
        targets = parent.targets if isinstance(parent, ast.Assign) else []
        if isinstance(parent, ast.AnnAssign | ast.NamedExpr):
            targets = [parent.target]
        for target in targets:
            if isinstance(target, ast.Name):
                least[target.id] = max(len(str(title.value)), least.get(target.id, 0))
    edits: list[TextEdit] = []
    changes: list[str] = []
    for node in ast.walk(tree) if least else ():
        if not (_calls(node, "len") and isinstance(node, ast.Call) and len(node.args) == 1):
            continue
        measured, parent = node.args[0], parents[node]
        if isinstance(measured, ast.Name) and measured.id in least:
            others = None
            if _calls(parent, "max") and isinstance(parent, ast.Call) and node in parent.args:
                values = [argument.value for argument in parent.args if isinstance(argument, ast.Constant)]
                others = [float(value) for value in values if isinstance(value, int | float)]
            span = index.node_span(node)
            found, change = at_least((span.start, span.end), span.lines(), least[measured.id], "max", others)
            edits += found
            changes += change
    return edits, changes


def _calls(node: ast.AST, name: str) -> bool:
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == name
