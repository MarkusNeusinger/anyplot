"""The length of an emptied catalogue title in all four languages (`agents/anyplot/code/title_length.py`), through the
normaliser of each: a division by it gives the size of a title that fits, and everything else stays as the file has it.

An expression is written once, with `LEN` for the title's length, `MAX` for the language's maximum and `IF(test, then,
otherwise)` for its conditional."""

import re

import pytest

from agents.anyplot.code.normalise import normalise as normalise_python
from agents.anyplot.code.profiles.javascript.normalise import normalise as normalise_javascript
from agents.anyplot.code.profiles.julia.normalise import normalise as normalise_julia
from agents.anyplot.code.profiles.r.normalise import normalise as normalise_r


TITLE = "bar-basic · anylang · anylib · anyplot.ai"
LANGUAGES = {
    # the statement that binds a name, the length, the maximum, the conditional
    "python": ("{} = {}", "len(title)", "max", r"\2 if \1 else \3"),
    "r": ("{} <- {}", "nchar(title)", "max", r"if (\1) \2 else \3"),
    "julia": ("{} = {}", "length(title)", "max", r"\1 ? \2 : \3"),
    "chartjs": ("const {} = {};", "title.length", "Math.max", r"\1 ? \2 : \3"),
    "muix": ("const {} = {};", "title.length", "Math.max", r"\1 ? \2 : \3"),
}


def program(language: str, title: str, statements: dict[str, str]) -> str:
    bind, length, greatest, conditional = LANGUAGES[language]
    lines = [bind.format("title", f'"{title}"')]
    for name, expression in statements.items():
        written = re.sub(r"IF\((.+?), (.+), (.+?)\)", conditional, expression)
        lines.append(bind.format(name, written.replace("LEN", length).replace("MAX", greatest)))
    return "\n".join(lines) + "\n"


def normalised(language: str, code: str) -> str:
    if language == "python":
        return normalise_python(code, library="matplotlib")
    if language in ("r", "julia"):
        return (normalise_r if language == "r" else normalise_julia)(code)
    return normalise_javascript(code, library=language).removeprefix("//# anyplot-orientation: landscape\n")


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize(
    ("expression", "guarded"),
    [
        ("12 * 67 / LEN", "12 * 67 / MAX(LEN, 67)"),
        ("(12 * 67.0) / LEN", "(12 * 67.0) / MAX(LEN, 67)"),
        ("MAX(8, 12 * 67 / LEN)", "MAX(8, 12 * 67 / MAX(LEN, 67))"),
        # no number of characters in front of the length: a width in pixels, a fraction, a name, a product
        ("1800 / LEN", "1800 / MAX(LEN, 1)"),
        ("0.5 / LEN", "0.5 / MAX(LEN, 1)"),
        ("width / LEN", "width / MAX(LEN, 1)"),
        ("60 / (0.6 * LEN)", "60 / (0.6 * MAX(LEN, 1))"),
        # a test that holds for an empty title protects nothing
        ("IF(LEN < 67, 12 * 67 / LEN, 12)", "IF(LEN < 67, 12 * 67 / MAX(LEN, 67), 12)"),
        ("IF(other > 67, 12 * 67 / LEN, 12)", "IF(other > 67, 12 * 67 / MAX(LEN, 67), 12)"),
    ],
)
def test_a_length_that_divides_counts_as_that_of_a_title_that_fits(
    language: str, expression: str, guarded: str
) -> None:
    result = normalised(language, program(language, TITLE, {"size": expression}))

    assert result == program(language, "", {"size": guarded})
    assert normalised(language, result) == result


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize(
    "expression",
    [
        "12 * 67 / MAX(LEN, 67)",
        "IF(LEN > 67, 12 * 67 / LEN, 12)",
        "IF(LEN <= 67, 12, 12 * 67 / LEN)",
        "LEN / 67",
        "0.6 * LEN",
    ],
)
def test_what_the_file_protects_and_what_divides_nothing_stays(language: str, expression: str) -> None:
    result = normalised(language, program(language, TITLE, {"size": expression}))

    assert result == program(language, "", {"size": expression})


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_length_that_a_name_keeps_is_guarded_where_it_is_kept(language: str) -> None:
    for use, kept in (("12 * 67 / n", "MAX(LEN, 67)"), ("IF(n > 67, 12 * 67 / n, 12)", "LEN")):
        result = normalised(language, program(language, TITLE, {"n": "LEN", "size": use}))

        assert result == program(language, "", {"n": kept, "size": use})


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_length_of_another_text_stays(language: str) -> None:
    bind, length, _, _ = LANGUAGES[language]
    other = bind.format("label", '""') + "\n" + bind.format("size", "12 * 67 / " + length.replace("title", "label"))
    code = program(language, TITLE, {"n": "1"}) + other + "\n"

    assert normalised(language, code) == code.replace(TITLE, "")


def test_an_unchanged_form_computes_the_full_size() -> None:
    lines = {"capped": "round(12 * min(1, 67 / LEN))", "bare": "MAX(8, round(12 * 67 / LEN))"}
    sizes: dict[str, object] = {}
    exec(normalised("python", program("python", TITLE, lines)), sizes)

    assert (sizes["title"], sizes["capped"], sizes["bare"]) == ("", 12, 12)
