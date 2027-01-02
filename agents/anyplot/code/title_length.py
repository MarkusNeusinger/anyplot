"""The length of an emptied catalogue title, for the files that size the title's font by it.

The normalisers write `""` over the catalogue title, and many files size it by its length: `22 * 67 / len(title)`, where
67 characters fit at full size. Of an empty text that divides by zero in Python and is an infinite size elsewhere.
Counted as one character it is a size above 1,000, whose line leaves ggplot2 and Chart.js no room for the plot. So a
length that divides counts as at least the number in front of it, `22 * 67 / max(len(title), 67)`, a form some files
write themselves, or as at least 1 where no number of characters stands there. What the file protects itself stays: a
length inside a `max(...)`, and a division only for a longer title (`... if len(title) > 67 else 22`). A length kept under
a name (`n = len(title)`) is changed once, where it is kept.
"""

import ast
import re
from collections.abc import Iterable, Iterator

from tree_sitter import Node

from .regions import SourceIndex, Span
from .treesitter import COMMENTS, Source, walk
from .treesitter import Span as GrammarSpan


MAX_TITLE_CHARS = 200
"""The largest number in front of a length that is read as a number of characters; a larger one is a width in pixels."""

TextEdit = tuple[int, int, str]  # replace code[start:end] with the text
Guards = tuple[list[TextEdit], list[str]]  # the edits and the changes they make
Step = tuple[str, str, bool]
"""What a node does with a part of it: takes a maximum (`max`), divides by it (`divide`, with the number in front when the
length alone divides), or runs it on a condition (`test`, with the condition, and whether the part runs when it
holds)."""
Use = tuple[str, Iterable[Step]]  # how the code writes a length, and the steps from there outwards
_WHOLE = re.compile(r"(\d+)(?:\.0*)?L?")
_TEST = re.compile(r"\(*(.+?)([<>])=?[\w.]+\)*")


def _floor(length: str, steps: Iterable[Step]) -> str | None:
    """What a length counts as at least, or None when it divides nothing or the file protects it."""
    floor = None
    for kind, text, holds in steps:
        if kind == "max" and floor is None:
            return None
        if kind == "divide" and floor is None:
            number = _WHOLE.fullmatch(text)
            floor = number[1] if number is not None and 1 <= int(number[1]) <= MAX_TITLE_CHARS else "1"
        test = _TEST.fullmatch("".join(text.split())) if kind == "test" else None
        if test is not None and test[1] == length and (test[2] == ">") is holds:
            return None
    return floor


def _guarded(lengths: Iterable[tuple[Span | GrammarSpan, list[Use]]], greatest: str) -> Guards:
    edits: list[TextEdit] = []
    changes: list[str] = []
    for span, uses in lengths:
        floor = next((found for use in uses if (found := _floor(*use)) is not None), None)
        if floor is not None:
            edits += [(span.start, span.start, f"{greatest}("), (span.end, span.end, f", {floor})")]
            changes.append(f"guarded the length of the emptied title at {span.lines()}")
    return edits, changes


def python_length_guards(tree: ast.Module, index: SourceIndex, titles: Iterable[ast.expr]) -> Guards:
    """The edits that guard the lengths of the names bound to `titles`, the texts a step empties in a Python file, and
    the changes they make."""
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    names = [node for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)]

    def bound_name(value: ast.expr) -> str | None:
        parent = parents[value]
        target = parent.targets[0] if isinstance(parent, ast.Assign) else getattr(parent, "target", None)
        return target.id if isinstance(target, ast.Name) else None

    def steps(node: ast.AST) -> Iterator[Step]:
        length = node
        while (parent := parents.get(node)) is not None:
            if isinstance(parent, ast.Call) and ast.unparse(parent.func) == "max":
                yield "max", "", True
            elif isinstance(parent, ast.BinOp) and isinstance(parent.op, ast.Div) and parent.right is node:
                left = parent.left
                while isinstance(left, ast.BinOp):
                    left = left.right
                yield "divide", ast.unparse(left) if node is length else "", True
            elif isinstance(parent, ast.IfExp | ast.If) and parent.test is not node:
                body = parent.body if isinstance(parent.body, list) else [parent.body]
                yield "test", ast.unparse(parent.test), node in body
            node = parent

    def lengths() -> Iterator[tuple[Span, list[Use]]]:
        titled = {bound_name(title) for title in titles}
        for name in names:
            call, text = parents[name], f"len({name.id})"
            if name.id in titled and isinstance(call, ast.Call) and ast.unparse(call) == text:
                kept = bound_name(call)
                uses: list[Use] = [(use.id, steps(use)) for use in names if use.id == kept]
                yield index.node_span(call), uses if kept is not None else [(text, steps(call))]

    return _guarded(lengths(), "max")


def length_guards(source: Source, titles: Iterable[Node], *, length: str, greatest: str) -> Guards:
    """`python_length_guards` for a file read with tree-sitter: `length` is how the language writes the length of a text
    (`"nchar({})"`, `"{}.length"`), and `greatest` its maximum (`max`, `Math.max`)."""

    def parts(node: Node) -> list[Node]:
        return [child for child in node.named_children if child.type not in COMMENTS and child.type != "operator"]

    def has(node: Node, *operators: str) -> bool:
        return any(child.child_count == 0 and source.text(child) in operators for child in node.children)

    def bound_name(value: Node) -> str | None:
        found = parts(value.parent) if value.parent is not None and has(value.parent, "=", "<-") else []
        binds = len(found) > 1 and found[0].type == "identifier" and found[-1] == value
        return source.text(found[0]) if binds else None

    def steps(node: Node) -> Iterator[Step]:
        alone = True
        while (parent := node.parent) is not None:
            found = parts(parent)
            if parent.type in ("call", "call_expression") and source.text(found[0]) == greatest:
                yield "max", "", True
            elif parent.type in ("binary_operator", "binary_expression") and has(parent, "/") and found[-1] == node:
                left = found[0]
                while inner := parts(left):
                    left = inner[-1]
                yield "divide", source.text(left) if alone else "", True
            elif parent.type in ("ternary_expression", "if_statement") and found[0] != node:
                yield "test", source.text(found[0]), found[1] == node
            node, alone = parent, alone and parent.type == "parenthesized_expression"

    def lengths() -> Iterator[tuple[GrammarSpan, list[Use]]]:
        titled = {length.format(name) for title in titles if (name := bound_name(title)) is not None}
        nodes = list(walk(source.root)) if titled else []
        names = [(source.text(node), node) for node in nodes if node.type == "identifier"]
        for node in nodes:
            measures = node.type in ("call", "call_expression", "member_expression")
            text = "".join(source.text(node).split()) if measures else ""
            if text in titled:
                kept = bound_name(node)
                uses: list[Use] = [(name, steps(use)) for name, use in names if name == kept]
                yield source.node_span(node), uses if kept is not None else [(text, steps(node))]

    return _guarded(lengths(), greatest)
