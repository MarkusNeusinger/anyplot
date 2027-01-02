"""The JavaScript validator refuses code that makes a browser open an address.

A plot draws its table and needs no address, so the code check refuses each form below before a page exists. The
page's own policy is a second wall behind it, which `tests/unit/automation/test_js_render_sandbox.py` measures.

The address comes from the table in every form, so a form is refused for what it does, not for an address in the code.
"""

import pytest

from agents.anyplot.code.profiles.javascript.validate import validate_security


HEAD = (
    "//# anyplot-orientation: landscape\n"
    "const data = loadUserData();\n"
    "const target = data[0].a;\n"
    'const svg = d3.select("#container").append("svg");\n'
)

ACCEPTED = (
    'svg.append("circle").attr("r", data.length);',
    'const e = document.createElement("div"); e.textContent = target; document.getElementById("container").append(e);',
)
"""Plain drawing and text with the same head, so a refusal below is never the head's."""

REFUSED = (
    'const l = document.createElement("link"); l.rel = "prerender"; l.href = target; document.head.appendChild(l);',
    'd3.select("head").append("link").attr("rel", "prerender").attr("href", target);',
    'd3.select("head").append("li" + "nk").attr("re" + "l", "prerender").attr("hr" + "ef", target);',
    'd3.select("head").append("link").attr("rel", "dns-prefetch").attr("href", target);',
    'const f = document.createElement("iframe"); f.src = target; document.body.append(f);',
    'const f = document.createElement("iframe"); f.srcdoc = "<li" + "nk rel=prerender href=" + target + ">";'
    " document.body.append(f);",
    "location.href = target;",
    "window.open(target);",
    'const a = document.createElement("a"); a.href = target; a.click();',
    'const a = d3.select("body").append("a").attr("href", target).node(); a.click();',
    'const m = document.createElement("meta"); m.httpEquiv = "refresh"; m.content = "0;url=" + target;'
    " document.head.append(m);",
    'd3.select("head").append("meta").attr("http-equiv", "refresh").attr("content", "0;url=" + target);',
    'document.body.innerHTML = "<link rel=prerender href=" + target + ">";',
    'd3.select("body").html("<link rel=prerender href=" + target + ">");',
    'fetch(target, { keepalive: true, method: "POST", body: target });',
    'const f = document.createElement("form"); f.action = target; f.submit();',
    'svg.append("a").attr("xlink:href", target);',
    'svg.append("image").attr("href", target);',
    'const s = document.createElement("script"); s.type = "speculationrules";'
    " s.textContent = JSON.stringify({ prerender: [{ urls: [target] }] }); document.head.append(s);",
)


@pytest.mark.parametrize("body", ACCEPTED, ids=[f"accepted-{number}" for number in range(1, len(ACCEPTED) + 1)])
def test_plain_drawing_with_the_same_head_passes(body: str) -> None:
    assert validate_security(f"{HEAD}{body}\n", library="d3") == []


@pytest.mark.parametrize("body", REFUSED, ids=[f"form-{number}" for number in range(1, len(REFUSED) + 1)])
def test_code_that_opens_an_address_is_refused(body: str) -> None:
    assert validate_security(f"{HEAD}{body}\n", library="d3") != []
