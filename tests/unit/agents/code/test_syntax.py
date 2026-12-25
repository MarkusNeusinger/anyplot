"""Tests for agents/anyplot/code/syntax.py: the one way the service parses Python code that a model wrote."""

import ast
import time

import pytest

from agents.anyplot.code import data_code, edits, syntax, validate
from agents.anyplot.code.syntax import MAX_NAME_PARTS, parse_python
from agents.anyplot.schemas import MAX_CODE_CHARS


LONG_NAME = "a" + ".a" * MAX_NAME_PARTS
"""One part more than allowed."""


def test_code_is_parsed_as_ast_parse_does() -> None:
    code = "import numpy.random as r\n\n\ndef f(a, *b):\n    return a.b.c[0] + 1.5\n"
    assert ast.dump(parse_python(code)) == ast.dump(ast.parse(code))


def test_the_grammar_is_that_of_python_3_13() -> None:
    with pytest.raises(SyntaxError):
        parse_python("try:\n    a\nexcept b, c:\n    d\n")


@pytest.mark.parametrize(
    "code",
    [
        pytest.param(f"import {LONG_NAME}\n", id="import"),
        pytest.param(f"from {LONG_NAME} import b\n", id="from import"),
        pytest.param(f"from ..{LONG_NAME} import b\n", id="relative import"),
        pytest.param("import " + LONG_NAME.replace(".", " .\t") + "\n", id="spaces around the dots"),
        pytest.param("import " + LONG_NAME.replace(".", "\\\n.\\\n") + "\n", id="line continuations"),
        pytest.param("import " + LONG_NAME.replace("a", "é") + "\n", id="a letter beyond ASCII"),
        pytest.param("import " + LONG_NAME.replace("a", "e\u0301") + "\n", id="a combining mark"),
        pytest.param("import " + LONG_NAME.replace("a", "_1") + "\n", id="an underscore and a digit"),
        pytest.param("import " + LONG_NAME.replace("a", "A") + "\n", id="a capital letter"),
    ],
)
def test_a_long_dotted_name_never_reaches_the_parser(monkeypatch: pytest.MonkeyPatch, code: str) -> None:
    ast.parse(code)  # Python itself takes it
    monkeypatch.setattr(syntax.ast, "parse", lambda *args, **kwargs: pytest.fail("parsed"))
    with pytest.raises(SyntaxError, match="more than 100 parts") as error:
        parse_python("x = 1\n" + code)
    assert error.value.lineno == 2


@pytest.mark.parametrize(
    "code",
    [
        pytest.param("import a" + ".a" * (MAX_NAME_PARTS - 1) + "\n", id="as many parts as allowed"),
        pytest.param("x = [" + "0.5, " * 500 + "]\n", id="numbers"),
        pytest.param("# [" + "0. 1. " * 200 + "]\n", id="a printed array in a comment"),
        pytest.param("# " + "." * 500 + "\n# " + "One sentence. " * 200 + "\n", id="dots and sentences in a comment"),
        pytest.param("\n".join(["ax.plot(a.b)"] * 500) + "\n", id="many short names"),
    ],
)
def test_other_dots_are_no_long_name(code: str) -> None:
    assert parse_python(code).body is not None


@pytest.mark.parametrize(
    "code",
    [
        pytest.param(("a." * 99 + "a ") * 240, id="many names just within the limit"),
        pytest.param("a" * 48_000, id="one word"),
        pytest.param(("a" + " " * 50) * 940, id="words and spaces"),
        pytest.param(("a" + " " * 240 + "." + " " * 240) * 99, id="spaces around few dots"),
        pytest.param("a\u00a0." * 99 + "a", id="blanks beyond ASCII"),
    ],
)
def test_the_search_for_long_names_takes_no_time(code: str) -> None:
    started = time.process_time()
    assert syntax._LONG_NAME.search(code) is None
    assert time.process_time() - started < 0.5


@pytest.mark.parametrize(
    ("code", "message"),
    [
        pytest.param("x = 1 #" + "a" * MAX_CODE_CHARS, "longer than 49,152 characters", id="too long"),
        pytest.param("x = '\ud800'\n", "surrogates not allowed", id="not UTF-8"),
        pytest.param("x = 1\x00\n", "null bytes", id="null byte"),
        pytest.param("x = " + "-" * 20_000 + "1\n", "complex|nested", id="too deep for the parser"),
    ],
)
def test_code_that_cannot_be_read_is_a_syntax_error(code: str, message: str) -> None:
    with pytest.raises(SyntaxError, match=message):
        parse_python(code)


@pytest.mark.parametrize("error", [RecursionError, MemoryError, ValueError])
def test_an_error_without_a_text_gets_one(monkeypatch: pytest.MonkeyPatch, error: type[Exception]) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise error

    monkeypatch.setattr(syntax.ast, "parse", refuse)
    with pytest.raises(SyntaxError, match="nested too deeply"):
        parse_python("x = 1\n")


@pytest.mark.parametrize(
    "code",
    [
        pytest.param(f"import {LONG_NAME}\n", id="long name"),
        pytest.param("x = " + "-" * 20_000 + "1\n", id="too deep for the parser"),
        pytest.param("x = '\ud800'\n", id="not UTF-8"),
        pytest.param("x = 1 #" + "a" * MAX_CODE_CHARS, id="too long"),
    ],
)
def test_each_first_look_at_the_code_leaves_the_report_to_the_validator(code: str) -> None:
    assert edits.protected_drift("x = 1\n", code) == []
    assert edits.new_literals("x = 1\n", code) == []
    assert edits.restore_protected("x = 1\n", code) is None
    assert data_code.strip_main_guard(code) == code
    findings = validate.validate_security(code, library="matplotlib")
    assert [finding.rule for finding in findings] in (["syntax"], ["encoding"], ["size"])
