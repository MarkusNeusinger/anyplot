"""Two-profile AST validator of the plot pipeline (docs/concepts/agent-network.md, "Adapt and validate").

The SECURITY profile runs on the normalised catalogue original (eligibility, `validate_original`)
and on every adapted working form (`validate_security`); the ADAPTATION profile runs on adapted
code only. The two SECURITY entries differ in one construct alone, an example dataset the
original loads from scikit-learn or seaborn ("Example datasets" below). Both profiles
return an empty list for valid code and never raise on invalid code: a syntax error (also
the usual ones the parser accepts, such as a module-level `return`), an oversize file or a
string that is not UTF-8 text is itself a `Finding`. Only `library` makes
`validate_security` raise `ValueError`: an id outside the catalogue, or a catalogue
library without a Python profile (`LIBRARY_IMPORTS`: matplotlib, seaborn, plotnine, altair,
pygal, letsplot, plotly and bokeh; the other languages have their own), because that is a
caller bug, not a property of the code.

The validator is one guardrail layer, not the boundary: the sandbox (no egress, read-only
root, no environment) and the loader substitution are the others. Its job is to make the
adapter's output boring: a fixed import surface, no reflection, no I/O, one data source.

Decisions this module takes where the design leaves room:

* **The code is parsed, never compiled.** The check runs inside the service, and past the parser
  Python's compiler bounds neither its time nor its memory by the size of the code. The parser
  (`syntax.py`) finds nearly every syntax error. `_Scan.blocker` adds those that a model
  plausibly writes and only a later pass of the compiler reports: a `return`, `break`, or
  `continue` in the wrong place and a repeated keyword or parameter. Any other fails in the
  sandbox, like an error at run time. A syntax tree that is too deep (`MAX_NESTING`) and a
  module path that is too long (`MAX_PATH_CHARS`) are refused before a rule reads the code.
* **Import surface.** COMMON plus the science stack (`scipy.{stats, interpolate, signal,
  cluster.hierarchy, spatial, optimize, special, integrate, ndimage, fft, linalg,
  constants}`, `sklearn` without `datasets`, `statsmodels.{api, nonparametric, tsa,
  graphics}`) plus, for matplotlib and seaborn, `matplotlib`, `seaborn` and the bundled
  `mpl_toolkits.{mplot3d, axes_grid1, axisartist}`; for plotnine that matplotlib stack,
  `plotnine` and `mizani` (its scales and formatters, which 6 catalogue files import);
  for altair `altair` and `PIL.Image`, which 184 catalogue files use to pad the PNG
  vl-convert wrote (the import surfaces were walked on 2026-10-24 and the walk was
  adversarially checked on 2026-10-25, `agentic/specs/261024-agent-all-libraries.md`;
  `vl_convert` itself stays out: altair reaches it internally, and its own functions read
  files and open sockets for `<image>` hrefs). The checks' routes are closed by name: an
  image mark (`mark_image`, `Url*`, the `url=` keyword, `Chart.from_dict` and `from_json`
  in altair's profile, `LIBRARY_BANS`), whose `file://` href vl_convert's SVG renderer
  reads from disk in native code the audit hook never sees; the narwhals frame
  `alt.limit_rows` hands out, whose `.implementation.to_native_namespace()` is the pyarrow
  module; VegaFusion's `transformed_data`; and plotnine's `.environment`, the captured
  namespace every plot carries, whose `.namespace["os"]` is the `os` module as a value.
  pygal gets `pygal` and `cairosvg` (its PNG writer, which 98 catalogue files import
  directly), lets-plot gets `lets_plot` (surveys of 2026-10-24, drafts and spikes of
  2026-10-26, `agentic/specs/261024-agent-all-libraries.md`, step 1c); `xml.etree`, PIL
  and cairocffi stay out of pygal's surface and PIL out of lets-plot's, so the catalogue
  files that post-process the SVG or composite the PNG stay blocked. libcairo writes
  pygal's PNG with its own `fopen`, which the render guard never sees, so the closures
  matter more there: cairosvg's modules that read any path or URL or write any file
  (`parser`, `surface`, `url`, `image`, `css`, `features`, `test_api`, the re-exported
  `Path` and the `ROOT` instance, banned on their module in `MODULE_ESCAPES`), cairocffi
  reached as `.cairo` with its `ffi`, `dlopen` and file surfaces, cairosvg's other
  writers (`svg2pdf`, `svg2ps`, `svg2eps`, `svg2svg`, `SURFACES`) and fetchers, and
  pygal's renderers that open a browser or hand out the live tree, its `getattr` by
  string (`cut`), its `str.format` (`template`) and its config merge (`_update`), all in
  pygal's `LIBRARY_BANS`; `etree`, pygal's ElementTree proxy, is banned on every
  receiver (`UNSAFE_SUBMODULES`), and so are `cssselect2`, `tinycss2`, `webencodings` and
  `cairocffi` (`ESCAPE_ATTRIBUTES`): cssselect2 `eval`s the selectors it compiles, and a
  forged token object handed to its compiler reaches an unquoted slot of that code (the
  pygal spike of 2026-10-26). lets-plot's geocoding, map tiles, settings and browser
  launcher are denied imports and banned submodules, its writers (`to_png`, `to_svg`,
  `to_pdf`), browser hook (`setup_show_ext`), import-by-name proxy (`LazyModule`) and
  geocoders are `UNSAFE_HELPERS`, the proxies it hands out (`png`, `palettable`,
  `geopandas`) `ESCAPE_ATTRIBUTES`, and `LetsPlot.set`, `LetsPlot.setup_show_ext` and
  `lets_plot.cfg` `MODULE_ESCAPES`. The four extra scipy modules,
  `statsmodels.graphics` and the toolkits were admitted after the readiness sweep showed
  them behind most of the catalogue's benign import blocks; each was walked for file or
  network helpers and has none. The pure computing modules of the standard library
  (`warnings`, `typing`, `calendar`, `decimal`, `fractions`, `zoneinfo`, `enum`,
  `dataclasses`, `operator`, `bisect`, `heapq`, `numbers`, `cmath`) and
  `scipy.{fft, linalg, constants}` were admitted by the owner (2026-10-10) for FFTs and
  similar work; the walk behind them is at `COMMON_IMPORTS`, and the names it found are
  banned below. `contourpy` joined the plotnine, altair, pygal and bokeh profiles on
  2026-12-17 (owner decision, `docs/decisions/2026-12-17-contourpy-joins-the-chat.md`),
  whose catalogue files compute contour paths with it: a walk of contourpy 1.3.3 found
  computation on numpy arrays alone (the generators, enums, converters and dechunkers; the
  generator's threads are threads, not processes, and its private `_write_cache` prints to
  stdout), except `contourpy.util`, whose test renderers `save` through matplotlib's
  savefig or bokeh's `export_png` and `show` a window. `contourpy.util` is not loaded by
  `import contourpy`; it is banned as an import and, as defence in depth, as an attribute
  (on its module, `MODULE_ESCAPES`). Third-party plotting
  helpers (cartopy, qrcode, wordcloud, matplotlib_venn, squarify, adjustText) stay banned:
  they are not in the agents image, and admitting one is an owner decision, not a
  validator default. A `banned-import`
  message names the module and what to use instead (`IMPORT_ALTERNATIVES`), and the
  finding carries a label of the path for the attribution log (`Finding.module`): its
  longest prefix in the closed vocabulary `LOGGED_MODULES`, else `?`. An import path
  is code the model wrote, so a path outside the vocabulary (a word from the data
  written as a module name) never reaches the log.
* **Re-exports and private names.** An allowed module can hand out a module the import
  rules keep out (`statistics.sys`, `enum.bltns`, which is `builtins`,
  `dataclasses.inspect`) or a private helper that runs `exec` (`dataclasses._FuncBuilder`).
  So the names in `ESCAPE_ATTRIBUTES` are banned as attributes on any object and as
  `from` imports, and a private name (one leading underscore) is banned on anything an
  import bound, and as a `from` import. Both are banned as a component of an import
  path below its root too, where an alias would hide them from the attribute check
  (`import scipy.fft._backend as backend`). No catalogue file uses either. A banned object
  can also sit under a name no ban lists (pygal binds `types.FunctionType` as
  `config.callable`), so a test walks every public attribute path from the admitted modules
  and fails on each one that reaches, by identity, an object these rules ban, a member of a
  module they ban, or a frame (`test_no_admitted_module_hands_out_a_banned_object`); CI runs
  it with every plotting library installed, and the names it found are banned below.
* **Exec, process and import-by-name routes through allowed modules** (review of
  2026-10-14: `np.testing.measure("...")` compiled and ran any string). A survey of every
  public function of the allowed packages for `exec`, `eval`, `compile`, `subprocess`,
  sockets, `urlopen`, `import_module` and pickle, and of every module they hand out as an
  attribute, found three kinds of route, each closed structurally. Whole submodules that
  test, build, start programs or import by name (`UNSAFE_SUBMODULES`: `testing`, `tests`,
  `distutils`, `backends`, `animation`, `texmanager`, `sphinxext`, pandas' `computation`,
  statsmodels' `x13` and `iolib`, ...) are banned like `ESCAPE_ATTRIBUTES`, and a test pins
  that every public first-level submodule of numpy, pandas, matplotlib, seaborn,
  scikit-learn, the toolkits and the admitted statsmodels packages is reviewed as safe or
  banned, so an upgrade that adds one fails until someone looks. Single helpers elsewhere
  (`UNSAFE_HELPERS`: `test()`, which runs pytest, `add_newdoc` and `import_module`, which
  import by name, `switch_backend`, `TexManager`, the seaborn and statsmodels fetchers,
  `print_*` canvas writers, `x13_*` runners, and the runtime class/namespace builders
  `Enum` and its kin, `namedtuple`, `NamedTuple`, `make_dataclass` and `SimpleNamespace`,
  which attach a member whose name need not be a literal, past the dunder rule) are banned
  like `BANNED_ATTRIBUTES`. Modules
  re-exported as attributes (`mpl.tempfile`, `mpl.logging`, pickle, pkgutil, pydoc,
  `sklearn.<module>.scipy`, ...) joined `ESCAPE_ATTRIBUTES`. And an attribute path resolved
  through an import must stay inside the import surface: `import scipy.stats` binds `scipy`,
  so `scipy.datasets.face()` is a finding (`_check_attribute_surface`).
* **Settings that start programs** (`rc-key`). matplotlib starts LaTeX for `text.usetex`
  and the `pgf.*` settings, ffmpeg or ImageMagick for `animation.*`, Ghostscript for
  `ps.usedistiller`, and imports the module `backend` names, as pandas does for
  `plotting.backend`. A string literal shaped like a dotted settings key that names one is a
  finding anywhere; in a settings position (an `rcParams` subscript, a key of a settings
  dict, a `**{...}` keyword) a bare `backend` or `usetex` is too, while the word "backend"
  in a list of labels passes. Settings are written only with keys the rule can read:
  `rcParams` (and its two default copies) is subscripted with a literal when written, or
  `.update`d with a dict literal of literal keys, and is never a value; `rc_context` and
  every `rc=` take such a dict and no settings file (`fname`); `style.context` takes such a
  dict or a style name, never a path to a style sheet; `rc(group, **kw)` takes a
  literal group and checks each `group.keyword`. The keywords `usetex=` and `backend=` are
  banned on every call (`banned-keyword`), and so are the cache and spill directories of
  scikit-learn and joblib (`memory=`, `temp_folder=`, `cachedir=`), which write to a path
  on the machine that runs the exported code; the value "TeX" (`ismath="TeX"`) is a finding,
  and a savefig `format=` other than "png" is a `savefig-target` finding. A key built at
  run time still passes; the render harness's audit hook refuses the process it would start.
* **A module is never a value.** A name bound by `import X [as Y]` may only be the
  receiver of an attribute (`calendar.month_abbr`); as a value (`[calendar][0]`,
  `f(dataclasses)`, `c = collections`) it would reach the attribute checks through an
  expression the resolver cannot follow, so `c._locale` would pass the private-name
  rule. No catalogue file uses a module as a value. A module reached through an
  attribute chain (`[np.lib][0]`) or a `from` import cannot be told from a plain value
  without importing it, so the dangerous private names the walk found are in
  `ESCAPE_ATTRIBUTES` as well. A path that leads to a `MODULE_ESCAPES` entry
  (`matplotlib.cbook`, `cbook` after `from matplotlib import cbook`, an alias of either,
  annotated ones included) is never a value either: only a receiver, a callee or the value
  of a plain alias the resolver follows (the second opinion of 2026-11-02).
* **Attribute names are banned outright, on any object.** `.format`, `.eval`, `.query`,
  `.show`, `.use`, `.load`, `.read_*`, `.to_csv` and the rest are findings wherever they
  appear, called or not, because the receiver's type is not knowable without executing
  (`f = pd.read_csv; f(path)` and `x = df; x.eval(...)` have to fail too). The price is
  a false positive on a column accessed as an attribute (`df.load`, `df.read_count`):
  the message says to subscript instead, and the single repair does. `.use` is wider
  than the design's `matplotlib.use` because `matplotlib.style.use` accepts paths and
  URLs; `.io` and `ExcelWriter` are added for `pandas.io.common.get_handle` and the
  Excel writer, and `open_memmap`, `imsave`, `to_filehandle`, `open_file_cm`,
  `rc_params_from_file` and the rarer pandas writers for the remaining file paths of
  numpy, matplotlib and pandas; the design's list names none of them. The one exception
  is lets-plot's spec builders ("lets-plot" below).
* **Import paths are checked component by component** against the same name sets, so
  an alias cannot drop a banned component: `import pandas.io.common as common` and
  `import numpy.lib.format as fmt` are findings although `common.get_handle` and
  `fmt.open_memmap` no longer spell `.io` or `.format`.
* **Module paths are resolved through import aliases** (`import numpy as np`,
  `import matplotlib.pyplot as plt`, `from numpy import random`, plus one level of
  `name = <module chain>` assignment). The resolver drives the RNG rule and the
  messages; the security bans do not depend on it.
* **`os` is allowed only as the THEME block uses it.** Every occurrence of a name bound
  by `import os [as X]` must be the receiver of `X.getenv("ANYPLOT_THEME", ...)` or
  `X.environ.get("ANYPLOT_THEME", ...)` with the literal first argument, at most two
  positional arguments and no keyword other than `default`. `from os import ...` is a
  banned import, and nothing else binds a name `import os` binds (`def os` under
  `functools.wraps`, `import textwrap as os`, an `except` or `match` capture, a
  parameter): each would hand the theme block another object's `getenv`. Note `__file__`
  is a dunder, so the catalogue's `sys.path` guard fails twice (`sys` and `__file__`); the
  normaliser strips that guard before eligibility.
* **Identifiers.** Python's syntax tree keeps many identifiers as plain strings on a node: an
  imported name and its alias, an `except` name, a capture, a type parameter, the keyword of
  a class pattern. The name rules read them all. `IDENTIFIER_FIELDS` lists every such field
  of every node class, derived from the grammar, so a field that a new Python version adds is
  checked until someone reviews it as text (`TEXT_FIELDS`); a test pins the list. An
  identifier matching `^__\\w+__$` is a finding in every field, and a name of `BANNED_NAMES`
  in every field that binds or reads a name (`from PIL.Image import open`, `def input()`); an
  attribute, a keyword (`f(id=1)`) and a pattern's keyword name a member of another object,
  which has its own rules. A class pattern (`case P(width=w)`) reads attributes by name off a
  receiver no rule can judge, so it is a `banned-statement`; `match` over literals, captures
  and types (`case int():`) stays.
* **Dunders in strings.** Every string or bytes literal containing a dunder identifier is a
  finding too; `__name__ == "__main__"` guards therefore fail, which is intended (no
  catalogue file uses one).
* **Strings built at run time** (`"__cla" + "ss__"`) pass every rule on literals, so the rules
  hold the functions that act on a name or an expression in a string, their consumers:
  `getattr`, `eval`, `exec`, `vars`, `__import__` and `.format` are banned; the functions
  pandas, seaborn and statsmodels look up by name are read from the call ("Functions given
  by name" below); what copies or registers attributes by name (`functools.wraps`,
  `update_wrapper`, pandas' accessor registration), seaborn's own `bootstrap`, typing's
  readers of an annotation (`get_args`, `evaluate_bound`) and statsmodels' formulas
  (`sm.formula`, `AnovaRM`, `plot_partregress`, `dep_data=`) are banned like the other
  `UNSAFE_HELPERS`, `ESCAPE_ATTRIBUTES`, `MODULE_ESCAPES` and `BANNED_KEYWORDS`; and nothing
  hands out a class builder ("`type()`" below), which would turn the keys of a mapping into
  attributes. The walk of the admitted modules in the tests finds metaclasses and re-exports
  of a banned function by what they are, so a library upgrade that adds one fails there.
* **URL literals** match `http://`, `https://`, `ftp://`, and `file:`/`data:` followed
  by a non-space character, case-insensitively and at a word boundary, so a subtitle
  "Source data: 2024 survey" or the word "profile:" passes while `data:image/png;...`
  and `file:///etc/passwd` do not. pygal's profile lets two kinds pass: the SVG and XLink
  namespace names, exactly `http://www.w3.org/2000/svg` and
  `http://www.w3.org/1999/xlink`, also in Clark notation (`{...}rect`), followed by a
  quote, `}`, whitespace or the end of the string (an XML parser compares them and never
  fetches them; 31 catalogue files write or match SVG markup), and pygal's own
  stylesheets in a `css=` list ("pygal's config" below).
* **The save (`savefig-target`).** Every call of a save name (`regions.SAVE_NAMES`:
  `savefig`, `save`, `ggsave`, `render_to_png`, `render_to_file`, `svg2png`), not only the
  last, is checked against the library's save rule (`regions.SAVE_RULES`). A name the rule
  does not list is a `banned-call` (`np.save` with matplotlib, `fig.savefig` with altair,
  PIL's `.save` with pygal). The file argument (the rule's positional, `fname=`,
  `filename=`, `fp=` or `write_to=`; `ggsave` takes the plot first and the file second,
  `cairosvg.svg2png` takes every argument by keyword) must be exactly the f-string
  `f"plot-{THEME}.png"`, for altair, pygal and lets-plot also `f"plot-{THEME}.html"`,
  the second file their catalogues write, and a pygal save writes its own kind of file
  (`SaveRule.writes`: `render_to_png` and `svg2png` the PNG, `render_to_file`, which
  writes SVG text, the HTML); `format=` is absent or the file's own type;
  there are no `**arguments`; and the saves of plotnine, altair, pygal and lets-plot take
  only the keywords the rule lists (the size, the dpi, altair's `scale_factor`, svg2png's
  input and output size), so `path=` with plotnine, which joins a directory, `webdriver=`
  and `engine=`, which choose how altair makes the PNG, a pygal save's chart options and
  svg2png's `url=`, `file_obj=` and `unsafe=`, which read any path or URL, are findings.
  lets-plot's `ggsave` passes exactly `path="."` (`SaveRule.directory`): without it,
  lets-plot writes into a `lets-plot-images` directory it creates. A file without a save
  of the PNG is a finding too, and so is a save without a file (pygal's
  `render_to_png()` returns bytes) or with a file object; a second save writing
  elsewhere is never wanted. A save name may only be called where it is named
  (`f = plot.save; f("x")` would hide the target), and so may `.open`, which only altair's
  rule admits, on the PNG (the PIL block reopens it: `Image.open(f"plot-{THEME}.png")`).
  A save name is never imported under another name (`from plotnine import ggsave as
  keep`), nothing is imported under a save name, and a bare save name is only ever the
  callee of a call (`g = ggsave`, `[ggsave][0](...)` and `partial(ggsave, plot)` are
  `banned-call` findings in every profile): the rule matches calls by their callee's
  name, so a save reached under another name would write anywhere (the lets-plot draft
  of 2026-10-26 showed it in the plotnine profile). `THEME` keeps the value of the theme
  block, because every file name above is built from it and libcairo writes pygal's PNG
  where the render guard never looks (the security review of 2026-10-26): the one
  binding of the name is the first module-level `THEME = os.getenv("ANYPLOT_THEME", ...)`
  (the shapes `regions.is_theme_assignment` accepts, after `import os`), and every other
  is a `savefig-target` finding where it stands: a second, augmented or annotated
  assignment, a `for`, `with`, `except`, `match`, walrus or comprehension target, an
  import, a `def`, a parameter, a type alias or parameter, a `del`, and a `global` or
  `nonlocal` declaration (also a `banned-statement`). plotnine's expression strings need
  no such rule: their assignments land in plotnine's own lookup dict, never in the module.
* **The code is read as UTF-8.** A comment in the first two lines that declares another
  encoding is a `syntax` finding (`syntax.parse_python`): Python ignores it in a text and
  follows it in a file, so the program that runs would be another one than the walk read. The
  harness compiles the decoded text for the same reason (`harness.run_plot`).
* **Expression strings (plotnine).** plotnine compiles and evaluates a string that is not
  a column name wherever it takes an aesthetic or a facet (`aes`, `after_stat`,
  `after_scale`, `stage`, `facet_wrap`, `facet_grid`, `qplot`), with real builtins and the
  plot's namespace, so `aes(x='open("/etc/passwd").read()')` is code (survey of
  2026-10-24). Every string literal passed to one of those calls (`EXPRESSION_CALLS`) is
  parsed as a Python expression, a facet formula also side by side and term by term, split as
  plotnine splits it (`_formula_terms`), and
  walked with the name, attribute, call, save and buffer-writer rules of this profile; a
  finding keeps its rule id and names the call. The old spellings `"..count.."` and
  `"stat(count)"` are findings, because plotnine takes the marks out and evaluates another text
  than the one the walk reads. A bare identifier (a column) and a text
  that does not parse (a column such as "True Label", which plotnine can only look up)
  pass; a text that parses may be a column too ("Revenue (kCHF)"), so it is walked, not
  refused, and the render decides. The call's arguments are literals the walk can read:
  strings, numbers, lists of them, a call of another expression function, a name bound
  once at module level to a string literal, and `**` from a dict literal; a variable, a
  concatenation or `aes(**mapping)` is a finding, because plotnine would evaluate a string
  the walk never saw. The walk finds the calls by their spelling, so they keep their own name
  and are only ever called: `from plotnine import aes as a`, `a = aes` and `partial(aes, ...)`
  are `banned-call` findings, while `aes = p9.aes` and a loop variable `stage` pass, because
  the rule goes by the import origin (`SPELLED_CALLS`, `_check_spelled_calls`). The settings
  calls (`rc`, `rc_context`, `theme_matplotlib`, and `rcParams` as an import) and plotly's
  image calls have the same rule for the same reason. `qplot`, which evaluates its aesthetics
  next to `data=` and labels, is banned by name. A `formula=` keyword (`stat_smooth`,
  `stat_quantile`) is a `banned-keyword` everywhere, and `from_formula` a banned name:
  statsmodels hands the string to patsy, which `exec`s Python while it parses, and the
  render guard refuses that.
  A walked string stays the one plotnine evaluates, because nothing else takes or changes what
  holds it until the plot is drawn. The result of `aes` or a facet call goes into the plot where
  it is written (the mapping of `ggplot`, `geom_*` and `stat_*`, which is one of the first two
  arguments or `mapping=`, and a term of a `+`), or under a name that is bound once and only read
  there; every other place is a `banned-call` finding (`_check_mapping_places`). The attributes where
  a plot and a layer keep it (`.mapping`, `.facet`, `.aes_params`, the classes' `DEFAULT_AES`
  and `DEFAULT_PARAMS`, and private ones) are `banned-attribute` findings, so a column of such
  a name is subscripted, and a statistic's `.params`, where a formula stands, may be read but not
  written or handed on, nor be what a call or a subscript could hand back (`_is_value_read`).
  A layer's `group=`, the one parameter plotnine evaluates, is a number
  or a plain text, and a layer takes `**` only from a literal dict. The layer calls keep their
  names like the expression calls (`_check_layer_names`), nothing is imported from the modules
  inside plotnine's packages but the themes', and an expression string calls no layer, mapping or
  facet, whose own strings the walk would not read. The functions and methods that evaluate what
  they are handed, which a build calls on its own, are banned by name (`LIBRARY_BANS`; a test
  walks the package for them). A plot may be built before it is drawn (`plot._build()`,
  `PRIVATE_CALLS`), which evaluates a part of what `draw()` does. The render guard is the
  second wall: it lets
  plotnine compile only the strings the plot file holds as literals of an expression call
  (`harness.EXPRESSION_COMPILERS`), and what they reach stays under the guard
  (`harness.CODE_BUILDERS`).
* **pygal's config.** A `css` or `js` entry that starts with `file://` is read from any
  path and inlined into the SVG, any other entry but `inline:...` becomes a stylesheet or
  script the HTML fetches, `defs` is raw SVG markup, and a `googlefont:` font makes the
  SVG load Google Fonts (pygal 3.1.3, surveyed 2026-10-24). So `js=` takes only an empty
  list or tuple (30 catalogue files pass `js=[]`), `css=` takes a list or tuple of
  `inline:` texts (a string or an f-string whose text starts with it) and pygal's own
  `file://style.css`, `file://graph.css` and `file://base.css`, `defs` is refused, all
  three as keywords on any call and as `.css = [...]` and `.js = [...]` assignments; a
  list or a text may be a name bound once at module level, used nowhere but where the
  rule reads it. The attributes are never read, augmented, subscripted or deleted, so a
  list cannot change after the check (`chart.css += [...]`, `chart.css.append(...)`), and
  every `**` argument is a dict literal with string keys, or a name bound once at module
  level to one and used only as `**name` (3 catalogue files share their chart options
  that way), whose `css`, `js` and `defs` keys are checked the same way. A string that
  contains `googlefont:` is a `url-literal`. Findings are `banned-keyword` for a value and
  `banned-attribute` for an attribute.
* **pygal's page.** While a chart is drawn, `.svg` and `.nodes` hold the elements of the page,
  and an element takes any other one, so both names are banned (`LIBRARY_BANS`), and so is
  assigning a method that pygal hands an element or whose result it saves
  (`_check_pygal_methods`). A file that draws more adds SVG text to the rendered chart
  (`chart.render().decode().replace("</svg>", extra + "</svg>")`). The rules for strings read
  such a text as any other, its length and its URLs, and not its markup: it goes into the
  picture and never into the chat's page, which pygal writes from the chart alone. The
  attributes that a value gives its mark (`{"value": 3, "node": {...}}`) are literal names
  out of `PYGAL_MARK_ATTRIBUTES`, in a dict written in place or under a name that is bound once to
  one and used only as a mark. A `node` or `xlink` entry with any other value is refused, and no
  code reads such an entry back (`_check_pygal_marks`); a column of that name needs another. An
  entry whose name only the run knows is left to the second wall, the render sandbox, which
  refuses a page whose elements hold code (`harness.guard_pygal_page`).
* **lets-plot.** `LetsPlot` is used only as `LetsPlot.setup_html()` without arguments
  (every one of the 325 catalogue files; `set` points the HTML's script at any URL and
  `setup_show_ext` starts a browser), and `.props`, which hands out a layer's spec dict
  for rewriting after the check (an image layer's `href` included), is banned in its
  profile (`LIBRARY_BANS`; the spike of 2026-10-26). The `.format` ban has one exception
  here: lets-plot's tooltip and label builders set a field's format with `.format(field,
  format)` (128 uses in 59 catalogue files), so `.format` passes when its receiver is a
  chain of builder method calls (`LETSPLOT_BUILDER_METHODS`, each of which returns the
  builder) rooted in a call of `layer_tooltips`, `layer_labels` or `smooth_labels`
  imported with `from lets_plot import ...`, bound nowhere else and never assigned as an
  attribute (`lets_plot.layer_tooltips = str` before the import), and when it takes only
  string literals (positional, or `field=` and `format=`). `"{0}".format(...)`, a builder
  bound to a name (`tt = layer_tooltips(); tt.format(...)`) and a builder name bound
  twice stay findings. The `format=` keyword (`scale_y_continuous(format=...)`) is
  no attribute and passes everywhere.
* **plotly and bokeh** (PB-2a, 2026-10-31). plotly gets `plotly.graph_objects` (and its
  `graph_objs` alias), `plotly.express`, `plotly.subplots`, `plotly.colors` and
  `plotly.figure_factory`, not the package root, so `plotly.io` (kaleido, `show`, file
  readers), `plotly.offline` and `plotly.tools` stay out of reach (`_check_attribute_surface`
  refuses `plotly.io` through `import plotly.colors`, too); `plotly.express.data`, the bundled
  CSVs, is banned on its module. bokeh gets `bokeh.plotting`, `bokeh.models`,
  `bokeh.layouts`, `bokeh.palettes`, `bokeh.transform`, `bokeh.colors`, `bokeh.util.hex`
  and `json_item` of `bokeh.embed`; its submodules of JavaScript models, stylesheets, DOM
  templates, tiles and Google Maps are banned on their modules (`MODULE_ESCAPES`).
  `LIBRARY_BANS` holds plotly's other writers and browser starters, its widget, map token,
  county choropleth, import by name, the `plotly_relayout` family that writes past its
  validators, and its geo and map traces, which load their maps from the network; bokeh's
  JavaScript models and callbacks, markup models, URL-fetching models, the writers
  `bokeh.plotting` re-exports, its import by name (`instance_type`, `Model.lookup`,
  `import_optional`, and every route to a property object or a model class by name:
  `.property`, `descriptors()`, `parameters()`, `model_class_reverse_map`), the writers past
  these rules (`set_from_json` names a property by string, `apply_theme` stores values bokeh
  never validates), `Document`, and the `icon` properties, which read the file a string
  names (`LIBRARY_KEYWORD_BANS` refuses them and plotly's `trendline_options`, a getattr by
  string, as keywords). Neither profile admits a private name, as an attribute on anything
  or as a keyword (`PRIVATE_NAME_LIBRARIES`: plotly's `_validate=False`). Where the library
  expects a URL (`URL_CONTEXTS`, a plotly image's `source`, a flat update key such as
  `"images[0].source"`), anything but `None` or a bool is a `url-literal`, a string of any
  scheme or none and a call that builds one alike; plotly's `geojson` takes a dict literal
  (owner decisions and the review of 2026-10-31).
  bokeh's `tooltips` are HTML: BokehJS parses a template string and each pair's value with
  the DOM parser, escaping only the `@field` values it inserts, so every text a `tooltips`
  value can take is read (a literal, a module constant or a theme conditional of two, an
  f-string over those and over numbers with a numeric spec) and holds no `{safe}` and no
  markup but `BOKEH_TEMPLATE_TAGS` with quoted `style` or `class` attributes that load
  nothing (`_template_problem`). A value the validator cannot read is refused (`("Server",
  name)` would put a cell's text into the HTML; 2 catalogue files), and `.tooltips` is only
  assigned. Every keyword a bokeh model gets is one the rules read: a `**` argument is a
  dict literal with string keys, or a name bound once at module level to one and read only
  by `**` (`_check_bokeh_unpacking`; `HoverTool(**{"tool" + "tips": s})` and a dict filled by
  subscript are refused; 2 catalogue files), `js_event_callbacks`, `js_property_callbacks`,
  `styles` and `stylesheets` are refused as keywords and dict keys, every callback model of
  `bokeh.models.callbacks` and every stylesheet model by name, and a string holding
  MathJax's `\\href`, `\\style`, `\\class`, `\\cssId` or `\\data` is refused. These rules are the
  adapter's early answer, not the barrier: `chr(60)` builds a `<` no literal shows, so the
  renderer reads the figure the plot wrote before the page draws it and refuses what it
  would run, load or link, and any bokeh model no catalogue plot uses (`render.mjs`,
  `figure UnsafeMarkup`; the reviews of PB-2a), and the export, the same code on the same
  data, never carries what the render refused. A plotly string holds no link (`<a>`, an
  `href`; `url-literal`), an https one included: the exported page would follow it, and no
  eligible catalogue file writes one. Both are drawn in a browser page that admits scripts
  by its nonce alone and aborts every request (PB-1); the exported HTML has no such policy.
* **The figure save** (plotly and bokeh, `code/figure.py`). Both save through one pinned
  statement that writes `f"plot-{THEME}.json"`, `fig.update_layout(width=W, height=H)
  .write_json(...)` or `with open(..., "w", encoding="utf-8") as figure_file:
  json.dump(json_item(p), figure_file)`, which no rule above admits (`write_json` and `dump`
  are banned names, `open` a banned builtin, `json` no admitted module). `_lift_figure_save`
  takes every module-level statement of exactly that shape out of the tree the rules scan,
  and bokeh's `import json` with it when nothing else reads the name; nothing in the
  statement but the plot's name is free, and the plot's name is no imported name. Without
  such a statement, or with two, it is a `savefig-target` finding, and so is a binding of
  `json` other than `import json`, of `json_item` other than its import, or any binding of
  `open`. The renderer's plot step may write that file and nothing else, under the guard.
* **`type()`** takes one plain argument and answers a question: `type(a) is type(b)`,
  `print(type(df))`, `isinstance(x, type(y))`, an f-string. `type(x)` as a value could be
  `type` itself or a metaclass, which build a class from a mapping when they are called with
  three arguments, so it is a `banned-call`, and so is the name `type` anywhere else.
  `type(box)([[0, 0], [1, 1]])` makes another object of a class from a list, a tuple, a dict
  or a comprehension written in place; a profile that finds a class by its name (`aes`,
  `go.Image`) refuses that too. Metaclasses are `UNSAFE_HELPERS`, and so is `mro`,
  which lists a class and its bases. pandas keeps a metaclass under `.type`, so that
  attribute is written (`yaxis.type = "log"`) or read like a column: compared, computed with,
  printed, or the receiver of a method (`df.type.unique()`). An expression string of plotnine
  reads a column `type` in the same places and in `factor(type)`.
* **Functions given by name.** pandas looks a string given to `agg`, `aggregate`, `apply`,
  `transform`, `applymap` or `filter` up by `getattr` on the table, then on numpy, and so do
  `pivot_table`, `crosstab`, `NamedAgg`, seaborn's `estimator=` and statsmodels'
  `interaction_plot`. The walk reads the function out of the call
  (`_function_names`). A string literal must be in `DISPATCH_FUNCTIONS`, the reductions and
  transforms, a list of what is allowed. A lambda, a `def` of the file, a builtin, a method of
  a builtin type or of a text (`str.upper`, `", ".join`), a `functools.partial` and a function
  of `FUNCTION_MODULES` (`np.ptp`, `pd.to_numeric`) pass, and so do lists, dicts and
  comprehensions of them written in the call. A module-level constant may hold one of these or
  a tuple of them (`NAMES = ("min", "max")`), but no list or dict, which other code could change
  before the call reads it. Anything else, a parameter, a loop variable, an overwritten
  `np.mean`, is a `banned-call`; the message says to call such a function in a lambda, and for
  a variable, which may hold method names too, to write those in the call. The statistics
  `so.Agg` and `so.Est` keep their function in an object until the plot is drawn, where other
  code could change it, so they are refused (`LIBRARY_BANS`; no catalogue file uses them) and
  the message says to aggregate the table before the plot. In a named aggregation
  (`agg(low=("load", "min"))`) the first of the pair is a column, and in a list
  (`agg([("Lowest", "min")])`) it is the title of one. A method called on its class takes the
  table first, so unless the file's imports name the receiver, the walk reads both positions.
  These methods are only called where they are named, as the save names are, except
  `to_px = ax.transData.transform`; and because matplotlib and scikit-learn use the name too, a
  `.transform(points)` or `.filter(columns)` that forwards nothing is read as theirs, and only a
  string written there, or in the constant given there, is held against the list.
* **RNG allowance (ADAPTATION).** Exactly `np.random.default_rng(<int literal>)` (positional
  or `seed=`), either bound once by a plain `name = ...` assignment whose every use is a
  `name.choice(...)`, `name.permutation(...)` or `name.uniform(...)` call, or used inline
  as `np.random.default_rng(7).uniform(...)`. Everything else under `numpy.random.*`,
  the stdlib `random` module and scipy's `.rvs` samplers are findings.
* **Literal data (ADAPTATION).** A list, tuple or set literal is flattened through nested
  containers and its numeric leaves counted (`int`, `float`, `complex` and their signed
  forms; not `bool`); more than 20 at the outermost container is a finding.
* **Palette (ADAPTATION).** `IMPRINT` and `IMPRINT_PALETTE` (the two names the catalogue
  uses) must be lists or tuples of string literals that keep `original_palette` as their
  prefix in order (hex compared case-insensitively); the entries after the prefix must be
  the canonical `core.palette.IMPRINT` positions not already in the original, in
  canonical order, which for a canonical original is exactly "the next positions";
  a list longer than the original plus those positions is a finding of its own,
  because no literal list can give more groups distinct palette colours.
  The list is not changed afterwards either: a palette name, or a name bound to one by
  a plain `colors = IMPRINT`, may not be the target of anything but a plain assignment
  (no `+=`, unpacking, loop or `del` target), may not have items assigned or deleted,
  and may not reach a list mutator (`.append`, `.extend`, `.insert`, `.remove`, `.pop`,
  `.clear`, `.reverse`, `.sort`). A palette passed into a function is not followed; the
  reviewer sees the render.
* **Placeholder (ADAPTATION).** Exactly one `df = load_user_data()` statement, anywhere;
  any other use of the name `load_user_data` is a separate finding.
* **Example datasets (eligibility only).** The generator prompts let a catalogue file load its
  example data from scikit-learn or seaborn. scikit-learn's toy loaders read tables bundled with
  the package and its generators draw in memory; seaborn's `load_dataset` is no built-in data:
  it downloads a CSV from GitHub and writes a cache directory. Neither matters in the original,
  because the chat never runs it: it runs the adapted working form, whose data is
  `df = load_user_data()`, after `validate_security` passed it. So `validate_original`, the
  eligibility scan's entry (`readiness.scan`), reports such a loader as a `built-in-dataset`
  finding (the rule is named for scikit-learn's case and covers seaborn's download too), which
  the scan turns into a coupling hint, while every adapted form is refused for it exactly as
  before (owner decision of 2026-11-23, the way R's dataset packages were decided on
  2026-10-29). An eligible original may therefore still need the network: never run one, and
  never take eligibility as a sign that a file passes `validate_security`. The exemption is a set of exact nodes
  (`_Scan._builtin_datasets`), and only a `banned-import` or `banned-call` finding on one of them
  becomes `built-in-dataset`; every other rule on every node stays as strict as in
  `validate_security`. The nodes: a module-level `from sklearn.datasets import NAME` (no `as`)
  with NAME one of `SKLEARN_BUILTIN_DATASETS`, when that import is the name's only binding and
  every use of the name is the callee of a call, together with those callees; `X.load_dataset`
  as the callee of a call, where `X` is bound only by a module-level `import seaborn [as X]`;
  and that import itself in a profile without seaborn, when every use of `X` is such a callee
  (a plotly file that imports seaborn for its data alone). scikit-learn's path readers
  (`load_files`, `load_svmlight_file(s)`), its sample images and its `fetch_*` downloads, `from
  sklearn import datasets` and `import sklearn.datasets` stay refused in the original as well;
  seaborn's download is the one network loader the original may name.

**The DATA profile** (`validate_data_code`, owner decision of 2026-10-14) checks a snippet
that generates the data for a plot, which the root translated to Python from what the
user pasted or typed (Python, JavaScript, R, a textbook formula) and the renderer runs in
the same sandbox as a plot (`agents/anyplot/tools/session.py`, `run_data_code`). It is
every SECURITY rule except `savefig-target`, with its own import surface and three rules
of its own:

* **Imports.** `COMMON_IMPORTS`, the standard `random` module and the scipy submodules of
  `SHARED_SCIENCE_IMPORTS` (`DATA_IMPORTS`): no plotting library, no sklearn and no
  statsmodels (`statsmodels.api.datasets` has network and file helpers). `os` is a banned
  import here, without the THEME exception: a data snippet reads no environment.
* **No private attribute at all.** A name with a leading underscore is banned as an
  attribute on any receiver, not only on an imported name: a snippet never needs one, and
  `random._inst`, `rng._bit_generator` or `x._mgr` would otherwise reach internals the
  resolver cannot see behind an expression.
* **`df` at the top.** A module-level assignment to the name `df` (`data-frame`); the
  harness takes it from the run's globals (`render/harness.py`, data mode).
* **No rows from memory.** `literal-data` counts the numbers and the strings of every
  outermost literal container (a list, tuple, set or dict, `pd.DataFrame({"x": [...]})`
  being one table), a repetition by an int literal as its copies (`[1, 2, 3] * 10` holds
  30 numbers, `["North", "South"] * 25` 50 strings), strings only as elements and dict
  values, never as dict keys (column names): more than `MAX_LITERAL_NUMBERS` (20) of
  either in one container, or more than `MAX_DATA_LITERAL_NUMBERS` (40) of either in the
  file, numbers outside containers included, is a finding (Fable review of 2026-10-14). A
  snippet computes values; values written out belong in the data panel as a table, where
  the dataset judge reads them. `np.repeat` and `np.tile` of a short literal list stay
  allowed: they repeat values the snippet chose, within the caps.

Its messages never mention `load_user_data()`: a file, URL or network finding carries the
fixed `DATA_IO_MESSAGE` ("paste the file's contents in the data panel instead"), and a
banned import names the data surface instead (`DATA_IMPORT_ALTERNATIVE`). An
`if __name__ == "__main__":` guard fails the dunder rule; `code/data_code.py` strips it
before validation.

Rule ids: `size`, `encoding`, `syntax`, `banned-import` (with `Finding.module`), `star-import`,
`relative-import`, `os-use`, `module-value`, `banned-name`, `banned-call`, `banned-attribute`,
`banned-keyword`, `rc-key`, `dunder`, `banned-statement`, `url-literal`, `string-length`, `savefig-target`
(SECURITY; DATA without `savefig-target`; a plotnine expression string's finding keeps the id of the rule it broke;
pygal's config and lets-plot's rules use the ids above, the THEME pin `savefig-target`);
`placeholder-count`, `placeholder-use`, `rng`, `literal-data`, `palette-prefix`
(ADAPTATION); `data-frame` (DATA); `built-in-dataset` (`validate_original` alone: the
eligibility scan turns it into a hint, and a caller that reads every finding as a refusal
refuses it like the rest). Findings are sorted by line; messages never echo
more than about 60 characters of code and never echo string literal contents.
"""

from __future__ import annotations

import ast
import re
import sys
from collections import defaultdict
from collections.abc import Callable, Container, Iterable, Iterator
from dataclasses import dataclass
from functools import cached_property
from typing import Literal, TypeVar, cast

from core.constants import SUPPORTED_LIBRARIES
from core.palette import IMPRINT

from ..schemas import MAX_CODE_CHARS
from .figure import JSON_ITEM, JSON_MODULE, FigureKind, figure_saves, is_json_import, is_json_item_import
from .regions import (
    HTML_SUFFIX,
    PNG_SUFFIX,
    SAVE_NAMES,
    THEME_NAME,
    SaveRule,
    is_theme_assignment,
    is_theme_target,
    save_rule,
    save_target,
)
from .syntax import parse_python


Profile = Literal["security", "adaptation", "data"]

MAX_NESTING = 100
"""Levels of the syntax tree. Several rules follow a chain (`a.b.c`) from each of its links, so one as long as the file
would take minutes; the deepest file of the catalogue has 35 levels."""
MAX_PATH_CHARS = 200
"""A dotted module path, written in an import or gathered by assignments. The rules look up every prefix of a path; the
longest one of the catalogue has 42 characters."""
MAX_STRING_CHARS = 200
MAX_LITERAL_NUMBERS = 20
MAX_DATA_LITERAL_NUMBERS = 40
"""Numeric literals a data snippet may hold in all: a formula with its constants, ranges and seeds needs
far fewer (a random walk about 5, a textbook formula about 10); a table written out needs more."""
MAX_MESSAGE_CHARS = 300
MAX_SNIPPET_CHARS = 60
PLACEHOLDER = "df = load_user_data()"
THEME_VARIABLE = "ANYPLOT_THEME"
THEME_BINDING_MESSAGE = (
    'THEME may only be bound by the theme block, THEME = os.getenv("ANYPLOT_THEME", ...) after import os: '
    'every save writes f"plot-{THEME}..."'
)

# The pure standard modules from `warnings` on were admitted by the owner (2026-10-10).
# Each was walked for public names that read, load, save, open, fetch or evaluate, and
# for the modules it re-exports (Python 3.13.12; walked again on 3.14.9, whose additions
# are noted per module and in the last item):
# * warnings: `formatwarning`, `showwarning` and `warn_explicit` read a line of any file
#   through `linecache` (the first returns it as text) or write to a file object, so
#   they are in `BANNED_IO`; re-exports `sys`.
# * typing: `get_type_hints` and `ForwardRef` evaluate annotation strings, which is
#   `eval`; re-exports `sys` and `types` (whose `CodeType` and `FunctionType` build
#   code): all in `ESCAPE_ATTRIBUTES`. 3.14 adds `evaluate_forward_ref`, which evaluates a
#   `ForwardRef`: in `ESCAPE_ATTRIBUTES`. So are the readers that hand one out (`get_args`,
#   a type variable's `evaluate_bound`), and `get_origin`, which hands out `type`.
# * calendar: `LocaleTextCalendar`, `LocaleHTMLCalendar` and `different_locale` set the
#   process locale through `_locale.setlocale`, which the `locale` ban keeps out: in
#   `ESCAPE_ATTRIBUTES`. `main` reaches them through its `-L` option, but a column may be
#   called `main`, so it is banned on the calendar module only: in `MODULE_ESCAPES`. The
#   rest prints to standard output only; re-exports `sys`, `datetime`, `_locale`.
# * zoneinfo: `reset_tzpath` points the time zone search at any directory,
#   `available_timezones` lists it, `ZoneInfo.from_file` reads a file object: in
#   `BANNED_IO`. `ZoneInfo(key)` reads the time zone database only and refuses keys
#   that leave it.
# * enum: `bltns` is the `builtins` module and `global_enum` writes into a module's
#   namespace: in `ESCAPE_ATTRIBUTES`; re-exports `sys`.
# * dataclasses: re-exports `inspect` (source reads) and `sys`; the private
#   `_FuncBuilder` runs `exec` on text, which the private-name rule covers. 3.14 also
#   re-exports `annotationlib`, whose `get_annotations(..., eval_str=True)`,
#   `call_evaluate_function`, `call_annotate_function` and `ForwardRef.evaluate` evaluate
#   code (`from dataclasses import annotationlib` passed the walk of 3.13): the module and
#   those names are in `ESCAPE_ATTRIBUTES`.
# * operator: `attrgetter` and `methodcaller` look attributes up by string, which is
#   `getattr`: in `ESCAPE_ATTRIBUTES`.
# * decimal, fractions, numbers, cmath, bisect, heapq: nothing (fractions re-exports
#   `sys`, `re`, `math`, `operator`, `numbers` and `functools`).
# * 3.14.9, the rest: `decimal.IEEEContext`, `operator.is_none` and `is_not_none`, the
#   `heapq` `*_max` functions, `functools.Placeholder`, the types `functools` now
#   re-exports (`MethodType`, `MappingProxyType`, `UnionType`) and `collections.heapq`
#   compute only; `statistics` swaps its `math.erf` re-export for `erfc`, `fractions`
#   drops `Decimal` and `enum` drops `partial`. The walk of `random` below is unchanged.
COMMON_IMPORTS: frozenset[str] = frozenset(
    {
        "numpy",
        "pandas",
        "math",
        "statistics",
        "datetime",
        "collections",
        "itertools",
        "functools",
        "textwrap",
        "colorsys",
        "re",
        "warnings",
        "typing",
        "calendar",
        "decimal",
        "fractions",
        "zoneinfo",
        "enum",
        "dataclasses",
        "operator",
        "bisect",
        "heapq",
        "numbers",
        "cmath",
    }
)
# Shared by every Python plotting library: the science stack minus its data loaders.
# Every package here was walked for public names that read, load, save, open or fetch
# (2026-10-09, scipy 1.18, statsmodels 0.14): none exist; `scipy.ndimage.imread` is
# long gone. `scipy.io` and `scipy.datasets` stay out. `scipy.fft`, `scipy.linalg` and
# `scipy.constants` were walked on 2026-10-10 (scipy 1.18.1): computation only, the
# CODATA table of `scipy.constants` is parsed from a string inside the module, and the
# private submodules they re-export fall under the private-name rule.
SHARED_SCIENCE_IMPORTS: frozenset[str] = frozenset(
    {
        "scipy.stats",
        "scipy.interpolate",
        "scipy.signal",
        "scipy.cluster.hierarchy",
        "scipy.spatial",
        "scipy.optimize",
        "scipy.special",
        "scipy.integrate",
        "scipy.ndimage",
        "scipy.fft",
        "scipy.linalg",
        "scipy.constants",
        "sklearn",
        "statsmodels.api",
        "statsmodels.nonparametric",
        "statsmodels.tsa",
        "statsmodels.graphics",
    }
)
DENIED_IMPORTS: frozenset[str] = frozenset(
    {
        "sklearn.datasets",
        "statsmodels.formula",
        "scipy.io",
        "scipy.datasets",
        # plotnine (survey of 2026-10-24): `data` reads 18 bundled CSVs and hands out `pathlib.Path`,
        # `watermark` draws any image file, `animation` starts ffmpeg.
        "plotnine.data",
        "plotnine.watermark",
        "plotnine.animation",
        # altair: `datasets` fetches over the network and caches under `~/.cache`, `jupyter` re-exports
        # `find_spec`, `execeval` execs text, `server` opens a port, `html` holds the Jinja templates.
        "altair.datasets",
        "altair.jupyter",
        "altair.utils.execeval",
        "altair.utils.server",
        "altair.utils.html",
        # lets-plot (survey of 2026-10-24): `geo_data` geocodes over urllib, `tilesets`, `settings_utils` and the
        # livemap geom put tile and geocoder URLs into the spec, `frontend_context` writes a temporary HTML file and
        # starts a browser.
        "lets_plot.geo_data",
        "lets_plot.tilesets",
        "lets_plot.settings_utils",
        "lets_plot.frontend_context",
        "lets_plot.plot.geom_livemap_",
        # contourpy (walk of 2026-12-17, contourpy 1.3.3): `util` holds the test renderers, whose `save` and `show`
        # write any path through matplotlib's savefig or bokeh's `export_png` (a browser through Selenium) and open a
        # window. `contourpy.util` is not loaded by `import contourpy`; it is banned as an import and, as defence in
        # depth, as an attribute (`MODULE_ESCAPES`).
        "contourpy.util",
    }
)
# contourpy computes contour lines and filled regions as numpy arrays (matplotlib's own
# contour engine); the catalogue's plotnine, altair, pygal and bokeh files import it to draw
# contours their library has no geom for. Its public modules compute only; `util` is denied.
_CONTOURPY = "contourpy"
# The three toolkits ship with matplotlib and do no I/O. Third-party plotting helpers
# (cartopy, qrcode, wordcloud, matplotlib_venn, squarify, adjustText) stay banned: they
# are not installed in the agents image, and admitting one is an owner decision.
_MATPLOTLIB_STACK: frozenset[str] = frozenset(
    {"matplotlib", "mpl_toolkits.mplot3d", "mpl_toolkits.axes_grid1", "mpl_toolkits.axisartist"}
)
# One profile per Python library with a save rule (`regions.SAVE_RULES`): plotnine draws
# with matplotlib (5 catalogue files import it directly) and scales with mizani; altair's
# catalogue pads the PNG with `PIL.Image` (the module, not the package: `ImageDraw`,
# `ImageFont` and the rest stay out); pygal renders its PNG through cairosvg, which 98
# catalogue files also import directly (`cairocffi`, `PIL`, `xml.etree` and matplotlib stay
# out, and so do the 23 catalogue files that subclass pygal's `Graph`: a class definition
# is refused in every profile); lets-plot needs nothing else (no catalogue file imports
# matplotlib with it; the 4 that draw on the PNG with PIL stay out). plotly and bokeh (PB-2a) get the subpackages
# their catalogue files import, never the package root (module docstring, "plotly and bokeh").
LIBRARY_IMPORTS: dict[str, frozenset[str]] = {
    "matplotlib": _MATPLOTLIB_STACK,
    "seaborn": _MATPLOTLIB_STACK | {"seaborn"},
    "plotnine": _MATPLOTLIB_STACK | {"plotnine", "mizani", _CONTOURPY},
    "altair": frozenset({"altair", "PIL.Image", _CONTOURPY}),
    "pygal": frozenset({"pygal", "cairosvg", _CONTOURPY}),
    "letsplot": frozenset({"lets_plot"}),
    "plotly": frozenset(
        {
            "plotly.graph_objects",
            "plotly.graph_objs",
            "plotly.express",
            "plotly.subplots",
            "plotly.colors",
            "plotly.figure_factory",
        }
    ),
    "bokeh": frozenset(
        {
            "bokeh.plotting",
            "bokeh.models",
            "bokeh.layouts",
            "bokeh.palettes",
            "bokeh.transform",
            "bokeh.colors",
            "bokeh.util.hex",
            "bokeh.embed.json_item",
            _CONTOURPY,
        }
    ),
}
# The DATA profile: no plotting stack, no sklearn (its `datasets` fetch over the network) and
# no statsmodels (`statsmodels.api.datasets` and `webuse` read files and URLs). The standard
# `random` was walked (Python 3.13.12, unchanged on 3.14.9): its public names compute; `main` parses `sys.argv`
# and prints, so it is banned on its module (`MODULE_ESCAPES`), and its private names
# (`_os`, `_urandom`, `_inst`) fall under the DATA profile's private-attribute rule.
DATA_IMPORTS: frozenset[str] = (
    COMMON_IMPORTS | {"random"} | frozenset(module for module in SHARED_SCIENCE_IMPORTS if module.startswith("scipy."))
)
DATA_IO_MESSAGE = "paste the file's contents in the data panel instead"
"""The one message of every file, URL or network finding of the DATA profile."""
DATA_IMPORT_ALTERNATIVE = (
    "compute the data with numpy, pandas, math, random, statistics or scipy.stats; plotting happens later in the chat"
)
"""What a DATA-profile `banned-import` suggests for a module that is no file or network module."""
DATA_IO_MODULES: frozenset[str] = frozenset(
    {
        "io",
        "csv",
        "json",
        "pickle",
        "shelve",
        "sqlite3",
        "urllib",
        "requests",
        "httpx",
        "http",
        "socket",
        "ssl",
        "ftplib",
        "pathlib",
        "shutil",
        "glob",
        "os",
        "tempfile",
        "zipfile",
        "tarfile",
        "gzip",
        "bz2",
        "lzma",
        "fileinput",
        "PIL",
        "imageio",
        "openpyxl",
        "pyarrow",
        "sklearn.datasets",
        "statsmodels",
        "scipy.io",
        "scipy.datasets",
        "pandas.io",
        "numpy.lib.format",
    }
)
"""Modules a DATA-profile `banned-import` answers with `DATA_IO_MESSAGE`: the snippet wanted a file or the network."""

BANNED_NAMES: frozenset[str] = frozenset(
    {
        "eval",
        "exec",
        "compile",
        "open",
        "__import__",
        "input",
        "breakpoint",
        "globals",
        "locals",
        "vars",
        "getattr",
        "setattr",
        "delattr",
        "memoryview",
        "exit",
        "quit",
        # `id` is the object's address: the one argument a crafted `__array_interface__`/`__array_struct__` needs to
        # point numpy at a chosen location (no catalogue file calls it). A supporting layer only — `repr` and the
        # default `str` of an object also print the address — so the builders that attach such a protocol attribute
        # are refused as well (`UNSAFE_HELPERS`). Neither list is a proof: the sandbox bounds what code can do.
        "id",
    }
)
BANNED_ATTRIBUTES: frozenset[str] = frozenset(
    {
        "format",
        "format_map",
        "eval",
        "query",
        "memmap",
        "ctypeslib",
        "f2py",
        "use",
        "show",
        "io",
        # Callbacks the interpreter hands real frames (Fable review of #12181): `sys.settrace`, `sys.setprofile`,
        # `threading`'s forms of both and `sys.monitoring`. The render guard refuses their audit events as well.
        "settrace",
        "setprofile",
        "settrace_all_threads",
        "setprofile_all_threads",
        "monitoring",
    }
)
BANNED_IO: frozenset[str] = frozenset(
    {
        "ExcelFile",
        "ExcelWriter",
        "HDFStore",
        "to_csv",
        "to_pickle",
        "to_parquet",
        "to_excel",
        "to_sql",
        "to_hdf",
        "to_feather",
        "to_json",
        "to_html",
        "to_clipboard",
        "to_latex",
        "to_markdown",
        "to_xml",
        "to_stata",
        "to_orc",
        # `save` is not here: it is a save name (`regions.SAVE_NAMES`), checked by the library's save rule
        # (`_check_save`), which refuses it where the rule does not list it (`np.save` with matplotlib).
        "savez",
        "savez_compressed",
        "savetxt",
        "genfromtxt",
        "fromfile",
        "fromregex",
        "DataSource",
        "tofile",
        "open_memmap",
        "imread",
        "imsave",
        "get_sample_data",
        "to_filehandle",
        "open_file_cm",
        "rc_file",
        "rc_params_from_file",
        "urlopen",
        "formatwarning",
        "showwarning",
        "warn_explicit",
        "reset_tzpath",
        "available_timezones",
        "from_file",
        # `pathlib.Path` methods, reached through a module that re-exports `Path` (plotnine's `data` and
        # `ggplot`, altair's `utils.data`), and polars' writers, which altair's narwhals layer could reach.
        "write_text",
        "write_bytes",
        "write_csv",
        "write_parquet",
        "write_ipc",
        "write_json",
        "write_ndjson",
        "scan_csv",
        "scan_parquet",
        "sink_parquet",
        "sink_csv",
        "sink_ipc",
        "sink_ndjson",
        "write_database",
        "write_excel",
        "write_delta",
        "mkdir",
        "touch",
        "unlink",
        "rmdir",
    }
)
# Banned as attributes on any object, as `from` imports and as an import path's component
# below its root: modules an allowed module re-exports that the import rules keep out
# (`statistics.sys.modules`, `enum.bltns`, `dataclasses.inspect`), and the reflection and
# the locale setters the stdlib walk found (see COMMON_IMPORTS). The private-name rule
# needs the import resolver, which an expression defeats (`[np.lib][0]`), so the private
# helpers a walk of the allowed modules found dangerous are banned here by name as well:
# the re-exported `sys` (collections) and `_locale` (calendar), the stdlib RNG
# (`statistics._random`), the time zone path and file readers (`zoneinfo._tzpath`,
# `_common`), import by name (`warnings._getcategory`), `exec` on text
# (`dataclasses._FuncBuilder`), and numpy's file opener (`numpy.lib._datasource.open`).
ESCAPE_ATTRIBUTES: frozenset[str] = frozenset(
    {
        # Frame, generator, coroutine, traceback and code-object introspection (security review of
        # 2026-10-14): a generator's frame reaches the interpreter's builtins without a dunder name.
        "gi_frame",
        "gi_code",
        "gi_yieldfrom",
        "cr_frame",
        "cr_code",
        "cr_await",
        "cr_origin",
        "ag_frame",
        "ag_code",
        "ag_await",
        "f_back",
        "f_builtins",
        "f_globals",
        "f_locals",
        "f_code",
        "f_trace",
        "f_generator",  # Python 3.14: the generator or coroutine that owns a frame
        "tb_frame",
        "tb_next",
        "co_code",
        "co_consts",
        "co_names",
        # A caught `AttributeError` holds the object that was read, so it would hand out one that a rule lets a file
        # only read.
        "obj",
        # Native code and raw memory through a value, not an import (second opinion of 2026-10-14):
        # `np.zeros(1).ctypes._ctypes.CDLL(None)` reaches libc, `from_address` reads and writes any
        # address, `as_strided` views memory outside an array, `.dump` pickles an array to a file;
        # `extbuild` compiles C, and `get_rdataset` / `webuse` fetch over the network.
        "ctypes",
        "_ctypes",
        "cffi",
        "data_as",
        "from_address",
        "from_buffer",
        "from_buffer_copy",
        "as_strided",
        "dump",
        "dumps",
        "extbuild",
        "get_rdataset",
        "webuse",
        "sys",
        "os",
        "builtins",
        "bltns",
        "modules",
        "inspect",
        "subprocess",
        "importlib",
        "pathlib",
        "shutil",
        "socket",
        "linecache",
        "get_type_hints",
        "ForwardRef",
        # Python 3.14: `dataclasses.annotationlib` and `typing.evaluate_forward_ref` evaluate annotation strings.
        "annotationlib",
        "get_annotations",
        "call_evaluate_function",
        "call_annotate_function",
        "evaluate_forward_ref",
        # typing keeps a string in an annotation as a `ForwardRef`, which evaluates it, and `typing.Type` stands for
        # `type`: these read an annotation apart and hand both out.
        "get_args",
        "get_origin",
        "evaluate_bound",
        "evaluate_constraints",
        "evaluate_default",
        # Python 3.14 (PEP 734): code run in a subinterpreter is outside the render harness's audit hook.
        "concurrent",
        "interpreters",
        "InterpreterPoolExecutor",
        "_interpreters",
        "_interpqueues",
        "_interpchannels",
        "CodeType",
        "FunctionType",
        "LambdaType",  # `types.FunctionType` under its other name (the walk of 2026-10-31)
        # `pygal.config` binds `types.FunctionType` as `callable` (the identity walk of 2026-11-02). The builtin
        # `callable(x)` is a name, not an attribute, and stays allowed.
        "callable",
        # statsmodels' `regression.mixed_linear_model` re-exports the standard `tokenize`, whose `open` reads any file
        # (the same walk), and fontTools under matplotlib's banned `dviread` the standard `timeit`, whose `Timer`
        # compiles and runs its statement text (the Fable review of the walk). A column of that name is refused as
        # `df.timeit`, like every name here, and passes as `df["timeit"]`.
        "tokenize",
        "timeit",
        "attrgetter",
        "methodcaller",
        "global_enum",
        "different_locale",
        "LocaleTextCalendar",
        "LocaleHTMLCalendar",
        "_sys",
        "_locale",
        "_random",
        "_tzpath",
        "_common",
        "_getcategory",
        "_FuncBuilder",
        "_datasource",
        # Modules the allowed packages hand out as attributes outside the import surface (re-export survey of
        # 2026-10-14, numpy 2.5, pandas 3.0, matplotlib 3.11, seaborn 0.13, scipy 1.18, scikit-learn 1.9,
        # statsmodels 0.15): `mpl.tempfile`, `mpl.logging` (`FileHandler`, `config.dictConfig` imports by name),
        # pickle (`loads` runs code), pkgutil and pydoc (`resolve_name`, `locate`: import by name), the file,
        # archive and network modules, `sklearn.<module>.scipy` and `seaborn.regression.statsmodels` (the whole
        # package past the allowed submodules).
        "tempfile",
        "logging",
        "pickle",
        "pkgutil",
        "pydoc",
        "runpy",
        "webbrowser",
        "urllib",
        "codecs",
        "gzip",
        "zipfile",
        "tarfile",
        "mmap",
        "fileinput",
        "traceback",
        "platform",
        "threading",
        "multiprocessing",
        "atexit",
        "asyncio",
        "joblib",
        "pytest",
        "PIL",
        "locale",
        "scipy",
        "statsmodels",
        # Modules plotnine and altair re-export as attributes (survey of 2026-10-24): plotnine's
        # `options.quarto` binds `os` and `sys` and reads the file an environment variable names; altair's
        # `utils` and `vegalite.v6.api` hand out jsonschema, referencing, narwhals (`nw`), jinja2, uuid,
        # vl_convert, pyarrow and polars.
        "quarto",
        "jsonschema",
        "referencing",
        "nw",
        "narwhals",
        "jinja2",
        "uuid",
        "vl_convert",
        "pyarrow",
        "polars",
        # cairosvg's `css` and `parser` hand out cssselect2, whose selector compiler `eval`s the code it builds: a
        # forged token object reaches an unquoted slot of it (the pygal spike of 2026-10-26); tinycss2 and
        # webencodings are its parser, cairocffi the C binding behind `.cairo` (survey of 2026-10-24).
        "cssselect2",
        "tinycss2",
        "webencodings",
        "cairocffi",
        # lets-plot's `LazyModule` proxies import their module by name on the first attribute access:
        # `geom_imshow_.png.Reader(filename=...)` reads any file (survey of 2026-10-24, its refute pass).
        "geopandas",
        "png",
        "palettable",
        # matplotlib re-exports dateutil (`matplotlib.dates.dateutil`, `matplotlib.category.dateutil`), whose
        # `zoneinfo.get_data` is `pkgutil.get_data`: import by name and a read of any file relative to the package
        # (`'../..'`), and whose vendored `tz.six` hands out importlib's `spec_from_loader` (the reachability walk of
        # 2026-10-31, F7 of PB-1's review).
        "dateutil",
        "six",
    }
)
UNSAFE_SUBMODULES: frozenset[str] = frozenset(
    {
        "testing",  # numpy.testing.measure / runstring exec any string, tempdir; pandas.testing; matplotlib.testing
        "testutils",  # numpy.ma.testutils
        "tests",
        "conftest",
        "distutils",
        "sphinxext",  # matplotlib's plot directive runs code
        "backends",  # backend_pgf and backend_ps start LaTeX and Ghostscript, PdfPages writes files
        "backend_bases",  # register_backend: a backend imported by name; TexManager
        "backend_managers",
        "backend_tools",
        "animation",  # the movie writers start ffmpeg and ImageMagick
        "texmanager",  # starts LaTeX
        "dviread",  # starts kpsewhich
        "pylab",
        "computation",  # pandas' eval engine
        "compat",  # pandas.compat.pickle_compat, statsmodels.compat
        "external",  # seaborn.external (appdirs, docscrape → pydoc)
        "externals",  # sklearn.externals (array_api_extra.testing)
        "x13",  # statsmodels runs the X-13 binary from a path it is given
        "discovery",  # sklearn.utils.discovery imports by name
        "estimator_checks",
        "iolib",  # statsmodels' pickle save and load
        "smpickle",
        "execeval",  # altair.utils.execeval compiles and execs text
        "server",  # altair.utils.server opens a port and a browser; the attribute is the stdlib http.server
        "html",  # altair.utils.html: Jinja templates built from text (`environment.from_string`)
        "jupyter",  # altair.jupyter re-exports importlib's `find_spec`
        # pygal and cairosvg (surveys of 2026-10-24): pygal's ElementTree proxy, re-exported as `pygal.svg.etree` and
        # `pygal.graph.map.etree` (`parse`, `ElementTree(root).write(path)`); cairosvg's pytest module.
        "etree",
        "test_api",
        # lets-plot (survey of 2026-10-24): the browser launcher, geocoding, tile and geocoder URLs, the livemap geom.
        "frontend_context",
        "geo_data",
        "settings_utils",
        "tilesets",
        "geom_livemap_",
    }
)
"""Submodules of the allowed packages that test, build, start processes, run LaTeX or import by name (validator
review of 2026-10-14: `np.testing.measure` compiles and execs its string). Banned like `ESCAPE_ATTRIBUTES`: as an
attribute on any object, as a `from` import and as an import path component below its root. A test pins that every
public first-level submodule of numpy, pandas, matplotlib, seaborn, scikit-learn and the plotting libraries is
either reviewed as safe or banned by name (here, or on its own module in `MODULE_ESCAPES`), so a library upgrade
that adds one fails until someone looks at it."""
UNSAFE_HELPERS: frozenset[str] = frozenset(
    {
        "test",  # np.test, pd.test, mpl.test, scipy's and statsmodels' `test()` run pytest
        "add_newdoc",  # numpy.lib.add_newdoc imports a module by name
        "import_module",  # sklearn.utils.discovery re-exports importlib.import_module
        "import_optional_dependency",  # pandas.core.apply re-exports it: import by name
        "register_backend",
        "switch_backend",  # imports a backend module by name (module://...)
        "backend",  # pd.options.plotting.backend: df.plot() imports the module it names
        "get_registered_canvas_class",
        "math_to_image",  # matplotlib.mathtext writes an image to any path
        "TexManager",
        "usetex",
        "set_usetex",
        "dogplot",  # seaborn fetches an image over the network
        "get_dataset_names",
        "get_data_home",
        "clear_data_home",  # statsmodels deletes its data directory
        "check_internet",
        "urlretrieve",
        "datasets",  # scipy.datasets downloads and caches, statsmodels.api.datasets fetches and deletes
        "webdoc",  # statsmodels opens a browser
        "run_spec",
        "all_estimators",
        "all_displays",
        "all_functions",
        "thumbnail",  # matplotlib.image.thumbnail reads and writes files by path
        "json_dump",  # matplotlib.font_manager writes JSON to any path
        "json_load",
        "save_pickle",
        "parse_lutkepohl_data",
        "make_pdf_to_png_converter",
        "gs_distill",
        "xpdf_distill",
        "Memory",  # joblib's disk cache, `Memory(location)`; sklearn.datasets._lfw re-exports it
        "check_memory",  # sklearn.utils.validation turns a path into that cache: `check_memory("dir")`
        "Parallel",  # sklearn.utils.parallel: `temp_folder` is its eighth positional parameter
        # plotnine (survey of 2026-10-24)
        "save_as_pdf_pages",  # writes a multipage PDF to any path
        "watermark",  # draws any image file the caller names (`matplotlib.image.imread`)
        "PlotnineAnimation",  # an ArtistAnimation whose `save` starts ffmpeg
        "Environment",  # plotnine.mapping.Environment: `eval` of text in a captured namespace
        "bpal",  # mizani's brewer_pal stores an unchecked `getattr(module, name)`: the builtins dict by name
        # altair (survey of 2026-10-24): exec, server, browser, plugin and import-by-name routes
        "eval_block",
        "serve",
        "find_open_port",
        "generate_handler",
        "open_html_in_browser",
        "browser_renderer",
        "jupyter_renderer",
        "open_editor",
        "entry_points",  # importlib.metadata.entry_points: every installed entry point's `.load()`
        "importlib_metadata_get",
        "PluginRegistry",  # `.enable(<unregistered name>)` loads an entry point
        "renderers",
        "vegalite_compilers",
        "find_spec",
        "exec_module",
        "import_vl_convert",
        "import_vegafusion",
        "import_pyarrow_interchange",
        "register_font_directory",  # vl_convert reads every font file under a directory
        "javascript_bundle",  # embeds caller JavaScript in the HTML artifact
        "UrlData",  # a data URL the renderer fetches
        "topo_feature",
        # The adversarial pass over the surveys (2026-10-25): an image mark's `file://` href is read from disk by
        # vl_convert's SVG renderer and drawn into the PNG, past the audit hook (native code) and the no-egress
        # sandbox; `alt.limit_rows(df)` hands out a narwhals frame whose `.implementation.to_native_namespace()`
        # is the pyarrow module (file reads and writes with no audit event); `transformed_data` evaluates the
        # chart's datasets in VegaFusion, which loads `url` data from files.
        "mark_image",
        "Url",
        "UrlValue",
        "UrlDatum",
        "limit_rows",
        "to_eager_narwhals_dataframe",
        "arrow_table_from_dfi_dataframe",
        "to_native_namespace",
        "transformed_data",
        "JupyterChart",
        "display",
        # Every plotnine plot carries `.environment`, the Environment captured from the plot's frame, whose
        # `.namespace["os"]` is the `os` module as a value (the same pass); banning the class name alone leaves
        # the instance route open. `qplot` evaluates its aesthetics like `aes` and takes `data=` and labels
        # next to them, so the expression rule cannot tell its arguments apart; `from_formula` hands its first
        # positional to patsy like the banned `formula=` keyword (the validator-tests pass of 2026-10-25).
        "environment",
        "namespace",
        "namespaces",
        "qplot",
        "from_formula",
        # lets-plot (survey of 2026-10-24): the writers next to `ggsave` (`to_html` is in `BANNED_IO`, `show` in
        # `BANNED_ATTRIBUTES`), the browser hook and its page context, import by name (`LazyModule("subprocess")`),
        # the livemap geom and its tile configs, the geocoders and the requests they send, and `pkgutil.extend_path`
        # left on the package root. No catalogue file of another library uses any of these names.
        "to_png",
        "to_svg",
        "to_pdf",
        "setup_show_ext",
        "WebBrHtmlPageContext",
        "LazyModule",
        "geom_livemap",
        "maptiles_zxy",
        "maptiles_lets_plot",
        "maptiles_solid",
        "maptiles_chessboard",
        "geocoding_service",
        "geocode",
        "geocode_cities",
        "geocode_counties",
        "geocode_states",
        "geocode_countries",
        "reverse_geocode",
        "get_geocodes",
        "get_centroids",
        "get_boundaries",
        "get_limits",
        "extend_path",
        # Import machinery and package data by name wherever a package re-exports it (the reachability walk of
        # 2026-10-31, F7 of PB-1's review): `pkgutil.get_data` reads any file relative to a package it imports by name,
        # and importlib's spec builders take a loader. matplotlib's `Line2D.get_data()` goes with them; no catalogue
        # file calls it, and `get_xdata()` and `get_ydata()` stay.
        "get_data",
        "spec_from_loader",
        "spec_from_file_location",
        "module_from_spec",
        # The `types` module is re-exported by typing, dataclasses, matplotlib.cbook and pandas (the same walk):
        # `new_class` builds a class from a callable body, which a class statement and three-argument `type()` are
        # refused for, and `ModuleType` a module object a loader could run code into.
        "new_class",
        "prepare_class",
        "ModuleType",
        # The identity walk of 2026-11-02 (`test_no_admitted_module_hands_out_a_banned_object`): statsmodels'
        # `graphics.functional` re-exports multiprocessing's `Pool`, which starts worker processes, and altair's
        # `utils.schemapi` binds `importlib.metadata.version` as `importlib_version` (`altair.version` below).
        "Pool",
        "importlib_version",
        # Runtime class/namespace builders (survey of 2026-12-18). The static model refuses a dunder only where its
        # name is a literal (`_DUNDER_NAME`/`_DUNDER_IN_TEXT`); these turn a runtime mapping or keyword set into named
        # members, so a name assembled at runtime never appears as a literal. The enum functional API is the proven
        # route: a dunder dict key is kept as a class attribute (enum takes only non-dunder keys as members) and is
        # inherited by every member, so the member hands numpy a `__array_interface__` (or a sibling protocol) built
        # at runtime. `type()` (three-argument), `new_class` and `prepare_class` are refused above; these are the other
        # known builders, and none is needed by any catalogue plot. `SimpleNamespace` is unreachable today (`types` is
        # not an allowed import) and is listed for depth.
        "Enum",
        "IntEnum",
        "StrEnum",
        "Flag",
        "IntFlag",
        "ReprEnum",
        "EnumMeta",
        "EnumType",
        "namedtuple",
        "NamedTuple",
        "make_dataclass",
        "SimpleNamespace",
        # A metaclass builds a class from a mapping, as three-argument `type` does. pandas keeps one under the plain
        # name `type`, so that attribute is only read as a question or written (`_check_attributes`). `mro` lists a
        # class and its bases as values, past the rules that find a class by its name (`SPELLED_CALLS`).
        "type",
        "mro",
        "ABCMeta",
        "NamedTupleMeta",
        "CategoricalDtypeType",
        "HolidayCalendarMetaClass",
        "DTypeClass",
        "MetaConfig",
        "MetaHasProps",
        "RegistryHierarchyMeta",
        "Register",
        # Attribute access by a string argument: these copy, set or register the attributes a string names.
        "wraps",
        "update_wrapper",
        "temp_setattr",
        "register_dataframe_accessor",
        "register_series_accessor",
        "register_index_accessor",
        # A string these take is a patsy formula, evaluated as Python like the banned `formula=`.
        "AnovaRM",
        "plot_partregress",
    }
)
"""Public functions and classes of the allowed modules that exec, start a process, import by name, fetch or write
files (survey of 2026-10-14). Banned as attributes on any object and as `from` imports, like `BANNED_ATTRIBUTES`;
`_UNSAFE_HELPER_PATTERN` adds the families `print_*` (a canvas writing any format to any path, past the savefig
rule) and `x13_*` (statsmodels' X-13 runners)."""
MODULE_ESCAPES: frozenset[str] = frozenset(
    {
        "calendar.main",
        "random.main",
        # `pathlib.Path` re-exported (plotnine's `data` and `ggplot` modules, altair's `utils.data` and
        # `display`), a `Path` instance into the package, and `importlib.metadata.version` bound on the
        # package (reads any installed distribution's metadata); `Path` and `version` are plausible names
        # elsewhere (`matplotlib.path.Path`, `numpy.version`).
        "plotnine.data.Path",
        "plotnine.data.DATA_DIR",
        "plotnine.ggplot.Path",
        "altair.utils.data.Path",
        "altair.vegalite.v6.display.Path",
        # The same class where matplotlib and statsmodels re-export it (the identity walk of 2026-11-02); matplotlib's
        # own `matplotlib.path.Path`, which markers and patches use, is another class and stays.
        "matplotlib.Path",
        "matplotlib.cbook.Path",
        "matplotlib.font_manager.Path",
        "matplotlib.image.Path",
        "matplotlib.style.Path",
        "statsmodels.tsa.vector_ar.util.Path",
        "altair.version",
        "mizani.version",
        # cairosvg (surveys of 2026-10-24): `parser` reads the main input from any path or URL with an unrestricted
        # fetcher, `surface` writes any path through libcairo and hands out cairocffi, `url` is urlopen, `image`
        # hands out PIL's `Image` and `ImageOps`, `css` cssselect2, `features` the locale module, `test_api` runs
        # pytest; `Path` is pathlib's class and `ROOT` a `Path` instance (the package directory). Each name is
        # plausible elsewhere (`matplotlib.image`, `matplotlib.path.Path`, a `url` column).
        "cairosvg.Path",
        "cairosvg.ROOT",
        "cairosvg.parser",
        "cairosvg.surface",
        "cairosvg.url",
        "cairosvg.image",
        "cairosvg.css",
        "cairosvg.features",
        "cairosvg.test_api",
        # lets-plot: `LetsPlot.set` points the HTML's script and the geocoder at any URL, `setup_show_ext` installs
        # the browser launcher, `cfg` is the private configuration module under a public name (the survey's refute
        # pass: banned by path, because `cfg` is a common name).
        "lets_plot.LetsPlot.set",
        "lets_plot.LetsPlot.setup_show_ext",
        "lets_plot.cfg",
        # plotly (PB-2a, 2026-10-31): `plotly.express.data` reads the package's bundled CSVs (`px.data.iris()`), a name
        # too common to ban (`fig.data`). bokeh: the submodules whose every model runs JavaScript (`callbacks`:
        # `CustomJS`, `OpenURL`), loads a stylesheet or tiles from a URL (`css`, `tiles`), renders HTML templates into
        # the page (`dom`) or calls the Google Maps API (`map_plots`, `plotting.gmap`); their models are banned by
        # name in `LIBRARY_BANS["bokeh"]` too, wherever bokeh re-exports them.
        "plotly.express.data",
        "bokeh.models.callbacks",
        "bokeh.models.css",
        "bokeh.models.dom",
        "bokeh.models.map_plots",
        "bokeh.models.tiles",
        "bokeh.plotting.gmap",
        # contourpy: `util`, its renderers' package. `contourpy.util` is not loaded by `import contourpy`; it is banned
        # as an import (`DENIED_IMPORTS`) and, as defence in depth, as an attribute here, on its module, because
        # `util` is a plausible name elsewhere (`bokeh.util.hex`, `pygal.util`).
        "contourpy.util",
        # Consumers of a string or of a field's name under plain names: `so.Norm(where=...)` is `DataFrame.query`,
        # seaborn's own `bootstrap(func=...)` a getattr on numpy (scipy's takes a function and stays),
        # `distributions.get(name)` one on `scipy.stats`, `sm.formula` patsy, and `dataclasses.replace` rewrites a field
        # of an object after the call that made it was checked.
        "seaborn.objects.Norm",
        "seaborn.algorithms",
        "seaborn.regression.algo",
        "plotnine.stats.distributions",
        "statsmodels.api.formula",
        "dataclasses.replace",
    }
)
"""Escapes banned only on their own module, because the bare name is plausible data: `calendar.main`
sets the process locale through its `-L` option, while `df.main` is a column. Checked against the
resolved attribute path, `from` imports and import paths; the `module-value` rule keeps the module
from reaching it through an expression the resolver cannot follow, and so it does for every path
that leads to an entry (`_ESCAPE_PREFIXES`: `[matplotlib.cbook][0].Path`, `[cbook][0].Path` after
`from matplotlib import cbook`)."""
_ESCAPE_PREFIXES: frozenset[str] = frozenset(
    entry.rsplit(".", cut)[0] for entry in MODULE_ESCAPES for cut in range(1, entry.count(".") + 1)
) - {"plotnine.ggplot"}
"""Every proper prefix of a `MODULE_ESCAPES` entry (`matplotlib.cbook` and `matplotlib` for `matplotlib.cbook.Path`):
a path that resolves to one is only a receiver, a callee or the value of a plain alias (`_check_module_values`).
`plotnine.ggplot` is left out: the package's `__init__` binds the class `ggplot` over the submodule, so that path and
`from plotnine import ggplot` are the class (`isinstance(p, ggplot)` stays allowed), and the module behind
`plotnine.ggplot.Path` is reached only by `import plotnine.ggplot as m`, which the import's own module-value rule
covers."""
_ESCAPE_NAMES = frozenset(entry.rpartition(".")[2] for entry in MODULE_ESCAPES)
_DATA_FROM_DF = "the data comes only from df = load_user_data(), and the plot reads and writes no files"
IMPORT_ALTERNATIVES: dict[str, str] = {
    **dict.fromkeys(
        ("io", "csv", "json", "pickle", "sqlite3", "urllib", "requests", "http", "pathlib", "shutil", "glob"),
        _DATA_FROM_DF,
    ),
    **dict.fromkeys(("tempfile", "zipfile", "tarfile", "PIL", "imageio", "sklearn.datasets"), _DATA_FROM_DF),
    **dict.fromkeys(("scipy.io", "scipy.datasets", "pandas.io", "numpy.lib.format"), _DATA_FROM_DF),
    "os": 'os only as THEME = os.getenv("ANYPLOT_THEME", ...) after a plain import os',
    "sys": "a plot needs nothing from the interpreter: remove the import",
    "random": "values come from df; a seeded np.random.default_rng(<int>) is only for jitter, never to sample the rows",
    "secrets": "values come from df; a seeded np.random.default_rng(<int>) is only for jitter, never to sample the rows",
    "locale": "format numbers with f-strings or matplotlib.ticker.FuncFormatter, which need no locale",
    "string": "use str methods, f-strings and literals",
    "dateutil": "parse dates with pandas.to_datetime or datetime, time zones with zoneinfo",
    "pytz": "use zoneinfo for time zones",
    "statsmodels.formula": "fit with statsmodels.api on arrays taken from df",
    "scipy": "import the scipy submodule itself, such as scipy.stats or scipy.fft",
    "vl_convert": "altair writes the PNG itself through chart.save(); import nothing from vl_convert",
    "plotnine.data": _DATA_FROM_DF,
    "altair.datasets": _DATA_FROM_DF,
    "lets_plot.geo_data": _DATA_FROM_DF,
    "contourpy.util": "draw the contours with the plotting library; contourpy.util's renderers write files and open windows",
}
"""What a `banned-import` repair line suggests instead, by module path or its longest known prefix."""
DEFAULT_IMPORT_ALTERNATIVE = (
    "use numpy, pandas, scipy's computing modules, sklearn, statsmodels.api, the plotting library, or pure "
    "standard modules such as math, datetime, collections, re, warnings or zoneinfo"
)
# Third-party roots a banned import is logged under: the catalogue's banned plotting
# helpers, the catalogue's other plotting libraries, and data and science packages a
# model may reach for. A root missing here is logged as `?`; add it when a run shows one.
THIRD_PARTY_MODULES: frozenset[str] = frozenset(
    {
        "adjustText",
        "cartopy",
        "matplotlib_venn",
        "qrcode",
        "squarify",
        "wordcloud",
        "pygal_maps_world",
        "cairocffi",
        "cssselect2",
        "tinycss2",
        "altair",
        "bokeh",
        "highcharts_core",
        "lets_plot",
        "plotly",
        "plotnine",
        "pygal",
        "IPython",
        "geopandas",
        "networkx",
        "openpyxl",
        "polars",
        "pyarrow",
        "shapely",
        "skimage",
        "sympy",
        "xarray",
        "yaml",
    }
)
LOGGED_MODULES: frozenset[str] = frozenset(
    {
        *sys.stdlib_module_names,
        *COMMON_IMPORTS,
        *SHARED_SCIENCE_IMPORTS,
        *DENIED_IMPORTS,
        *(module for modules in LIBRARY_IMPORTS.values() for module in modules),
        *IMPORT_ALTERNATIVES,
        *THIRD_PARTY_MODULES,
        *DATA_IO_MODULES,
    }
)
"""The closed vocabulary of `Finding.module`: no word in it comes from a model or a user."""
UNKNOWN_MODULE = "?"
"""The label of a banned import with no prefix in `LOGGED_MODULES`."""
# `read_*` (pandas readers), `fetch_*` (sklearn downloaders), `load*` (`np.load`,
# `np.loadtxt`, `sns.load_dataset`, sklearn's `load_*`).
_BANNED_IO_PATTERN = re.compile(r"^(?:read_\w+|fetch_\w+|load\w*)$")
BUILTIN_DATASET_RULE = "built-in-dataset"
"""The rule of an example dataset the original loads (`validate_original`), which the eligibility scan turns into a
coupling hint (module docstring, "Example datasets"). It is named for scikit-learn's built-in data and covers
seaborn's `load_dataset` as well, which downloads: accepted only because the original never runs."""
SKLEARN_DATASETS = "sklearn.datasets"
SKLEARN_BUILTIN_DATASETS: frozenset[str] = frozenset(
    {
        # The toy loaders, which read the small tables bundled with scikit-learn and take no path.
        "load_breast_cancer",
        "load_diabetes",
        "load_digits",
        "load_iris",
        "load_linnerud",
        "load_wine",
        # The generators, which draw in memory: every `make_*` of scikit-learn 1.9.1.
        "make_biclusters",
        "make_blobs",
        "make_checkerboard",
        "make_circles",
        "make_classification",
        "make_friedman1",
        "make_friedman2",
        "make_friedman3",
        "make_gaussian_quantiles",
        "make_hastie_10_2",
        "make_low_rank_matrix",
        "make_moons",
        "make_multilabel_classification",
        "make_regression",
        "make_s_curve",
        "make_sparse_coded_signal",
        "make_sparse_spd_matrix",
        "make_sparse_uncorrelated",
        "make_spd_matrix",
        "make_swiss_roll",
    }
)
"""The `sklearn.datasets` names a catalogue original may load its example data with (`validate_original`). Not
`load_files`, `load_svmlight_file` and `load_svmlight_files`, which read a path they are given, not the sample images,
and no `fetch_*`, which download: those stay refused in the original too (seaborn's download is the one exception,
`SEABORN_LOADER`)."""
SEABORN = "seaborn"
SEABORN_LOADER = "seaborn.load_dataset"
"""seaborn's example-data loader, which downloads `<name>.csv` from GitHub and caches it: accepted in the original only,
because the original never runs, and refused in every form that runs like any download."""
_SEABORN_LOADER_NAMES = frozenset({"load_dataset"})
_BUILTIN_DATASET_RULES = frozenset({"banned-import", "banned-call"})
"""The rules whose finding on an example dataset's node (`_Scan.builtin_datasets`) `validate_original` reports as
`BUILTIN_DATASET_RULE`: the import the allowlist refuses and the loader name the I/O pattern refuses."""
_UNSAFE_HELPER_PATTERN = re.compile(r"^(?:print_\w+|x13_\w+)$")
_ANY_RECEIVER_ESCAPES = ESCAPE_ATTRIBUTES | UNSAFE_SUBMODULES
"""Banned as an attribute on any object, as a `from` import and as an import path component below its root."""
# matplotlib settings that start a program (LaTeX, ffmpeg, ImageMagick, Ghostscript), import a module by name (a
# backend, pandas' plotting backend) or open a server, matched against every string literal shaped like a setting
# key (lower-case dotted words), wherever it appears: a dict key, a subscript, `rc_context`, `set_theme(rc=...)`,
# `pd.set_option`. "TeX" is the `ismath` value that sends a text through LaTeX (`TextPath`, `text2path`).
_RC_KEY_SHAPE = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z0-9_]+)*$")
_UNSAFE_RC_KEY = re.compile(
    r"^(?:animation|pgf|webagg)\.|(?:^|\.)(?:backend|backend_fallback|usetex)$|_path$|latex|ffmpeg|imagemagick|"
    r"distiller|convert_"
)
UNSAFE_TEXT_VALUES = frozenset({"TeX"})
RC_NAMES = frozenset({"rcParams", "rcParamsDefault", "rcParamsOrig"})
"""matplotlib's settings dicts: written only through a literal key or `.update` with a dict literal (`_check_rc`)."""
_RC_READERS = frozenset({"update", "get", "copy"})
_RC_CONSUMERS = frozenset({"rc_context", "context", "theme_matplotlib"})
"""Calls that take settings as a dict (`mpl.rc_context({...})`, `plt.style.context({...})`, plotnine's
`theme_matplotlib(rc={...})`): literal keys only."""
_RC_FILE_READERS = frozenset({"rc_context", "theme_matplotlib"})
"""`rc_context(rc, fname)` and plotnine's `theme_matplotlib(rc, fname)` load every setting from the file `fname`
names (`rc_params_from_file`), whose keys the string rule never sees: no second positional, no `fname=`."""
BANNED_KEYWORDS = frozenset(
    {
        "usetex",
        "backend",
        "memory",
        "temp_folder",
        "cachedir",
        "formula",
        "url",
        "file_obj",
        "unsafe",
        "url_fetcher",
        "eval_str",
        "importance_getter",
        "dep_data",
    }
)
"""Keyword arguments banned on any call: `usetex=True` sends a text through LaTeX (`ax.text`, `TextPath`, `plt.rc`),
`backend=` imports a backend module by name (`savefig(backend="module://...")`). `memory=` is a joblib cache
directory that scikit-learn writes fitted steps to (`Pipeline`, `make_pipeline`, `AgglomerativeClustering`,
`FeatureAgglomeration`, `OPTICS`, all keyword-only), `temp_folder=` the directory joblib's `Parallel` spills arrays to,
and `cachedir=` joblib's older name for a cache directory. The render guard refuses those writes in the sandbox; the
keywords are banned so the exported code makes none on the machine that runs it (survey of the admitted libraries'
public signatures, 2026-10-14: `location=` names joblib's cache directory too, but matplotlib's colorbar and secondary
axes take it as a side, so joblib's `Memory` is banned by name instead, in `UNSAFE_HELPERS`). `formula=` (plotnine's
`stat_smooth`, `stat_quantile` and `geom_smooth`, statsmodels' `from_formula`) hands a string to patsy, which
`exec`s Python while it parses it; the render guard refuses that `exec`, so the keyword is refused first (no
matplotlib or seaborn catalogue file uses it). `url=` names an image mark's href in altair (`encode(url=...)`,
`MarkDef(url=...)`), which vl_convert reads from disk for a `file://` value, and matplotlib artists' SVG hyperlink,
which a PNG never carries (one catalogue file, altair's image mark, uses it); cairosvg's `svg2png` reads its main
input from any path or URL with `url=` (2 pygal catalogue files) and from a file object with `file_obj=`,
`unsafe=True` lets the SVG's entities and hrefs read files and fetch, and `url_fetcher=` replaces the fetcher that
keeps hrefs to `data:` URLs (survey of 2026-10-24; no catalogue file passes any of the three). `eval_str=True` makes
`inspect.signature` and `Signature.from_callable`, which matplotlib, seaborn and scikit-learn re-export, evaluate the
string annotations of a function the plot defined, which is `eval` (the Fable review of 2026-11-02)."""
LIBRARY_BANS: dict[str, frozenset[str]] = {
    # `Chart.from_dict` and `from_json` build a chart from a spec the string rules cannot read (an image mark with
    # a `file://` href); pandas' `DataFrame.from_dict` is ordinary with the other libraries, so the ban is altair's.
    # `data_transformers.enable("json")` and `enable("csv", filename=...)` make every save write the chart's data
    # to a file, and `.register(name, fn)` with `.enable(name)` is the plugin hook of every altair registry
    # (renderers, themes, compilers); the catalogue only calls `data_transformers.disable_max_rows()`.
    "altair": frozenset({"from_dict", "from_json", "enable", "register"}),
    # The statistics of `seaborn.objects` keep a function and hand it to pandas when the plot is drawn, a string too.
    # Until then whatever writes a field of an object could give them another one, so no check of the call holds.
    "seaborn": frozenset({"Agg", "Est"}),
    # pygal and cairosvg (surveys of 2026-10-24, the pygal draft of 2026-10-26): pygal's renderers that open a
    # browser or import pyquery, lxml, flask or django, and the live ElementTree (`render_tree`, `add_xml_filter`,
    # `xml_filters`); `pygal.util.cut`, an unchecked `getattr` by string (`cut([obj], "ctypes")`), and `template`,
    # `str.format` on a caller string; the plugin entry points and their import hook; `Config._update`, which merges
    # any dict into a chart's options past the `css`/`js` rule. cairosvg's other writers and its surfaces, which
    # libcairo opens natively, its parser and fetchers; cairocffi as `.cairo`, its `ffi`, `dlopen` and
    # `find_library` (which runs ldconfig and gcc), the pycairo shim and the file readers and writers of its
    # surfaces. `cut` is pandas' binning function with the other libraries, the rest are plausible names there.
    # `svg` and `nodes` are the same live tree while a chart draws itself, `Svg` its class, and `decorate` and `alter`
    # the helpers that are handed its elements. A file that draws more adds SVG text to what `render()` returns.
    "pygal": frozenset(
        {
            "svg",
            "nodes",
            "Svg",
            "decorate",
            "alter",
            "render_in_browser",
            "render_pyquery",
            "render_table",
            "render_response",
            "render_django_response",
            "render_tree",
            "add_xml_filter",
            "xml_filters",
            "cut",
            "template",
            "entry_points",
            "PluginImportFixer",
            "_update",
            "svg2pdf",
            "svg2ps",
            "svg2eps",
            "svg2svg",
            "SURFACES",
            "Tree",
            "fetch",
            "safe_fetch",
            "read_url",
            "fetch_url",
            "cairo",
            "ffi",
            "dlopen",
            "find_library",
            "install_as_pycairo",
            "write_to_png",
            "create_from_png",
            "PDFSurface",
            "PSSurface",
            "SVGSurface",
            "PNGSurface",
            "EPSSurface",
        }
    ),
    # `LayerSpec.props()` hands out the spec's own dict, so code could rewrite a field the native bridge reads (an
    # image layer's `href`) after the check (the lets-plot spike of 2026-10-26); `props` is a plausible name elsewhere.
    "letsplot": frozenset({"props"}),
    # plotly (PB-2a, 2026-10-31): the figure's other writers and its browser, which kaleido starts (`write_image`,
    # `to_image`, `full_figure_for_development`), the HTML writers (`write_html`; `to_html`, `write_json` and `show`
    # are banned everywhere), the widget and the bundle getter, the map token, figure_factory's county choropleth,
    # which reads shapefiles, and `optional_imports.get_module`, an import by name. The figure is saved only by the
    # pinned statement (`code/figure.py`), which the scan never sees.
    "plotly": frozenset(
        {
            "write_image",
            "write_html",
            "to_image",
            "full_figure_for_development",
            "FigureWidget",
            "get_plotlyjs",
            "set_mapbox_access_token",
            "create_county_choropleth",
            "optional_imports",
            "get_module",
            "offline",
            # Writes past plotly's validators, which the exported HTML puts into a `style` attribute unescaped
            # (`plotly/io/_html.py`).
            "plotly_relayout",
            "plotly_update",
            "plotly_restyle",
            # Map tiles and geodata from the network (owner decision of 2026-10-31: refused in the run form, where
            # the sandbox could only fail them); the map traces draw with WebGL besides.
            "Scattergeo",
            "Choropleth",
            "Scattermap",
            "Scattermapbox",
            "Choroplethmap",
            "Choroplethmapbox",
            "Densitymap",
            "Densitymapbox",
            "scatter_geo",
            "line_geo",
            "choropleth",
            "scatter_map",
            "line_map",
            "density_map",
            "choropleth_map",
            "scatter_mapbox",
            "line_mapbox",
            "density_mapbox",
            "choropleth_mapbox",
            "add_scattergeo",
            "add_choropleth",
            "add_scattermap",
            "add_scattermapbox",
            "add_choroplethmap",
            "add_choroplethmapbox",
            "add_densitymap",
            "add_densitymapbox",
            "update_geos",
            "update_maps",
            "update_mapboxes",
        }
    ),
    # bokeh (PB-2a): no JavaScript (every `CustomJS...` model, `OpenURL`, `CustomAction`, the `js_*` callbacks and
    # `HTMLTemplateFormatter`, whose templates compile to code), no markup the page or the exported HTML renders
    # (`Div`, `Paragraph`, `PreText`, the HTML labels and title, dialogs and menus, `SVGIcon`'s raw SVG and
    # `TablerIcon`'s web font), nothing fetched from a URL (the
    # remote data sources, `ImageURL` and `image_url`, imported stylesheets, tile sources and `add_tile`, Google Maps),
    # and none of the writers and browser starters `bokeh.plotting` re-exports (`output_file`, `show`, `curdoc`, ...;
    # `save` is a save name no bokeh rule lists). The page refuses scripts without its nonce and every request, so in
    # the sandbox these fail anyway (PB-1); the exported HTML has no such policy.
    "bokeh": frozenset(
        {
            "CustomJS",
            "CustomJSCompare",
            "CustomJSExpr",
            "CustomJSFilter",
            "CustomJSHover",
            "CustomJSTickFormatter",
            "CustomJSTicker",
            "CustomJSTransform",
            "CustomAction",
            "CustomCode",
            "Callback",
            "OpenURL",
            # Callbacks that set a property by name on a click or a change, in the exported HTML too: every model of
            # `bokeh.models.callbacks` (3.10.1) is refused (Fable review of PB-2a).
            "SetValue",
            "ToggleVisibility",
            "set_select",
            "HTMLTemplateFormatter",
            "js_on_event",
            "js_on_change",
            "js_on_click",
            "js_link",
            "js_event_callbacks",
            "js_property_callbacks",
            "Div",
            "Paragraph",
            "PreText",
            "Markup",
            "HTMLAnnotation",
            "HTMLLabel",
            "HTMLLabelSet",
            "HTMLTitle",
            "Dialog",
            "OpenDialog",
            "CloseDialog",
            "Menu",
            "ToolMenu",
            "MenuItem",
            "ActionItem",
            "SVGIcon",
            "TablerIcon",
            "dom",
            "AjaxDataSource",
            "ServerSentDataSource",
            "WebDataSource",
            "ImageURL",
            "image_url",
            "ImageURLTexture",
            "ImportedStyleSheet",
            "GlobalImportedStyleSheet",
            # CSS of the code's own, which can load a URL (`url(...)`, `@import`) when the exported HTML is opened.
            "StyleSheet",
            "InlineStyleSheet",
            "GlobalInlineStyleSheet",
            "Styles",
            "stylesheets",
            "styles",
            # UI elements with content of their own, which no catalogue plot uses; the renderer refuses every model
            # outside the catalogue's (`render.mjs`, BOKEH_CATALOGUE_MODELS), so the profile names these as well.
            "Tooltip",
            "Pane",
            "Panel",
            "Drawer",
            "Examiner",
            # MathML, whose elements MathJax gives an `href`; TeX's `\href` and `\style` are refused in strings.
            "MathML",
            "MathMLGlyph",
            "mathml",
            "TileSource",
            "MercatorTileSource",
            "TMSTileSource",
            "WMTSTileSource",
            "BBoxTileSource",
            "QUADKEYTileSource",
            "TileRenderer",
            "add_tile",
            "GMapPlot",
            "GMap",
            "GMapOptions",
            "gmap",
            "output_file",
            "output_notebook",
            "reset_output",
            "curdoc",
            "export_png",
            "export_svg",
            "export_svgs",
            "file_html",
            "components",
            "autoload_static",
            "server_document",
            "server_session",
            "push_notebook",
            # Import by name: a property's `Instance("module.Class")` imports its module on first use, and
            # `instance_type` and `Model.lookup` reach it from any model (`bokeh/core/property/instance.py`);
            # `import_optional` and `import_required` import any module by name (`bokeh.util.dependencies`).
            "instance_type",
            "lookup",
            # The other routes to a property object (whose type builds such an `Instance`) and to a model class by
            # name: a class-level descriptor's `.property`, the descriptor lists, `parameters()`'s annotations.
            "property",
            "descriptors",
            "properties_with_refs",
            "dataspecs",
            "query_properties_with_values",
            "parameters",
            "model_class_reverse_map",
            # Writes past the checks above: `set_from_json("tooltips", ...)` names a property by string, and
            # `apply_theme` stores values bokeh never validates (`bokeh/core/has_props.py`).
            "set_from_json",
            "apply_theme",
            "import_optional",
            "import_required",
            # A document of its own: JSON patches and themes bypass the model's checks.
            "Document",
            # An `Image` property reads a string that names an existing path and inlines the file
            # (`bokeh/core/property/visual.py`): a tool's or a menu item's icon, a switch's icons.
            "icon",
            "on_icon",
            "off_icon",
        }
    ),
    # plotnine evaluates the strings of these attributes when it draws, and they hold what a plot, a layer or a
    # statistic was given, so a write to one would bring in a string the walk never read (module docstring,
    # "Expression strings"). `smoothers` fits a formula it is handed in a dict. The names after it are the functions and
    # methods that evaluate what they are handed, a step of the build each, with the namespace they do it in; a test
    # walks the package for more.
    "plotnine": frozenset(
        {
            *("mapping", "facet", "aes_params", "DEFAULT_AES", "DEFAULT_PARAMS", "smoothers"),
            *("use_defaults", "use_defaults_after_scale", "compute_aesthetics", "map_statistic"),
            *("combine_vars", "eval_facet_vars", "evaluate", "evaluation", "predictdf", "quant_pred"),
            *("Environment", "to_patsy_env", "with_outer_namespace"),
        }
    ),
}
"""Names banned as attributes and `from` imports in one library's profile only, like `UNSAFE_HELPERS` there."""
LIBRARY_KEYWORD_BANS: dict[str, frozenset[str]] = {
    "plotly": frozenset({"trendline_options"}),
    "bokeh": frozenset(
        {"icon", "on_icon", "off_icon", "js_event_callbacks", "js_property_callbacks", "stylesheets", "styles"}
    ),
}
"""Keywords, and in bokeh's profile any dict literal's keys, banned in one library's profile only, as `banned-keyword`
(PB-2a survey and review of 2026-10-31): plotly express's `trendline_options`, whose `function` names the pandas method
a rolling trendline calls (a getattr by string, `plotly/express/trendline_functions`; no catalogue file sets it);
bokeh's `Image` properties, which read a file that a string names, its JavaScript callbacks given as properties
(`Button(js_event_callbacks={...})`), and its CSS."""
PRIVATE_NAME_LIBRARIES = frozenset({"plotly", "bokeh"})
"""The profiles that ban a private name (one leading underscore) as an attribute on every receiver and as a keyword,
as the DATA profile bans the attribute (owner decision of 2026-10-31): plotly's `_validate=False`, `fig._layout[...]`
and `fig._validate = False` write past its validators, and neither library's catalogue uses one."""
PRIVATE_ATTRIBUTE_LIBRARIES = PRIVATE_NAME_LIBRARIES | {"plotnine"}
"""The profiles that ban a private attribute on every receiver. A plotnine layer keeps the mapping it was given in one;
a private keyword there is a column of `df.assign(_order=...)`."""
PRIVATE_CALLS: dict[str, frozenset[str]] = {"plotnine": frozenset({"_build"})}
"""The private methods such a profile lets a file call, without arguments. `ggplot._build()` computes what the layers
show, which `violin-basic` reads to place its quartile lines. `draw()` starts with the same call on the same plot, so it
evaluates nothing that `draw()` would not, and leaves nothing behind that `draw()` does not leave."""
URL_CONTEXTS: dict[str, frozenset[str]] = {
    "plotly": frozenset({"geojson", "include_plotlyjs", "include_mathjax"}),
    "bokeh": frozenset({"url", "urls"}),
}
"""Keywords and dict keys that take a URL in one library, where anything but `None` or a bool is refused
(`url-literal`, `_check_url_contexts`): the sandbox has no network, and the exported HTML would fetch a relative URL
from wherever it is opened (owner decision and review of 2026-10-31). plotly's layout image `source` has its own rule (`PLOTLY_IMAGE_CALLS`), since
a sankey's `source` is data; the other libraries' URL keywords are banned outright (altair's `url=`, pygal's
fetchers)."""
PLOTLY_IMAGE_CALLS = frozenset({"add_layout_image", "Image", "add_image"})
"""plotly's calls whose `source=` is an image URL; a `source` inside an `images` value is one too."""
BOKEH_TEMPLATE_TAGS = frozenset(
    {
        *("div", "span", "p", "br", "hr", "b", "strong", "i", "em", "u", "s", "small", "sub", "sup", "code", "pre"),
        *("table", "thead", "tbody", "tr", "th", "td", "ul", "ol", "li", "h1", "h2", "h3", "h4", "h5", "h6"),
    }
)
"""The tags a bokeh hover template may hold: text and layout, nothing that loads, links or runs."""
BOKEH_TEMPLATE_ATTRIBUTES = frozenset({"style", "class"})
MAX_TEMPLATE_VARIANTS = 64
"""How many texts an f-string tooltip may take before the validator stops reading it (two per theme conditional)."""
MAX_TEMPLATE_DEPTH = 8
"""How many names and conditionals deep the validator follows a tooltip string's values."""
_BOKEH_SAFE = re.compile(r"\{\s*safe\s*\}")
"""BokehJS's `{safe}` format, which inserts a field's value as HTML instead of escaping it."""
_MATHJAX_HTML = re.compile(r"\\(?:href|style|class|cssId|data)(?![A-Za-z])")
_LINK_IN_TEXT = re.compile(r"(?i)<a(?=[\s>/])|\bhref\s*=")
"""A link in a plotly text (`<a ...>`, an `href`), which plotly.js draws as a link the exported page follows."""
"""MathJax's HTML commands, which bokeh's MathJax bundle loads (`HtmlConfiguration`): a TeX label could link
anywhere (`\\href{javascript:...}`) or load CSS."""
_PATH_INDEX = re.compile(r"\[\d+\]")
_MARKUP_OPEN = re.compile(r"<(?=[A-Za-z/!?]|$)")
"""A `<` that an HTML parser reads as markup, or one at the end of a string that a concatenation could continue."""
_TEMPLATE_TAG = re.compile(
    r"<(/?)([A-Za-z][A-Za-z0-9]*)((?:\s+[A-Za-z][A-Za-z-]*\s*=\s*(?:\"[^\"<>]*\"|'[^'<>]*'))*)\s*/?>"
)
_TEMPLATE_ATTRIBUTE = re.compile(r"([A-Za-z][A-Za-z-]*)\s*=\s*(?:\"([^\"<>]*)\"|'([^'<>]*)')")
_UNSAFE_TEMPLATE_VALUE = re.compile(r"(?i)url\s*\(|image-set\s*\(|expression\s*\(|javascript:|[&\\@$]")
"""What a template's `style` or `class` value may not hold: a CSS function that loads, an entity or an escape that
could spell one, a placeholder whose value BokehJS would insert into the attribute."""
_NUMERIC_SPEC = re.compile(r"[+\- ]?#?0?\d*[,_]?(?:\.\d+)?[bdeEfFgGnoxX%]")
"""A format spec that prints a number only (`:.3f`, `:,d`, `:.1%`): no fill character, no `c`, and a type, since
`:.3` of a string prints the string's start."""
_STRING_DISPATCH_METHODS = frozenset({"agg", "aggregate", "apply", "transform", "applymap", "filter"})
"""pandas methods whose function may be a string, which pandas looks up by `getattr` on the table, then on numpy."""
DISPATCH_FUNCTIONS = frozenset(
    {
        # pandas: reductions and transforms of a column, a table or a group.
        *("abs", "all", "any", "bfill", "count", "cumcount", "cummax", "cummin", "cumprod", "cumsum", "describe"),
        *("diff", "ffill", "fillna", "first", "head", "idxmax", "idxmin", "interpolate", "isna", "kurt", "kurtosis"),
        *("last", "max", "mean", "median", "min", "mode", "ngroup", "notna", "nth", "nunique", "ohlc", "pct_change"),
        *("prod", "product", "quantile", "rank", "round", "sem", "shift", "size", "skew", "std", "sum", "tail"),
        *("unique", "value_counts", "var"),
        # numpy, where pandas looks a name up that the table does not have.
        *("argmax", "argmin", "average", "ceil", "exp", "expm1", "floor", "log", "log10", "log1p", "log2", "nanmax"),
        *("nanmean", "nanmedian", "nanmin", "nanstd", "nansum", "ptp", "sign", "sqrt", "square"),
        # Vega-Lite's aggregates, which altair's `.aggregate("distinct")` names. pandas and numpy have no function of
        # these names; for `values`, pandas returns the data.
        *("ci0", "ci1", "distinct", "missing", "q1", "q3", "stderr", "stdev", "stdevp", "valid", "values"),
        *("variance", "variancep"),
    }
)
"""The names a string may give a dispatching call (`df.agg("mean")`). Each only computes; a test holds the list apart
from every banned name. A list of what is allowed, because pandas and numpy have far more members than a list of what
is refused could follow."""
_FUNCTION_ARGUMENTS: dict[str, tuple[int, str]] = {
    "pivot_table": (3, "aggfunc"),
    "crosstab": (5, "aggfunc"),
    "NamedAgg": (1, "aggfunc"),
    "interaction_plot": (3, "func"),
}
"""The other calls of pandas and statsmodels that take such a function, at this position or as this keyword."""
_TABLE_METHODS = _STRING_DISPATCH_METHODS | {"pivot_table"}
"""Methods of a table, which take it first when they are called on their class or module (`pd.pivot_table(df, ...)`)."""
_FUNCTION_KEYWORDS = frozenset({"aggfunc", "estimator"})
"""Keywords that take such a function on any call (`sns.barplot(estimator="median")`), and the attributes an object
keeps it in, which no plot writes."""
_PYGAL_DRAWING = (
    ' → add SVG text to the rendered chart: svg = chart.render().decode().replace("</svg>", extra + "</svg>"), '
    "saved with cairosvg.svg2png(bytestring=svg.encode(), write_to=...)"
)
"""How a pygal file draws what the chart has no option for."""
_BAN_HINTS = {
    **dict.fromkeys(
        ("Agg", "Est"), " → aggregate the table before the plot: df.groupby('a', as_index=False).agg(b=('b', 'mean'))"
    ),
    **dict.fromkeys(
        ("mapping", "facet"),
        " → write the aesthetics in aes(), imported from plotnine itself, and the facets in the facet call; a column "
        "of that name must be subscripted",
    ),
    **dict.fromkeys(
        ("use_defaults", "use_defaults_after_scale", "compute_aesthetics", "map_statistic"),
        " → write the expression in aes(); the plot computes it when it draws",
    ),
    "evaluate": " → call a scipy density itself: kde(x)",
    "obj": " → a column of that name must be subscripted",
    **dict.fromkeys(("svg", "nodes"), _PYGAL_DRAWING),
}
"""What to write instead of a banned attribute, where the model would not know it."""
FUNCTION_MODULES = frozenset(
    {
        *("cmath", "math", "numpy", "numpy.linalg", "operator", "pandas", "scipy.special", "scipy.stats"),
        *("statistics", "textwrap", "datetime.date", "datetime.datetime", "pandas.DataFrame", "pandas.Series"),
        "pandas.Timestamp",
    }
)
"""The modules and classes whose own members a dispatching call may take as its function (`np.ptp`, `pd.to_numeric`,
`pd.Series.mode`). Every other import goes into a lambda, because many modules also hold lists and dicts, which a file
could change before the call reads them."""
FUNCTION_MODULE_CONTAINERS = frozenset({"numpy.sctypeDict", "numpy.typecodes"})
"""The lists and dicts among the members of `FUNCTION_MODULES`; a test walks the modules for more."""
_BUILTIN_TYPES = frozenset({"bool", "complex", "dict", "float", "int", "list", "set", "str", "tuple"})
"""Builtin classes whose methods a dispatching call may take (`str.upper`); nothing can write to their members."""
_TYPE_READERS = frozenset({"isinstance", "issubclass", "print", "repr", "str"})
"""Builtins that read a class and hand none out, so `type(x)` may be their argument."""
_CONTAINER_NODES = (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)
"""Expressions whose value can change after the walk read them."""
_REBUILD_NODES = (*_CONTAINER_NODES, ast.Tuple)
"""What `type(box)(...)` may be given: numbers and points written in place, never a class or a text."""
EXPRESSION_CALLS = frozenset({"aes", "after_stat", "after_scale", "stage", "facet_wrap", "facet_grid"})
"""plotnine calls whose string arguments it compiles and evaluates when they are not column names (module
docstring, "Expression strings"); `qplot`, which evaluates its aesthetics the same way, is banned by name."""
FACET_CALLS = frozenset({"facet_wrap", "facet_grid"})
FACET_KEYWORDS = frozenset({"facets", "rows", "cols"})
"""The facet calls' formula arguments; their other keywords (`ncol`, `scales`, `labeller`) are no expressions."""
EXPRESSION_LIBRARIES = frozenset({"plotnine"})
"""The profiles that check `EXPRESSION_CALLS`."""
MAPPING_CALLS = frozenset({"aes"}) | FACET_CALLS
"""The expression calls whose result holds the strings until the plot is drawn. `after_stat` and its kin stand inside an
`aes` call, and nothing else takes one."""
_LAYER_CALL = re.compile(r"ggplot|annotate|(?:annotation|geom|stat)_\w+")
"""plotnine's calls that take a mapping or the parameters of a layer; a test walks the package for more."""
_MAPPED_CALL = re.compile(r"ggplot|(?:geom|stat)_\w+")
"""The ones that take a mapping, as `mapping=` or among their first two arguments."""
_PLAIN_GROUP = re.compile(r'[^"\\\r\n]*')
"""A layer's `group=` text that stays a text: plotnine writes it between double quotes and evaluates the result."""
_VALUE_READERS = frozenset({"dict", "len", "list", "max", "min", "sorted", "sum", "tuple"})
"""Builtins that take a table or a dict apart when it is their one argument, and keep no reference to it. Of several
arguments, `max` and `min` return one, and `sum` adds to the second."""
_EACH_READERS = frozenset({"enumerate", "print", "zip"})
"""The ones that do so with each of their arguments."""
_DICT_WRITERS = frozenset({"clear", "pop", "popitem", "setdefault", "update"})
COLUMN_FUNCTIONS = frozenset({"factor", "reorder"})
"""The functions plotnine itself puts into an expression string's namespace; each makes a categorical of a column."""
_OLD_STATISTIC = re.compile(r"\bstat\(|\.\.\w+\.\.")
"""The old spellings of `after_stat("count")`, `"stat(count)"` and `"..count.."`: plotnine takes the marks out and
evaluates what is left, which is another text than the one the walk reads."""
PYGAL_CONFIG_KEYS = frozenset({"css", "js", "defs"})
"""pygal's chart options that read files or embed markup (module docstring, "pygal's config")."""
PYGAL_MARK_ATTRIBUTES: dict[str, frozenset[str]] = {
    "node": frozenset(
        {
            *("r", "rx", "ry", "width", "height", "transform", "opacity", "fill", "fill-opacity", "style"),
            *("stroke", "stroke-width", "stroke-opacity", "stroke-dasharray", "stroke-linecap", "stroke-linejoin"),
        }
    ),
    "xlink": frozenset({"href", "target"}),
}
"""The entries of a value's dict (`{"value": 3, "node": {"r": 8}}`) that pygal writes as attributes of its mark → the
attributes they may set: the mark's size, place and paint, and a link's target."""
PYGAL_PRIVATE_SETTINGS = frozenset({"_series_margin", "_serie_margin", "_self_close", "_fill", "_plot"})
"""The private names of a chart that a file may assign: three settings, and the two methods it may replace, `_fill`,
which gets points, and `_plot`, which gets nothing. pygal hands others the elements it draws; a test walks it."""
PYGAL_PACKAGE_CSS = frozenset({"file://style.css", "file://graph.css", "file://base.css"})
"""pygal's own stylesheets (`Config.css` defaults and `base.css`), which a `css=` list repeats before its `inline:`
rules (14 catalogue files); pygal reads them from its package's `css` directory."""
_INLINE_CSS = "inline:"
_GOOGLE_FONT = "googlefont:"
_SVG_NAMESPACE = re.compile(r"\{?http://www\.w3\.org/(?:2000/svg|1999/xlink)(?=[\"'}\s]|$)")
"""The SVG and XLink namespace names, also in Clark notation (`{...}rect`), followed by a quote, `}`, whitespace or the
end; an XML parser compares them and never fetches them, so pygal's URL rule drops them before it looks."""
LETSPLOT_BUILDERS = frozenset({"lets_plot.layer_tooltips", "lets_plot.layer_labels", "lets_plot.smooth_labels"})
"""lets-plot's tooltip and label builders, whose `.format(field, format)` sets a spec field (module docstring)."""
LETSPLOT_BUILDER_METHODS = frozenset(
    {
        "line",
        "format",
        "title",
        "anchor",
        "min_width",
        "disable_splitting",
        "color",
        "size",
        "inherit_color",
        "eq",
        "label_x",
        "label_y",
    }
)
"""The builders' methods, each of which returns the builder itself (lets-plot 4.11.0, `plot/tooltip.py` and
`plot/annotation.py`), so a chain of them never reaches a string's `format`."""
_LETSPLOT_OBJECT = "lets_plot.LetsPlot"
_DIRECT_CALL_ONLY = SAVE_NAMES | {"open"}
"""Attributes that may only be called where they are named, so the save rule sees their target."""
SPELLED_CALLS: dict[str, frozenset[str]] = {
    "": frozenset({"rc", "rc_context", "theme_matplotlib", "pivot_table", "crosstab", "NamedAgg", "interaction_plot"}),
    "plotnine": EXPRESSION_CALLS,
    "plotly": PLOTLY_IMAGE_CALLS,
}
"""Calls whose rule finds them by the callee's spelling, by profile (`""`: every profile). They keep their own name and
are only ever called (`_check_spelled_calls`), so an alias or a value never carries one past its rule. A test holds
every call of `_FUNCTION_ARGUMENTS` in it."""
_COLUMN_LIKE_CALLS = frozenset({"stage", "Image", "rc"})
"""The names of `SPELLED_CALLS` a table may well have as a column, read as `df.stage.unique()`."""
# Methods that return text without a target and write to one given as `buf`, with the position of
# `buf` among their positional parameters (`DataFrame.info(verbose, buf, …)`).
_BUFFER_WRITERS: dict[str, int] = {"to_string": 0, "info": 1}

_DUNDER_NAME = re.compile(r"^__\w+__$")
_DUNDER_IN_TEXT = re.compile(r"__\w+__")
_URL_IN_TEXT = re.compile(
    r"(?i)(?:https?|ftp|wss?)://|\b(?:file|data|blob|javascript):\S|(?:^|[\s\"'(=,])/{2,}[a-z0-9_\[%]"
)
"""A URL in a string: a scheme the plot never loads from (`http`, `https`, `ftp`, `ws`, `wss`, followed by `//`;
`file:`, `data:`, `blob:`, `javascript:` followed by text), or a protocol-relative one, which a page reads with its own
scheme: two or more slashes at the start of the string or after a space, a quote, `(`, `=` or `,`, then the first
character of any host (`//host/x`, `//localhost`, `//127.0.0.1:8080`, `//[::1]`, `///example.org`, which a browser reads
as `//example.org`, a percent-encoded name). A matplotlib hatch (`"///"`) and `a // b` are no URL. Since PB-2a, the same
rule in every profile (Copilot's review of #12490 widened the host from a dotted name); no catalogue file of any of the
15 libraries holds one."""

_BANNED_STATEMENTS: dict[type[ast.AST], str] = {
    ast.ClassDef: "class definition",
    ast.AsyncFunctionDef: "async def",
    ast.AsyncFor: "async for",
    ast.AsyncWith: "async with",
    ast.Await: "await",
    ast.Yield: "yield",
    ast.YieldFrom: "yield from",
    ast.Global: "global",
    ast.Nonlocal: "nonlocal",
    ast.MatchClass: "a class pattern with arguments, which reads attributes by name,",
}

_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
"""The statements whose body starts anew for `return`, `break` and `continue`."""

TEXT_FIELDS: frozenset[tuple[str, str]] = frozenset(
    {
        ("Constant", "value"),
        ("Constant", "kind"),
        ("MatchSingleton", "value"),
        ("Interpolation", "str"),
        ("TypeIgnore", "tag"),
        *((node, "type_comment") for node in ("Assign", "For", "AsyncFor", "With", "AsyncWith", "arg")),
        *((node, "type_comment") for node in ("FunctionDef", "AsyncFunctionDef")),
    }
)
"""The string fields of AST nodes that hold text, not an identifier."""


def _identifier_fields() -> dict[type[ast.AST], tuple[str, ...]]:
    """Every node class with a field that holds an identifier, and those fields, read from the grammar itself: every
    field typed as a string that `TEXT_FIELDS` does not list, so one that a new Python version adds is checked until
    someone reviews it. `object` is the type of `MatchSingleton.value` and `Constant.value`."""
    found: dict[type[ast.AST], tuple[str, ...]] = {}
    for node_type in vars(ast).values():
        if not (isinstance(node_type, type) and issubclass(node_type, ast.AST)):
            continue
        fields = tuple(
            name
            for name, kind in getattr(node_type, "_field_types", {}).items()
            if kind in (str, str | None, list[str], object) and (node_type.__name__, name) not in TEXT_FIELDS
        )
        if fields:
            found[node_type] = fields
    return found


IDENTIFIER_FIELDS = _identifier_fields()
_MEMBER_NODES: tuple[type[ast.AST], ...] = (ast.Attribute, ast.keyword, ast.MatchClass)
_IDENTIFIER_KINDS: dict[type[ast.AST], str] = {
    ast.Attribute: "attribute",
    ast.arg: "parameter",
    ast.FunctionDef: "function name",
    ast.keyword: "keyword",
}

_RNG_FACTORY = "numpy.random.default_rng"
_RNG_ALLOWED_METHODS = frozenset({"choice", "permutation", "uniform"})
_RNG_ALLOWED_TEXT = "/".join(f".{method}" for method in sorted(_RNG_ALLOWED_METHODS))
_PALETTE_NAMES = frozenset({"IMPRINT", "IMPRINT_PALETTE"})
_LIST_MUTATORS = frozenset({"append", "extend", "insert", "remove", "pop", "clear", "reverse", "sort"})

_Node = TypeVar("_Node", bound=ast.AST)


@dataclass(frozen=True, slots=True)
class Finding:
    """One validator result: a short kebab-case rule id, one message line, a 1-based line.

    A `banned-import` finding also carries the label of the module path it refused
    (`module_label`, a word of a closed vocabulary) for the attribution log; every other
    finding has None.
    """

    rule: str
    message: str
    line: int | None
    module: str | None = None


def _longest_prefix(path: str, known: Container[str]) -> str | None:
    """The longest dotted prefix of `path` that is in `known` (`scipy.io.matlab` → `scipy.io`), else None."""
    parts = path.split(".")
    for length in range(len(parts), 0, -1):
        prefix = ".".join(parts[:length])
        if prefix in known:
            return prefix
    return None


def module_label(path: str) -> str:
    """The label of a module path for the attribution log: its longest prefix in `LOGGED_MODULES`, else `?`.

    The path is code the model wrote, so only a word of the closed vocabulary is logged:
    `os.path` is `os`, `pandas.io.common` is `pandas.io`, and `patient_records` is `?`.
    The function is idempotent, so a reader re-checks a logged label with it.
    """
    return _longest_prefix(path, LOGGED_MODULES) or UNKNOWN_MODULE


def import_alternative(path: str) -> str:
    """What to use instead of the module `path`: the entry of its longest known prefix, else the default."""
    prefix = _longest_prefix(path, IMPORT_ALTERNATIVES)
    return IMPORT_ALTERNATIVES[prefix] if prefix is not None else DEFAULT_IMPORT_ALTERNATIVE


def data_import_alternative(path: str) -> str:
    """What a DATA-profile snippet uses instead of the module `path`: the fixed file message, else the data surface."""
    return DATA_IO_MESSAGE if _longest_prefix(path, DATA_IO_MODULES) is not None else DATA_IMPORT_ALTERNATIVE


def validate_data_code(code: str) -> list[Finding]:
    """The DATA profile (module docstring): SECURITY without savefig, the data import surface, `df`, no rows.

    Never raises; the caller strips an `if __name__ == "__main__":` guard first
    (`code/data_code.py`).
    """
    scan, findings = _parse(code, data=True)
    if scan is None:
        return findings
    scan.data(DATA_IMPORTS)
    return scan.result()


def validate_security(code: str, *, library: str) -> list[Finding]:
    """The SECURITY profile: import surface, reflection, I/O, statements, literals, savefig.

    Raises `ValueError` for a library id that is not in the catalogue or has no profile
    yet; never raises for the code itself.
    """
    return _security_findings(code, library, original=False)


def validate_original(code: str, *, library: str) -> list[Finding]:
    """The SECURITY profile on a normalised catalogue original, for its eligibility alone (`readiness.scan`).

    The same rules as `validate_security`, except that an example dataset the original loads
    (scikit-learn's built-in data, or seaborn's `load_dataset`, which downloads) is a
    `BUILTIN_DATASET_RULE` finding, one per line of its import and calls, never a refusal of its
    own (module docstring, "Example datasets"). Never call it on code that may run, and never
    render a file it accepted: what runs is the adapted working form, which `validate_security`
    checks.
    """
    return _security_findings(code, library, original=True)


def _security_findings(code: str, library: str, *, original: bool) -> list[Finding]:
    if library not in SUPPORTED_LIBRARIES:
        raise ValueError(f"unknown library {library!r}")
    library_imports = LIBRARY_IMPORTS.get(library)
    if library_imports is None:
        raise ValueError(f"no validator profile for {library!r} yet; enabled: {', '.join(sorted(LIBRARY_IMPORTS))}")
    scan, findings = _parse(code)
    if scan is None:
        return findings
    rule = save_rule(library)
    figure_findings: list[Finding] = []
    if rule.figure is not None:
        tree, figure_findings = _lift_figure_save(scan, rule.figure)
        if tree is not scan.tree:
            del scan  # its index goes before the second one is built: two of them double the peak memory
            scan = _Scan(tree)
    scan.security(library, COMMON_IMPORTS | SHARED_SCIENCE_IMPORTS | library_imports, rule, original=original)
    scan.findings.extend(figure_findings)
    return scan.result()


FIGURE_SAVE_FORMS: dict[FigureKind, str] = {
    "plotly": 'fig.update_layout(width=..., height=...).write_json(f"plot-{THEME}.json")',
    "bokeh": 'with open(f"plot-{THEME}.json", "w", encoding="utf-8") as figure_file: json.dump(json_item(p), '
    "figure_file)",
}
"""The pinned figure save of each figure library (`code/figure.py`), as the missing-save finding names it."""


def _lift_figure_save(full: "_Scan", kind: FigureKind) -> tuple[ast.Module, list[Finding]]:
    """The scanned tree without plotly's or bokeh's pinned figure save (module docstring, "The figure save"), or the
    tree itself where it has none, and the findings about the save: none found, more than one, a plot that is a module,
    and for bokeh the names its statement reads (`json`, `json_item`, `open`) bound anywhere else.

    The statement is exactly the pinned shape (`figure.match_figure_save`) with one name free, so lifting it hides
    nothing the rules would judge: its `open`, `json.dump` and `write_json` are refused everywhere else in the file.
    bokeh's `import json` is lifted with it only when nothing else reads the name; otherwise the import rule refuses it.
    """
    tree = full.tree
    saves = figure_saves(tree, kind)
    findings: list[Finding] = []
    if not saves:
        findings.append(
            Finding("savefig-target", f"no save of the figure found: end with {FIGURE_SAVE_FORMS[kind]}", None)
        )
        return tree, findings
    for stmt, _ in saves[1:]:
        findings.append(
            Finding("savefig-target", "the figure is saved once, by the last module-level statement", stmt.lineno)
        )
    lifted = {id(stmt) for stmt, _ in saves}
    for stmt, found in saves:
        # A name an import binds is a module or a function, never the plot (`json_item(np)`, `os.write_json(...)`).
        if found.name in full.aliases or found.name in {"os", THEME_NAME}:
            message = f"the figure save takes the plot, never the name '{found.name}'"
            findings.append(Finding("module-value", message[:MAX_MESSAGE_CHARS], stmt.lineno))
    if kind == "bokeh":
        rest = [stmt for stmt in tree.body if id(stmt) not in lifted]
        reads = {
            node.id
            for stmt in rest
            for node in ast.walk(stmt)
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
        }
        if JSON_MODULE not in reads:
            lifted |= {id(stmt) for stmt in tree.body if is_json_import(stmt)}
        for _, found in saves:
            # The save's handle is the open file: no other statement may name it (`figure_file.write(...)`).
            for node in ast.walk(ast.Module(body=rest, type_ignores=[])):
                if isinstance(node, ast.Name) and node.id == found.handle:
                    message = f"'{found.handle}' is the figure save's file, named by that statement alone"
                    findings.append(Finding("savefig-target", message[:MAX_MESSAGE_CHARS], node.lineno))
        for name, allowed in ((JSON_MODULE, is_json_import), (JSON_ITEM, is_json_item_import), ("open", None)):
            for node in full._binding_nodes(name):
                parent = full.parents.get(node)
                if (
                    allowed is not None
                    and isinstance(node, ast.alias)
                    and isinstance(parent, ast.stmt)
                    and allowed(parent)
                ):
                    continue
                message = f"'{name}' is read by the figure save and bound only by its import"
                findings.append(Finding("savefig-target", message, full._line(node)))
    body = [stmt for stmt in tree.body if id(stmt) not in lifted]
    return ast.Module(body=body, type_ignores=tree.type_ignores), findings


def validate_adaptation(code: str, *, original_palette: list[str]) -> list[Finding]:
    """The ADAPTATION profile: one placeholder, no fabricated data, the palette prefix kept."""
    scan, findings = _parse(code)
    if scan is None:
        return findings
    scan.adaptation(original_palette)
    return scan.result()


def _parse(code: str, *, data: bool = False) -> tuple["_Scan | None", list[Finding]]:
    """The code's scan after the checks that run before any rule can: size, encoding, syntax and `_Scan.blocker`.

    The parser accepts a few errors that only a later pass of the compiler reports. Those
    passes never run here (module docstring); `blocker` holds the usual ones.
    """
    if len(code) > MAX_CODE_CHARS:
        return None, [Finding("size", f"code is {len(code):,} characters; the limit is {MAX_CODE_CHARS:,}", None)]
    try:
        code.encode("utf-8")
    except UnicodeEncodeError:
        return None, [Finding("encoding", "code is not valid UTF-8 text", None)]
    try:
        tree = parse_python(code)
    except SyntaxError as exc:
        return None, [Finding("syntax", f"syntax error: {exc.msg}", exc.lineno)]
    scan = _Scan(tree, data=data)
    return (scan, []) if scan.blocker is None else (None, [scan.blocker])


def _is_numeric(node: ast.AST) -> bool:
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        node = node.operand
    return isinstance(node, ast.Constant) and type(node.value) in (int, float, complex)


def _numeric_leaves(node: ast.AST) -> int:
    """Numeric literal leaves of a (nested) list, tuple or set literal."""
    if not isinstance(node, ast.List | ast.Tuple | ast.Set):
        return 0
    return sum(1 if _is_numeric(elt) else _numeric_leaves(elt) for elt in node.elts)


MAX_REPEAT = 10**6
"""The largest repetition the literal counts multiply by; a larger literal count is an absurd table anyway."""


def _repeat_count(node: ast.BinOp) -> tuple[ast.AST, int] | None:
    """`[...] * n` or `n * [...]` with an int literal `n`: the repeated operand and `n`; None for anything else."""
    if not isinstance(node.op, ast.Mult):
        return None
    for operand, other in ((node.left, node.right), (node.right, node.left)):
        if isinstance(other, ast.Constant) and type(other.value) is int and _is_repeatable(operand):
            return operand, max(0, min(other.value, MAX_REPEAT))
    return None


def _is_repeatable(node: ast.AST) -> bool:
    if isinstance(node, ast.List | ast.Tuple):
        return True
    return isinstance(node, ast.BinOp) and _repeat_count(node) is not None


def _is_literal_container(node: ast.AST | None) -> bool:
    """A list, tuple, set or dict literal (not an assignment target), or one repeated by an int literal."""
    if isinstance(node, ast.List | ast.Tuple):
        return isinstance(node.ctx, ast.Load)
    if isinstance(node, ast.Set | ast.Dict):
        return True
    return isinstance(node, ast.BinOp) and _repeat_count(node) is not None


def _counts_child(parent: ast.AST, child: ast.AST) -> bool:
    """Whether a literal container counts `child` among its leaves: a repetition never counts its multiplier."""
    if isinstance(parent, ast.BinOp):
        repeat = _repeat_count(parent)
        return repeat is not None and repeat[0] is child
    return True


def _literal_leaves(node: ast.AST) -> tuple[int, int]:
    """Numeric and text leaves of a literal container, a repetition multiplied; dict keys add numbers, not text."""
    if isinstance(node, ast.BinOp):
        repeat = _repeat_count(node)
        if repeat is None:
            return 0, 0
        numbers, strings = _literal_leaves(repeat[0])
        return numbers * repeat[1], strings * repeat[1]
    if isinstance(node, ast.Dict):
        key_numbers = sum(1 for key in node.keys if key is not None and _is_numeric(key))
        numbers, strings = _sum_leaves(node.values)
        return numbers + key_numbers, strings
    if isinstance(node, ast.List | ast.Tuple | ast.Set):
        return _sum_leaves(node.elts)
    return 0, 0


def _sum_leaves(items: Iterable[ast.AST]) -> tuple[int, int]:
    numbers = strings = 0
    for item in items:
        if _is_numeric(item):
            numbers += 1
        elif isinstance(item, ast.Constant) and isinstance(item.value, str):
            strings += 1
        else:
            inner = _literal_leaves(item)
            numbers += inner[0]
            strings += inner[1]
    return numbers, strings


def _hex(value: str) -> str:
    return value.strip().upper()


def _is_none(node: ast.expr) -> bool:
    return isinstance(node, ast.Constant) and node.value is None


def _is_text(node: ast.expr) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def _is_text_value(node: ast.expr) -> bool:
    """A string: a literal, an f-string, a concatenation or `%` formatting with one, or a conditional of strings."""
    if isinstance(node, ast.JoinedStr) or _is_text(node):
        return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add | ast.Mod):
        return _is_text_value(node.left) or _is_text_value(node.right)
    if isinstance(node, ast.IfExp):
        return _is_text_value(node.body) or _is_text_value(node.orelse)
    return False


def _template_problem(text: str) -> str | None:
    """Why a bokeh string is no hover template the profile allows, or None (module docstring, "bokeh"): no `{safe}`,
    and markup only as `BOKEH_TEMPLATE_TAGS` with quoted `style` or `class` attributes that load nothing. Text between
    the tags, entities and `@field` placeholders included, is free: BokehJS escapes every value it inserts."""
    if _BOKEH_SAFE.search(text):
        return "the {safe} format inserts a value as HTML; leave it out and BokehJS escapes the value"
    for opening in _MARKUP_OPEN.finditer(text):
        tag = _TEMPLATE_TAG.match(text, opening.start())
        if tag is None or tag.group(2).lower() not in BOKEH_TEMPLATE_TAGS:
            return "markup in a string may only be a hover template of text tags (div, span, b, br, table ...)"
        for attribute in _TEMPLATE_ATTRIBUTE.finditer(tag.group(3)):
            value = attribute.group(2) if attribute.group(2) is not None else attribute.group(3)
            if attribute.group(1).lower() not in BOKEH_TEMPLATE_ATTRIBUTES:
                return "a hover template's tags take only quoted style and class attributes"
            if _UNSAFE_TEMPLATE_VALUE.search(value):
                return "a hover template's style or class may not hold a URL, an entity, an escape or a @/$ field"
    return None


def _url_path(key: ast.expr | None) -> list[str]:
    """A string dict key as plotly's update path, indexes dropped: `"images[0].source"` is `["images", "source"]`."""
    if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
        return []
    return [part for part in _PATH_INDEX.sub("", key.value).split(".") if part]


def _names_images(node: ast.expr) -> bool:
    """`node`, a store's receiver, passes through an attribute named `images` (`fig.layout.images[0]`)."""
    while isinstance(node, ast.Attribute | ast.Subscript):
        if isinstance(node, ast.Attribute) and node.attr == "images":
            return True
        node = node.value
    return False


def _is_numeric_spec(spec: ast.expr | None) -> bool:
    """An f-string format spec of literal text that prints a number only (`_NUMERIC_SPEC`)."""
    if not isinstance(spec, ast.JoinedStr) or len(spec.values) != 1:
        return False
    part = spec.values[0]
    return (
        isinstance(part, ast.Constant)
        and isinstance(part.value, str)
        and _NUMERIC_SPEC.fullmatch(part.value) is not None
    )


def _is_inline_css(node: ast.expr) -> bool:
    """A pygal `css` entry that pygal inlines as CSS text: a string or an f-string whose literal start is `inline:`."""
    head = node.values[0] if isinstance(node, ast.JoinedStr) and node.values else node
    return isinstance(head, ast.Constant) and isinstance(head.value, str) and head.value.startswith(_INLINE_CSS)


def _text(node: ast.Constant) -> str | None:
    """The textual content of a string or bytes literal, or None for other constants."""
    if isinstance(node.value, str):
        return node.value
    if isinstance(node.value, bytes):
        return node.value.decode("latin-1")
    return None


def _snippet(node: ast.AST) -> str:
    """The dotted name a message shows, built without recursion and without echoing literals.

    `np.random.normal` stays as written; any other receiver (a call, a subscript, a literal)
    becomes `(...)`, so `df["secret"].read_count` reads `(...).read_count`. A long chain
    keeps its tail, which is where the offending attribute sits.
    """
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    parts.append(node.id if isinstance(node, ast.Name) else "(...)")
    text = ".".join(reversed(parts))
    if len(text) > MAX_SNIPPET_CHARS:
        text = "..." + text[-(MAX_SNIPPET_CHARS - 3) :]
    return text


def _io_hint(name: str) -> str:
    """For a reader or loader (`read_*`, `load*`, `fetch_*`): where the data comes from instead."""
    return f" → {_DATA_FROM_DF}" if _BANNED_IO_PATTERN.match(name) else ""


def _is_unsafe_helper(name: str) -> bool:
    return name in UNSAFE_HELPERS or _UNSAFE_HELPER_PATTERN.match(name) is not None


RC_KEY_MESSAGE = "this setting starts a program or loads a module (LaTeX, ffmpeg, a backend or a tool path)"


def _is_unsafe_setting(text: str, *, setting: bool = False) -> bool:
    """A string literal that names a setting `_UNSAFE_RC_KEY` matches, or the `ismath="TeX"` value.

    Anywhere in the code only a dotted key counts (`"text.usetex"`, `"plotting.backend"`), so a
    word such as "backend" in a list of labels passes; where the string is a settings key
    (`setting`: an `rcParams` subscript, a key of a settings dict, a `**{...}` keyword) a bare
    `"backend"` or `"usetex"` counts too.
    """
    if text in UNSAFE_TEXT_VALUES:
        return True
    if _RC_KEY_SHAPE.match(text) is None or ("." not in text and not setting):
        return False
    return _UNSAFE_RC_KEY.search(text) is not None


_STYLE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
"""A matplotlib style name (`ggplot`, `seaborn-v0_8-whitegrid`): no dot and no separator, so not a file path, which
`style.context` would read as a style sheet of settings the key rules never see (#12177 review)."""


def _is_literal_settings(node: ast.AST | None, *, style_names: bool = False) -> bool:
    """A settings argument whose keys can be checked: `None`, a dict literal whose every key is a string literal (no
    `**` unpacking) and, with `style_names` (`style.context`), a string literal that is a style name, never a path."""
    if node is None or (isinstance(node, ast.Constant) and node.value is None):
        return True
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return style_names and _STYLE_NAME.match(node.value) is not None
    return isinstance(node, ast.Dict) and all(
        isinstance(key, ast.Constant) and isinstance(key.value, str) for key in node.keys
    )


def _module_allowed(path: str, allowed: Container[str]) -> bool:
    """`path` is an entry of `allowed` or inside one (`numpy.random` under `numpy`): one membership test per dotted
    prefix of `path`, not one comparison per entry, since the walk asks it about every name of every file."""
    end = path.find(".")
    while end != -1:
        if path[:end] in allowed:
            return True
        end = path.find(".", end + 1)
    return path in allowed


def _is_placeholder(node: ast.AST | None) -> bool:
    return (
        isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "df"
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "load_user_data"
        and not node.value.args
        and not node.value.keywords
    )


def _is_theme_target(node: ast.AST) -> bool:
    """Exactly `f"plot-{THEME}.png"`: three parts, the middle a bare `THEME` with no spec."""
    if not isinstance(node, ast.JoinedStr) or len(node.values) != 3:
        return False
    head, middle, tail = node.values
    return (
        isinstance(head, ast.Constant)
        and head.value == "plot-"
        and isinstance(middle, ast.FormattedValue)
        and isinstance(middle.value, ast.Name)
        and middle.value.id == "THEME"
        and middle.conversion == -1
        and middle.format_spec is None
        and isinstance(tail, ast.Constant)
        and tail.value == ".png"
    )


def _literal_head(node: ast.AST) -> str:
    """The literal text a string built at run time starts with: an f-string's text before its first placeholder, and
    the left string of a `+` (`"xaxis" + str(n)`); empty when it starts with anything else."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        head = ""
        for part in node.values:
            if not (isinstance(part, ast.Constant) and isinstance(part.value, str)):
                break
            head += part.value
        return head
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _literal_head(node.left)
    return ""


def _single_name_target(node: ast.AST) -> ast.Name | None:
    """The `name` of a plain `name = ...` or `name: T = ...` statement, else None."""
    if isinstance(node, ast.Assign):
        targets: list[ast.expr] = node.targets
    elif isinstance(node, ast.AnnAssign):
        targets = [node.target]
    else:
        return None
    if len(targets) == 1 and isinstance(targets[0], ast.Name):
        return targets[0]
    return None


def _assigned_names(statement: ast.Assign | ast.AnnAssign) -> list[tuple[ast.Name, ast.expr]]:
    """The names a plain assignment binds, each with its own value: `a = x`, or `a, b = x, y`, where the position alone
    says which value a name gets."""
    target = _single_name_target(statement)
    if target is not None:
        return [(target, statement.value)] if statement.value is not None else []
    if not isinstance(statement, ast.Assign) or len(statement.targets) != 1:
        return []
    names, values = statement.targets[0], statement.value
    if not isinstance(names, ast.Tuple | ast.List) or not isinstance(values, ast.Tuple):
        return []
    if len(names.elts) != len(values.elts) or any(isinstance(x, ast.Starred) for x in (*names.elts, *values.elts)):
        return []
    return [(name, value) for name, value in zip(names.elts, values.elts, strict=True) if isinstance(name, ast.Name)]


def _branches(node: ast.expr | None) -> list[ast.expr]:
    """What a value may be: each branch of a conditional (`a if day else b`), or the value itself."""
    found: list[ast.expr] = []
    pending = [node]
    while pending:
        item = pending.pop()
        if isinstance(item, ast.IfExp):
            pending += [item.orelse, item.body]
        elif item is not None:
            found.append(item)
    return found


def _is_plain_call(node: ast.AST | None, func: ast.AST | None) -> bool:
    """Whether `node` calls `func` with exactly one positional argument and nothing else."""
    return (
        isinstance(node, ast.Call)
        and node.func is func
        and len(node.args) == 1
        and not isinstance(node.args[0], ast.Starred)
        and not node.keywords
    )


def _may_change(value: ast.expr) -> bool:
    """Whether a constant is or holds a list, a dict or a set, which other code could change before a call takes its
    functions from it. What a lambda builds, it builds anew at each call."""
    nodes: list[ast.AST] = [value]
    while nodes:
        node = nodes.pop()
        if isinstance(node, _CONTAINER_NODES):
            return True
        if not isinstance(node, ast.Lambda):
            nodes.extend(ast.iter_child_nodes(node))
    return False


def _unpacked_aggregations(value: ast.expr) -> list[ast.expr]:
    """The aggregations `agg(**value)` names: those of a dict literal or a dict comprehension written in the call. Any
    other value is returned itself, so the caller refuses it."""
    if isinstance(value, ast.DictComp):
        return [value.value]
    if isinstance(value, ast.Dict) and None not in value.keys:
        return value.values
    return [value]


def _formula_terms(text: str) -> list[str]:
    """What plotnine may evaluate of a facet formula: the whole text, its sides (`"pane ~ ."`) and their terms, which it
    splits at `" + "` or, without spaces, at `"+"`. It splits the text and not the code, so a term may start or end
    inside a string of the whole."""
    terms = [text]
    for side in text.split("~"):
        terms.extend([side, *side.split(" + "), *side.split("+")])
    return list(dict.fromkeys(term.strip() for term in terms))


def _is_axis(node: ast.expr) -> bool:
    """An axis of a table by its name (`df.apply(f, "columns")`)."""
    return isinstance(node, ast.Constant) and node.value in ("index", "rows", "columns")


def _is_module_function(path: str | None) -> bool:
    """Whether an import path names a member of `FUNCTION_MODULES` that holds no strings."""
    return (path or "").rpartition(".")[0] in FUNCTION_MODULES and path not in FUNCTION_MODULE_CONTAINERS


class _Scan:
    """One parsed module, indexed by node type, with parent links and import aliases."""

    def __init__(self, tree: ast.Module, *, data: bool = False) -> None:
        self.tree = tree
        self.data_profile = data
        """The DATA profile: its own messages (no `load_user_data()`), no `os` exception, no private attribute."""
        self.by_type: defaultdict[type[ast.AST], list[ast.AST]] = defaultdict(list)
        self.parents: dict[ast.AST, ast.AST] = {}
        # `ast.walk`'s breadth-first order, with each node's children listed once for the walk and the parents alike.
        # The fields are read here because `ast.iter_child_nodes`, two nested generators, adds 6% to the whole check.
        nodes: list[ast.AST] = [tree]
        for node in nodes:  # which grows while it is read
            self.by_type[type(node)].append(node)
            for field in node._fields:
                value = getattr(node, field, None)
                for child in value if isinstance(value, list) else (value,):
                    if isinstance(child, ast.AST):
                        self.parents[child] = node
                        nodes.append(child)
        self.levels = 1
        """How deep the tree is nested. In that order no node lies deeper than the last."""
        node = nodes[-1]
        while node in self.parents:
            node = self.parents[node]
            self.levels += 1
        self.stored_attributes = {
            attribute.attr for attribute in self.of(ast.Attribute) if not isinstance(attribute.ctx, ast.Load)
        }
        """The attribute names the file writes or deletes, on any object."""
        self.in_expression = False
        """Whether this is the scan of an expression string, whose names plotnine looks up in the plot's namespace and
        among its columns (`_check_expression`)."""
        self.column_functions: frozenset[str] = frozenset()
        """In such a scan, the `COLUMN_FUNCTIONS` the plot binds no function of its own to."""
        self.spelled_names: set[str] = set()
        """The names of `SPELLED_CALLS` the file binds to the call itself (`_check_spelled_calls`)."""
        self.layer_names: set[str] = set()
        """The names of `_LAYER_CALL` the file binds to plotnine's layer itself (`_check_layer_names`)."""
        self.judged: set[ast.expr] = set()
        """The function arguments and method names `_check_function_argument` has read."""
        self.judged_constants: set[tuple[str, bool]] = set()
        """The names whose constant `_check_dispatch_names` has read, without and with titles."""
        # These walks follow a name to its value and the names in that value on. Each keeps what it found, so that
        # neither the depth of the constants nor the number of calls that share one multiplies the work.
        self.function_names: dict[tuple[str, int], list[ast.expr] | None] = {}
        self.literal_options: dict[tuple[str, int], bool] = {}
        self.pygal_options: dict[str, bool] = {}
        self.tooltip_texts: dict[tuple[str, int], list[str] | None] = {}
        self.tooltip_problems: dict[str, str | None] = {}
        self.read_expressions: set[tuple[ast.Constant, str]] = set()
        self.dict_parts: dict[str, tuple[list[ast.expr], list[ast.expr]]] = {}
        self.kept_values: dict[tuple[str, Callable[[ast.Name], bool]], ast.expr | None] = {}
        self.module_values: dict[tuple[str, Callable[[ast.Name], bool] | None], ast.expr | None] = {}
        self.findings: list[Finding] = []
        self.os_names: set[str] = set()
        self.library = ""
        """The profile's library id; empty in the DATA profile."""
        self.url_exempt: set[ast.AST] = set()
        """String literals the URL rule lets pass: pygal's own stylesheets in a `css=` list (`_check_pygal_config`)."""
        self.read_templates: set[ast.AST] = set()
        """bokeh tooltip strings `_check_bokeh_tooltips` read, which the markup rule leaves to that finding."""
        self.allowed_imports: frozenset[str] = frozenset()
        self.library_bans: frozenset[str] = frozenset()
        """`LIBRARY_BANS` of the profile's library: banned as attributes and `from` imports in this scan."""
        self.library_imports: frozenset[str] = frozenset()
        """`LIBRARY_IMPORTS` of the profile's library: the modules whose save calls the save rule accepts."""
        self.import_bindings: dict[str, bool] = {}
        """Name bound by an import the rules permitted (`import scipy.stats` binds `scipy`) → True."""
        self.builtin_datasets: dict[ast.AST, str] = {}
        """The nodes of an example dataset the original loads, each with its dataset path (`_builtin_datasets`); empty
        unless `security` runs for `validate_original`."""
        self.aliases: dict[str, str] = {}
        self.import_paths: defaultdict[str, set[str]] = defaultdict(set)
        """Name → every path an import binds it to; `aliases` keeps the last binding alone."""
        self.blocker = self._nesting_finding() or self._path_finding() or self._syntax_finding()
        """What refuses the code before a rule reads it (`_parse`)."""
        if self.blocker is None:
            self._collect_aliases()

    # -- before the rules ----------------------------------------------------------------

    def _nesting_finding(self) -> Finding | None:
        if self.levels <= MAX_NESTING:
            return None
        return Finding("syntax", f"cannot parse: the code is nested more than {MAX_NESTING} levels deep", None)

    def _path_finding(self) -> Finding | None:
        """An import whose path is too long for the rules, which look up every prefix of it."""
        imports = [(alias.name, statement.lineno) for statement in self.of(ast.Import) for alias in statement.names]
        imports += [(statement.module or "", statement.lineno) for statement in self.of(ast.ImportFrom)]
        for path, line in imports:
            if len(path) > MAX_PATH_CHARS:
                message = f"an import path has more than {MAX_PATH_CHARS} characters"
                return Finding("banned-import", message, line, module_label(path[:MAX_PATH_CHARS]))
        return None

    def _syntax_finding(self) -> Finding | None:
        """The first of the syntax errors the parser accepts and a model plausibly writes, in Python's words."""
        errors = [
            (statement.lineno, "'return' outside function")
            for statement in self.of(ast.Return)
            if not self._is_inside_function(statement)
        ]
        jumps: list[tuple[ast.stmt, str]] = [
            *((statement, "'break' outside loop") for statement in self.of(ast.Break)),
            *((statement, "'continue' not properly in loop") for statement in self.of(ast.Continue)),
        ]
        errors += [(statement.lineno, message) for statement, message in jumps if not self._is_inside_loop(statement)]
        for node in (*self.of(ast.Call), *self.of(ast.arguments)):
            seen: set[str] = set()
            for part in ast.iter_child_nodes(node):
                if not isinstance(part, ast.keyword | ast.arg) or part.arg is None:  # `**options` has no name
                    continue
                if part.arg not in seen:
                    seen.add(part.arg)
                elif isinstance(part, ast.keyword):
                    errors.append((part.lineno, f"keyword argument repeated: {part.arg}"))
                else:
                    errors.append((part.lineno, f"duplicate argument '{part.arg}' in function definition"))
        if not errors:
            return None
        line, message = min(errors)
        return Finding("syntax", f"syntax error: {message}"[:MAX_MESSAGE_CHARS], line)

    def _is_inside_function(self, statement: ast.stmt) -> bool:
        node = self.parents.get(statement)
        while node is not None and not isinstance(node, _SCOPES):
            node = self.parents.get(node)
        return isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)

    def _is_inside_loop(self, statement: ast.stmt) -> bool:
        """Whether `statement` stands in the body of a loop of its own function or class; a loop's `else` is outside."""
        child: ast.AST = statement
        node = self.parents.get(statement)
        while node is not None and not isinstance(node, _SCOPES):
            if isinstance(node, ast.For | ast.AsyncFor | ast.While) and child not in self.loop_else_statements:
                return True
            child, node = node, self.parents.get(node)
        return False

    @cached_property
    def loop_else_statements(self) -> set[ast.AST]:
        loops: list[ast.For | ast.AsyncFor | ast.While] = [
            *self.of(ast.For),
            *self.of(ast.AsyncFor),
            *self.of(ast.While),
        ]
        return {statement for loop in loops for statement in loop.orelse}

    # -- shared --------------------------------------------------------------------------

    def add(self, rule: str, message: str, node: ast.AST | None, *, module: str | None = None) -> None:
        if node is not None and rule in _BUILTIN_DATASET_RULES and node in self.builtin_datasets:
            return  # the original's example dataset: `security` reports each of its nodes as `BUILTIN_DATASET_RULE`
        label = module_label(module) if module is not None else None
        self.findings.append(Finding(rule, message[:MAX_MESSAGE_CHARS], self._line(node), label))

    def ban_import(self, path: str, reason: str, node: ast.AST) -> None:
        """A `banned-import` finding whose message names the module and what to use instead."""
        alternative = data_import_alternative(path) if self.data_profile else import_alternative(path)
        self.add("banned-import", f"import of '{path}' {reason} → {alternative}", node, module=path)

    def io_hint(self, name: str) -> str:
        """Where the data comes from instead: for a reader or loader (`read_*`, `load*`, `fetch_*`) in a plot, for any
        file or network name in a data snippet."""
        if self.data_profile:
            return f" → {DATA_IO_MESSAGE}" if name in BANNED_IO or _BANNED_IO_PATTERN.match(name) else ""
        return _io_hint(name)

    def result(self) -> list[Finding]:
        unique = dict.fromkeys(self.findings)
        return sorted(unique, key=lambda f: (f.line is None, f.line or 0, f.rule, f.message))

    def of(self, node_type: type[_Node]) -> list[_Node]:
        """The nodes of exactly `node_type`, in walk order: `by_type` is keyed by each node's own type, so its list
        needs no filter, only a copy a caller may change."""
        return cast("list[_Node]", list(self.by_type[node_type]))

    def _line(self, node: ast.AST | None) -> int | None:
        while node is not None:
            line = getattr(node, "lineno", None)
            if isinstance(line, int):
                return line
            node = self.parents.get(node)
        return None

    def _collect_aliases(self) -> None:
        """Name bound by an import (or a one-level module assignment) → dotted module path."""
        for import_node in self.of(ast.Import):
            for alias in import_node.names:
                root = alias.name.split(".")[0]
                self.import_paths[alias.asname or root].add(alias.name if alias.asname else root)
                self.aliases[alias.asname or root] = alias.name if alias.asname else root
        for from_node in self.of(ast.ImportFrom):
            if from_node.level or not from_node.module:
                continue
            for alias in from_node.names:
                if alias.name != "*":
                    origin = f"{from_node.module}.{alias.name}"
                    self.import_paths[alias.asname or alias.name].add(origin)
                    self.aliases[alias.asname or alias.name] = origin
        assignments: list[ast.Assign | ast.AnnAssign] = [*self.of(ast.Assign), *self.of(ast.AnnAssign)]
        for assign in sorted(assignments, key=lambda n: n.lineno):
            target = _single_name_target(assign)
            path = self.resolve(assign.value) if target is not None and assign.value is not None else None
            if target is None or path is None:
                continue
            if len(path) > MAX_PATH_CHARS:  # `a = a.b`, line after line, makes a path as long as the file
                message = f"a name stands for a module path of more than {MAX_PATH_CHARS} characters"
                self.blocker = Finding("banned-attribute", message, assign.lineno)
                return
            self.aliases[target.id] = path

    def resolve(self, node: ast.AST) -> str | None:
        """`np.random.normal` → `numpy.random.normal`; None when the root is not a module."""
        parts: list[str] = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if not isinstance(node, ast.Name):
            return None
        root = self.aliases.get(node.id)
        if root is None:
            return None
        return ".".join([root, *reversed(parts)])

    def _is_module_escape(self, attribute: ast.Attribute) -> bool:
        """Whether an attribute path names an entry of `MODULE_ESCAPES`, through the last binding of its root or through
        any import of it: a second binding of the name (`sm = np.pi` in a branch) hides none."""
        path = self.resolve(attribute) if attribute.attr in _ESCAPE_NAMES else None
        if path is None:
            return False
        root: ast.expr = attribute
        while isinstance(root, ast.Attribute):
            root = root.value
        name = cast(ast.Name, root).id
        members = path.removeprefix(self.aliases[name])
        origins = {self.aliases[name], *self.import_paths.get(name, ())}
        return any(origin + members in MODULE_ESCAPES for origin in origins)

    def _is_call_receiver(self, node: ast.AST, methods: frozenset[str]) -> bool:
        """`node` is the value of an attribute in `methods` that is itself called."""
        attribute = self.parents.get(node)
        if not isinstance(attribute, ast.Attribute) or attribute.value is not node or attribute.attr not in methods:
            return False
        call = self.parents.get(attribute)
        return isinstance(call, ast.Call) and call.func is attribute

    # -- SECURITY ------------------------------------------------------------------------

    def security(
        self, library: str, allowed_imports: frozenset[str], rule: SaveRule, *, original: bool = False
    ) -> None:
        """Every SECURITY rule; for `validate_original` (`original`) with the example datasets as their own rule."""
        self.library = library
        self.library_bans = LIBRARY_BANS.get(library, frozenset())
        self.library_imports = LIBRARY_IMPORTS.get(library, frozenset())
        if original:
            self.builtin_datasets = self._builtin_datasets(allowed_imports)
        self._check_imports(library, allowed_imports, rule)
        self._check_os_use()
        self._check_module_values()
        self._check_names()
        self._check_attributes()
        self._check_attribute_surface()
        self._check_calls()
        self._check_keywords()
        self._check_settings()
        self._check_buffer_writers()
        self._check_statements()
        if library == "pygal":
            self._check_pygal_config()  # before the strings: it marks pygal's own stylesheets for the URL rule
            self._check_pygal_methods()
            self._check_pygal_marks()
        if library == "letsplot":
            self._check_letsplot_object()
        if library == "bokeh":
            self._check_bokeh_tooltips()
            self._check_bokeh_markup()
            self._check_bokeh_unpacking()
        if library in URL_CONTEXTS:
            self._check_url_contexts()
        if library == "plotly":
            self._check_plotly_links()
        self._check_strings()
        self._check_save(rule)
        self._check_save_names()
        self._check_theme_bindings()
        if library in EXPRESSION_LIBRARIES:
            self._check_layer_names()
            self._check_mapping_places()
            self._check_layer_groups()
            self._check_params_reads()
            self._check_expression_strings()
        for node, path in self.builtin_datasets.items():
            kind = "downloads its example data" if path == SEABORN_LOADER else "loads scikit-learn's built-in data"
            message = f"'{path}' {kind}: the original never runs, the adapted code takes its data from {PLACEHOLDER}"
            self.findings.append(Finding(BUILTIN_DATASET_RULE, message, self._line(node)))

    def _builtin_datasets(self, allowed: frozenset[str]) -> dict[ast.AST, str]:
        """The nodes of the example datasets the original loads, each with its dataset path (module docstring,
        "Example datasets"): the eligibility scan's one exemption, and the lines of its hint.

        Only these shapes, all of them in the catalogue: a module-level `from sklearn.datasets import NAME` with NAME
        in `SKLEARN_BUILTIN_DATASETS` and no `as`, that import being the name's only binding and every use of the name
        the callee of a call (the alias and the callees); `X.load_dataset` as the callee of a call, `X` bound only by
        a module-level `import seaborn [as X]` (the attribute); and, where the profile does not admit seaborn, that
        import when every use of `X` is such a callee (the alias). Anything else is no example dataset here: `f =
        load_iris`, an aliased or a nested import, `from sklearn import datasets`, a second binding of the name.
        """
        marked: dict[ast.AST, str] = {}
        top_level = [statement for statement in self.tree.body if isinstance(statement, ast.Import | ast.ImportFrom)]
        for statement in top_level:
            if not isinstance(statement, ast.ImportFrom) or statement.level or statement.module != SKLEARN_DATASETS:
                continue
            for alias in statement.names:
                if alias.asname is not None or alias.name not in SKLEARN_BUILTIN_DATASETS:
                    continue
                if self._binding_nodes(alias.name) != [alias]:
                    continue
                uses = [name for name in self.of(ast.Name) if name.id == alias.name]
                if all(self._is_callee(name) for name in uses):
                    marked.update(dict.fromkeys([alias, *uses], f"{SKLEARN_DATASETS}.{alias.name}"))
        seaborn_admitted = _module_allowed(SEABORN, allowed) and not _module_allowed(SEABORN, DENIED_IMPORTS)
        for statement in top_level:
            if not isinstance(statement, ast.Import):
                continue
            for alias in statement.names:
                bound = alias.asname or alias.name
                if alias.name != SEABORN or self._binding_nodes(bound) != [alias]:
                    continue
                uses = [name for name in self.of(ast.Name) if name.id == bound]
                loaders = [name for name in uses if self._is_call_receiver(name, _SEABORN_LOADER_NAMES)]
                marked.update(dict.fromkeys((self.parents[name] for name in loaders), SEABORN_LOADER))
                if not seaborn_admitted and uses and len(loaders) == len(uses):
                    marked[alias] = SEABORN_LOADER
        return marked

    def _is_callee(self, node: ast.expr) -> bool:
        """`node` is the function a call calls (`load_iris` in `load_iris()`)."""
        call = self.parents.get(node)
        return isinstance(call, ast.Call) and call.func is node

    # -- DATA ----------------------------------------------------------------------------

    def data(self, allowed_imports: frozenset[str]) -> None:
        """Every SECURITY check but the save target, then `df` at the top and no rows written out (module docstring).

        A data snippet saves nothing: every save name and `.open` is a `banned-call` (`_check_save` without a rule).
        """
        self._check_imports("data", allowed_imports)
        self._check_module_values()
        self._check_names()
        self._check_attributes()
        self._check_attribute_surface()
        self._check_calls()
        self._check_keywords()
        self._check_settings()
        self._check_buffer_writers()
        self._check_statements()
        self._check_save(None)
        self._check_save_names()
        self._check_strings()
        self._check_data_frame()
        self._check_data_literals()

    def _check_data_frame(self) -> None:
        """A module-level `df = ...` (or `df: T = ...`): the table the harness takes from the run's globals."""
        for statement in self.tree.body:
            target = _single_name_target(statement)
            if target is not None and target.id == "df":
                return
            if isinstance(statement, ast.Assign) and any(
                isinstance(element, ast.Name) and element.id == "df"
                for target_node in statement.targets
                if isinstance(target_node, ast.Tuple | ast.List)
                for element in target_node.elts
            ):
                return
        self.add("data-frame", "assign the table to df at the top level, such as df = pd.DataFrame({...})", None)

    def _check_data_literals(self) -> None:
        """No rows written out: numbers and strings in literal containers, a repetition counted as its copies.

        A container is a list, tuple, set or dict literal, or one repeated by an int
        literal (`[1, 2, 3] * 10` holds 30 numbers, `10 * ["a"]` 10 strings), counted at
        the outermost one. Strings count as list, tuple and set elements and dict values,
        never as dict keys (column names). Numbers outside any container count toward the
        file's total too.
        """
        source = "values written out belong in the data panel as a table"
        total_numbers = total_strings = 0
        for node in ast.walk(self.tree):
            if not _is_literal_container(node) or _is_literal_container(self.parents.get(node)):
                continue
            numbers, strings = _literal_leaves(node)
            total_numbers += numbers
            total_strings += strings
            if numbers > MAX_LITERAL_NUMBERS:
                message = f"literal with {numbers} numeric values; the limit is {MAX_LITERAL_NUMBERS}, {source}"
                self.add("literal-data", message, node)
            if strings > MAX_LITERAL_NUMBERS:
                message = f"literal with {strings} text values; the limit is {MAX_LITERAL_NUMBERS}, {source}"
                self.add("literal-data", message, node)
        total_numbers += sum(
            1 for constant in self.of(ast.Constant) if _is_numeric(constant) and not self._inside_literal(constant)
        )
        if total_numbers > MAX_DATA_LITERAL_NUMBERS:
            message = f"{total_numbers} numeric literals; the limit is {MAX_DATA_LITERAL_NUMBERS}: code computes the data, {source}"
            self.add("literal-data", message, None)
        if total_strings > MAX_DATA_LITERAL_NUMBERS:
            message = f"{total_strings} text values in literals; the limit is {MAX_DATA_LITERAL_NUMBERS}, {source}"
            self.add("literal-data", message, None)

    def _inside_literal(self, node: ast.AST) -> bool:
        """Whether `node` sits inside a literal container (`_is_literal_container`), which counts it already."""
        child, parent = node, self.parents.get(node)
        while parent is not None:
            if _is_literal_container(parent) and _counts_child(parent, child):
                return True
            child, parent = parent, self.parents.get(parent)
        return False

    def _check_imports(self, library: str, allowed: frozenset[str], rule: SaveRule | None = None) -> None:
        def denied(path: str) -> bool:
            return _module_allowed(path, DENIED_IMPORTS)

        def permitted(path: str) -> bool:
            return _module_allowed(path, allowed) and not denied(path)

        self.allowed_imports = allowed
        where = "in data code" if self.data_profile else f"with {library}"
        for import_node in self.of(ast.Import):
            for alias in import_node.names:
                bound = alias.asname or alias.name.split(".")[0]
                if alias.name == "os" and not self.data_profile:
                    self.os_names.add(alias.asname or "os")
                elif not permitted(alias.name):
                    self.ban_import(alias.name, f"is not allowed {where}", alias)
                else:
                    self.import_bindings[bound] = not self._check_module_path(alias.name, alias)
        for from_node in self.of(ast.ImportFrom):
            if from_node.level or not from_node.module:
                self.add("relative-import", "relative imports are not allowed", from_node)
                continue
            module_banned = self._check_module_path(from_node.module, from_node)
            for alias in from_node.names:
                if alias.name == "*":
                    self.add("star-import", f"star import from '{from_node.module}' is not allowed", alias)
                    continue
                path = f"{from_node.module}.{alias.name}"
                if not module_banned and (denied(path) or not (permitted(from_node.module) or permitted(path))):
                    self.ban_import(path, f"is not allowed {where}", alias)
                elif not module_banned:
                    self.import_bindings[alias.asname or alias.name] = True
                self._check_function_name(alias.name, alias, rule, from_node.module)
                if path in MODULE_ESCAPES:
                    self.add("banned-attribute", f"'{path}' is not allowed", alias)

    def _check_module_path(self, path: str, node: ast.AST) -> bool:
        """An import path whose component is a banned name (`pandas.io`, `numpy.lib.format`), or
        below its root an escape name or a private module (`scipy.fft._backend`).

        The alias would hide the component from the attribute check: `common.get_handle`
        after `import pandas.io.common as common` spells no `.io`, and `backend.set_backend`
        after `import scipy.fft._backend as backend` no `._backend`. The root itself is
        left to the allowlist, which keeps its message.
        """
        if _module_allowed(path, DENIED_IMPORTS):
            return False  # the allowlist reports a denied path with its own message (`sklearn.datasets`)
        escape = next((name for name in MODULE_ESCAPES if _module_allowed(path, [name])), None)
        if escape is not None:
            self.ban_import(path, f"reaches the banned name '{escape}'", node)
            return True
        for position, part in enumerate(path.split(".")):
            if part in BANNED_ATTRIBUTES or part in BANNED_IO or _BANNED_IO_PATTERN.match(part):
                self.ban_import(path, f"reaches the banned name '{part}'", node)
                return True
            # `import statsmodels.api.datasets as d` would spell no banned name afterwards (review of 2026-10-25).
            if position and (part in _ANY_RECEIVER_ESCAPES or _is_unsafe_helper(part)):
                self.ban_import(path, f"reaches the banned name '{part}'", node)
                return True
            if position and part.startswith("_"):
                self.ban_import(path, f"reaches the private module '{part}'", node)
                return True
            if position and self.library == "pygal" and part in self.library_bans:
                self.ban_import(path, f"reaches the banned name '{part}'", node)
                return True
        inside = _module_allowed(path, {"plotnine"}) and path.count(".") > 1
        if inside and self.library in EXPRESSION_LIBRARIES and not _module_allowed(path, {"plotnine.themes"}):
            # The modules inside its packages also hold the functions that evaluate what a layer was given. Those of
            # the themes do not, and `margin` has no other home.
            self.add("banned-import", f"import of '{path}' → import the name from plotnine itself", node, module=path)
            return True
        return False

    def _check_function_name(self, name: str, node: ast.AST, rule: SaveRule | None, module: str = "") -> None:
        """A name reached by a `from` import: the attribute, escape and I/O sets apply, and no private name.

        A save name is refused here unless the library's rule lists it and `module` is the plotting library's own
        (`from plotnine import ggsave`, 16 catalogue files); `from numpy import save` is refused in every profile,
        because its call would reach the save rule under the library's name.
        """
        foreign_save = name in SAVE_NAMES and (
            rule is None or name not in rule.names or not _module_allowed(module, self.library_imports)
        )
        if (
            name in BANNED_ATTRIBUTES
            or name in _ANY_RECEIVER_ESCAPES
            or name in self.library_bans
            or _is_unsafe_helper(name)
        ):
            self.add("banned-attribute", f"'{name}' is not allowed{_BAN_HINTS.get(name, '')}", node)
        elif name in BANNED_IO or foreign_save or _BANNED_IO_PATTERN.match(name):
            self.add("banned-call", f"'{name}' is not allowed{self.io_hint(name)}", node)
        elif name.startswith("_") and not _DUNDER_NAME.match(name):
            self.add("banned-attribute", f"the private name '{name}' is not allowed", node)

    def _check_os_use(self) -> None:
        for name in self.of(ast.Name):
            if name.id in self.os_names and not self._is_theme_lookup(name):
                self.add("os-use", f"'{name.id}' may only be used as {name.id}.getenv('{THEME_VARIABLE}', ...)", name)
        # A store of the name is a `Name` above; `def os(): ...` under `@functools.wraps(g, assigned=("getenv",))` or
        # `from textwrap import dedent as os` would hand the theme block another object's `getenv`.
        for variable in sorted(self.os_names):
            for node in self._binding_nodes(variable):
                if not isinstance(node, ast.Name) and not self._is_os_import(node):
                    self.add("os-use", f"'{variable}' may only be bound by import os", node)

    def _is_os_import(self, node: ast.AST) -> bool:
        """`node` is the alias of an `import os [as X]`."""
        return isinstance(node, ast.alias) and node.name == "os" and isinstance(self.parents.get(node), ast.Import)

    def _check_module_values(self) -> None:
        """A name bound by `import X [as Y]` only as the receiver of an attribute (module docstring).

        `os` has its own, stricter rule (`os-use`).
        """
        modules = {
            alias.asname or alias.name.split(".")[0]
            for import_node in self.of(ast.Import)
            for alias in import_node.names
            if alias.name != "os"
        }
        for name in self.of(ast.Name):
            if name.id not in modules or not isinstance(name.ctx, ast.Load):
                continue
            parent = self.parents.get(name)
            if not (isinstance(parent, ast.Attribute) and parent.value is name):
                self.add(
                    "module-value",
                    f"the module '{name.id}' may only be used as {name.id}.<name>, never as a value",
                    name,
                )
        # `MODULE_ESCAPES` matches the resolved path, so whatever leads to one of its entries (`matplotlib.cbook`, a
        # `from matplotlib import cbook`, an alias of either) is only ever a receiver, a callee or the value of a plain
        # alias the resolver follows: `[matplotlib.cbook][0].Path` would reach pathlib's `Path` through an expression
        # it cannot follow (the second opinion of 2026-11-02).
        nodes: list[ast.Name | ast.Attribute] = [*self.of(ast.Name), *self.of(ast.Attribute)]
        for node in nodes:
            if not isinstance(node.ctx, ast.Load) or (isinstance(node, ast.Name) and node.id in modules):
                continue
            path = self.resolve(node)
            if path is None or path not in _ESCAPE_PREFIXES or self._is_followed(node):
                continue
            message = f"'{_snippet(node)}' may only be used as {_snippet(node)}.<name>, never as a value"
            self.add("module-value", message, node)

    def _is_followed(self, node: ast.expr) -> bool:
        """`node` is a receiver, a callee (`ggplot(...)`, whose class shares its module's name) or the value of a plain
        `name = ...` alias, which `resolve` follows."""
        parent = self.parents.get(node)
        if isinstance(parent, ast.Attribute):
            return parent.value is node
        if isinstance(parent, ast.Call):
            return parent.func is node
        if isinstance(parent, ast.Assign | ast.AnnAssign):
            return parent.value is node and _single_name_target(parent) is not None
        return False

    def _is_theme_lookup(self, name: ast.Name) -> bool:
        """`os.getenv("ANYPLOT_THEME", ...)` or `os.environ.get("ANYPLOT_THEME", ...)` around `name`."""
        node: ast.AST = name
        attribute = self.parents.get(node)
        expected = "getenv"
        if isinstance(attribute, ast.Attribute) and attribute.value is node and attribute.attr == "environ":
            node = attribute
            attribute = self.parents.get(node)
            expected = "get"
        if not isinstance(attribute, ast.Attribute) or attribute.value is not node or attribute.attr != expected:
            return False
        call = self.parents.get(attribute)
        if not isinstance(call, ast.Call) or call.func is not attribute:
            return False
        # At most one default, positional or keyword: `getenv(KEY, "light", default="dark")` is a TypeError.
        if not 1 <= len(call.args) <= 2 or len(call.args) + len(call.keywords) > 2:
            return False
        if any(keyword.arg != "default" for keyword in call.keywords):
            return False
        key = call.args[0]
        return isinstance(key, ast.Constant) and key.value == THEME_VARIABLE

    def _check_names(self) -> None:
        """Every identifier field of the tree (`IDENTIFIER_FIELDS`): no dunder in any of them, and no builtin of
        `BANNED_NAMES` where the field binds or reads a name. An attribute, a keyword and a class pattern's keyword name
        a member of another object, which has its own rules."""
        for node_type, fields in IDENTIFIER_FIELDS.items():
            kind = _IDENTIFIER_KINDS.get(node_type, "name")
            for node in self.by_type.get(node_type, ()):
                for field in fields:
                    value = getattr(node, field, None)
                    for name in [value] if isinstance(value, str) else value or ():
                        if _DUNDER_NAME.match(name):
                            dot = "." if node_type is ast.Attribute else ""
                            self.add("dunder", f"dunder {kind} '{dot}{name}' is not allowed", node)
                        if name in BANNED_NAMES and node_type not in _MEMBER_NODES:
                            hint = f" → {DATA_IO_MESSAGE}" if self.data_profile and name in ("open", "input") else ""
                            prefix = "parameter " if node_type is ast.arg else ""
                            self.add("banned-name", f"{prefix}'{name}' is not allowed{hint}", node)

    def _check_attributes(self) -> None:
        for attribute in self.of(ast.Attribute):
            if _DUNDER_NAME.match(attribute.attr):
                continue  # `_check_names` reports it, like a dunder in any other identifier field
            if attribute.attr == "format" and self.library == "letsplot" and self._is_builder_format(attribute):
                continue  # lets-plot's tooltip and label builders (module docstring, "lets-plot")
            if attribute.attr == "evaluate" and self._is_density(attribute):
                continue  # scipy's own method, which shares its name with plotnine's function
            if self._is_private_call(attribute):
                continue
            elif attribute.attr == "type":
                # A column (`df.type.unique()`) or an axis (`fig.layout.yaxis.type = "log"`); as a value it may be a
                # metaclass.
                read = self._is_class_read(attribute) or self._is_column_read(attribute)
                if isinstance(attribute.ctx, ast.Load) and not read:
                    message = (
                        "attribute '.type' is never a value → use df['type'], or str(row.type) in a loop over rows"
                    )
                    self.add("banned-attribute", message, attribute)
            elif (
                attribute.attr in BANNED_ATTRIBUTES
                or attribute.attr in _ANY_RECEIVER_ESCAPES
                or attribute.attr in self.library_bans
                or _is_unsafe_helper(attribute.attr)
            ):
                hint = _BAN_HINTS.get(attribute.attr, "")
                self.add("banned-attribute", f"attribute '.{attribute.attr}' is not allowed{hint}", attribute)
            elif attribute.attr in _DIRECT_CALL_ONLY and not self._is_called(attribute):
                # `f = plot.save; f("x")` would hide the target from the save rule (`_check_save`).
                self.add("banned-attribute", f"'.{attribute.attr}' may only be called directly", attribute)
            elif attribute.attr in BANNED_IO or _BANNED_IO_PATTERN.match(attribute.attr):
                # `df.load` / `df.read_count`: a column reached as an attribute, not a module function.
                column_like = self.resolve(attribute.value) is None and attribute.attr.startswith(("read_", "load"))
                hint = (
                    "; a column of that name must be subscripted"
                    if column_like and not self.data_profile
                    else self.io_hint(attribute.attr)
                )
                self.add("banned-call", f"'{_snippet(attribute)}' is not allowed{hint}", attribute)
            elif self._is_module_escape(attribute):
                self.add("banned-attribute", f"attribute '{_snippet(attribute)}' is not allowed", attribute)
            elif attribute.attr.startswith("_") and (self.data_profile or self.library in PRIVATE_ATTRIBUTE_LIBRARIES):
                # `random._inst`, `rng._bit_generator`, `x._mgr`: a data snippet needs no private name on anything, and
                # neither does a plotly or bokeh plot (`fig._layout[...]`, `fig._validate = False` write past plotly's
                # validators into the exported HTML).
                self.add("banned-attribute", f"the private attribute '{_snippet(attribute)}' is not allowed", attribute)
            elif attribute.attr.startswith("_") and self.resolve(attribute.value) is not None:
                # `collections._sys`, `dataclasses._FuncBuilder`: private helpers of an imported name.
                self.add("banned-attribute", f"the private attribute '{_snippet(attribute)}' is not allowed", attribute)

    def _is_private_call(self, attribute: ast.Attribute) -> bool:
        """A call of one of the library's `PRIVATE_CALLS` on a value of the file, without arguments."""
        if self.data_profile or attribute.attr not in PRIVATE_CALLS.get(self.library or "", ()):
            return False
        call = self.parents.get(attribute)
        called = isinstance(call, ast.Call) and call.func is attribute and not call.args and not call.keywords
        return called and self.resolve(attribute.value) is None

    def _is_density(self, attribute: ast.Attribute) -> bool:
        """`kde.evaluate(x)`, called on one of the `densities`."""
        return self._is_called(attribute) and getattr(attribute.value, "id", None) in self.densities

    @cached_property
    def densities(self) -> frozenset[str]:
        """The names that only ever hold a `gaussian_kde(...)`, whose own name only scipy's import binds."""

        def is_made(place: ast.AST) -> bool:
            value = getattr(self.parents.get(place), "value", None)
            if not isinstance(value, ast.Call) or self.resolve(value.func) != "scipy.stats.gaussian_kde":
                return False
            return self._bindings(ast.unparse(value.func).partition(".")[0]) == 1

        return frozenset(name for name, places in self.binding_places.items() if all(map(is_made, places)))

    def _in_surface(self, path: str) -> bool:
        return _module_allowed(path, self.allowed_imports) and not _module_allowed(path, DENIED_IMPORTS)

    def _check_attribute_surface(self) -> None:
        """An attribute path resolved through an import stays inside the import surface.

        `import scipy.stats` binds `scipy`, so `scipy.datasets.face()` would reach a module the
        import rules keep out (it downloads); `import statsmodels.tsa` binds `statsmodels`, and
        `statsmodels.iolib` loads pickles. The path is reported once, at its shortest prefix
        outside the surface; a name bound by a refused import is left to that finding.
        """
        for attribute in self.of(ast.Attribute):
            root: ast.AST = attribute
            while isinstance(root, ast.Attribute):
                root = root.value
            if not isinstance(root, ast.Name) or not self.import_bindings.get(root.id, False):
                continue
            path = self.resolve(attribute)
            if path is None or self._in_surface(path):
                continue
            inner = self.resolve(attribute.value) if isinstance(attribute.value, ast.Attribute) else None
            if inner is not None and not self._in_surface(inner):
                continue
            message = f"'{_snippet(attribute)}' reaches a module outside the allowed imports"
            self.add("banned-attribute", message, attribute)

    def _check_keywords(self) -> None:
        """`BANNED_KEYWORDS` as a keyword, or as a key that a `**` argument passes as one (`unpacked_keys`):
        `**{"memory": "dir"}`, and `kw = {"eval_str": True}; f(**kw)` (the second opinion of 2026-11-02). A key built
        at run time (`**{k: True}`, `kw[name] = ...`, a dict comprehension) is refused, because no rule can read the
        keyword it passes, unless it starts with literal text no banned or private keyword starts with: plotly's
        subplot axes are `**{f"xaxis{n}": ...}` (`_literal_head`). The same holds for a key that could spell a keyword
        whose function the walk reads (`_FUNCTION_KEYWORDS`). A dict the walk cannot see (`**options()`,
        `dict(zip(...))`) is not followed; the render guard refuses what such a keyword would start or write in the
        sandbox."""
        own = LIBRARY_KEYWORD_BANS.get(self.library, frozenset())
        # Written out, `estimator` and `aggfunc` are allowed: `_check_unpacked_functions` reads the function they pass.
        ruled = BANNED_KEYWORDS | own | _FUNCTION_KEYWORDS
        for keyword in self.of(ast.keyword):
            if keyword.arg in BANNED_KEYWORDS or keyword.arg in own:
                self.add("banned-keyword", f"the keyword '{keyword.arg}=' is not allowed", keyword)
            elif (
                keyword.arg is not None
                and keyword.arg.startswith("_")
                and not _DUNDER_NAME.match(keyword.arg)
                and self.library in PRIVATE_NAME_LIBRARIES
            ):
                # plotly's `_validate=False` skips every validator of a figure or a trace.
                self.add("banned-keyword", f"the private keyword '{keyword.arg}=' is not allowed", keyword)
        for key in self.unpacked_keys:
            if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
                head = _literal_head(key)
                if head and not head.startswith("_") and not any(word.startswith(head) for word in ruled):
                    continue  # `f"xaxis{n}"`: whatever follows, no ruled keyword starts with "xaxis"
                message = "a keyword name built at run time is not allowed: give ** string-literal keys"
                self.add("banned-keyword", message, key)
            elif key.value in BANNED_KEYWORDS or key.value in own:
                self.add("banned-keyword", f"the keyword '{key.value}=' is not allowed", key)
            elif key.value.startswith("_") and self.library in PRIVATE_NAME_LIBRARIES:
                self.add("banned-keyword", "a private keyword is not allowed", key)

    @cached_property
    def unpacked_keys(self) -> dict[ast.expr, ast.expr | None]:
        """The expressions the file's `**value` arguments may pass as keyword names → the value a dict literal gives
        each, None for a key stored another way: the keys of a dict literal and of the dicts it unpacks, the key of a
        dict comprehension, and for a name the same of every dict bound to it (`name = {...}`, `name: T = {...}`,
        `name |= {...}`), every key a store subscripts it with (`name[key] = ...`), the first argument of its
        `.setdefault(...)` and the dicts its `.update(...)` takes. A `**` entry the walk cannot read (`{**f()}`) and an
        `.update` argument other than a dict or a name stand for themselves, so the caller refuses them. Any other value
        gives nothing: a parameter's keywords are checked where its caller passes them. A key is judged alike in every
        call, so the calls share one walk, which reads each name once."""
        found: dict[ast.expr, ast.expr | None] = {}
        pending: list[ast.expr] = [keyword.value for keyword in self.of(ast.keyword) if keyword.arg is None]
        read: set[str] = set()
        while pending:
            item = pending.pop()
            if isinstance(item, ast.DictComp):
                found[item.key] = None
            elif isinstance(item, ast.Dict):
                for key, inner in zip(item.keys, item.values, strict=True):
                    if key is not None:
                        found[key] = inner
                    elif isinstance(inner, ast.Dict | ast.DictComp | ast.Name):
                        pending.append(inner)
                    else:
                        found[inner] = None
            elif isinstance(item, ast.Name) and item.id not in read:
                read.add(item.id)
                keys, dicts = self._dict_parts(item.id)
                found.update(dict.fromkeys(keys))
                pending.extend(dicts)
        return found

    def _dict_parts(self, variable: str, depth: int = 0) -> tuple[list[ast.expr], list[ast.expr]]:
        """The keys the file stores in `variable` and the dicts it takes over (`unpacked_keys`). What `|=` adds counts
        as a key the walk cannot read when it is no dict the file fills, or when too many names lead to one."""
        if variable in self.dict_parts:
            return self.dict_parts[variable]
        keys: list[ast.expr] = []
        dicts: list[ast.expr] = []
        self.dict_parts[variable] = keys, dicts  # filled below; `a |= b` and `b |= a` may ask for each other
        for node in self._binding_nodes(variable):
            parent = self.parents.get(node)
            if isinstance(parent, ast.Assign | ast.AnnAssign) and _single_name_target(parent) is node:
                if isinstance(parent.value, ast.Dict | ast.DictComp):
                    dicts.append(parent.value)
            elif isinstance(parent, ast.AugAssign) and parent.target is node:
                added = parent.value
                known = isinstance(added, ast.Name) and depth < MAX_TEMPLATE_DEPTH
                known = known and any(self._dict_parts(cast(ast.Name, added).id, depth + 1))
                (dicts if known or isinstance(added, ast.Dict | ast.DictComp) else keys).append(added)
        for name in self.loads.get(variable, []):
            parent = self.parents.get(name)
            if getattr(parent, "value", None) is not name:
                continue
            if isinstance(parent, ast.Subscript) and isinstance(parent.ctx, ast.Store):
                keys.append(parent.slice)
            elif isinstance(parent, ast.Attribute) and parent.attr in ("update", "setdefault"):
                call = self.parents.get(parent)
                if not isinstance(call, ast.Call) or call.func is not parent:
                    continue
                if parent.attr == "setdefault":
                    keys.extend(call.args[:1])
                for argument in call.args if parent.attr == "update" else []:
                    (dicts if isinstance(argument, ast.Dict | ast.DictComp | ast.Name) else keys).append(argument)
        return keys, dicts

    def _check_settings(self) -> None:
        """matplotlib settings are written only with keys the string rule can read (`rc-key`).

        `rcParams` (and its two default copies) may be subscripted, with a string literal
        when the item is written or deleted, or be the receiver of a called `.update`, `.get`
        or `.copy`, whose `.update` arguments are dict literals with string-literal keys; it
        is never a value (`r = mpl.rcParams`) or a target. `rc_context(...)` and every `rc=`
        argument take such a dict and no file (`fname`, a second argument); `style.context(...)`
        takes such a dict or a style name, never a path; `rc(group, **settings)` takes a
        literal group, and each `group.keyword` key is checked like a string literal. A key built
        at run time would pass the string rule; the render guard refuses what such a setting starts.
        """
        message = "matplotlib settings must be written with literal keys (a string or a dict literal)"
        for node in [*self.of(ast.Attribute), *self.of(ast.Name)]:
            name = node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""
            if name not in RC_NAMES:
                continue
            if not self._is_settings_use(node):
                self.add("rc-key", message, node)
                continue
            parent = self.parents.get(node)
            if isinstance(parent, ast.Subscript):
                self._check_setting_keys(parent.slice)
            elif isinstance(parent, ast.Attribute) and parent.attr == "update":
                call = self.parents.get(parent)
                for argument in call.args if isinstance(call, ast.Call) else []:
                    self._check_setting_keys(argument)
        for call in self.of(ast.Call):
            func = call.func
            name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
            unpacked = any(isinstance(arg, ast.Starred) for arg in call.args) or any(
                keyword.arg is None for keyword in call.keywords
            )
            settings = [keyword.value for keyword in call.keywords if keyword.arg == "rc"]
            if name in _RC_CONSUMERS:
                settings.extend(call.args)
            # `rc_context(rc, fname)` and `theme_matplotlib(rc, fname)` load every setting from the file `fname`
            # names (#12177 review; plotnine survey of 2026-10-24).
            reads_file = name in _RC_FILE_READERS and (
                len(call.args) > 1 or any(keyword.arg == "fname" for keyword in call.keywords)
            )
            style = name == "context"
            if (
                (name in _RC_CONSUMERS and unpacked)
                or reads_file
                or not all(_is_literal_settings(value, style_names=style) for value in settings)
            ):
                self.add("rc-key", message, call)
            for value in [*settings, *(keyword.value for keyword in call.keywords if keyword.arg is None)]:
                self._check_setting_keys(value)  # `**{"usetex": True}` too
            if name == "rc":
                self._check_rc_call(call, unpacked)

    def _check_setting_keys(self, node: ast.AST) -> None:
        """The string keys of a settings dict, or a settings subscript's key, checked as settings (bare words too)."""
        keys = node.keys if isinstance(node, ast.Dict) else [node]
        for key in keys:
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                if _is_unsafe_setting(key.value, setting=True):
                    self.add("rc-key", f"string literal names a setting: {RC_KEY_MESSAGE}", key)

    def _is_settings_use(self, node: ast.AST) -> bool:
        parent = self.parents.get(node)
        if isinstance(parent, ast.Subscript) and parent.value is node:
            key = parent.slice
            return isinstance(parent.ctx, ast.Load) or (isinstance(key, ast.Constant) and isinstance(key.value, str))
        if not (
            isinstance(parent, ast.Attribute)
            and parent.value is node
            and parent.attr in _RC_READERS
            and isinstance(getattr(node, "ctx", ast.Load()), ast.Load)
        ):
            return False
        call = self.parents.get(parent)
        if not (isinstance(call, ast.Call) and call.func is parent):
            return False
        if parent.attr != "update":
            return True
        return all(_is_literal_settings(arg) and not isinstance(arg, ast.Constant) for arg in call.args) and all(
            keyword.arg is not None for keyword in call.keywords
        )

    def _check_rc_call(self, call: ast.Call, unpacked: bool) -> None:
        """`plt.rc("text", usetex=True)` sets `text.usetex`: a literal group, and each `group.keyword` checked."""
        group = call.args[0] if len(call.args) == 1 else None
        if unpacked or not (isinstance(group, ast.Constant) and isinstance(group.value, str)):
            self.add("rc-key", "rc() takes one literal group name and keyword settings", call)
            return
        for keyword in call.keywords:
            if keyword.arg is not None and _is_unsafe_setting(f"{group.value}.{keyword.arg}"):
                self.add("rc-key", RC_KEY_MESSAGE, keyword)

    def _check_calls(self) -> None:
        for call in self.of(ast.Call):
            func = call.func
            callee = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
            if isinstance(func, ast.Attribute) and callee in _STRING_DISPATCH_METHODS:
                self._check_dispatch(call, callee)
            elif callee in _FUNCTION_ARGUMENTS:
                self._check_function_position(call, callee)
            # scikit-learn's own `estimator=` is a model, never the name of a function.
            model = any(keyword.arg == "estimator" for keyword in call.keywords) and _module_allowed(
                self._imported(func) or "", ("sklearn",)
            )
            for keyword in call.keywords:
                if keyword.arg in _FUNCTION_KEYWORDS and not model:
                    self._check_function_argument(keyword.value, keyword.arg)
        self._check_unpacked_functions()
        for variable in self.held_transforms:
            for held in self.loads.get(variable, []):
                self._check_written_names(cast(ast.Call, self.parents[held]).args[0], "transform")
        for attribute in self.of(ast.Attribute):
            if attribute.attr in _STRING_DISPATCH_METHODS and not self._is_called(attribute):
                if attribute not in self.point_transforms:
                    self.add("banned-attribute", f"'.{attribute.attr}' may only be called directly", attribute)
            elif attribute.attr in _FUNCTION_KEYWORDS and not isinstance(attribute.ctx, ast.Load):
                self.add("banned-attribute", f"'.{attribute.attr}' is given to the call, never written", attribute)
        for name in self.of(ast.Name):
            if name.id == "type" and isinstance(name.ctx, ast.Load) and not self._is_type_question(name):
                named = self.in_expression or self._binding_nodes("type")
                instead = "rename the column or variable of that name" if named else "use isinstance()"
                message = (
                    f"type() may only compare or print a class, or rebuild from a list written in place → {instead}"
                )
                self.add("banned-call", message, name)

    def _check_function_position(self, call: ast.Call, callee: str) -> None:
        """A call of `_FUNCTION_ARGUMENTS`: its function, and no `**` that could hide one behind a key the walk cannot
        read (`_check_unpacked_functions` reads the others)."""
        for function in self._given_functions(call, callee):
            self._check_function_argument(function, callee)
        for keyword in call.keywords:
            keys = keyword.value.keys if isinstance(keyword.value, ast.Dict) else [None]
            if keyword.arg is None and not all(isinstance(key, ast.Constant) and key.value != "func" for key in keys):
                self._check_function_argument(keyword.value, callee)

    def _given_functions(self, call: ast.Call, callee: str) -> list[ast.expr]:
        """The arguments a dispatching call may take as its function, by position or by keyword; a starred argument
        that could hold it stands for it."""
        position, keyword = _FUNCTION_ARGUMENTS.get(callee, (0, "func"))
        first = last = position
        if callee in _TABLE_METHODS:
            # `pd.pivot_table(df, ...)`, `pd.DataFrame.agg(df, "mean")`: called on its class or module, the method takes
            # the table first. Any other receiver may be a table or a class (`for t in [df, pd.Series]`), so both
            # positions count; an axis, which a table's method takes second, is a number or one of two names.
            held = self._module_value(call.func.id) if isinstance(call.func, ast.Name) else None
            last = position + 1
            first = position if self._imported(held or call.func) is None else last
        reachable = call.args[: last + 1]
        given = [argument for argument in reachable if isinstance(argument, ast.Starred)] or reachable[first:]
        given = [*given[:1], *(argument for argument in given[1:] if not _is_axis(argument))]
        return [*given, *(item.value for item in call.keywords if item.arg == keyword)]

    def _check_unpacked_functions(self) -> None:
        """`**{"estimator": "median"}`: the function is read in its dict literal; stored under the key later, it could
        be anything."""
        for key, function in self.unpacked_keys.items():
            if not isinstance(key, ast.Constant) or key.value not in _FUNCTION_KEYWORDS:
                continue
            if function is not None:
                self._check_function_argument(function, key.value)
            else:
                self.add("banned-call", f"'{key.value}' is given as a keyword, not through **", key)

    @cached_property
    def point_transforms(self) -> dict[ast.expr, str]:
        """The `.transform` attributes a name may hold, with that name: `to_px = ax.transData.transform`, alone or in
        `to_px, to_data = a.transform, b.transform`. The name holds nothing else anywhere in the file and is only
        called, each time with one plain argument, as `_check_dispatch` lets a direct `.transform(points)` pass."""
        held: dict[ast.expr, ast.Name] = {}
        assignments: list[ast.Assign | ast.AnnAssign] = [*self.of(ast.Assign), *self.of(ast.AnnAssign)]
        for statement in assignments:
            for target, value in _assigned_names(statement):
                if isinstance(value, ast.Attribute) and value.attr == "transform":
                    held[value] = target
        targets = set(held.values())
        kept = {
            name
            for name in {target.id for target in targets}
            if targets.issuperset(self._binding_nodes(name))
            and all(_is_plain_call(self.parents.get(load), load) for load in self.loads.get(name, []))
        }
        return {attribute: target.id for attribute, target in held.items() if target.id in kept}

    @cached_property
    def held_transforms(self) -> frozenset[str]:
        """The names of `point_transforms`. They pass because of the places that read them in the code, so an expression
        string may not read one, not even alone, where it would put the method into every row."""
        return frozenset(self.point_transforms.values())

    def _is_type_question(self, name: ast.Name) -> bool:
        """`type(a) is type(b)`, `print(type(df))` and `type(box)([[0, 0], [1, 1]])`. `type(x)` as a value could be
        `type` itself or a metaclass, which build a class from a runtime mapping when they are called with three
        arguments; called with one class, `type` hands out that class's own."""
        call = self.parents.get(name)
        if self.in_expression and (self._is_column_read(name) or self._is_factor(name)):
            return True
        if call is None or not _is_plain_call(call, name):
            return False
        again = self.parents.get(call)
        if isinstance(again, ast.Call) and _is_plain_call(again, call):
            return isinstance(again.args[0], _REBUILD_NODES) and self.may_rebuild
        return self._is_class_read(call)

    def _is_class_read(self, node: ast.AST) -> bool:
        """Whether a class at `node` is only compared, formatted, dropped, or read by a builtin of `_TYPE_READERS`."""
        holder = self.parents.get(node)
        if isinstance(holder, ast.Expr):  # a statement of its own drops the value; an expression string is the value
            return not self.in_expression
        reader = holder.func if isinstance(holder, ast.Call) else None
        if isinstance(reader, ast.Name):
            return reader.id in _TYPE_READERS and self._is_builtin(reader.id)
        return isinstance(holder, ast.Compare | ast.FormattedValue)

    def _is_column_read(self, node: ast.AST) -> bool:
        """`~type`, `type == "a"`, `type.str.upper()` in an expression string, `df.type.unique()` in the plot: where a
        column is computed with, a class is only compared or raises. `|` would keep it in a union."""
        parent = self.parents.get(node)
        if isinstance(parent, ast.BinOp):
            return not isinstance(parent.op, ast.BitOr)
        return isinstance(parent, ast.Compare | ast.UnaryOp | ast.Attribute)

    def _is_factor(self, name: ast.Name) -> bool:
        """`factor(type)` in an expression string: plotnine's own function, which raises for a class, while one the
        plot binds to that name could call it."""
        call = self.parents.get(name)
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or name not in call.args:
            return False
        return call.func.id in self.column_functions and not self._binding_nodes(call.func.id)

    @cached_property
    def may_rebuild(self) -> bool:
        """Whether `type(box)([...])` may make another object of a class. In a profile that finds a class by its name
        (`SPELLED_CALLS`) it could build one of those past its rule."""
        return not self.library or self.library not in SPELLED_CALLS

    def _is_builtin(self, variable: str) -> bool:
        """Whether a name is Python's builtin: nothing in the file binds it. An expression string (`_check_expression`)
        reads the plot's names and its columns first, so there no name is known to be one."""
        return not self.in_expression and not self._binding_nodes(variable)

    def _check_dispatch(self, call: ast.Call, method: str) -> None:
        """`df.agg(f)`: pandas looks a string up by `getattr`, so the function is one the walk can read."""
        named = [keyword for keyword in call.keywords if keyword.arg != "func"]
        functions = self._given_functions(call, method)
        if method in ("transform", "filter"):
            # matplotlib's and scikit-learn's `.transform(points)`, pandas' `.filter(columns)`: a call that forwards
            # nothing is read as theirs, so points and columns pass, and only a string written there is held against
            # the list.
            plain = {"items", "like", "regex", "axis", "dropna"} if method == "filter" else set()
            more = call.args[1:]
            forwards = any(k.arg not in plain for k in named) or (
                len(more) > (method == "filter") or any(not isinstance(argument, ast.Constant) for argument in more)
            )
            if not forwards and not any(isinstance(argument, ast.Starred) for argument in call.args):
                for function in functions[:1]:
                    if method == "transform" or isinstance(function, ast.Constant):
                        self._check_written_names(function, method)
                return
        titled = len(call.args) == 1 and not named
        for function in functions:
            if not _is_none(function):
                self._check_function_argument(function, method, titled=titled)
        if functions and not any(_is_none(function) for function in functions):
            return
        for keyword in named:  # named aggregation: `agg(mean=("value", "mean"))`, `agg(low="min")`
            for value in [keyword.value] if keyword.arg is not None else _unpacked_aggregations(keyword.value):
                # The first of a pair is a column's name, which pandas only looks up among the columns.
                pair = isinstance(value, ast.Tuple) and len(value.elts) == 2
                self._check_function_argument(cast(ast.Tuple, value).elts[1] if pair else value, method)

    def _check_function_argument(self, node: ast.expr, method: str, *, titled: bool = False) -> None:
        """What `method` takes as its function, each value once: many calls may share the constant that holds it. With
        `titled`, a call that forwards nothing, the first of a pair in a list may be a column's title:
        `agg([("Average", "mean")])`."""
        if node in self.judged:
            return
        names = self._function_names(node)
        if names is not None:
            self._check_dispatch_names(names, method, titled=titled)
        elif isinstance(node, ast.Name) and isinstance(self._module_value(node.id), _CONTAINER_NODES):
            message = (
                f"{method} takes its functions from '{node.id}', a list or dict that other code could change → write the "
                "list or dict in the call itself"
            )
            self.add("banned-call", message, node)
        elif self._is_variable(node):
            message = (
                f"{method} gets its function or method name from a variable the check cannot follow → write method names "
                "in the call itself (a string, a list or a dict); call a function in a lambda; to pick one in a loop, "
                "keep lambdas in a dict and call the picked one in a lambda"
            )
            self.add("banned-call", message, node)
        else:
            message = (
                f"{method} takes a method name written as a string literal, a list or dict of them, a function of this "
                "file or a lambda → call any other function in a lambda"
            )
            self.add("banned-call", message, node)
        self.judged.add(node)

    def _check_written_names(self, node: ast.expr, method: str) -> None:
        """The strings written in the points or columns of a call that forwards nothing, or in the constant that holds
        them, each constant once. Points the walk cannot read pass."""
        value = self._module_value(node.id) if isinstance(node, ast.Name) else None
        node = value or node
        if node not in self.judged:
            self._check_dispatch_names(self._function_names(node) or [], method)
            self.judged.add(node)

    def _is_variable(self, node: ast.expr) -> bool:
        """Whether an argument the walk cannot read may hold method names as well as a function, so that the refusal
        names both repairs: a subscript, or a name with a binding other than a `def` or an import."""
        if not isinstance(node, ast.Name):
            return isinstance(node, ast.Subscript)
        bound = self._binding_nodes(node.id)  # stores and parameters come first
        return bool(bound) and not isinstance(bound[0], ast.FunctionDef | ast.alias)

    def _is_title(self, constant: ast.Constant) -> bool:
        """The first of a pair in a list, which names the column that the second computes. Only a group reads it that
        way, and a table takes both for functions, so a title is never the name of a banned method."""
        pair = self.parents.get(constant)
        if not isinstance(pair, ast.Tuple) or len(pair.elts) != 2 or pair.elts[0] is not constant:
            return False
        return isinstance(self.parents.get(pair), ast.List) and constant.value not in BANNED_ATTRIBUTES | BANNED_IO

    def _function_names(self, node: ast.expr, depth: int = 0) -> list[ast.expr] | None:
        """The string literals a function argument can be and the names of the constants that hold more of them, or None
        when the walk cannot tell what it is. A constant stands as its name (`_check_dispatch_names` reads it), so a
        list that repeats one is no longer than its own text."""
        if depth > MAX_TEMPLATE_DEPTH:
            return None
        if isinstance(node, ast.Constant):
            return [node] if isinstance(node.value, str) else []
        if isinstance(node, ast.Lambda):
            return []
        parts: list[ast.expr] | None = None
        if isinstance(node, ast.List | ast.Tuple | ast.Set):
            parts = node.elts
        elif isinstance(node, ast.Dict):
            parts = node.values if None not in node.keys else None
        elif isinstance(node, ast.DictComp):
            parts = [node.value]
        elif isinstance(node, ast.ListComp):
            parts = [node.elt]
        elif isinstance(node, ast.IfExp):
            parts = [node.body, node.orelse]
        elif isinstance(node, ast.Name):
            held = self._named_function(node.id, depth)
            return [node] if held else held
        elif isinstance(node, ast.Attribute):
            root = node.value
            of_builtin = isinstance(root, ast.Name) and root.id in _BUILTIN_TYPES and self._is_builtin(root.id)
            of_text = isinstance(root, ast.Constant) and isinstance(root.value, str)  # `", ".join`
            return [] if of_builtin or of_text or _is_module_function(self._imported(node)) else None
        elif isinstance(node, ast.Call):
            # A partial is a function whatever it wraps, and the call of `NamedAgg` is checked itself.
            return [] if self._imported(node.func) in ("functools.partial", "pandas.NamedAgg") else None
        if parts is None:
            return None
        found: list[ast.expr] = []
        for part in parts:
            names = self._function_names(part, depth + 1)
            if names is None:
                return None
            found.extend(names)
        return found

    def _named_function(self, variable: str, depth: int = 0) -> list[ast.expr] | None:
        """What a name given as a function holds (`_function_names`): nothing for a builtin, a plain `def` and a function
        of `FUNCTION_MODULES`, the strings of a module-level constant nothing can change (`_may_change`)."""
        if self.in_expression:
            return None
        if (variable, depth) not in self.function_names:
            self.function_names[variable, depth] = self._read_named_function(variable, depth)
        return self.function_names[variable, depth]

    def _read_named_function(self, variable: str, depth: int) -> list[ast.expr] | None:
        nodes = self._binding_nodes(variable)
        if all(isinstance(node, ast.FunctionDef) and not node.decorator_list for node in nodes):
            return []  # no binding at all is a builtin
        if any(isinstance(node, ast.alias) for node in nodes):
            return [] if _is_module_function(self._imported(ast.Name(variable))) else None
        value = self._module_value(variable)
        return None if value is None or _may_change(value) else self._function_names(value, depth + 1)

    def _imported(self, node: ast.expr) -> str | None:
        """`resolve(node)`, when nothing in the file can have put another value there: the root is bound only by imports
        of one path (`import numpy as np` twice, `import scipy.stats` next to `import scipy.signal`), and no attribute
        on the path is written anywhere."""
        path = None if self.in_expression else self.resolve(node)
        root = node
        while isinstance(root, ast.Attribute):
            root = root.value
        if path is None or not isinstance(root, ast.Name) or self.stored_attributes & set(path.split(".")):
            return None
        only_imports = all(isinstance(bound, ast.alias) for bound in self._binding_nodes(root.id))
        return path if only_imports and len(self.import_paths[root.id]) == 1 else None

    def _check_buffer_writers(self) -> None:
        """`df.to_string("f")` and `df.info(buf=f)` write to a path; with no target they return text.

        Such a method may only be called where it is named (`w = df.to_string; w("f")` would hide
        the target), and a call is refused when its `buf` argument, by position or by keyword, is
        anything but `None`, or when a starred argument could carry it.
        """
        for attribute in self.of(ast.Attribute):
            position = _BUFFER_WRITERS.get(attribute.attr)
            if position is None:
                continue
            call = self.parents.get(attribute)
            if not (isinstance(call, ast.Call) and call.func is attribute):
                self.add("banned-attribute", f"'.{attribute.attr}' may only be called directly", attribute)
                continue
            targets = [
                *(call.args[position : position + 1]),
                *(keyword.value for keyword in call.keywords if keyword.arg == "buf"),
            ]
            starred = any(isinstance(argument, ast.Starred) for argument in call.args[: position + 1])
            unpacked = any(keyword.arg is None for keyword in call.keywords)
            if starred or unpacked or any(not _is_none(target) for target in targets):
                self.add("banned-call", f"'.{attribute.attr}()' with a target is not allowed", call)

    def _check_dispatch_names(self, names: list[ast.expr], method: str, *, titled: bool = False) -> None:
        """`df.agg("to_csv")` reaches the method by `getattr`, so only the names of `DISPATCH_FUNCTIONS` pass. `names` are
        those of `_function_names`: each literal is judged once, and so is each constant, however many calls name it.
        With `titled`, a column's title is no method name (`_is_title`)."""
        pending = list(names)
        while pending:
            item = pending.pop()
            if isinstance(item, ast.Name) and (item.id, titled) not in self.judged_constants:
                self.judged_constants.add((item.id, titled))
                pending.extend(self._named_function(item.id) or [])
            if not isinstance(item, ast.Constant) or item in self.judged or (titled and self._is_title(item)):
                continue
            self.judged.add(item)
            if item.value not in DISPATCH_FUNCTIONS:
                # scikit-learn's `.transform` takes the values themselves.
                values = ", or values as np.array([...])" if method == "transform" else ""
                message = f"a string given to {method} may only name a reduction or a transform such as 'mean' → "
                self.add("banned-call", f"{message}pass a function{values}", item)

    def _check_statements(self) -> None:
        for node_type, label in _BANNED_STATEMENTS.items():
            for node in self.by_type[node_type]:
                if isinstance(node, ast.MatchClass) and not (node.patterns or node.kwd_attrs):
                    continue  # `case int():` only asks for the type
                self.add("banned-statement", f"{label} is not allowed", node)
        for comprehension in self.of(ast.comprehension):
            if comprehension.is_async:
                self.add("banned-statement", "async comprehension is not allowed", comprehension)

    def _check_strings(self) -> None:
        for constant in self.of(ast.Constant):
            text = _text(constant)
            if text is None:
                continue
            if len(text) > MAX_STRING_CHARS:
                message = f"string literal is {len(text):,} characters; the limit is {MAX_STRING_CHARS}"
                self.add("string-length", message, constant)
            if _DUNDER_IN_TEXT.search(text):
                self.add("dunder", "string literal contains a dunder identifier", constant)
            pygal = self.library == "pygal"
            if pygal and isinstance(constant.value, str) and _GOOGLE_FONT in text:
                self.add("url-literal", "string literal names a Google font, which the chart fetches", constant)
            urls = _SVG_NAMESPACE.sub("", text) if pygal else text
            if _URL_IN_TEXT.search(urls) and constant not in self.url_exempt:
                hint = f" → {DATA_IO_MESSAGE}" if self.data_profile else ""
                self.add("url-literal", f"string literal contains a URL or a file:/data: scheme{hint}", constant)
            if isinstance(constant.value, str) and _is_unsafe_setting(text):
                self.add("rc-key", f"string literal names a setting: {RC_KEY_MESSAGE}", constant)

    def _is_called(self, attribute: ast.Attribute) -> bool:
        call = self.parents.get(attribute)
        return isinstance(call, ast.Call) and call.func is attribute

    def _check_save(self, rule: SaveRule | None) -> None:
        """Every call of a save name against the library's save rule (module docstring, "The save").

        Without a rule (the DATA profile) every save name and `.open` is a `banned-call`.
        """
        wrote_png = False
        for call in self.of(ast.Call):
            func = call.func
            if isinstance(func, ast.Attribute):
                name = func.attr
            elif isinstance(func, ast.Name):
                name = func.id
            else:
                continue
            if name == "open" and isinstance(func, ast.Attribute):
                if rule is None or not rule.reopens:
                    self.add("banned-call", f"'{_snippet(func)}' is not allowed{self.io_hint('open')}", call)
                elif not call.args or not _is_theme_target(call.args[0]) or call.keywords or len(call.args) > 1:
                    self.add("savefig-target", 'open may only reopen f"plot-{THEME}.png", with no other argument', call)
                continue
            if name not in SAVE_NAMES:
                continue
            # `np.save` under a rule that lists `save`: the receiver resolves to a module outside the plotting
            # library, so it is not the library's save (the validator-tests pass of 2026-10-25).
            path = self.resolve(func) if isinstance(func, ast.Attribute) else None
            foreign = path is not None and not _module_allowed(path, self.library_imports)
            if rule is None or name not in rule.names or foreign:
                hint = self.io_hint(name) if rule is None else f"; the plot is saved with {rule.verb}"
                self.add("banned-call", f"'{_snippet(func)}' is not allowed{hint}", call)
                continue
            wrote_png |= self._check_save_call(call, rule, name)
        # plotly and bokeh write their figure by the pinned statement, which `_lift_figure_save` checks.
        if rule is not None and rule.figure is None and not wrote_png:
            self.add("savefig-target", f'no {rule.verb} of f"plot-{{THEME}}.png" found', None)

    def _check_save_call(self, call: ast.Call, rule: SaveRule, name: str) -> bool:
        """The file, the format and the keywords of one save call; whether it writes the PNG.

        A save of the PNG by a name that writes only the HTML (`render_to_file(f"plot-{THEME}.png")` writes SVG text
        into the PNG) writes no PNG, so a file with no other PNG save also gets the missing-save finding.
        """
        target = save_target(call, rule, name)
        png = target is not None and _is_theme_target(target)
        html = rule.html and target is not None and is_theme_target(target, HTML_SUFFIX)
        if not (png or html):
            files = 'f"plot-{THEME}.png"' + (' or f"plot-{THEME}.html"' if rule.html else "")
            self.add("savefig-target", f"{name} target must be exactly {files}", call)
        elif not rule.writes_suffix(name, PNG_SUFFIX if png else HTML_SUFFIX):
            # pygal's names each write one kind of file (`SaveRule.writes`; the correctness review of 2026-10-26).
            self.add("savefig-target", f'{name} writes only f"plot-{{THEME}}{rule.writes[name]}"', call)
            png = False
        position = rule.target_position(name)
        if position < 0 and call.args:
            # `svg2png(bytestring, ...)`: the keyword-only save names its file with `write_to=` alone.
            self.add("savefig-target", f"{name} takes every argument by keyword", call)
        elif len(call.args) > position + 1:
            # `plot.save(f, None, "/tmp")` is `path=`, `plot.save(f, "pgf")` is `format=`, by position.
            self.add("savefig-target", f"{name} takes only the file by position; the rest go by keyword", call)
        if rule.directory is not None:
            # lets-plot's `ggsave` writes into `./lets-plot-images`, which it creates, unless `path=` names a directory.
            directory = next((keyword.value for keyword in call.keywords if keyword.arg == "path"), None)
            if not (isinstance(directory, ast.Constant) and directory.value == rule.directory):
                self.add("savefig-target", f'{name} must save with path="{rule.directory}"', call)
        allowed = rule.allowed_keywords(name)
        for keyword in call.keywords:
            # `format="ps"` with a distiller or `format="pgf"` would start Ghostscript or LaTeX, whatever the name.
            fmt = keyword.value
            expected = "html" if html else "png"
            if keyword.arg == "format" and not (isinstance(fmt, ast.Constant) and fmt.value == expected):
                self.add("savefig-target", f'{name} format must be "{expected}" or left out', keyword)
            elif keyword.arg is None:
                self.add("savefig-target", f"{name} takes no **arguments", keyword)
            elif allowed is not None and keyword.arg not in allowed:
                self.add("savefig-target", f"{name} does not take '{keyword.arg}=' here", keyword)
        if any(isinstance(arg, ast.Starred) for arg in call.args):
            self.add("savefig-target", f"{name} takes no *arguments", call)
        return png

    def _check_save_names(self) -> None:
        """A save name keeps its own name and is reached only by calling it (module docstring, "The save").

        The save rule finds a save by its callee's name, so `from plotnine import ggsave as keep`, `g = ggsave`,
        `[ggsave][0](...)` and `partial(ggsave, plot)` would each write wherever their arguments say; `.save` and the
        other save attributes have the same rule in `_check_attributes`.
        """
        for from_node in self.of(ast.ImportFrom):
            for alias in from_node.names:
                bound = alias.asname or alias.name
                if bound == alias.name:
                    continue
                if alias.name in SAVE_NAMES:
                    self.add("banned-call", f"'{alias.name}' may only be imported under its own name", alias)
                elif bound in SAVE_NAMES:
                    self.add("banned-call", f"nothing may be imported under the save name '{bound}'", alias)
        for name in self.of(ast.Name):
            if name.id in SAVE_NAMES and isinstance(name.ctx, ast.Load):
                parent = self.parents.get(name)
                if not (isinstance(parent, ast.Call) and parent.func is name):
                    self.add("banned-call", f"'{name.id}' may only be called directly", name)
        self._check_spelled_calls()

    def _check_spelled_calls(self) -> None:
        """`SPELLED_CALLS` and `RC_NAMES` keep their names, because their rules find them by spelling.

        A name counts by its origin, not by its spelling: `stage` is a common loop variable, and only the one imported
        from plotnine is the call, whatever else the file binds to it (`spelled_names`). An attribute counts by its
        spelling with or without an origin (`[p9.mapping][0].aes`), except a plausible column on anything but a module,
        where only a column is read (`df.stage.unique()`). Of the call itself no attribute is read either:
        `aes.fromkeys(...)` would make a mapping past the call.
        """
        ruled = SPELLED_CALLS[""] | SPELLED_CALLS.get(self.library, frozenset())
        for from_node in self.of(ast.ImportFrom):
            for alias in from_node.names:
                if alias.asname not in (None, alias.name) and {alias.name, alias.asname} & (ruled | RC_NAMES):
                    self.add("banned-call", f"'{alias.name}' may only be imported under its own name", alias)
                if alias.name in ruled:
                    self.spelled_names.add(alias.name)
        for attribute in self.of(ast.Attribute):
            if attribute.attr in ruled and self._is_own_alias(attribute, attribute.attr):
                self.spelled_names.add(attribute.attr)
        nodes: list[ast.Name | ast.Attribute] = [*self.of(ast.Name), *self.of(ast.Attribute)]
        for node in nodes:
            spelled = node.id if isinstance(node, ast.Name) else node.attr
            origin = self.resolve(node)
            if isinstance(node, ast.Attribute) or spelled in self.spelled_names:
                called = spelled
            else:
                called = (origin or "").rpartition(".")[2]
            if called not in ruled or not isinstance(node.ctx, ast.Load):
                continue
            parent = self.parents.get(node)
            column = origin is None and called in _COLUMN_LIKE_CALLS
            if column and (self._is_column_read(node) or self._is_class_read(node)):
                continue  # `df[df.stage == "II"]`, `str(row.stage)`
            if isinstance(parent, ast.Attribute) and parent.attr in ruled:
                continue  # the module a call is named after (`p9.facets.facet_wrap.facet_wrap`)
            if isinstance(parent, ast.Call) and parent.func is node and spelled == called:
                continue
            if self._is_own_alias(node, called):
                continue
            hint = "; a column of that name must be subscripted" if column else ""
            self.add("banned-call", f"'{called}' may only be called directly, under its own name{hint}", node)

    def _is_own_alias(self, node: ast.expr, name: str) -> bool:
        """`aes = p9.aes`: a value bound to the name it already has."""
        parent = self.parents.get(node)
        target = None if parent is None else _single_name_target(parent)
        return target is not None and target.id == name

    def _check_theme_bindings(self) -> None:
        """`THEME` keeps the value of the theme block (module docstring, "The save").

        The one binding allowed is the target of the first module-level `THEME = os.getenv("ANYPLOT_THEME", ...)`
        (`regions.is_theme_assignment`), and only after `import os`; every other binding of the name, and a `global` or
        `nonlocal` declaration of it, is a finding where it stands.
        """
        block = next((statement for statement in self.tree.body if is_theme_assignment(statement)), None)
        allowed: ast.AST | None = None
        if "os" in self.os_names and isinstance(block, ast.Assign):
            allowed = block.targets[0]
        elif "os" in self.os_names and isinstance(block, ast.AnnAssign):
            allowed = block.target
        declarations: list[ast.Global | ast.Nonlocal] = [*self.of(ast.Global), *self.of(ast.Nonlocal)]
        for node in [*self._binding_nodes(THEME_NAME), *(node for node in declarations if THEME_NAME in node.names)]:
            if node is not allowed:
                self.add("savefig-target", THEME_BINDING_MESSAGE, node)

    def _check_layer_names(self) -> None:
        """plotnine's layer calls (`_LAYER_CALL`) keep their names and are only ever called, so the rules that find a
        layer by its spelling find every one (`[geom_line][0](...)` would hide it). As in `_check_spelled_calls`, a name
        counts by its origin and an attribute by its spelling, except where a column is read (`df.stat_value.mean()`).
        A class may be compared, printed or annotate a function."""
        for from_node in self.of(ast.ImportFrom):
            for alias in from_node.names:
                if not _LAYER_CALL.fullmatch(alias.name) or not _module_allowed(from_node.module or "", {"plotnine"}):
                    continue
                self.layer_names.add(alias.name)
                if alias.asname not in (None, alias.name):
                    hint = f" → from plotnine import {alias.name}"
                    self.add("banned-call", f"'{alias.name}' may only be imported under its own name{hint}", alias)
        attributes = [attribute for attribute in self.of(ast.Attribute) if _LAYER_CALL.fullmatch(attribute.attr)]
        own = {a for a in attributes if self.resolve(a) is not None and self._is_own_alias(a, a.attr)}
        self.layer_names.update(attribute.attr for attribute in own)  # `geom_line = p9.geom_line`
        names = [name for name in self.of(ast.Name) if name.id in self.layer_names]
        nodes: list[ast.Name | ast.Attribute] = [*names, *attributes]
        for node in nodes:
            if not isinstance(node.ctx, ast.Load) or self._is_callee(node) or node in own:
                continue
            parent = self.parents.get(node)
            if isinstance(parent, ast.Attribute) and _LAYER_CALL.fullmatch(parent.attr):
                continue  # the module a layer is named after (`p9.geoms.geom_line.geom_line`)
            column = isinstance(node, ast.Attribute) and self.resolve(node) is None
            if self._is_class_read(node) or self._is_annotation(node) or (column and self._is_column_read(node)):
                continue
            spelled = node.id if isinstance(node, ast.Name) else node.attr
            hint = f" → write {spelled}(...) where the plot takes it"
            hint += "; a column of that name must be subscripted" if column else ""
            self.add("banned-call", f"'{spelled}' may only be called directly, under its own name{hint}", node)

    def _check_expression_names(self) -> None:
        """An expression string computes a column and builds no part of a plot, whose own strings the walk would not
        read: it calls no layer, mapping or facet of plotnine, and reads such a name only where a column is read."""
        nodes: list[ast.Name | ast.Attribute] = [*self.of(ast.Name), *self.of(ast.Attribute)]
        for node in nodes:
            if isinstance(node, ast.Name):
                spelled = node.id
                ruled = spelled in self.layer_names or (spelled in MAPPING_CALLS and spelled in self.spelled_names)
            else:
                spelled = node.attr
                ruled = spelled in MAPPING_CALLS or _LAYER_CALL.fullmatch(spelled) is not None
            if not ruled or self._is_column_read(node) or (isinstance(node, ast.Name) and self._is_factor(node)):
                continue
            if self._is_callee(node) or spelled not in MAPPING_CALLS:  # the others `_check_spelled_calls` reports
                message = f"'{spelled}' builds a part of a plot → compute a column, or give a column another name"
                self.add("banned-call", message, node)

    def _is_annotation(self, node: ast.expr) -> bool:
        """`def draw(df) -> ggplot:`, a parameter's `plot: ggplot` and `plot: ggplot = ...`."""
        parent = self.parents.get(node)
        if isinstance(parent, ast.FunctionDef):
            return parent.returns is node
        return isinstance(parent, ast.arg | ast.AnnAssign) and parent.annotation is node

    def _check_mapping_places(self) -> None:
        """What `MAPPING_CALLS` return holds its strings until the plot is drawn, so nothing may change it after the
        walk read them: it goes into the plot where it is written, or under a name that is only read there."""
        for call, name in self.mapping_calls.items():
            if not self._is_placed(call) and not self._is_kept_for(call, self._is_placed):
                place = "ggplot(df, aes(...)) or geom_point(aes(...))" if name == "aes" else f"plot + {name}(...)"
                message = (
                    f"{name}(...) goes straight into ggplot(), a layer or a sum of them, or under a name that is bound "
                    f"once and only read there → write {place}, with every string in the call"
                )
                self.add("banned-call", message, call)

    @cached_property
    def mapping_calls(self) -> dict[ast.Call, str]:
        """The file's calls of `MAPPING_CALLS` → their name."""
        names = {call: getattr(call.func, "attr", getattr(call.func, "id", "")) for call in self.of(ast.Call)}
        return {call: name for call, name in names.items() if name in MAPPING_CALLS}

    def _branch_parent(self, node: ast.AST) -> tuple[ast.AST, ast.AST | None]:
        """What takes the value of `node`, past the conditionals it is a branch of (`node if day else other`), with the
        expression that stands there."""
        parent = self.parents.get(node)
        while isinstance(parent, ast.IfExp) and parent.test is not node:
            node, parent = parent, self.parents.get(parent)
        return node, parent

    def _kept_name(self, value: ast.expr) -> str | None:
        """The `name` of a `name = value` statement, `value` a branch of a conditional there or not."""
        _, parent = self._branch_parent(value)
        target = None if parent is None else _single_name_target(parent)
        return None if target is None else target.id

    def _is_kept_for(self, value: ast.expr, read: Callable[[ast.Name], bool]) -> bool:
        """`name = value`, when nothing else binds the name and every use of it is a `read`."""
        name = self._kept_name(value)
        return name is not None and self._kept_value(name, read) is not None

    def _kept_value(self, variable: str, read: Callable[[ast.Name], bool]) -> ast.expr | None:
        """The value of the `variable = value` that alone binds the name in the file, when every use of the name is a
        `read`. Found once per name, whose uses are the same for everything that asks."""
        if (variable, read) not in self.kept_values:
            places = self._binding_nodes(variable)
            value = self._bound_value(places[0]) if len(places) == 1 else None
            kept = value is not None and all(map(read, self.loads.get(variable, [])))
            self.kept_values[variable, read] = value if kept else None
        return self.kept_values[variable, read]

    def _bound_value(self, place: ast.AST) -> ast.expr | None:
        """The value of the `name = value` statement whose name `place` is, None for any other way to bind one."""
        parent = self.parents.get(place)
        if isinstance(parent, ast.Assign | ast.AnnAssign) and _single_name_target(parent) is place:
            return parent.value
        return None

    def _is_placed(self, node: ast.expr) -> bool:
        """Whether a mapping or a facet at `node`, either branch of a conditional there, goes into a plot and nowhere
        else: where plotnine's `ggplot`, `geom_*` and `stat_*` take a mapping, or as what a `+` or `+=` adds. Another
        argument of theirs (`method_args=`) would keep it in the layer, where the file can reach it."""
        value, parent = self._branch_parent(node)
        if isinstance(parent, ast.keyword):
            call = self.parents.get(parent)
            return parent.arg == "mapping" and isinstance(call, ast.Call) and self._takes_mapping(call)
        if isinstance(parent, ast.Call):
            return value in parent.args[:2] and self._takes_mapping(parent)
        if isinstance(parent, ast.AugAssign):
            return parent.value is value and isinstance(parent.op, ast.Add)
        return isinstance(parent, ast.BinOp) and isinstance(parent.op, ast.Add) and parent.right is value

    def _takes_mapping(self, call: ast.Call) -> bool:
        """A call of plotnine's own `ggplot`, `geom_*` or `stat_*`, also after a `geom_line = p9.geom_line`: nothing but
        an import of plotnine binds the name it starts at, and nothing writes an attribute of that path."""
        root: ast.expr = call.func
        if not _MAPPED_CALL.fullmatch(getattr(root, "attr", getattr(root, "id", ""))):
            return False
        if isinstance(root, ast.Name) and self._bindings(root.id) == 1:
            root = self.module_assignments.get(root.id) or root
        while isinstance(root, ast.Attribute) and root.attr not in self.stored_attributes:
            root = root.value
        return isinstance(root, ast.Name) and root.id in self.plotnine_names

    @cached_property
    def plotnine_names(self) -> frozenset[str]:
        """The names that only imports of plotnine bind. A `del` binds nothing."""
        names = set()
        for name, paths in self.import_paths.items():
            places = self._binding_nodes(name)
            bound = [place for place in places if not isinstance(getattr(place, "ctx", None), ast.Del)]
            own = bool(paths) and all(_module_allowed(path, {"plotnine"}) for path in paths)
            if own and all(isinstance(place, ast.alias) for place in bound):
                names.add(name)
        return frozenset(names)

    def _check_layer_groups(self) -> None:
        """A layer's `group=` parameter, unlike its other ones, is evaluated: plotnine puts a text between quotes and
        reads it as code. So it takes a number or a text that stays one, and the layer takes `**` only from a dict whose
        keys the walk can read."""
        for call in self.of(ast.Call):
            name = getattr(call.func, "attr", getattr(call.func, "id", ""))
            places = self._binding_nodes(name) if isinstance(call.func, ast.Name) else []
            if not _LAYER_CALL.fullmatch(name) or (places and all(isinstance(n, ast.FunctionDef) for n in places)):
                continue  # the last is a function of the file, whose own layers are checked where it builds them
            groups: list[ast.expr] = []
            for keyword in call.keywords:
                if keyword.arg == "group":
                    groups.append(keyword.value)
                elif keyword.arg is None and self._is_literal_options(keyword.value):
                    groups.extend(self._literal_options("group", keyword.value))
                elif keyword.arg is None:
                    message = (
                        f"{name} takes ** only from a dict literal, or a name bound once to one and only unpacked "
                        f"→ write the options as keywords: {name}(size=1)"
                    )
                    self.add("banned-keyword", message, keyword)
            for group in groups:
                text = group.value if isinstance(group, ast.Constant) else None
                if not _is_numeric(group) and not (isinstance(text, str) and _PLAIN_GROUP.fullmatch(text)):
                    message = f"{name} takes group= as a number or a plain text → map a column: aes(group=...)"
                    self.add("banned-keyword", message, group)

    def _literal_options(self, key: str, options: ast.expr) -> list[ast.expr]:
        """The values `key` has in a dict that `_is_literal_options` admits, and in the dicts that one unpacks."""
        found: list[ast.expr] = []
        pending: list[ast.expr | None] = [options]
        read: set[str] = set()
        while pending:
            item = pending.pop()
            if isinstance(item, ast.Name) and item.id not in read:
                read.add(item.id)
                pending.append(self.module_assignments.get(item.id))
            elif isinstance(item, ast.Dict):
                for name, value in zip(item.keys, item.values, strict=True):
                    if name is None:
                        pending.append(value)
                    elif isinstance(name, ast.Constant) and name.value == key:
                        found.append(value)
        return found

    def _check_params_reads(self) -> None:
        """A statistic reads its `.params` again when the plot is drawn, a formula among them, so the dict is only read
        (`model.params["x"]`), never written, and kept under a name only when every use of the name is such a read."""
        for attribute in self.of(ast.Attribute):
            if attribute.attr != "params" or self._is_value_read(attribute):
                continue
            if not self._is_kept_for(attribute, self._is_value_read):
                message = "'.params' may only be read, one value at a time, as in model.params['x']"
                self.add("banned-attribute", message, attribute)

    def _is_value_read(self, node: ast.Name | ast.Attribute) -> bool:
        """Whether a dict at `node` is read where it stands, and neither written nor handed on."""
        parent = self.parents.get(node)
        if not isinstance(node.ctx, ast.Load):
            return False
        if isinstance(parent, ast.Attribute):
            return parent.attr not in _DICT_WRITERS and isinstance(parent.ctx, ast.Load)
        if isinstance(parent, ast.Subscript):  # as the key, it may come back: `np.s_[fit.params]`
            return parent.value is node and isinstance(parent.ctx, ast.Load)
        if isinstance(parent, ast.Call):
            reader = parent.func
            if not isinstance(reader, ast.Name) or not self._is_builtin(reader.id):
                return False
            return reader.id in _EACH_READERS or (reader.id in _VALUE_READERS and parent.args == [node])
        if isinstance(parent, ast.For | ast.comprehension):
            return parent.iter is node
        if isinstance(parent, ast.Assign):  # `intercept, slope = fit.params`
            return all(isinstance(target, ast.Tuple | ast.List) for target in parent.targets)
        if isinstance(parent, ast.Expr):
            return not self.in_expression
        computed = ast.BinOp | ast.UnaryOp | ast.AugAssign | ast.Compare | ast.FormattedValue | ast.Starred
        return isinstance(parent, computed)

    @cached_property
    def held_parts(self) -> frozenset[str]:
        """The names that hold a mapping, a facet or a statistic's `.params`. They pass because of the places that read
        them in the code, so an expression string may not read one."""
        params = [attribute for attribute in self.of(ast.Attribute) if attribute.attr == "params"]
        return frozenset(filter(None, map(self._kept_name, [*self.mapping_calls, *params])))

    def _check_expression_strings(self) -> None:
        """plotnine's expression arguments: literals the walk can read, each string walked as code (module docstring,
        "Expression strings")."""
        for call in self.of(ast.Call):
            func = call.func
            name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
            if name not in EXPRESSION_CALLS:
                continue
            facets = name in FACET_CALLS  # every argument they take by position is a formula
            arguments: list[ast.expr] = []
            for argument in call.args:
                if isinstance(argument, ast.Starred):
                    self.add("banned-call", f"{name} takes no *arguments", argument)
                else:
                    arguments.append(argument)
            for keyword in call.keywords:
                if keyword.arg is None:
                    # `aes(**mapping)` evaluates strings the walk cannot see (the adversarial pass of 2026-10-25).
                    if isinstance(keyword.value, ast.Dict) and all(key is not None for key in keyword.value.keys):
                        arguments.extend(keyword.value.values)
                    else:
                        self.add("banned-call", f"{name} takes ** only from a dict literal", keyword)
                elif not facets or keyword.arg in FACET_KEYWORDS:
                    arguments.append(keyword.value)
            for argument in arguments:
                self._check_expression_argument(argument, name)

    def _check_expression_argument(self, node: ast.expr, name: str) -> None:
        """One argument plotnine evaluates: a literal (a string walked as code, a number, None), a list or tuple of
        them (`facet_wrap(["a", "b"])`), a call of another expression function (`aes(y=after_stat("count"))`), or a
        name bound once at module level to a string literal (`col = "x"` or `col, row = "x", "y"`, then
        `aes(x=col)`); anything else may carry a string the walk cannot read."""
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str):
                self._check_expression(node.value, name, node)
            return
        if isinstance(node, ast.List | ast.Tuple):
            for item in node.elts:
                self._check_expression_argument(item, name)
            return
        if isinstance(node, ast.Call):
            callee = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            if callee in EXPRESSION_CALLS:
                return  # checked as a call of its own
        if isinstance(node, ast.Name):
            literal = self._module_string(node.id)
            if literal is not None and isinstance(literal.value, str):
                self._check_expression(literal.value, name, literal)
                return
        self.add("banned-call", f"{name} takes its column names as string literals, not as an expression", node)

    def _module_string(self, variable: str) -> ast.Constant | None:
        """The string literal a module-level `variable = "..."` binds, or the item a module-level unpacking
        `variable, other = "...", "..."` hands it, when nothing else binds `variable`."""
        value = self._module_value(variable)
        if value is None:
            value = self._unpacked_module_item(variable)
        return value if isinstance(value, ast.Constant) and isinstance(value.value, str) else None

    def _unpacked_module_item(self, variable: str) -> ast.expr | None:
        """The item a module-level `a, b = x, y` binds to `variable`, when nothing else in the file binds it."""
        return self.unpacked_items.get(variable) if self._bindings(variable) == 1 else None

    @cached_property
    def unpacked_items(self) -> dict[str, ast.expr]:
        """Name → the item a module-level `a, b = x, y` binds to it: one target, a tuple or list of plain names on the
        left, a tuple or list of the same length on the right, and no starred item on either side, so the position
        alone says which item the name gets."""
        found: dict[str, ast.expr] = {}
        for statement in self.tree.body:
            if not isinstance(statement, ast.Assign) or len(statement.targets) != 1:
                continue
            names, items = statement.targets[0], statement.value
            if not isinstance(names, ast.Tuple | ast.List) or not isinstance(items, ast.Tuple | ast.List):
                continue
            if len(names.elts) != len(items.elts) or not all(isinstance(name, ast.Name) for name in names.elts):
                continue
            if any(isinstance(item, ast.Starred) for item in items.elts):
                continue
            for name, item in zip(names.elts, items.elts, strict=True):
                found[cast(ast.Name, name).id] = item
        return found

    def _module_value(self, variable: str, read: Callable[[ast.Name], bool] | None = None) -> ast.expr | None:
        """The value a module-level `variable = value` binds, when nothing else in the file binds `variable`; with
        `read`, only when every read of the name passes it too (a list or a dict nothing can change after the check).
        """
        if self._bindings(variable) != 1 or variable not in self.module_assignments:
            return None
        if (variable, read) not in self.module_values:
            unchanged = read is None or all(read(name) for name in self.loads.get(variable, []))
            self.module_values[variable, read] = self.module_assignments[variable] if unchanged else None
        return self.module_values[variable, read]

    @cached_property
    def module_assignments(self) -> dict[str, ast.expr | None]:
        """Name → the value of its module-level `name = value` or `name: T = value`."""
        found: dict[str, ast.expr | None] = {}
        for statement in self.tree.body:
            target = _single_name_target(statement)
            if isinstance(statement, ast.Assign | ast.AnnAssign) and target is not None:
                found[target.id] = statement.value
        return found

    @cached_property
    def loads(self) -> dict[str, list[ast.Name]]:
        """Name → the places that read it."""
        found: defaultdict[str, list[ast.Name]] = defaultdict(list)
        for name in self.of(ast.Name):
            if isinstance(name.ctx, ast.Load):
                found[name.id].append(name)
        return dict(found)

    def _bindings(self, variable: str) -> int:
        """How many places bind `variable` (`_binding_nodes`)."""
        return len(self._binding_nodes(variable))

    def _binding_nodes(self, variable: str) -> list[ast.AST]:
        """The places that bind `variable`: a store or a deletion of the name, a parameter, an import, a function or
        class name, an exception or `match` capture, a type parameter. A `case x:` would rebind a name the walk
        checked as a literal (`match "open('x')": case COLUMN: ...`), so every kind counts."""
        return self.binding_places.get(variable, [])

    @cached_property
    def binding_places(self) -> dict[str, list[ast.AST]]:
        """`_binding_nodes` of every name the file binds, collected once: the rules ask for a name at each of its uses."""
        found: defaultdict[str, list[ast.AST]] = defaultdict(list)
        for name in self.of(ast.Name):
            if not isinstance(name.ctx, ast.Load):
                found[name.id].append(name)
        for parameter in self.of(ast.arg):
            found[parameter.arg].append(parameter)
        imports: list[ast.Import | ast.ImportFrom] = [*self.of(ast.Import), *self.of(ast.ImportFrom)]
        for statement in imports:
            for alias in statement.names:
                found[alias.asname or alias.name.split(".")[0]].append(alias)
        named: list[ast.AST] = [
            *self.of(ast.FunctionDef),
            *self.of(ast.AsyncFunctionDef),
            *self.of(ast.ClassDef),
            *self.of(ast.ExceptHandler),
            *self.of(ast.MatchAs),
            *self.of(ast.MatchStar),
            *self.of(ast.TypeVar),
            *self.of(ast.ParamSpec),
            *self.of(ast.TypeVarTuple),
        ]
        for node in named:
            if (bound := getattr(node, "name", None)) is not None:
                found[bound].append(node)
        for mapping in self.of(ast.MatchMapping):
            if mapping.rest is not None:
                found[mapping.rest].append(mapping)
        return dict(found)

    def _check_expression(self, text: str, call_name: str, node: ast.Constant) -> None:
        """One expression string: every parsable term walked with this profile's name, attribute, call, save and
        buffer-writer rules. A bare identifier and a text that does not parse are column names plotnine looks up. A
        literal that several calls share through a constant is parsed once per kind of call."""
        if (node, call_name) in self.read_expressions or len(text) > MAX_STRING_CHARS:
            return  # a longer literal is a finding whatever it holds (`_check_strings`)
        self.read_expressions.add((node, call_name))
        if call_name not in FACET_CALLS and _OLD_STATISTIC.search(text):
            message = "the old spelling of a statistic → write after_stat('count'), with the name of the statistic"
            self.add("banned-call", f"in the {call_name} expression: {message}", node)
            return
        found: dict[tuple[str, str], None] = {}
        held: set[str] = set()
        for term in _formula_terms(text) if call_name in FACET_CALLS else [text.strip()]:
            if term.isidentifier() or term in ("", "."):
                held.update(self.held_transforms & {term})
                continue
            try:
                expression = ast.parse(term, mode="eval").body
            except SyntaxError, ValueError:
                continue  # plotnine can only evaluate what compiles: this is a column name such as "True Label"
            inner = _Scan(ast.Module(body=[ast.Expr(expression)], type_ignores=[]))
            inner.library = self.library
            inner.in_expression = True
            inner.column_functions = frozenset(name for name in COLUMN_FUNCTIONS if not self._binding_nodes(name))
            inner.spelled_names = self.spelled_names
            inner.layer_names = self.layer_names
            inner.aliases = self.aliases
            inner.import_paths = self.import_paths
            inner.import_bindings = self.import_bindings
            inner.allowed_imports = self.allowed_imports
            inner.library_imports = self.library_imports
            inner.library_bans = self.library_bans
            inner.os_names = self.os_names
            inner._check_os_use()
            inner._check_names()
            inner._check_attributes()
            inner._check_attribute_surface()
            inner._check_calls()
            inner._check_keywords()
            inner._check_buffer_writers()
            inner._check_statements()
            inner._check_strings()
            inner._check_save(None)
            inner._check_save_names()  # `aes(x="(lambda g: g(p, 'x.pdf'))(ggsave)")` reaches the plot's namespace
            inner._check_expression_names()
            inner._check_params_reads()
            found.update(dict.fromkeys((finding.rule, finding.message) for finding in inner.findings))
            held.update(self.held_transforms & inner.loads.keys())
            for name in sorted(self.held_parts & inner.loads.keys()):
                found["banned-call", f"'{name}' is a part of the plot → give a column another name"] = None
        for name in sorted(held):
            found["banned-call", f"'{name}' is a function of the code → give a column another name"] = None
        for rule, message in found:
            self.add(rule, f"in the {call_name} expression: {message}", node)

    # -- pygal and lets-plot -------------------------------------------------------------

    def _check_pygal_config(self) -> None:
        """pygal's `css`, `js` and `defs` options as keywords, `**` arguments and attributes (module docstring,
        "pygal's config")."""
        for keyword in self.of(ast.keyword):
            if keyword.arg in PYGAL_CONFIG_KEYS:
                self._check_pygal_option(keyword.arg, keyword.value, keyword)
            elif keyword.arg is None:
                self._check_pygal_options(keyword)
        for attribute in self.of(ast.Attribute):
            if attribute.attr not in PYGAL_CONFIG_KEYS:
                continue
            parent = self.parents.get(attribute)
            if attribute.attr == "defs":
                self.add("banned-attribute", "'.defs' is not allowed: it is raw SVG markup", attribute)
            elif (
                isinstance(attribute.ctx, ast.Store)
                and isinstance(parent, ast.Assign)
                and len(parent.targets) == 1
                and parent.targets[0] is attribute
            ):
                self._check_pygal_option(attribute.attr, parent.value, parent)
            else:
                # `chart.css += [...]`, `chart.css.append(...)`, `chart.css[0] = ...` or `x = chart.css`: the list
                # would change after the check.
                message = f"'.{attribute.attr}' may only be assigned a whole list, as in .{attribute.attr} = [...]"
                self.add("banned-attribute", message, attribute)

    def _check_pygal_option(self, key: str, value: ast.expr, node: ast.AST) -> None:
        """One `css`, `js` or `defs` value: `defs` never, `js` an empty list, `css` a list of `inline:` texts and
        pygal's own stylesheets, which the URL rule then lets pass."""
        if key == "defs":
            self.add("banned-keyword", "the keyword 'defs=' is not allowed: it is raw SVG markup", node)
            return
        if isinstance(value, ast.Name):
            value = self._module_value(value.id, self._is_option_read) or value
        if not isinstance(value, ast.List | ast.Tuple):
            self.add("banned-keyword", f"{key}= takes a list literal, or a name bound once to one", node)
            return
        if key == "js":
            if value.elts:
                self.add("banned-keyword", "js= takes only [] (an entry is a script file read or fetched)", node)
            return
        for item in value.elts:
            if isinstance(item, ast.Name):
                item = self._module_value(item.id) or item
            if isinstance(item, ast.Constant) and item.value in PYGAL_PACKAGE_CSS:
                self.url_exempt.add(item)
            elif not _is_inline_css(item):
                message = "css= takes only 'inline:...' texts and pygal's own file://style.css, graph.css and base.css"
                self.add("banned-keyword", message, node)

    def _is_option_read(self, name: ast.Name) -> bool:
        """`name` is read only where the config rule checks it: as a `css=` or `js=` value, or assigned to `.css` or
        `.js`."""
        parent = self.parents.get(name)
        if isinstance(parent, ast.keyword):
            return parent.arg in ("css", "js")
        return (
            isinstance(parent, ast.Assign)
            and parent.value is name
            and len(parent.targets) == 1
            and isinstance(parent.targets[0], ast.Attribute)
            and parent.targets[0].attr in ("css", "js")
        )

    def _check_pygal_options(self, keyword: ast.keyword) -> None:
        """A `**` argument: a dict literal with string keys, or a name bound once at module level to one and used only
        as `**name`, whose `css`, `js` and `defs` keys are checked like keywords."""
        value = keyword.value
        if isinstance(value, ast.Name):
            if value.id not in self.pygal_options:
                bound = self._module_value(value.id, self._is_unpacked)
                self.pygal_options[value.id] = self._read_pygal_options(bound)
            readable = self.pygal_options[value.id]
        else:
            readable = self._read_pygal_options(value)
        if not readable:
            message = "** takes only a dict literal with string keys, or a name bound once to one and only unpacked"
            self.add("banned-keyword", message, keyword)

    def _read_pygal_options(self, value: ast.expr | None) -> bool:
        """Checks the options of a dict literal; False when `value` is no such dict or a key of it is no string."""
        if not isinstance(value, ast.Dict):
            return False
        if not all(isinstance(key, ast.Constant) and isinstance(key.value, str) for key in value.keys):
            return False
        for key, item in zip(value.keys, value.values, strict=True):
            if isinstance(key, ast.Constant) and key.value in PYGAL_CONFIG_KEYS:
                self._check_pygal_option(key.value, item, key)
        return True

    def _is_unpacked(self, name: ast.Name) -> bool:
        parent = self.parents.get(name)
        return isinstance(parent, ast.keyword) and parent.arg is None

    def _check_pygal_methods(self) -> None:
        """A chart calls its own methods while it draws: it hands them the elements of the page, or saves what they
        return. A file assigns only those that get neither (`PYGAL_PRIVATE_SETTINGS`)."""
        for attribute in self.of(ast.Attribute):
            private = attribute.attr.startswith("_") and attribute.attr not in PYGAL_PRIVATE_SETTINGS
            if not isinstance(attribute.ctx, ast.Load) and (private or attribute.attr == "render"):
                message = f"'.{attribute.attr}' is pygal's own and not assigned{_PYGAL_DRAWING}"
                self.add("banned-attribute", message, attribute)

    def _check_pygal_marks(self) -> None:
        """The dict of a value that pygal writes as attributes of its mark (`PYGAL_MARK_ATTRIBUTES`) is a literal, where
        the value gets it or under a name that is bound once and used for nothing else, and it isn't read back: so it
        stays the one the walk read. Any other value is refused, since an exported file draws its page without the
        render sandbox's check of it (`harness.guard_pygal_page`)."""
        read: set[tuple[str, str]] = set()
        for value, entry in self.mark_values:
            for item in _branches(value):
                name = item.id if isinstance(item, ast.Name) else ""
                if (entry, name) in read:
                    continue  # the other uses of a name show the same dict
                kept = self._kept_value(name, self._is_mark) if name else None
                if kept is not None:
                    read.add((entry, name))
                for mark in [item] if kept is None else _branches(kept):
                    self._check_mark(mark, entry)
        for node, key in self._item_reads():
            for entry in self._mark_entries(key):
                message = (
                    f"the '{entry}' of a value is not read back, since it could be changed there → build its dict "
                    f"first; give a data column of that name another one"
                )
                self.add("banned-keyword", message, node)

    def _check_mark(self, mark: ast.expr, entry: str) -> None:
        """One value of an entry: a constant (`None`, the text of a link) or a dict of the mark's own attributes, whose
        link is a text in place."""
        if isinstance(mark, ast.Constant):
            return
        if not isinstance(mark, ast.Dict) or None in mark.keys:  # a `**` copies a dict the walk may not know
            example = '{"r": 3}' if entry == "node" else '{"href": "#"}'
            message = (
                f'the dict of a mark is written in place → "{entry}": {example}, or a name bound once to it and used '
                "only there; give a data column of that name another one"
            )
            self.add("banned-keyword", message, mark)
            return
        allowed = PYGAL_MARK_ATTRIBUTES[entry]
        for key, value in zip(mark.keys, mark.values, strict=True):
            if not (isinstance(key, ast.Constant) and key.value in allowed):
                message = f"a key of '{entry}' is an attribute of the mark → one of {', '.join(sorted(allowed))}"
                self.add("banned-keyword", message, key)
            elif key.value == "href" and not isinstance(value, ast.Constant):
                self.add("banned-keyword", 'the link of a mark is a text in place → "href": "#"', value)

    @cached_property
    def mark_values(self) -> list[tuple[ast.expr, str]]:
        """What the code gives an entry of `PYGAL_MARK_ATTRIBUTES`, with the entry: in a dict literal, as a keyword
        (`dict(node=...)`), and as an item that is stored. An item that is no single target of an assignment stands for
        itself, a value the walk can't read."""
        found: list[tuple[ast.expr, str]] = []
        for literal in self.of(ast.Dict):
            for key, value in zip(literal.keys, literal.values, strict=True):
                found.extend((value, entry) for entry in self._mark_entries(key))
        for subscript in self.of(ast.Subscript):
            if isinstance(subscript.ctx, ast.Store):
                parent = self.parents.get(subscript)
                plain = isinstance(parent, ast.Assign) and len(parent.targets) == 1
                stored = cast(ast.Assign, parent).value if plain else subscript
                found.extend((stored, entry) for entry in self._mark_entries(subscript.slice))
        found.extend((k.value, k.arg) for k in self.of(ast.keyword) if k.arg in PYGAL_MARK_ATTRIBUTES)
        return found

    def _mark_entries(self, key: ast.expr | None) -> list[str]:
        """The entries of `PYGAL_MARK_ATTRIBUTES` that a key may name: a text, or a name bound once to one."""
        texts = [self._module_string(k.id) if isinstance(k, ast.Name) else k for k in _branches(key)]
        names = [text.value for text in texts if isinstance(text, ast.Constant)]
        return [name for name in names if isinstance(name, str) and name in PYGAL_MARK_ATTRIBUTES]

    def _item_reads(self) -> Iterator[tuple[ast.expr, ast.expr]]:
        """The places that read an item (`value[key]`, `value.get(key)`), each with its key."""
        for subscript in self.of(ast.Subscript):
            if isinstance(subscript.ctx, ast.Load):
                yield subscript, subscript.slice
        for call in self.of(ast.Call):
            if call.args and getattr(call.func, "attr", "") in ("get", "pop", "setdefault"):
                yield call, call.args[0]

    def _is_mark(self, name: ast.Name) -> bool:
        """Whether a name stands where an entry of `PYGAL_MARK_ATTRIBUTES` gets its value."""
        return self._branch_parent(name)[0] in self.marks

    @cached_property
    def marks(self) -> frozenset[ast.AST]:
        return frozenset(value for value, _ in self.mark_values)

    def _check_bokeh_tooltips(self) -> None:
        """bokeh's `tooltips`, which BokehJS parses as HTML, a string template and each pair's value alike (module
        docstring, "bokeh"): every text it can take is read and passes `_template_problem`. A `tooltips=` keyword, a
        `"tooltips"` dict key and a `.tooltips` store are checked; any other use of `.tooltips` is refused, since
        `hover.tooltips.append(...)` would change a list after the check."""
        values: list[tuple[ast.AST, ast.expr]] = [
            (keyword, keyword.value) for keyword in self.of(ast.keyword) if keyword.arg == "tooltips"
        ]
        values.extend(
            (key, value)
            for literal in self.of(ast.Dict)
            for key, value in zip(literal.keys, literal.values, strict=True)
            if isinstance(key, ast.Constant) and key.value == "tooltips"
        )
        stores: list[tuple[ast.stmt, ast.expr, ast.expr]] = [
            *((assign, target, assign.value) for assign in self.of(ast.Assign) for target in assign.targets),
            *((assign, assign.target, assign.value) for assign in self.of(ast.AugAssign)),
        ]
        for statement, target, stored in stores:
            if isinstance(target, ast.Attribute) and target.attr == "tooltips":
                values.append((statement, stored))
        for attribute in self.of(ast.Attribute):
            if attribute.attr == "tooltips" and not isinstance(attribute.ctx, ast.Store):
                message = "'.tooltips' may only be assigned; build the whole list first and assign it once"
                self.add("banned-attribute", message, attribute)
        for node, value in values:
            if isinstance(value, ast.Name):
                if value.id not in self.tooltip_problems:
                    self.tooltip_problems[value.id] = self._tooltips_problem(value)
                problem = self.tooltip_problems[value.id]
            else:
                problem = self._tooltips_problem(value)
            if problem is not None:
                self.add("banned-keyword", f"tooltips: {problem}", node)

    def _tooltips_problem(self, value: ast.expr) -> str | None:
        """Why a `tooltips` value is refused, or None: None, a list or tuple of `(label, value)` pairs, or one
        template string, directly or through a module-level name bound once (a list only when every read of the name
        is a tooltips value). A label is text, which BokehJS never parses; a value is HTML."""
        unreadable = "each value must be a literal or an f-string over module constants and numbers with a numeric spec"
        if _is_none(value):
            return None
        if isinstance(value, ast.Name):
            bound = self._module_value(value.id)
            if isinstance(bound, ast.List):
                bound = self._module_value(value.id, read=self._is_tooltips_value)
            if bound is None:
                return "a name must be bound once at module level and only read as a tooltips value"
            value = bound
        if isinstance(value, ast.List | ast.Tuple):
            pairs = value.elts
            if not all(isinstance(pair, ast.Tuple) and len(pair.elts) == 2 for pair in pairs):
                return "a list takes (label, value) pairs"
            entries = [pair.elts[1] for pair in pairs if isinstance(pair, ast.Tuple)]
        else:
            entries = [value]
        for entry in entries:
            self.read_templates.add(entry)
            texts = self._tooltip_texts(entry)
            if texts is None:
                return unreadable
            for text in texts:
                problem = _template_problem(text)
                if problem is not None:
                    return problem
        return None

    def _is_tooltips_value(self, name: ast.Name) -> bool:
        """`name` is read as a whole tooltips value: a `tooltips=` keyword, a `"tooltips"` dict value, or the value
        stored into `.tooltips`."""
        parent = self.parents.get(name)
        if isinstance(parent, ast.keyword):
            return parent.arg == "tooltips"
        if isinstance(parent, ast.Dict):
            return any(
                value is name and isinstance(key, ast.Constant) and key.value == "tooltips"
                for key, value in zip(parent.keys, parent.values, strict=True)
            )
        if isinstance(parent, ast.Assign) and parent.value is name:
            return all(isinstance(target, ast.Attribute) and target.attr == "tooltips" for target in parent.targets)
        return False

    def _tooltip_texts(self, node: ast.expr, depth: int = 0) -> list[str] | None:
        """Every text a tooltip string can take, or None when the validator cannot read it: a literal; a name bound
        once at module level to one, or to a theme conditional of two; an f-string over such names and over numbers
        formatted with a numeric spec (`f"{ucl:.3f}"`, which stands as `0`). At most `MAX_TEMPLATE_VARIANTS` texts, and
        together no longer than a whole file may be."""
        if depth > MAX_TEMPLATE_DEPTH:
            return None
        if _is_text(node) and isinstance(node, ast.Constant):
            return [str(node.value)]
        if isinstance(node, ast.Name):
            if (node.id, depth) not in self.tooltip_texts:
                bound = self._module_value(node.id)
                texts = None if bound is None else self._tooltip_texts(bound, depth + 1)
                self.tooltip_texts[node.id, depth] = texts
            return self.tooltip_texts[node.id, depth]
        if isinstance(node, ast.IfExp):
            body = self._tooltip_texts(node.body, depth + 1)
            orelse = self._tooltip_texts(node.orelse, depth + 1)
            return None if body is None or orelse is None else [*body, *orelse]
        if not isinstance(node, ast.JoinedStr):
            return None
        texts = [""]
        for part in node.values:
            options: list[str] | None
            if isinstance(part, ast.Constant):
                options = [str(part.value)]
            elif not isinstance(part, ast.FormattedValue) or part.conversion != -1:
                return None  # `!r` would quote a value, and a quote could close an attribute
            elif part.format_spec is None:
                options = self._tooltip_texts(part.value, depth + 1)
            else:
                options = ["0"] if _is_numeric_spec(part.format_spec) else None
            if options is None:
                return None
            texts = [text + option for text in texts for option in options]
            if len(texts) > MAX_TEMPLATE_VARIANTS or sum(map(len, texts)) > MAX_CODE_CHARS:
                return None
        return texts

    def _check_bokeh_markup(self) -> None:
        """Every bokeh string or f-string that holds markup, `{safe}` or one of MathJax's HTML commands (`\\href`,
        `\\style`) passes `_template_problem` and holds no such command. A courtesy to the adapter, not the barrier:
        `" < ".strip()`, `chr(60)` or `"%c" % 60` spell a `<` no literal shows, so the renderer checks the figure the
        code wrote before the page draws it (`render.mjs`, `figureMarkupProblem`). An f-string's values stand as `x`,
        which no allowed tag spells with its neighbours."""
        nodes: list[ast.Constant | ast.JoinedStr] = [*self.of(ast.Constant), *self.of(ast.JoinedStr)]
        for node in nodes:
            if node in self.read_templates or isinstance(self.parents.get(node), ast.JoinedStr | ast.FormattedValue):
                continue  # a tooltip string read with its values, or a piece of an f-string, which is read whole
            if isinstance(node, ast.JoinedStr):
                text = "".join(str(part.value) if isinstance(part, ast.Constant) else "x" for part in node.values)
            elif isinstance(node.value, str):
                text = node.value
            else:
                continue
            if _MATHJAX_HTML.search(text):
                self.add(
                    "banned-keyword", "MathJax's \\href, \\style, \\class, \\cssId and \\data are not allowed", node
                )
                continue
            if not _MARKUP_OPEN.search(text) and not _BOKEH_SAFE.search(text):
                continue
            problem = _template_problem(text)
            if problem is not None:
                self.add("banned-keyword", problem, node)

    def _check_plotly_links(self) -> None:
        """No plotly string or f-string holds a link (`<a ...>`, an `href`): plotly.js draws one in any text it reads
        as markup, and the exported page follows it wherever the code pointed it; no eligible catalogue file writes one
        (Fable's second review of PB-2a). A courtesy like `_check_bokeh_markup`: the renderer refuses a link the code
        builds at run time (`render.mjs`, `figure UnsafeMarkup`)."""
        nodes: list[ast.Constant | ast.JoinedStr] = [*self.of(ast.Constant), *self.of(ast.JoinedStr)]
        for node in nodes:
            if isinstance(self.parents.get(node), ast.JoinedStr | ast.FormattedValue):
                continue  # a piece of an f-string, which is read whole
            if isinstance(node, ast.JoinedStr):
                text = "".join(str(part.value) if isinstance(part, ast.Constant) else "x" for part in node.values)
            elif isinstance(node.value, str):
                text = node.value
            else:
                continue
            if _LINK_IN_TEXT.search(text):
                self.add(
                    "url-literal", "a link in a text, which the exported page would follow: write plain text", node
                )

    def _check_bokeh_unpacking(self) -> None:
        """A `**` argument in bokeh is a dict literal with string keys, or a name bound once at module level to one
        and read only by `**` (in a call, or in another such dict: `{**base, "text_color": INK}`), so every keyword a
        model gets is a name the rules read: `HoverTool(**{"tool" + "tips": s})` and `opts["tooltips"] = s;
        HoverTool(**opts)` are refused (Fable review of PB-2a). Any dict literal's key in `LIBRARY_KEYWORD_BANS` is
        refused too."""
        own = LIBRARY_KEYWORD_BANS["bokeh"]
        for literal in self.of(ast.Dict):
            for key in literal.keys:
                if isinstance(key, ast.Constant) and key.value in own:
                    self.add("banned-keyword", f"the keyword '{key.value}=' is not allowed", key)
        for keyword in self.of(ast.keyword):
            if keyword.arg is None and not self._is_literal_options(keyword.value):
                message = "** takes a dict literal with string keys, or a name bound once to one and only unpacked"
                self.add("banned-keyword", message, keyword)

    def _is_literal_options(self, value: ast.expr, depth: int = 0) -> bool:
        """`value` is a dict literal whose keys are string literals and whose `**` entries are such dicts, directly or
        through a module-level name bound once and read only by `**` (`_is_unpacked_read`)."""
        if depth > MAX_TEMPLATE_DEPTH:
            return False
        if isinstance(value, ast.Name):
            if (value.id, depth) not in self.literal_options:
                bound = self._module_value(value.id, read=self._is_unpacked_read)
                readable = bound is not None and self._is_literal_options(bound, depth + 1)
                self.literal_options[value.id, depth] = readable
            return self.literal_options[value.id, depth]
        if not isinstance(value, ast.Dict):
            return False
        for key, item in zip(value.keys, value.values, strict=True):
            if key is None:
                if not self._is_literal_options(item, depth + 1):
                    return False
            elif not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
                return False
        return True

    def _is_unpacked_read(self, name: ast.Name) -> bool:
        """`name` is read by `**`: a call's `**name`, or a `**name` entry of a dict literal."""
        parent = self.parents.get(name)
        if isinstance(parent, ast.keyword):
            return parent.arg is None
        return name in self.unpacked_entries

    @cached_property
    def unpacked_entries(self) -> set[ast.expr]:
        """The values of the `**` entries of the file's dict literals."""
        return {
            item
            for literal in self.of(ast.Dict)
            for key, item in zip(literal.keys, literal.values, strict=True)
            if key is None
        }

    def _check_url_contexts(self) -> None:
        """Where the library expects a URL (`URL_CONTEXTS`, plotly's image `source`, and a flat key that names one in
        an update's `args`, `"images[0].source"`), anything but `None` or a bool is a `url-literal`, a string of any
        scheme or of none and a call that builds one (`"".join(...)`) alike; plotly's `geojson` takes a dict literal,
        directly or through a module-level name bound once to one (Fable review of PB-2a)."""
        names = URL_CONTEXTS[self.library]
        found: list[tuple[ast.AST, str, ast.expr]] = [
            (keyword, keyword.arg, keyword.value)
            for keyword in self.of(ast.keyword)
            if keyword.arg is not None and keyword.arg in names
        ]
        for literal in self.of(ast.Dict):
            for key, value in zip(literal.keys, literal.values, strict=True):
                path = _url_path(key)
                if key is not None and path and path[-1] in names:
                    found.append((key, path[-1], value))
        if self.library == "plotly":
            found.extend(self._plotly_image_sources())
        for node, name, value in found:
            if isinstance(value, ast.Constant) and (value.value is None or isinstance(value.value, bool)):
                continue
            bound = self._module_value(value.id) if isinstance(value, ast.Name) else value
            if name == "geojson" and isinstance(bound, ast.Dict):
                continue
            message = f"'{name}' takes a URL, and the plot loads nothing (the sandbox has no network): leave it None"
            self.add("url-literal", message, node)

    def _plotly_image_sources(self) -> list[tuple[ast.AST, str, ast.expr]]:
        """plotly's image `source` values: the keyword of a `PLOTLY_IMAGE_CALLS` call, a store into `.source` on a
        receiver that names `images`, a flat key such as `"images[0].source"`, and every `source` keyword or dict key
        inside an `images` value (`update_layout(images=[dict(source=...)])`). A sankey's `link.source` is data."""
        found: list[tuple[ast.AST, str, ast.expr]] = []
        roots: list[ast.expr] = []
        for keyword in self.of(ast.keyword):
            call = self.parents.get(keyword)
            func = call.func if isinstance(call, ast.Call) else None
            name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else None
            if keyword.arg == "source" and name in PLOTLY_IMAGE_CALLS:
                found.append((keyword, "source", keyword.value))
            elif keyword.arg == "images":
                roots.append(keyword.value)
        for literal in self.of(ast.Dict):
            for key, value in zip(literal.keys, literal.values, strict=True):
                path = _url_path(key)
                if key is None or not path:
                    continue
                if path[-1] == "images":
                    roots.append(value)
                elif path[-1] == "source" and "images" in path[:-1]:
                    found.append((key, "source", value))
        for assign in self.of(ast.Assign):
            for target in assign.targets:
                if isinstance(target, ast.Attribute) and target.attr == "images":
                    roots.append(assign.value)
                elif isinstance(target, ast.Attribute) and target.attr == "source" and _names_images(target.value):
                    found.append((assign, "source", assign.value))
        for root in roots:
            for node in ast.walk(root):
                if isinstance(node, ast.keyword) and node.arg == "source":
                    found.append((node, "source", node.value))
                elif isinstance(node, ast.Dict):
                    found.extend(
                        (key, "source", value)
                        for key, value in zip(node.keys, node.values, strict=True)
                        if isinstance(key, ast.Constant) and key.value == "source"
                    )
        return found

    def _check_letsplot_object(self) -> None:
        """`LetsPlot` only as `LetsPlot.setup_html()` without arguments (module docstring, "lets-plot")."""
        nodes: list[ast.Name | ast.Attribute] = [*self.of(ast.Name), *self.of(ast.Attribute)]
        for node in nodes:
            if not isinstance(node.ctx, ast.Load) or self.resolve(node) != _LETSPLOT_OBJECT:
                continue
            attribute = self.parents.get(node)
            call = self.parents.get(attribute) if attribute is not None else None
            if not (
                isinstance(attribute, ast.Attribute)
                and attribute.value is node
                and attribute.attr == "setup_html"
                and isinstance(call, ast.Call)
                and call.func is attribute
                and not call.args
                and not call.keywords
            ):
                self.add("banned-call", "LetsPlot may only be used as LetsPlot.setup_html(), without arguments", node)

    def _is_builder_format(self, attribute: ast.Attribute) -> bool:
        """`layer_tooltips().line("@x").format("@x", ".1f")`: `.format` called with string literals on a chain of
        builder methods rooted in a call of a lets-plot builder bound only by its `from` import."""
        call = self.parents.get(attribute)
        if not (isinstance(call, ast.Call) and call.func is attribute):
            return False
        if not all(_is_text(argument) for argument in call.args):
            return False
        if not all(keyword.arg in ("field", "format") and _is_text(keyword.value) for keyword in call.keywords):
            return False
        node = attribute.value
        while isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr in LETSPLOT_BUILDER_METHODS:
                node = func.value
                continue
            return isinstance(func, ast.Name) and self._is_builder_name(func.id)
        return False

    def _is_builder_name(self, variable: str) -> bool:
        """`variable` is bound once, by `from lets_plot import layer_tooltips [as variable]` or another builder, and
        no attribute of that name is ever assigned: `lets_plot.layer_tooltips = str` before the import would hand the
        import another callable."""
        if self._bindings(variable) != 1:
            return False
        for node in self.of(ast.ImportFrom):
            for alias in node.names if node.module and not node.level else []:
                if f"{node.module}.{alias.name}" in LETSPLOT_BUILDERS and (alias.asname or alias.name) == variable:
                    stores = self.of(ast.Attribute)
                    return not any(store.attr == alias.name and not isinstance(store.ctx, ast.Load) for store in stores)
        return False

    # -- ADAPTATION ----------------------------------------------------------------------

    def adaptation(self, original_palette: list[str]) -> None:
        self._check_placeholder()
        self._check_rng()
        self._check_literal_data()
        self._check_palette(original_palette)
        self._check_palette_writes()

    def _check_placeholder(self) -> None:
        count = sum(1 for assign in self.of(ast.Assign) if _is_placeholder(assign))
        if count != 1:
            self.add("placeholder-count", f"expected exactly one '{PLACEHOLDER}' statement, found {count}", None)
        for name in self.of(ast.Name):
            if name.id != "load_user_data":
                continue
            call = self.parents.get(name)
            if not (isinstance(call, ast.Call) and call.func is name and _is_placeholder(self.parents.get(call))):
                self.add("placeholder-use", f"'load_user_data' is only allowed in the statement '{PLACEHOLDER}'", name)

    def _check_rng(self) -> None:
        for call in self.of(ast.Call):
            path = self.resolve(call.func)
            if path == _RNG_FACTORY:
                self._check_default_rng(call)
            elif path is not None and (
                path.startswith("numpy.random.") or path == "random" or path.startswith("random.")
            ):
                self.add("rng", f"random data generation '{_snippet(call.func)}' is not allowed", call)
        for attribute in self.of(ast.Attribute):
            if attribute.attr == "rvs":
                self.add("rng", f"random sampling '{_snippet(attribute)}' is not allowed", attribute)

    def _check_default_rng(self, call: ast.Call) -> None:
        """The one allowance: a seeded generator, for jitter only. The check is syntactic: the same methods could
        sample the rows, which the prompt and the repair line forbid, since the plot draws every row it gets."""
        seed = call.args[0] if len(call.args) == 1 and not call.keywords else None
        if not call.args and len(call.keywords) == 1 and call.keywords[0].arg == "seed":
            seed = call.keywords[0].value
        if not (isinstance(seed, ast.Constant) and type(seed.value) is int):
            self.add("rng", "np.random.default_rng must be seeded with an int literal", call)
            return
        if self._is_call_receiver(call, _RNG_ALLOWED_METHODS):
            return
        parent = self.parents.get(call)
        target = _single_name_target(parent) if parent is not None else None
        if target is None:
            message = f"the seeded generator may only be bound to a name or used inline for {_RNG_ALLOWED_TEXT}(...)"
            self.add("rng", message, call)
            return
        name = target.id
        uses = [node for node in self.of(ast.Name) if node.id == name]
        stores = sum(1 for node in uses if not isinstance(node.ctx, ast.Load))
        stores += sum(1 for parameter in self.of(ast.arg) if parameter.arg == name)
        if stores != 1:
            self.add("rng", f"'{name}' must be bound exactly once, to the seeded generator", call)
        for use in uses:
            if isinstance(use.ctx, ast.Load) and not self._is_call_receiver(use, _RNG_ALLOWED_METHODS):
                self.add("rng", f"'{name}' may only be used as {name}{_RNG_ALLOWED_TEXT}(...)", use)

    def _check_literal_data(self) -> None:
        """The ADAPTATION rule; the DATA profile has its own, stricter one (`_check_data_literals`)."""
        for node_type in (ast.List, ast.Tuple, ast.Set):
            for literal in self.by_type[node_type]:
                if isinstance(self.parents.get(literal), ast.List | ast.Tuple | ast.Set):
                    continue  # counted at the outermost container
                count = _numeric_leaves(literal)
                if count > MAX_LITERAL_NUMBERS:
                    message = (
                        f"literal with {count} numeric values; the limit is {MAX_LITERAL_NUMBERS}, data comes from df"
                    )
                    self.add("literal-data", message, literal)

    def _check_palette(self, original_palette: list[str]) -> None:
        original = [_hex(colour) for colour in original_palette]
        extension = [colour for colour in IMPRINT if _hex(colour) not in set(original)]
        statements: list[ast.Assign | ast.AnnAssign] = [*self.of(ast.Assign), *self.of(ast.AnnAssign)]
        statements.sort(key=lambda statement: (statement.lineno, statement.col_offset))
        assigned = 0
        for statement in statements:
            target = _single_name_target(statement)
            if target is None or target.id not in _PALETTE_NAMES:
                continue
            assigned += 1
            if assigned > 1:  # the palette is one literal list, assigned once; a later one would replace it
                self.add("palette-prefix", f"{target.id} is assigned again; keep one literal palette list", statement)
                continue
            value = statement.value
            if not isinstance(value, ast.List | ast.Tuple) or not all(
                isinstance(element, ast.Constant) and isinstance(element.value, str) for element in value.elts
            ):
                self.add("palette-prefix", f"{target.id} must be a list of colour string literals", statement)
                continue
            entries = [
                _hex(element.value)
                for element in value.elts
                if isinstance(element, ast.Constant) and isinstance(element.value, str)
            ]
            if entries[: len(original)] != original:
                message = f"{target.id} must keep the {len(original)} original palette entries in order"
                self.add("palette-prefix", message, statement)
            elif len(entries) > len(original) + len(extension):
                limit = len(original) + len(extension)
                message = f"{target.id} has {len(entries)} entries, more than the {limit} colours the palette has"
                self.add("palette-prefix", message, statement)
            elif entries[len(original) :] != extension[: len(entries) - len(original)]:
                next_positions = ", ".join(extension[:3]) or "none left"
                message = f"{target.id} may only be extended with the next Imprint positions ({next_positions})"
                self.add("palette-prefix", message, statement)

    def _check_palette_writes(self) -> None:
        """The checked literal stays the palette: no later rebinding, item write or list mutator."""
        names = set(_PALETTE_NAMES)
        for assign in self.of(ast.Assign):
            target = _single_name_target(assign)
            if target is not None and isinstance(assign.value, ast.Name) and assign.value.id in _PALETTE_NAMES:
                names.add(target.id)  # `colors = IMPRINT` shares the list
        for name in self.of(ast.Name):
            if name.id not in names:
                continue
            parent = self.parents.get(name)
            if isinstance(name.ctx, ast.Store | ast.Del):
                if isinstance(name.ctx, ast.Store) and parent is not None and _single_name_target(parent) is name:
                    continue  # a plain assignment: `_check_palette` checks its value, or it binds an alias
                self.add("palette-prefix", f"'{name.id}' holds the palette and may only be assigned plainly", name)
            elif isinstance(parent, ast.Subscript) and parent.value is name and not isinstance(parent.ctx, ast.Load):
                self.add("palette-prefix", f"items of '{name.id}' may not be assigned or deleted", name)
            elif isinstance(parent, ast.Attribute) and parent.value is name and parent.attr in _LIST_MUTATORS:
                self.add("palette-prefix", f"'{name.id}.{parent.attr}' would change the palette", name)
