"""Tests for the rule "A word that is also a tag" of agents/anyplot/code/profiles/javascript/validate.py.

A word such as "Frame" is text, and a file that holds one shows the tag of every element it makes. `MAKERS` has the ways
to an element that the rule knows, with `TAG` where the tag stands, and `FORMS` the ways a whole word gets there; `OPEN`
has places that show no tag, `SHOWN` places that do.
"""

import re

import pytest

from agents.anyplot.code.profiles.javascript import validate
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
COLUMN = 'const COLUMN = "Frame";\n'
"""What makes the rule apply: a column's name, which has nothing to do with the elements."""

MAKERS: dict[str, list[str]] = {
    # the DOM, which every script reaches
    "chartjs": [
        "el.append(document.createElement(TAG));",
        f'el.append(document.createElementNS("{SVG}", TAG));',
        'document["createElement"](TAG);',
        "const page = key();\npage.createElement.call(page, TAG);",
        "const page = key();\npage.createElement.apply(page, [TAG]);",
        "const page = key();\nconst make = page.createElement.bind(page);\nmake(TAG);",
        "const make = (one) => key().createElement(one);\nmake(TAG);",
        'const call = "createElement";\nkey()[call](TAG);',
        "key()[key()](TAG);",
        'el.innerHTML = "<" + TAG + " src=x>";',
        "el.innerHTML = `<p>a</p><${TAG} src=x>`;",
        "el.innerHTML = `\\x3c${TAG}>`;",
        'el.innerHTML = ["<", TAG, ">"].join("");',
        'el.innerHTML = "<".concat(TAG, ">");',
        'el.outerHTML = (el.title ? "<" : "") + TAG;',
        'el.insertAdjacentHTML("beforeend", "<" + TAG + ">");',
        'const page = key();\nconst make = page["create" + "Element"];\nmake.call(page, TAG);',
        # markup that a call changes, or whose bracket one makes
        'el.innerHTML = "<p></p>".replaceAll("p", TAG);',
        'const html = "<p></p>".replaceAll("p", TAG);\nel.innerHTML = `<b>a</b>${html}`;',
        'el["innerHTML"] += "<p></p>".split("p").join(TAG);',
        'el.outerHTML = String.fromCharCode(60) + TAG + ">";',
        'el.insertAdjacentHTML("beforeend", "<p></p>".replaceAll("p", TAG));',
        'const range = key();\nrange.createContextualFragment("<p></p>".replaceAll("p", TAG));',
        "const range = key();\nrange.createContextualFragment(String.fromCharCode(60) + TAG);",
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
        'd3.select(el).html("<p></p>".replaceAll("p", TAG));',
        'd3.select(el).html(() => "<p></p>".replaceAll("p", TAG));',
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
        "const chart = Highcharts.chart(el, {});\nnew chart.renderer.Element(chart.renderer, TAG);",
        "const chart = Highcharts.chart(el, {});\nchart.renderer.g().init(chart.renderer, TAG);",
        'const o = { tooltip: { useHTML: true, pointFormat: "<{series.name}>" }, series: [{ name: TAG }] };',
        "const chart = Highcharts.chart(el, {});\nchart.renderer.definition({ tagName: TAG });",
        "new Highcharts.AST([{ tagName: TAG, attributes: {} }]).addToDOM(el);",
        "const o = { defs: { mark: { children: [{ tagName: TAG }] } } };",
        "const tagName = TAG;\nconst o = { defs: { mark: { tagName } } };",
        "const node = {};\nnode.tagName = TAG;",
        'const node = {};\nnode["tagName"] = TAG;',
        'const node = {};\nconst option = "tagName";\nnode[option] = TAG;',
        'const o = { defs: { mark: { "tagName": TAG } } };',
        'const o = { defs: { mark: { ["tag" + "Name"]: TAG } } };',
        'Highcharts.createElement("p", { innerHTML: "<p></p>".replaceAll("p", TAG) }, {}, el);',
        "Highcharts.AST.allowedTags.push(TAG);",
        'const o = { title: { useHTML: true, text: "<" + TAG + ">" } };',
        "const o = { xAxis: { labels: { useHTML: true, formatter() { return `<${TAG}>`; } } } };",
    ],
    "muix": [
        "const A = () => React.createElement(TAG);",
        'const A = () => React["createElement"](TAG);',
        "const A = () => createElement(TAG);",
        "const A = () => [TAG].map(createElement);",
        "const A = () => Object.values({ createElement }).map((make) => make(TAG));",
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
        'const A = () => <Box {...{ "component": TAG }} />;',
        # a key that code computes, and one it computes for a write
        'const A = () => <Box {...{ ["com" + "ponent"]: TAG }} />;',
        'const key = "com" + "ponent";\nconst A = () => <Box {...{ [key]: TAG }} />;',
        "const A = ({ rest }) => <Box {...{ [`com${rest}`]: TAG }} />;",
        'const A = ({ rest }) => <Box {...{ [rest ? "id" : "com" + "ponent"]: TAG }} />;',
        'const A = () => <Box {...{ [["com", "ponent"].join("")]: TAG }} />;',
        'const A = ({ rest }) => <Box {...{ [["com", rest].join("")]: TAG }} />;',
        'const A = () => <Box {...{ ["Link" + "Component"]: TAG }} />;',
        'const props = {};\nprops["com" + "ponent"] = TAG;\nconst A = () => <Box {...props} />;',
        "const A = ({ rest }) => <Box {...{ [`Link${rest}`]: TAG }} />;",
        'const props = Object.fromEntries([["com" + "ponent", TAG]]);\nconst A = () => <Box {...props} />;',
        'const props = Object.fromEntries([[["com", "ponent"].join(""), TAG]]);\nconst A = () => <Box {...props} />;',
        'const key = "com" + "ponent";\nconst props = Object.fromEntries([[key, TAG]]);\nconst A = () => <Box {...props} />;',
        'const props = { ["slo" + "ts"]: { tooltip: TAG } };\nconst A = () => <BarChart series={[]} {...props} />;',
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
"""The DOM's stand under Chart.js, whose own API makes no element. `key()` is any value that only the run knows, here a
document or a range: the rule goes by the member's name."""

LITERAL_ONLY = (
    "document.createElement(TAG)",
    "document.createElementNS(",
    'document["createElement"]',
    "d3.create(TAG)",
)
"""The makers that take a literal tag in every file, so a harmless tag that code decides is refused too."""
RULED = (
    "key()[key()](TAG)",
    "page.createElement.call(",
    "page.createElement.apply(",
    "page.createElement.bind(",
    "d3.select(el)[key()](TAG)",
    "d3.select(el).append(...",
    "append.call(svg",
    "append.bind(svg",
    "d3[key()]",
    "{ ...d3 }",
    "in d3)",
    "Object.values(d3)[7]",
    "[`com${rest}`]",
    '[["com", rest].join("")]',
)
"""The makers that another rule refuses in every file, whatever the tag: a function with a rule is called by its name in
place, a library is no value and takes no key that code computes, and a key built from strings names no such member."""
WORD_RULE = "the code holds a word that is also a script's or a frame's tag"
"""How each message of this rule starts."""

FORMS: dict[str, tuple[str, str]] = {
    "a literal": ("", '"WORD"'),
    "a name": ('const W = "WORD";', "W"),
    "a name of a name": ('const V = "WORD";\nconst W = V;', "W"),
    "a choice": ("", '(t ? "g" : "WORD")'),
    "a name that changes": ('let W = "g";\nW = "WORD";', "W"),
    "a fallback": ("", '(null ?? "WORD")'),
    "an object's value": ('const M = { a: "WORD" };', "M.a"),
    "an object's value by a key": ('const M = { a: "WORD" };\nconst k = "a";', "M[k]"),
    "a list's item": ("", '["WORD"][0]'),
    "a list read as text": ("", '["WORD"]'),
    "a part of a pattern": ('const { W } = { W: "WORD" };', "W"),
    "a function's result": ('const pick = () => "WORD";', "pick()"),
    "a parameter": ("const pick = (W) => W;", 'pick("WORD")'),
    "a parameter's default": ('const pick = (W = "WORD") => W;', "pick()"),
    "a map's value": ('const M = new Map([["a", "WORD"]]);', 'M.get("a")'),
    "another case": ("", '"WORD".toUpperCase()'),
}
"""How the word gets to the maker: a prelude, and the expression that stands for `TAG`."""
WRITTEN = ("a literal", "a name", "a name of a name", "a choice")
"""The forms that show the tag, which a maker of `LITERAL_ONLY` takes."""
UNREAD = ("a list read as text", "another case")
"""The forms that no rule can read, which a maker that the tag rule of every file knows refuses there too."""

OPEN: dict[str, list[str]] = {
    "chartjs": [
        'const f = () => 0;\nf.toString = () => "p";\nkey().createElement(f);',
        "const wrap = (tag, text) => `<${tag}>${text}`;",
        'el.innerHTML = "<p" + el.title;',
        r'const text = "\74";',
        "el.innerHTML = `<b>${el.title}</b>`;",
        "const add = el.insertAdjacentHTML;",
        'el.insertAdjacentHTML(...["beforeend", "<b>a</b>"]);',
        'let html = "<b>a</b>";\nhtml = key();\nel.innerHTML = html;',
        'for (el.innerHTML of ["<b>a</b>"]) el.title = "";',
    ],
    "d3": [
        "d3.select(el).append`rect`;",
        "d3.select(el).insert`rect`;",
        'd3.select(el).selectAll("g").data([1]).join`rect`;',
        'document.body.title = "rect";\nd3.select(el).append(document.body.title);',
        'd3.select(el).append(t ? "g" : key());',
        'd3.select(el).append(d3.creator("rect"));',
        "const made = d3.selection.prototype;",
        "class Mine extends d3.selection {\n  add = super.append;\n}",
        'const pick = "append";',
        "const draw = () => { let add = () => null; add = key(); d3.select(el).append(add); };",
        "function add() {}\nadd = key();\nd3.select(el).append(add);",
        "function add() {}\n[add] = [key()];\nd3.select(el).append(add);",
        "function add() {}\nfor (add of [key()]) d3.select(el).append(add);",
        "function draw() { function add() {} var add = key(); d3.select(el).append(add); }",
    ],
    "echarts": ['const o = { tooltip: { formatter: "<" + "{b} src=x>" }, xAxis: { data: ["a"] } };'],
    "highcharts": [
        "Highcharts.AST.bypassHTMLFiltering = true;",
        'const f = () => 0;\nf.toString = () => "p";\nHighcharts.createElement(f);',
        'const f = () => 0;\nf.toString = () => "p";\nconst o = { defs: { mark: { tagName: f } } };',
        "class Part { tagName = key(); }\nconst o = { defs: { mark: new Part() } };",
        'const o = { defs: { mark: { get tagName() { return "p"; } } } };',
        'const node = {};\n[node.tagName] = ["p"];',
        'const node = {};\nfor (node.tagName of ["p"]) el.title = "";',
        'const node = { tagName: "p" };\nnode.tagName += key();',
    ],
    "muix": [
        "class P { component = t.ink; }\nconst A = () => <Box {...new P()} />;",
        "class P { get component() { return t.ink; } }\nconst A = () => <Box {...new P()} />;",
        "const type = t.ink;\nconst A = () => <>{{ ...(<Box />), type }}</>;",
        "const A = () => <>{Object.assign({}, <Box />, { type: t.ink })}</>;",
        "enum P { component = 'p' }\nconst A = () => <Box {...P} />;",
        "const lib = React;",
        "Box.Mark = t.ink;\nconst A = () => <Box.Mark />;",
        'React.Fragment = "p";\nconst A = () => <React.Fragment />;',
        'const Mark = React.lazy(() => Promise.resolve({ default: "p" }));',
        'const p = { slots: { legend: Box } };\np.slots.legend = "p";\nconst A = () => <BarChart series={[]} {...p} />;',
        "const A = () => <svg:rect />;",
        "function Mark() { return null; }\nMark = t.ink;\nconst A = () => <Mark />;",
        'import R, { memo as keep } from "react";\nconst A = keep(Box);',
    ],
}
"""Places that show no tag. Without a word that is also a tag they pass, as they always did."""

SHOWN: dict[str, list[str]] = {
    "chartjs": [
        'const canvas = document.createElement("canvas");\nel.append(canvas, COLUMN);',
        "el.innerHTML = `<b>${COLUMN}</b><br/>a < b, ${1} <5`;",
        'const html = "<p>a</p>" + (el.title ? "<b>b</b>" : "");\nel.innerHTML = html;\nel["innerHTML"] += `<i>${-2}</i>`;',
        'el.insertAdjacentHTML("beforeend", "<b>a</b>");',
        'const d = { [COLUMN]: 1 };\nconst o = { label: [COLUMN, "Value"].join(key()), value: d[COLUMN] };',
    ],
    "d3": [
        'd3.select(el).append("svg").selectAll("g").data([1]).join("g").append(el ? "circle" : "rect");',
        'const svg = d3.select(el).append("svg");\nsvg.append(() => document.createElement("canvas"));',
        'd3.select(el).selectAll("g").data([1]).join((enter) => enter.append("g"), (update) => update);',
        'const axis = [COLUMN, "b"].join();\nconst line = ["a", "b"].join(", ");',
        "function add() { return el; }\nd3.select(el).append(add);",
        'd3.select(el)["append"]("g");',
        'd3.select(el).html("").append("div").html(`<b>${COLUMN}</b>`);',
    ],
    "echarts": ['const chart = echarts.init(el);\nconst o = { tooltip: { formatter: "{b}<br/><b>{c}</b>" } };'],
    "highcharts": [
        'const chart = Highcharts.chart(el, {});\nchart.renderer.createElement("rect").add();',
        'Highcharts.SVGRenderer.prototype.symbols.cross = (x, y, w, h) => [["M", x, y], ["L", x + w, y + h]];',
        'const o = { defs: { mark: { tagName: "marker", children: [{ tagName: t ? "path" : "line" }] } } };',
        'const o = { defs: { mark: { "tagName": "marker", children: [{ ["tagName"]: "path" }] } } };',
        'const node = {};\nnode["tagName"] = "g";\nnode["tag" + "Name"] = "path";',
        "const sums = {};\nconst draw = (rows) => rows.forEach((row, i) => { sums[row[COLUMN]] = row.n; sums[i] = row; });",
        'const sums = {};\nconst add = (row) => { sums[row.kind] += row.n; sums["n" + row.kind] = COLUMN; };',
        'const sums = { [["a", "b"].join("")]: COLUMN };\nconst cut = (words) => [words.join(" "), words.at(-1)];',
        # pairs that are data: a point, a label at its place, a series by its key, two columns
        "const points = (rows) => rows.map((row) => [row[COLUMN], row.n]);\nconst labels = [[3, COLUMN]];",
        'const Y = "Value";\nconst series = (row) => [[row.id, { name: COLUMN }], [Y, COLUMN], [[row.n], COLUMN]];',
    ],
    "muix": [
        "const A = () => <><Box component='span' /><React.Fragment key='a'><BarChart series={[]} /></React.Fragment></>;",
        "const Mark = () => null;\nconst A = () => <BarChart series={[]} slots={{ tooltip: Mark, legend: () => <g />, bar: Box }} />;",
        "function Mark() { return null; }\nclass Other extends React.Component {}\nconst A = () => <><Mark /><Other /></>;",
        'const A = () => <><input type={t.ink} /><BarChart series={[{ type: "bar", data: [1] }]} /></>;',
        'const Mark = styled(Box)({});\nconst A = () => createElement(Box, { component: t ? "p" : "b" });',
        'const A = () => <Box {...{ "component": "span" }} {...{ ["component"]: "p" }} />;',
        'const props = {};\nprops["component"] = "span";\nconst A = () => <Box {...props} />;',
        "const A = ({ id, color }) => <Box sx={{ [`& .mark-${id}`]: { fill: color }, [id]: { fill: color } }} />;",
        "const pivot = (rows) => rows.map((row) => ({ [row.kind]: row.n, [COLUMN]: row[COLUMN] }));",
    ],
}


def security(body: str, library: str) -> list[Finding]:
    head = MODULE_HEAD if library == "muix" else SCRIPT_HEAD
    return validate_security(head + body + "\n", library=library)


def before(body: str, *lines: str) -> str:
    """`body` with lines of code put before it, after its own imports."""
    own = body.splitlines()
    imports = [line for line in own if line.startswith("import ")]
    return "\n".join([*imports, *(line for line in lines if line), *(line for line in own if line not in imports)])


def written(maker: str, form: str, word: str) -> str:
    """The maker's code with `word` standing for its tag in one form."""
    prelude, value = FORMS[form]
    return before(maker.replace("TAG", value), prelude).replace("WORD", word)


def cases(table: dict[str, list[str]]) -> list[object]:
    return [pytest.param(library, body, id=f"{library}-{body}") for library, bodies in table.items() for body in bodies]


@pytest.mark.parametrize(("library", "maker"), cases(MAKERS))
def test_no_maker_takes_the_name_of_a_frame(library: str, maker: str) -> None:
    others = {"banned-name"} if any(piece in maker for piece in RULED) else set()
    for form in FORMS:
        body = written(maker, form, "iframe")

        rules = {finding.rule for finding in security(body, library)}

        assert rules - others == {"banned-call"}, f"{form}:\n{body}"


@pytest.mark.parametrize(("library", "maker"), cases(MAKERS))
def test_this_rule_adds_nothing_in_a_file_without_such_a_word(library: str, maker: str) -> None:
    for form in FORMS:
        body = written(maker, form, "rect")

        messages = [finding.message for finding in security(body, library)]

        if any(piece in maker for piece in RULED):
            assert messages and not any(WORD_RULE in message for message in messages), f"{form}:\n{body}"
        elif any(start in maker for start in LITERAL_ONLY) and form not in WRITTEN:
            assert messages and all("takes the tag as a literal" in message for message in messages), f"{form}:\n{body}"
        elif form in UNREAD:
            assert set(messages) <= {validate.UNREAD_TAG}, f"{form}:\n{body}"
        else:
            assert messages == [], f"{form}:\n{body}"


@pytest.mark.parametrize(("library", "body"), cases(OPEN))
def test_a_place_that_shows_no_tag_is_refused_beside_such_a_word(library: str, body: str) -> None:
    assert security(body, library) == []

    assert {finding.rule for finding in security(before(body, COLUMN), library)} == {"banned-call"}


@pytest.mark.parametrize(("library", "body"), cases(SHOWN))
def test_a_place_that_shows_its_tag_passes_beside_such_a_word(library: str, body: str) -> None:
    assert security(before(body, COLUMN), library) == []


@pytest.mark.parametrize(
    ("library", "body"),
    [
        ("highcharts", "const node = {};\nnode[key()] = TAG;"),
        ("highcharts", "const node = {};\nnode[key()] ??= TAG;"),
        ("highcharts", "const o = { defs: { mark: { [key()]: TAG } } };"),
        ("highcharts", "const node = Object.fromEntries([[key(), TAG]]);"),
        ("muix", "const A = ({ name }) => <Box {...Object.fromEntries(new Map([[name, TAG]]))} />;"),
        ("muix", "const A = ({ name }) => <Box {...{ [name]: TAG }} />;"),
        ("muix", "const A = ({ name }) => <BarChart series={[]} {...{ [name]: { tooltip: TAG } }} />;"),
        ("muix", 'let name = "com";\nname += "ponent";\nconst A = () => <Box {...{ [name]: TAG }} />;'),
    ],
)
def test_a_key_that_only_the_run_knows_takes_no_denied_tag_in_writing(library: str, body: str) -> None:
    for form in WRITTEN:
        assert {finding.rule for finding in security(written(body, form, "iframe"), library)} == {"banned-call"}, form
        assert security(COLUMN + written(body, form, "rect"), library) == [], form


@pytest.mark.parametrize("head", ["", COLUMN])
def test_a_property_that_d3_sets_by_its_name_is_a_write(head: str) -> None:
    for call in ('property("innerHTML", key())', 'property("innerHTML", () => key())', 'property("src", key())'):
        assert {finding.rule for finding in security(f"{head}d3.select(el).{call};", "d3")} == {"banned-call"}, call
    for call in ('property("value", 3)', 'property("checked", true)', 'property("offsetWidth")'):
        assert security(f"{head}d3.select(el).{call};", "d3") == [], call


@pytest.mark.parametrize("word", sorted(DENIED_TAG_STRINGS))
def test_every_word_counts_in_any_case_and_with_a_namespace(word: str) -> None:
    for spelled in (word, word.capitalize(), word.upper(), f"svg:{word}", f" {word} "):
        for maker in ("d3.select(el).append(key());", f'd3.select(el).selectAll("g").data([1]).join("{spelled}");'):
            assert security(f'const s = "{spelled}";\n{maker}', "d3"), (spelled, maker)


@pytest.mark.parametrize(
    ("library", "body"),
    [
        ("d3", 'd3.select(el).selectAll("g").data([1]).join("object");'),
        ("muix", 'const A = () => <Box component={Box} slots={{ tooltip: Box, legend: "object" }} />;'),
    ],
)
def test_beside_such_a_word_every_maker_refuses_every_denied_tag(library: str, body: str) -> None:
    """`object` and its like are words of their own in many plots, so they don't make the rule apply."""
    assert security(body, library) == []
    assert security(COLUMN + body, library)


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
def test_the_word_itself_is_text(library: str, use: str) -> None:
    for word in WORDS:
        assert security(LABELS[use].replace("WORD", word), library) == [], word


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
    body = COLUMN + "const draw = (tag) => d3.select(el)\n  .append(tag);"

    findings = security(body, "d3")

    assert [(finding.rule, finding.line) for finding in findings] == [("banned-call", SCRIPT_HEAD.count("\n") + 3)]
    assert "write a tag as a literal" in findings[0].message
    assert "Frame" not in findings[0].message
    assert security(body.replace("append(tag)", 'append("g")'), "d3") == []


@pytest.mark.parametrize(
    ("library", "line", "advice", "instead"),
    [
        pytest.param(
            "d3",
            "const curves = { a: d3.curveLinear }; const draw = (m, p) => curves[m](p);",
            "name a function of your own table (`const f = fs[key]`)",
            "const curves = { a: d3.curveLinear };\nconst draw = (m, p) => { const curve = curves[m]; return curve(p); };",
            id="a function from a table",
        ),
        pytest.param(
            "highcharts",
            "const first = (row) => { const { [COLUMN]: value } = row; return value; };",
            "read a column with `row[COLUMN]`",
            "const first = (row) => { const value = row[COLUMN]; return value; };",
            id="a row taken apart by its column",
        ),
        pytest.param(
            "muix",
            "const kinds = (steps) => steps.map((step) => step.type);",
            "rename a data key that can name a tag",
            "const kinds = (steps) => steps.map((step) => step.kind);",
            id="a data key read",
        ),
        pytest.param(
            "d3",
            "const tip = (row) => d3.select(el).html(`<b>${row[COLUMN]}</b>`);",
            "append the elements and set such a value as their text",
            'const tip = (row) => d3.select(el).append("b").text(row[COLUMN]);',
            id="markup with a value of the table",
        ),
        pytest.param(
            "muix",
            "const park = (row) => ({ slots: row[COLUMN] });",
            "rename a data key that can name a tag",
            "const park = (row) => ({ places: row[COLUMN] });",
            id="a data key written",
        ),
    ],
)
def test_the_message_fits_a_line_that_makes_no_element(library: str, line: str, advice: str, instead: str) -> None:
    """Such a line is refused because it could make one, so the message names what to write, and that passes."""
    head = MODULE_HEAD if library == "muix" else SCRIPT_HEAD

    findings = security(COLUMN + line, library)

    assert [(finding.rule, finding.line) for finding in findings] == [("banned-call", head.count("\n") + 2)]
    assert advice in findings[0].message
    assert security(COLUMN + instead, library) == []


@pytest.mark.parametrize("use", ["o[long] = 1;", "el.innerHTML = long;", "el.append([long, 1]);"])
def test_a_long_text_that_many_places_share_is_followed_once(use: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each place would otherwise read the whole text again, and one file could keep the check busy for a long time."""
    followed: list[int] = []
    read, follow = validate._Scan.value_spellings, validate._Scan.follow
    monkeypatch.setattr(validate._Scan, "value_spellings", lambda *args: followed.append(args[1].id) or read(*args))
    monkeypatch.setattr(validate._Scan, "follow", lambda *args: followed.append(args[1].id) or follow(*args))
    text = "+".join(['"a"'] * 100)

    def reads(places: int) -> int:
        followed.clear()
        security(f"const long = {text};\nconst o = {{}};\n{COLUMN}{use * places}", "highcharts")
        return max(followed.count(one) for one in followed)

    assert reads(50) == reads(2)


def test_names_that_lead_to_each_other_count_as_open() -> None:
    circle = "const a0 = a1;\nconst a1 = a0;\nd3.select(el).append(a0);"

    assert security(circle, "d3") == []
    assert len(security(COLUMN + circle, "d3")) == 1
