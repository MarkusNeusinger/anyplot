"""The syntax tree of Python code that a model wrote.

The service parses such code before a check has seen it: after an edit (`edits.py`), in a
data snippet (`data_code.py`) and in the validator (`validate.py`). `parse_python` is the
one way in. It refuses what would cost Python's parser far more than the size of the code
suggests, and reports everything it cannot read as a `SyntaxError`.
No ADK import.
"""

import ast
import re

from ..schemas import MAX_CODE_CHARS


MAX_NAME_PARTS = 100
"""Parts of a dotted name (`a.b.c` has three). Python's parser joins the parts of a module path one by one, so the
work grows with the square of their number; the validator refuses an attribute chain of that length anyway."""

_NAME_CHAR = r"[^\x00-/:-@\[-^`{-\x7f]"
"""A character a name may hold: ASCII letters, digits, `_` and, without a closer look, everything beyond ASCII."""
_LONG_NAME = re.compile(rf"(?<!{_NAME_CHAR})(?:(?![0-9]){_NAME_CHAR}++[\s\\]*+\.[\s\\]*+){{{MAX_NAME_PARTS}}}")
"""More parts than `MAX_NAME_PARTS`, also with spaces or line continuations around the dots. No part starts with a digit,
so a printed array (`[0. 1. 0.]`) in a comment is none. The quantifiers are possessive, because a blank beyond ASCII is
both a name character and a blank."""


def parse_python(code: str) -> ast.Module:
    """`ast.parse` with the grammar of Python 3.13.

    Raises `SyntaxError`, and nothing else, for code that is too long, has a dotted name
    that is too long, is nested too deeply for the parser or holds text that is not UTF-8.
    """
    if len(code) > MAX_CODE_CHARS:
        raise SyntaxError(f"the code is longer than {MAX_CODE_CHARS:,} characters")
    long_name = _LONG_NAME.search(code)
    if long_name is not None:
        error = SyntaxError(f"a dotted name has more than {MAX_NAME_PARTS} parts")
        error.lineno = code.count("\n", 0, long_name.start()) + 1
        raise error
    try:
        return ast.parse(code, feature_version=(3, 13))
    except (ValueError, RecursionError, MemoryError) as exc:  # text that is not UTF-8, nesting
        raise SyntaxError(str(exc) or "the code is nested too deeply") from exc
