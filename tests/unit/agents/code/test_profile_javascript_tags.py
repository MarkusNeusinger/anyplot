"""Tests for the tag rules of agents/anyplot/code/profiles/javascript/validate.py: a word such as "Frame" is text until
something makes an element of it.

`MAKERS` holds every way the five libraries, React and the DOM turn a string into an element, with `TAG` where the
string stands; `FORMS` every way the string gets there. Each maker refuses the name of a frame in each form, and the same
code passes with the name of a harmless element, so no case is refused for something else it does.
"""

import re

import pytest

from agents.anyplot.code.profiles.javascript.normalise import normalise
from agents.anyplot.code.profiles.javascript.validate import DENIED_TAG_STRINGS, DENIED_TAGS, validate_security
from agents.anyplot.code.validate import Finding

from ..tracked import REPO_ROOT


SCRIPT_HEAD = (
    "//# anyplot-orientation: landscape\n"
    "const t = window.ANYPLOT_TOKENS;\n"
    'const el = document.getElementById("container");\n'
    "const key = () => el.title;\n"
)
MODULE_HEAD = (
    "//# anyplot-orientation: landscape\n"
    'import * as React from "react";\n'
    'import { createElement } from "react";\n'
    'import { jsx } from "react/jsx-runtime";\n'
    'import Box from "@mui/material/Box";\n'
    'import { styled } from "@mui/material/styles";\n'
    'import { BarChart } from "@mui/x-charts/BarChart";\n'
    "const t = window.ANYPLOT_TOKENS;\n"
)
SVG = "http://www.w3.org/2000/svg"

MAKERS: dict[str, list[str]] = {
    # the DOM, which every script reaches
    "chartjs": [
        "el.append(document.createElement(TAG));",
        f'el.append(document.createElementNS("{SVG}", TAG));',
        'document["createElement"](TAG);',
        "const page = el.getRootNode();\npage.createElement.call(page, TAG);",
        "const page = el.getRootNode();\npage.createElement.apply(page, [TAG]);",
        "const page = el.getRootNode();\nconst make = page.createElement.bind(page);\nmake(TAG);",
        "const make = (one) => el.getRootNode().createElement(one);\nmake(TAG);",
        'const call = "createElement";\nel.getRootNode()[call](TAG);',
        "el.getRootNode()[key()](TAG);",
        'el.innerHTML = "<" + TAG + " src=x>";',
        "el.innerHTML = `<p>a</p><${TAG} src=x>`;",
        "el.innerHTML = `\\x3c${TAG}>`;",
        'el.innerHTML = ["<", TAG, ">"].join("");',
        'el.innerHTML = "<".concat(TAG, ">");',
        'el.innerHTML = "<x>".replace("x", TAG);',
        'el.outerHTML = (el.title ? "<" : "") + TAG;',
        'el.insertAdjacentHTML("beforeend", "<" + TAG + ">");',
    ],
    "d3": [
        "d3.select(el).append(TAG);",
        'd3.select(el).insert(TAG, "g");',
        'd3.select(el).selectAll("g").data([1]).join(TAG);',
        'd3.select(el).selectAll("g").data([1]).join((enter) => enter.append(TAG));',
        "d3.create(TAG);",
        "d3.select(el).append(d3.creator(TAG));",
        'd3.select(el)["append"](TAG);',
        "d3.select(el)[key()](TAG);",
        "d3.select(el).append(...[TAG]);",
        "const svg = d3.select(el);\nsvg.append.call(svg, TAG);",
        "const svg = d3.select(el);\nconst add = svg.append.bind(svg);\nadd(TAG);",
        "const svg = d3.select(el);\nconst table = { add: (one) => svg.append(one) };\ntable[key()](TAG);",
        "const svg = d3.select(el);\nconst add = svg[key()];\nadd.call(svg, TAG);",
        'const svg = d3.select(el);\nconst add = svg["app" + "end"];\nadd.call(svg, TAG);',
        "const svg = d3.select(el);\nconst { append } = svg;\nappend.call(svg, TAG);",
        "const svg = d3.select(el);\nconst { [key()]: add } = svg;\nadd.call(svg, TAG);",
        "const make = d3[key()];\nmake(TAG);",
        "const { create: make } = d3;\nmake(TAG);",
        "const lib = { ...d3 };\nObject.values(lib).forEach((make) => make(TAG));",
        "for (const name in d3) d3[name](TAG);",
        "Object.values(d3)[7](TAG);",
        "Object.values(d3.selection.prototype).forEach((add) => add.call(d3.select(el), TAG));",
        "[TAG].map(d3.create);",
        "[TAG].forEach((one) => d3.select(el).append(one));",
        "for (const one of [TAG]) d3.select(el).append(one);",
        'd3.select(el).html("<" + TAG + ">");',
    ],
    "echarts": [
        "const o = { tooltip: { formatter: () => `<${TAG}>` } };",
        'const o = { tooltip: { formatter: (p) => p.name + "<br/><" + TAG + ">" } };',
        'const o = { toolbox: { feature: { dataView: { optionToContent: () => "<" + TAG + ">" } } } };',
        'const o = { tooltip: { formatter: "<{b} src=x>" }, xAxis: { data: [TAG] } };',
    ],
    "highcharts": [
        "Highcharts.createElement(TAG, {}, {}, el);",
        "const chart = Highcharts.chart(el, {});\nchart.renderer.createElement(TAG).add();",
        "const chart = Highcharts.chart(el, {});\nnew Highcharts.SVGElement(chart.renderer, TAG);",
        "const chart = Highcharts.chart(el, {});\nchart.renderer.g().init(chart.renderer, TAG);",
        'const o = { tooltip: { useHTML: true, pointFormat: "<{series.name}>" }, series: [{ name: TAG }] };',
        "const chart = Highcharts.chart(el, {});\nchart.renderer.definition({ tagName: TAG });",
        "new Highcharts.AST([{ tagName: TAG, attributes: {} }]).addToDOM(el);",
        "const o = { defs: { mark: { children: [{ tagName: TAG }] } } };",
        "const tagName = TAG;\nconst o = { defs: { mark: { tagName } } };",
        "const node = {};\nnode.tagName = TAG;",
        'const node = {};\nnode["tagName"] = TAG;',
        'const node = {};\nconst option = "tagName";\nnode[option] = TAG;',
        'const o = { ["tag" + "Name"]: TAG };',
        "Highcharts.AST.allowedTags.push(TAG);",
        'const o = { title: { useHTML: true, text: "<" + TAG + ">" } };',
        "const o = { xAxis: { labels: { useHTML: true, formatter() { return `<${TAG}>`; } } } };",
    ],
    "muix": [
        "const A = () => React.createElement(TAG);",
        'const A = () => React["createElement"](TAG);',
        "const A = () => createElement(TAG);",
        "const A = () => [TAG].map(createElement);",
        "const A = () => [TAG].map((one) => createElement(one));",
        'import { createElement as h } from "react";\nconst A = () => h(TAG);',
        "const { createElement: h } = React;\nconst A = () => h(TAG);",
        "const A = () => jsx(TAG, {});",
        "const A = () => React.createFactory(TAG)({});",
        "const Mark = React.memo(TAG);\nconst A = () => <Mark />;",
        "const A = () => Object.values(React).map((make) => make(TAG));",
        "const A = () => <>{{ ...(<Box />), type: TAG }}</>;",
        'const A = () => <>{{ $$typeof: Symbol.for("react.element"), type: TAG, props: {} }}</>;',
        "const Mark = TAG;\nconst A = () => <Mark />;",
        "const Parts = { Mark: TAG };\nconst A = () => <Parts.Mark />;",
        "const Any = ({ tag: Mark }) => <Mark />;\nconst A = () => <Any tag={TAG} />;",
        "const A = () => <Box component={TAG} />;",
        "const A = () => <Box as={TAG} />;",
        "const A = () => <Box LinkComponent={TAG} />;",
        "const A = () => <Box {...{ component: TAG }} />;",
        "const A = () => createElement(Box, { component: TAG });",
        "const props = {};\nprops.component = TAG;\nconst A = () => <Box {...props} />;",
        'const props = Object.fromEntries([["component", TAG]]);\nconst A = () => <Box {...props} />;',
        "const A = () => <Box variantMapping={{ h1: TAG }} />;",
        "const A = () => <BarChart series={[]} slots={{ tooltip: TAG }} />;",
        "const slots = { tooltip: TAG };\nconst A = () => <BarChart series={[]} slots={slots} />;",
        "const base = { tooltip: TAG };\nconst A = () => <BarChart series={[]} slots={{ ...base }} />;",
        "const A = () => <BarChart series={[]} slotProps={{ tooltip: { component: TAG } }} />;",
        "const Mark = styled(TAG)({});",
    ],
}
"""By library, every way a string becomes an element. The DOM's stand under Chart.js, whose own API makes none."""

LITERAL_ONLY = (
    "document.createElement(TAG)",
    "document.createElementNS(",
    'document["createElement"]',
    "d3.create(TAG)",
)
"""The makers that take a literal tag in every file, so a harmless tag that code decides is refused too."""

FORMS: dict[str, tuple[str, str]] = {
    "a literal": ("", '"WORD"'),
    "a name": ('const W = "WORD";', "W"),
    "a name of a name": ('const V = "WORD";\nconst W = V;', "W"),
    "a choice": ("", '(t ? "g" : "WORD")'),
    "a name that changes": ('let W = "g";\nW = "WORD";', "W"),
    "a name that grows": ('let W = "HEAD_";\nW += "TAIL";', "W"),
    "a fallback": ("", '(null ?? "WORD")'),
    "two literals": ("", '"HEAD_" + "TAIL"'),
    "two names": ('const A1 = "HEAD_";\nconst B1 = "TAIL";', "A1 + B1"),
    "a template": ('const B1 = "TAIL";', "`HEAD_${B1}`"),
    "a joined list": ("", '["HEAD_", "TAIL"].join("")'),
    "an object's value": ('const M = { a: "WORD" };', "M.a"),
    "an object's value by a key": ('const M = { a: "WORD" };\nconst k = "a";', "M[k]"),
    "an object's value in two literals": ('const M = { a: "HEAD_" + "TAIL" };', "M.a"),
    "an object's value in two names": ('const A1 = "HEAD_";\nconst B1 = "TAIL";\nconst M = { a: A1 + B1 };', "M.a"),
    "an object's key": ("", "Object.keys({ WORD: 1 })[0]"),
    "a list's item": ("", '["WORD"][0]'),
    "a list read as text": ("", '["WORD"]'),
    "a part of a pattern": ('const { W } = { W: "WORD" };', "W"),
    "a function's result": ('const pick = () => "WORD";', "pick()"),
    "a parameter": ("const pick = (W) => W;", 'pick("WORD")'),
    "a parameter's default": ('const pick = (W = "WORD") => W;', "pick()"),
    "a map's value": ('const M = new Map([["a", "WORD"]]);', 'M.get("a")'),
    "another case": ("", '"WORD".toUpperCase()'),
}
"""How the word gets to the maker: a prelude, and the expression that stands for `TAG`. `HEAD_` and `TAIL` are the word
in two pieces."""
WRITTEN = ("a literal", "a name", "a name of a name", "a choice")
"""The forms a maker of `LITERAL_ONLY` reads as a literal."""


def security(body: str, library: str) -> list[Finding]:
    head = MODULE_HEAD if library == "muix" else SCRIPT_HEAD
    return validate_security(head + body + "\n", library=library)


def written(maker: str, form: str, word: str) -> str:
    """The maker's code with `word` standing for its tag in one form."""
    prelude, value = FORMS[form]
    lines = maker.replace("TAG", value).splitlines()
    imports = [line for line in lines if line.startswith("import ")]
    code = "\n".join([*imports, *([prelude] if prelude else []), *(line for line in lines if line not in imports)])
    return code.replace("WORD", word).replace("HEAD_", word[:2]).replace("TAIL", word[2:])


CASES = [
    pytest.param(library, maker, id=f"{library}-{maker}") for library, makers in MAKERS.items() for maker in makers
]


@pytest.mark.parametrize(("library", "maker"), CASES)
def test_no_maker_takes_the_name_of_a_frame(library: str, maker: str) -> None:
    for form in FORMS:
        body = written(maker, form, "iframe")

        findings = security(body, library)

        assert {finding.rule for finding in findings} & {"banned-call", "markup-code"}, f"{form}:\n{body}"


@pytest.mark.parametrize(("library", "maker"), CASES)
def test_the_same_code_makes_a_harmless_element(library: str, maker: str) -> None:
    """The counterpart: what refuses the frame is the frame."""
    for form in FORMS:
        body = written(maker, form, "rect")

        messages = [finding.message for finding in security(body, library)]

        if any(start in maker for start in LITERAL_ONLY) and form not in WRITTEN:
            assert messages and all("takes the tag as a literal" in message for message in messages), f"{form}:\n{body}"
        else:
            assert messages == [], f"{form}:\n{body}"


@pytest.mark.parametrize("word", sorted(DENIED_TAG_STRINGS))
@pytest.mark.parametrize(
    ("library", "maker"),
    [
        ("chartjs", 'el.innerHTML = "<" + TAG + ">";'),
        ("d3", "d3.select(el).append(TAG);"),
        ("highcharts", "const o = { defs: { mark: { tagName: TAG } } };"),
        ("muix", "const A = () => <Box component={TAG} />;"),
    ],
)
def test_every_word_of_the_list_is_refused_by_its_makers(library: str, maker: str, word: str) -> None:
    for form in ("a literal", "a name", "two literals", "an object's value"):
        for spelled in (word, word.capitalize(), word.upper()):
            assert security(written(maker, form, spelled), library), (maker, form, spelled)


@pytest.mark.parametrize(
    ("library", "body"),
    [
        ("chartjs", 'document.createElement.call(document, "iframe");'),
        ("chartjs", 'const make = document.createElement.bind(document);\nmake("iframe");'),
        ("d3", 'd3.select(el).append("svg:script");'),
        ("d3", 'd3.select(el).selectAll("g").data([1]).join("object");'),
        ("d3", "const tail = key();\nd3.select(el).append(`if${tail}`);"),
        ("chartjs", 'el.innerHTML = "<if" + "rame src=x>";'),
        ("chartjs", "el.innerHTML = `<p>${el.title}</p><scr${'ipt'}>`;"),
        ("chartjs", 'el.innerHTML = "<applet>";'),
        ("d3", r'd3.select(el).append("\151frame");'),
        ("muix", 'const A = () => <Box component="iframe" />;'),
        ("muix", 'const A = () => <Box component="ifr&#97;me" />;'),
        ("muix", "const A = () => <svg:script />;"),
        ("muix", 'const k = "component";\nconst props = {};\nprops[k] = "iframe";'),
        ("muix", 'const props = (k) => ({ [k]: "iframe" });'),
        ("muix", 'const A = () => <Box component={Box} slots={{ tooltip: Box, legend: "object" }} />;'),
    ],
)
def test_other_ways_to_a_denied_tag(library: str, body: str) -> None:
    assert security(body, library), body


WORDS = sorted({word.capitalize() for word in DENIED_TAGS} | DENIED_TAG_STRINGS)
LABELS = {
    "a column": 'const COLUMN = "WORD";\nconst values = [{ [COLUMN]: 1 }].map((d) => d[COLUMN]);',
    "a column read in place": 'const values = [{ "WORD": 1 }].map((d) => d["WORD"]);',
    "a title": 'const o = { title: { text: "WORD" }, xAxis: { title: { text: "x" } } };',
    "a label with its value": 'const COLUMN = "WORD";\nconst label = (d) => `${COLUMN}: ${d[COLUMN]}`;',
    "a label in markup": 'const COLUMN = "WORD";\nconst label = (d) => `<b>${COLUMN}</b><br/>${d[COLUMN]}`;',
    "a list of columns": 'const columns = ["WORD", "Value"];\nconst title = columns.join(" and ");',
    "a category": 'const colors = { "WORD": "#009E73", Other: "#C475FD" };\nconst color = (d) => colors[d.kind];',
}


@pytest.mark.parametrize("use", LABELS)
@pytest.mark.parametrize("library", list(MAKERS))
def test_the_word_is_text_everywhere_else(library: str, use: str) -> None:
    """A column or a category of that name, beside the elements the file makes."""
    made = {
        "chartjs": 'el.append(document.createElement("canvas"));',
        "d3": 'd3.select(el).append("svg").selectAll("g").data([1]).join("g").append(el ? "circle" : "rect");',
        "echarts": "const chart = echarts.init(el);",
        "highcharts": 'const chart = Highcharts.chart(el, {});\nchart.renderer.createElement("rect").add();',
        "muix": "const Mark = styled(Box)({});\nconst A = () => <Box component='span'><Mark /><BarChart series={[]} /></Box>;",
    }[library]

    for word in WORDS:
        assert security(LABELS[use].replace("WORD", word) + "\n" + made, library) == [], word


@pytest.mark.parametrize("word", ["Frame", "Script", "Embed", "Portal"])
@pytest.mark.parametrize("library", list(MAKERS))
def test_a_catalogue_plot_takes_a_column_of_that_name(library: str, word: str) -> None:
    """A real file of each library with its x column renamed, as the adapter does it."""
    suffix = "tsx" if library == "muix" else "js"
    path = REPO_ROOT / f"plots/scatter-basic/implementations/javascript/{library}.{suffix}"
    code = normalise(path.read_text(encoding="utf-8"), library=library)
    renamed, count = re.subn(
        r'^(const \w+ = )"[^"\n]+"(;\s*// role: x\b)', rf'\g<1>"{word}"\g<2>', code, count=1, flags=re.MULTILINE
    )

    assert count == 1
    assert validate_security(code, library=library) == []
    assert validate_security(renamed, library=library) == []


def test_the_message_says_where_and_what_to_do() -> None:
    body = 'const COLUMN = "Frame";\nconst draw = (tag) => d3.select(el).append(tag);'

    findings = security(body, "d3")

    assert [(finding.rule, finding.line) for finding in findings] == [("banned-call", SCRIPT_HEAD.count("\n") + 2)]
    assert findings[0].message.endswith("write the tag here as a literal")
    assert "Frame" not in findings[0].message
    assert security(body.replace("append(tag)", 'append("g")'), "d3") == []
    assert security(body.replace('"Frame"', '"Value"'), "d3") == []


def test_a_question_about_a_value_ends() -> None:
    """Names that lead to names twice over would double the work at each step."""
    doubled = "".join(f"const a{i} = a{i + 1} + a{i + 1};\n" for i in range(40)) + 'const a40 = "x";\n'

    assert security(doubled + "d3.select(el).append(a0);", "d3") == []
    assert security("const a0 = a1;\nconst a1 = a0;\nd3.select(el).append(a0);", "d3") == []
