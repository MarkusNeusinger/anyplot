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
"""

import ast
import re
from collections.abc import Iterable

from tree_sitter import Node

from .regions import SourceIndex, Span
from .treesitter import Source, walk
from .treesitter import Span as GrammarSpan


TextEdit = tuple[int, int, str]  # replace code[start:end] with the text
LengthEdits = tuple[list[TextEdit], list[str]]  # the edits and the changes they make
BINDINGS = frozenset({"binary_operator", "assignment", "variable_declarator", "assignment_expression"})
"""The grammars' nodes that bind a name to a value (R, Julia, JavaScript twice), beside other uses that `_bound_name`
tells apart."""
CALLS = frozenset({"call", "call_expression"})
ARGUMENTS = frozenset({"argument", "arguments", "argument_list"})
_NUMBER = re.compile(r"(\d+(?:\.\d*)?)L?")


def _at_least(span: Span | GrammarSpan, least: int, greatest: str, others: list[float] | None) -> LengthEdits:
    """The edit for one length; `others` are the numbers beside it when it stands in a maximum already."""
    if others is not None and any(other >= least for other in others):
        return [], []
    edits = [(span.end, span.end, f", {least}" if others is not None else f", {least})")]
    if others is None:
        edits.insert(0, (span.start, span.start, f"{greatest}("))
    return edits, [f"kept the length of the emptied title at {span.lines()}"]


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
            found, change = _at_least(index.node_span(node), least[measured.id], "max", others)
            edits += found
            changes += change
    return edits, changes


def _calls(node: ast.AST, name: str) -> bool:
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == name


def title_lengths(source: Source, titles: Iterable[tuple[Node, int]], *, length: str, greatest: str) -> LengthEdits:
    """`python_title_lengths` for a file read with tree-sitter: `titles` with the lengths the language gives them,
    `length` as the language writes the length of a text (`"nchar({})"`, `"{}.length"`), and its maximum (`max`,
    `Math.max`)."""
    least: dict[str, int] = {}
    for title, count in titles:
        name = _bound_name(source, title)
        if name is not None:
            least[length.format(name)] = max(count, least.get(length.format(name), 0))
    edits: list[TextEdit] = []
    changes: list[str] = []
    for node in walk(source.root) if least else ():
        if node.type not in CALLS and node.type != "member_expression":
            continue
        measured = least.get("".join(source.text(node).split()))
        if measured is not None:
            others = _beside_in_a_maximum(source, node, greatest)
            found, change = _at_least(source.node_span(node), measured, greatest, others)
            edits += found
            changes += change
    return edits, changes


def _bound_name(source: Source, value: Node) -> str | None:
    """The variable that `value` is bound to (`title <- "..."`, `const title = "..."`), no argument of that name."""
    parent = value.parent
    if parent is None or parent.type not in BINDINGS or (parent.parent is not None and parent.parent.type in ARGUMENTS):
        return None
    binds = any(child.child_count == 0 and source.text(child) in ("=", "<-") for child in parent.children)
    target = parent.named_children[0]
    return source.text(target) if binds and target.type == "identifier" and parent.children[-1] == value else None


def _beside_in_a_maximum(source: Source, node: Node, greatest: str) -> list[float] | None:
    """The numbers written beside `node` in a call of the language's maximum, None outside one."""
    argument, call = node, node.parent
    while call is not None and call.type in ARGUMENTS:
        argument, call = call, call.parent
    if call is None or call.type not in CALLS or argument == node or source.text(call.named_children[0]) != greatest:
        return None
    numbers = (_NUMBER.fullmatch(source.text(child)) for child in argument.named_children)
    return [float(number[1]) for number in numbers if number is not None]
