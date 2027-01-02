"""Two-profile validator of the JavaScript code profile (Chart.js, D3, ECharts, Highcharts, MUI X), over tree-sitter.

The JavaScript counterpart of `profiles/julia/validate.py`, with the same `Finding` and,
where a rule has a Python, R or Julia twin, the same rule id. `validate_security` runs on
the normalised catalogue original (eligibility) and on every adapted working form;
`validate_adaptation` on adapted code only. Both take the library, which picks the grammar
(`tsx` for MUI X) and the one library global the page defines. Both return an empty list
for valid code and never raise: oversize code, text that is not UTF-8 and code tree-sitter
cannot read are findings.

**Threat model.** The rules are hygiene, not the boundary (second opinions of 2026-10-24
and 2026-10-30, `agentic/specs/261024-agent-all-libraries.md`): the snippet runs in a
Chromium page under the harness's sandbox mode (every request aborted, every WebSocket
closed, no popup, a content security policy with `default-src 'none'`, WebRTC without a
route, `agents/renderer`'s gVisor sandbox with no network and a read-only root, JS-2), and
MUI X's imports are closed by the bundle step's allowlist. This list keeps the exported
`plot.js`, which a user opens in a browser of their own, free of the model's accidental
network, storage and frame access and of code built from strings, and it makes the
adapter's output boring. The rules refuse by shape, as Julia's do, and the named bypasses
of the design passes are tests.

SECURITY rules (rule ids in parentheses):

* **Free names** (`banned-name`): a name the file does not bind around it
  (`treesitter.js_references`, with the scopes of `var`, `let`, `const`, functions,
  classes, parameters and imports) must be one of `GLOBALS`: the ECMAScript built-ins that
  compute (`Math`, `Date`, `Array`, `Intl`, the typed arrays, ...), the page's `window`
  and `document`, the animation and timer functions, and the file's own library global
  (`Chart`, `d3`, `echarts`, `Highcharts`; MUI X imports its names). A closed world: the
  catalogue's 1,617 files read 33 such names (2026-10-30). Everything else is refused,
  read or written, with the reason of `DENIED_NAMES` where it has one (`fetch`,
  `XMLHttpRequest`, `WebSocket`, `EventSource`, `Worker`, `navigator`, `localStorage`,
  `postMessage`, `eval`, `Function`, `require`, `globalThis`, `self`, `top`, `parent`,
  `frames`, `Image`, `Blob`, `URL`, `Reflect`, `Proxy`, `WebAssembly`, ...): so an alias
  (`const f = fetch`), a shorthand property (`{ fetch }`), optional chaining
  (`fetch?.(url)`) and a call through a value (`(0, eval)(s)`) are refused like the name.
  A binding the file makes shadows a global as JavaScript does (`const open = d.open` in a
  candlestick plot); `window`, `document` and the library global may not be bound at the
  top level, where the token lines read them. `arguments` is a name only inside a function
  that is no arrow (`treesitter.js_bindings` binds it there); at the top level it is refused
  like any unknown name (Copilot review of #12473).
* **The page's objects** (`banned-name`): `window` and `document` are only ever the object
  of a member access with a name (`window.ANYPLOT_TOKENS`, `document.getElementById`), never
  a value (`const w = window`, `f(document)`, `{ ...window }`, `const { fetch } = window`)
  and never indexed by code (`window["fe" + "tch"]`, `window[name]`); a literal index
  (`window["fetch"]`, `` window[`fetch`] ``) reads as the member it names. A member of
  `window` is one of `WINDOW_MEMBERS` (the three token globals, `__anyplotReady`, event
  listeners, `devicePixelRatio`, ...; `window.open`, `window.location`, `window.parent`,
  `window.self` and `window.window` are not), and only `window.__anyplotReady`, the
  harness's ready signal, may be written; a member of `document` is one of
  `DOCUMENT_MEMBERS` (`getElementById`, `createElement`, `head`, `body`, ...; never
  `cookie`, `write`, `location` or `defaultView`); `window.ANYPLOT_DATA` is the loader's
  alone (the data comes from the placeholder). `Object` lends only `OBJECT_MEMBERS`
  (`keys`, `entries`, `fromEntries`, `assign`, ...), never its prototype and descriptor
  reflection; D3's file loaders (`d3.json`, `d3.csv`, `d3.image`, ...) and Highcharts'
  `ajax` and `getJSON` are refused (`LIBRARY_DENIED`), and so are the exports of a library
  or of an imported module that hand out the page's objects or load a URL (`MODULE_DENIED`).
  A library that has such members is, like `window`, only the object of a member access
  with a name, or taken apart by names (`const { scaleLinear } = d3`), which literals decide
  there too.
* **Members of any value** (`banned-name`): `DENIED_MEMBERS` (`constructor`, `__proto__`,
  the `__define…__` and `__lookup…__` accessors, `defaultView`,
  `ownerDocument`, `contentWindow`, `contentDocument`, ...) are refused after a `.` or `?.`,
  as a literal index (`x["constructor"]`), as a destructured key (`const { constructor } =
  f`) and, for those that lead to code or another window (`DENIED_MEMBER_STRINGS`), as a
  string literal of their own (`"constructor"`): they lead from any value to `Function`, to
  the window or to a frame. `cookie` is refused on any receiver
  (`document.documentElement.parentNode.cookie` reached the document past
  `DOCUMENT_MEMBERS`). A name written with a `\\u` escape is refused wherever it stands: the
  engine reads its letters, while the rules here compare the source. In a string or a
  template the escape is ordinary text.
* **Functions of the page on any value** (`banned-name`, `banned-call`): a chart's elements
  and events belong to the page, and these rules follow no value, so they can't promise that
  no value is the window. They go by the name where the name is written, whatever stands
  before it: a call of `PAGE_FUNCTIONS`, a timer without a function, `NAVIGATION_METHODS`, and
  `replace` with one argument, or on a member named `location`, where the page's address
  ignores the second (a text of the data is `String(d.location)` first). A key counts as
  written when literals decide it (`_Scan.member_name`); `d[OPEN]` with
  `const OPEN = "open"` is only read and stays. So that a name is seen where it is called,
  a function with a rule is called in place: never through `.call`, `.apply` or `.bind`, nor
  out of an expression that hides which one runs (`_Scan.check_callee`), and a timer is no
  value. They don't hold for a function or an object that got another name first, nor for a
  name that comes from a data field or a parameter.
* **Computed keys** (`banned-name`, review of JS-3): one reader follows a value for every
  rule that compares a key, a tag or an attribute's name (`_Scan.spellings`): literals, `+`,
  templates, `[...].join(...)`, both sides of a choice, and a name by every value the file
  gives it. None of the texts of a key may be a member of `DENIED_MEMBERS`, nor be able to
  spell one of `DENIED_MEMBER_STRINGS` once the run fills in its unknown parts
  (`[]["con" + "structor"]`; the catalogue's `` w[`z_${v}`] `` and `r[m + "Norm"]` cannot).
  A key that the reader can't read is refused: from a string builder whose text literals
  don't decide (`String.fromCharCode(n)`, `atob(...)`, `n.toString(36)`), from a value that
  is none of `VALUE_TYPES` (`[k]`), or with more than `MAX_SPELLINGS` texts. So is a file
  whose names are made from each other more than `MAX_LOOPS` times. A written key, and an
  object literal's computed key, which `Object.assign` or a spread can write onto an
  element, also must not be able to spell `dangerouslySetInnerHTML`, a name of
  `WRITE_CHECKED` (`href`, `src`, `srcdoc`, `action`, `location`, `cookie`, `innerHTML`,
  ...) or, by its written `on` start, an inline handler (`el["hr" + "ef"] = url`,
  `{ ["dangerously" + "SetInnerHTML"]: x }`). A key that only the run knows is called on an
  array or an object that the file makes, and on nothing else (`_Scan.may_call`). Names,
  literals, numbers and lookups (`d[QUARTER]`, `arr[Math.floor(i)]`) stay.
* **`this`** (`banned-name`): outside a function that binds its own (`this` at the top
  level, or in an arrow function there) it is the window and is refused, and so is
  `this.<name>` for a name of `DENIED_NAMES`. Inside a plain function a classic script
  hands it the window when nothing else does (`function g() { return this } g()`, an
  array's `map`, a timer, D3's `call`), so `this` is used as a value (returned, assigned,
  passed, spread, destructured) or read by a computed key only where it is known
  (`_Scan.this_is_known`: a method or class member, an object's value such as Highcharts'
  `load` and `formatter`, a callback of D3's `each` and `on`, or a function the file only
  hands to those; 47 catalogue callbacks pass `this` to `d3.select`). In every context,
  known or not, `this.window`, `this.document`, the window-only names of `DENIED_NAMES`
  (`this.open`, `this.top`, ...) and `this[...]` by a computed key are refused, because a
  method handed to a browser callback (`addEventListener("load", o.m)`, a timer) runs with
  the window as `this` (Copilot review of #12473); `this.chart`, `this.point` and `this.x`
  stay, and no catalogue file reads one of the refused.
* **Code from strings and elements that load** (`banned-call`): `import(...)` and
  `import.meta`; `setTimeout` and `setInterval` with anything but a function literal or a
  function the file declares and never writes again (a string runs as code); an element
  created with a tag of `DENIED_TAGS` (`script`, `iframe`, `object`, `embed`, `link`,
  `base`, `form`, ...) by `document.createElement`, `createElementNS`, `d3.create`, any
  receiver's `append`, `insert` or `createElement` (D3, React), React's `jsx` runtime, or
  written as a JSX element, by any text that the tag can be; a tag that the reader can't
  read, like such a key; `document.createElement` with a tag that only the run knows;
  `dangerouslySetInnerHTML` as a JSX attribute or an object's key (a spread
  `<div {...p} />` carries it); `.write()` and `.writeln()` on any receiver; and the
  `with` statement (`banned-statement`), which turns an object into scope. A call through a
  literal index calls the member it names (`d3["create"]("script")`,
  `el["setAttribute"](...)`), so these rules read it as the named call (`callee_name`).
* **A word that is also a tag** (`banned-call`): a table may have a column "Frame" or
  "Script", so a word of `DENIED_TAG_STRINGS` is text. But as soon as a string literal of
  the file holds one, every place that makes an element shows its tag: a maker
  (`TAG_MAKERS`) is called where it stands with a literal, a choice between literals or a
  `const` declared with one (D3's and React's also with a function or a component), an
  option that takes a tag (`TAG_OPTIONS`) has such a value, a JSX tag is written in lower
  case or is a component the file declares or imports, markup has its tags' names whole, and
  what reads markup (`MARKUP_MEMBERS`, `MARKUP_CALLS`) gets only strings and numbers in
  writing. A computed key counts as every maker and option that one of its texts
  (`_Scan.spellings`) could spell. A place that shows no tag is refused, whatever it would
  make.
* **Writes that load or navigate** (`banned-statement`, `banned-call`): a member `src` or
  `href` is written, by assignment or by a setter (`ATTRIBUTE_SETTERS`: the DOM's, D3's),
  only with a data URL the code drew (`canvas.toDataURL()` or a `const` declared with one:
  the catalogue's raster heatmaps), and `location`, `action`, `cookie`, `srcdoc` and
  `formAction` are never written, nor is a member of a `location` (a data field of that name
  is only read). A setter's attribute name is checked for every text it
  can be (`flag ? "x" : "href"`), a name that is not decided in every case is refused (no
  catalogue file has one), and an inline handler attribute (`setAttribute("onerror", ...)`, any case)
  is refused, because the attribute compiles its text. The same names are checked on an
  object that writes them onto an element (`check_written_source`): every `Object.assign`
  source whose target is no fresh `{}`, a `const` holding one, the objects spread into it,
  and Highcharts' `attr({...})`, where `innerHTML`, `outerHTML` and a handler property
  without a function written in place are refused too (Copilot review of #12473). In the
  exported page a content security policy stops a request but not a top-level navigation.
* **Imports** (`banned-import`): a Chart.js, D3, ECharts or Highcharts snippet is a
  classic script inside the harness's `try` block, so it imports and exports nothing (the
  library is the page's global). A MUI X module imports, and re-exports, only bare
  specifiers of the allowlisted packages (`allowlist.py`: `react`, `react-dom`,
  `@mui/material`, `@mui/x-charts`), never a relative, absolute, URL or `node:` path and
  never another package, and no export of `MODULE_DENIED`; a module of those packages that
  the image does not export is an ADAPTATION finding instead (`unavailable-import`),
  because the owner decided on 2026-10-30 that a MUI X 7 file is served, coupled with a
  note.
* **The canvas and the theme** (`savefig-target`, `banned-statement`): exactly one
  orientation directive, a top-level `//` comment of its own; no directive text in a
  string, a template or a block comment, where the harness reads it all the same. A token
  line's names are bound only by that line, a token is never written, deleted or changed
  in place (`t.pageBg = ...`, `t.palette.push(...)`, `Object.assign(t, ...)`), and each
  protected statement (a token line, the placeholder) has its lines to itself.
* **Literals**: no URL (`url-literal`: `http://`, `https://`, `ftp://`, `ws://`, `wss://`,
  `file:`, `data:`, `blob:`, `javascript:`, and a protocol-relative `//host.tld/...`; the
  XML namespace URIs of SVG, XLink, XHTML and XMLNS excepted), no markup that runs or loads
  (`markup-code`: a `<script`, `<iframe`, `<object`, `<embed`, `<link`, `<meta`, `<base`,
  `<form` tag or an inline `on…=` handler, which `innerHTML` would run), and no string over
  `MAX_STRING_CHARS` characters (`string-length`), in strings, templates and JSX text.

What still passes, honestly (each a test, `test_still_passes_contained_by_the_sandbox`): a
key that a function of the file returns, that a lookup gives or that is passed in as a
parameter reads and writes whatever it names (`el[key()]`, `o[k] = v`), because the
catalogue reads every column and index that way, also as an object's key written onto an
element (`Object.assign(o, { [k]: v })`); an object's method taken off its object, or handed
to a browser callback, sees the window as
`this` and may pass it on as a value; markup assembled from pieces at run time
(`"<img on" + "error=...>"`) runs as `innerHTML`
does, and so does markup the libraries take as text (an ECharts tooltip's HTML), which can
also run script through an inline handler, inside the page's own rules; a tag that only the
run knows, that the code puts together for a maker or an option which only the rule for a word
that is also a tag names, or that it gives an option whose name only the run knows; a maker
that a key only the run knows takes off its object and that is called under another name,
because a file without a word that is also a tag passes it too, so the page's own rules are
what stops it; a JSX attribute (`<img src={url} />`) and a library's own image call
(`chart.renderer.image(url, ...)`) take a URL that code computes. None of them reaches a
network, a frame or the disk past the renderer's page rules (every request aborted, a
content security policy without `'unsafe-eval'`) and its sandbox, and the check stays
hygiene for the exported file, whose page JS-4 gives a content security policy of its own.

ADAPTATION rules, with the Python profile's ids: exactly one top-level
`const data = loadUserData();` (`placeholder-count`) and `loadUserData` nowhere else
(`placeholder-use`); no draws from the distributions that fabricate data (`rng`: D3's
`randomNormal`, `randomLogNormal`, `randomExponential`, ...; `Math.random`, D3's
`randomUniform`, `randomInt`, `randomLcg` and `shuffle` stay allowed for jitter, never to
sample the rows, R's and Julia's precedent); no data from memory (`literal-data`: an array
literal with more than `MAX_LITERAL_NUMBERS` numbers); the palette prefix kept
(`palette-prefix`: an `IMPRINT_PALETTE` or `IMPRINT` the code writes out keeps the
original entries in order and adds only the next Imprint positions, and is never
reassigned or changed in place); and a MUI X import the image cannot bundle
(`unavailable-import`: a module of an allowlisted package off the allowlist, or a name of
`allowlist.REMOVED_EXPORTS`).

Messages never echo string contents, at most `MAX_SNIPPET_CHARS` of code. Findings are
sorted by line.
"""

import re
from bisect import bisect_left
from collections.abc import Callable, Iterable, Sequence
from functools import cached_property
from typing import NamedTuple

from tree_sitter import Node

from core.palette import IMPRINT

from ....schemas import MAX_CODE_CHARS
from ...treesitter import (
    COMMENTS,
    JS_FUNCTIONS,
    JS_LITERALS,
    JS_STRINGS,
    JS_TYPE_WRAPPERS,
    JsBinding,
    JsReference,
    Source,
    Span,
    Visit,
    first_line,
    js_arguments,
    js_bindings,
    js_callee,
    js_named,
    js_number,
    js_object,
    js_property,
    js_references,
    js_root,
    js_string,
    js_unescape,
    js_unwrap,
    last_line,
    statements,
    syntax_problems,
    walk,
)
from ...validate import MAX_LITERAL_NUMBERS, MAX_MESSAGE_CHARS, MAX_STRING_CHARS, Finding
from .allowlist import REMOVED_EXPORTS, package_of, packages, specifiers
from .regions import (
    DATA_GLOBAL,
    IMPRINT_NAMES,
    LIBRARY_GLOBALS,
    PLACEHOLDER,
    PLACEHOLDER_FUNC,
    TOKEN_GLOBALS,
    TSX_LIBRARIES,
    WINDOW,
    Regions,
    find_regions,
    grammar_for,
    is_placeholder,
)


MAX_SNIPPET_CHARS = 60
DOCUMENT = "document"
PAGE_OBJECTS = frozenset({WINDOW, DOCUMENT})
"""The page's objects a snippet reaches by name, and only ever as the object of a member access with a name."""
GLOBALS = frozenset(
    {
        # ECMAScript: values, functions and constructors that compute
        "Infinity",
        "NaN",
        "isFinite",
        "isNaN",
        "parseFloat",
        "parseInt",
        "encodeURIComponent",
        "decodeURIComponent",
        "encodeURI",
        "decodeURI",
        "structuredClone",
        "Object",
        "Array",
        "Number",
        "String",
        "Boolean",
        "BigInt",
        "Symbol",
        "Math",
        "JSON",
        "Date",
        "Intl",
        "RegExp",
        "Map",
        "Set",
        "WeakMap",
        "WeakSet",
        "Promise",
        "Iterator",
        "ArrayBuffer",
        "DataView",
        "Int8Array",
        "Uint8Array",
        "Uint8ClampedArray",
        "Int16Array",
        "Uint16Array",
        "Int32Array",
        "Uint32Array",
        "Float32Array",
        "Float64Array",
        "BigInt64Array",
        "BigUint64Array",
        "Error",
        "TypeError",
        "RangeError",
        "SyntaxError",
        "ReferenceError",
        "URIError",
        "AggregateError",
        "TextEncoder",
        "TextDecoder",
        # the page
        WINDOW,
        DOCUMENT,
        "requestAnimationFrame",
        "cancelAnimationFrame",
        "setTimeout",
        "setInterval",
        "clearTimeout",
        "clearInterval",
        "getComputedStyle",
        "console",
        "performance",
        "Path2D",
        "DOMMatrix",
        "DOMPoint",
        "DOMRect",
        "ImageData",
        # the working form's placeholder, which ADAPTATION keeps to its statement
        PLACEHOLDER_FUNC,
    }
)
"""The free names a snippet may read (module docstring, "Free names"): the catalogue's 33 on 2026-10-30 (`Math`,
`window`, `document`, `Array`, `parseInt`, `Number`, `Date`, `String`, `Infinity`, `Map`, `Set`, `Object`, the typed
arrays, `Intl`, `requestAnimationFrame`, `JSON`, `Error`, `TextEncoder`, ... and the four library globals) and the
built-ins of the same kind; the file's own library global is added per library (`LIBRARY_GLOBALS`)."""
DENIED_NAMES: dict[str, str] = {
    **dict.fromkeys(
        (
            "fetch",
            "fetchLater",
            "XMLHttpRequest",
            "WebSocket",
            "WebSocketStream",
            "EventSource",
            "WebTransport",
            "RTCPeerConnection",
            "webkitRTCPeerConnection",
            "RTCDataChannel",
            "navigator",
            "navigate",
            "location",
            "history",
            "Image",
            "Audio",
            "Request",
            "Response",
            "Headers",
            "FormData",
            "sendBeacon",
        ),
        "the network",
    ),
    **dict.fromkeys(
        ("localStorage", "sessionStorage", "indexedDB", "caches", "cookieStore", "Blob", "File", "FileReader", "URL"),
        "storage, files and object URLs",
    ),
    **dict.fromkeys(
        (
            "globalThis",
            "self",
            "top",
            "parent",
            "frames",
            "opener",
            "frameElement",
            "open",
            "close",
            "postMessage",
            "Worker",
            "SharedWorker",
            "ServiceWorker",
            "BroadcastChannel",
            "MessageChannel",
            "importScripts",
            "alert",
            "confirm",
            "prompt",
            "print",
        ),
        "other windows, frames and workers",
    ),
    **dict.fromkeys(
        (
            "eval",
            "Function",
            "require",
            "module",
            "exports",
            "process",
            "Reflect",
            "Proxy",
            "WebAssembly",
            "SharedArrayBuffer",
            "Atomics",
            "WeakRef",
            "FinalizationRegistry",
            "DOMParser",
            "queueMicrotask",
        ),
        "code built from strings or run elsewhere",
    ),
}
"""Names a snippet may not use, with the reason a message names (module docstring); none is in `GLOBALS`."""
WINDOW_MEMBERS = frozenset(
    {
        "ANYPLOT_TOKENS",
        "ANYPLOT_THEME",
        "ANYPLOT_SIZE",
        "__anyplotReady",
        "addEventListener",
        "removeEventListener",
        "devicePixelRatio",
        "innerWidth",
        "innerHeight",
        "requestAnimationFrame",
        "cancelAnimationFrame",
        "getComputedStyle",
    }
)
"""The members of `window` a snippet may read: the render context, the ready signal (the only one it may write) and the
page's geometry and events (the catalogue's `addEventListener` in 6 files, `devicePixelRatio` in 1)."""
WINDOW_WRITABLE = frozenset({"__anyplotReady"})
DOCUMENT_MEMBERS = frozenset(
    {
        "getElementById",
        "getElementsByTagName",
        "getElementsByClassName",
        "querySelector",
        "querySelectorAll",
        "createElement",
        "createElementNS",
        "createTextNode",
        "createDocumentFragment",
        "head",
        "body",
        "documentElement",
        "fonts",
    }
)
"""The members of `document` a snippet may read: finding and making elements (the catalogue's `getElementById`,
`createElement`, `createElementNS`, `head`, `body`)."""
OBJECT_MEMBERS = frozenset(
    {"keys", "values", "entries", "fromEntries", "assign", "freeze", "isFrozen", "groupBy", "hasOwn", "is", "create"}
)
"""What `Object` lends a snippet: the catalogue's `fromEntries`, `values`, `keys`, `entries` and `assign`, and the
same kind; never `getPrototypeOf`, `defineProperty` or the descriptors, which reach a value's hidden members."""
_LOADS = f"loads a URL; the data comes from {PLACEHOLDER}"
_HANDS_OUT = "hands out the page's window or document; use the elements the code makes"
_RESOURCE_HINTS = ("preconnect", "prefetchDNS", "preinit", "preinitModule", "preload", "preloadModule")
LIBRARY_DENIED: dict[str, dict[str, str]] = {
    "d3": {
        **dict.fromkeys(("json", "csv", "tsv", "dsv", "text", "xml", "html", "svg", "image", "buffer", "blob"), _LOADS),
        "window": _HANDS_OUT,
    },
    "Highcharts": {**dict.fromkeys(("ajax", "getJSON", "post"), _LOADS), **dict.fromkeys(("win", "doc"), _HANDS_OUT)},
}
"""Members of a library's global that fetch a URL (D3's `d3-fetch`, Highcharts' AJAX helpers) or hand out the page's
objects → what a message says. `test_profile_javascript_reach.py` runs every export of the installed packages."""
MODULE_DENIED: dict[str, dict[str, str]] = {
    **dict.fromkeys(
        ("react-dom", "react-dom/profiling"),
        {**dict.fromkeys(_RESOURCE_HINTS, _LOADS), "default": "is the whole module; import what the plot needs"},
    ),
    **dict.fromkeys(
        ("@mui/material", "@mui/material/utils"), dict.fromkeys(("ownerDocument", "ownerWindow"), _HANDS_OUT)
    ),
}
"""The same for the exports of the modules a MUI X snippet may import, and a second name for a whole module."""
DENIED_MEMBERS = frozenset(
    {
        "constructor",
        "__proto__",
        "__defineGetter__",
        "__defineSetter__",
        "__lookupGetter__",
        "__lookupSetter__",
        "defaultView",
        "ownerDocument",
        "ownerWindow",
        "getRootNode",
        "composedPath",
        "contentWindow",
        "contentDocument",
        "frameElement",
        "parentWindow",
        "srcdoc",
        "cookie",
        "cookieStore",
        "localStorage",
        "sessionStorage",
        "serviceWorker",
        "sendBeacon",
        "importScripts",
        "RTCPeerConnection",
        "webkitRTCPeerConnection",
        "WebTransport",
    }
)
"""Member names a snippet may not use on any value (module docstring, "Members of any value"); no catalogue file reads
one (`cookie` joined after the review of JS-3: `document.documentElement.parentNode.cookie` reached the document past
`DOCUMENT_MEMBERS`). Names a data field may carry (`caller` and `callee` of a call graph, `open`, `location`) are refused
only where they reach the window: as a free name, or as a member of `window` or `document`."""
DENIED_MEMBER_STRINGS = frozenset(
    {
        "constructor",
        "__proto__",
        "__defineGetter__",
        "__defineSetter__",
        "__lookupGetter__",
        "__lookupSetter__",
        "defaultView",
        "ownerDocument",
        "ownerWindow",
        "getRootNode",
        "composedPath",
        "contentWindow",
        "contentDocument",
        "frameElement",
        "parentWindow",
    }
)
"""The members of `DENIED_MEMBERS` that lead to code or another window, refused as a string of their own too
(`x[k]` with `k = "constructor"`), and the ones a computed key's fragments may not spell (`_Scan.key_kind`); a word such
as `cookie` stays a possible label."""
DENIED_TAGS = frozenset(
    {"script", "iframe", "frame", "frameset", "object", "embed", "applet", "portal", "base", "meta", "link", "form"}
)
"""Elements that run code, load a document or a resource, or submit: never created, in HTML, SVG or JSX."""
DENIED_TAG_STRINGS = frozenset({"script", "iframe", "frame", "frameset", "embed", "applet", "portal"})
"""The tags of `DENIED_TAGS` that change how a file is judged when a string literal holds one, any case, with or without
a namespace prefix: the word alone is text, such as a column "Frame", but every place of that file that makes an element
says its tag in writing (`_Scan.check_tag_places`). `object`, `link`, `base`, `meta` and `form` are words a plot writes
as text more often (D3's `"link"` class of a network's edges in 4 files, a waterfall's `"base"` in 10), so they are
refused only where a tag is made: a literal, or a name bound to one, handed to an element creator."""
MARKUP_CALLS: dict[str, int | None] = {
    "insertAdjacentHTML": 1,
    "createContextualFragment": 0,
    "parseFromString": 0,
    "setHTMLUnsafe": 0,
    "html": 0,
}
"""What reads markup into elements, besides a write to `MARKUP_MEMBERS`, with the markup's position among the arguments;
`html` is D3's."""
DOM_TAG_MAKERS: dict[str, int | None] = {
    **{"createElement": 0, "createElementNS": 1, "prototype": None},
    **{name: position for name, position in MARKUP_CALLS.items() if name != "html"},
}
TAG_MAKERS: dict[str, dict[str, int | None]] = {
    "d3": {"append": 0, "insert": 0, "join": 0, "create": 0, "creator": 0, "html": 0},
    "highcharts": dict.fromkeys(("SVGElement", "HTMLElement", "Element", "init", "allowedTags", "bypassHTMLFiltering")),
    "muix": {"jsx": 0, "jsxs": 0, "jsxDEV": 0, "memo": 0, "styled": 0, "createFactory": None, "lazy": None},
}
"""By library, besides the DOM's, what makes an element or decides which may be made, with the position of the tag among
the arguments; None where a call doesn't show the tag, so that the name is open wherever it stands."""
TAG_OPTIONS: dict[str, frozenset[str]] = {
    "highcharts": frozenset({"tagName"}),
    "muix": frozenset(
        {"component", "as", "elementType", "type", "slots", "components", "variantMapping", "__emotion_base"}
        | {f"{part}Component" for part in "Actions Container Icon Input Link Listbox Paper Popper Transition".split()}
    ),
}
"""Options whose value is a tag or an object of tags: a node of Highcharts' markup tree, what a React element or a MUI
component is made of. `_COMPONENT_OPTION` reads any name like `LinkComponent`, but not React's classes `Component` and
`PureComponent`; MUI's own are listed for the keys that code builds."""
_COMPONENT_OPTION = re.compile(r"(?!Pure)\w+Component")
TAG_CREATORS = frozenset({"document.createElement", "document.createElementNS", "d3.create"})
TAG_METHODS = frozenset({"append", "insert", "createElement", "createElementNS"})
"""Methods that make an element from a tag name on any receiver: a D3 selection's `append` and `insert`, React's
`createElement` (Highcharts' renderer has one too, with SVG tags)."""
JSX_RUNTIME = frozenset({"jsx", "jsxs", "jsxDEV"})
"""`react/jsx-runtime`'s element makers, which take the tag first like `createElement`."""
UNREAD_TAG = 'write the tag as a literal, as in "g"; a string builder, a list or very many texts could make any element'
TIMERS = frozenset({"setTimeout", "setInterval"})
PAGE_FUNCTIONS = frozenset(
    {
        *("eval", "Function", "fetch", "fetchLater", "XMLHttpRequest", "WebSocket", "WebSocketStream", "EventSource"),
        *("Image", "Audio", "Worker", "SharedWorker", "BroadcastChannel", "open", "postMessage", "navigate"),
    }
)
"""The functions and constructors of `DENIED_NAMES` that run a string, load a URL, go to one or reach another window:
called on no value, because a chart's elements and events belong to the page and the rules follow no value. No catalogue
file calls one; a field of such a name (`d.open`) is only read."""
NAVIGATION_METHODS = frozenset({"assign", "reload"})
"""What a page's location goes elsewhere with, besides `replace`, which a string has too (`_Scan.check_page_function`);
`assign` is otherwise `Object`'s alone."""
LOCATION = "location"
"""The page's address, or a data field of that name, which a chart only reads."""
FUNCTION_LITERALS = frozenset({"arrow_function", "function_expression", "function"})
THIS_BINDING_METHODS = frozenset(
    {
        "each",
        "on",
        "attr",
        "style",
        "property",
        "classed",
        "text",
        "html",
        "filter",
        "select",
        "selectAll",
        "append",
        "insert",
        "datum",
        "tween",
        "attrTween",
        "styleTween",
    }
)
"""Methods whose callback runs with `this` set to an element or a chart: D3's selection and transition methods (`each`,
`on`: 47 catalogue callbacks hand `this` to `d3.select`) and ECharts' `on`. An array's `map` or `forEach`, a timer and
D3's `call` run a plain function with `this` undefined, which a classic script reads as the window."""
URL_MEMBERS = frozenset({"src", "href"})
"""Members a write may set only to a data URL the code drew (`canvas.toDataURL()`): an image's source, a link's target."""
NAVIGATION_MEMBERS = frozenset({"location", "action", "cookie", "srcdoc", "formAction"})
"""Members never written: a navigation, a form's target, a cookie, a frame's document."""
URL_ATTRIBUTES = frozenset({"src", "href", "xlink:href"})
NAVIGATION_ATTRIBUTES = frozenset({"action", "formaction", "srcdoc"})
MARKUP_MEMBERS = frozenset({"innerHTML", "outerHTML"})
"""Members a direct write may set (line-parametric's Chart.js legend) but a key that hides its name may not
(`Object.assign(el, { innerHTML })`, `el["inner" + "HTML"] = s`), since the hiding is the evasion."""
REACT_MARKUP = "dangerouslySetInnerHTML"
WRITE_CHECKED = URL_MEMBERS | NAVIGATION_MEMBERS | URL_ATTRIBUTES | NAVIGATION_ATTRIBUTES | MARKUP_MEMBERS
"""The names a write must not reach through a key that hides them: an object handed to `Object.assign` or to an
attribute setter, a key built from strings (Copilot review of #12473, second round)."""
HANDLER = re.compile(r"on[a-z]+", re.I)
"""An inline event handler's name (`onerror`), whose attribute compiles its string as code; a property of that name
takes only a function. The catalogue's chart options carry such keys (`onZero` 34, `onClick` 16 times), so they are
checked only where they are written onto an element."""
PROPERTY_SETTER = "property"
ATTRIBUTE_SETTERS = frozenset({"attr", "attrTween", PROPERTY_SETTER, "setAttribute", "setAttributeNS"})
"""D3's `attr`, `attrTween` and `property` and the DOM's setters, which write an attribute, or `property` a member, by its
name (the name is the first argument, the second for `setAttributeNS`)."""
DRAWN_URL = "toDataURL"
"""The canvas method whose result is the one URL a plot may write: an image the code drew itself (the catalogue's raster
heatmaps, `heatmap-mandelbrot` and `recurrence-basic` in D3)."""
WRITE_METHODS = frozenset({"write", "writeln"})
"""`document.write` and `writeln` on any receiver: they write markup that runs, and a document reached by another route
(`el.ownerDocument`) would bypass `DOCUMENT_MEMBERS`."""
CALL_CHECKED = PAGE_FUNCTIONS | NAVIGATION_METHODS | TIMERS | WRITE_METHODS | {"replace"}
"""The functions that no value's call may reach, by a key either. A field of such a name may be read by any key."""
MAX_SPELLINGS = 32
"""The texts a value may have, and the pieces of each, before the scan stops to follow it (`_Scan.spellings`). Such a
key is refused, so the work at each of its uses stays small. The catalogue's keys have at most 16 texts."""
MAX_LOOPS = 200
"""How often in a file the scan comes back to a name that it is reading, from another that is made from it. A file with
more is refused, because what the scan reads after that lacks texts. The catalogue's files do it four times at most."""
VALUE_TYPES = frozenset(
    {
        *("identifier", "number", "string", "template_string", "member_expression", "subscript_expression"),
        *("call_expression", "binary_expression", "ternary_expression", "unary_expression", "update_expression"),
        *("null", "undefined", "true", "false"),
    }
)
"""The expressions that a key's value is in the catalogue: a name, a number, a text, a lookup or a calculation. Any
other one, such as an array or an object, is a text as well, which `_Scan.spellings` doesn't read."""
RULED_OBJECTS = frozenset({"Object", "String"})
"""The page's own objects whose functions the rules know by name, so a file gives nothing of its own these names."""
CALL_WRAPPERS = frozenset({"call", "apply", "bind"})
RULED_FUNCTIONS = CALL_CHECKED | ATTRIBUTE_SETTERS | TAG_METHODS | JSX_RUNTIME | CALL_WRAPPERS | {"create"}
"""The functions whose calls have a rule, which goes by the name that is called (`_Scan.check_callee`)."""
CALLEE_TYPES = FUNCTION_LITERALS | {
    *("identifier", "member_expression", "subscript_expression", "call_expression", "super", "import")
}
"""The expressions that a call calls in the catalogue, beside a choice between two of them."""
CHOICES = frozenset({"||", "&&", "??"})
"""The operators that give one of their two sides."""
STRING_BUILDERS = frozenset(
    {
        "join",
        "concat",
        "fromCharCode",
        "fromCodePoint",
        "raw",
        "replace",
        "replaceAll",
        "repeat",
        "padStart",
        "padEnd",
        "atob",
        "decodeURIComponent",
        "decodeURI",
        "unescape",
        "toLowerCase",
        "toUpperCase",
        "trim",
        "normalize",
    }
)
"""Calls that build a string from parts, refused as a computed key (`[][["con", "structor"].join("")]`); the catalogue's
keys that a call computes are numbers and lookups (`Math.floor`, `indexOf`, `index()`, `String(col)`). `toString` is one
where it is given a base, in which the digits of a number are letters too (`_Scan.call_spellings`)."""
TEXT_NUMBERS = frozenset({"indexOf", "lastIndexOf", "search", "charCodeAt", "codePointAt", "localeCompare"})
"""The methods of a text that return a number. Any other gives a text or a part of it."""
MUTATING_METHODS = frozenset(
    {
        "push",
        "pop",
        "shift",
        "unshift",
        "splice",
        "sort",
        "reverse",
        "fill",
        "copyWithin",
        "set",
        "add",
        "delete",
        "clear",
    }
)
"""Methods that change the array, map or set they are called on: never on a token."""
MUTATING_OBJECT_CALLS = frozenset({"Object.assign", "Object.defineProperty", "Object.defineProperties"})
NAMESPACES = frozenset(
    {
        "http://www.w3.org/2000/svg",
        "http://www.w3.org/1999/xlink",
        "http://www.w3.org/1999/xhtml",
        "http://www.w3.org/XML/1998/namespace",
        "http://www.w3.org/2000/xmlns/",
    }
)
"""XML namespace URIs, which name a vocabulary and load nothing (`createElementNS`; 7 catalogue places)."""
LOGGED_MODULES = frozenset(
    {
        "react",
        "react-dom",
        "@mui/material",
        "@mui/x-charts",
        "@mui/x-charts-pro",
        "@mui/x-charts-premium",
        "@mui/icons-material",
        "@mui/lab",
        "@mui/system",
        "@emotion/react",
        "@emotion/styled",
        "d3",
        "chart.js",
        "echarts",
        "highcharts",
        "recharts",
        "plotly.js",
        "lodash",
        "axios",
        "fs",
        "path",
        "os",
        "http",
        "https",
        "net",
        "child_process",
        "process",
        "node",
    }
)
"""The closed vocabulary a `banned-import` finding's `module` label comes from (`?` for any other module), so the
attribution log never records a name the model made up."""
UNKNOWN_MODULE = "?"
RNG_DRAWS = re.compile(
    r"^d3\.random(?:Normal|LogNormal|Exponential|Gamma|Beta|Poisson|Binomial|Geometric|Pareto|Logistic|Weibull"
    r"|Cauchy|Bates|IrwinHall|Bernoulli)$"
)
"""D3's draws from distributions that fabricate data; `Math.random`, `d3.randomUniform`, `d3.randomInt`,
`d3.randomLcg` and `d3.shuffle` stay allowed for jitter, never to sample the rows (R's and Julia's precedent; the
check is syntactic)."""

_URL_IN_TEXT = re.compile(
    r"(?i)(?:https?|ftp|wss?)://|\b(?:file|data|blob|javascript):\S|(?:^|[\s\"'(=,])/{2,}[a-z0-9_\[%]"
)
"""The Python profile's URL rule (`validate._URL_IN_TEXT`) with the browser's schemes, and a protocol-relative URL
(`"//example.org/p?" + x`, which a page reads with its own scheme; review of JS-3) to any host since PB-2a
(`"//localhost/x"`, `"//127.0.0.1/x"`)."""
_MARKUP = re.compile(
    r"(?i)<\s*(?:script|iframe|frame|object|embed|link|meta|base|form|portal)\b|<[a-z][^>]*\son[a-z]+\s*="
)
"""An opening tag of `DENIED_TAGS` or a tag with an inline `on…=` handler; a closing `</script>` (a user's column name
can hold one) and plain text such as `onset = 3` run nothing."""
_GAP = "\uffff"
_OPEN_TAG = re.compile(rf"(?i)<(?:[a-z][^\s/<>]*)?(?:\{{|{_GAP}|$)")
"""Markup whose tag's name isn't all there: the text ends in it, or a template's substitution (`_GAP`) or a library's
`{placeholder}` stands in it."""
_DIRECTIVE_TEXT = re.compile(r"(?i)anyplot-orientation")
_HEX = re.compile(r"#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?")
_WHITESPACE = re.compile(r"\s+")
_LETTER = re.compile(r"[^\W\d]")
_WRITES = frozenset({"assignment_expression", "augmented_assignment_expression"})
_TSX_PARAMETERS = frozenset({"required_parameter", "optional_parameter"})
"""A parameter in TSX, whose default is the node's `value`; JavaScript has an `assignment_pattern` for one."""
_TARGET_FIELDS = {
    **dict.fromkeys((*_WRITES, "assignment_pattern", "object_assignment_pattern", "for_in_statement"), "left"),
    **dict.fromkeys(_TSX_PARAMETERS, "pattern"),
    "pair_pattern": "value",
}
"""The nodes that write to one of their children → the field that holds it."""
_WILDCARD = "(?s:.*)"
"""What the run puts into a key, any text of any length (`key_pattern`)."""


class Spelling(NamedTuple):
    """One text that a value can be (`_Scan.spellings`)."""

    parts: tuple[str | None, ...]
    """Its written pieces in order, None for a piece that only the run knows. Neighbours of a kind are one piece."""
    built: bool = False
    """Whether a string builder, or more code than the scan follows, makes a piece that only the run knows."""
    function: bool = False
    """Whether it is a function or a class, which makes an element itself where a tag is asked for."""

    @property
    def text(self) -> str | None:
        """The whole text, when literals decide it."""
        return None if None in self.parts else "".join(part for part in self.parts if part is not None)


OPAQUE = Spelling((None,))
"""Any text: what a parameter, a data field or a calculation gives."""
UNREADABLE = Spelling((None,), built=True)


class KeyKind(NamedTuple):
    """What a key with one spelling could be (`_Scan.key_kind`)."""

    member: bool
    """It could spell a member that leads to code."""
    write: bool
    """It could spell a member whose write is checked, or an inline handler."""


def validate_security(code: str, *, library: str = "chartjs") -> list[Finding]:
    """The SECURITY profile (module docstring); never raises."""
    source, findings = _parse(code, library)
    if source is None:
        return findings
    scan = _Scan(source, library)
    return _result(scan, scan.security)


def validate_adaptation(code: str, *, original_palette: list[str], library: str = "chartjs") -> list[Finding]:
    """The ADAPTATION profile: one placeholder, no fabricated data, the palette prefix kept, imports MUI X has."""
    source, findings = _parse(code, library)
    if source is None:
        return findings
    scan = _Scan(source, library)
    return _result(scan, lambda: scan.adaptation(original_palette))


def _result(scan: _Scan, check: Callable[[], None]) -> list[Finding]:
    """What `check` finds. Code nested too deeply for a rule to follow is refused, like Python's (`MAX_NESTING` there)."""
    try:
        check()
    except RecursionError:
        return [Finding("syntax", "syntax error: the code is nested too deeply; write it in steps", None)]
    return scan.result()


def module_label(specifier: str) -> str:
    """The label of a module specifier for the attribution log: its package when that is in `LOGGED_MODULES`, else
    `?`. The specifier is code the model wrote, so only a word of the closed vocabulary is logged."""
    if specifier.startswith("node:"):
        return "node"
    parts = specifier.split("/")
    name = "/".join(parts[:2]) if specifier.startswith("@") else parts[0]
    return name if name in LOGGED_MODULES else UNKNOWN_MODULE


def _parse(code: str, library: str) -> tuple[Source | None, list[Finding]]:
    """Size, encoding and syntax: the checks that run before any rule can."""
    if len(code) > MAX_CODE_CHARS:
        return None, [Finding("size", f"code is {len(code):,} characters; the limit is {MAX_CODE_CHARS:,}", None)]
    try:
        code.encode("utf-8")
    except UnicodeEncodeError:
        return None, [Finding("encoding", "code is not valid UTF-8 text", None)]
    source = Source(code, grammar_for(library))
    problems = syntax_problems(source.tree, limit=1)
    if problems:
        return None, [Finding("syntax", f"syntax error: {problems[0].message()}", problems[0].line)]
    return source, []


def _snippet(source: Source, node: Node) -> str:
    """At most `MAX_SNIPPET_CHARS` of a node's code on one line, its string literals shown as `"..."`."""
    data = source.data
    parts: list[str] = []
    cursor = node.start_byte
    stack = [node]
    while stack:
        current = stack.pop()
        if current.type in JS_STRINGS or current.type == "jsx_text":
            parts.append(data[cursor : current.start_byte].decode("utf-8", "replace") + '"..."')
            cursor = current.end_byte
            continue
        stack.extend(reversed(current.children))
    parts.append(data[cursor : node.end_byte].decode("utf-8", "replace"))
    text = _WHITESPACE.sub(" ", "".join(parts)).strip()
    return text if len(text) <= MAX_SNIPPET_CHARS else text[: MAX_SNIPPET_CHARS - 3] + "..."


def string_text(source: Source, node: Node) -> str:
    """A string's or template's value when it has one, else the text of its literal parts (a template with a
    substitution), or JSX text: what a URL, markup or length check reads."""
    if node.type == "jsx_text":
        return source.text(node)
    value = js_string(source, node)
    if value is not None:
        return value
    return "".join(
        source.text(child) for child in node.children if child.type in ("string_fragment", "escape_sequence")
    )


def _own_this(node: Node) -> bool:
    """Whether `this` at `node` is bound by a function around it: a non-arrow function, a method or a class body."""
    return _this_owner(node) is not None


def _this_owner(node: Node) -> Node | None:
    """The node that binds `this` at `node`: the nearest function that is no arrow function (an arrow reads its
    surroundings' `this`), or a class body; None at the top level."""
    current = node.parent
    while current is not None:
        if current.type in JS_FUNCTIONS and current.type != "arrow_function":
            return current
        if current.type in ("class_body", "class_static_block"):
            return current
        current = current.parent
    return None


def _holder(node: Node) -> Node | None:
    """`node`'s parent past any parentheses."""
    parent = node.parent
    while parent is not None and parent.type == "parenthesized_expression":
        parent = parent.parent
    return parent


def _unwrapped_parent(node: Node) -> tuple[Node, Node | None]:
    """`node` with the parentheses and type wrappers around it (`js_unwrap`), and the parent of that."""
    parent = node.parent
    while parent is not None and (parent.type == "parenthesized_expression" or parent.type in JS_TYPE_WRAPPERS):
        node, parent = parent, parent.parent
    return node, parent


def _is_object_of(node: Node, holder: Node | None) -> bool:
    """Whether `node` (or its parenthesised form) is the object `holder`, a member access or index, reads from."""
    if holder is None or holder.type not in ("member_expression", "subscript_expression"):
        return False
    inner = js_object(holder)
    return inner is not None and js_unwrap(inner).id == node.id


def _written(text: str) -> Spelling:
    """The spelling of a text that stands in the file."""
    return Spelling((text,) if text else ())


def _has_letter(spelling: Spelling) -> bool:
    """Whether a written piece of a text has a letter."""
    return any(part is not None and _LETTER.search(part) for part in spelling.parts)


def _is_denied_tag(tag: Spelling) -> bool:
    """Whether a text is a tag of `DENIED_TAGS`, in any case and with any namespace prefix."""
    return tag.text is not None and tag.text.rsplit(":", 1)[-1].strip().lower() in DENIED_TAGS


def _is_unread_tag(tag: Spelling) -> bool:
    """Whether the scan can't read a tag's text, and it is a text."""
    return tag.built and not tag.function


def _distinct(spellings: list[Spelling]) -> list[Spelling]:
    """Each text once, and more than `MAX_SPELLINGS` as one that the scan can't read."""
    unique = list(dict.fromkeys(spellings))
    return unique if len(unique) <= MAX_SPELLINGS else [UNREADABLE]


def joined(pieces: Iterable[Sequence[Spelling]]) -> list[Spelling]:
    """The texts that `pieces` make one after the other, each piece in each of its spellings. More than `MAX_SPELLINGS`
    texts, and one of more pieces or longer than a string may be, aren't put together."""
    found = [_written("")]
    for piece in pieces:
        if len(found) * len(piece) > MAX_SPELLINGS:
            return [UNREADABLE]
        found = [_followed(start, end) for start in found for end in piece]
        for parts, *_ in found:
            if len(parts) > MAX_SPELLINGS or sum(len(part) for part in parts if part is not None) > MAX_STRING_CHARS:
                return [UNREADABLE]
    return found


def _followed(start: Spelling, end: Spelling) -> Spelling:
    """`start` with `end` behind it, the two pieces that meet made one where both are written or both are unknown."""
    head, tail = start.parts, end.parts
    if head and tail:
        last, first = head[-1], tail[0]
        if last is None and first is None:
            tail = tail[1:]
        elif last is not None and first is not None:
            head, tail = head[:-1], (last + first, *tail[1:])
    return Spelling((*head, *tail), start.built or end.built)


def key_pattern(parts: Sequence[str | None]) -> str:
    """The regular expression of the texts that `parts` (`Spelling.parts`) can make, in its shortest form."""
    pattern = ""
    for part in parts:
        if part is not None:
            pattern += re.escape(part)
        elif not pattern.endswith(_WILDCARD):
            pattern += _WILDCARD
    return pattern


def could_spell(parts: Sequence[str | None], names: frozenset[str]) -> bool:
    """Whether the text that `parts` (`Spelling.parts`) make could be one of `names` once the run fills in the unknown
    ones. Without a written piece (`` `${file}${rank}` ``, chessboard-pieces' squares) it is as opaque as a name."""
    written = [part for part in parts if part is not None]
    if not any(written):
        return False
    if len(written) == len(parts):
        return "".join(written) in names
    length, start, end = sum(map(len, written)), parts[0] or "", parts[-1] or ""
    near = [name for name in names if len(name) >= length and name.startswith(start) and name.endswith(end)]
    if not near:
        return False  # without a pattern, which takes far longer to build than names take to compare
    pattern = re.compile(key_pattern(parts))
    return any(pattern.fullmatch(name) for name in near)


def could_be_handler(parts: Sequence[str | None]) -> bool:
    """Whether the text that `parts` make spells an inline handler's name, `on` and letters (`HANDLER`), by its written
    pieces: they are letters only and begin with `on` (`"on" + name`). A text whose start only the run knows
    (chernoff-basic's `r[m + "Norm"]`) is no handler by its pieces."""
    if any(part is not None and not re.fullmatch(r"[A-Za-z]*", part) for part in parts):
        return False
    head = parts[0] if parts else None
    if head is None:
        return False
    return head.lower().startswith("on") if None in parts else HANDLER.fullmatch(head) is not None


class _Scan:
    """One validation pass over a parsed JavaScript or TSX source."""

    def __init__(self, source: Source, library: str) -> None:
        self.source = source
        self.library = library
        self.module = library in TSX_LIBRARIES
        own_global = LIBRARY_GLOBALS.get(library)
        self.globals = GLOBALS | ({own_global} if own_global else set())
        self.findings: list[Finding] = []
        self.regions: Regions = find_regions(source)
        self.bindings: list[JsBinding] = js_bindings(source, source.root)
        self.references: list[JsReference] = js_references(source, source.root, self.bindings)
        self.resolved = {reference.visit.node.id: reference.binding for reference in self.references}
        self.token_bindings = {
            binding.node.id: binding.name
            for region in self.regions.theme_tokens
            for binding in self.bindings
            if region.statement is not None
            and binding.scope.type == "program"
            and region.statement.start <= source.char(binding.node.start_byte) < region.statement.end
        }
        """The top-level bindings the token lines make, by node, with their region's name."""
        self.holds_tag_string = False
        """Whether `check_text` met a word of `DENIED_TAG_STRINGS`."""
        self.tag_makers = DOM_TAG_MAKERS | TAG_MAKERS.get(library, {})
        self.tag_picks: dict[Spelling, bool | None] = {}
        """What `picks_tag` found."""
        self.sources: dict[tuple[int, bool], list[Node]] = {}
        """What `values` found, by the node's `id`, which the parsed tree keeps."""
        self.spelled: dict[int, list[Spelling]] = {}
        """What `spellings` found, by the node of the value or of the binding."""
        self.followed: list[int] = []
        """The names that `spellings` is reading, the innermost last."""
        self.held: dict[int, list[Spelling]] = {}
        """What it found that holds only while it reads the innermost one, or only for a use in the code when it reads
        none: it lacks texts of a name that isn't read to its end, or has those of names that are made from each other,
        which would read differently after it."""
        self.rounds: dict[int, list[Spelling]] = {}
        """What the first reading found of the names that another one came back to."""
        self.loops = 0
        """How often it came back to a name from another."""
        self.returns = 0
        """How often it came back to the innermost name, or took what it `held`."""
        self.kinds: dict[Spelling, KeyKind] = {}
        """What `key_kind` found."""

    # -- bookkeeping ---------------------------------------------------------------------

    def add(self, rule: str, message: str, node: Node | None, *, module: str | None = None) -> None:
        line = first_line(node) if node is not None else None
        self.findings.append(Finding(rule, message[:MAX_MESSAGE_CHARS], line, module))

    def result(self) -> list[Finding]:
        unique = dict.fromkeys(self.findings)
        return sorted(unique, key=lambda f: (f.line is None, f.line or 0, f.rule, f.message))

    def snippet(self, node: Node) -> str:
        return _snippet(self.source, node)

    def is_free(self, node: Node) -> bool:
        """Whether an identifier reads a name the file does not bind around it (a global)."""
        return node.id in self.resolved and self.resolved[node.id] is None

    def token_of(self, node: Node) -> str | None:
        """The token an identifier reads: the name, when it resolves to a token line's own binding, else None (a
        parameter or a local that shadows the token reads something else)."""
        binding = self.resolved.get(node.id)
        if binding is None or binding.node.id not in self.token_bindings:
            return None
        return binding.name

    def page_object(self, node: Node | None) -> str | None:
        """`window` or `document` when `node` is that free name, else None."""
        if node is None:
            return None
        node = js_unwrap(node)
        if node.type != "identifier" or not self.is_free(node):
            return None
        name = self.source.text(node)
        return name if name in PAGE_OBJECTS else None

    # -- SECURITY ------------------------------------------------------------------------

    def security(self) -> None:
        for reference in self.references:
            if not reference.bound:
                self.check_free(reference)
            self.check_library_value(reference.visit)
        for node in walk(self.source.root):
            kind = node.type
            if kind in ("member_expression", "subscript_expression"):
                self.check_member(node)
            elif kind in ("call_expression", "new_expression"):
                self.check_call(node)
            elif kind == "import":
                self.check_dynamic_import(node)
            elif kind == "meta_property":
                self.add("banned-call", "import.meta and new.target are not allowed", node)
            elif kind in ("import_statement", "export_statement"):
                self.check_module_statement(node)
            elif kind == "import_alias":  # TypeScript's `import f = a.b`, a member access in another syntax
                self.add("banned-import", "import ... = is not allowed; import from the allowlist", node)
            elif kind == "with_statement":
                self.add("banned-statement", "a with statement turns an object into scope; name what you read", node)
            elif kind == "this":
                self.check_this(node)
            elif kind in ("jsx_opening_element", "jsx_self_closing_element"):
                self.check_jsx_element(node)
            elif kind == "jsx_attribute":
                self.check_jsx_attribute(node)
            elif kind in ("pair_pattern", "shorthand_property_identifier_pattern"):
                self.check_destructured_key(node)
            elif kind == "pair":
                self.check_pair(node)
            if kind.endswith("identifier") or kind == "shorthand_property_identifier_pattern":
                if "\\" in self.source.text(node):
                    self.add("banned-name", "a name written with a \\u escape is not allowed; write its letters", node)
            if kind in ("string", "template_string", "jsx_text"):
                self.check_text(node)
            elif kind in COMMENTS:
                self.check_comment(node)
        if self.holds_tag_string:
            self.check_tag_places()
        self.check_directive()
        self.check_bindings()
        self.check_token_writes()
        self.check_alone()

    def check_free(self, reference: JsReference) -> None:
        node, name = reference.visit.node, reference.name
        if name in DENIED_NAMES:
            self.add("banned-name", f"'{name}' is not allowed: the plot reaches no {DENIED_NAMES[name]}", node)
        elif name not in self.globals:
            library = next((lib for lib, value in LIBRARY_GLOBALS.items() if value == name), None)
            if library is not None:
                self.add("banned-name", f"'{name}' is {library}'s global, which this page does not load", node)
            else:
                self.add("banned-name", f"'{name}' is neither bound by the code nor a global the page provides", node)
        elif name in PAGE_OBJECTS and not self.is_member_object(reference.visit):
            self.add("banned-name", f"'{name}' is only ever the object of a member access, as in {name}.name", node)
        elif name in TIMERS and not self.is_callee(node):
            self.add("banned-name", f"'{name}' is only ever called, with a function: {name}(() => ..., 100)", node)

    def is_member_object(self, visit: Visit) -> bool:
        """Whether the identifier of a visit is the object of a member access or index (`window.x`, `window[...]`)."""
        node: Node = visit.node
        parent = node.parent
        while parent is not None and parent.type == "parenthesized_expression":
            node, parent = parent, parent.parent
        if parent is None or parent.type not in ("member_expression", "subscript_expression"):
            return False
        inner = js_object(parent)
        return inner is not None and inner.id == node.id

    def check_member(self, node: Node) -> None:
        name = js_property(self.source, node)
        inner = js_object(node)
        owner = self.page_object(inner)
        if self.is_location(inner) and self.writer(node) is not None:
            message = f"a member of '.{LOCATION}' is never written: it navigates; build a new object instead"
            self.add("banned-statement", message, node)
        if name is None:
            index = node.child_by_field_name("index")
            if index is None:
                return
            if owner is not None:
                self.add("banned-name", f"{owner}[...] reads a member that code computes; name the member", node)
                return
            self.check_computed_key(index, node)
        if name in DENIED_MEMBERS:
            self.add("banned-name", f"the member '{name}' is not allowed: it leads to code, frames or the window", node)
        if (name in NAVIGATION_MEMBERS or name in URL_MEMBERS) and (writer := self.writer(node)) is not None:
            value = writer.child_by_field_name("right") if writer.type in _WRITES else None
            if name in NAVIGATION_MEMBERS or value is None or not self.drawn_url(value):
                message = f"'.{name}' is written only with a data URL the code drew (canvas.toDataURL())"
                if name in NAVIGATION_MEMBERS:
                    message = f"'.{name}' is never written: it navigates, submits or sets a cookie"
                self.add("banned-statement", message, node)
        if owner == WINDOW:
            if name == DATA_GLOBAL:
                self.add("banned-name", f"the data comes from {PLACEHOLDER}, never from {WINDOW}.{DATA_GLOBAL}", node)
            elif name not in WINDOW_MEMBERS:
                self.add(
                    "banned-name", f"'{WINDOW}.{name}' is not allowed; the plot reads only the render context", node
                )
            elif name not in WINDOW_WRITABLE and self.writer(node) is not None:
                self.add("banned-statement", f"'{WINDOW}.{name}' is the harness's and is never written", node)
        elif owner == DOCUMENT and name not in DOCUMENT_MEMBERS:
            self.add("banned-name", f"'{DOCUMENT}.{name}' is not allowed; the plot only finds and makes elements", node)
        elif inner is not None and js_unwrap(inner).type == "identifier":
            value = js_unwrap(inner)
            root = self.source.text(value)
            name = self.member_name(node)  # by a key in brackets too
            if root == "Object" and name not in OBJECT_MEMBERS:
                member = "Object[...]" if name is None else f"Object.{name}"
                self.add("banned-name", f"'{member}' is not allowed; use Object.keys, entries or assign", node)
            elif name is not None and name in (denied := self.library_denied(value)):
                self.add("banned-name", f"'{root}.{name}' {denied[name]}", node)

    def library_denied(self, node: Node) -> dict[str, str]:
        """The members a library may not lend, when `node` is the library itself: its global, or the name that a
        default or a namespace import gives a module; else {}."""
        if node.id not in self.resolved:
            return {}
        binding = self.resolved[node.id]
        if binding is None:
            return LIBRARY_DENIED.get(self.source.text(node), {})
        place = binding.node.parent
        if binding.kind != "import" or place is None or place.type == "import_specifier":
            return {}  # a named import is one export, such as a component
        return self.module_denied(binding.declaration)

    def module_denied(self, statement: Node) -> dict[str, str]:
        """The exports that the module of an import or export statement may not lend."""
        source = statement.child_by_field_name("source")
        specifier = js_string(self.source, source) if source is not None else None
        return MODULE_DENIED.get(specifier, {}) if specifier is not None else {}

    def specifier_name(self, specifier: Node) -> str | None:
        """The export that an import or export specifier names, before its alias (`preload` in `preload as p`)."""
        name = specifier.child_by_field_name("name")
        if name is None:
            return None
        return js_string(self.source, name) if name.type == "string" else self.source.text(name)

    def check_library_value(self, visit: Visit) -> None:
        """A library that has members it may not lend is the object of a member access with a name, or taken apart by
        names (`const { scaleLinear } = d3`), which `check_destructured_key` reads. Under another name, or by a key that
        code computes, they would go unread."""
        node = visit.node
        if not self.library_denied(node):
            return
        holder = _holder(node)
        name = self.source.text(node)
        if holder is not None and self.operator(holder) == "typeof":
            return  # a word, not the library
        if self.is_member_object(visit):
            if holder is None or self.member_name(holder) is not None:
                return
            hint = f"list the members the plot needs, as in {{ a: {name}.nameA, b: {name}.nameB }}[key]"
            self.add("banned-name", f"'{name}' takes no key that code computes; {hint}", node)
            return
        if holder is not None and (pattern := self.taken_apart(holder)) is not None:
            if all(part.type != "rest_pattern" for part in js_named(pattern)):
                return
        self.add("banned-name", f"'{name}' is only ever the object of a member access, as in {name}.name", node)

    def taken_apart(self, holder: Node) -> Node | None:
        """The object pattern that a declaration or an assignment gives its value to."""
        target = holder.child_by_field_name("name" if holder.type == "variable_declarator" else "left")
        return target if target is not None and target.type == "object_pattern" else None

    def taken_from(self, key: Node) -> Node | None:
        """The value that a declaration or an assignment takes `key` from, one key of its object pattern."""
        pattern = key.parent
        if pattern is not None and pattern.type == "object_assignment_pattern":  # `{ key = 1 }`
            pattern = pattern.parent
        holder = pattern.parent if pattern is not None else None
        if holder is None or self.taken_apart(holder) != pattern:
            return None
        value = holder.child_by_field_name("value") or holder.child_by_field_name("right")
        return js_unwrap(value) if value is not None else None

    def writer(self, node: Node) -> Node | None:
        """What writes to a member access: an assignment, an update, a `delete`, a loop that counts in it, or a pattern
        that takes a value apart into it. None where it is only read."""
        target, parent = _unwrapped_parent(node)
        if parent is None:
            return None
        if parent.type in ("update_expression", "array_pattern", "rest_pattern") or self.operator(parent) == "delete":
            return parent
        field = _TARGET_FIELDS.get(parent.type)
        written = parent.child_by_field_name(field) if field is not None else None
        return parent if written is not None and written.id == target.id else None

    def is_callee(self, node: Node) -> bool:
        """Whether a member access is what a call or a `new` calls."""
        target, parent = _unwrapped_parent(node)
        if parent is None or parent.type not in ("call_expression", "new_expression"):
            return False
        callee = parent.child_by_field_name("function") or parent.child_by_field_name("constructor")
        return callee is not None and callee.id == target.id

    def operator(self, node: Node) -> str | None:
        """The operator of a unary (`typeof`, `delete`, `!`) or a binary expression, None for any other node."""
        operands = ("unary_expression", "binary_expression")
        operator = node.child_by_field_name("operator") if node.type in operands else None
        return self.source.text(operator) if operator is not None else None

    def is_location(self, node: Node | None) -> bool:
        """Whether an expression reads a member named `location`, by any text that its key can be."""
        node = js_unwrap(node) if node is not None else None
        index = node.child_by_field_name("index") if node is not None and node.type == "subscript_expression" else None
        if node is None or index is None:
            return node is not None and js_property(self.source, node) == LOCATION
        return any(spelling.text == LOCATION for spelling in self.spellings(index))

    def check_call(self, node: Node) -> None:
        name = self.callee_name(node)
        arguments = js_arguments(node)
        method = self.method_of(node)
        if method in TIMERS:
            first = js_unwrap(arguments[0]) if arguments else None
            if first is None or not (first.type in FUNCTION_LITERALS or self.is_local_function(first)):
                message = (
                    f"{method} runs only a function written in place or declared in the file; a string runs as code"
                )
                self.add("banned-call", message, node)
        if name in TAG_CREATORS or method in TAG_METHODS or name in JSX_RUNTIME:
            position = 1 if name.endswith("NS") or method == "createElementNS" else 0
            tags = self.spellings(arguments[position]) if len(arguments) > position else [OPAQUE]
            if any(map(_is_denied_tag, tags)):
                self.add("banned-call", "an element that runs code, loads a resource or submits is not allowed", node)
            elif name in TAG_CREATORS and any(tag.text is None for tag in tags):
                self.add("banned-call", f"{name} takes the tag as a literal", node)
            elif any(map(_is_unread_tag, tags)) and (self.library == "d3" or method not in ("append", "insert")):
                self.add("banned-call", UNREAD_TAG, node)  # without D3 these two are the page's, which write a text
        if method in WRITE_METHODS and name != method:
            self.add("banned-call", f".{method}() writes markup that runs; build the elements instead", node)
        if method in ATTRIBUTE_SETTERS and arguments and name != method:  # a member's setter, not a function `attr`
            if len(arguments) == 1:  # Highcharts' `el.attr({ href: url })` sets every key as an attribute
                self.check_written_source(arguments[0], node, attribute=True)
            else:
                self.check_attribute_write(node, method, arguments)
        if name == "Object.assign" and arguments and js_unwrap(arguments[0]).type != "object":
            for written in arguments[1:]:  # onto an existing value, maybe an element; a fresh `{}` target is data
                self.check_written_source(written, node, attribute=False)
            if self.is_location(arguments[0]):
                self.add("banned-call", f"Object.assign writes onto a '.{LOCATION}'; start it with a fresh {{}}", node)
        if name in MUTATING_OBJECT_CALLS and arguments and self.token_root(arguments[0]) is not None:
            token = self.token_root(arguments[0])
            self.add("banned-statement", f"the theme token {token} is read only; copy it before changing it", node)
        self.check_page_function(node, name, arguments)
        self.check_callee(node)
        function = node.child_by_field_name("function")
        inner = js_object(js_unwrap(function)) if function is not None else None
        token = self.token_root(inner) if inner is not None else None
        if token is not None and (method is None or method in MUTATING_METHODS):
            self.add("banned-statement", f"the theme token {token} is read only; copy it before changing it", node)

    def check_callee(self, call: Node) -> None:
        """A function whose calls have a rule is called by its name in place, where that rule sees it: not through
        `.call`, `.apply` or `.bind`, nor out of a choice (`(up ? a.up : a.down)(v)` takes functions without one)."""
        callee = call.child_by_field_name("function") or call.child_by_field_name("constructor")
        direct = js_unwrap(callee) if callee is not None else None
        held = js_object(direct) if direct is not None and self.member_name(direct) in CALL_WRAPPERS else None
        stack = [js_unwrap(held)] if held is not None else [direct] if direct is not None else []
        while stack:
            current = stack.pop()
            if choices := self.choices(current):
                stack += map(js_unwrap, choices)
                continue
            name = self.source.text(current) if current.type == "identifier" else self.member_name(current)
            in_place = held is None and direct is not None and current.id == direct.id  # the other rules know its name
            if current.type not in CALLEE_TYPES or not (
                in_place or (name not in RULED_FUNCTIONS and self.may_call(current))
            ):
                message = (
                    "a function is called by its name in place, as in el.attr(...); through .call, .apply, .bind or "
                    "another expression no rule of its name would see it"
                )
                self.add("banned-call", message, call)
                return

    def check_page_function(self, call: Node, name: str, arguments: list[Node]) -> None:
        """A call or `new` of a member that only the page's objects have: a function of the window that runs, loads or
        opens something, or a method with which its location navigates. A text has a `replace` too, with two arguments.
        A member named `location` may be a text of the data or the page's address, which ignores the second argument, so
        nothing replaces in it, by a key that only the run knows either, before `String(...)` makes it a text."""
        callee = call.child_by_field_name("function") or call.child_by_field_name("constructor")
        member = js_unwrap(callee) if callee is not None else None
        if member is not None and name in PAGE_FUNCTIONS and not self.is_free(member):  # `const { open } = view`
            message = f"'{name}(...)' reads as a function of the window; give a function of your own another name"
            self.add("banned-name", message, call)
        if member is None or member.type not in ("member_expression", "subscript_expression"):
            return
        method, inner = self.member_name(member), js_object(member)
        if self.page_object(inner) is not None or (inner is not None and js_unwrap(inner).type == "this"):
            return  # `check_member` and `check_this` know these receivers and say more
        if method in PAGE_FUNCTIONS:
            message = f"'.{method}(...)' is a function of the window; give a function of your own another name"
            self.add("banned-name", message, call)
        elif method in NAVIGATION_METHODS and name != "Object.assign":
            own = "; only Object.assign is allowed" if method == "assign" else ""
            self.add("banned-call", f"'.{method}(...)' navigates the page{own}", call)
        elif method in ("replace", None) and self.is_location(inner):
            hint = f'make the data a text first, as in String(d.{LOCATION}).replace(/_/g, " ")'
            self.add("banned-call", f"'.{LOCATION}.replace(...)' may navigate the page; {hint}", call)
        elif method == "replace" and len(arguments) == 1:
            self.add("banned-call", "'.replace(...)' navigates the page with one argument; a text takes two", call)

    def method_of(self, call: Node) -> str | None:
        """The member a call calls (`append` in `svg.append("g")`, `createElement` in `React.createElement(...)`), or
        the name of a plain call (`createElement` imported from React); None otherwise."""
        if call.type != "call_expression":
            return None
        function = call.child_by_field_name("function")
        unwrapped = js_unwrap(function) if function is not None else None
        if unwrapped is None:
            return None
        if unwrapped.type == "identifier":
            return self.source.text(unwrapped)
        # `el["setAttribute"](...)` calls the member it names, as `el.setAttribute(...)` does (Copilot review of #12473)
        if unwrapped.type in ("member_expression", "subscript_expression"):
            return self.member_name(unwrapped)
        return None

    def callee_name(self, call: Node) -> str:
        """The dotted name a call or `new` calls, an index that literals decide read as the member it names
        (`d3["create"]` is `d3.create`, `document["createElement"]` is `document.createElement`); `""` for a callee code
        computes."""
        name = js_callee(self.source, call)
        if name is not None:
            return name
        function = call.child_by_field_name("function" if call.type == "call_expression" else "constructor")
        parts: list[str] = []
        current = js_unwrap(function) if function is not None else None
        for _ in range(1000):  # a chain of members; the bound only guards a pathological file
            if current is None or current.type not in ("member_expression", "subscript_expression"):
                break
            member = self.member_name(current)
            inner = js_object(current)
            if member is None or inner is None:
                return ""
            parts.append(member)
            current = js_unwrap(inner)
        if current is None or current.type != "identifier":
            return ""
        return ".".join([self.source.text(current), *reversed(parts)])

    def binding_value(self, node: Node) -> Node | None:
        """The value a name was declared with (`const tag = "iframe"`), for a name that resolves to a declarator."""
        binding = self.resolved.get(node.id) if node.type == "identifier" else None
        declaration = binding.declaration if binding is not None else None
        if declaration is None or declaration.type != "variable_declarator":
            return None
        name = declaration.child_by_field_name("name")
        if name is None or name.type != "identifier":
            return None
        return declaration.child_by_field_name("value")

    def is_const(self, node: Node) -> bool:
        """Whether a name resolves to a `const` declaration, which no later write can change."""
        binding = self.resolved.get(node.id) if node.type == "identifier" else None
        return binding is not None and binding.kind == "const"

    def spellings(self, node: Node) -> list[Spelling]:
        """Every text that a value can be: the one place that follows a value for the rules that compare a key, a tag
        or an attribute's name. It reads literals, what puts them together, either branch of a choice, and a name by
        every value the file gives it. Each value is read once and kept, and all its uses are judged alike: what lacks
        the texts of a name that isn't read to its end is `held` only until it is. Names that are made from each other
        are read a second time, with what the first reading found."""
        node = js_unwrap(node)
        binding = self.resolved.get(node.id) if node.type == "identifier" else None
        bindings = [] if binding is None else self.declarations[binding.name, binding.scope.id]
        place = bindings[0].node.id if bindings else node.id
        if place in self.followed:
            if place == self.followed[-1]:
                self.returns += 1
                return self.rounds.get(place, [OPAQUE])
            if self.loops < MAX_LOOPS:
                self.loops += 1
                return self.rounds.setdefault(place, [OPAQUE])
            message = "names are made from each other too often to follow them; make each text from names of its own"
            self.add("banned-name", message, None)
            return [UNREADABLE]
        if place in self.spelled:
            return self.spelled[place]
        if place in self.held:
            self.returns += 1
            return self.held[place]
        loops, returns, held = self.loops, self.returns, self.held
        if bindings:
            self.followed.append(place)
            self.held = {}
            found = _distinct(self.name_spellings(bindings))
            if place in self.rounds:
                self.rounds[place], self.held = found, {}
                found = list(dict.fromkeys(found + _distinct(self.name_spellings(bindings))))
                del self.rounds[place]
            self.followed.pop()
            self.returns, self.held = returns, held  # the name is read to its end, so its own returns leave no gap
        else:
            found = _distinct(self.value_spellings(node))
        whole = (loops, returns) == (self.loops, self.returns)
        (self.spelled if whole else self.held)[place] = found
        return found

    @cached_property
    def declarations(self) -> dict[tuple[str, int], list[JsBinding]]:
        """The bindings of each name in one scope, where a `var` may be declared again, also beside a parameter."""
        found: dict[tuple[str, int], list[JsBinding]] = {}
        for binding in self.bindings:
            found.setdefault((binding.name, binding.scope.id), []).append(binding)
        return found

    def name_spellings(self, bindings: list[JsBinding]) -> list[Spelling]:
        """What a name can be: the value of a `const`, and of any other name each text that the file gives it, beside
        one that only the run knows (a loop's, a caller's). A `+=` puts its text between two unknown ones."""
        found: list[Spelling] = []
        for binding in bindings:
            declared = binding.declaration.child_by_field_name("name")
            value = binding.declaration.child_by_field_name("value")
            if declared is not None and value is not None and declared.id == binding.node.id:
                found += self.spellings(value)
                if binding.kind == "const":
                    return found
            for writer in self.writers.get(binding.node.id, []):
                field = "value" if writer.type in _TSX_PARAMETERS else "right"
                right = writer.child_by_field_name(field) if writer.type != "for_in_statement" else None
                operator = writer.child_by_field_name("operator")
                if right is not None and operator is not None and self.source.text(operator) == "+=":
                    found += joined([[OPAQUE], self.spellings(right), [OPAQUE]])
                elif right is not None:
                    found += self.spellings(right)
        # the digits of a counter are in no name that a rule knows
        return [*(spelling for spelling in found if spelling.built or _has_letter(spelling)), OPAQUE]

    def value_spellings(self, node: Node) -> list[Spelling]:
        """What an expression can be (`spellings`)."""
        text = self.source.text(node) if node.type == "number" else js_string(self.source, node)
        if text is not None:
            return [_written(text)]
        if node.type == "template_string":
            return joined(self.template_spellings(child) for child in node.children)
        if node.type == "call_expression":
            return self.call_spellings(node)
        if choices := self.choices(node):
            return [spelling for choice in choices for spelling in self.spellings(choice)]
        terms: list[Node] = []
        while self.operator(node) == "+" and len(sides := self.sides(node)) == 2:
            terms.append(sides[1])  # a chain of `+` grows to the left, and a long one is no deep one
            node = js_unwrap(sides[0])
        if terms:
            return joined(self.spellings(term) for term in (node, *reversed(terms)))
        if node.type in FUNCTION_LITERALS or node.type == "class":
            return [UNREADABLE._replace(function=True)]
        return [OPAQUE if node.type in VALUE_TYPES else UNREADABLE]

    def sides(self, node: Node, *fields: str) -> list[Node]:
        """The two sides of a binary expression, or the other two `fields` of a node."""
        sides = [node.child_by_field_name(field) for field in fields or ("left", "right")]
        return [side for side in sides if side is not None]

    def choices(self, node: Node) -> list[Node]:
        """What an expression gives one of: the branches of a ternary, the sides of `||`, `&&` and `??`, and what a `=`
        assigns (`const i = last[key] = 0`); else []."""
        if node.type == "ternary_expression":
            return self.sides(node, "consequence", "alternative")
        if node.type == "assignment_expression":
            return self.sides(node, "right")
        return self.sides(node) if self.operator(node) in CHOICES else []

    def template_spellings(self, child: Node) -> list[Spelling]:
        """What a piece of a template can be: its text, what fills a gap, nothing for a quote mark. An escape reads as
        any text."""
        if child.type == "string_fragment":
            return [_written(self.source.text(child))]
        if child.type == "template_substitution":
            filled = js_named(child)
            return self.spellings(filled[0]) if len(filled) == 1 else [OPAQUE]
        return [OPAQUE] if child.type == "escape_sequence" else [_written("")]

    def call_spellings(self, node: Node) -> list[Spelling]:
        """What a call can return: the text of `String(...)`, `[...].join(...)` and `String.fromCharCode(...)` where
        literals decide it. Another string builder's, and what a method makes of a written text, is refused as a key."""
        method, arguments = self.method_of(node), js_arguments(node)
        function = node.child_by_field_name("function")
        receiver = js_object(js_unwrap(function)) if function is not None else None
        inner = js_unwrap(receiver) if receiver is not None else None
        if method == "String" and inner is None and len(arguments) == 1:
            return self.spellings(arguments[0])
        if method == "join" and inner is not None and inner.type == "array" and len(arguments) <= 1:
            items = js_named(inner)
            separator = self.spellings(arguments[0]) if arguments else [_written(",")]
            pieces = [piece for item in items for piece in (separator, self.spellings(item))]
            if sum(child.type == "," for child in inner.children) == len(items) - 1:  # a hole has a separator too
                return [Spelling(text.parts, built=text.text is None) for text in joined(pieces[1:])]
        if method in ("fromCharCode", "fromCodePoint") and inner is not None and self.source.text(inner) == "String":
            codes = [js_number(self.source, item) for item in arguments]
            # `fromCharCode` takes the low 16 bits of a number
            points = [int(code) & (0xFFFF if method == "fromCharCode" else -1) for code in codes if code is not None]
            whole = all(0 <= point <= 0x10FFFF and not 0xD800 <= point <= 0xDFFF for point in points)
            if whole and len(points) == len(codes):
                return [_written("".join(map(chr, points)))]
        written = inner is not None and any(_has_letter(spelling) for spelling in self.spellings(inner))
        given = node.child_by_field_name("arguments")  # `js_arguments` leaves out a tagged template's
        builds = method in STRING_BUILDERS or (method == "toString" and given is not None and js_named(given))
        return [UNREADABLE] if builds or (written and method not in TEXT_NUMBERS) else [OPAQUE]

    def text_of(self, node: Node) -> str | None:
        """The one text a value is, when literals decide it."""
        found = self.spellings(node)
        return found[0].text if len(found) == 1 else None

    def texts_of(self, node: Node) -> list[str]:
        """Every text a value can be, when literals decide each; [] when the run decides one."""
        texts = [spelling.text for spelling in self.spellings(node)]
        return [text for text in texts if text is not None] if None not in texts else []

    def drawn_url(self, value: Node) -> bool:
        """Whether a value is a data URL the code drew: a `toDataURL()` call, or a `const` declared with one."""
        value = js_unwrap(value)
        if value.type == "identifier":
            inner = self.binding_value(value)
            return self.is_const(value) and inner is not None and self.drawn_url(inner)
        return value.type == "call_expression" and self.method_of(value) == DRAWN_URL

    def is_local_function(self, node: Node) -> bool:
        """Whether a name is a function the file declares (`function draw() {}`, `const draw = () => ...`) and never
        writes again, so a timer cannot be handed a string under its name."""
        binding = self.resolved.get(node.id) if node.type == "identifier" else None
        if binding is None:
            return False
        if binding.kind == "function" and binding.declaration.type in (
            "function_declaration",
            "generator_function_declaration",
        ):
            return binding.node.id not in self.writers and binding.name not in self.var_names
        value = self.binding_value(node)
        return binding.kind == "const" and value is not None and js_unwrap(value).type in FUNCTION_LITERALS

    @cached_property
    def var_names(self) -> frozenset[str]:
        """The names that a `var` declares, which may be another declaration of a function's name."""
        return frozenset(binding.name for binding in self.bindings if binding.kind == "var")

    @cached_property
    def writers(self) -> dict[int, list[Node]]:
        """What writes each name beside its declaration (`writer`), also a parameter's default, by the binding's node. One
        walk over the nodes that write: to ask each name for its parents takes long in a deep tree."""
        found: dict[int, list[Node]] = {}
        for node in walk(self.source.root):
            field = "argument" if node.type == "update_expression" else _TARGET_FIELDS.get(node.type)
            targets = js_named(node) if node.type in ("array_pattern", "rest_pattern") else []
            if field is not None and (target := node.child_by_field_name(field)) is not None:
                targets = [target]
            for name in map(js_unwrap, targets):
                binding = self.resolved.get(name.id)
                found.setdefault(name.id if binding is None else binding.node.id, []).append(node)
        return found

    def check_attribute_write(self, node: Node, method: str, arguments: list[Node]) -> None:
        """`el.setAttribute("href", v)`, `sel.attr("src", v)`, `sel.property("src", v)`: a URL attribute or member takes
        only a data URL the code drew, and a navigation attribute nothing."""
        position = 1 if method == "setAttributeNS" else 0
        if len(arguments) <= position + 1:
            return
        names = self.texts_of(arguments[position])
        if not names:
            # A name code computes could be any of them; no catalogue file computes one (Copilot review of #12473).
            self.add("banned-call", f"{method} takes the name it writes as a literal", node)
            return
        for name in sorted(set(names)):  # every name a ternary may pick, not only the first
            self.check_written_name(name, arguments[position + 1], node, attribute=method != PROPERTY_SETTER)

    def check_written_name(self, name: str, value: Node | None, node: Node, *, attribute: bool) -> None:
        """One name a write sets on an element, as an attribute (`setAttribute`, D3's and Highcharts' `attr`, any case)
        or as a property (`Object.assign(el, {...})`): a navigation, a form's target, a cookie or a frame's document
        never; a URL only as a data URL the code drew; markup by a hidden name never; an inline handler never as an
        attribute, which compiles its string, and as a property only with a function written in place."""
        key = name.strip()
        folded = key.lower()
        if (
            folded in NAVIGATION_ATTRIBUTES
            or key in NAVIGATION_MEMBERS
            or (attribute and folded in {"location", "cookie"})
        ):
            self.add(
                "banned-call", f"'{key}' is never set: it navigates, submits, sets a cookie or holds a document", node
            )
        elif folded in URL_ATTRIBUTES or key in URL_MEMBERS:
            if value is None or not self.drawn_url(value):
                message = f"'{key}' takes only a data URL the code drew (canvas.toDataURL())"
                self.add("banned-call", message, node)
        elif key in MARKUP_MEMBERS or key == REACT_MARKUP:
            self.add("banned-call", f"'{key}' set by its name writes markup that runs; write the elements", node)
        elif attribute and HANDLER.fullmatch(key):
            self.add("banned-call", f"the attribute '{key}' compiles its text as code; add a listener instead", node)
        elif not attribute and re.fullmatch(r"on[a-z]+", key):
            literal = value is not None and js_unwrap(value).type in FUNCTION_LITERALS
            if not literal:
                self.add("banned-call", f"'{key}' takes only a function written in place", node)

    def check_written_source(self, source: Node, node: Node, *, attribute: bool) -> None:
        """The names an object writes onto an element: an `Object.assign` source or a Highcharts `attr({...})` object, a
        `const` that holds one, and the objects spread into it (Copilot review of #12473: `Object.assign(el, { href:
        url })` set what `el.href = url` may not)."""
        stack = [source]
        for _ in range(100):  # objects lead to objects; the bound only guards a pathological file
            if not stack:
                return
            current = js_unwrap(stack.pop())
            if current.type == "identifier" and self.is_const(current):
                value = self.binding_value(current)
                if value is not None:
                    stack.append(value)
                continue
            if current.type != "object":
                continue
            for part in js_named(current):
                if part.type == "spread_element":
                    stack += js_named(part)[:1]
                elif part.type == "shorthand_property_identifier":
                    self.check_written_name(self.source.text(part), part, node, attribute=attribute)
                elif part.type == "method_definition":
                    method_name = part.child_by_field_name("name")
                    if method_name is not None and method_name.type == "property_identifier":
                        self.check_written_name(self.source.text(method_name), part, node, attribute=attribute)
                elif part.type == "pair":
                    key, value = part.child_by_field_name("key"), part.child_by_field_name("value")
                    if key is None:
                        continue
                    if key.type == "computed_property_name":
                        inner = js_named(key)
                        names = self.texts_of(inner[0]) if inner else []
                    elif key.type == "property_identifier":
                        names = [self.source.text(key)]
                    else:
                        names = [text] if (text := js_string(self.source, key)) is not None else []
                    for name in names:
                        self.check_written_name(name, value, node, attribute=attribute)

    def check_computed_key(self, index: Node, node: Node) -> None:
        """No spelling of a key that code computes is a member of `DENIED_MEMBERS` or could be one of
        `DENIED_MEMBER_STRINGS` or React's `dangerouslySetInnerHTML`, and one that the scan can't read is refused. A
        written key (`el[k] = v`) and an object literal's computed key (`{ [k]: v }`, which `Object.assign` or a spread
        can write onto an element) must not be able to spell a name of `WRITE_CHECKED` or an inline handler either. A
        key that is called has a rule of its own (`may_call`)."""
        spellings = self.spellings(index)
        kinds = [self.key_kind(spelling) for spelling in spellings]
        if any(kind.member for kind in kinds):
            message = "a key built from strings could name a member that leads to code; name the key"
            self.add("banned-name", message, node)
        elif any(kind.write for kind in kinds) and (node.type == "pair" or self.writer(node) is not None):
            message = "a write by a key built from strings could set a URL, markup or a handler; name the member"
            self.add("banned-statement", message, node)
        elif self.is_callee(node) and not self.may_call(node):
            message = (
                "a call by a key that code computes could reach a function of the page; name the function, or keep "
                "your own in one const: const own = { a: ..., b: ... }; own[key](...)"
            )
            self.add("banned-name", message, node)
        elif any(spelling.built for spelling in spellings):
            message = "a key from a string builder, a list or very many texts could name any member; name the key"
            self.add("banned-name", message, node)

    def key_kind(self, spelling: Spelling) -> KeyKind:
        """What a key with this spelling could be. A short written piece with an unknown one beside it (`` d[`s${i}`] ``,
        a table's numbered column) fits many names, so such a key is compared with the fewest names it can be."""
        if spelling not in self.kinds:
            self.kinds[spelling] = KeyKind(
                member=spelling.text in DENIED_MEMBERS
                or could_spell(spelling.parts, DENIED_MEMBER_STRINGS | {REACT_MARKUP}),
                write=could_spell(spelling.parts, WRITE_CHECKED) or could_be_handler(spelling.parts),
            )
        return self.kinds[spelling]

    def may_call(self, member: Node) -> bool:
        """Whether a call may go by the key of a member access. The one text that literals decide is the function's name,
        which has the rules of that name (`method_of`), and of several none may be a name with a rule. What only the run
        knows takes a function out of an array or an object that the file made itself."""
        index = member.child_by_field_name("index")
        texts = [spelling.text for spelling in self.spellings(index)] if index is not None else []
        if None not in texts:
            return len(texts) <= 1 or RULED_FUNCTIONS.isdisjoint(texts)
        holder = js_object(member)
        made = js_unwrap(holder) if holder is not None else None
        if made is not None and self.is_const(made) and (value := self.binding_value(made)) is not None:
            made = js_unwrap(value)
        if made is None or made.type != "call_expression":
            return made is not None and made.type in ("array", "object")
        return self.method_of(made) == "map" or self.callee_name(made) == "Object.fromEntries"

    def member_name(self, node: Node) -> str | None:
        """The member an access reads: the name after its dot, or the key in its brackets when literals decide it."""
        index = node.child_by_field_name("index") if node.type == "subscript_expression" else None
        return js_property(self.source, node) if index is None else self.text_of(index)

    def token_root(self, node: Node) -> str | None:
        """The token a value's chain starts from (`t` in `t.palette[0]`, `window.ANYPLOT_TOKENS` in
        `window.ANYPLOT_TOKENS.ink`), else None."""
        first: Node | None = None
        current = js_unwrap(node)
        for _ in range(1000):  # a chain of members and indexes; the bound only guards a pathological file
            inner = js_object(current)
            if inner is None:
                break
            first, current = current, js_unwrap(inner)
        if current.type != "identifier":
            return None
        token = self.token_of(current)
        if token is not None:
            return token
        if self.source.text(current) == WINDOW and self.is_free(current) and first is not None:
            prop = js_property(self.source, first)
            return f"{WINDOW}.{prop}" if prop in TOKEN_GLOBALS else None
        return None

    def check_dynamic_import(self, node: Node) -> None:
        parent = node.parent
        if parent is not None and parent.type == "call_expression":
            self.add("banned-call", "import(...) loads code at run time; the plot loads none", parent)

    def check_module_statement(self, node: Node) -> None:
        source_node = node.child_by_field_name("source")
        if node.type == "export_statement" and source_node is None:
            if not self.module:
                self.add("banned-import", "a classic script exports nothing; the harness runs it as it stands", node)
            return
        if not self.module:
            global_name = LIBRARY_GLOBALS.get(self.library)
            message = f"a {self.library} snippet imports nothing; the library is the page's global {global_name}"
            self.add("banned-import", message, node, module=UNKNOWN_MODULE)
            return
        if any(child.type == "import_require_clause" for child in js_named(node)):
            self.add("banned-import", "import ... = require(...) is not allowed; import from the allowlist", node)
            return
        specifier = js_string(self.source, source_node) if source_node is not None else None
        if specifier is None:
            return
        if package_of(specifier) is None:
            allowed = ", ".join(sorted(packages()))
            message = f"the module '{specifier}' is not available; a MUI X snippet imports only from {allowed}"
            if specifier.startswith((".", "/")) or ":" in specifier:
                message = "relative, absolute, node: and URL imports are not allowed; import a package by its name"
            self.add("banned-import", message[:MAX_MESSAGE_CHARS], node, module=module_label(specifier))
        denied = self.module_denied(node)
        for part in walk(node) if denied else ():
            name = self.specifier_name(part) if part.type in ("import_specifier", "export_specifier") else None
            if name is not None and name in denied:
                message = f"'{name}' of {specifier} {denied[name]}"
                self.add("banned-import", message, part, module=module_label(specifier))

    def check_this(self, node: Node) -> None:
        if not _own_this(node):
            self.add("banned-name", "'this' outside a function is the window; name what you read", node)
            return
        holder = _holder(node)
        if _is_object_of(node, holder):
            assert holder is not None
            # In every context, known or not: a method handed to a browser callback (`addEventListener("load", o.m)`, a
            # timer, a promise) runs with the window as `this` (Copilot review of #12473, second round). No catalogue
            # file reads a window-only member or a computed key on `this`; `this.chart`, `this.point` and `this.x` stay.
            name = js_property(self.source, holder)
            if name in DENIED_NAMES:
                self.add("banned-name", f"'this.{name}' is not allowed: the plot reaches no {DENIED_NAMES[name]}", node)
            elif name is None:
                self.add("banned-name", "this[...] may read the window by a computed key; name the member", node)
            elif name in PAGE_OBJECTS:
                message = f"'this.{name}' may read the page's {name} past its rules; name what you read"
                self.add("banned-name", message, node)
        elif not self.this_is_known(node):
            message = "'this' here may be the window (a function called without a receiver); pass what you need"
            self.add("banned-name", message, node)

    def this_is_known(self, node: Node) -> bool:
        """Whether `this` at `node` is an element, a chart or an object, never the window (review of JS-3).

        In a classic script a plain function called without a receiver (`g()`, an array's
        `map` or `forEach`, a timer, D3's `call`) sees the window as `this`. It is known where
        the function that binds it is a method or a class member; the value of an object's
        key (a library callback: Highcharts' `load` and `formatter`, Chart.js' callbacks); a
        callback of `THIS_BINDING_METHODS` (D3's `each` and `on`); or a function declared, or
        bound to a `const`, whose name the file only hands to those (`events: { load:
        drawAll }`). Elsewhere `this` may be read through a member it names, never as a
        value. An arrow function reads its surroundings' `this`.
        """
        owner = _this_owner(node)
        if owner is None:
            return False
        if owner.type in ("method_definition", "class_body", "class_static_block"):
            return True
        holder = _holder(owner)
        if holder is None:
            return False
        if holder.type == "pair" or (holder.type == "arguments" and self.binds_this(holder.parent)):
            return True
        name: Node | None = None
        if owner.type in ("function_declaration", "generator_function_declaration"):
            name = owner.child_by_field_name("name")
        elif holder.type == "variable_declarator" and self.declaration_kind(holder) == "const":
            name = holder.child_by_field_name("name")
        return name is not None and name.type == "identifier" and self.only_handed_on(name)

    def binds_this(self, call: Node | None) -> bool:
        """Whether a call runs its callback with `this` set (`THIS_BINDING_METHODS` on any receiver)."""
        return call is not None and call.type == "call_expression" and self.method_of(call) in THIS_BINDING_METHODS

    def declaration_kind(self, declarator: Node) -> str | None:
        """`const`, `let` or `var` of a `variable_declarator`."""
        return next((binding.kind for binding in self.bindings if binding.declaration.id == declarator.id), None)

    def only_handed_on(self, name: Node) -> bool:
        """Whether every read of the function `name` binds hands it to a caller that sets `this`: as an object's value
        (`{ load: drawAll }`, `{ drawAll }`) or as an argument of `THIS_BINDING_METHODS`."""
        for reference in self.references:
            binding = reference.binding
            if binding is None or binding.node.id != name.id:
                continue
            read = reference.visit.node
            holder = _holder(read)
            if read.type == "shorthand_property_identifier":
                continue
            if holder is not None and holder.type == "pair":
                value = holder.child_by_field_name("value")
                if value is not None and js_unwrap(value).id == read.id:
                    continue
            if holder is not None and holder.type == "arguments" and self.binds_this(holder.parent):
                continue
            return False
        return True

    def check_pair(self, node: Node) -> None:
        key = node.child_by_field_name("key")
        text = None
        if key is not None and key.type == "computed_property_name":
            inner = js_named(key)
            if inner:  # `{ ["dangerously" + "SetInnerHTML"]: ... }` (Copilot review of #12473)
                self.check_computed_key(inner[0], node)
            return
        if key is not None:
            text = self.source.text(key) if key.type == "property_identifier" else js_string(self.source, key)
        if text == REACT_MARKUP:
            self.add("banned-call", "dangerouslySetInnerHTML runs markup from a string; write the elements", node)

    def check_jsx_element(self, node: Node) -> None:
        """A tag is its own text where it begins with a small letter or has a namespace, and any other name is a value of
        the file: a component, or a text, which is read like the tag of a call (`spellings`)."""
        name = node.child_by_field_name("name")
        if name is None or name.type not in ("identifier", "jsx_namespace_name"):
            return
        text = self.source.text(name)
        own = name.type == "jsx_namespace_name" or "a" <= text[:1] <= "z"
        tags = [_written(text)] if own else self.spellings(name)
        if any(map(_is_denied_tag, tags)):
            self.add("banned-call", "an element that runs code, loads a resource or submits is not allowed", node)
        elif any(map(_is_unread_tag, tags)):
            self.add("banned-call", UNREAD_TAG, node)

    def check_jsx_attribute(self, node: Node) -> None:
        named = js_named(node)
        if named and self.source.text(named[0]) == "dangerouslySetInnerHTML":
            self.add("banned-call", "dangerouslySetInnerHTML runs markup from a string; write the elements", node)

    def check_destructured_key(self, node: Node) -> None:
        """A key of an object pattern (`const { key } = value`, `{ "key": own }`, `{ [key]: own }`) takes what a member
        access of that name reads, from a library too."""
        key = node.child_by_field_name("key") if node.type == "pair_pattern" else node
        text = None
        if key is not None and key.type == "computed_property_name":
            if inner := js_named(key):
                self.check_computed_key(inner[0], node)
                text = self.text_of(inner[0])
        elif key is not None:
            text = (
                self.source.text(key)
                if key.type in ("property_identifier", "shorthand_property_identifier_pattern")
                else js_string(self.source, key)
            )
            if text in DENIED_MEMBERS:
                message = f"the member '{text}' is not allowed: it leads to code, frames or the window"
                self.add("banned-name", message, node)
        library = self.taken_from(node)
        denied = self.library_denied(library) if library is not None else {}
        if library is None or not denied:
            return
        name = self.source.text(library)
        if text is None:
            self.add(
                "banned-name", f"'{name}' takes no key that code computes; name the member, as in {name}.name", node
            )
        elif text in denied:
            self.add("banned-name", f"'{name}.{text}' {denied[text]}", node)

    def check_text(self, node: Node) -> None:
        value = string_text(self.source, node)
        if node.type != "jsx_text" and value in DENIED_MEMBER_STRINGS:
            self.add("banned-name", f"the member name '{value}' is not allowed as a string either", node)
        if node.type != "jsx_text" and value.rsplit(":", 1)[-1].strip().lower() in DENIED_TAG_STRINGS:
            self.holds_tag_string = True
        if len(value) > MAX_STRING_CHARS:
            message = f"string literal of {len(value)} characters; the limit is {MAX_STRING_CHARS}"
            self.add("string-length", message, node)
        if value not in NAMESPACES and _URL_IN_TEXT.search(value):
            self.add("url-literal", "URL or file literal; the plot reads only its data", node)
        if _MARKUP.search(value):
            self.add("markup-code", "markup that runs code or loads a resource is not allowed in a string", node)
        if _DIRECTIVE_TEXT.search(value):
            self.add("savefig-target", "the orientation directive belongs on its own comment line, once", node)

    def check_tag_places(self) -> None:
        """Every place that makes an element says its tag in writing (module docstring, "A word that is also a tag").
        Nothing is followed: a place is the name of a maker or an option wherever the file holds it, a JSX tag, or
        markup, and one that doesn't show a harmless tag is a finding."""
        refused = {finding.line for finding in self.findings if finding.rule == "banned-call"}
        message = (
            "the code holds a word that is also a script's or a frame's tag, so nothing known only at run time may "
            "stand where an element could be made: write a tag as a literal, name a function of your own table "
            "(`const f = fs[key]`), read a column with `row[COLUMN]`, rename a data key that can name a tag"
        )
        markup = (
            "the code holds a word that is also a script's or a frame's tag, so markup is strings and numbers in "
            "writing, without a value that the run decides: append the elements and set such a value as their text"
        )
        calls: dict[int, Node] = {}
        writes: dict[int, Node] = {}  # noted on the way down, because a node finds its parent only from the root
        for node in walk(self.source.root):
            if node.type in ("call_expression", "new_expression"):
                callee = node.child_by_field_name("function") or node.child_by_field_name("constructor")
                if callee is not None:
                    calls[js_unwrap(callee).id] = node
            elif node.type in _WRITES:
                target = node.child_by_field_name("left")
                if target is not None:
                    writes[target.id] = node
            if self.leaves_tag_open(node, calls.get(node.id), writes.get(node.id)):
                spot = node.child_by_field_name("property") or node  # the member's own line in a chain of calls
                name = js_property(self.source, node) or self.key_name(node)
                if first_line(spot) not in refused:
                    self.add("banned-call", markup if name in {*MARKUP_MEMBERS, *MARKUP_CALLS} else message, spot)

    def leaves_tag_open(self, node: Node, call: Node | None, write: Node | None) -> bool:
        """Whether a node makes an element without showing a harmless tag. `call` is the call whose callee it is, and
        `write` the assignment whose target it is."""
        kind = node.type
        if self.holds_makers(node):  # only ever read by a written name, which is a place of its own
            holder = _holder(node)
            return holder is None or not _is_object_of(node, holder) or js_property(self.source, holder) is None
        if kind in ("member_expression", "subscript_expression"):
            name, index = js_property(self.source, node), node.child_by_field_name("index")
            if name in self.tag_makers:
                return not self.call_shows_tag(call, name, js_object(node))
            value = write.child_by_field_name("right") if write is not None else None
            plain = value is None or write is None or write.type == "assignment_expression"
            if name is not None or index is None:  # what `+=` adds shows markup, but no tag
                return self.gives_open(name, value if plain or name in MARKUP_MEMBERS else None)
            return call is not None or self.computed_gives_open(index, value, plain)  # the key may name any maker
        if kind in ("identifier", "shorthand_property_identifier"):
            name = self.source.text(node)
            if name in self.tag_makers and self.is_import(node):
                return not self.call_shows_tag(call, name, node)
            return kind != "identifier" and self.gives_open(name, None)
        if kind in ("enum_declaration", "internal_module", "module"):  # an object in another syntax
            return True
        if kind == "import_specifier":  # an alias hides the name
            return len(js_named(node)) > 1 and self.key_name(node) in {*self.tag_makers, "default"}
        if kind in ("shorthand_property_identifier_pattern", "pair_pattern"):
            return self.key_name(node) in {*self.tag_makers, None}
        if kind in ("pair", "field_definition", "public_field_definition", "method_definition"):
            key, value = self.key_node(node), node.child_by_field_name("value")
            if key.type == "computed_property_name":
                return self.computed_gives_open(js_named(key)[0], value)
            return self.gives_open(self.key_name(node), value)
        if kind == "jsx_attribute":
            option, *values = js_named(node)
            name = self.source.text(option)
            if values and values[0].type == "jsx_expression":
                values = js_named(values[0])
            makes = self.is_tag_option(name) and name != "type"  # an attribute `type` belongs to an input or a filter
            return makes and bool(values) and not self.option_shows_tag(values[0])
        if kind in ("jsx_opening_element", "jsx_self_closing_element"):
            tag = node.child_by_field_name("name")
            if tag is None or (tag.type == "identifier" and "a" <= self.source.text(tag)[:1] <= "z"):
                return False  # a fragment, or a written tag, which `check_jsx_element` reads
            return not self.is_written_tag(tag, components=True)
        if kind == "array":  # a name and its value, as `Object.fromEntries` takes them
            pair = js_named(node)
            if len(pair) != 2:
                return False
            names = [one for one in self.values(pair[0]) if one.type not in (*JS_LITERALS, "object", "array")]
            picks = {self.picks_tag(spelling) for one in names for spelling in self.spellings(one)}
            if True in picks:
                return not self.option_shows_tag(pair[1])
            # A name only the run knows is a point's in most pairs, and an object beside it may name its column "Script".
            return None in picks and self.library in TAG_OPTIONS and self.is_denied_tag(pair[1])
        if kind not in JS_STRINGS:
            return False
        pieces = [_GAP if part.type == "template_substitution" else self.source.text(part) for part in node.children]
        text = js_unescape("".join(pieces[1:-1]))
        if text is None or _OPEN_TAG.search(text) is not None:
            return True
        if text not in self.tag_makers and not self.is_tag_option(text):
            return False
        holder = _holder(node)  # a key or an index is no place of its own: its pair or its member answers for it
        is_key = holder is not None and js_unwrap(self.key_node(holder)) == node
        return not is_key and (holder is None or holder.type != "computed_property_name")

    def gives_open(self, name: str | None, value: Node | None) -> bool:
        """Whether a member or an option of this name takes a tag or markup and gets a value that doesn't show it."""
        if name in MARKUP_MEMBERS:
            return value is None or not self.shows_markup(value)
        return self.is_tag_option(name) and not self.option_shows_tag(value)

    def computed_gives_open(self, key: Node, value: Node | None, plain: bool = True) -> bool:
        """`gives_open` for a key that code computes: it counts as every name that one of its texts could spell. A key
        that only the run knows is a table's or a list's in most plots (`row[k]`, `next[i]`), so it is open only when
        it gets a denied tag in writing. A write that isn't `plain` adds the value to what is there."""
        for spelling in self.spellings(key):
            picks = self.picks_tag(spelling)
            if picks or spelling.built:
                if not plain or not self.option_shows_tag(value):
                    return True
            elif picks is None and self.library in TAG_OPTIONS:
                if any(map(self.is_denied_tag, self.option_values(value))):
                    return True
        return False

    def picks_tag(self, key: Spelling) -> bool | None:
        """Whether a key's text could be the name of a maker or of an option that takes a tag, None when only the run
        knows it."""
        if key not in self.tag_picks:
            names = frozenset({*self.tag_makers, *TAG_OPTIONS.get(self.library, ())})
            opaque = None in key.parts and not any(key.parts)
            self.tag_picks[key] = None if opaque else could_spell(key.parts, names) or self.is_tag_option(key.text)
        return self.tag_picks[key]

    def values(self, value: Node, *, joined: bool = False) -> list[Node]:
        """The expressions that a value is one of: what a `const` was declared with, either side of a choice and,
        `joined`, the parts that `+` or a template puts together. `spellings` reads texts, and this finds the functions
        and the components beside them. What takes too long to follow stays the name or the expression it is. Remembered,
        because every place in a file can share one long value."""
        declared = self.binding_value(js_unwrap(value)) if self.is_const(js_unwrap(value)) else None
        start = declared if declared is not None else value
        if (start.id, joined) not in self.sources:
            self.sources[start.id, joined] = self.follow(start, joined) or [start]
        return self.sources[start.id, joined]

    def follow(self, value: Node, joined: bool) -> list[Node] | None:
        """`values`, None for what takes too long."""
        found: list[Node] = []
        stack = [value]
        for _ in range(200 if joined else 20):
            if not stack:
                return found
            current = js_unwrap(stack.pop())
            declared = self.binding_value(current) if self.is_const(current) else None
            if declared is not None:
                stack.append(declared)
            elif choices := self.choices(current):
                stack += choices
            elif joined and current.type == "binary_expression":
                stack += js_named(current)
            elif joined and current.type == "template_string":
                stack += [js_named(part)[0] for part in current.children if part.type == "template_substitution"]
            else:
                found.append(current)
        return None

    def shows_markup(self, value: Node) -> bool:
        """Whether markup stands there in writing: strings, whose tags are read where they stand, and numbers, joined or
        chosen from. What a call or a member gives could hold any tag."""
        shown = {"string", "unary_expression", *JS_LITERALS}
        return all(part.type in shown for part in self.values(value, joined=True))

    def call_shows_tag(self, call: Node | None, name: str, receiver: Node | None) -> bool:
        """Whether a maker is called where it stands with a harmless tag in writing, or with none. Only D3's makers that
        call a function for the element, and React's, take a function; the others read one as text."""
        arguments = call.child_by_field_name("arguments") if call is not None else None
        position = self.tag_makers[name]
        if position is None or arguments is None or arguments.type != "arguments":  # a tagged template has others
            return False
        given = js_named(arguments)[: position + 1]
        components = name in ("append", "insert", "join") or (receiver is not None and self.is_import(receiver))
        if any(argument.type == "spread_element" for argument in given):
            return False
        if len(given) <= position:
            return True
        if name in MARKUP_CALLS:
            return self.shows_markup(given[position])
        return self.is_written_tag(given[position], components=components)

    def option_values(self, value: Node | None) -> list[Node | None]:
        """The values that an option gives: its own, or those of an object of tags."""
        value = js_unwrap(value) if value is not None else None
        if value is None or value.type != "object":
            return [value]
        return [part.child_by_field_name("value") for part in js_named(value)]

    def option_shows_tag(self, value: Node | None) -> bool:
        """Whether an option's value is a harmless tag in writing, or an object of them."""
        values = self.option_values(value)
        return all(one is not None and self.is_written_tag(one, components=self.module) for one in values)

    def is_denied_tag(self, value: Node | None) -> bool:
        """Whether a value is, or can be, a denied tag in writing."""
        return value is not None and any(map(_is_denied_tag, self.spellings(value)))

    def is_written_tag(self, value: Node, *, components: bool) -> bool:
        """Whether a value is a harmless tag in writing: a literal, a choice between them or a `const` declared with
        one; with `components`, also a function or a class, one the file declares and never writes to, or an import."""
        return not self.is_denied_tag(value) and all(
            one.type in JS_LITERALS
            or js_string(self.source, one) is not None
            or (components and self.is_component(one))
            for one in self.values(value)
        )

    def is_component(self, node: Node) -> bool:
        binding = self.resolved.get(node.id)
        if binding is not None:
            return binding.kind in ("import", "function", "class") and binding.name not in self.written_names
        library = js_object(node)  # React's own, such as `React.Fragment`
        if library is None or not (self.is_import(library) and self.holds_makers(library)):
            return node.type in FUNCTION_LITERALS or node.type == "class"
        return self.source.text(library) not in self.written_names

    def is_import(self, node: Node) -> bool:
        binding = self.resolved.get(node.id)
        return binding is not None and binding.kind == "import"

    def is_tag_option(self, name: str | None) -> bool:
        options = TAG_OPTIONS.get(self.library, frozenset())
        return name is not None and (name in options or (self.module and _COMPONENT_OPTION.fullmatch(name) is not None))

    def key_node(self, node: Node) -> Node:
        """What names a pair, a field, a method, an import or a member, the node itself when nothing else does."""
        fields = ("key", "name", "property", "index")
        return next((key for field in fields if (key := node.child_by_field_name(field)) is not None), node)

    def key_name(self, node: Node) -> str | None:
        """The name that a pair, a field, a method or an import is written with, None for one that code computes."""
        key = self.key_node(node)
        if key.type == "computed_property_name":
            return None
        return js_string(self.source, key) if key.type == "string" else self.source.text(key)

    def holds_makers(self, node: Node) -> bool:
        """Whether a node is a library itself (its global, a namespace import, React's default import) or a prototype."""
        if node.type == "member_expression":
            return js_property(self.source, node) == "prototype"
        if node.id not in self.resolved:
            return False
        binding = self.resolved[node.id]
        if binding is None:
            return self.library in TAG_MAKERS and self.source.text(node) == LIBRARY_GLOBALS.get(self.library)
        source = binding.declaration.child_by_field_name("source")
        place = binding.node.parent.type if binding.node.parent is not None else ""
        is_react = source is not None and self.source.text(source)[1:].startswith("react")
        return place == "namespace_import" or (place == "import_clause" and is_react)

    @cached_property
    def written_names(self) -> set[str]:
        """Every name inside the left side of an assignment, and every `var`, which a second declaration can fill."""
        names = {binding.name for binding in self.bindings if binding.kind == "var"}
        end = 0
        for node in walk(self.source.root):  # a target comes first in its statement, so its names follow at once
            if node.type in _WRITES or node.type in ("for_in_statement", "update_expression"):
                target = node.child_by_field_name("left") or node.child_by_field_name("argument")
                end = max(end, target.end_byte if target is not None else 0)
            elif node.start_byte < end and not node.children:
                names.add(self.source.text(node))
        return names

    def check_comment(self, node: Node) -> None:
        text = self.source.text(node)
        if not _DIRECTIVE_TEXT.search(text):
            return
        own = {directive.line for directive in self.regions.directives if directive.comment}
        if text.startswith("/*") or first_line(node) not in own:
            self.add("savefig-target", "the orientation directive belongs on its own comment line, once", node)

    def check_directive(self) -> None:
        directives = self.regions.directives
        if not directives:
            self.add("savefig-target", "no //# anyplot-orientation directive; keep the one the code had", None)
        elif len(directives) > 1:
            self.add("savefig-target", "more than one orientation directive; keep the first one alone", None)

    def check_bindings(self) -> None:
        """Token names bound at the top level by their own line alone (a parameter or a local of the same name
        shadows the token inside its function and leaves it as it is); the page's objects and the library global
        never at the top level; `loadUserData` never bound."""
        own_global = LIBRARY_GLOBALS.get(self.library)
        protected_top = PAGE_OBJECTS | ({own_global} if own_global else set())
        token_names = set(self.token_bindings.values())
        for binding in self.bindings:
            name, node = binding.name, binding.node
            top = binding.scope.type == "program"
            if top and name in token_names and node.id not in self.token_bindings:
                self.add("banned-statement", f"the theme token {name} is bound only by its own line", node)
            if top and name in protected_top:
                self.add(
                    "banned-statement", f"'{name}' may not be bound at the top level, where the tokens read it", node
                )
            if name == PLACEHOLDER_FUNC:
                self.add("banned-statement", f"'{PLACEHOLDER_FUNC}' is the loader's and may not be bound", node)
            if name in RULED_OBJECTS:
                message = f"'{name}' is the page's own object, whose functions have rules; give yours another name"
                self.add("banned-statement", message, node)

    def check_token_writes(self) -> None:
        """A token is never written, updated or deleted, by its name or through a member (`t.pageBg = ...`)."""
        for node in walk(self.source.root):
            if node.type in _WRITES:
                target = node.child_by_field_name("left")
            elif node.type == "update_expression":
                target = node.child_by_field_name("argument")
            elif node.type == "unary_expression":
                operator = node.child_by_field_name("operator")
                target = node.child_by_field_name("argument")
                if operator is None or self.source.text(operator) != "delete":
                    continue
            else:
                continue
            if target is None:
                continue
            token = self.token_root(target)
            if token is not None and not token.startswith(f"{WINDOW}."):
                self.add("banned-statement", f"the theme token {token} is read only; copy it before changing it", node)
            elif token is not None:
                self.add("banned-statement", f"'{token}' is the harness's and is never written", node)

    def check_alone(self) -> None:
        """Every protected statement (a token line, the placeholder) has its lines to itself.

        Another statement on the same line would ride inside the protected region: the edit
        applier protects whole lines, and the loader replaces only the placeholder statement,
        so `const data = loadUserData(); const sample = [...]` would keep the sample. A trailing comment is fine.
        """
        protected: list[tuple[str, Span | None]] = [
            (f"the theme token {region.name}", region.statement) for region in self.regions.theme_tokens
        ]
        protected += [("the placeholder", region.statement) for region in self.regions.placeholders]
        top = statements(self.source.root)  # protected statements are top-level ones, so their neighbours are too
        ends = [last_line(node) for node in top]
        for what, span in protected:
            if span is None:
                continue
            for node in top[bisect_left(ends, span.first_line) :]:
                if first_line(node) > span.last_line:
                    break
                if self.source.char(node.start_byte) <= span.start < self.source.char(node.end_byte):
                    continue  # the statement itself
                self.add("banned-statement", f"{what} shares its line with other code; give it lines of its own", node)
                break

    # -- ADAPTATION ----------------------------------------------------------------------

    def adaptation(self, original_palette: list[str]) -> None:
        self.check_placeholder()
        for node in walk(self.source.root):
            if node.type in ("call_expression", "new_expression"):
                name = self.callee_name(node)
                if RNG_DRAWS.match(name):
                    self.add("rng", f"random data generation '{name}' is not allowed; the data comes from data", node)
            elif node.type == "array" and (node.parent is None or node.parent.type != "array"):
                count = self.numbers_in(node)
                if count > MAX_LITERAL_NUMBERS:
                    message = (
                        f"literal with {count} numeric values; the limit is {MAX_LITERAL_NUMBERS}, data comes from data"
                    )
                    self.add("literal-data", message, node)
        self.check_palette(original_palette)
        self.check_imports()

    def check_placeholder(self) -> None:
        count = len(self.regions.placeholders)
        if count != 1:
            self.add(
                "placeholder-count", f"expected exactly one top-level '{PLACEHOLDER}' statement, found {count}", None
            )
        for reference in self.references:
            node = reference.visit.node
            if reference.name != PLACEHOLDER_FUNC:
                continue
            call = node.parent
            declarator = call.parent if call is not None else None
            statement = declarator.parent if declarator is not None else None
            if not (
                call is not None
                and call.type == "call_expression"
                and statement is not None
                and statement.parent is not None
                and statement.parent.type == "program"
                and is_placeholder(self.source, statement)
            ):
                message = f"'{PLACEHOLDER_FUNC}' is only allowed in the top-level statement '{PLACEHOLDER}'"
                self.add("placeholder-use", message, node)

    def numbers_in(self, node: Node) -> int:
        count = 0
        stack = [node]
        while stack:
            current = stack.pop()
            for item in js_named(current):
                item = js_unwrap(item)
                if js_number(self.source, item) is not None:
                    count += 1
                elif item.type == "array":
                    stack.append(item)
        return count

    def check_palette(self, original_palette: list[str]) -> None:
        original = [colour.upper() for colour in original_palette]
        extension = [colour.upper() for colour in IMPRINT if colour.upper() not in set(original)]
        palette_bindings = [binding for binding in self.bindings if binding.name in IMPRINT_NAMES]
        assigned: dict[str, int] = {}
        for binding in palette_bindings:
            name, declaration = binding.name, binding.declaration
            value = declaration.child_by_field_name("value") if declaration.type == "variable_declarator" else None
            pattern = declaration.child_by_field_name("name") if declaration.type == "variable_declarator" else None
            if value is None or pattern is None or pattern.type != "identifier":
                self.add("palette-prefix", f"'{name}' holds the palette and may only be declared plainly", binding.node)
                continue
            assigned[name] = assigned.get(name, 0) + 1
            if assigned[name] > 1:
                self.add("palette-prefix", f"{name} is declared again; keep one literal palette", binding.node)
                continue
            entries = self.palette_entries(value)
            if entries is None:
                self.add("palette-prefix", f"{name} must be an array of colour literals", binding.node)
            elif entries[: len(original)] != original:
                message = f"{name} must keep the {len(original)} original palette entries in order"
                self.add("palette-prefix", message, binding.node)
            elif len(entries) > len(original) + len(extension):
                limit = len(original) + len(extension)
                message = f"{name} has {len(entries)} entries, more than the {limit} colours the palette has"
                self.add("palette-prefix", message, binding.node)
            elif entries[len(original) :] != extension[: len(entries) - len(original)]:
                next_positions = ", ".join(extension[:3]) or "none left"
                message = f"{name} may only be extended with the next Imprint positions ({next_positions})"
                self.add("palette-prefix", message, binding.node)
        for node in walk(self.source.root):
            target: Node | None = None
            if node.type in _WRITES:
                target = node.child_by_field_name("left")
            elif node.type == "call_expression":
                function = node.child_by_field_name("function")
                unwrapped = js_unwrap(function) if function is not None else None
                if unwrapped is not None and js_property(self.source, unwrapped) in MUTATING_METHODS:
                    target = js_object(unwrapped)
            if target is None:
                continue
            root = js_root(target)
            if root.type == "identifier" and self.source.text(root) in IMPRINT_NAMES:
                name = self.source.text(root)
                self.add("palette-prefix", f"{name} is changed in place; extend the literal palette instead", node)

    def palette_entries(self, value: Node) -> list[str] | None:
        node = js_unwrap(value)
        if node.type != "array":
            return None
        entries: list[str] = []
        for item in js_named(node):
            text = js_string(self.source, js_unwrap(item))
            if text is None or not _HEX.fullmatch(text):
                return None
            entries.append(text.upper())
        return entries

    def check_imports(self) -> None:
        """A module of an allowlisted package that the image does not export, or a name MUI X 9 removed."""
        for module in self.regions.imports:
            specifier = module.specifier
            if specifier is None or package_of(specifier) is None:
                continue
            node = self.import_node(module.span.first_line)
            if specifier not in specifiers():
                message = f"the module '{specifier}' is not in the image's MUI X; import from a module it exports"
                self.add("unavailable-import", message[:MAX_MESSAGE_CHARS], node)
                continue
            for name in module.names:
                if name in REMOVED_EXPORTS:
                    message = f"'{name}' is not exported by MUI X 9; use {REMOVED_EXPORTS[name]}"
                    self.add("unavailable-import", message, node)

    def import_node(self, line: int) -> Node | None:
        return next(
            (
                node
                for node in self.source.root.named_children
                if node.type == "import_statement" and first_line(node) == line
            ),
            None,
        )
