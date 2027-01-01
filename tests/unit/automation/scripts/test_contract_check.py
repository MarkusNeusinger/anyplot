"""automation/scripts/contract_check.py: the static contract of an implementation file, record-only.

The sources here never come from `plots/` at test time. The catalogue changes
every night, so a test that reads it would pin counts that a regeneration
moves. The base rules use synthetic sources; the library mandates use
excerpts of real files pasted in, each with the commit and pull request it
comes from, so a pattern is tested against the spellings the generator writes.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from automation.scripts import contract_check, regen_gate
from automation.scripts.contract_check import (
    ADVISORY,
    BASE_REASONS,
    DATA_BLOCK_QUOTES,
    MANDATES,
    PALETTE_HEXES,
    RETIRED_RAMP_STOPS,
    RULES,
    TEXT_SIZES,
    build_record,
    check,
    drawing_functions,
    notice_line,
    reason,
    retired_ramp_tokens,
    selfcheck_lines,
    small_text,
    spec_shape,
    strip_comments,
    strip_header,
    summary_line,
    tile_source_verdict,
    unused_names,
    violations,
)
from core import palette
from core.constants import LIBRARY_LANGUAGES


SCRIPT = Path(contract_check.__file__)
ROOT = SCRIPT.parents[2]
SPEC = "scatter-basic"

PYTHON = '''""" anyplot.ai
scatter-basic: Basic Scatter Plot
Library: matplotlib 3.11.0 | Python 3.14.9
Quality: pending | Created: 2026-11-10
"""

import os

import matplotlib.pyplot as plt

THEME = os.getenv("ANYPLOT_THEME", "light")
fig, ax = plt.subplots()
ax.scatter([1, 2], [3, 4], color="#009E73")
ax.set_title("scatter-basic · python · matplotlib · anyplot.ai")
fig.savefig(f"plot-{THEME}.png", dpi=200)
'''

R = """#' anyplot.ai
#' scatter-basic: Basic Scatter Plot
#' Library: ggplot2 4.0.1 | R 4.5.2
#' Quality: pending | Created: 2026-11-10

library(ggplot2)
THEME <- Sys.getenv("ANYPLOT_THEME", "light")
p <- ggplot(df, aes(x, y)) + geom_point(colour = "#009E73") +
  labs(title = "scatter-basic · r · ggplot2 · anyplot.ai")
ggsave(sprintf("plot-%s.png", THEME), p, width = 16, height = 9, dpi = 200)
"""

JULIA = """# anyplot.ai
# scatter-basic: Basic Scatter Plot
# Library: makie 0.22.10 | Julia 1.12.1
# Quality: pending | Created: 2026-11-10

using CairoMakie
THEME = get(ENV, "ANYPLOT_THEME", "light")
fig = Figure()
ax = Axis(fig[1, 1], title = "scatter-basic · julia · makie · anyplot.ai")
scatter!(ax, x, y, color = "#009E73")
save("plot-$(THEME).png", fig)
"""

JAVASCRIPT = """// anyplot.ai
// scatter-basic: Basic Scatter Plot
// Library: d3 7.9.0 | JavaScript
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const SPEC_ID = "scatter-basic";
svg.append("text").text(`${SPEC_ID} · javascript · d3 · anyplot.ai`).attr("fill", t.ink);
const ramp = d3.interpolateRgb("#009E73", "#4467A3");
svg.append("rect").attr("fill", ramp(0.5));
"""

CLEAN = {
    "python": (PYTHON, "matplotlib"),
    "r": (R, "ggplot2"),
    "julia": (JULIA, "makie"),
    "javascript": (JAVASCRIPT, "d3"),
}


def _check(language: str, source: str, library: str | None = None) -> list[str]:
    return violations(source, spec_id=SPEC, language=language, library=library or CLEAN[language][1])


@pytest.mark.parametrize("language", sorted(CLEAN))
def test_a_compliant_file_breaks_no_rule(language):
    assert _check(language, CLEAN[language][0]) == []


@pytest.mark.parametrize(
    ("language", "old", "new", "rules"),
    [
        # title: the tail without the language segment, a capitalised language, another site, no spec id
        ("python", "scatter-basic · python · matplotlib", "scatter-basic · matplotlib", ["title"]),
        ("python", "· python ·", "· Python ·", ["title"]),
        ("r", 'anyplot.ai")', 'pyplots.ai")', ["title"]),
        ("julia", "scatter-basic · julia", "Basic Scatter · julia", ["title"]),
        ("javascript", 'const SPEC_ID = "scatter-basic";', 'const SPEC_ID = "x";', ["title"]),
        # theme: the file never names it
        ("python", 'os.getenv("ANYPLOT_THEME", "light")', '"light"', ["theme"]),
        ("r", 'Sys.getenv("ANYPLOT_THEME", "light")', '"light"', ["theme"]),
        ("julia", 'get(ENV, "ANYPLOT_THEME", "light")', '"light"', ["theme"]),
        ("javascript", "window.ANYPLOT_TOKENS", "{ ink: '#1A1A17' }", ["theme"]),
        # save: a fixed name, a hard-coded theme, or a legacy name beside the themed one
        ("python", 'f"plot-{THEME}.png"', '"output.png"', ["save"]),
        ("python", 'f"plot-{THEME}.png"', '"plot-light.png"', ["save"]),
        ("python", "fig.savefig(f", 'fig.savefig("plot.png")\nfig.savefig(f', ["save"]),
        ("python", "fig.savefig(f", 'fig.write_html("plot.html")\nfig.savefig(f', ["save"]),
        ("python", "fig.savefig(f", "fig.savefig('./plot.svg')\nfig.savefig(f", ["save"]),
        ("r", 'sprintf("plot-%s.png", THEME)', '"plot.png"', ["save"]),
        ("julia", '"plot-$(THEME).png"', '"plot-light.png"', ["save"]),
        # legacy brand colours, in any case and with an alpha suffix; they are outside the palette too
        ("python", '"#009E73"', '"#306998"', ["legacy-colour", "palette"]),
        ("r", '"#009E73"', '"#ffd43b"', ["legacy-colour", "palette"]),
        ("javascript", '"#009E73", "#4467A3"', '"#9418DB", "#4467A3"', ["legacy-colour", "palette"]),
        ("python", '"#009E73"', '"#30699880"', ["legacy-colour"]),
        # a stop of a replaced continuous ramp, in any case and with an alpha suffix; it is outside the palette too
        ("python", '"#009E73"', '"#002850"', ["retired-ramp", "palette"]),
        ("r", '"#009E73"', '"#00573d"', ["retired-ramp", "palette"]),
        ("javascript", '"#009E73", "#4467A3"', '"#007755", "#4467A3"', ["retired-ramp", "palette"]),
        ("python", '"#009E73"', '"#007755CC"', ["retired-ramp"]),
        # a named library colormap where a colormap goes: one case per pattern
        ("python", 'color="#009E73"', 'c=[1, 2], cmap="viridis"', ["colormap"]),
        ("python", 'color="#009E73"', 'c=[1, 2], cmap="terrain"', ["colormap"]),
        ("python", 'color="#009E73"', 'coloraxis_colorscale="Viridis"', ["colormap"]),
        ("python", 'color="#009E73"', 'palette="Blues"', ["colormap"]),
        ("python", 'color="#009E73"', 'color=alt.Color("v", scale=alt.Scale(scheme="brownbluegreen"))', ["colormap"]),
        ("python", 'color="#009E73"', 'c=[1, 2], cmap=sns.color_palette("rocket", as_cmap=True)', ["colormap"]),
        ("python", 'color="#009E73"', 'c=[1, 2], cmap=plt.get_cmap("magma")', ["colormap"]),
        ("python", 'color="#009E73"', 'c=[1, 2], cmap=matplotlib.colormaps["RdBu"]', ["colormap"]),
        ("python", 'color="#009E73"', "c=[1, 2], cmap=plt.cm.Blues_r", ["colormap"]),
        ("python", 'color="#009E73"', "c=mpl_cm.viridis(0.5)", ["colormap"]),
        ("python", 'color="#009E73"', "color=z) + scale_fill_distiller(", ["colormap"]),
        ("python", 'color="#009E73"', "color=Viridis256[10]", ["colormap"]),
        ("python", 'color="#009E73"', "color=bokeh.palettes.Spectral11[0]", ["colormap"]),
        ("r", 'geom_point(colour = "#009E73")', "geom_point() + scale_colour_viridis_c()", ["colormap"]),
        ("r", 'geom_point(colour = "#009E73")', "geom_point(colour = rainbow(5)[1])", ["colormap"]),
        ("r", 'geom_point(colour = "#009E73")', 'geom_point(colour = brewer.pal(9, "Blues")[5])', ["colormap"]),
        ("r", 'geom_point(colour = "#009E73")', "geom_point(colour = viridis::viridis(5)[1])", ["colormap"]),
        ("julia", 'color = "#009E73"', "color = z, colormap = :viridis", ["colormap"]),
        ("julia", 'color = "#009E73"', 'color = z, colormap = "plasma"', ["colormap"]),
        ("julia", 'color = "#009E73"', "color = z, colormap = cgrad(:RdBu, 5)", ["colormap"]),
        ("javascript", 'd3.interpolateRgb("#009E73", "#4467A3")', "d3.interpolateViridis", ["colormap"]),
        ("javascript", 'd3.interpolateRgb("#009E73", "#4467A3")', "d3.schemeCategory10", ["colormap"]),
        # a colour outside the Imprint palette, its anchors and the theme tokens
        ("python", '"#009E73"', '"#3A3A36"', ["palette"]),
        ("python", '"#009E73"', '"#FFFFFF"', ["palette"]),
        ("r", '"#009E73"', '"#f0d9b5"', ["palette"]),
        ("julia", '"#009E73"', '"#888888"', ["palette"]),
        ("javascript", '"#009E73", "#4467A3"', '"#440154", "#4467A3"', ["palette"]),
    ],
)
def test_a_broken_rule_is_named(language, old, new, rules):
    source = CLEAN[language][0]
    assert old in source
    assert _check(language, source.replace(old, new)) == rules


def test_javascript_is_exempt_from_the_save_rule():
    """The render harness saves, so a snippet names no file."""
    assert "save" not in _check("javascript", JAVASCRIPT)
    assert ".png" not in JAVASCRIPT


@pytest.mark.parametrize(
    ("language", "old", "new"),
    [
        # A data label that happens to be a colormap's name is not a colormap.
        ("python", "[1, 2], [3, 4]", '[1, 2], [3, 4], label="Oranges"'),
        ("python", "[1, 2], [3, 4]", '[1, 2], [3, 4], label="Spectral Type"'),
        ("javascript", "const ramp", 'const label = "Blues and Greens";\nsvg.attr("aria-label", label);\nconst ramp'),
        ("r", 'colour = "#009E73"', "colour = hsv_value"),
        # The save target under a directory, and the other ways to build the name.
        ("python", 'f"plot-{THEME}.png"', 'f"{out_dir}/plot-{THEME}.png"'),
        ("python", 'f"plot-{THEME}.png"', '"plot-%s.png" % THEME'),
        ("python", 'f"plot-{THEME}.png"', '"plot-" + THEME + ".png"'),
        ("python", 'f"plot-{THEME}.png"', '"plot-{}.png".format(THEME)'),
        ("r", 'sprintf("plot-%s.png", THEME)', 'paste0("plot-", THEME, ".png")'),
        ("r", 'sprintf("plot-%s.png", THEME)', 'paste0("output/plot-", THEME, ".png")'),
        ("julia", '"plot-$(THEME).png"', '"plot-$THEME.png"'),
        ("julia", '"plot-$(THEME).png"', '"plot-" * THEME * ".png"'),
        ("julia", '"plot-$(THEME).png"', 'string("plot-", THEME, ".png")'),
        # A title built over two lines of paste0.
        (
            "r",
            'labs(title = "scatter-basic · r · ggplot2 · anyplot.ai")',
            'labs(title = paste0("Revenue · scatter-basic",\n    " · r · ggplot2 · anyplot.ai"))',
        ),
        # A "#" or "//" inside a string is not a comment.
        ("python", '"scatter-basic · python', '"Issue # 42 · scatter-basic · python'),
        ("r", '"scatter-basic · r', '"Run # 7 · scatter-basic · r'),
        ("javascript", "const ramp", 'svg.attr("href", "https://anyplot.ai/scatter-basic");\nconst ramp'),
        # JavaScript may read the theme itself instead of the tokens.
        ("javascript", "window.ANYPLOT_TOKENS", 'tokensFor(window.ANYPLOT_THEME === "dark")'),
        # A commented-out block never counts, whatever its lines start with.
        ("javascript", "const ramp", "/*\nconst old = d3.interpolateViridis;\nconst c = '#440154';\n*/\nconst ramp"),
        ("julia", "fig = Figure()", 'fig = Figure()\n#=\nheatmap!(ax, z, colormap = :viridis, color = "#306998")\n=#'),
        # Comments never count, with or without a space after the marker.
        ("python", "fig, ax = plt.subplots()", 'fig, ax = plt.subplots()\n# old: cmap="viridis", color="#306998"'),
        ("python", 'color="#009E73")', 'color="#009E73")  # was #306998'),
        ("python", 'color="#009E73")', 'color="#009E73")  #was "#3A3A36" and cmap="jet"'),
        ("r", 'colour = "#009E73") +', 'colour = "#009E73") + #was "#306998"'),
        ("julia", 'color = "#009E73")', 'color = "#009E73") #was colormap = :viridis'),
        ("javascript", "const ramp", "// const old = d3.interpolateViridis;\nconst ramp"),
        ("javascript", '"#4467A3");', '"#4467A3"); //was "#440154"'),
        # The Imprint colormaps are built from stops, by any name; every style-guide colour is allowed.
        ("python", 'color="#009E73"', 'c=[1, 2], cmap=LinearSegmentedColormap.from_list("imprint_seq", stops)'),
        ("python", 'color="#009E73"', 'color="#ddcc77", edgecolor="#FAF8F1", mfc="#6b6a63"'),
        # The stops of the per-theme continuous ramps are style-guide colours too.
        ("python", 'color="#009E73"', 'c=[1, 2], cmap=from_list("s", ["#66E2B2", "#024582", "#351E45", "#404C02"])'),
        ("r", 'colour = "#009E73"', 'colour = "#6F7E20"'),
        ("r", 'colour = "#009E73"', 'colour = "#686762"'),
        # An eight-digit hex is a palette colour with alpha, not a custom six-digit one.
        ("python", 'color="#009E73"', 'color="#009E7380"'),
    ],
)
def test_compliant_variants_stay_clean(language, old, new):
    source = CLEAN[language][0]
    assert old in source
    assert _check(language, source.replace(old, new)) == []


def test_the_header_never_satisfies_or_breaks_a_rule():
    """The header names the spec id, so the title rule looks for it in the code only."""
    no_spec_in_code = PYTHON.replace('"scatter-basic · python', '"Basic Scatter · python')
    assert "scatter-basic: Basic Scatter Plot" in no_spec_in_code
    assert _check("python", no_spec_in_code) == ["title"]
    assert _check("python", "# ruff: noqa: F403\n" + no_spec_in_code) == ["title"]  # a comment before the docstring
    legacy_in_header = PYTHON.replace("Quality: pending", "Quality: pending (was #306998)")
    assert _check("python", legacy_in_header) == []


@pytest.mark.parametrize(
    ("language", "source", "first_code_line"),
    [
        ("python", PYTHON, "import os"),
        ("python", "import os\n", "import os"),
        ("python", "'''doc'''\nx = 1\n", "x = 1"),
        ("python", "#!/usr/bin/env python\n# ruff: noqa\n\n" + PYTHON, "import os"),
        ("r", R, "library(ggplot2)"),
        ("julia", JULIA, "using CairoMakie"),
        ("javascript", JAVASCRIPT, "const t = window.ANYPLOT_TOKENS;"),
        ("javascript", "/* anyplot.ai\n * scatter-basic\n */\nconst t = 1;\n", "const t = 1;"),
        ("javascript", "const t = window.ANYPLOT_TOKENS;\n", "const t = window.ANYPLOT_TOKENS;"),
    ],
)
def test_strip_header_stops_at_the_first_line_of_code(language, source, first_code_line):
    assert strip_header(language, source).strip().split("\n")[0] == first_code_line


def test_an_unterminated_docstring_leaves_no_code():
    assert strip_header("python", '""" anyplot.ai\nno end') == ""


@pytest.mark.parametrize(
    ("language", "code", "expected"),
    [
        ("python", 'x = "#009E73"  # green\n# whole line\ny = 1\n', 'x = "#009E73"  \ny = 1'),
        ("python", 'x = "a # b"  #c\n', 'x = "a # b"  '),
        ("python", 'x = (\n    "open', 'x = (\n    "open'),  # does not tokenize: the scanner still runs
        # Only the tokens know that a line inside a triple-quoted string is no comment.
        ("python", 'note = """a\n# not a comment\n"""\ny = 1  # one\n', 'note = """a\n# not a comment\n"""\ny = 1  '),
        ("r", "x <- '#AE3030' # red\n#' doc\n", "x <- '#AE3030' "),
        ("julia", 'x = "#4467A3" #blue\ny = a\' #transpose\n', 'x = "#4467A3" \ny = a\' '),
        ("javascript", 'const u = "https://x"; // link\n/* block\n * more\n */\nconst v = `a // b`;\n', None),
        # A block comment goes whole, whatever its lines start with, and an inline one leaves its line.
        (
            "javascript",
            "const a = 1;\n/*\nconst cmap = d3.interpolateViridis;\n*/\nconst b = 2;\n",
            "const a = 1;\nconst b = 2;",
        ),
        ("javascript", "const a = /* was 3 */ 1;\n", "const a =  1;"),
        ("javascript", 'const accept = "image/*"; const t = 1; // "*/"\n', 'const accept = "image/*"; const t = 1; '),
        ("javascript", "const s = `line // one\n/* two */`; // gone\n", "const s = `line // one\n/* two */`; "),
        ("julia", 'a = 1\n#=\ncolormap = :viridis\n=#\nb = "#= no =#"\n', 'a = 1\nb = "#= no =#"'),
        ("julia", "a = 1 #= inline =# + 2\n", "a = 1  + 2"),
    ],
)
def test_strip_comments_keeps_markers_inside_strings(language, code, expected):
    stripped = strip_comments(language, code)
    if expected is None:
        assert stripped == 'const u = "https://x"; \nconst v = `a // b`;'
    else:
        assert stripped == expected


# --- the palette -----------------------------------------------------------------------------------


def test_the_palette_set_is_core_palette_and_inside_the_style_guide():
    """One list in three places: core/palette.py, the style guide, and this stdlib-only copy."""
    core_colours = {
        *palette.IMPRINT,
        palette.AMBER,
        *palette.RAMP_STOPS,
        palette.neutral_for("light"),
        palette.neutral_for("dark"),
        palette.muted_for("light"),
        palette.muted_for("dark"),
    }
    assert {colour.upper() for colour in core_colours} <= PALETTE_HEXES
    guide = (ROOT / "prompts" / "default-style-guide.md").read_text(encoding="utf-8")
    documented = {value.upper() for value in re.findall(r"#[0-9A-Fa-f]{6}\b", guide)}
    assert PALETTE_HEXES <= documented
    # The style guide names pure black and white only to forbid them.
    assert documented - PALETTE_HEXES == {"#000000", "#FFFFFF"}


def test_the_palette_rule_lists_what_it_found():
    source = PYTHON.replace('color="#009E73"', 'color="#3a3a36", edgecolor="#888888", mfc="#3A3A36"')
    found, details = check(source, spec_id=SPEC, language="python", library="matplotlib")
    assert found == ["palette"]
    assert details == {"palette": ["#3A3A36", "#888888"]}  # upper case, once each, in order of appearance
    many = PYTHON.replace('color="#009E73"', "colors=[" + ", ".join(f'"#0000{i:02X}"' for i in range(1, 12)) + "]")
    assert len(check(many, spec_id=SPEC, language="python", library="matplotlib")[1]["palette"]) == 8


# --- text sizes, unused names, drawing in functions ----------------------------------------------


@pytest.mark.parametrize(
    ("library", "code", "found"),
    [
        ("matplotlib", "ax.text(0, 0, s, fontsize=7)\nax.tick_params(labelsize=6.5)", ["6.5", "7"]),
        ("seaborn", 'sns.set_theme(rc={"xtick.labelsize": 7})', ["7"]),
        ("plotnine", "theme(axis_text=element_text(color=INK, size=6))", ["6"]),
        ("plotnine", 'annotate("text", x=1, y=f(2), label="a", size=7)', ["7"]),
        ("ggplot2", "theme(plot.caption = element_text(size = 7))", ["7"]),
        ("ggplot2", "geom_text(aes(label = n), size = 2.2)", ["2.2"]),
        ("letsplot", "theme(axis_text=element_text(size=8))", ["8"]),
        ("plotly", 'fig.update_layout(font=dict(family="sans", size=8))', ["8"]),
        ("altair", 'alt.Chart(df).mark_text(dx=f(2), size=8)\naxis = {"labelFontSize": 7}', ["7", "8"]),
        ("bokeh", 'p.xaxis.major_label_text_font_size = "26pt"', ["26"]),
        ("pygal", "style = Style(label_font_size=30)", ["30"]),
        ("makie", "ax = Axis(fig[1, 1]; xticklabelsize = 10)", ["10"]),
        ("chartjs", "ticks: { font: { size: 11, weight: 500 } }", ["11"]),
        ("chartjs", 'ctx.font = "600 12px sans-serif";', ["12"]),
        ("d3", 'text.style("font-size", "12px");', ["12"]),
        ("echarts", "axisLabel: { fontSize: 11 }", ["11"]),
        ("highcharts", 'style: { fontSize: "12px" }', ["12"]),
        ("muix", "<text style={{ fontSize: 12 }} fontSize={10}>", ["10", "12"]),
        # Close to the reference, hidden text, and a size the code computes.
        ("matplotlib", "ax.text(0, 0, s, fontsize=7.5)\nax.tick_params(labelsize=0)\nf(fontsize=7 * scale)", []),
        ("matplotlib", "ax.text(0, 0, s, fontsize=6 + 6)\nf(fontsize=6 - shrink)", []),
        ("highcharts", 'style: { fontSize: "13px" }', []),
        ("d3", 'text.style("font-size", 6 + 8);', []),
        # A unit whose size in px the code alone doesn't tell.
        ("d3", 'text.style("font-size", "1rem").style("font-size", "1.2em").style("font-size", "90%");', []),
        ("highcharts", 'style: { fontSize: "11pt" }', []),
        # Marks have sizes too, and another unit in another library.
        ("plotnine", "geom_point(size=2) + geom_line(size=1)", []),
        ("ggplot2", "geom_text(aes(label = n), size = 2.5) + geom_point(size = 1)", []),
        ("matplotlib", 'p.xaxis.major_label_text_font_size = "5pt"', []),
        ("pygal", "style = Style(value_font_size=36, tooltip_font_size=30)", []),
    ],
)
def test_text_set_clearly_below_the_librarys_reference_is_listed(library, code, found):
    assert [item.split(" ")[0] for item in small_text(library, code)] == found


def test_the_text_references_are_the_prompts_tick_label_sizes():
    """Each library is measured against its own size, and no prompt's own example is flagged by the rule."""
    guide = _prose("prompts/default-style-guide.md")
    assert "| Tick labels | 8pt | 10px | bokeh `'34pt'`; pygal `44` |" in guide
    assert "tick labels `~14px`" in guide and "tick labels and legend text 8." in guide and "tick labels 12." in guide
    assert set(TEXT_SIZES) == set(LIBRARY_LANGUAGES)
    references = {library: sizes[0].reference for library, sizes in TEXT_SIZES.items()}
    assert references == {
        **dict.fromkeys(("matplotlib", "seaborn", "plotnine", "ggplot2"), "8pt"),
        **dict.fromkeys(("plotly", "altair", "letsplot"), "10px"),
        **dict.fromkeys(("chartjs", "d3", "echarts", "highcharts", "muix"), "14px"),
        "bokeh": "34pt",
        "pygal": "44",
        "makie": "12px",
    }
    assert "Annotation `size` should be ~2.5–4" in _prose("prompts/library/ggplot2.md")
    for library in TEXT_SIZES:
        prompt = (ROOT / f"prompts/library/{library}.md").read_text(encoding="utf-8")
        assert small_text(library, prompt) == [], library


@pytest.mark.parametrize(
    ("language", "body", "found"),
    [
        ("python", 'INK = "#1A1A17"\nMUTED: str = "#6B6A63"\nax.grid(color=INK)\n', ["MUTED"]),
        ("python", "RATIO = (WIDTH / 2)\n", ["RATIO"]),
        ("r", 'PALETTE <- c("#009E73", "#C475FD")\nBG <- if (light) "#FAF8F1" else "#1A1A17"\n', ["PALETTE", "BG"]),
        ("julia", 'const INK = light ? "#1A1A17" : "#F0EFE8"\nn = 5\nscatter!(ax, 1:n)\n', ["INK"]),
        ("javascript", "const iw = width - 10;\nconst row = { iw: 1 };\nplot(row);\n", []),
        ("javascript", "const iw = width - 10;\nplot(margin.iw);\n", ["iw"]),
        # A read in a string, as a spread, or through an accessor of the name.
        ("python", 'LIMIT = 3\ndf.query("x > @LIMIT")\n', []),
        ("python", 'SIZE = 3\nprint(f"{SIZE}")\n', []),
        ("javascript", "const base = { a: 1 };\nplot({ ...base });\n", []),
        ("r", "FIELDS <- list(pos = 1)\nscale(FIELDS$pos)\n", []),
        # The same word as a field of something else, or as part of a longer name, is no read.
        ("r", "grid <- 1:3\nexpand.grid(a$grid)\n", ["grid"]),
        # A call may draw, so its line stays whatever its name is bound to.
        ("python", "legend = ax.legend(loc=2)\nbar = (\n    fig.colorbar(im)\n)\n", []),
        ("julia", "cb = Colorbar(fig[1, 2], hm)\nl = lines!(ax, x, y)\n", []),
        ("javascript", "const chart = new Chart(ctx, config);\nconst g = svg.append('g');\n", []),
        # So does one inside brackets, in another call, in a container or behind a condition.
        ("python", "legend = (ax.legend())\nlines = list(ax.plot(x, y))\nbars = [\n    ax.bar(x, y),\n]\n", []),
        ("python", "note = ax.text(0, 0, s) if wide else None\n", []),
        ("javascript", 'const labels = [svg.append("text")];\nconst all = { ...draw() };\n', []),
        ("javascript", "const marks = (() => {\n  draw();\n})();\n", []),
        ("r", 'labels <- c(grid::grid.text("A"))\nparts <- list(\n  a = draw()\n)\n', []),
        ("julia", "parts = [lines!(ax, x, y)]\n", []),
        # A JavaScript function runs only when it is called, and a word before a bracket is no call.
        ("javascript", "const dot = (x) => svg.append(x);\n", ["dot"]),
        ("python", "RATIO = 1 if (WIDTH > 2) else (3)\n", ["RATIO"]),
        ("javascript", "const SIZES = {\n  title: 22,\n};\n", ["SIZES"]),
        ("javascript", "const W = 10, H = 20;\nplot(H);\n", ["W"]),
        # The Data block convention asks for a column constant per role, read or not.
        ("python", 'LIMIT = "Threshold"  # role: threshold\n', []),
        ("python", 'SALES = [\n    "A",\n    "B",\n]  # role: value\n', []),
        ("javascript", 'const LIMIT = "Threshold"; // role: threshold\n', []),
        # A name inside another function or a multi-line string is not a top-level name; `_` is nobody's.
        ("python", 'JS = """\nx = 1\n"""\nrun(JS)\n_ = 3\n', []),
        ("javascript", "function f() {\n  const inner = 1;\n}\n", []),
    ],
)
def test_a_name_that_is_bound_and_never_read_is_listed(language, body, found):
    assert unused_names(language, body) == found


def _js_function(head: str, lines: int, call: str = '  svg.append("path");') -> str:
    return head + "\n" + "\n".join([call] * lines) + "\n}\n"


def test_drawing_held_by_named_functions_is_counted_together():
    """CQ-01 measures the drawing inside functions in total, so three helpers count like one builder."""
    long = _js_function("function drawLegend(chart) {", 45)
    assert drawing_functions("d3", long) == ["`drawLegend` 47 lines"]
    parts = _js_function("function a(g) {", 20) + _js_function("const b = (g, { x } = {}) => {", 20)
    assert drawing_functions("highcharts", parts) == ["`a` 22 lines", "`b` 22 lines"]
    wrapped = _js_function("const c = (\n  g,\n  label,\n) => {", 40, "  chart.renderer.rect(0, 0, 1, 1).add();")
    assert drawing_functions("highcharts", wrapped) == ["`c` 45 lines"]
    # Short helpers, and the same lines at the top level or in the library's inline callback.
    assert drawing_functions("d3", _js_function("function addRef(x) {", 12)) == []
    assert drawing_functions("d3", 'svg.append("path");\n' * 60) == []
    inline = "Highcharts.chart('c', {\n  chart: { events: { load: function () {\n" + "    this.renderer.rect();\n" * 60
    assert drawing_functions("highcharts", inline + "  } } },\n});\n") == []


@pytest.mark.parametrize(
    ("library", "source"),
    [
        # What CQ-01 exempts at any length, and a function that computes and draws nothing.
        ("muix", _js_function("export default function Chart() {", 60, "  <rect x={1} />")),
        ("muix", _js_function("function TreeMark(props) {", 60, "  <rect x={1} />")),
        ("muix", _js_function("function layer() {\n  const x = useXScale();", 60, "  <rect x={1} />")),
        ("chartjs", _js_function("const plugin = () => {\n  afterDraw(chart) {", 60, "  ctx.fillRect(0, 0, 1, 1);")),
        (
            "chartjs",
            _js_function("function mark(c) {", 60, "  ctx.fillRect(0, 0, 1, 1);") + "p = { afterDraw: mark };\n",
        ),
        ("echarts", _js_function("function bar(p, api) {", 60, "  api.rect(1);") + "series = [{ renderItem: bar }];\n"),
        ("d3", _js_function("function layout(nodes) {", 60, "  nodes.push(1);")),
        ("d3", 'const note = `\nfunction fake() {\n${"svg.append()"}\n}\n`;\n' + "draw();\n" * 60),
    ],
)
def test_functions_the_library_asks_for_or_that_only_compute_are_exempt(library, source):
    assert drawing_functions(library, source) == []


def test_only_javascript_is_judged_for_drawing_in_functions():
    """Python has its own checker for functions, and the rule's patterns are JavaScript's."""
    source = PYTHON.replace("fig, ax =", "def draw(g):\n" + "    g.append(1)\n" * 60 + "\n\nfig, ax =")
    assert _check("python", source) == []


@pytest.mark.parametrize(
    ("read", "tokens"),
    [
        ("t.seq", ["`t.seq` → `t.seqFields` or `t.seqMarks`"]),
        ("window.ANYPLOT_TOKENS.div", ["`t.div` → `t.divFields` or `t.divMarks`"]),
        (
            "[...t.div, ...t.seq]",
            ["`t.seq` → `t.seqFields` or `t.seqMarks`", "`t.div` → `t.divFields` or `t.divMarks`"],
        ),
        ("`${t.seq[0]}`", ["`t.seq` → `t.seqFields` or `t.seqMarks`"]),
        # The tokens of today, the field of a record, and a mention in a text.
        ("t.seqFields", None),
        ("this.point.seq + row.div", None),
        ('"t.seq"', None),
    ],
)
def test_a_replaced_ramp_token_is_a_retired_ramp(read, tokens):
    source = JAVASCRIPT.replace('"#009E73", "#4467A3"', read)
    found, details = check(source, spec_id=SPEC, language="javascript", library="d3")
    assert (found, details.get("retired-ramp")) == (["retired-ramp"] if tokens else [], tokens)
    renamed = re.sub(r"\bt(?=\.| =)", "look", source)
    assert "look.ink" in renamed and "const look =" in renamed
    assert violations(renamed, spec_id=SPEC, language="javascript", library="d3") == found


@pytest.mark.parametrize("name", ["t", "tokens"])
def test_the_files_own_data_is_no_harness_token(name):
    """Only what the file binds to ``ANYPLOT_TOKENS`` is a token object, whatever a name suggests."""
    own = f"const {name} = {{ seq: [1, 2], div: [3] }};\nplot({name}.seq, {name}.div);\n"
    assert retired_ramp_tokens(own) == []
    assert retired_ramp_tokens("const ink = window.ANYPLOT_TOKENS.ink;\nplot(ink.seq);\n") == []
    assert len(retired_ramp_tokens(own.replace("{ seq: [1, 2], div: [3] }", "window.ANYPLOT_TOKENS"))) == 2


# --- the record ----------------------------------------------------------------------------------

LEGACY = PYTHON.replace("scatter-basic · python · matplotlib", "scatter-basic · matplotlib").replace(
    'color="#009E73"', 'c=[1, 2], cmap="viridis"'
)


def _record(new: str | None, prev: str | None) -> dict:
    return build_record(new, prev, spec_id=SPEC, language="python", library="matplotlib")


def test_a_first_generation_has_no_predecessor_side():
    record = _record(LEGACY, None)
    assert record["status"] == "violations"
    assert record["violations"] == record["new_only"] == ["title", "colormap"]
    assert record["prev_violations"] is None and record["details"] == {}
    assert summary_line(record) == "**Contract check (record-only):** title, colormap"
    assert notice_line(record) == (
        "::notice::contract_check library=matplotlib status=violations violations=title,colormap prev=n/a "
        "new_only=title,colormap"
    )


def test_a_regeneration_separates_what_only_the_new_file_breaks():
    only_title = PYTHON.replace("scatter-basic · python · matplotlib", "scatter-basic · matplotlib")
    record = _record(LEGACY, only_title)
    assert record["violations"] == ["title", "colormap"]
    assert record["prev_violations"] == ["title"]
    assert record["new_only"] == ["colormap"]
    assert summary_line(record) == "**Contract check (record-only):** title, colormap (new in this version: colormap)"
    inherited = _record(only_title, LEGACY)
    assert inherited["new_only"] == []
    assert summary_line(inherited) == "**Contract check (record-only):** title (new in this version: none)"
    assert "prev=title,colormap new_only=none" in notice_line(inherited)


def test_a_palette_violation_carries_its_hexes():
    record = _record(PYTHON.replace('"#009E73"', '"#F0D9B5"'), PYTHON)
    assert record["violations"] == record["new_only"] == ["palette"]
    assert record["details"] == {"palette": ["#F0D9B5"]}
    assert summary_line(record) == (
        "**Contract check (record-only):** palette (new in this version: palette); outside the palette: `#F0D9B5`"
    )
    assert notice_line(record).endswith("prev=none new_only=palette palette_hexes=#F0D9B5")


def test_a_clean_file_and_a_missing_one():
    clean = _record(PYTHON, LEGACY)
    assert (clean["status"], clean["violations"], clean["new_only"]) == ("clean", [], [])
    assert summary_line(clean) == "**Contract check (record-only):** clean"
    assert "status=clean violations=none prev=title,colormap new_only=none" in notice_line(clean)
    missing = _record(None, PYTHON)
    assert (missing["status"], missing["violations"], missing["prev_violations"]) == ("unreadable", [], None)
    assert summary_line(missing).startswith("**Contract check (record-only):** unreadable")


# --- the command ---------------------------------------------------------------------------------


def _run(tmp_path: Path, script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(script),
            "check",
            "--spec-id",
            SPEC,
            "--language",
            "python",
            "--library",
            "matplotlib",
            *args,
        ],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin", "GITHUB_STEP_SUMMARY": str(tmp_path / "summary")},
    )


def test_check_records_and_never_fails(tmp_path):
    """Run as impl-review runs it: a lone copy outside the repository, with no package around it."""
    script = tmp_path / "regen-tools" / "contract_check.py"
    script.parent.mkdir()
    shutil.copy(SCRIPT, script)
    (tmp_path / "new.py").write_text(LEGACY, encoding="utf-8")
    (tmp_path / "prev.py").write_text(PYTHON, encoding="utf-8")
    result = _run(tmp_path, script, "--source", "new.py", "--prev", "prev.py", "--out", "record.json")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == (
        "::notice::contract_check library=matplotlib status=violations violations=title,colormap prev=none "
        "new_only=title,colormap"
    )
    assert (tmp_path / "summary").read_text(encoding="utf-8") == (
        "**Contract check (record-only):** title, colormap (new in this version: title, colormap)\n"
    )
    record = json.loads((tmp_path / "record.json").read_text(encoding="utf-8"))
    assert record["version"] == 4 and record["new_only"] == ["title", "colormap"]
    assert record["shape"] is None  # a lone copy: no mirror and no spec beside it


@pytest.mark.parametrize("content", [None, b"\xff\xfe not utf-8"], ids=["missing", "not-utf-8"])
def test_an_unreadable_source_is_recorded_not_raised(tmp_path, content):
    if content is not None:
        (tmp_path / "new.py").write_bytes(content)
    result = _run(tmp_path, SCRIPT, "--source", "new.py", "--prev", "prev.py")
    assert result.returncode == 0, result.stderr
    assert "status=unreadable" in result.stdout


# --- the library mandates ------------------------------------------------------------------------
# Excerpts of real files, pasted at the commit named beside each. A constant's comment says whether
# the file breaks the rule (true positive) or keeps it in one of its spellings (true negative).

# bokeh sn-curve-basic, 564fcdf54 (#14313): the screenshot without a page colour. Its dark render
# shows the light line rgb(197, 197, 196) along the top and left edge.
BOKEH_SAVE_UNPAINTED = """
driver = webdriver.Chrome(options=opts)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
"""
# bokeh contour-map-geographic, 7513611e6 (#14356): the prompt's own spelling.
BOKEH_SAVE_PAINTED = """
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
"""
# bokeh dashboard-metrics-tiles, 55fcfa1e3 (#14470): the body alone, as backgroundColor. Its render is clean.
BOKEH_SAVE_BODY = """
driver = webdriver.Chrome(options=opts)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
time.sleep(3)
driver.execute_script(
    f"document.body.style.margin='0'; document.body.style.padding='0';document.body.style.backgroundColor='{PAGE_BG}';"
)
driver.save_screenshot(f"plot-{THEME}.png")
"""
# bokeh barcode-ean13, 23ba3b6c0 (#14454): CSS written into the saved HTML. Its render is clean.
BOKEH_SAVE_CSS = """
html_content = file_html(p, INLINE)
html_content = html_content.replace("<body>", f'<body style="background-color:{PAGE_BG};margin:0;padding:0;">', 1)
html_content = html_content.replace(
    "</head>",
    (
        f"<style>"
        f"html{{background-color:{PAGE_BG}!important;margin:0!important;padding:0!important;}}"
        f"</style></head>"
    ),
    1,
)
driver = webdriver.Chrome(options=opts)
"""
# bokeh contour-map-geographic, 7513611e6 (#14356): the toolbar off as a keyword.
BOKEH_FIGURE = """
p = figure(
    width=W,
    height=H,
    title="contour-map-geographic · python · bokeh · anyplot.ai",
    toolbar_location=None,
    tools="pan,wheel_zoom,reset",
)
"""
# bokeh line-markers, b0ea31e41 (#13453): the figure keeps its toolbar.
BOKEH_FIGURE_TOOLBAR = """
p = figure(
    width=4800,
    height=2700,
    title="line-markers · bokeh · anyplot.ai",
    x_axis_label="Month",
    y_axis_label="Temperature (°C)",
)
"""
# bokeh timeseries-decomposition, b4924a6a5 (#13729): the toolbar off as a key of a keyword dict.
BOKEH_FIGURE_DICT = """
kwargs = {
    "width": width,
    "height": height,
    "x_axis_type": "datetime",
    "title": title_text,
    "toolbar_location": None,
}
p = figure(**kwargs)
"""

# pygal maze-circular, e0a7f5e3b (#14278): two tick sizes, and no guide lines drawn.
PYGAL_56_44_NO_GUIDES = """
custom_style = Style(
    background=PAGE_BG,
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
)
chart = pygal.XY(
    style=custom_style,
    show_x_guides=False,
    show_y_guides=False,
)
"""
# pygal barcode-ean13, 161dfc0dd (#14456): equal sizes at a value of its own, both guide colours.
PYGAL_84_84 = """
custom_style = Style(
    title_font_size=66,
    label_font_size=84,
    major_label_font_size=84,
    legend_font_size=44,
    guide_stroke_color=PAGE_BG,
    major_guide_stroke_color=PAGE_BG,
)
chart = pygal.StackedBar(style=custom_style)
"""
# pygal audiogram-clinical, be1db4a91 (#12838): value_label_font_size through a name is not a tick size.
PYGAL_VALUE_LABEL = """
LABEL_FS = 40
custom_style = Style(
    label_font_size=44,
    major_label_font_size=44,
    value_label_font_size=LABEL_FS,
)
chart = pygal.XY(style=custom_style, show_x_guides=False, show_y_guides=False)
"""
# pygal line-stock-comparison, 75b6947db (#14522): y guides drawn in pygal's black.
PYGAL_BLACK_GUIDES = """
custom_style = Style(
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
)
chart = pygal.Line(
    style=custom_style,
    show_x_guides=False,
    show_y_guides=True,
)
"""
# pygal map-connection-lines, ed97feb86 (#14646): one guide colour of the two.
PYGAL_ONE_GUIDE = """
custom_style = Style(
    label_font_size=44,
    major_label_font_size=44,
    guide_stroke_color=GRID_COLOR,
    guide_stroke_dasharray="2,6",
)
chart = pygal.XY(style=custom_style, show_x_guides=True, show_y_guides=True)
"""
# pygal donut-basic, a06623ee4 (#9457), and choropleth-basic, 89a1c5c1d: chart types without guide lines.
PYGAL_PIE = """
custom_style = Style(label_font_size=44, major_label_font_size=44)
chart = pygal.Pie(style=custom_style, inner_radius=0.45)
"""
PYGAL_WORLD = """
from pygal_maps_world.maps import World
custom_style = Style(label_font_size=44, major_label_font_size=44)
worldmap = World(style=custom_style)
"""

# altair arc-basic, 54f96fd46 (#8042): a single chart sized as its view only.
ALTAIR_NO_FIT = """
chart = (
    alt.layer(arcs, nodes)
    .properties(
        width=620,
        height=320,
        padding={"left": 10, "right": 10, "top": 10, "bottom": 30},
    )
)
"""
# altair area-basic, bd2b3573d (#14682): the prompt's spelling.
ALTAIR_FIT = """
chart = (
    alt.Chart(df)
    .mark_area()
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
    )
)
"""
# altair dashboard-metrics-tiles, 0134d8070 (#14471): a compound chart, which cannot fit.
ALTAIR_COMPOUND = """
tile = alt.vconcat(sparkline, change_row, spacing=4).properties(title=name)
rows = [alt.hconcat(*tiles[i : i + GRID_COLUMNS], spacing=18) for i in range(0, len(tiles), GRID_COLUMNS)]
chart = alt.vconcat(*rows, spacing=18).properties(padding=10)
"""

# plotly area-basic, 54ba9e761 (#14678): autosize off, as the prompt asks. No file in the catalogue turns
# it on; the true positive is this excerpt with the one value flipped.
PLOTLY_LAYOUT = """
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
)
"""

# lets-plot contour-map-geographic, bb137dc09 (#14367): a fixed aspect without the wrap. Its dark render
# is 26.7 % transparent, in bands at the left and right.
LETSPLOT_UNWRAPPED = """
plot = (
    ggplot(df)
    + ggsize(800, 450)
    + coord_fixed(ratio=geo_ratio)
)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
"""
# lets-plot heatmap-geographic, 60da8d465 (#14301): the fixed aspect wrapped in a one-panel grid.
LETSPLOT_WRAPPED = """
plot = ggplot(df) + coord_fixed(ratio=1.0, xlim=[lon_min, lon_max], ylim=[lat_min, lat_max])
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))
"""

# matplotlib circlepacking-basic, 92a990eb8 (#13409): the trimming save.
MATPLOTLIB_TIGHT = """
plt.savefig(f"plot-{THEME}.png", dpi=300, bbox_inches="tight", facecolor=PAGE_BG)
"""

# highcharts alluvial-basic, 2bad103f9 (#11105): the chart's switch only, no plotOptions.
HIGHCHARTS_CHART_ONLY = """
Highcharts.chart("container", {
  chart: {
    backgroundColor: "transparent",
    animation: false,
  },
  series: [{ type: "sankey", data: links }],
});
"""
# highcharts area-basic, 307fa8c72 (#10508): both switches.
HIGHCHARTS_BOTH = """
Highcharts.chart("container", {
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
  },
});
"""
# chartjs area-basic, 85708dfc5 (#8275); echarts area-basic, 538d0adc3 (#8277); muix area-basic,
# c75c393a7 (#12285). No file in the catalogue leaves the animation on; the true positives remove the line.
CHARTJS_OPTIONS = """
  options: {
    maintainAspectRatio: false,
    animation: false,
  },
"""
ECHARTS_OPTION = """
chart.setOption({
  animation: false,
  series: [{ type: "line", areaStyle: {} }],
});
"""
MUIX_CHART = """
      <LineChart
        width={width}
        height={height - TITLE_H}
        skipAnimation
      />
"""


def _mandates(source: str, library: str, language: str = "python") -> list[str]:
    """The library mandates ``source`` breaks: the base rules are left out, the excerpts carry no title."""
    keys = {mandate.key for mandate in MANDATES}
    return [key for key in violations(source, spec_id=SPEC, language=language, library=library) if key in keys]


@pytest.mark.parametrize(
    ("library", "source", "expected"),
    [
        ("bokeh", BOKEH_FIGURE + BOKEH_SAVE_UNPAINTED, ["bokeh-page-paint"]),
        ("bokeh", BOKEH_FIGURE + BOKEH_SAVE_PAINTED, []),
        ("bokeh", BOKEH_FIGURE + BOKEH_SAVE_BODY, []),
        ("bokeh", BOKEH_FIGURE + BOKEH_SAVE_CSS, []),
        ("bokeh", BOKEH_FIGURE_TOOLBAR + BOKEH_SAVE_PAINTED, ["bokeh-toolbar"]),
        ("bokeh", BOKEH_FIGURE_DICT + BOKEH_SAVE_PAINTED, []),
        ("bokeh", BOKEH_FIGURE_TOOLBAR + BOKEH_SAVE_UNPAINTED, ["bokeh-page-paint", "bokeh-toolbar"]),
        ("pygal", PYGAL_56_44_NO_GUIDES, ["pygal-tick-sizes"]),
        ("pygal", PYGAL_84_84, []),
        ("pygal", PYGAL_VALUE_LABEL, []),
        ("pygal", PYGAL_BLACK_GUIDES, ["pygal-grid-colour"]),
        ("pygal", PYGAL_ONE_GUIDE, ["pygal-grid-colour"]),
        ("pygal", PYGAL_PIE, []),
        ("pygal", PYGAL_WORLD, []),
        ("altair", ALTAIR_NO_FIT, ["altair-autosize"]),
        ("altair", ALTAIR_FIT, []),
        ("altair", ALTAIR_COMPOUND, []),
        ("plotly", PLOTLY_LAYOUT, []),
        ("plotly", PLOTLY_LAYOUT.replace("autosize=False", "autosize=True"), ["plotly-autosize"]),
        ("letsplot", LETSPLOT_UNWRAPPED, ["letsplot-wrap"]),
        ("letsplot", LETSPLOT_WRAPPED, []),
        ("letsplot", "plot = plot + theme(panel_background=element_rect(fill=PAGE_BG))\n", ["letsplot-panel-frame"]),
        ("letsplot", "plot = plot + theme(panel_background=element_rect(fill=PAGE_BG, size=0))\n", []),
        ("matplotlib", MATPLOTLIB_TIGHT, ["bbox-tight"]),
        ("seaborn", MATPLOTLIB_TIGHT, ["bbox-tight"]),
        ("matplotlib", MATPLOTLIB_TIGHT.replace(', bbox_inches="tight"', ""), []),
        # The same text in another library's file is not that library's rule.
        ("plotnine", MATPLOTLIB_TIGHT, []),
        ("matplotlib", BOKEH_FIGURE_TOOLBAR + BOKEH_SAVE_UNPAINTED, []),
    ],
)
def test_python_mandates(library, source, expected):
    assert _mandates(source, library) == expected


@pytest.mark.parametrize(
    ("library", "source", "expected"),
    [
        ("highcharts", HIGHCHARTS_CHART_ONLY, ["animation"]),
        ("highcharts", HIGHCHARTS_BOTH, []),
        ("chartjs", CHARTJS_OPTIONS, []),
        ("chartjs", CHARTJS_OPTIONS.replace("    animation: false,\n", ""), ["animation"]),
        ("echarts", ECHARTS_OPTION, []),
        ("echarts", ECHARTS_OPTION.replace("  animation: false,\n", ""), ["animation"]),
        ("muix", MUIX_CHART, []),
        ("muix", MUIX_CHART.replace("        skipAnimation\n", ""), ["animation"]),
        ("muix", MUIX_CHART.replace("skipAnimation", "skipAnimation={false}"), ["animation"]),
        # A switch in a comment does not count.
        ("echarts", ECHARTS_OPTION.replace("  animation: false,", "  // animation: false,"), ["animation"]),
    ],
)
def test_javascript_mandates(library, source, expected):
    assert _mandates(source, library, language="javascript") == expected


def test_a_size_set_through_a_name_is_compared_by_its_value():
    """No catalogue file sets the tick sizes through names yet; a generator may, so the rule reads the names."""
    same = "TICK = 44\nTICK_MAJOR = 44\nstyle = Style(label_font_size=TICK, major_label_font_size=TICK_MAJOR)\n"
    assert _mandates(same, "pygal") == ["pygal-grid-colour"]  # no guide colours: the Style sets none
    apart = same.replace("TICK_MAJOR = 44", "TICK_MAJOR = 40")
    assert _mandates(apart, "pygal") == ["pygal-tick-sizes", "pygal-grid-colour"]
    # Two names the code never assigns a number: not judged, never flagged.
    unknown = "style = Style(label_font_size=sizes.tick, major_label_font_size=sizes.major)\n"
    assert "pygal-tick-sizes" not in _mandates(unknown, "pygal")
    # A typed constant is a constant too.
    typed = "FS_TICK: int = 44\nFS_MAJOR: int = 40\nstyle = Style(label_font_size=FS_TICK, major_label_font_size=FS_MAJOR)\n"
    assert "pygal-tick-sizes" in _mandates(typed, "pygal")
    assert "pygal-tick-sizes" not in _mandates(typed.replace("FS_MAJOR: int = 40", "FS_MAJOR: int = 44"), "pygal")


# The forms below occur in no catalogue file yet; each is written the way a generator could write it,
# from the excerpts above.


def test_pygal_reads_chart_types_and_style_keys_in_every_import_and_call_form():
    """A guideless chart imported by name, the module under an alias, and the style passed as a dict."""
    pie_by_name = "from pygal import Pie\n" + PYGAL_PIE.replace("pygal.Pie(", "Pie(")
    assert _mandates(pie_by_name, "pygal") == []
    pie_aliased = "from pygal import Pie as Donut\n" + PYGAL_PIE.replace("pygal.Pie(", "Donut(")
    assert _mandates(pie_aliased, "pygal") == []
    module_alias = "import pygal as pg\n" + PYGAL_PIE.replace("pygal.Pie(", "pg.Pie(")
    assert _mandates(module_alias, "pygal") == []
    # A chart with guides, imported by name, still needs both colours.
    line_by_name = "from pygal import Line, Pie\n" + PYGAL_BLACK_GUIDES.replace("pygal.Line(", "Line(")
    assert _mandates(line_by_name, "pygal") == ["pygal-grid-colour"]
    # The style as a dict of keywords (`Style(**STYLE)`): its string keys count like keywords.
    as_dict = """
STYLE = {
    "label_font_size": 44,
    "major_label_font_size": 44,
    "guide_stroke_color": INK_MUTED,
    "major_guide_stroke_color": INK_MUTED,
}
chart = pygal.Line(style=Style(**STYLE), show_y_guides=True)
"""
    assert _mandates(as_dict, "pygal") == []
    assert _mandates(as_dict.replace('"major_label_font_size": 44', '"major_label_font_size": 56'), "pygal") == [
        "pygal-tick-sizes"
    ]
    assert _mandates(as_dict.replace('    "major_guide_stroke_color": INK_MUTED,\n', ""), "pygal") == [
        "pygal-grid-colour"
    ]


def test_altair_fit_in_its_positional_form_and_compound_charts_by_composition():
    positional = ALTAIR_FIT.replace('alt.AutoSizeParams(type="fit"', 'alt.AutoSizeParams("fit"')
    assert _mandates(positional, "altair") == []
    # A pandas mask, a string and a selection union are no composition: an unfitted single chart is judged.
    masked = 'peaks = df[(df["elevation"] > 0) & (df["distance"] < 40)]\n' + ALTAIR_NO_FIT
    assert _mandates(masked, "altair") == ["altair-autosize"]
    titled = ALTAIR_NO_FIT.replace("width=620,", 'width=620,\n        title="Home & Garden | 2026",')
    assert _mandates(titled, "altair") == ["altair-autosize"]
    selection = "opacity = alt.condition(highlight | click, alt.value(1.0), alt.value(0.4))\n" + ALTAIR_NO_FIT
    assert _mandates(selection, "altair") == ["altair-autosize"]
    # A layer fits like a single chart, so it is judged too.
    layered = "base = alt.Chart(df)\nbars = base.mark_bar()\ntext = base.mark_text()\nchart = (bars + text).properties(width=800)\n"
    assert _mandates(layered, "altair") == ["altair-autosize"]
    # Composition with the chart operators, also of charts derived from one base, is compound and exempt.
    for compose in ("chart = bars | text\n", "chart = (bars & text)\n", "chart = bars\nchart |= text\n"):
        assert (
            _mandates("base = alt.Chart(df)\nbars = base.mark_bar()\ntext = base.mark_text()\n" + compose, "altair")
            == []
        )
    inline = "chart = alt.Chart(df).mark_bar() | alt.Chart(df).mark_line()\n"
    assert _mandates(inline, "altair") == []
    channel = 'chart = alt.Chart(df).mark_bar().encode(x=X, y=Y, column="region:N").properties(width=200)\n'
    assert _mandates(channel, "altair") == []


def test_named_animation_switches_count_where_they_are_used():
    """A switch held in a named object counts once per use; a value the file does not resolve is not judged."""
    shared = """
const NO_ANIMATION = { animation: false };
Highcharts.chart("container", {
  chart: { backgroundColor: "transparent", ...NO_ANIMATION },
  plotOptions: { series: NO_ANIMATION },
});
"""
    assert _mandates(shared, "highcharts", language="javascript") == []
    once = shared.replace("  plotOptions: { series: NO_ANIMATION },\n", "")
    assert _mandates(once, "highcharts", language="javascript") == ["animation"]
    by_name = HIGHCHARTS_BOTH.replace(
        'Highcharts.chart("container", {', 'const ANIMATE = false;\nHighcharts.chart("container", {'
    )
    by_name = by_name.replace("animation: false", "animation: ANIMATE")
    assert _mandates(by_name, "highcharts", language="javascript") == []
    unresolved = HIGHCHARTS_BOTH.replace("series: { animation: false }", "series: { animation: options.animate }")
    assert _mandates(unresolved, "highcharts", language="javascript") == []
    assert _mandates(
        CHARTJS_OPTIONS.replace("animation: false", "animation: true"), "chartjs", language="javascript"
    ) == ["animation"]
    assert _mandates(
        MUIX_CHART.replace("skipAnimation", "{...{ skipAnimation: false }}"), "muix", language="javascript"
    ) == ["animation"]


def test_code_patterns_skip_string_literals():
    """A pattern that looks for code never matches the text of a string: a title can name `coord_fixed(`."""
    titled = 'plot = ggplot(df) + geom_point() + labs(title="Why coord_fixed( matters · python · letsplot")\n'
    assert _mandates(titled, "letsplot") == []
    hidden = LETSPLOT_UNWRAPPED.replace(
        "+ ggsize(800, 450)", '+ labs(caption="no gggrid( here")\n    + ggsize(800, 450)'
    )
    assert _mandates(hidden, "letsplot") == ["letsplot-wrap"]
    # In an f-string too, fields included.
    assert _mandates('note = f"coord_fixed({RATIO}) keeps the aspect"\n', "letsplot") == []
    # The patterns that read a value inside a string still see it.
    assert _mandates(MATPLOTLIB_TIGHT, "matplotlib") == ["bbox-tight"]
    assert _mandates(BOKEH_FIGURE + BOKEH_SAVE_PAINTED, "bokeh") == []


def test_javascript_switches_in_strings_are_text():
    """A JavaScript string or template literal that spells a switch is no switch; its `${}` fields are code."""
    note = CHARTJS_OPTIONS.replace("    animation: false,\n", "") + 'const note = "animation: false";\n'
    assert _mandates(note, "chartjs", language="javascript") == ["animation"]
    single = note.replace('"animation: false"', "'animation: false'")
    assert _mandates(single, "chartjs", language="javascript") == ["animation"]
    escaped = note.replace('"animation: false"', '"say \\"animation: false\\" here"')
    assert _mandates(escaped, "chartjs", language="javascript") == ["animation"]
    template = note.replace('"animation: false"', "`${t.ink} animation: false`")
    assert _mandates(template, "chartjs", language="javascript") == ["animation"]
    # Code inside a template field stays code, and a key in quotes stays a key.
    field = ECHARTS_OPTION.replace("  animation: false,\n", "  name: `${JSON.stringify({ animation: false })}`,\n")
    assert _mandates(field, "echarts", language="javascript") == []
    quoted_key = ECHARTS_OPTION.replace("  animation: false,", '  "animation": false,')
    assert _mandates(quoted_key, "echarts", language="javascript") == []
    # Highcharts needs both switches: one of them in a string leaves one.
    in_string = HIGHCHARTS_BOTH.replace("series: { animation: false }", 'series: { name: "animation: false" }')
    assert _mandates(in_string, "highcharts", language="javascript") == ["animation"]
    # MUI X: the prop in a hint string is no prop; an apostrophe in JSX text closes at the end of its line.
    hint = MUIX_CHART.replace("        skipAnimation\n", "") + 'const hint = "pass skipAnimation";\n'
    assert _mandates(hint, "muix", language="javascript") == ["animation"]
    jsx_text = "<Typography>Users' share</Typography>\n" + MUIX_CHART
    assert _mandates(jsx_text, "muix", language="javascript") == []


def test_the_letsplot_wrapper_must_hold_the_fixed_aspect_plot_and_paint_the_page():
    """The wrap the prompt asks for: a gggrid or ggbunch that holds the plot and carries the page colour."""
    # The real wrap of heatmap-geographic (#14301), and the wrap painted in a later statement, as
    # line-parametric does it.
    assert _mandates(LETSPLOT_WRAPPED, "letsplot") == []
    later = LETSPLOT_WRAPPED.replace(
        "plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))",
        "grid = gggrid([plot])\nfinal = grid + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG))",
    )
    assert _mandates(later, "letsplot") == []
    named = "PAGE = theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))\n" + LETSPLOT_WRAPPED.replace(
        "+ theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))", "+ PAGE"
    )
    assert _mandates(named, "letsplot") == []
    through_list = """
map_plot = ggplot(df) + coord_fixed(ratio=1.0)
key_plot = ggplot(df) + geom_tile()
panels = [map_plot, key_plot]
plot = gggrid(panels, ncol=2) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG))
"""
    assert _mandates(through_list, "letsplot") == []
    inline = (
        "plot = ggplot(df) + coord_fixed()\nggsave(gggrid([plot]) + theme(plot_background=element_rect(fill=BG)), f)\n"
    )
    assert _mandates(inline, "letsplot") == []
    # A wrapper that holds another panel, a wrapper without the page colour, and the page colour
    # only on the panel inside the wrapper all leave the strips transparent.
    other_panel = through_list.replace("panels = [map_plot, key_plot]", "panels = [key_plot]")
    assert _mandates(other_panel, "letsplot") == ["letsplot-wrap"]
    unpainted = LETSPLOT_WRAPPED.replace(" + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))", "")
    assert _mandates(unpainted, "letsplot") == ["letsplot-wrap"]
    inside = unpainted.replace("gggrid([plot])", "gggrid([plot + theme(plot_background=element_rect(fill=PAGE_BG))])")
    assert _mandates(inside, "letsplot") == ["letsplot-wrap"]
    # A theme painted before the wrap belongs to the panel, not to the wrapper.
    before = LETSPLOT_WRAPPED.replace(
        "plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))",
        "plot = plot + theme(plot_background=element_rect(fill=PAGE_BG))\nplot = gggrid([plot]) + ggsize(600, 600)",
    )
    assert _mandates(before, "letsplot") == ["letsplot-wrap"]


@pytest.mark.parametrize(
    ("background", "framed"),
    [
        ("element_rect(fill=PAGE_BG)", True),
        ("element_rect()", True),
        # `None` is the default again.
        ("element_rect(fill=PAGE_BG, color=None)", True),
        ("element_rect(PAGE_BG)", True),
        # A stroke the file chose, or none, in each way to say so.
        ("element_rect(fill=PAGE_BG, size=0)", False),
        ("element_rect(fill=PAGE_BG, color=INK_SOFT)", False),
        ("element_rect(fill=PAGE_BG, linetype='blank')", False),
        ("element_rect(blank=True)", False),
        ("element_rect(PAGE_BG, INK_SOFT)", False),
        ("element_rect(**PANEL)", False),
        ("element_rect(*PANEL)", False),
        ("element_blank()", False),
        ("'blank'", False),
        ("panel_rect", False),
    ],
)
def test_the_letsplot_panel_frame_is_the_default_stroke(background, framed):
    code = f"anyplot_theme = theme(plot_background=element_rect(fill=PAGE_BG), panel_background={background})\n"
    expected = ["letsplot-panel-frame"] if framed else []
    assert _mandates(code, "letsplot") == expected
    # plotnine writes the same theme and draws no stroke.
    assert _mandates(code, "plotnine") == []


def test_one_chosen_stroke_leaves_the_letsplot_panel_unflagged():
    """Themes add up: the later call decides, and the rule never flags a file that decided once."""
    bare = "plot = plot + theme(panel_background=element_rect(fill=PAGE_BG))\n"
    later = "plot = plot + theme(panel_background=element_blank())\n"
    assert _mandates(bare + later, "letsplot") == []
    assert _mandates(later + bare, "letsplot") == []
    assert _mandates(bare + bare, "letsplot") == ["letsplot-panel-frame"]
    # Another element's rectangle is no panel, and a file that does not parse is not judged.
    assert _mandates("t = theme(legend_background=element_rect(fill=BG))\n", "letsplot") == []
    assert _mandates(bare + "plot = (\n", "letsplot") == []


def _prose(path: str) -> str:
    """A prompt's text with its line breaks as spaces: a quote may run across the wrap of a paragraph."""
    return " ".join((ROOT / path).read_text(encoding="utf-8").split())


def test_every_rule_has_its_reason_and_the_prompt_still_says_it():
    """Each rule names what it found and quotes its prompt; the quote must still stand in that file."""
    keys = [mandate.key for mandate in MANDATES]
    assert set(BASE_REASONS) | set(keys) | {"data-block"} == set(RULES)
    # The mandates come after the base rules and keep RULES order, so a record lists them in that order.
    assert sorted(set(keys), key=RULES.index) == list(dict.fromkeys(keys))
    assert RULES[-1] == "data-block"
    assert ADVISORY == {"palette", "small-text", "drawing-functions"}
    for mandate in MANDATES:
        what, path, quote = reason(mandate.key, mandate.library)
        assert path == f"prompts/library/{mandate.library}.md"
        assert quote in _prose(path), (mandate.key, mandate.library)
    for key, (_found, path, quote) in BASE_REASONS.items():
        assert quote in _prose(path), key
    # The Data block rule: the libraries whose prompt has the section, Python's eight excluded.
    assert set(DATA_BLOCK_QUOTES) == {"chartjs", "d3", "echarts", "highcharts", "muix", "ggplot2", "makie"}
    for library in DATA_BLOCK_QUOTES:
        what, path, quote = reason("data-block", library)
        assert path == f"prompts/library/{library}.md"
        assert "## Data block" in _prose(path)
        assert quote in _prose(path), library


def test_a_regeneration_records_the_mandates_its_predecessor_also_broke():
    """A legacy file without the page paint keeps it out of `new_only`; a fresh omission is in it."""
    painted = PYTHON.replace("fig.savefig(f", "driver = webdriver.Chrome()\n" + BOKEH_SAVE_PAINTED + "fig.savefig(f")
    painted = painted.replace("· matplotlib ·", "· bokeh ·").replace(
        "fig, ax", "p = figure(toolbar_location=None)\nfig, ax"
    )
    unpainted = painted.replace(BOKEH_SAVE_PAINTED, BOKEH_SAVE_UNPAINTED)
    kwargs = {"spec_id": SPEC, "language": "python", "library": "bokeh"}
    assert build_record(unpainted, unpainted, **kwargs)["new_only"] == []
    record = build_record(unpainted, painted, **kwargs)
    assert record["violations"] == record["new_only"] == ["bokeh-page-paint"]


# --- the Data block (R, Julia, JavaScript) --------------------------------------------------------
# Excerpts of real files, pasted at the commit named beside each, from a line of the head zone down to
# the first plot call. Each starts with code, as the files do, so the header scan stops before them.

# ggplot2 histogram-basic, 844e428a8 (#14699): the prompt's layout.
R_TABLE = """
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SALARY <- "Annual Salary"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("salaries.csv", check.names = FALSE)
set.seed(42)
n <- 400
salaries <- c(
  rnorm(round(n * 0.70), mean = 65000,  sd = 15000),
  rnorm(round(n * 0.20), mean = 105000, sd = 20000),
  rnorm(round(n * 0.10), mean = 175000, sd = 30000)
)
df <- tibble::tibble(!!SALARY := pmax(salaries, 28000))

# Plot: reads only df and the constants above
p <- ggplot(df, aes(x = .data[[SALARY]])) +
"""
# ggplot2 stock-event-flags, b819ea63a (#14633): a regeneration that kept the data code of its predecessor.
R_NO_BLOCK = """
GRID_COLOR  <- adjustcolor(INK, alpha.f = 0.15)

# Generate 190 trading days (weekdays only, Jan–Sep 2023)
all_days     <- seq(as.Date("2023-01-03"), as.Date("2023-12-29"), by = "day")
trading_days <- all_days[!weekdays(all_days) %in% c("Saturday", "Sunday")]
trading_days <- trading_days[seq_len(190)]

# Geometric random walk starting at $150 (fictional tech company)
returns      <- rnorm(190, mean = 0.0005, sd = 0.015)
close_prices <- 150 * cumprod(1 + returns)

price_df <- data.frame(
  date  = trading_days,
  close = close_prices
)
"""
# ggplot2 curve-bias-variance-tradeoff, a66420b1c (#14665), a generated spec: the section headers of
# the files before the convention, `# --- Data ---`, which are not its markers.
R_DECORATED = """
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233")

# --- Data ---
n            <- 100
complexity   <- seq(1, 10, length.out = n)
irreducible  <- rep(0.15, n)
bias_squared <- 0.70 * exp(-0.5 * (complexity - 1))

title_str <- "curve-bias-variance-tradeoff · r · ggplot2 · anyplot.ai"

# --- Plot ---
p <- ggplot(df_long,
"""
# makie area-basic, 73932a54c (#14687): the prompt's layout, with the bare `# Plot` marker.
JULIA_TABLE = """
const IMPRINT_PALETTE = [colorant"#009E73", colorant"#C475FD"]

# Columns: set these to your table's column names
const HOUR = "Hour"                       # role: x
const CPU = "CPU Utilization (%)"         # role: y

# Data: hourly CPU utilization over 48 hours (diurnal workload pattern)
Random.seed!(42)
n = 48
hours = collect(0:(n - 1))
base_load = 30.0 .+ 28.0 .* sin.(2π .* (hours .- 6) ./ 24)
noise = 5.0 .* randn(n)
df = DataFrame(HOUR => hours, CPU => clamp.(base_load .+ noise, 5.0, 95.0))

# Plot
fig = Figure(
"""
# makie curve-bias-variance-tradeoff, afc4099f8 (#14676), a generated spec: named parameters between the
# markers, a dash and a hint after `# Data`, no table.
JULIA_GENERATED = """
const IMPRINT_PALETTE = [colorant"#009E73", colorant"#C475FD"]

# Data — theoretical bias-variance tradeoff curves
complexity = range(0.1, 10.0, length=80)

bias_sq         = 1.0 ./ (1.0 .+ complexity) .+ 0.02
variance        = (complexity .^ 1.4) ./ 22.0

# Plot
fig = Figure(
"""
# makie alluvial-opinion-flow, dc6b34b3a (#10641): a file from before the convention whose section
# headers read as the markers, with neither column constants nor `df`.
JULIA_SECTIONS = """
const IMPRINT_PALETTE = [colorant"#009E73", colorant"#C475FD"]

# Data — quarterly political opinion survey, 1000 respondents tracked across 4 waves
Random.seed!(42)

waves      = ["Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"]
categories = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"]

# Plot — see default-style-guide.md "Visual Sizing Defaults" for the canvas + sizing values
title_str      = "Political Opinion Survey · alluvial-opinion-flow · julia · makie · anyplot.ai"
"""
# highcharts climograph-walter-lieth, e690a8867 (#12849): the prompt's layout, a hint over three lines.
JS_TABLE = """
const t = window.ANYPLOT_TOKENS;

const MONTH = "Month"; // role: month
const TEMPERATURE = "Temperature (°C)"; // role: temperature

// Data: replace this block with your own records, one object per month
// Seville (Aeropuerto) climate normals 1991–2020, a Mediterranean station
// with a pronounced summer arid period.
const data = [
  { [MONTH]: "Jan", [TEMPERATURE]: 10.3 },
  { [MONTH]: "Feb", [TEMPERATURE]: 12.0 },
];

// Plot: reads only data and the constants above
const months = data.map((d) => d[MONTH]);
"""
# muix icicle-basic, bae6fab09 (#12365): `const data` with a TypeScript type over several lines.
JS_TYPED = """
import { BarChart } from "@mui/x-charts/BarChart";

// Columns: set these to your data's column names
const ID = "Node path"; // role: id
const VALUE = "Size (KB)"; // role: value

// Data: replace this block with your own records
const data: Array<{
  [ID]: string;
  [VALUE]: number;
}> = [
  { [ID]: "repo/", [VALUE]: 0 },
  // Top-level directories
  { [ID]: "repo/dist/", [VALUE]: 0 },
];

// Plot: reads only data and the constants above
const unitMatch = VALUE.match(/\\(([^)]+)\\)/);
"""
# muix maze-circular, 6a9261207 (#12706), a generated spec: the parameters carry role comments inside the
# block, and there are no records.
JS_GENERATED = """
const GOAL_INK = "#1A1A17"; // the ink with the stronger contrast on the brand green goal disc

// Data: replace this block with your own parameters
const RINGS = 7; // role: rings
const DIFFICULTY = "medium"; // role: difficulty
const SEED = 42; // role: seed

// Plot: reads only the parameters and the constants above
const edges = [];
for (let s = 0; s < SECTORS; s += 1) edges.push({ a: "hub", b: `1-${s}`, key: `h-${s}` });
"""
# muix bar-basic, 6562ba9c9 (#12271): a file from before the convention, its records named `dataset`.
JS_LEGACY = """
const t = window.ANYPLOT_TOKENS;

// --- Data (in-memory, deterministic) ---------------------------------------
// Annual coffee consumption per capita — top consuming countries (kg/person/year)
const countries = ["Finland", "Norway", "Iceland", "Denmark", "Netherlands", "Sweden", "Switzerland"];
const kgPerCapita = [12.0, 9.9, 9.0, 8.7, 8.4, 8.2, 7.9];

const dataset = countries.map((country, i) => ({ country, kgPerCapita: kgPerCapita[i] }));

// --- Chart (default-exported component — the harness mounts it) -----------
export default function Chart() {
"""
_LANGUAGE = {"ggplot2": "r", "makie": "julia"}


def _data_block(source: str, library: str, shape: str | None = "table") -> list[str]:
    """What the Data block rule finds in ``source``: the missing parts, or [] when it passes or is not judged."""
    language = _LANGUAGE.get(library, "javascript")
    found, details = check(source, spec_id=SPEC, language=language, library=library, shape=shape)
    assert ("data-block" in found) == bool(details.get("data-block"))
    return details.get("data-block", [])


@pytest.mark.parametrize(
    ("library", "source", "shape"),
    [
        ("ggplot2", R_TABLE, "table"),
        ("makie", JULIA_TABLE, "table"),
        ("makie", JULIA_GENERATED, "generated"),
        ("highcharts", JS_TABLE, "table"),
        ("chartjs", JS_TABLE, "table"),
        ("muix", JS_TYPED, "table"),
        ("muix", JS_GENERATED, "generated"),
        # A matrix and a network need no column constant; a map spec and an unread shape are not judged.
        ("makie", JULIA_TABLE.replace("# role:", "#"), "matrix"),
        ("d3", JS_TABLE.replace("// role:", "//"), "network"),
        ("ggplot2", R_NO_BLOCK, "excluded"),
        ("echarts", JS_LEGACY, None),
    ],
)
def test_a_file_that_keeps_the_data_block_passes(library, source, shape):
    assert _data_block(source, library, shape) == []


@pytest.mark.parametrize(
    ("library", "source", "shape", "gaps"),
    [
        (
            "ggplot2",
            R_NO_BLOCK,
            "table",
            [
                "no `# Data` marker line at column 0",
                "no column constant with a trailing `# role:` comment in the file",
                "no column-0 `df <-` in the file",
            ],
        ),
        ("ggplot2", R_DECORATED, "generated", ["no `# Data` marker line at column 0"]),
        (
            "makie",
            JULIA_SECTIONS,
            "table",
            [
                "no column constant with a trailing `# role:` comment above the `# Data` line",
                "no column-0 `df =` between the `# Data` and `# Plot` lines",
            ],
        ),
        # A generated spec's file read as a table: its parameters are no column constants above the block.
        (
            "makie",
            JULIA_GENERATED,
            "table",
            [
                "no column constant with a trailing `# role:` comment above the `# Data` line",
                "no column-0 `df =` between the `# Data` and `# Plot` lines",
            ],
        ),
        (
            "muix",
            JS_GENERATED,
            "table",
            [
                "no column constant with a trailing `// role:` comment above the `// Data` line",
                "no column-0 `const data` between the `// Data` and `// Plot` lines",
            ],
        ),
        (
            "muix",
            JS_LEGACY,
            "table",
            [
                "no `// Data` marker line at column 0",
                "no column constant with a trailing `// role:` comment in the file",
                "no column-0 `const data` in the file",
            ],
        ),
        # A matrix still ends in its table; a block without its Plot marker runs to the end of the file.
        (
            "highcharts",
            JS_TABLE.replace("const data = [", "const rows = ["),
            "matrix",
            ["no column-0 `const data` between the `// Data` and `// Plot` lines"],
        ),
        (
            "highcharts",
            JS_TABLE.replace("// Plot: reads only data and the constants above\n", ""),
            "table",
            ["no `// Plot` marker line at column 0 below the `// Data` line"],
        ),
    ],
)
def test_a_missing_part_of_the_data_block_is_named(library, source, shape, gaps):
    assert _data_block(source, library, shape) == gaps


def test_the_data_block_reads_markers_and_roles_only_from_real_comments():
    """A marker counts as a whole comment line at column 0, a role as a trailing comment on code: text in a
    string, a template, a block comment or an indented comment counts as neither."""
    # The marker spellings: the word alone, or a colon or a dash and a hint; another word after it is no marker.
    hint = "// Data: replace this block with your own records, one object per month"
    assert _data_block(JS_TABLE.replace(hint, "// Data"), "highcharts") == []
    assert _data_block(JS_TABLE.replace("// Data:", "// Data —"), "highcharts") == []
    marker_missing = "no `// Data` marker line at column 0"
    assert marker_missing in _data_block(JS_TABLE.replace("// Data:", "// Data layer:"), "highcharts")
    assert marker_missing in _data_block(JS_TABLE.replace("// Data:", "//Data:"), "highcharts")
    # An indented comment, a template literal and a block comment that hold the marker are no marker.
    without = JS_TABLE.replace("// Data: replace this block with your own records, one object per month\n", "")
    indented = without.replace("const data = [", "  // Data: the records\nconst data = [")
    assert marker_missing in _data_block(indented, "highcharts")
    template = without.replace("const data = [", "const note = `\n// Data: the records\n`;\nconst data = [")
    assert marker_missing in _data_block(template, "highcharts")
    block = without.replace("const data = [", "/*\n// Data: the records\n*/\nconst data = [")
    assert marker_missing in _data_block(block, "highcharts")
    # A role written in a string is no role comment, also after a `//` inside the string.
    no_roles = "no column constant with a trailing `// role:` comment above the `// Data` line"
    in_string = JS_TABLE.replace('"Month"; // role: month', '"Month // role: month";').replace(
        '"Temperature (°C)"; // role: temperature', '"role: temperature";'
    )
    assert _data_block(in_string, "highcharts") == [no_roles]
    # A role comment on a line of its own names no constant.
    alone = JS_TABLE.replace('const MONTH = "Month"; // role: month', "// role: month").replace(
        'const TEMPERATURE = "Temperature (°C)"; // role: temperature', "// role: temperature"
    )
    assert _data_block(alone, "highcharts") == [no_roles]
    # In R a role inside the column name's string, in Julia a marker inside a block comment.
    r_quoted = R_TABLE.replace('"Annual Salary"  # role: value', '"Annual Salary  # role: value"')
    assert _data_block(r_quoted, "ggplot2") == [
        "no column constant with a trailing `# role:` comment above the `# Data` line"
    ]
    julia_block = JULIA_TABLE.replace("# Data: hourly", "#=\n# Data: hourly").replace(
        "Random.seed!(42)", "=#\nRandom.seed!(42)"
    )
    assert "no `# Data` marker line at column 0" in _data_block(julia_block, "makie")


def test_a_role_comment_counts_only_on_a_column_constant():
    """The role comment must sit on a name bound to a string (or a list of strings), not on any code line."""
    no_roles_js = "no column constant with a trailing `// role:` comment above the `// Data` line"
    on_a_call = JS_TABLE.replace('const MONTH = "Month"; // role: month', "console.log(1); // role: month").replace(
        'const TEMPERATURE = "Temperature (°C)"; // role: temperature', "plot(x); // role: temperature"
    )
    assert _data_block(on_a_call, "highcharts") == [no_roles_js]
    no_roles = "no column constant with a trailing `# role:` comment above the `# Data` line"

    def calls_only(source: str) -> str:
        return "\n".join("f(x)  # role: value" if "# role:" in line else line for line in source.splitlines())

    assert _data_block(R_TABLE, "ggplot2") == []
    assert _data_block(calls_only(R_TABLE), "ggplot2") == [no_roles]
    assert _data_block(JULIA_TABLE, "makie") == []
    assert _data_block(calls_only(JULIA_TABLE), "makie") == [no_roles]


def test_the_data_block_binds_its_table_at_column_0_under_the_prompts_name():
    """`const data`, `df <-` or `df =` at column 0 between the markers; another name or a nested binding is not
    the table the block ends in."""
    no_binding = ["no column-0 `const data` between the `// Data` and `// Plot` lines"]
    assert _data_block(JS_TABLE.replace("const data = [", "const dataset = ["), "chartjs") == no_binding
    assert _data_block(JS_TABLE.replace("const data = [", "let data = ["), "chartjs") == no_binding
    assert _data_block(JS_TABLE.replace("const data = [", "  const data = ["), "chartjs") == no_binding
    assert _data_block(JS_TABLE.replace("const data = [", "export const data = ["), "chartjs") == []
    # Bound only below the Plot marker, the table is not the block's.
    moved = JS_TABLE.replace("const data = [", "const rows = [").replace(
        "const months =", "const data = rows;\nconst months ="
    )
    assert _data_block(moved, "chartjs") == no_binding
    assert _data_block(R_TABLE.replace("df <- tibble", "df = tibble"), "ggplot2") == []
    assert _data_block(R_TABLE.replace("df <- tibble", "salary_df <- tibble"), "ggplot2") == [
        "no column-0 `df <-` between the `# Data` and `# Plot` lines"
    ]
    assert _data_block(JULIA_TABLE.replace("df = DataFrame", "const df = DataFrame"), "makie") == []
    # A typed binding is a binding too.
    assert _data_block(JULIA_TABLE.replace("df = DataFrame", "df::DataFrame = DataFrame"), "makie") == []
    assert _data_block(JULIA_TABLE.replace("df = DataFrame", "const df::DataFrame = DataFrame"), "makie") == []
    for not_bound in ("df == DataFrame", "df::DataFrame == DataFrame", "dfx = DataFrame"):
        assert _data_block(JULIA_TABLE.replace("df = DataFrame", not_bound), "makie") == [
            "no column-0 `df =` between the `# Data` and `# Plot` lines"
        ], not_bound


def test_the_data_block_rule_is_its_libraries_own():
    """Python has its own checker, and a library without the prompt section is never judged."""
    found, _details = check(PYTHON, spec_id=SPEC, language="python", library="matplotlib", shape="table")
    assert found == []
    found, _details = check(R_NO_BLOCK, spec_id=SPEC, language="python", library="ggplot2", shape="table")
    assert "data-block" not in found
    # The legacy file breaks the rule in a regeneration's record as inherited, not as new.
    kwargs = {"spec_id": SPEC, "language": "r", "library": "ggplot2", "shape": "table"}
    inherited = build_record(R_NO_BLOCK, R_NO_BLOCK, **kwargs)
    assert "data-block" in inherited["violations"] and "data-block" not in inherited["new_only"]
    assert inherited["shape"] == "table"
    assert inherited["details"]["data-block"][0] == "no `# Data` marker line at column 0"
    converted = build_record(R_TABLE, R_NO_BLOCK, **kwargs)
    assert "data-block" not in converted["violations"]


def test_spec_shape_reads_the_spec_by_the_adaptability_checkers_rule(tmp_path, monkeypatch):
    """The shape of the spec under the working directory; None for a missing spec or an id that is no slug."""
    monkeypatch.chdir(tmp_path)
    for spec_id, data in (
        ("histogram-basic", "- `values` (numeric) - The continuous variable to visualize\n"),
        ("maze-circular", "- `rings` (int) - Number of concentric rings\n"),
        ("map-projections", "- `lon` (numeric) - Longitude\n"),
    ):
        folder = tmp_path / "plots" / spec_id
        folder.mkdir(parents=True)
        (folder / "specification.md").write_text(f"# {spec_id}\n\n## Data\n\n{data}", encoding="utf-8")
    assert spec_shape("histogram-basic") == "table"
    assert spec_shape("maze-circular") == "generated"
    assert spec_shape("map-projections") == "excluded"
    assert spec_shape("no-such-spec") is None
    assert spec_shape("../plots/histogram-basic") is None
    # Only the libraries of the Data block rule read the spec and the mirror.
    assert contract_check._shape_for("histogram-basic", "ggplot2") == "table"
    assert contract_check._shape_for("histogram-basic", "matplotlib") is None


# --- the generator's self-check ------------------------------------------------------------------


def test_the_selfcheck_names_what_to_fix_and_keeps_the_palette_advisory():
    source = PYTHON.replace("· matplotlib ·", "· seaborn ·").replace("dpi=200)", 'dpi=200, bbox_inches="tight")')
    source = source.replace('color="#009E73"', 'color="#FFFFFF"')
    lines, code = selfcheck_lines(source, spec_id=SPEC, language="python", library="seaborn")
    assert code == 1
    assert lines[-1] == "contract: fix (bbox-tight)"
    assert lines[0].startswith("palette (advisory): #FFFFFF: these colours are outside the style guide's palette")
    assert lines[1] == (
        'bbox-tight: the figure is saved with `bbox_inches="tight"`, which trims the canvas → '
        'prompts/library/seaborn.md: “**Do not use `bbox_inches="tight"` on `savefig`.**”'
    )
    only_palette, code = selfcheck_lines(
        source.replace(', bbox_inches="tight"', ""), spec_id=SPEC, language="python", library="seaborn"
    )
    assert (code, only_palette[-1]) == (0, "contract: pass (advisory: palette)")
    clean, code = selfcheck_lines(PYTHON, spec_id=SPEC, language="python", library="matplotlib")
    assert (code, clean) == (0, ["contract: pass"])
    missing, code = selfcheck_lines(None, spec_id=SPEC, language="python", library="matplotlib")
    assert code == 2 and missing[-1].startswith("contract: not run")


def test_the_selfcheck_makes_a_retired_ramp_stop_a_fix_beside_the_palette_line():
    """The advisory palette line alone let a regeneration keep its predecessor's ramp."""
    source = PYTHON.replace('color="#009E73"', 'color="#002850"')
    lines, code = selfcheck_lines(source, spec_id=SPEC, language="python", library="matplotlib")
    assert (code, lines[-1]) == (1, "contract: fix (retired-ramp)")
    assert lines[0].startswith("retired-ramp: a stop of a continuous ramp the style guide has replaced")
    assert lines[1].startswith("palette (advisory): #002850: ")


def test_the_selfcheck_asks_to_delete_an_unused_name_and_only_names_small_text_and_long_functions():
    source = JAVASCRIPT + 'const MUTED = "#6B6A63";\nsvg.append("text").style("font-size", "11px");\n'
    source += _js_function("function drawLegend(chart) {", 45)
    lines, code = selfcheck_lines(source, spec_id=SPEC, language="javascript", library="d3", regeneration=True)
    assert (code, lines[-1]) == (1, "contract: fix (unused-name)")
    assert lines[0].startswith(
        "small-text (advisory): 11 (reference 14px): this text is set clearly below the library's"
    )
    assert lines[1].startswith(
        "unused-name: these names are bound at the top level and never read; delete them, and keep any other name"
    )
    assert "`MUTED` → prompts/plot-generator.md: “" in lines[1]
    assert lines[2].startswith("drawing-functions (advisory): `drawLegend` 47 lines: these functions hold a large part")
    lines, code = selfcheck_lines(
        source.replace('const MUTED = "#6B6A63";\n', ""), spec_id=SPEC, language="javascript", library="d3"
    )
    assert (code, lines[-1]) == (0, "contract: pass (advisory: small-text, drawing-functions)")


def test_no_retired_ramp_stop_is_a_colour_of_the_style_guide():
    retired = {f"#{stop}".upper() for stop in RETIRED_RAMP_STOPS}
    assert not retired & PALETTE_HEXES
    assert not retired & {stop.upper() for stop in palette.RAMP_STOPS}


def test_the_selfcheck_command_prints_plain_lines_and_writes_no_summary(tmp_path):
    """The generator runs it inside its session: no workflow command, no job summary, exit 0/1/2."""
    (tmp_path / "good.py").write_text(PYTHON, encoding="utf-8")
    (tmp_path / "bad.py").write_text(PYTHON.replace('f"plot-{THEME}.png"', '"plot.png"'), encoding="utf-8")
    env = {"PATH": "/usr/bin:/bin", "GITHUB_STEP_SUMMARY": str(tmp_path / "summary")}
    common = ["--spec-id", SPEC, "--language", "python", "--library", "matplotlib", "--regeneration", "false"]
    runs = {
        name: subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "selfcheck", name, *common],
            capture_output=True,
            text=True,
            cwd=tmp_path,
            env=env,
        )
        for name in ("good.py", "bad.py", "missing.py")
    }
    assert (runs["good.py"].returncode, runs["good.py"].stdout) == (0, "contract: pass\n")
    assert runs["bad.py"].returncode == 1
    assert runs["bad.py"].stdout.splitlines()[-1] == "contract: fix (save)"
    assert runs["missing.py"].returncode == 2
    assert not any("::" in run.stdout for run in runs.values())
    assert not (tmp_path / "summary").exists()


def test_the_selfcheck_names_each_missing_part_of_the_data_block():
    source = R.replace("p <- ggplot(df", R_NO_BLOCK + "p <- ggplot(df")
    lines, code = selfcheck_lines(source, spec_id=SPEC, language="r", library="ggplot2", shape="table")
    assert code == 1
    assert lines == [
        "data-block: the file misses part of the Data block layout of its library prompt: no `# Data` marker line "
        "at column 0; no column constant with a trailing `# role:` comment in the file; no column-0 `df <-` in the "
        "file → prompts/library/ggplot2.md: “the column constants above the block, one `# Data` block that builds "
        "a `tibble` keyed by them and ends in `df`, and plot code below `# Plot`”",
        "contract: fix (data-block)",
    ]
    unjudged, code = selfcheck_lines(source, spec_id=SPEC, language="r", library="ggplot2")
    assert (code, unjudged) == (0, ["contract: pass"])


def test_a_regeneration_reports_the_data_block_and_never_asks_to_fix_it():
    """On a regeneration `data-block` turns advisory and every other rule stays. An R, Julia or JavaScript
    regeneration converts its data code by the form check of Step 3c, so its line points there instead of asking
    for a fix of its own."""
    source = R.replace("p <- ggplot(df", R_NO_BLOCK + "p <- ggplot(df")
    kwargs = {"spec_id": SPEC, "language": "r", "library": "ggplot2", "shape": "table"}
    lines, code = selfcheck_lines(source, regeneration=True, **kwargs)
    assert code == 0
    assert lines == [
        "data-block (advisory on a regeneration): the file misses part of the Data block layout of its library "
        "prompt: no `# Data` marker line at column 0; no column constant with a trailing `# role:` comment in the "
        "file; no column-0 `df <-` in the file; a regeneration converts its data code as the form check of Step 3c "
        "says, so fix it there → prompts/library/ggplot2.md: “the column constants above the block, one `# Data` "
        "block that builds a `tibble` keyed by them and ends in `df`, and plot code below `# Plot`”",
        "contract: pass (advisory: data-block)",
    ]
    assert "a regeneration keeps its working data code" not in "\n".join(lines)
    # Julia and JavaScript regenerations convert their data code as R's do.
    julia, code = selfcheck_lines(
        JULIA, spec_id=SPEC, language="julia", library="makie", shape="table", regeneration=True
    )
    assert (code, julia[-1]) == (0, "contract: pass (advisory: data-block)")
    assert (
        "; a regeneration converts its data code as the form check of Step 3c says, so fix it there "
        "→ prompts/library/makie.md"
    ) in julia[0]
    assert "a regeneration keeps its working data code" not in "\n".join(julia)
    javascript_libraries = sorted(lib for lib, language in LIBRARY_LANGUAGES.items() if language == "javascript")
    assert javascript_libraries == ["chartjs", "d3", "echarts", "highcharts", "muix"]
    javascript, code = selfcheck_lines(
        JAVASCRIPT, spec_id=SPEC, language="javascript", library="d3", shape="table", regeneration=True
    )
    assert (code, javascript[-1]) == (0, "contract: pass (advisory: data-block)")
    # The sample is a d3 file, so other libraries may add their own mandates; the data-block line is the same.
    for library in javascript_libraries:
        javascript, code = selfcheck_lines(
            JAVASCRIPT, spec_id=SPEC, language="javascript", library=library, shape="table", regeneration=True
        )
        (block,) = [line for line in javascript if line.startswith("data-block (advisory on a regeneration)")]
        assert block.endswith(
            "; a regeneration converts its data code as the form check of Step 3c says, so fix it there "
            f"→ prompts/library/{library}.md: “{DATA_BLOCK_QUOTES[library]}”"
        ), library
        assert "a regeneration keeps its working data code" not in "\n".join(javascript), library
    # The other rules are fixed on a regeneration as before, and the palette stays advisory beside it.
    broken = source.replace('sprintf("plot-%s.png", THEME)', '"plot.png"').replace('"#009E73"', '"#F0D9B5"')
    lines, code = selfcheck_lines(broken, regeneration=True, **kwargs)
    assert code == 1
    assert [line.split(":")[0] for line in lines] == [
        "save",
        "palette (advisory)",
        "data-block (advisory on a regeneration)",
        "contract",
    ]
    assert lines[-1] == "contract: fix (save)"
    # A first generation must fix it.
    first, code = selfcheck_lines(source, regeneration=False, **kwargs)
    assert (code, first[-1]) == (1, "contract: fix (data-block)")
    # The review keeps recording it on every file, a regeneration's predecessor included.
    record = build_record(source, source, **kwargs)
    assert "data-block" in record["violations"] and record["prev_violations"] == record["violations"]


def _tree(tmp_path: Path, *, mirror: bool) -> Path:
    """A repository root as the two entry points see it: a spec under plots/, and the workflow-ref copy of
    the script in regen-tools/, with or without the checker's mirror beside it."""
    tools = tmp_path / "regen-tools"
    tools.mkdir()
    shutil.copy(SCRIPT, tools / "contract_check.py")
    if mirror:
        shutil.copy(SCRIPT.with_name("adaptability_check.py"), tools / "adaptability_check.py")
    spec = tmp_path / "plots" / SPEC
    spec.mkdir(parents=True)
    (spec / "specification.md").write_text(
        "# scatter-basic\n\n## Data\n\n- `x` (numeric) - Values for the horizontal axis\n"
        "- `y` (numeric) - Values for the vertical axis\n",
        encoding="utf-8",
    )
    (tmp_path / "new.R").write_text(R.replace("p <- ggplot(df", R_NO_BLOCK + "p <- ggplot(df"), encoding="utf-8")
    return tools / "contract_check.py"


@pytest.mark.parametrize("mirror", [True, False], ids=["mirror", "lone-copy"])
def test_both_entry_points_read_the_shape_from_the_working_directory(tmp_path, mirror):
    """`check` as impl-review runs it and `selfcheck` under `python -I`, each from a repository root."""
    script = _tree(tmp_path, mirror=mirror)
    common = ["--spec-id", SPEC, "--language", "r", "--library", "ggplot2"]
    env = {"PATH": "/usr/bin:/bin"}
    review = subprocess.run(
        [sys.executable, str(script), "check", "--source", "new.R", *common, "--out", "record.json"],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env=env,
    )
    assert review.returncode == 0, review.stderr
    record = json.loads((tmp_path / "record.json").read_text(encoding="utf-8"))
    generator, regenerator = (
        subprocess.run(
            [sys.executable, "-I", str(script), "selfcheck", "new.R", *common, "--regeneration", regeneration],
            capture_output=True,
            text=True,
            cwd=tmp_path,
            env=env,
        )
        for regeneration in ("false", "true")
    )
    assert not generator.stderr and not regenerator.stderr
    if mirror:
        assert record["shape"] == "table" and record["violations"] == ["data-block"]
        assert review.stdout.strip().endswith("violations=data-block prev=n/a new_only=data-block shape=table")
        assert generator.returncode == 1
        assert generator.stdout.splitlines()[-1] == "contract: fix (data-block)"
        assert regenerator.returncode == 0
        assert regenerator.stdout.splitlines()[-1] == "contract: pass (advisory: data-block)"
    else:
        assert record["shape"] is None and record["violations"] == []
        assert review.stdout.strip().endswith("status=clean violations=none prev=n/a new_only=none shape=unknown")
        assert (generator.returncode, generator.stdout) == (0, "contract: pass\n")
        assert (regenerator.returncode, regenerator.stdout) == (0, "contract: pass\n")


# --- the tile sources ----------------------------------------------------------------------------
# Spellings of real files on main at 7c3c5496 first, then each library's other ways to name a provider.


@pytest.mark.parametrize(
    ("code", "providers"),
    [
        ('url = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/x/MapServer/tile/{z}/{y}/{x}"', ["Esri"]),
        ('tile_base_url = "https://tile.openstreetmap.org"', ["OpenStreetMap"]),
        ('MAP_STYLE = "open-street-map" if THEME == "light" else "carto-darkmatter"', ["OpenStreetMap", "CARTO"]),
        ("tiles = tilesets.LETS_PLOT_DARK if dark else tilesets.CARTO_POSITRON", ["CARTO", "lets-plot"]),
        ("p = ggplot() + geom_livemap(location=[1, 2])", ["lets-plot"]),
        ('url = "https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png"', ["CARTO"]),
        ('p.add_tile("CartoDB Positron")', ["CARTO"]),
        ("p.add_tile(xyz.providers.Esri.WorldImagery)", ["Esri"]),
        ("cx.add_basemap(ax, source=ctx.providers.OpenStreetMap.Mapnik)", ["OpenStreetMap"]),
        ("ax.add_image(cimgt.OSM(), 12)", ["OpenStreetMap"]),
        ("ax.add_image(cimgt.GoogleTiles(), 12)", ["Google"]),
        ('url = "https://tiles.stadiamaps.com/tiles/stamen_toner/{z}/{x}/{y}.png"', ["Stamen-Stadia"]),
        ('url = "https://api.mapbox.com/styles/v1/mapbox/light-v10/tiles/{z}/{x}/{y}"', ["Mapbox"]),
        ('fig.update_layout(map_style="satellite-streets")', ["Esri"]),
        ('fig.update_layout(map=dict(zoom=4, style="basic"))', ["CARTO"]),
        # The style behind a nested value, and plotly's other ways to set it.
        ('fig.update_layout(map=dict(center=dict(lat=1, lon=2), zoom=3, style="light"))', ["CARTO"]),
        ('fig.update_layout({"map": {"center": {"lat": 1}, "style": "satellite"}})', ["Esri"]),
        ('fig.update_maps(center=dict(lat=1, lon=2), style="dark")', ["CARTO"]),
        ('fig.layout.map.style = "streets"', ["CARTO"]),
        # No tiles named: the library's default loads.
        ("fig = go.Figure(go.Scattermap(lat=lat, lon=lon))\nfig.update_layout(map=dict(zoom=3))", ["CARTO"]),
        ('fig = px.scatter_map(df, lat="lat", lon="lon")', ["CARTO"]),
        ("cx.add_basemap(ax, zoom=4)", ["OpenStreetMap"]),
        ("p = ggplot() + geom_livemap(tiles=maptiles_lets_plot(theme='dark'))", ["lets-plot"]),
    ],
)
def test_an_excluded_tile_provider_is_found(code, providers):
    assert tile_source_verdict(code + "\n", None, language="python") == {"version": 1, "new": providers, "prev": None}


def test_the_other_languages_name_their_providers_too():
    julia = 'const TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"\n'
    assert tile_source_verdict(julia, None, language="julia")["new"] == ["OpenStreetMap"]
    assert tile_source_verdict(
        "m = Tyler.Map(r; provider=TileProviders.Esri(:WorldImagery))\n", None, language="julia"
    )["new"] == ["Esri"]
    assert tile_source_verdict('t <- get_tiles(box, provider = "CartoDB.Positron")\n', None, language="r")["new"] == [
        "CARTO"
    ]


@pytest.mark.parametrize(
    "code",
    [
        # The allowed sources, among them GIBS layers named after OSM and Natural Earth from a CDN.
        'U = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"',
        'U = "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/OSM_Land_Mask/default/x/{z}/{y}/{x}.png"',
        "geom_livemap(tiles=maptiles_zxy(url=USGS, attribution=CREDIT))",
        "geom_livemap(tiles=tilesets.NASA_BLUEMARBLE)",
        'fig.update_layout(map=dict(style="white-bg", layers=[layer]))',
        'fig = go.Figure(go.Scattermap(lat=lat, lon=lon))\nfig.update_layout(map={"style": "white-bg"})',
        'fig = px.scatter_map(df, lat="lat", lon="lon", map_style="white-bg")',
        "cx.add_basemap(ax, source=USGS_TOPO, attribution=CREDIT)",
        # Names that load nothing: credits, labels, a comment, a statistic, another library's style.
        'CAPTION = "HTML version: © OpenStreetMap contributors, © CARTO"',
        'apps = ["Google Maps", "Mapbox", "Esri"]',
        "x = 1  # tiles from https://tile.openstreetmap.org are not allowed",
        "osm, osr = stats.probplot(resid)",
        'STYLE = "dark"',
    ],
)
def test_an_allowed_source_or_a_bare_name_is_no_tile_source(code):
    assert tile_source_verdict(code + "\n", None, language="python")["new"] == []


def test_the_tile_source_rule_must_be_fixed_on_a_regeneration_too():
    source = PYTHON + 'load_tiles("https://server.arcgisonline.com/ArcGIS/rest/{z}/{y}/{x}")\n'
    kwargs = {"spec_id": SPEC, "language": "python", "library": "matplotlib"}
    lines, code = selfcheck_lines(source, **kwargs, regeneration=True)
    assert code == 1 and lines[-1] == "contract: fix (tile-source)"
    assert "Esri" in lines[0] and "prompts/plot-generator.md" in lines[0]


def test_the_tile_source_command_writes_the_verdict(tmp_path):
    new, prev, out = (tmp_path / name for name in ("new.py", "prev.py", "tiles.json"))
    new.write_text("x = 1\n", encoding="utf-8")
    prev.write_text('u = "https://tile.openstreetmap.org"\n', encoding="utf-8")
    argv = ["tile-source", "--source", str(new), "--prev", str(prev), "--language", "python", "--out", str(out)]
    assert contract_check.main(argv) == 0
    assert json.loads(out.read_text(encoding="utf-8")) == {"version": 1, "new": [], "prev": ["OpenStreetMap"]}
    out.unlink()
    new.unlink()
    assert contract_check.main(argv) == 1 and not out.exists()


def test_the_gate_reads_the_names_this_script_writes():
    assert tuple(contract_check.TILE_SOURCES) == regen_gate.TILE_PROVIDERS
    assert contract_check.TILE_VERDICT_VERSION == regen_gate.TILE_VERDICT_VERSION


def test_the_selfcheck_needs_the_sessions_regeneration_flag(tmp_path):
    """No default decides for a session that leaves the flag out: argparse refuses the call (exit 2)."""
    (tmp_path / "plot.R").write_text(R, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "selfcheck", "plot.R", "--spec-id", SPEC, "--language", "r"]
        + ["--library", "ggplot2"],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert result.returncode == 2
    assert "--regeneration" in result.stderr


@pytest.mark.parametrize(("value", "advisory"), [("True", True), ("TRUE", True), ("False", False), ("true", True)])
def test_the_regeneration_flag_takes_any_case(tmp_path, monkeypatch, value, advisory):
    """A session may write `True` for its IS_REGENERATION; only another word is refused."""
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "plots" / SPEC
    folder.mkdir(parents=True)
    (folder / "specification.md").write_text("## Data\n\n- `x` (numeric) - Values\n", encoding="utf-8")
    (tmp_path / "plot.R").write_text(R.replace("p <- ggplot(df", R_NO_BLOCK + "p <- ggplot(df"), encoding="utf-8")
    argv = ["selfcheck", "plot.R", "--spec-id", SPEC, "--language", "r", "--library", "ggplot2", "--regeneration"]
    assert contract_check.main([*argv, value]) == (0 if advisory else 1)
    with pytest.raises(SystemExit) as refused:
        contract_check.main([*argv, "yes"])
    assert refused.value.code == 2
