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
        'document.body.title = "rect";\nd3.select(el).append(document.body.title.trim());',
        'd3.select(el).append(t ? "g" : key());',
        'd3.select(el).append(d3.creator("rect"));',
        "const makers = { make: d3[key()] };",
        "const lib = d3;",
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


HOLDERS: dict[str, str] = {
    "chartjs": "const page = el.firstChild;",
    "d3": "const page = d3.select(el);",
    "echarts": "const page = echarts.init(el);",
    "highcharts": "const page = Highcharts.chart(el, {}).renderer;",
    "muix": 'const page = styled("span")({});\nconst key = () => t.ink;',
}
"""An object with makers, or with members that lead to one, in every library."""

TAKEN: dict[str, str] = {
    "call": "const make = page[key()];\nmake.call(page, TAG);",
    "apply": "const make = page[key()];\nmake.apply(page, [TAG]);",
    "bind": "const make = page[key()];\nconst go = make.bind(page);\ngo(TAG);",
    "bind in one go": "page[key()].bind(page)(TAG);",
    "call where it is read": "page[key()].call(page, TAG);",
    "call with a list": "page[key()].call(...[page, TAG]);",
    "call of a call": "const go = () => null;\ngo.call.call(page[key()], page, TAG);",
    "its name alone": "const make = page[key()];\nmake(TAG);",
    "a tagged template": "const make = page[key()];\nmake`${TAG}`;",
    "a name of a name": "const make = page[key()];\nconst go = make;\ngo(TAG);",
    "a name filled later": "let make;\nmake = page[key()];\nmake.call(page, TAG);",
    "a name filled if empty": "let make = null;\nmake ??= page[key()];\nmake.call(page, TAG);",
    "a choice": "const make = t ? page[key()] : null;\nmake.call(page, TAG);",
    "a fallback": "const make = page[key()] || null;\n(make ?? null).call(page, TAG);",
    "a helper that calls it": "const run = (make) => make.call(page, TAG);\nrun(page[key()]);",
    "a helper that gets the tag too": "function run(tag, make) { make.call(page, tag); }\nrun(TAG, page[key()]);",
    "a helper with a list": "const run = (...all) => all.at(0).call(page, TAG);\nrun(page[key()]);",
    "a helper called with a list": "const run = (make) => make.call(page, TAG);\nrun(...[page[key()]]);",
    "a helper that is a method": "const o = { run(make) { make.call(page, TAG); } };\no.run(page[key()]);",
    "a helper where it stands": "((make) => make.call(page, TAG))(page[key()]);",
    "a helper that returns it": "const pick = (o) => o[key()];\npick(page).call(page, TAG);",
    "a helper that returns it late": "function pick(o) { if (o) { return o[key()]; } return null; }\npick(page)(TAG);",
    "a default": "const run = (make = page[key()]) => make.call(page, TAG);\nrun();",
    "a member": "page.go = page[key()];\npage.go(TAG);",
    "a member of a member": "const o = { a: {} };\no.a.go = page[key()];\no.a.go.call(page, TAG);",
    "a member written in brackets": 'const o = {};\no["go"] = page[key()];\no.go.call(page, TAG);',
    "an object": "const o = { go: page[key()] };\no.go.call(page, TAG);",
    "an object taken apart": "const { go: make } = { go: page[key()] };\nmake.call(page, TAG);",
    "an object of its name": "const make = page[key()];\nconst o = { make };\no.make.call(page, TAG);",
    "a getter": "const o = { get go() { return page[key()]; } };\no.go.call(page, TAG);",
    "a table read by a key": "const o = { go: page[key()] };\no[key()].call(page, TAG);",
    "an object under another name": "const o = {};\nconst p = o;\np.go = page[key()];\no.go.call(page, TAG);",
    "an object that a helper fills": "const fill = (p) => { p.go = page[key()]; };\nconst o = {};\nfill(o);\no.go.call(page, TAG);",
    "a list in an object": "const o = { all: [] };\nconst list = o.all;\nlist.push(page[key()]);\no.all[0].call(page, TAG);",
    "a list of an object": "const o = { all: [] };\nconst list = o.all;\nlist.push(page[key()]);\no.all.at(0).call(page, TAG);",
    "a field": "class Part { go = page[key()]; }\nconst part = new Part();\npart.go.call(page, TAG);",
    "a field written later": "class Part { constructor() { this.go = page[key()]; } }\nnew Part().go.call(page, TAG);",
    "a list": "const list = [page[key()]];\nlist[0].call(page, TAG);",
    "a list taken apart": "const [make] = [page[key()]];\nmake.call(page, TAG);",
    "a list filled later": "const list = [];\nlist.push(page[key()]);\nlist.at(0).call(page, TAG);",
    "a list taken apart later": "let make;\n[, make = null] = [1, page[key()]];\nmake.call(page, TAG);",
    "a list of the rest": "const [, ...rest] = [1, page[key()]];\nrest[0].call(page, TAG);",
    "a list of a list": "const list = [[page[key()]]];\nconst row = list[0];\nrow[0].call(page, TAG);",
    "a list of both": "const list = [...[page[key()]], null];\nlist.slice(0, 1).pop().call(page, TAG);",
    "a list in a loop": "for (const make of [page[key()]]) make.call(page, TAG);",
    "a list of objects in a loop": "for (const { go } of [{ go: page[key()] }]) go.call(page, TAG);",
    "a list that a function walks": "[page[key()]].forEach((make) => make.call(page, TAG));",
    "a list that a function makes": "const list = [1].map(() => page[key()]);\nlist[0].call(page, TAG);",
    "a map": 'const store = new Map([["a", page[key()]]]);\nstore.get("a").call(page, TAG);',
    "an object's values": "Object.values({ go: page[key()] }).find((one) => one).call(page, TAG);",
    "an object filled from another": "const o = {};\nObject.assign(o, { go: page[key()] });\no.go.call(page, TAG);",
    "a promise": "Promise.resolve(page[key()]).then((make) => make.call(page, TAG));",
    "a promise waited for": "const run = async () => { (await Promise.resolve(page[key()])).call(page, TAG); };\nrun();",
    "a value folded out of a list": "const make = [1].reduce(() => page[key()], null);\nmake.call(page, TAG);",
    "a function for each value": "[TAG].map(page[key()], page);",
    "a function for each value by its name": "const make = page[key()];\n[TAG].forEach(make, page);",
    "a function for a new list": "Array.from([TAG], page[key()], page);",
}
"""A function that a key only the run knows takes off `page`, and how it can still be called with a tag."""

OWN: dict[str, list[str]] = {
    "chartjs": [
        'const of = (row, headers) => [row["Frame"], row[headers.indexOf("Frame")]];\nof([1], ["Frame"]);',
        'const one = (series) => series.find((s) => s.name === "Frame") ?? series[0];\none([{ name: "Script" }]).data;',
        "const get = (row) => row[key()];\nconst value = get({ a: 1 });\nconst text = value.toFixed(1);",
        "const say = { a: (v) => v, b: (v) => -v };\nconst f = say[key()];\n[1].map(f);\nf(2);\nf.call(null, COLUMN);",
        "const ys = [1, 2].map((n) => (v) => v * n);\nys.forEach((_, i) => { const y = ys[i]; y(COLUMN); });",
        "const ctx = el.firstChild;\nconst inks = (i) => t.palette[i];\nctx.fillStyle = t.palette[key()];\nctx.fillRect(0, 0, inks(0), 1);",
        "const add = (out, row) => { out[row.id] = row[key()]; out.max = row[0]; return Math.max(out.max, 1); };",
        # a key of the points, or of another object, that a method of the list has as its name too
        "const days = [1, 2].map((v, i) => ({ at: t.palette[i] }));\nconst last = days.at(-1).at;",
        "const inks = new Map([[1, t.palette[0]]]);\nconst o = { values: [t.palette[1]] };\nconst all = [...inks.values()];",
        "const o = { read: (v) => v, this: (v) => v };\nconst read = o.read;\nread(1);\nconst own = o.this;\nown(1);",
    ],
    "d3": [
        'const scale = d3.scaleBand().domain(["Script", COLUMN]).range([0, 1]);\nscale("Script");\nscale(COLUMN);',
        "const wide = (v, i) => d3.scaleLinear().domain([0, v[i]]).range([0, v[0]]);\nwide([1], 0)(1);",
        "const x = d3.scaleLinear();\nconst line = (v) => d3.line().x((d) => x(d[key()])).y((d, i) => v[i])([[1, 2]]);",
        "const gs = [1, 2].map(() => d3.select(el));\nconst g = gs[key()];\ng.call((s, text) => s.text(text), COLUMN);",
        "const tone = (g, i) => { g.color = t.palette[i]; return d3.color(g.color); };",
        "const dots = (nodes) => nodes.forEach((_, i) => d3.select(nodes[i]).call(d3.drag()));",
        "const panel = (cells, i) => cells[i].g.call(d3.axisBottom(d3.scaleLinear()));",
    ],
    "highcharts": [
        "const o = (list) => list.map((v, i) => ({ color: t.palette[i], y: v[key()], max: v[0] }));\nHighcharts.color(t.ink);",
        "const chart = Highcharts.chart(el, {});\nconst label = (rows, i) => chart.renderer.text(rows[i], 0, 0).add();\nlabel([COLUMN], 0);",
    ],
    "muix": [
        "const A = ({ rows, i }) => { const x = (v) => v; return <g transform={`${x(rows[i])}`}>{rows[i]}</g>; };",
        "const kinds = { a: (v: number) => v, b: (v: number) => -v };\nconst f = kinds[t.ink];\nconst out = [1].map(f);",
    ],
}
"""What a table's file does with a key that only the run knows: it reads data, or a function that the file wrote."""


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
    for form in FORMS:
        body = written(maker, form, "iframe")

        assert {finding.rule for finding in security(body, library)} == {"banned-call"}, f"{form}:\n{body}"


@pytest.mark.parametrize(("library", "maker"), cases(MAKERS))
def test_a_file_without_such_a_word_is_judged_as_before(library: str, maker: str) -> None:
    for form in FORMS:
        body = written(maker, form, "rect")

        messages = [finding.message for finding in security(body, library)]

        if any(start in maker for start in LITERAL_ONLY) and form not in WRITTEN:
            assert messages and all("takes the tag as a literal" in message for message in messages), f"{form}:\n{body}"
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


@pytest.mark.parametrize("library", HOLDERS)
@pytest.mark.parametrize("form", TAKEN)
def test_a_function_taken_by_a_key_that_only_the_run_knows_is_not_called(form: str, library: str) -> None:
    """It may be any maker, so its tag is refused in writing and when only the run knows it."""
    body = f"{HOLDERS[library]}\n{TAKEN[form]}"
    for tag in ('"iframe"', "key()"):
        code = COLUMN + body.replace("TAG", tag)
        assert {finding.rule for finding in security(code, library)} == {"banned-call"}, tag
    assert security(body.replace("TAG", '"rect"'), library) == []


@pytest.mark.parametrize(
    "body",
    [
        'const make = d3.least([page[key()]]);\nmake.call(page, "iframe");',
        'const o = {};\no[key()] = page[key()];\no.go.call(page, "iframe");',
    ],
)
def test_a_function_taken_by_such_a_key_still_passes_where_its_way_is_not_written(body: str) -> None:
    """Contained by the page's rules and the sandbox, as the module docstring of the validator says."""
    assert security(f"{COLUMN}{HOLDERS['d3']}\n{body}", "d3") == []


@pytest.mark.parametrize(("library", "body"), cases(OWN))
def test_data_and_functions_that_the_file_wrote_are_read_by_any_key(library: str, body: str) -> None:
    assert security(COLUMN + body, library) == []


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
            "const draw = (curves, m, p) => curves[m](p);",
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
    folded: list[int] = []
    real, follow = validate.fold_string, validate._Scan.follow
    monkeypatch.setattr(validate, "fold_string", lambda source, node: folded.append(node.id) or real(source, node))
    monkeypatch.setattr(validate._Scan, "follow", lambda *args: folded.append(args[1].id) or follow(*args))
    text = "+".join(['"a"'] * 100)

    def reads(places: int) -> int:
        folded.clear()
        security(f"const long = {text};\nconst o = {{}};\n{COLUMN}{use * places}", "highcharts")
        return max(folded.count(one) for one in folded)

    assert reads(50) == reads(2)


def test_names_that_lead_to_each_other_count_as_open() -> None:
    circle = "const a0 = a1;\nconst a1 = a0;\nd3.select(el).append(a0);"

    assert security(circle, "d3") == []
    assert len(security(COLUMN + circle, "d3")) == 1
