""" anyplot.ai
line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""

import os
import time
from pathlib import Path

import numpy as np
from bokeh.io import output_file, save
from bokeh.models import HoverTool, Label, Span, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Data — d7 (Co2+) in an octahedral field, Racah C/B = 4.633
racah_b = 1.0
racah_c = 4.633 * racah_b
field_strength = np.linspace(0.0, 40.0, 401)  # delta_o / B
dq = field_strength / 10.0  # delta_o = 10 Dq
sqrt2, sqrt3 = np.sqrt(2.0), np.sqrt(3.0)

# Tanabe-Sugano matrices for d7: one symmetry/multiplicity block each, given as
# (diagonal, upper-triangle couplings) in units of B at the chosen C/B.
ts_blocks = {
    "quartet_t1": ([2 * dq - 3 * racah_b, -8 * dq - 12 * racah_b], {(0, 1): 6 * racah_b}),
    "doublet_e": (
        [
            12 * dq - 6 * racah_b + 3 * racah_c,
            2 * dq + 8 * racah_b + 6 * racah_c,
            2 * dq - racah_b + 3 * racah_c,
            -18 * dq - 8 * racah_b + 4 * racah_c,
        ],
        {
            (0, 1): -6 * sqrt2 * racah_b,
            (0, 2): -3 * sqrt2 * racah_b,
            (1, 2): 10 * racah_b,
            (1, 3): sqrt3 * (2 * racah_b + racah_c),
            (2, 3): 2 * sqrt3 * racah_b,
        },
    ),
    "doublet_t1": (
        [
            12 * dq - 6 * racah_b + 3 * racah_c,
            2 * dq + 3 * racah_c,
            2 * dq - 6 * racah_b + 3 * racah_c,
            -8 * dq - 6 * racah_b + 3 * racah_c,
            -8 * dq - 2 * racah_b + 3 * racah_c,
        ],
        {
            (0, 1): -3 * racah_b,
            (0, 2): 3 * racah_b,
            (0, 4): -2 * sqrt3 * racah_b,
            (1, 2): -3 * racah_b,
            (1, 3): 3 * racah_b,
            (1, 4): 3 * sqrt3 * racah_b,
            (2, 3): -3 * racah_b,
            (2, 4): -sqrt3 * racah_b,
            (3, 4): 2 * sqrt3 * racah_b,
        },
    ),
    "doublet_t2": (
        [
            12 * dq + 5 * racah_c,
            2 * dq - 6 * racah_b + 3 * racah_c,
            2 * dq + 4 * racah_b + 3 * racah_c,
            -8 * dq + 6 * racah_b + 5 * racah_c,
            -8 * dq - 2 * racah_b + 3 * racah_c,
        ],
        {
            (0, 1): -3 * sqrt3 * racah_b,
            (0, 2): -5 * sqrt3 * racah_b,
            (0, 3): 4 * racah_b + 2 * racah_c,
            (0, 4): 2 * racah_b,
            (1, 2): 3 * racah_b,
            (1, 3): -3 * sqrt3 * racah_b,
            (1, 4): -3 * sqrt3 * racah_b,
            (2, 3): -sqrt3 * racah_b,
            (2, 4): sqrt3 * racah_b,
            (3, 4): 10 * racah_b,
        },
    ),
}

# Diagonalize every block over the whole field range at once; eigvalsh returns
# ascending levels, so terms of one symmetry avoid each other instead of crossing.
levels = {}
for name, (diagonal, couplings) in ts_blocks.items():
    matrix = np.zeros((field_strength.size, len(diagonal), len(diagonal)))
    for index, element in enumerate(diagonal):
        matrix[:, index, index] = element
    for (row, column), element in couplings.items():
        matrix[:, row, column] = matrix[:, column, row] = element
    levels[name] = np.linalg.eigvalsh(matrix)

# The ground term switches from high-spin 4T1g to low-spin 2Eg at the crossover
ground = np.minimum(levels["quartet_t1"][:, 0], levels["doublet_e"][:, 0])
crossover = np.interp(0.0, levels["quartet_t1"][:, 0] - levels["doublet_e"][:, 0], field_strength)

# Term groups, one colour each: multiplicity, letter, subscript, root labels, energies (roots x fields).
# All 20 terms of d7 are kept; the roots of one block come ascending from eigvalsh.
term_groups = (
    ("4", "T", "1g", ("(F)", "(P)"), levels["quartet_t1"].T),
    ("4", "T", "2g", ("",), (2 * dq - 15 * racah_b)[None]),
    ("4", "A", "2g", ("",), (12 * dq - 15 * racah_b)[None]),
    ("2", "E", "g", ("(1)", "(2)", "(3)", "(4)"), levels["doublet_e"].T),
    ("2", "T", "1g", ("(1)", "(2)", "(3)", "(4)", "(5)"), levels["doublet_t1"].T),
    ("2", "T", "2g", ("(1)", "(2)", "(3)", "(4)", "(5)"), levels["doublet_t2"].T),
    ("2", "A", "1g", ("",), (2 * dq - 11 * racah_b + 3 * racah_c)[None]),
    ("2", "A", "2g", ("",), (2 * dq + 9 * racah_b + 3 * racah_c)[None]),
)
energy_max = 100.0  # upper end of the E/B axis
field_max = field_strength[-1]
label_gap = 3.3  # minimum spacing of labels in E/B (right) and Δₒ/B (top)

# Every curve as (colour, spin-allowed, typeset label, field, energy); curves leaving the axis are cut at its top
curves = []
for group, (multiplicity, letter, subscript, roots, energies) in enumerate(term_groups):
    for root, energy in zip(roots, energies, strict=True):
        xs, ys = field_strength, energy - ground
        if ys.max() > energy_max:
            cut = int(np.argmax(ys > energy_max))
            xs = np.append(xs[:cut], np.interp(energy_max, ys[cut - 1 : cut + 1], xs[cut - 1 : cut + 1]))
            ys = np.append(ys[:cut], energy_max)
        label = rf"$$^{{{multiplicity}}}\mathrm{{{letter}}}_{{{subscript}}}\mathrm{{{root}}}$$"
        curves.append((group, multiplicity == "4", label, xs, ys, f"{multiplicity}{letter}{subscript}{root}"))

# Plot — Imprint colour per term group
curves = [(IMPRINT_PALETTE[g], *rest) for g, *rest in curves]

# Label stations: 16 curves end at the right edge, 4 leave through the top; spread each row where they crowd
right = [c for c in curves if c[3][-1] >= field_max]
top = [c for c in curves if c[3][-1] < field_max]
right_pos = np.array([c[4][-1] for c in right])
top_pos = np.array([c[3][-1] for c in top])
for pos, order, gap in ((right_pos, np.argsort(right_pos), label_gap), (top_pos, np.argsort(top_pos), 4.6)):
    for _ in range(500):
        for lower, upper in zip(order[:-1], order[1:], strict=True):
            shortfall = gap - (pos[upper] - pos[lower])
            if shortfall > 0:
                pos[lower] -= shortfall / 2
                pos[upper] += shortfall / 2

# Figure — square canvas; the frame extends past both axes so the labels and their leaders stay inside it
label_field = field_max + 2.2
label_energy = energy_max + 3.4
p = figure(
    width=2400,
    height=2400,
    title="line-tanabe-sugano · python · bokeh · anyplot.ai",
    x_axis_label="Ligand-field strength Δₒ / B",
    y_axis_label="Term energy E / B",
    x_range=(0.0, field_max + 7.8),
    y_range=(-1.5, energy_max + 12.0),
    toolbar_location=None,
    min_border_bottom=170,
    min_border_left=190,
    min_border_top=220,
    min_border_right=60,
)

curve_glyphs = []
for color, spin_allowed, _, xs, ys, name in curves:
    glyph = p.line(
        xs,
        ys,
        line_color=color,
        line_width=12 if spin_allowed else 7,
        line_dash="solid" if spin_allowed else [22, 16],
        line_cap="round",
        name=name,
    )
    curve_glyphs.append(glyph)

# The lowest right-edge label would be clipped by the frame bottom: lift it so it stays whole
right_pos[[c[5] for c in right].index("2Eg(1)")] += 1.5

# Term labels at the end of their own curve, each joined to it by a thin leader
for (color, _, label, xs, ys, _name), place in zip(right, right_pos, strict=True):
    p.line([xs[-1], label_field - 0.3], [ys[-1], place], line_color=color, line_width=3)
    p.add_layout(
        Label(x=label_field, y=place, text=label, text_color=color, text_font_size="30pt", text_baseline="middle")
    )
for (color, _, label, xs, ys, _name), place in zip(top, top_pos, strict=True):
    p.line([xs[-1], place], [ys[-1], label_energy - 0.4], line_color=color, line_width=3)
    p.add_layout(
        Label(
            x=place,
            y=label_energy,
            text=label,
            text_color=color,
            text_font_size="30pt",
            text_align="center",
            text_baseline="bottom",
        )
    )

# Crossover: every curve kinks here because the reference ground term changes
p.add_layout(
    Span(
        location=crossover, dimension="height", line_color=INK_SOFT, line_dash=[26, 18], line_width=7, level="underlay"
    )
)
p.add_layout(
    Label(
        x=crossover - 0.6,
        y=label_energy + 3.0,
        text=f"high-spin → low-spin crossover at Δₒ/B = {crossover:.1f}",
        text_color=INK_MUTED,
        text_font_size="30pt",
        text_align="right",
        text_baseline="middle",
    )
)

# Style
p.add_tools(
    HoverTool(
        tooltips=[("Term", "$name"), ("Δₒ/B", "$x{0.0}"), ("E/B", "$y{0.0}")],
        line_policy="interp",
        renderers=curve_glyphs,
    )
)
p.add_layout(
    Title(
        text="d⁷ octahedral (Co²⁺), C/B = 4.63 · solid: spin-allowed quartets · dashed: spin-forbidden doublets",
        text_color=INK_SOFT,
        text_font_size="34pt",
        text_font_style="normal",
    ),
    "above",
)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.standoff = 26
p.axis.axis_label_text_color = INK
p.axis.axis_label_text_font_size = "42pt"
p.axis.axis_label_text_font_style = "normal"
p.axis.axis_label_standoff = 30
p.axis.major_label_text_color = INK_SOFT
p.axis.major_label_text_font_size = "34pt"
p.axis.major_label_standoff = 20
p.axis.axis_line_color = INK_SOFT
p.axis.axis_line_width = 3
p.axis.major_tick_line_color = INK_SOFT
p.axis.minor_tick_line_color = None
p.xaxis.ticker = list(np.arange(0.0, field_max + 1, 5.0))
p.yaxis.ticker = list(np.arange(0.0, energy_max + 1, 10.0))
p.xaxis.bounds = p.ygrid.bounds = (0.0, field_max)
p.yaxis.bounds = p.xgrid.bounds = (0.0, energy_max)
p.grid.grid_line_color = INK
p.grid.grid_line_alpha = 0.15
p.grid.grid_line_width = 3

# Save — interactive HTML plus a headless-Chrome screenshot for the gallery PNG
output_file(f"plot-{THEME}.html")
save(p)

W, H = 2400, 2400
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(6)  # let bokeh render the canvas and MathJax typeset the term labels
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
