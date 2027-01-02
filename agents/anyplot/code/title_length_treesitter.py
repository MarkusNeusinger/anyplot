"""`title_length.py` for the files that are read with tree-sitter (R, Julia, JavaScript).

A module of its own, because the generation pipeline scans Python files with the Python normaliser where tree-sitter is
not installed.
"""

import re
from collections.abc import Iterable

from tree_sitter import Node

from .title_length import LengthEdits, TextEdit, at_least
from .treesitter import Source, walk


BINDINGS = frozenset({"binary_operator", "assignment", "variable_declarator", "assignment_expression"})
"""The grammars' nodes that bind a name to a value (R, Julia, JavaScript twice), beside other uses that `_bound_name`
tells apart."""
CALLS = frozenset({"call", "call_expression"})
ARGUMENTS = frozenset({"argument", "arguments", "argument_list"})
_NUMBER = re.compile(r"(\d+(?:\.\d*)?)L?")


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
            span = source.node_span(node)
            found, change = at_least((span.start, span.end), span.lines(), measured, greatest, others)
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
