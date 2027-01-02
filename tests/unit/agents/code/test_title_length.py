"""The length of an emptied catalogue title in all four languages (`agents/anyplot/code/title_length.py`), through the
normaliser of each: it counts as at least the length of the catalogue text, so the form draws the title in the
catalogue's size.

An expression is written once, with `LEN` for the title's length, `MAX` for the language's maximum and `IF(test, then,
otherwise)` for its conditional."""

import re

import pytest

from agents.anyplot.code.normalise import normalise as normalise_python
from agents.anyplot.code.profiles.javascript.normalise import normalise as normalise_javascript
from agents.anyplot.code.profiles.julia.normalise import normalise as normalise_julia
from agents.anyplot.code.profiles.r.normalise import normalise as normalise_r


TITLE = "bar-basic · anylang · anylib · anyplot.ai"
COUNT = len(TITLE)
LONG_TITLE = f"What the plot shows, said in one long heading · {TITLE}"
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
    "expression",
    [
        "12 * 67 / LEN",
        "MAX(8, 12 * 67 / LEN)",
        "1800 / (0.6 * LEN)",
        "IF(LEN > 67, 12 * 67 / LEN, 12)",
        "IF(LEN <= 67, 12, 12 * 67 / LEN)",
        "LEN",
    ],
)
def test_the_length_counts_as_at_least_that_of_the_catalogue_text(language: str, expression: str) -> None:
    _, length, greatest, _ = LANGUAGES[language]
    result = normalised(language, program(language, TITLE, {"size": expression}))

    assert result == program(language, "", {"size": expression}).replace(length, f"{greatest}({length}, {COUNT})")
    assert normalised(language, result) == result


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize(
    ("written", "kept"),
    [
        ("MAX(LEN, 67)", "MAX(LEN, 67)"),
        ("MAX(67, LEN)", "MAX(67, LEN)"),
        ("MAX(LEN, 30)", f"MAX(LEN, {COUNT}, 30)"),
        ("MAX(30, LEN)", f"MAX(30, LEN, {COUNT})"),
    ],
)
def test_a_maximum_that_is_there_takes_the_number_when_it_needs_it(language: str, written: str, kept: str) -> None:
    result = normalised(language, program(language, TITLE, {"size": f"12 * 67 / {written}"}))

    assert result == program(language, "", {"size": f"12 * 67 / {kept}"})
    assert normalised(language, result) == result


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_length_of_another_text_stays(language: str) -> None:
    bind, length, _, _ = LANGUAGES[language]
    other = bind.format("label", '""') + "\n" + bind.format("size", "12 * 67 / " + length.replace("title", "label"))
    code = program(language, TITLE, {"n": "1"}) + other + "\n"

    assert normalised(language, code) == code.replace(TITLE, "")


@pytest.mark.parametrize("language", ["python", "r", "julia"])
def test_an_argument_called_title_binds_no_name(language: str) -> None:
    code = program(language, "Sales", {"size": "12 * 67 / LEN"}) + f'show(title = "{TITLE}")\n'

    assert normalised(language, code) == code.replace(TITLE, "")


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_number_is_the_length_the_language_counts(language: str) -> None:
    """JavaScript counts a character outside the basic plane, such as a clef, as two."""
    _, length, greatest, _ = LANGUAGES[language]
    count = COUNT + (4 if language in ("chartjs", "muix") else 3)
    result = normalised(language, program(language, f"\U0001d11e· {TITLE}", {"size": "12 * 67 / LEN"}))

    assert result == program(language, "", {"size": f"12 * 67 / MAX(LEN, {count})"})
    assert f"{greatest}({length}, {count})" in result


@pytest.mark.parametrize("catalogue_title", [TITLE, LONG_TITLE])
@pytest.mark.parametrize(
    "expression",
    [
        "12 * 67 / LEN",  # nothing limits the size of a short title
        "MAX(8, round(12 * 67 / LEN))",
        "round(12 * min(1, 67 / LEN))",
        "IF(LEN > 67, 12 * 67 / LEN, 12)",
        "12 * 67 / MAX(LEN, 50)",
    ],
)
def test_no_title_is_drawn_larger_than_the_catalogue_draws_its_own(catalogue_title: str, expression: str) -> None:
    def size(code: str) -> float:
        names: dict[str, float] = {}
        exec(code, names)
        return names["size"]

    statements = {"size": expression}
    form = normalised("python", program("python", catalogue_title, statements))
    drawn = size(program("python", catalogue_title, statements))

    for count in (0, 1, 12, len(catalogue_title)):
        assert size(form.replace('title = ""', f'title = "{"x" * count}"')) == drawn
    longer = "x" * (len(catalogue_title) + 40)
    assert (
        size(form.replace('title = ""', f'title = "{longer}"')) == size(program("python", longer, statements)) <= drawn
    )
