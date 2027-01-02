"""The syntax tree of Python code that a model wrote.

The service parses such code before a check has seen it: after an edit (`edits.py`), in a
data snippet (`data_code.py`) and in the validator (`validate.py`). `parse_python` is the
one way in. It refuses what would cost Python's parser far more than the size of the code
suggests and a declaration under which a file would be read as other text than the one
parsed here, and reports everything it cannot read as a `SyntaxError`.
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
_LINE_END = re.compile(r"\r\n|\r|\n")
"""Where Python ends a line of a file, at a lone carriage return too."""
_ENCODING = re.compile(r"coding[:=][ \t]*([-\w.]+)", re.ASCII)
"""The encoding a comment declares (PEP 263)."""
_UTF_8 = re.compile(r"utf8|utf[-_]8(?:[-_].*)?", re.IGNORECASE)
"""The names Python takes for UTF-8 in a declaration."""


def _declared_encoding(code: str) -> tuple[str, int] | None:
    """The encoding a file with this code declares for itself, with its line: in a comment in the first line, or in the
    second when the first holds no code."""
    for number, line in enumerate(_LINE_END.split(code, maxsplit=2)[:2], start=1):
        text = line.lstrip(" \t\f")
        if text and not text.startswith("#"):
            return None
        declared = _ENCODING.search(text)
        if declared is not None:
            return declared.group(1), number
    return None


def parse_python(code: str) -> ast.Module:
    """`ast.parse` with the grammar of Python 3.13.

    Raises `SyntaxError`, and nothing else, for code that is too long, declares another encoding
    than UTF-8, has a dotted name that is too long, is nested too deeply for the parser or holds
    text that is not UTF-8. Python ignores a declared encoding in a text and follows it in a file,
    so such code, written to a file, would run as another program than the one parsed here.
    """
    if len(code) > MAX_CODE_CHARS:
        raise SyntaxError(f"the code is longer than {MAX_CODE_CHARS:,} characters")
    declared = _declared_encoding(code)
    if declared is not None and not _UTF_8.fullmatch(declared[0]):
        error = SyntaxError("the comment declares another encoding than UTF-8 → remove it")
        error.lineno = declared[1]
        raise error
    long_name = _LONG_NAME.search(code)
    if long_name is not None:
        error = SyntaxError(f"a dotted name has more than {MAX_NAME_PARTS} parts")
        error.lineno = code.count("\n", 0, long_name.start()) + 1
        raise error
    try:
        return ast.parse(code, feature_version=(3, 13))
    except (ValueError, RecursionError, MemoryError) as exc:  # text that is not UTF-8, nesting
        raise SyntaxError(str(exc) or "the code is nested too deeply") from exc
