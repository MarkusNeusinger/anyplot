"""What a JavaScript snippet may take from its library (`profiles/javascript/validate.py`, "The page's objects").

An export that hands out the page's window or document, or that loads a URL, is refused by its name. The tables of those
names (`LIBRARY_DENIED`, `MODULE_DENIED`) come from a run of every export of the packages in `package-lock.json`, and the
first test repeats it (`export_survey.mjs`): a package update that adds such an export fails here until it is refused.
It needs Node, the lock's `node_modules` and Playwright's browser, which CI's test job has.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from agents.anyplot.code.profiles.javascript.allowlist import specifiers
from agents.anyplot.code.profiles.javascript.regions import LIBRARY_GLOBALS
from agents.anyplot.code.profiles.javascript.validate import (
    CALL_CHECKED,
    DENIED_MEMBERS,
    DENIED_NAMES,
    LIBRARY_DENIED,
    MODULE_DENIED,
    NAVIGATION_METHODS,
    PAGE_FUNCTIONS,
    validate_security,
)
from tests.libraries import skip_or_fail_js_runtime

from .conftest import REPO_ROOT


SURVEY = Path(__file__).with_name("export_survey.mjs")
NODE_MODULES = Path(os.environ.get("ANYPLOT_NODE_MODULES", REPO_ROOT / "node_modules"))
BUNDLES = {
    "Chart": "chart.js/dist/chart.umd.js",
    "d3": "d3/dist/d3.min.js",
    "echarts": "echarts/dist/echarts.min.js",
    "Highcharts": "highcharts/highcharts.js",
}
"""The scripts that the render harness puts into the page (`automation/js-render/render.mjs`), by their global."""
LIBRARIES = {name: library for library, name in LIBRARY_GLOBALS.items() if name is not None}


def findings(body: str, library: str, imports: str = "") -> list[str]:
    """The messages for `body`, in a function whose parameters stand for values the run decides."""
    head = f"//# anyplot-orientation: landscape\n{imports}\n"
    code = f"{head}function draw(el, value, name, text, row) {{\n  {body}\n}}\n"
    return [finding.message for finding in validate_security(code, library=library)]


def uses(owner: str, members: list[str]) -> list[list[str]]:
    """The findings of each way to take `members` from a library's global or from a module."""
    dotted = ".".join(members)
    if owner in LIBRARIES:
        taken = f"const {{ {members[0]}: own }} = {owner};"
        return [findings(body, LIBRARIES[owner]) for body in (f"return {owner}.{dotted};", taken)]
    named = f'import {{ {members[0]} as own }} from "{owner}";'
    return [
        findings("", "muix", named),
        findings(f"return lib.{dotted};", "muix", f'import * as lib from "{owner}";'),
        findings(f"const {{ {members[0]}: own }} = lib;", "muix", f'import lib from "{owner}";'),
    ]


def test_every_export_that_hands_out_the_page_or_loads_a_url_is_refused() -> None:
    node = shutil.which("node")
    if node is None or not (NODE_MODULES / "playwright").is_dir():
        skip_or_fail_js_runtime("needs node on PATH and the lock's node_modules (ANYPLOT_NODE_MODULES)")
    request = json.dumps({"globals": BUNDLES, "modules": sorted(specifiers())})
    done = subprocess.run(
        [node, str(SURVEY), str(NODE_MODULES), request], capture_output=True, text=True, timeout=240, check=False
    )
    if done.returncode != 0:
        skip_or_fail_js_runtime(f"the survey of the packages did not run here: {done.stderr.strip()[-300:]}")
    survey = json.loads(done.stdout.splitlines()[-1])

    assert survey["called"] > 2_000
    assert {name for name in survey["failed"] if "Pigment" not in name} <= {
        "react-dom/server.bun",
        "react-dom/server.node",
        "react-dom/static.node",
    }
    found = {(owner, *members) for (owner, *members), what in survey["found"] if what != "again"}
    assert {("d3", "json"), ("d3", "window"), ("Highcharts", "doc"), ("react-dom", "preload")} <= found
    owners = {owner for owner, *_ in found}
    again = {(owner, *members) for (owner, *members), what in survey["found"] if what == "again" and owner in owners}
    passing = [(owner, *members) for owner, *members in sorted(found | again) if not all(uses(owner, members))]
    assert passing == []


@pytest.mark.parametrize(
    ("owner", "member"),
    [(owner, member) for table in (LIBRARY_DENIED, MODULE_DENIED) for owner in table for member in table[owner]],
)
def test_a_member_of_the_tables_is_refused_in_every_way_to_take_it(owner: str, member: str) -> None:
    assert all(uses(owner, [member]))


@pytest.mark.parametrize(
    ("owner", "member"),
    [("d3", "scaleLinear"), ("Highcharts", "chart"), ("react-dom", "createPortal"), ("@mui/material", "Box")],
)
def test_the_other_members_pass(owner: str, member: str) -> None:
    assert not any(uses(owner, [member]))


@pytest.mark.parametrize(
    "body",
    [
        "const other = d3;",
        "const library = { d3 };",
        "const { ...all } = d3;",
        "return d3[name];",
        "return Object.keys(d3);",
        "let own;\n  ({ json: own } = d3);",
        "const { json = value } = d3;",
        "const { [name]: own } = d3;",
        "const { [`scale${name}`]: own = value } = d3;",
        "let own;\n  ({ [name]: own } = d3);",
        "return ({ [name]: own } = d3) => own;",
    ],
)
def test_a_library_has_one_name_and_its_members_are_named(body: str) -> None:
    assert findings(body, "d3")


def test_a_written_key_takes_from_a_library_what_the_name_takes() -> None:
    for names, key in written_keys("json"):
        assert findings(f"{names} d3[{key}](text);", "d3"), (names, key)
    for names, key in written_keys("scaleLinear"):
        assert findings(f"{names} d3[{key}]();", "d3") == [], (names, key)
    for names, key in written_keys("window"):
        assert findings(f"{names} const {{ [{key}]: own }} = d3;", "d3"), (names, key)
        assert findings(f"{names} const {{ [{key}]: own }} = row;", "d3") == [], (names, key)
        assert findings(f"{names} const {{ [{key}]: own }} = Chart;", "chartjs") == [], (names, key)
    for names, key in written_keys("scaleLinear"):
        assert findings(f"{names} const {{ [{key}]: own = value }} = d3;", "d3") == [], (names, key)
    assert findings("const { [name]: own } = row;", "d3") == []


def test_a_key_that_code_computes_is_answered_with_a_table() -> None:
    table = "{ a: d3.interpolateViridis, b: d3.interpolatePlasma }[name]"
    for key in ("name", "`interpolate${name}`"):
        (message,) = findings(f"return d3[{key}];", "d3")
        assert "{ a: d3.nameA, b: d3.nameB }[key]" in message
    assert findings(f"return {table};", "d3") == []


@pytest.mark.parametrize(("library", "name"), [("d3", "d3"), ("highcharts", "Highcharts")])
def test_a_library_may_be_tested_for(library: str, name: str) -> None:
    assert findings(f'if (typeof {name} === "undefined") return null;', library) == []
    assert findings(f"return typeof ({name});", library) == []
    assert findings(f"return !{name};", library)


def test_a_call_of_the_window_is_answered_with_another_name() -> None:
    (message,) = findings("const panel = { open: () => name };\n  return panel.open();", "chartjs")
    assert "give a function of your own another name" in message


def test_a_library_without_such_members_is_a_value() -> None:
    assert findings("text(Chart);", "chartjs") == []
    button = 'import Button from "@mui/material/Button";\nimport { Box } from "@mui/material";'
    assert findings("text(Button, Box);", "muix", button) == []
    assert findings("return <lib.Box><lib.Chip /></lib.Box>;", "muix", 'import * as lib from "@mui/material";') == []


def test_typescripts_import_alias_is_no_way_to_take_a_member() -> None:
    code = '//# anyplot-orientation: landscape\nimport * as lib from "react";\nimport own = lib.version;\n'
    assert "banned-import" in {finding.rule for finding in validate_security(code, library="muix")}


@pytest.mark.parametrize("name", sorted(PAGE_FUNCTIONS))
def test_a_function_of_the_window_is_called_on_no_value_and_a_field_of_that_name_is_read(name: str) -> None:
    assert name in DENIED_NAMES
    for body in (f"value.{name}(text);", f"new value.{name}(text);", f'value["{name}"](text);', f"value?.{name}?.();"):
        assert findings(body, "chartjs"), body
    assert findings(f"return [row.{name}, row.{name} - value];", "chartjs") == []


def test_a_function_of_the_window_is_called_under_no_name_of_the_file() -> None:
    for names in ("const { open } = value;", "const open = value.open;", "let open;\n  open = value.open;"):
        assert findings(f"{names} open(text);", "chartjs"), names
        assert findings(f"{names} text(open);", "chartjs") == [], names


def written_keys(name: str) -> list[tuple[str, str]]:
    """The ways to write `name` as a key that literals decide, each with the declarations it needs."""
    head, tail = name[:3], name[3:]
    codes = ", ".join(str(ord(letter) + 65536) for letter in name)
    others = "".join(f"const key{number} = key{number - 1}; " for number in range(1, 61))
    return [
        (f'const key = "{head}" + "{tail}";', 'key + ""'),
        (f'const key0 = "{name}"; {others}', "key60"),
        ("", f'`${{["{head}", "{tail}"].join("")}}`'),
        ("", f'String("{name}")'),
        ("", f"String.fromCharCode({codes})"),
        ("", f'"{head}" + "{tail}"'),
        (f'const key = "{name}";', "key"),
        (f'const first = "{name}"; const key = first;', "key"),
        (f'const first = "{head}"; const last = "{tail}";', "first + last"),
        (f'const first = "{head}";', f"`${{first}}{tail}`"),
        (f'const first = "{head}";', f'[first, "{tail}"].join("")'),
        ("", f'`${{"{head}" + "{tail}"}}`'),
        (f'const last = "{tail}";', f'`${{`{head}${{"" + last}}`}}`'),
    ]


@pytest.mark.parametrize("wrap", ["`${%s}`", '[%s].join("")'])
def test_a_key_nested_too_deeply_to_follow_is_refused(wrap: str) -> None:
    key = '"op" + "en"'
    for level in range(1, 3001):
        key = wrap % key
        if level in (30, 3000):
            assert findings(f"value[{key}](text);", "chartjs"), level


@pytest.mark.parametrize("name", sorted(CALL_CHECKED - NAVIGATION_METHODS))
def test_a_written_key_calls_what_the_name_calls(name: str) -> None:
    for names, key in written_keys(name):
        assert findings(f"{names} value[{key}](text);", "chartjs"), (names, key)
        assert findings(f"{names} return [row[{key}], row[{key}] - value];", "chartjs") == [], (names, key)


@pytest.mark.parametrize("name", sorted(DENIED_MEMBERS))
def test_a_written_key_reads_no_member_that_the_name_may_not(name: str) -> None:
    for names, key in written_keys(name):
        assert findings(f"{names} return value[{key}];", "chartjs"), (names, key)
        assert findings(f"{names} const {{ [{key}]: part }} = value;", "chartjs"), (names, key)


@pytest.mark.parametrize("name", ["assign", "reload", "navigate", "replace"])
def test_a_written_key_navigates_no_value(name: str) -> None:
    for names, key in written_keys(name):
        assert findings(f"{names} value[{key}](text);", "chartjs"), (names, key)
    for names, key in written_keys("location"):
        assert findings(f"{names} value[{key}].{name}(text, 0);", "chartjs"), (names, key)
        assert findings(f"{names} value[{key}].hash = text;", "chartjs"), (names, key)
        assert findings(f"{names} return row[{key}].toUpperCase();", "chartjs") == [], (names, key)


def test_a_code_point_is_read_as_the_engine_reads_it() -> None:
    """`fromCharCode` takes 16 bits of a number and `fromCodePoint` all of them, so the second one's text is another."""
    codes = ", ".join(str(ord(letter) + 65536) for letter in "location")
    assert findings(f"value[String.fromCharCode({codes})].replace(text, 0);", "chartjs")
    assert findings(f"return value[String.fromCodePoint({codes})].replace(text, 0);", "chartjs") == []


@pytest.mark.parametrize(
    "called",
    [
        "row[name](text);",
        "value.view[name](text);",
        'row["draw_" + name](text);',
        "const own = row;\n  own[name](text);",
        "let own = { a: text };\n  own = value;\n  own[name](text);",
        'let key = "a";\n  key = "b";\n  row[key](text);',
        'row[name ? "moveTo" : text](0, 1);',
        *(f'row[name ? "moveTo" : "{member}"](0, 1);' for member in ("open", "assign", "attr", "append", "call")),
    ],
)
def test_a_key_that_only_the_run_knows_calls_no_function_of_a_value(called: str) -> None:
    (message,) = findings(called, "chartjs")
    assert "const own = { a: ..., b: ... }; own[key](...)" in message


@pytest.mark.parametrize(
    "called",
    [
        "const own = { a: text, b: el };\n  own[name](row);",
        "const own = [text, el];\n  own[name % 2](row);",
        "({ a: text, b: el })[name](row);",
        "const own = row.map((v) => () => v);\n  own[name](text);",
        "const own = Object.fromEntries(row);\n  own[name](text);",
        'const shapes = { dot: text };\n  const kind = "dot";\n  shapes[kind](row);',
        'row[name ? "lineTo" : "moveTo"](0, 1);',
        'return [row[name], row["draw_" + name], row[`s${name}`], row[name + "_open"]];',
    ],
)
def test_it_calls_what_the_file_made_and_reads_every_field(called: str) -> None:
    assert findings(called, "chartjs") == []


@pytest.mark.parametrize("name", sorted(CALL_CHECKED | {"attr", "setAttribute", "append", "createElement"}))
def test_a_function_with_a_rule_is_called_by_its_name_in_place(name: str) -> None:
    """Its rule goes by the name and the arguments of the call, which another way to call it would hide."""
    for call in (
        f"value.{name}.call(value, text, text);",
        f"value.{name}.apply(value, [text, text]);",
        f"text(value.{name}.bind(value, text, text));",
        f"value.{name}.call.call(value.{name}, value, text, text);",
        f'value.{name}["ca" + "ll"](value, text, text);',
        f'value["{name}"].call(value, text, text);',
        f"(0, value.{name})(text, text);",
        f"(name ? value.{name} : text)(text, text);",
        f"(value.{name} || text).call(value, text, text);",
    ):
        assert any("called by its name in place" in message for message in findings(call, "chartjs")), call


@pytest.mark.parametrize(
    "body",
    [
        "el.append(name).call(text).call((axis) => axis.remove());",
        "const layer = el.append(name);\n  layer.call(text);",
        "return row.labels.generateLabels.call(text, row);",
        "return Math.max.apply(null, row);",
        "(name > 0 ? row.up : row.down)(text);",
        "const own = { a: text };\n  (own[name] ?? ((v) => v))(row);",
        "(() => text(name))();",
        "return [row.call, row.apply, row.bind - 1];",
    ],
)
def test_a_function_without_a_rule_is_called_in_other_ways_too(body: str) -> None:
    assert findings(body, "chartjs") == []


@pytest.mark.parametrize("name", ["Object", "String"])
def test_an_object_whose_functions_have_rules_keeps_its_name(name: str) -> None:
    for body in (
        f"const {name} = value.location;",
        f"const {{ {name} }} = value;",
        f"row.map(({name}) => {name}.assign(text));",
        f"function {name}() {{}}",
        f"class {name} {{}}",
        f"try {{ text(); }} catch ({name}) {{ el(); }}",
    ):
        assert any("give yours another name" in message for message in findings(body, "chartjs")), body


@pytest.mark.parametrize("call", ["assign(text)", "replace(text)", "reload()", "navigate(text)"])
def test_no_value_navigates(call: str) -> None:
    assert findings(f"value.{call};", "chartjs")


@pytest.mark.parametrize(
    "body",
    [
        "value.location = text;",
        "value.location.hash = text;",
        "value?.view.location[name] = text;",
        "(value.location.host) = text;",
        "value.location.port += text;",
        "delete value.location.port;",
        "[value.location] = [text];",
        "({ name: value.location.host } = row);",
        "({ name: value.location.host = text } = row);",
        "[...value.location.host] = text;",
        "for (value.location.host of [text]) el.append(name);",
        "Object.assign(value.location, row);",
        "value.location.replace(text, 0);",
        "value.location?.replace(...text);",
        'value["location"]["replace"](text, name);',
        "value.location.replace();",
        'value.location.replace("next", 0);',
        'value.location.replace(/_/g, " ");',
        'value.location["rep" + name](text, 0);',
        "value.location[name](text, 0);",
        "value.location?.[name](text);",
    ],
)
def test_a_location_is_not_written_and_nothing_replaces_it(body: str) -> None:
    assert findings(body, "chartjs")


def test_a_location_of_the_data_becomes_a_text_before_it_is_changed() -> None:
    (message,) = findings('return row.location.replace(/_/g, " ");', "chartjs")
    assert 'String(d.location).replace(/_/g, " ")' in message


@pytest.mark.parametrize(
    "body",
    [
        "return [row.location, row.location.x, row.location.length];",
        "return row.location.toUpperCase().slice(0, 3);",
        'return String(row.location).replace(/_/g, " ");',
        'return `${row.location}`.replace("_", text);',
        'return row.location.replaceAll("_", " ");',
        "return row.location[name];",
        "return [row].sort((a, b) => a.location.localeCompare(b.location));",
        "const { location, size = row.location.size } = row;\n  return [location.x, size];",
        "const place = { ...row.location, x: 1 };\n  place.x += 1;",
        "return Object.assign({}, row.location, { x: 1 });",
    ],
)
def test_a_data_field_named_location_is_read(body: str) -> None:
    assert findings(body, "chartjs") == []


@pytest.mark.parametrize("target", ["(el.src)", "[el.src]", "({ name: el.href } = row), [el.href]", "[el.src = text]"])
def test_a_url_is_written_by_no_other_form_of_an_assignment(target: str) -> None:
    assert findings(f"{target} = [text];", "chartjs")


def test_a_drawn_url_is_written_in_parentheses_too() -> None:
    assert findings("(el.src) = el.toDataURL();", "chartjs") == []


@pytest.mark.parametrize("member", ["getRootNode", "composedPath", "ownerWindow", "ownerDocument"])
def test_a_member_that_leads_to_the_page_is_refused_on_any_value(member: str) -> None:
    for body in (f"return value.{member};", f"const {{ {member} }} = value;", f'const key = "{member}";'):
        assert findings(body, "chartjs"), body


@pytest.mark.parametrize(
    "body",
    [
        "Object.assign({}, row);",
        'return text.replace("a", "b");',
        "return row.location === name;",
        "return [row.view, row.window, row.win, row.doc, row.preload];",
        "const { open, close, preload, window: span } = row;",
        'el.addEventListener("click", (event) => text(event.target.value));',
        "setTimeout(() => text(name), 10);",
    ],
)
def test_data_fields_events_and_text_pass(body: str) -> None:
    assert findings(body, "chartjs") == []


@pytest.mark.parametrize("name", ["setTimeout", "setInterval"])
def test_a_timer_takes_a_function_on_any_value(name: str) -> None:
    assert findings(f"value.{name}(text, 1);", "chartjs")
    assert findings(f"value.{name}(() => text(name), 1);", "chartjs") == []


@pytest.mark.parametrize("name", ["setTimeout", "setInterval"])
def test_a_timer_is_called_and_no_value(name: str) -> None:
    for body in (f"const later = {name};", f"row.forEach({name});", f"{name}.call(null, text, 1);"):
        assert any("is only ever called" in message for message in findings(body, "chartjs")), body
    assert findings(f"({name})(() => text(name), 1);", "chartjs") == []


@pytest.mark.parametrize("name", ["src", "href", "srcdoc", "innerHTML", "outerHTML", "onclick", "location"])
def test_d3_sets_no_url_and_no_markup_as_a_property(name: str) -> None:
    assert findings(f'd3.select(el).property("{name}", value);', "d3")
    assert findings(f'd3.select(el).property(name ? "{name}" : "id", value);', "d3")


def test_d3_sets_other_properties_by_a_written_name() -> None:
    for name in ("checked", "value", "disabled", "textContent"):
        assert findings(f'd3.select(el).property("{name}", value);', "d3") == []
    assert findings('return d3.select(el).property("value");', "d3") == []
    assert findings('d3.select(el).property("src", el.toDataURL());', "d3") == []
    assert findings("d3.select(el).property(name, value);", "d3") == ["property takes the name it writes as a literal"]


def test_a_transition_sets_no_url_either() -> None:
    assert findings('d3.select(el).transition().attrTween("href", value);', "d3")
    assert findings('d3.select(el).transition().attrTween("d", value);', "d3") == []
