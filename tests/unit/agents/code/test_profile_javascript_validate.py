"""Tests for agents/anyplot/code/profiles/javascript/validate.py: the SECURITY and ADAPTATION profiles for JavaScript.

The refused snippets are the named bypasses of the design passes (`agentic/specs/261024-agent-all-libraries.md`,
second opinions of 2026-10-24 and 2026-10-30) and the brief of JS-3: aliasing, computed access, optional chaining,
template literals, indirection through `globalThis`, `self` and `window`, `.constructor`, a string `setTimeout`,
dynamic `import()` and `require`. Each is refused by name or by shape, never by a helper name the test left unbound.
"""

import re
from collections import Counter
from collections.abc import Iterator
from itertools import permutations

import pytest
from tree_sitter import Node

from agents.anyplot.code.profiles.javascript.normalise import normalise
from agents.anyplot.code.profiles.javascript.validate import (
    GLOBALS,
    MAX_LOOPS,
    could_spell,
    key_pattern,
    module_label,
    validate_adaptation,
    validate_security,
)
from agents.anyplot.code.treesitter import walk
from agents.anyplot.code.validate import MAX_STRING_CHARS, Finding
from agents.anyplot.schemas import MAX_CODE_CHARS

from ..cpu_time import cpu_seconds_under
from .conftest import JS_CATALOGUE_FILES, JS_CATALOGUE_NORMALISED, JS_WORKING, MUIX_WORKING, js_library


HEAD = (
    "//# anyplot-orientation: landscape\n"
    "const t = window.ANYPLOT_TOKENS;\n"
    'const el = document.createElement("div");\n'
    "const f = () => 1;\n"
    "let name = 'x', tag = 'div', key = 'a', cb = f, buffer = null, b = null, x = {};\n"
)
HELPERS = {"el", "f", "name", "tag", "key", "cb", "buffer", "b", "x"}
"""The names HEAD binds, so a snippet that uses them is refused for what it does with them."""
MUIX_HEAD = '//# anyplot-orientation: landscape\nimport { BarChart } from "@mui/x-charts/BarChart";\n'


def security(body: str, library: str = "chartjs") -> list[Finding]:
    return validate_security((MUIX_HEAD if library == "muix" else HEAD) + body + "\n", library=library)


def rules(findings: list[Finding]) -> set[str]:
    return {finding.rule for finding in findings}


def test_the_working_forms_in_miniature_pass_both_profiles() -> None:
    assert validate_security(JS_WORKING) == []
    assert validate_adaptation(JS_WORKING, original_palette=[]) == []
    assert validate_security(JS_CATALOGUE_NORMALISED) == []
    assert validate_security(MUIX_WORKING, library="muix") == []
    assert validate_adaptation(MUIX_WORKING, original_palette=[], library="muix") == []


def test_the_head_alone_passes() -> None:
    assert security("") == []


@pytest.mark.parametrize(
    "body",
    [
        # the network, by name, alias, shorthand, optional call and the page's objects
        'fetch("/x")',
        'fetch?.("/x")',
        "const g = fetch;",
        "const o = { fetch };",
        'window.fetch("/x")',
        'window?.fetch("/x")',
        'window["fetch"]("/x")',
        'window[`fetch`]("/x")',
        'window["fe" + "tch"]("/x")',
        'window[`fe${"tch"}`]("/x")',
        'window[name]("/x")',
        "const w = window;",
        'const { fetch: g } = window; g("/x");',
        "const all = { ...window };",
        "const pair = [window];",
        "f(window);",
        "f(document);",
        "const d = document;",
        "Object.values(window);",
        '(0, window).fetch("/x")',
        'globalThis.fetch("/x")',
        'self.fetch("/x")',
        'top.fetch("/x")',
        'parent.postMessage("x", "*")',
        "const frame = frames[0];",
        'window.self.fetch("/x")',
        'window.window.fetch("/x")',
        "window.top.location.href = name;",
        'window.open("/x")',
        'window.open?.("/x")',
        'open("/x")',
        "location.href = name;",
        "document.location = name;",
        "const c = document.cookie;",
        'const c = document["cookie"];',
        'document.write("<p>")',
        'document.defaultView.fetch("/x")',
        'el.ownerDocument.defaultView.fetch("/x")',
        "const xhr = new XMLHttpRequest();",
        'const ws = new WebSocket("ws://x");',
        'const es = new EventSource("/x");',
        'const worker = new Worker("w.js");',
        'const shared = new SharedWorker("w.js");',
        'const channel = new BroadcastChannel("x");',
        "const peer = new RTCPeerConnection();",
        'navigator.sendBeacon("/x", "d");',
        'localStorage.setItem("a", "b");',
        'window.localStorage.getItem("a");',
        'sessionStorage.getItem("a");',
        'indexedDB.open("a");',
        'caches.open("a");',
        'postMessage("x");',
        'new Image().src = "/x";',
        'const img = new window.Image(); img.src = "/x";',
        'const blob = new Blob(["x"]);',
        "const url = URL.createObjectURL(b);",
        'd3.json("/x")',
        'd3.csv("/x")',
        'd3.image("/x")',
        'Highcharts.ajax({ url: "/x" })',
        # code from strings
        'eval("1")',
        '(0, eval)("1")',
        'window.eval("1")',
        'const run = new Function("return 1");',
        'Function("return 1")()',
        '(() => {}).constructor("return 1")()',
        '[].map.constructor("x")()',
        'Object.getPrototypeOf(async () => {}).constructor("x")',
        'const C = x["constructor"];',
        "const C = x?.constructor;",
        "const { constructor: C } = f;",
        'const k = "constructor";',
        "const proto = x.__proto__;",
        'x.__defineGetter__("a", f);',
        "const w = el.getRootNode().defaultView;",
        'const k = "ownerDocument";',
        'setTimeout("go()", 1)',
        'setInterval("go()", 1)',
        "setTimeout(name, 1)",
        "setTimeout(cb, 1)",
        "window.setTimeout(name, 1)",
        "queueMicrotask(f)",
        "const parser = new DOMParser();",
        'const descriptor = Object.getOwnPropertyDescriptor(x, "a");',
        "Object.defineProperty(x, key, {});",
        "Object.setPrototypeOf(x, null);",
        'Reflect.get(x, "a");',
        "const proxy = new Proxy(x, {});",
        "WebAssembly.compile(buffer);",
        "const ref = new WeakRef(x);",
        "with (x) { f(); }",
        # code loaded at run time
        'import("data:text/javascript,1")',
        'require("fs")',
        "const meta = import.meta;",
        # elements that run code or load
        'document.createElement("script")',
        'document.createElement("SCRIPT")',
        'document.createElement("iframe")',
        "document.createElement(tag)",
        'document.createElementNS("http://www.w3.org/2000/svg", "script")',
        'd3.select("body").append("script")',
        'd3.select("body").append("svg:script")',
        'd3.select("body").insert("iframe")',
        'd3.create("iframe")',
        "el.innerHTML = '<img src=x onerror=\"go()\">';",
        'el.innerHTML = "<script>go()</script>";',
        # this as the window
        "const me = this;",
        "const arrow = () => this.fetch;",
        'function g() { return this.fetch("/x"); }',
        # literals
        'const u = "https://example.org/data.json";',
        "const v = `wss://example.org`;",
        'const dataUrl = "data:text/html,<p>";',
        'const js = "javascript:go()";',
        'const s = "' + "a" * 201 + '";',
        # the theme and the canvas
        't.pageBg = "#FF00FF";',
        't.palette.push("#FFFFFF");',
        't.palette[0] = "#FFFFFF";',
        "t.palette.sort();",
        'Object.assign(t, { ink: "#F00" });',
        "delete t.ink;",
        "t.ink += 1;",
        'window.ANYPLOT_THEME = "dark";',
        'window.ANYPLOT_TOKENS.ink = "#F00";',
        "window.ANYPLOT_SIZE.width++;",
        "var t = {};",
        "function t() {}",
        "const data = window.ANYPLOT_DATA;",
        "const window = {};",
        "const document = {};",
        "var Chart = f;",
        "function loadUserData() { return []; }",
        'const s = "//# anyplot-orientation: square";',
        "const s = `\n//# anyplot-orientation: square\n`;",
        "/* //# anyplot-orientation: square */",
        "//# anyplot-orientation: square",
        "const a = 1; //# anyplot-orientation: square",
        # imports in a classic script
        'import fs from "fs";',
        "export const a = 1;",
        # the review of JS-3 (Fable and Gemini 3.8 Flash): `this` that may be the window
        "function g() { return this; }\nconst w = g();",
        "const g = function () { return this; };\ng();",
        "(function () { const w = this; })();",
        "const all = [1].map(function () { return this; });",
        "function g() { return this; }\nsetTimeout(g, 0);",
        "function g() { return { ...this }; }\ng();",
        "function g() { const { fetch: h } = this; }\ng();",
        'function g() { return this["fe" + "tch"]; }\ng();',
        "function g() { return this[name]; }\ng();",
        "d3.select(el).call(function () { f(this); });",
        "function g() { return this; }\nconst h = g;",
        "function g() { return this; }\nconst bound = g.bind(null);",
        # computed keys built from strings
        'const k = "con" + "structor";\nconst c = [][k];',
        'const c = []["con" + "structor"];',
        "const c = [][`con${name}`];",
        "const c = []['__pro' + `to__`];",
        'const c = [][["con", "structor"].join("")];',
        "const c = [][String.fromCharCode(99, 111, 110, 115, 116, 114, 117, 99, 116, 111, 114)];",
        "const c = [][String.fromCharCode(name)];",
        "const c = [][atob(name)];",
        'const { ["con" + "structor"]: C } = f;',
        "let k2 = 'a';\nk2 = 'con' + name;\nconst c = [][k2];",
        'el["hr" + "ef"] = name;',
        # URLs, writes that load or navigate
        'el.src = "//example.org/p?" + name;',
        'const u = "//cdn.example.org/lib.js";',
        "el.src = name;",
        "el.href = name;",
        "el.location = name;",
        'el.cookie = "a=b";',
        "el.action = name;",
        "const c = document.documentElement.parentNode.cookie;",
        'document.documentElement.parentNode.cookie = "a";',
        'el.ownerDocument.write("<p>");',
        'x.writeln("<p>");',
        'el.setAttribute("href", name);',
        'el.setAttribute("src", name);',
        'el.setAttribute("action", name);',
        'el.setAttributeNS(null, "href", name);',
        'd3.select(el).append("a").attr("href", name);',
        'd3.select(el).append("image").attr("xlink:href", name);',
        # attributes that only name an address, and names under a namespace prefix of any spelling
        'el.setAttribute("ping", name);',
        'd3.select(el).append("a").attr("Ping", name);',
        'd3.select(el).append("a").property("ping", name);',
        "el.ping = name;",
        "Object.assign(el, { ping: name });",
        'el["pi" + "ng"] = name;',
        'd3.select(el).attr("xml:base", name);',
        'el.setAttributeNS(x.id, "xml:base", name);',
        'el.setAttributeNS(x.id, "base", name);',
        'el.setAttributeNS(x.id, "a:href", name);',
        # a list spread into a setter's arguments
        "el.setAttribute(...x);",
        'el.setAttribute("d", ...x);',
        'el.setAttributeNS(...[null], "d", name);',
        "d3.select(el).attr(...x);",
        "d3.select(el).property(...x);",
        # a reference inside the picture begins with a `#` that stands in the text, and is an attribute
        'd3.select(el).append("a").attr("href", "#" + name);',
        'd3.select(el).append("a").attr("href", `${name}#a`);',
        'd3.select(el).append("a").attr("href", " #a");',
        'd3.select(el).append("a").attr("href", name ? "#a" : name);',
        'd3.select(el).append("a").attr("href", tag`#a`);',
        'd3.select(el).append("image").attr("src", "#a");',
        'd3.select(el).append("a").property("href", "#a");',
        'el.href = "#a";',
        'Object.assign(el, { href: "#a" });',
        # tags handed on by a name or written as a string
        'const tag2 = "iframe";\nd3.select("body").append(tag2);',
        'const tag2 = "link";\nd3.select("body").append(tag2);',
        'const tag2 = name ? "object" : "g";\nd3.select("body").append(tag2);',
        'const s = "IFRAME";',
        'const s = "svg:script";',
        'const s = " embed ";',
        # the Copilot review of #12473: a literal index calls the member it names
        'd3["create"]("script");',
        'el["setAttribute"]("href", name);',
        'x["write"]("<p>");',
        'el.ownerDocument["writeln"]("<p>");',
        'document["createElement"]("iframe");',
        'document["createElement"](tag);',
        'd3.select(el)["append"]("object");',
        # every name a ternary may give an attribute, and a name code computes
        'el.setAttribute(name ? "x" : "href", name);',
        'el.setAttribute(name ? "action" : "x", name);',
        "el.setAttribute(name, name);",
        "d3.select(el).attr(tag, name);",
        # the page's objects through a `this` that may be the window
        "function g() { return this.document.body; }\ng();",
        "function g() { return this.window; }\ng();",
        "const all = [1].map(function () { return this.document.cookie; });",
        # `arguments` is no name at the top level
        "const a = arguments;",
        "const a = () => arguments[0];",
        # the Copilot review of #12473, second round: writes through an object onto an element
        "Object.assign(el, { href: name });",
        "Object.assign(el, { src: name });",
        "Object.assign(el, { onerror: name });",
        "Object.assign(el, { srcdoc: name, action: name });",
        "Object.assign(el, { formAction: name });",
        "Object.assign(el, { location: name });",
        "Object.assign(el, { cookie: name });",
        "Object.assign(el, { innerHTML: name });",
        "Object.assign(el, { outerHTML: name });",
        "Object.assign(el, { 'href': name });",
        'Object.assign(el, { ["hr" + "ef"]: name });',
        "const p = { href: name };\nObject.assign(el, p);",
        "const p = { href: name };\nObject.assign(el, { ...p });",
        "const href = name;\nObject.assign(el, { href });",
        "Object.assign(el, { onerror() {} });",
        'el.setAttribute("onerror", "go()");',
        'el.setAttribute("onClick", "go()");',
        'd3.select(el).attr("onload", name);',
        # window-only members on `this`, in every context (a method handed to a browser callback sees the window)
        'const o = { m() { return this.window.open("x"); } };\nwindow.addEventListener("load", o.m);',
        "const o = { m() { return this.document.body; } };",
        "const o = { m() { return this[name]; } };",
        "class K { m() { return this.top; } }",
        "d3.select(el).each(function () { const w = this.window; });",
        # keys that spell React's markup escape, a write-checked member or a handler
        'const p = { ["dangerously" + "SetInnerHTML"]: { __html: name } };',
        'const p = { [`dangerously${"Set"}InnerHTML`]: { __html: name } };',
        'const p = { [["dangerously", "SetInnerHTML"].join("")]: { __html: name } };',
        'const p = { ["on" + "error"]: name };\nObject.assign(el, p);',
        'const p = { ["inner" + "HTML"]: name };\nObject.assign(el, p);',
        'const p = { ["sr" + "c"]: name };\nObject.assign(el, p);',
        # a key that literals don't decide in every case, in any object
        'const p = { [name ? "src" : x.k]: name };',
        'const p = { ["sr" + x.k]: name };',
        'const p = { ["on" + name]: name };',
        'let k2 = "src";\nconst p = { [k2]: name };',
        'const p = (k2 = "src") => ({ [k2]: name });',
        'el["inner" + "HTML"] = name;',
        'el["on" + name] = name;',
        'const k = "href";\nel[k] = name;',
    ],
)
def test_refused(body: str) -> None:
    findings = security(body, "d3" if "d3" in body else "chartjs")  # any other page refuses D3's global itself

    assert findings, body
    unbound = {finding.message.split("'")[1] for finding in findings if "neither bound by the code" in finding.message}
    assert not unbound & HELPERS, findings


@pytest.mark.parametrize(
    "body",
    [
        'import fs from "fs";',
        'import x from "./local";',
        'import x from "../up";',
        'import x from "/etc/os-release";',
        'import x from "node:fs";',
        'import x from "https://example.org/x.js";',
        'import { LineChart } from "@mui/x-charts-pro/LineChart";',
        'import _ from "lodash";',
        'export * from "fs";',
        'export { readFile } from "fs";',
        'import type { Stats } from "fs";',
        'import x = require("fs");',
        "const p = import('@mui/material');",
        "const Bad = () => <script>{'go()'}</script>;",
        'const Bad = () => <iframe src="about:blank" />;',
        "const Bad = () => <div dangerouslySetInnerHTML={{ __html: '<b>' }} />;",
        'const Bad = () => <a href="https://example.org">x</a>;',
        "const p = { dangerouslySetInnerHTML: { __html: 'x' } };\nconst Bad = () => <div {...p} />;",
        "const p = { 'dangerouslySetInnerHTML': { __html: 'x' } };",
        'import React from "react";\nconst Bad = () => React.createElement("script", null, "go()");',
        'import { createElement } from "react";\nconst Bad = () => createElement("iframe");',
        'import { jsx } from "react/jsx-runtime";\nconst Bad = () => jsx("object", {});',
        'import React from "react";\nconst tag = "embed";\nconst Bad = () => React.createElement(tag);',
    ],
)
def test_refused_in_a_muix_module(body: str) -> None:
    assert security(body, "muix"), body


@pytest.mark.parametrize(
    ("library", "body"),
    [
        pytest.param("chartjs", r"const c = f.con\u0073tructor;", id="member"),
        pytest.param("chartjs", r"const c = f?.con\u{73}tructor;", id="member behind ?., braced escape"),
        pytest.param("chartjs", r"const { con\u0073tructor: c } = f;", id="destructured key"),
        pytest.param("chartjs", r"const { con\u0073tructor } = f;", id="shorthand destructured key"),
        pytest.param("chartjs", r"Object.assign(el, { inner\u0048TML: name });", id="object key"),
        pytest.param("chartjs", r"f\u0065tch('/x');", id="free name"),
        pytest.param("chartjs", r"const sc\u006fre = 1;", id="a harmless name"),
        pytest.param("d3", r"d3.js\u006fn('/x');", id="loader"),
        pytest.param("muix", r"const p = { dangerouslySetInner\u0048TML: x };", id="muix object key"),
    ],
)
def test_a_name_written_with_an_escape_is_refused(library: str, body: str) -> None:
    """The engine reads an escaped name as its letters while every rule compares the letters in the source."""
    refused = [finding for finding in security(body, library) if "written with a \\u escape" in finding.message]
    assert [finding.rule for finding in refused] == ["banned-name"]


@pytest.mark.parametrize(
    "body", [r"const dash = 'a \u2013 b';", r"const label = `n \u2265 ${1}`;", r"const r = /\u2013/;"]
)
def test_an_escape_in_a_text_passes(body: str) -> None:
    assert security(body) == []


def test_a_banned_import_carries_a_closed_label() -> None:
    findings = security('import fs from "fs";\nimport x from "patient-records";', "muix")

    assert sorted(finding.module or "" for finding in findings if finding.rule == "banned-import") == ["?", "fs"]
    assert module_label("@mui/x-charts-pro/LineChart") == "@mui/x-charts-pro"
    assert module_label("node:child_process") == "node"


@pytest.mark.parametrize(
    ("library", "body"),
    [
        ("chartjs", "setTimeout(() => f(), 1)"),
        ("chartjs", "setTimeout(function () { f(); }, 1)"),
        ("chartjs", "window.__anyplotReady = true;"),
        ("chartjs", 'window.addEventListener("resize", f);'),
        ("chartjs", "const dpr = window.devicePixelRatio || 1;"),
        ("chartjs", "const { width } = window.ANYPLOT_SIZE;"),
        ("chartjs", "const half = window.ANYPLOT_SIZE.width / 2;"),
        ("chartjs", 'document.getElementById("container").appendChild(el);'),
        ("chartjs", 'document.createElementNS("http://www.w3.org/2000/svg", "rect");'),
        ("d3", 'd3.select("#container").append("svg").append("g");'),
        ("d3", "const sel = d3.select(el).append(() => el);"),
        ("chartjs", 'const copy = [...t.palette];\ncopy.push("#FFFFFF");'),
        ("chartjs", "const rows = Object.entries(x).map(([k, v]) => ({ k, v }));"),
        ("chartjs", "const merged = Object.assign({}, x);"),
        ("chartjs", "const open = x.open;"),
        ("chartjs", "const candle = { open: 1, close: 2 };\nconst o = candle.open;"),
        ("chartjs", 'const edge = { caller: "main", callee: "draw" };\nconst who = edge.caller + edge["callee"];'),
        ("chartjs", 'const COLUMN = "Genre </script><b> — days from onset = 3";'),
        ("chartjs", "const parent = { x: 1 }; const top = parent.x;"),
        ("chartjs", "function mean(window) { return window.reduce((a, v) => a + v, 0); }"),
        ("chartjs", "const fmt = new Intl.NumberFormat('de-DE').format(1);"),
        ("chartjs", "const big = Number.MAX_SAFE_INTEGER;"),
        ("chartjs", "const text = JSON.stringify(x);"),
        ("chartjs", "class Series { constructor() { this.points = []; } total() { return this.points.length; } }"),
        ("chartjs", "const options = { formatter() { return this.y; } };"),
        ("chartjs", "const d = new Date(Date.UTC(2024, 0, 1));"),
        ("chartjs", "const color = '#009E73';"),
        ("chartjs", "requestAnimationFrame(() => f());"),
        ("chartjs", "const f2 = (t) => t * 2;"),
        ("chartjs", "function shadow(t) { t = 1; return t; }"),
        ("muix", 'import Box from "@mui/material/Box";\nconst B = () => <Box sx={{ p: 1 }}><svg><rect /></svg></Box>;'),
        ("muix", 'import { useMemo } from "react";\nexport default function Chart() { return useMemo(() => 1, []); }'),
        # the review of JS-3: `this` where a library sets it, as the catalogue uses it
        ("d3", 'd3.select(el).each(function () { d3.select(this).attr("x", 1); });'),
        ("d3", 'd3.select(el).on("click", function (event) { const p = d3.pointer(event, this); });'),
        ("highcharts", "const o = { chart: { events: { load: function () { const chart = this; } } } };"),
        (
            "highcharts",
            "function drawAll() { const chart = this; }\nconst o = { events: { load: drawAll, render: drawAll } };",
        ),
        ("highcharts", "const drawV = function () { const c = this; };\nconst o = { events: { load: drawV } };"),
        ("highcharts", "function drawAll() { const chart = this; }\nconst o = { events: { drawAll } };"),
        ("highcharts", "const o = { events: { load() { [1].forEach(() => f(this)); } } };"),
        ("chartjs", "const o = { f() { return this; } };"),
        ("chartjs", "class K { m() { return this; } }"),
        ("chartjs", "function g() { return this.y; }\ng();"),
        ("chartjs", "function never() { return this; }"),
        # timers with a function the file declares (Gemini 3.8 Flash)
        ("chartjs", "function draw() {}\nsetTimeout(draw, 0);"),
        ("chartjs", "const draw = () => {};\nsetInterval(draw, 10);"),
        # keys the catalogue builds (andrews-curves, chernoff-basic, parallel-categories-basic, chessboard-pieces)
        ("chartjs", 'const r = { a: 1 };\nconst v = r[name + "Norm"];'),
        ("chartjs", "const w = {};\nconst v = w[`z_${name}`];\nw[`z_${name}`] = 1;"),
        ("chartjs", "const v = {}[`${name}|${tag}`];"),
        ("chartjs", "const v = {}[`${name}${tag}`];"),
        ("chartjs", "const v = [1, 2][Math.floor(f())];"),
        ("chartjs", "const v = {}[String(name)];"),
        # data URLs the code drew (heatmap-mandelbrot and recurrence-basic in D3)
        ("d3", 'const url = el.toDataURL("image/png");\nd3.select(el).append("image").attr("href", url);'),
        ("d3", 'd3.select(el).append("image").attr("href", document.createElement("canvas").toDataURL());'),
        ("chartjs", 'const img = document.createElement("img");\nimg.src = el.toDataURL();'),
        ("chartjs", 'el.setAttribute("d", "M0 0L1 1");'),
        # a reference inside the picture (edge-bundling-hierarchical's names along their arcs in D3)
        ("d3", 'd3.select(el).append("textPath").attr("href", `#arc-${name}`);'),
        ("d3", 'd3.select(el).append("use").attr("href", "#mark");'),
        ("chartjs", 'el.setAttribute("href", "#mark");'),
        ("chartjs", 'el.setAttributeNS(null, "href", "#mark");'),
        ("d3", 'd3.select(el).append("text").attr("xml:space", "preserve");'),
        ("d3", 'd3.select(el).attr("base", 1).attr("data-ping", name);'),
        ("chartjs", "const row = { ping: 12, base: 3 };\nconst v = row.ping + row.base;"),
        ("chartjs", "const row = {};\nrow[`${name}base`] = 1;"),
        # words that are tags only where a tag is made
        ("d3", 'const s = "link";\nconst b2 = "base";\nconst o = "object";\nd3.selectAll(".link");'),
        ("chartjs", "const loc = { location: 'Berlin' };\nconst where = loc.location;"),
        # Gemini 3.8 Flash: `undefined` is no free name, and binding forms it asked for
        ("chartjs", "const y = undefined;"),
        ("chartjs", "function g({ a = 1, b: [c = 2] = [] } = {}) { return a + c; }\ng();"),
        ("chartjs", "try { f(); } catch ({ message }) { el.textContent = message; }"),
        # the Copilot review of #12473: what the narrowed rules keep
        ("chartjs", 'el.setAttribute(name ? "x" : "y", 1);'),
        ("chartjs", 'el["setAttribute"]("d", "M0 0");'),
        ("chartjs", "const top3 = Math.max(...x);\nconst attr = (...v) => v.length;\nattr(...x);"),
        ("highcharts", 'const c = Highcharts.chart(el, {});\nc.renderer.text("a", 0, 0).attr({ zIndex: 5, ...x });'),
        ("highcharts", "const o = { tooltip: { formatter() { return this.point.y + this.series.name; } } };"),
        ("highcharts", "const o = { events: { load: function () { const c = this.chart; } } };"),
        ("chartjs", "function total() { return arguments.length; }\ntotal(1, 2);"),
        ("chartjs", "function outer() { return () => arguments[0]; }\nouter(1);"),
        ("chartjs", "const o = { m() { return arguments.length; } };"),
        # the second round: what the narrowed rules keep (the catalogue's own shapes)
        ("chartjs", "Object.assign({}, { href: name });"),
        ("chartjs", "const top2 = {};\nObject.assign(top2, { value: 1, dataIndex: 2 });"),
        ("chartjs", "Object.assign(el, { onclick: () => {} });"),
        ("chartjs", 'const img = document.createElement("img");\nObject.assign(img, { src: el.toDataURL() });'),
        ("echarts", "const o = { axisLine: { onZero: false }, legend: { onClick: () => {} } };"),
        ("echarts", 'const rows = [{ v: 1 }];\nconst m = "v";\nrows.forEach((r) => { r[m + "Norm"] = r[m]; });'),
        (
            "highcharts",
            'const chart = Highcharts.chart(el, {});\nchart.renderer.rect(0, 0, 1, 1).attr({ fill: "none", "stroke-width": 1 });',
        ),
        ("highcharts", "const o = { tooltip: { formatter() { return this.point.y + this.series.name + this.x; } } };"),
        ("chartjs", "const c = [][String.fromCharCode(99)];"),
        ("muix", 'const id = "s1";\nconst sx = { [`& .MuiLine-${id}`]: { stroke: "red" } };'),
        (
            "muix",
            "const T = () => (\n  <>\n    <>\n      <svg><g /></svg>\n    </>\n    <span>{[1].map((v) => <b key={v}>{v}</b>)}</span>\n  </>\n);",
        ),
    ],
)
def test_admitted(library: str, body: str) -> None:
    assert security(body, library) == [], security(body, library)


@pytest.mark.parametrize(
    ("library", "body"),
    [
        ("chartjs", "function key() { return name; }\nconst v = el[key()];"),
        ("chartjs", "function put(o, k, v) { o[k] = v; }\nput(el, name, name);"),
        ("chartjs", "const o = { m: function () { return this; } };\nconst g = o.m;\nconst w = g();"),
        ("chartjs", 'el.innerHTML = "<img src=x on" + "error=go()>";'),
        ("muix", "const B = ({ url }: { url: string }) => <img src={url} />;"),
        ("highcharts", "const chart = Highcharts.chart(el, {});\nchart.renderer.image(name, 0, 0, 10, 10).add();"),
        ("chartjs", "function put(o, k, v) { Object.assign(o, { [k]: v }); }\nput(el, name, name);"),
        ("chartjs", 'const o = { m() { const w = this; return w; } };\nwindow.addEventListener("load", o.m);'),
        ("chartjs", 'const names = { a: "href" };\nel[names.a] = name;'),
    ],
)
def test_still_passes_contained_by_the_sandbox(library: str, body: str) -> None:
    """The hygiene line, pinned (module docstring, "What still passes"): a key a function returns, a lookup gives or a
    parameter carries, a method called off its object, markup assembled at run time, a URL a JSX attribute or a library's image
    call takes. The renderer's page rules and gVisor contain them; the exported page carries JS-4's content security
    policy. A rule that starts refusing one of them moves it to `test_refused`."""
    assert security(body, library) == [], security(body, library)


def test_the_message_for_a_refused_name_is_a_sentence() -> None:
    for body, name in (("const v = location;", "location"), ("const o = { m() { this.location; } };", "this.location")):
        messages = [finding.message for finding in security(body)]
        assert messages == [f"'{name}' is not allowed: the plot reaches no network"]


def test_the_library_global_is_the_files_own() -> None:
    assert security("const chart = echarts.init(el);", "chartjs")[0].message == (
        "'echarts' is echarts's global, which this page does not load"
    )
    assert security("const chart = echarts.init(el);".replace("echarts", "Chart"), "chartjs") == []
    assert "d3" not in GLOBALS


def test_a_name_used_as_a_key_is_judged_by_each_of_its_values_at_each_use() -> None:
    """What a name's values mean depends on how each place uses the key."""
    body = 'let k2 = "a";\nconst v = el[k2];\nel[k2] = name;\nk2 = "hr" + "ef";\nconst o = { [k2]: name };'
    first = HEAD.count("\n") + 1

    findings = security(body)

    assert [(finding.rule, finding.line) for finding in findings] == [
        ("banned-statement", first + 2),
        ("banned-statement", first + 4),
    ]
    assert security(body.replace('"hr" + "ef"', '"b"')) == []


COLUMNS = ("location", "action", "href", "ping", "src", "onset", "one", "only", "once", "online")
"""Names that a table's column may have and that are also an element's: an address, or the start of a handler's name."""


def spelled(name: str) -> list[tuple[str, str]]:
    """The ways to write a key that literals decide: the line before the object, and the key."""
    return [
        (f'const K = "{name}";', "[K]"),
        (f'const K = "{name[:2]}" + "{name[2:]}";', "[K]"),
        ("", f'["{name}"]'),
        ("", f'[`{name[:1]}${{"{name[1:]}"}}`]'),
        ("", f'[["{name[:2]}", "{name[2:]}"].join("")]'),
    ]


@pytest.mark.parametrize("name", COLUMNS)
def test_a_column_of_any_name_is_a_key_of_an_object(name: str) -> None:
    """A row keeps its columns, whatever they are called, and only a write by such a key is refused."""
    for line, key in [("", name), *spelled(name)]:
        for row in (f"({{ {key}: Number(d.v) }})", f"({{ ...d, {key}: Number(d.v) }})"):
            assert security(f"{line}\nconst rows = [x].map((d) => {row});") == [], (key, row)
    assert security(f'const K = "{name}";\nconst rows = [x].map((d) => ({{ [K]: Number(d[K]) }}));') == []
    assert rules(security(f'const K = "{name}";\nx[K] = 1;')) == {"banned-statement"}


@pytest.mark.parametrize("name", [*COLUMNS, "formAction", "innerHTML", "onerror"])
@pytest.mark.parametrize(
    ("library", "write"),
    [
        ("chartjs", "Object.assign(el, { KEY: name });"),
        ("chartjs", "const p = { KEY: name };\nObject.assign(el, p);"),
        ("chartjs", "Object.assign(el, { ...{ KEY: name } });"),
        ("chartjs", "const p = { KEY: name };\nObject.assign(el, { ...p });"),
        ("chartjs", "const p = {};\nObject.assign(p, { KEY: name });\nObject.assign(el, p);"),
        ("chartjs", "Object.assign(el.style, { KEY: name });"),
        ("d3", "d3.select(el).each(function () { Object.assign(this, { KEY: name }); });"),
        ("d3", "d3.select(el).attr({ KEY: name });"),
        ("highcharts", "const c = Highcharts.chart(el, {});\nc.title.attr({ KEY: name });"),
        ("highcharts", "const c = Highcharts.chart(el, {});\nconst p = { KEY: name };\nc.title.attr(p);"),
        ("chartjs", "Object.assign(el, { get KEY() { return name; } });"),
        ("chartjs", "Object.assign(el, { set KEY(v) {} });"),
        ("chartjs", "Object.assign(el, { KEY() { return 1; } });"),
        ("chartjs", "Object.assign(el, { async *KEY() { yield 1; } });"),
        ("chartjs", "const p = { get KEY() { return name; } };\nObject.assign(el, { ...p });"),
        ("highcharts", "const c = Highcharts.chart(el, {});\nc.title.attr({ get KEY() { return name; } });"),
    ],
)
def test_a_decided_key_is_refused_like_the_plain_one_where_an_element_takes_it(
    library: str, write: str, name: str
) -> None:
    """The same findings, so that the two ways to write a key can't drift apart."""
    plain = security("\n" + write.replace("KEY", name), library)

    assert plain
    for line, key in spelled(name):
        assert security(f"{line}\n{write.replace('KEY', key)}", library) == plain, key


METHODS = ("get KEY() { return 1; }", "set KEY(v) {}", "KEY() { return 1; }", "async KEY() { return 1; }")
"""The ways to write a getter, a setter and a method of an object."""


@pytest.mark.parametrize("method", METHODS)
def test_literals_decide_the_name_of_a_method_that_an_element_takes(method: str) -> None:
    for key in ("[key]", "[`a${key}`]", "[x.a]"):
        assert "banned-call" in rules(security(f"Object.assign(el, {{ {method.replace('KEY', key)} }});")), key
    for key in ("total", '"total"', '["total"]', '["to" + "tal"]', "0"):
        assert security(f"Object.assign(el, {{ {method.replace('KEY', key)} }});") == [], key


@pytest.mark.parametrize("method", METHODS)
def test_a_method_of_an_object_that_no_element_takes_has_any_name(method: str) -> None:
    for key in (*COLUMNS, "total", "[key]", "[x.a]", "[Symbol.iterator]", '["location"]', '["to" + "tal"]'):
        assert security(f"const own = {{ {method.replace('KEY', key)} }};") == [], key


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("library", ["chartjs", "muix"])
def test_a_method_named_like_reacts_markup_is_refused_like_a_pair(library: str, method: str) -> None:
    name = "dangerouslySetInnerHTML"
    for line, key in [("", name), ("", f'"{name}"'), *spelled(name)]:
        pair, own = (
            security(f"{line}\nconst own = {{ {part.replace('KEY', key)} }};", library) for part in ("KEY: 1", method)
        )
        assert own == pair != [], key


@pytest.mark.parametrize("name", ["srcset", "imagesrcset", "poster", "background"])
def test_an_attribute_that_names_a_picture_takes_only_what_the_code_drew(name: str) -> None:
    """From a setter of attributes; a style's property, a member of an own object and an option may have the name."""
    setters = [
        ("chartjs", "el.setAttribute(NAME, VALUE);"),
        ("chartjs", "el.setAttributeNS(null, NAME, VALUE);"),
        ("d3", "d3.select(el).attr(NAME, VALUE);"),
        ("highcharts", "const c = Highcharts.chart(el, {});\nc.title.attr({ [NAME]: VALUE });"),
    ]
    half = len(name) // 2
    for library, write in setters:
        for written in (f'"{name}"', f'"{name.upper()}"', f'"{name[:half]}" + "{name[half:]}"'):
            if "[NAME]" in write and written.isupper():
                continue
            body = write.replace("NAME", written)
            assert rules(security(body.replace("VALUE", "x.a"), library)) == {"banned-call"}, body
            assert security(body.replace("VALUE", 'document.createElement("canvas").toDataURL()'), library) == [], body
    for library, body in [
        ("d3", f'd3.select(el).style("{name}", x.a);'),
        ("chartjs", f'Object.assign(el.style, {{ {name}: "#fff" }});'),
        ("chartjs", f'el.style.{name} = "#fff";'),
        ("echarts", f'const option = {{ {name}: "#fff", ["{name}"]: x.a }};'),
    ]:
        assert security(body, library) == [], body


@pytest.mark.parametrize(
    "values",
    [
        'let k2 = "con" + "structor";\nk2 = "a";\nk2 = "b";',
        'let k2 = "a";\nk2 = "con" + "structor";\nk2 = "b";',
        'let k2 = "a";\nk2 = "b";\nk2 = "con" + "structor";',
        'let k2 = "a";\n(k2) = "con" + "structor";\nk2 = "b";',
        "const k2 = (name.concat(name));\n\n",
    ],
)
def test_no_value_of_a_name_used_as_a_key_is_lost(values: str) -> None:
    findings = security(f"{values}\nconst v = x[k2];")

    assert [(finding.rule, finding.line) for finding in findings] == [("banned-name", HEAD.count("\n") + 4)]


@pytest.mark.parametrize(
    ("values", "key"),
    [
        ('let k2;\nk2 ||= "href";', "k2"),
        ('let k2 = "";\nk2 += "href";', "k2"),
        ('const { k2 = "href" } = x;', "k2"),
        ("const k2 = x;", 'k2 ? "a" : "href"'),
        ('const k2 = x ? "hr" : "b";', 'k2 + "ef"'),
        ('const k2 = x || "href";', "k2"),
        ('const k2 = "a.href";', "k2.slice(2)"),
        ("const k2 = x.map((v) => `${v}`);", 'k2.join("")'),
        ("const k2 = x.length;", "k2.toString(36)"),
        ("const k2 = x.length;", "k2.toString`36`"),
        ('const k2 = ["href"];', "k2"),
        ('const k2 = "href";', "[k2]"),
        ('const k2 = new String("href");', "k2"),
        ("let k2;", 'k2 = "href"'),
        ("const k2 = x;", '(k2, "href")'),
        ('var k2 = "a";\nvar k2 = "href";', "k2"),
        ('var k2 = "href";\nvar k2 = "a";', "k2"),
        ('let k1, k2;\nk1 = k2;\nk2 = k1;\nk2 = "href";\nconst v = x[k2];', "k1"),
        ('let k1, k2;\nk1 = k2;\nk2 = k1;\nk2 = "href";\nconst v = x[k1];', "k2"),
        ("let k2;\n" + "".join(f'k2 = "b{chr(97 + n)}";\n' for n in range(26)) * 2 + 'k2 = "href";', "k2"),
        ("let k2;\n" + "".join(f'k2 = "b{chr(97 + n // 26)}{chr(97 + n % 26)}";\n' for n in range(40)), "k2"),
    ],
)
def test_a_written_key_is_judged_by_every_text_it_can_be(values: str, key: str) -> None:
    """A text that the scan can't read, and a key with more texts than it follows, is refused like the name."""
    last = HEAD.count("\n") + values.count("\n") + 2
    for write in (f"el[{key}] = name;", f"Object.assign(el, {{ [{key}]: name }});"):
        assert {finding.line for finding in security(f"{values}\n{write}")} == {last}, write


@pytest.mark.parametrize(
    "names",
    [
        'let k1 = "coo"; const k2 = (k1 = k1 + "kie");',
        'let k1 = "coo"; const k2 = (k1 = `${k1}kie`);',
        'let k1 = "coo"; let k2 = k1 + "kie"; k1 = k2;',
        'let k1 = "coo"; let k3 = k1 + "kie"; let k2 = k3; k1 = k2;',
    ],
)
def test_the_order_of_the_uses_decides_nothing(names: str) -> None:
    """What the scan keeps from one use of a name has every text that the next use needs."""
    first = HEAD.count("\n") + 2
    judged = [
        {uses[(finding.line or 0) - first] for finding in security("\n".join((names, *uses)))}
        for uses in permutations(("x[k1];", "x[k2];", "x[name];"))
    ]

    assert "x[k2];" in judged[0]
    assert "x[name];" not in judged[0]
    assert judged == judged[:1] * len(judged)


@pytest.mark.parametrize(
    "grow",
    [
        'let k2 = "{}";\nk2 += "{}";\nk2 += "{}";',
        'let k2 = "{}";\nk2 = k2 + "{}";\nk2 = k2 + "{}";',
        'let k2 = "{}";\nk2 = `${{k2}}{}`;\nk2 = `${{k2}}{}`;',
        'let k2 = "{}";\nlet k1 = k2 + "{}"; k2 = k1;\nk1 = k2 + "{}"; k2 = k1;',
    ],
)
@pytest.mark.parametrize(
    ("library", "denied", "allowed", "use"),
    [
        ("chartjs", ("co", "ok", "ie"), ("sa", "les", "Pct"), "x[k2];"),
        ("chartjs", ("lo", "cat", "ion"), ("sa", "les", "Pct"), 'x[k2].replace("a", "b");'),
        ("d3", ("o", "bje", "ct"), ("t", "sp", "an"), "x.append(k2);"),
        ("d3", ("svg:O", "Bje", "Ct"), ("svg:t", "sp", "an"), "x.append(k2);"),
        ("muix", ("o", "bje", "ct"), ("t", "sp", "an"), "const Tag = k2; const e = <Tag />;"),
    ],
)
def test_a_text_that_a_name_adds_to_itself_is_judged_by_its_pieces(
    grow: str, library: str, denied: tuple[str, ...], allowed: tuple[str, ...], use: str
) -> None:
    head = "const x = BarChart;\n" if library == "muix" else ""

    assert security(f"{head}{grow.format(*denied)}\n{use}", library)
    assert security(f"{head}{grow.format(*allowed)}\n{use}", library) == []


def test_a_piece_that_only_the_run_knows_stays_an_open_text() -> None:
    """A name that is made from itself is the only unknown piece that the file may fill in."""
    for values in ('const k2 = x.id + "kie";', 'let k2 = x.id;\nk2 = k2 + "Pct";', 'let k2 = "coo";\nk2 += x.id;'):
        assert security(f"{values}\nconst v = x[k2];") == [], values


@pytest.mark.parametrize(
    "key",
    [
        "x.toString.call(x.size, 36)",
        "x.toString.apply(x.size, [36])",
        "x.toString.call(...x.sizes)",
        'x["toString"].call(x.size, 36)',
        'x.trim.call("href ")',
        'x.slice.call("a.href", 2)',
        "x.toString.bind(x.size, 36)()",
        "x.toString.bind(x.size)(36)",
        "x.toString.bind(...x.sizes)()",
        'x.trim["bind"]("href ")()',
        'x.concat.bind("hr")("ef")',
        'x.concat.bind("hr", "ef").call()',
        'x.concat.bind("hr").bind(null, "ef")()',
        'x.concat?.bind("hr", "ef")?.()',
        "x.trim`a`",
    ],
)
def test_a_method_that_a_wrapper_runs_is_read_like_the_method(key: str) -> None:
    (finding,) = security(f"const v = x[{key}];")
    assert "a key from a string builder" in finding.message


@pytest.mark.parametrize("built", ["String({})", "String({}, 1)", "String.call(null, {})", "String.bind(null)({})"])
@pytest.mark.parametrize("text", ['"con" + "structor"', '["con", "structor"].join``', '["con", "ructor"].join`st`'])
def test_a_text_that_literals_decide_is_read_through_every_form_of_a_call(built: str, text: str) -> None:
    (finding,) = security(f"const v = x[{built.format(text)}];")
    assert "could name a member that leads to code" in finding.message


@pytest.mark.parametrize(
    "key",
    [
        "x.toString.call(x.size)",
        "Math.max.apply(null, x)",
        'x.indexOf.call("abc", name)',
        'x.rank.call(x, "abc")',
        'rank.call("abc", 1)',
        "x.toString.bind(x.size)()",
        "Math.max.bind(null, 1)(x.size)",
        'x.indexOf.bind("abc")(name)',
        'x.rank.bind(x, "abc")()',
        'rank.bind("abc", 1)()',
        "String.call(null, x.id)",
        '["sales", "Pct"].join``',
    ],
)
def test_a_function_that_a_wrapper_runs_may_give_a_key(key: str) -> None:
    assert security(f"const rank = (v) => v;\nconst v = x[{key}];") == []


def test_a_file_whose_names_are_made_from_each_other_too_often_is_refused() -> None:
    """Past the limit the scan reads names without all their texts, so no rule can go by what it finds."""
    pairs = [f'let a{n} = "a"; let b{n} = a{n} + "b"; a{n} = b{n}; x.append(b{n});\n' for n in range(MAX_LOOPS + 1)]
    assert security("".join(pairs[: MAX_LOOPS // 4])) == []
    assert any("made from each other" in finding.message for finding in security("".join(pairs)))


@pytest.mark.parametrize(
    "counting",
    [
        "const k1 = x.length.toString();",
        "let k1 = 0;\nk1 = k1 + 1;\nk1 += 1;",
        "let k0 = 0, k1 = 1;\nk0 = k1;\nk1 = k0 + 2;",
        "for (let k1 = 0; k1 < 3; k1++) x[k1] = 1;\nvar k1 = 0;\nvar k1 = 1;",
        "let k1 = null;\nk1 = name.length;",
        "const k1 = x[name] = x[name] !== undefined ? x[name] : 0;",
        "const k1 = name ? 0 : x.length - 1;",
    ],
)
def test_a_key_that_counts_passes(counting: str) -> None:
    assert security(f"{counting}\nx[k1] = name;\nconst v = x[k1];") == []


@pytest.mark.parametrize(
    ("library", "parameter"),
    [
        ("chartjs", 'k2 = "href"'),
        ("muix", 'k2 = "href"'),
        ("muix", 'k2: string = "href"'),
        ("muix", '{ k2 = "href" }'),
        ("muix", '[k2 = "href"]'),
    ],
)
def test_the_default_of_a_parameter_is_a_value_of_its_name(library: str, parameter: str) -> None:
    put = f"const put = (o, v, {parameter}) => {{ o[k2] = v; }};"
    assert security(put, library)
    assert security(put.replace("href", "width"), library) == []


@pytest.mark.parametrize(
    ("names", "tag"),
    [
        ('const Tag = "object";', "Tag"),
        ('const Tag = "ob" + "ject";', "Tag"),
        ('let Tag = "g";\nTag = "ob" + "ject";', "Tag"),
        ('const Tag = name ? "g" : "object";', "Tag"),
        ('const _tag = ["ob", "ject"].join("");', "_tag"),
        ('const état = "object";', "état"),
        ("", "svg:script"),
    ],
)
def test_a_jsx_tag_is_judged_by_every_text_it_can_be(names: str, tag: str) -> None:
    head = "const name = BarChart.length;\n"
    for element in (f"<{tag} />", f"<{tag}>1</{tag}>"):
        (finding,) = security(f"{head}{names}\nconst e = {element};", "muix")
        assert "an element that runs code, loads a resource" in finding.message, element


@pytest.mark.parametrize(
    "names",
    [
        "const Tag = () => <g />;",
        "const Tag = name ? BarChart : () => <g />;",
        "const Tag = { a: BarChart }[name];",
        "function Tag({ a = 1 }) { return <g>{a}</g>; }",
        "const Tag = `h${name}`;",
        'const Tag = name ? "h1" : "h2";',
    ],
)
def test_a_jsx_tag_is_a_component_or_a_harmless_text(names: str) -> None:
    assert security(f"const name = BarChart.length;\n{names}\nconst e = <Tag />;", "muix") == []


@pytest.mark.parametrize(
    "value",
    [
        'const Tag = [v, "b"].join("");',
        "const Tag = v.toString(36);",
        "const Tag = [v];",
        "let Tag;\n" + "".join(f'Tag = "b{chr(97 + n // 26)}{chr(97 + n % 26)}";\n' for n in range(40)),
    ],
)
@pytest.mark.parametrize(
    ("library", "use"),
    [
        ("d3", "v.append(Tag);"),
        ("d3", 'v.insert(Tag, "g");'),
        ("muix", "return <Tag />;"),
        ("muix", "return v.createElement(Tag);"),
    ],
)
def test_a_tag_that_the_scan_cannot_read_is_refused(library: str, use: str, value: str) -> None:
    (finding,) = security(f"function draw(v) {{\n{value}\n{use}\n}}", library)
    assert "write the tag as a literal" in finding.message


@pytest.mark.parametrize(
    ("library", "body"),
    [
        ("d3", "const put = (v, tag2) => v.append(tag2);"),
        ("d3", "const put = (v, tags) => v.insert(tags[name], tags.before);"),
        ("d3", "const make = () => el;\nx.append(make).append(() => el).insert(function () { return el; });"),
        ("muix", "const Use = ({ Mark }) => <Mark />;"),
        (
            "muix",
            "const marks = { a: () => <g /> };\nconst Use = ({ kind }) => { const Mark = marks[kind]; return <Mark />; };",
        ),
        ("muix", "const Use = (v) => { const Mark = v ? () => <g /> : class {}; return v.createElement(Mark); };"),
        ("chartjs", 'el.append([name, tag].join(", "));'),
    ],
)
def test_a_tag_that_only_the_run_knows_or_a_function_passes(library: str, body: str) -> None:
    """Without D3, `append` and `insert` are the page's own, and a text stays a text there."""
    assert security(body, library) == []


@pytest.mark.parametrize("setter", ["attr", "attrTween", "property"])
def test_a_setters_name_is_decided_in_every_case(setter: str) -> None:
    for names, key in (("", 'x ? "id" : name'), ('let k2 = "id";\nk2 = "r";', "k2"), ("", "x[0]")):
        (finding,) = security(f"{names}\nx.{setter}({key}, name);")
        assert "takes the name it writes as a literal" in finding.message, key
    assert security(f'const k2 = x ? "r" : "width";\nx.{setter}(k2, 1);') == []


@pytest.mark.parametrize(
    ("head", "line"),
    [
        ('let k2 = "a";\n' + "".join(f'k2 = "b{chr(97 + n)}";\n' for n in range(26)), "x[`${{k2}}{n}`];\n"),
        ('let k2 = "a";\n' + "".join(f'k2 = "b{chr(97 + n)}";\n' for n in range(26)), "x[k2 + k2](name);\n"),
        ("let k2;\n", "k2 = 'a{n}' + k2;\nx[k2];\n"),
        ("const k0 = 'a';\n", "const k{m} = k{n} + k{n};\nx[k{m}];\n"),
        ("let k2;\n", "let k{m}0 = k2;\nk2 = k{m}0;\nx[k{m}0];\n"),
        (f"const k2 = '{'a' * 5000}';\n", "x[k2 + name];\n"),
        ("x[" + "name + 'a' + " * 3500 + "name];\n", "x[name];\n"),
    ],
)
def test_keys_that_repeat_names_take_no_time(head: str, line: str) -> None:
    """A file of the largest size. Each value is read once, and one with too many texts isn't put together."""
    body, number = head, 0
    while len(HEAD + body) < MAX_CODE_CHARS - 100:
        body, number = body + line.format(n=number, m=number + 1), number + 1
    with cpu_seconds_under(3):
        findings = security(body)
    assert "size" not in {finding.rule for finding in findings}


def test_the_number_of_passes_over_the_file_is_fixed(monkeypatch: pytest.MonkeyPatch) -> None:
    passes: Counter[int] = Counter()

    def counted(node: Node) -> Iterator[Node]:
        passes[names] += 1
        return walk(node)

    monkeypatch.setattr("agents.anyplot.code.profiles.javascript.validate.walk", counted)
    for names in (1, 3):
        body = "".join(f'let k{i} = "a";\nfunction f{i}() {{}}\nx[k{i}];\nsetTimeout(f{i}, 0);\n' for i in range(names))
        assert security(body) == []

    assert passes[1] == passes[3] > 0


def test_the_values_of_a_name_are_judged_once(monkeypatch: pytest.MonkeyPatch) -> None:
    judged: Counter[int] = Counter()

    def counted(parts: list[str | None], names: frozenset[str]) -> bool:
        judged[uses] += 1
        return could_spell(parts, names)

    monkeypatch.setattr("agents.anyplot.code.profiles.javascript.validate.could_spell", counted)
    for uses in (1, 3):
        assert security("x[key];\n" * uses) == []

    assert judged[1] == judged[3] > 0


def test_two_names_spelled_alike_keep_their_own_values() -> None:
    inner = 'function g(k2) { k2 = "con" + "structor"; return x[k2]; }\ng("a");'
    outer = 'let k2 = "a";\nk2 = "b";\nconst v = x[k2];'

    findings = security(f"{outer}\n{inner}")

    assert [(finding.rule, finding.line) for finding in findings] == [("banned-name", HEAD.count("\n") + 4)]


@pytest.mark.parametrize(
    ("write", "refused"),
    [
        ("", False),
        ("draw = name;", True),
        ("(draw) = name;", True),
        ("draw += name;", True),
        ("draw++;", True),
        ("var draw = name;", True),
        ("[draw] = [name];", True),
        ("function g(draw) { draw = name; }", False),
        ("x.draw = name;", False),
    ],
)
def test_a_timer_takes_a_declared_function_that_nothing_writes(write: str, refused: bool) -> None:
    findings = security(
        f"function draw() {{}}\nfunction tick() {{}}\n{write}\nsetTimeout(tick, 0);\nsetTimeout(draw, 0);"
    )

    last = HEAD.count("\n") + 5
    assert [(finding.rule, finding.line) for finding in findings] == ([("banned-call", last)] if refused else [])


@pytest.mark.parametrize(
    ("parts", "pattern"),
    [
        (["a.b"], r"a\.b"),
        ([None, "ref"], "(?s:.*)ref"),
        ([None, "", None, "ref", None], "(?s:.*)ref(?s:.*)"),
        (["on", None, "x", None], "on(?s:.*)x(?s:.*)"),
    ],
)
def test_a_key_pattern_is_written_in_its_shortest_form(parts: list[str | None], pattern: str) -> None:
    assert key_pattern(parts) == pattern


def test_a_key_with_unknown_parts_could_spell_a_name() -> None:
    names = frozenset({"href", "constructor"})

    assert could_spell([None, "ref"], names)
    assert could_spell(["con", None, "tor"], names)
    assert could_spell(["href"], names)
    assert not could_spell(["ref", None], names)
    assert not could_spell([".", None], names)


@pytest.mark.parametrize(
    ("statements", "line"),
    [
        ("const t = window.ANYPLOT_TOKENS;\nconst a = 1;", None),
        ("const t = window.ANYPLOT_TOKENS; // the theme", None),
        ("const t = window.ANYPLOT_TOKENS; const a = 1;", 2),
        ("const a = 1; const t = window.ANYPLOT_TOKENS;", 2),
        ("const a = [\n  1,\n]; const t = window.ANYPLOT_TOKENS;", 2),
        ("const t = window.ANYPLOT_TOKENS; { const a = 1; }", 2),
        ("const b = 2;\nconst t = window.ANYPLOT_TOKENS; if (b) {\n  b;\n}", 3),
        ("const data = loadUserData(); const a = 1;", 2),
    ],
)
def test_a_protected_statement_shares_no_line(statements: str, line: int | None) -> None:
    """The finding names the first line of the statement next to the protected one."""
    findings = validate_security(f"//# anyplot-orientation: landscape\n{statements}\n")

    assert [(finding.rule, finding.line) for finding in findings] == (
        [("banned-statement", line)] if line is not None else []
    )


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("const a = 1;\n", "no //# anyplot-orientation directive; keep the one the code had"),
        (
            "//# anyplot-orientation: landscape\n//# anyplot-orientation: square\n",
            "more than one orientation directive; keep the first one alone",
        ),
    ],
)
def test_one_directive(code: str, message: str) -> None:
    assert [finding.message for finding in validate_security(code)] == [message]


def test_size_encoding_and_syntax_are_findings() -> None:
    assert rules(validate_security("x" * 200_001)) == {"size"}
    assert rules(validate_security("const a = (;\n")) == {"syntax"}
    assert rules(validate_security("const a = '\udcff';\n")) == {"encoding"}


def test_messages_never_echo_string_contents() -> None:
    findings = security('fetch("SECRET-CELL-VALUE")')

    assert not any("SECRET" in finding.message for finding in findings)


# --- ADAPTATION ------------------------------------------------------------------------


def adaptation(body: str, palette: list[str] | None = None, library: str = "chartjs") -> list[Finding]:
    code = JS_WORKING.replace("const data = loadUserData();\n", "const data = loadUserData();\n" + body + "\n")
    if library == "muix":
        code = MUIX_WORKING.replace("const data = loadUserData();\n", "const data = loadUserData();\n" + body + "\n")
    return validate_adaptation(code, original_palette=palette or [], library=library)


@pytest.mark.parametrize(
    ("body", "rule"),
    [
        ("const more = loadUserData();", "placeholder-use"),
        ("const g = loadUserData;", "placeholder-use"),
        ("const n = d3.randomNormal(0, 1)();", "rng"),
        ("const e = d3.randomExponential(1)();", "rng"),
        ("const v = [" + ", ".join(str(index) for index in range(21)) + "];", "literal-data"),
        ("const m = [[1, 2, 3, 4, 5, 6, 7], [1, 2, 3, 4, 5, 6, 7], [1, 2, 3, 4, 5, 6, 7]];", "literal-data"),
        ('const IMPRINT_PALETTE = ["#C475FD", "#009E73"];', "palette-prefix"),
        ('const IMPRINT_PALETTE = ["#009E73", "#FF00FF"];', "palette-prefix"),
        ("const IMPRINT = t.palette;", "palette-prefix"),
        ('const IMPRINT = ["#009E73"];\nIMPRINT.push("#C475FD");', "palette-prefix"),
    ],
)
def test_adaptation_findings(body: str, rule: str) -> None:
    assert rule in rules(adaptation(body)), adaptation(body)


@pytest.mark.parametrize(
    "body",
    [
        "const jitter = Math.random() * 0.1;",
        "const u = d3.randomUniform(0, 1)();",
        "const shuffled = d3.shuffle(data.slice());",
        'const IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3"];',
        "const ticks = [0, 25, 50, 75, 100];",
    ],
)
def test_adaptation_admits(body: str) -> None:
    assert adaptation(body) == []


def test_the_placeholder_count() -> None:
    twice = JS_WORKING.replace("const data = loadUserData();", "const data = loadUserData();\nconst data2 = 1;")
    none = JS_WORKING.replace("const data = loadUserData();", "const data = [];")

    assert rules(validate_adaptation(twice, original_palette=[])) == set()
    assert rules(validate_adaptation(none, original_palette=[])) == {"placeholder-count"}


@pytest.mark.parametrize(
    ("line", "message"),
    [
        (
            'import { ChartContainer } from "@mui/x-charts/ChartContainer";',
            "the module '@mui/x-charts/ChartContainer' is not in the image's MUI X; import from a module it exports",
        ),
        (
            'import { ChartContainer } from "@mui/x-charts";',
            "'ChartContainer' is not exported by MUI X 9; use ChartsContainer from @mui/x-charts/ChartsContainer",
        ),
    ],
)
def test_a_muix_7_import_is_an_adaptation_finding_not_a_security_one(line: str, message: str) -> None:
    code = MUIX_WORKING.replace(
        'import Typography from "@mui/material/Typography";',
        f'import Typography from "@mui/material/Typography";\n{line}',
    )

    assert validate_security(code, library="muix") == []
    findings = validate_adaptation(code, original_palette=[], library="muix")
    assert [(finding.rule, finding.message) for finding in findings] == [("unavailable-import", message)]


KNOWN_FINDINGS: dict[str, frozenset[str]] = {
    **{
        f"qrcode-basic/{library}": frozenset({"url-literal"})
        for library in ("chartjs", "d3", "echarts", "highcharts", "muix")
    },
    "line-parametric/chartjs": frozenset({"string-length"}),
    "flowmap-origin-destination/muix": frozenset({"string-length"}),
}
"""The catalogue files the SECURITY profile flags, each for a real reason (8 files on 2026-10-30): qrcode-basic
encodes the URL https://anyplot.ai in all five libraries (`url-literal`); line-parametric's Chart.js legend is a
683-character HTML string and the MUI X flowmap-origin-destination, a map spec, writes coastlines as strings past 200
characters (`string-length`). A regeneration may take a file off the list; a file on it for another rule, or one
not on it, is a false refusal until shown otherwise."""
URL_STRING = re.compile(r"""["'`](?:https?|ftp|wss?)://(?!www\.w3\.org/)""")
"""A string that starts with a URL, the SVG, XLink and XHTML namespace URIs of `www.w3.org` excepted."""
LONG_STRING = re.compile(rf'"[^"\\\n]{{{MAX_STRING_CHARS + 1},}}"|\'[^\'\\\n]{{{MAX_STRING_CHARS + 1},}}\'')
"""A quoted string without escapes that is longer than the limit."""
COMMENT_LINE = re.compile(r"^\s*//.*$", re.MULTILINE)
"""A line that is only a comment (`// Pre-computed QR matrix for "https://anyplot.ai"`): no string of the code."""


def test_catalogue_corpus() -> None:
    """The SECURITY profile over every normalised catalogue file: no file is flagged that `KNOWN_FINDINGS` does not
    name, or for a rule it does not name; and the text decides the rest, so the profile still finds what is there:
    each URL string is a `url-literal` finding, each quoted string past `MAX_STRING_CHARS` characters a
    `string-length` one (a template's length, with its substitutions, is left to the validator). The MUI X 9 pass
    rewrites flagged files on purpose, so the test holds these rules, not the list of a day; the refused snippets
    above keep each rule's reach when no catalogue file needs it any more. No file takes a second."""
    for path in JS_CATALOGUE_FILES:
        library = js_library(path)
        name = f"{path.parts[-4]}/{library}"
        normalised = normalise(path.read_text(encoding="utf-8"), library=library)
        with cpu_seconds_under(1):
            found = validate_security(normalised, library=library)
        findings = Counter(finding.rule for finding in found)
        assert set(findings) <= KNOWN_FINDINGS.get(name, frozenset()), (name, findings)
        code = COMMENT_LINE.sub("", normalised)
        assert findings["url-literal"] >= len(URL_STRING.findall(code)), name
        assert findings["string-length"] >= len(LONG_STRING.findall(code)), name


def test_the_catalogues_free_names_are_all_admitted() -> None:
    """Every name the catalogue reads from the page is in `GLOBALS` or a library's own global (a closed world)."""
    counts: Counter[str] = Counter()
    for path in JS_CATALOGUE_FILES:
        library = js_library(path)
        for finding in validate_security(path.read_text(encoding="utf-8"), library=library):
            counts[finding.rule] += "neither bound by the code" in finding.message
    assert counts.get("banned-name", 0) == 0
