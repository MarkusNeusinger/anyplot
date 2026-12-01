"""anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys as _sys


# Remove this file's directory from sys.path so 'import pygal' finds the installed
# package instead of this file (which shares its name with the library).
_this_dir = os.path.dirname(os.path.abspath(__file__))
_sys.path[:] = [p for p in _sys.path if os.path.abspath(p or ".") != _this_dir]
del _this_dir, _sys

import numpy as np
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ARROW_FRAC, ARROW_SIZE, ARROW_HALF_WIDTH = 0.55, 0.34, 0.2  # arrowhead position, length, half-width
WAVE_AMPLITUDE, WAVE_LENGTH = 0.3, 0.5  # photon: height and period of the sine
COIL_RADIUS, COIL_PITCH = 0.3, 0.42  # gluon: width of the coil and its loop spacing
DASH = "34,26"  # scalar boson: dash pattern
LABEL_OFFSET = 0.55  # distance of a particle symbol from its line
GLYPH_SHIFT = np.array([-0.46, 0.38])  # where pygal's printed value lands relative to its point, in data units

# Data: gg -> H -> γγ, schematic layout (only which lines meet at which vertex carries meaning)
vertices = {
    "A": (2.8, 6.7),  # first top-quark triangle: two gluon vertices and the Higgs vertex
    "B": (2.8, 3.3),
    "C": (4.2, 5.0),
    "D": (5.8, 5.0),  # second triangle: Higgs vertex and the two photon vertices
    "E": (7.2, 6.7),
    "F": (7.2, 3.3),
}
outer = {"g1": (0.5, 8.9), "g2": (0.5, 1.1), "p1": (9.5, 8.9), "p2": (9.5, 1.1)}  # open ends of the external lines
# (kind, symbol, start, end): quark loops run A→C→B→A and D→E→F→D, one direction around each loop
propagators = [
    ("gluon", "g", outer["g1"], vertices["A"]),
    ("gluon", "g", outer["g2"], vertices["B"]),
    ("fermion", "t", vertices["A"], vertices["C"]),
    ("fermion", "t", vertices["C"], vertices["B"]),
    ("fermion", "t", vertices["B"], vertices["A"]),
    ("boson", "H", vertices["C"], vertices["D"]),
    ("fermion", "t", vertices["D"], vertices["E"]),
    ("fermion", "t", vertices["E"], vertices["F"]),
    ("fermion", "t", vertices["F"], vertices["D"]),
    ("photon", "γ", vertices["E"], outer["p1"]),
    ("photon", "γ", vertices["F"], outer["p2"]),
]
KINDS = {
    "fermion": "top quark t",
    "gluon": "gluon g",
    "boson": "Higgs H",
    "photon": "photon γ",
}  # legend, in series order


# Plot
def frame(p0, p1):
    """Unit vector along p0 -> p1, its left normal and the length."""
    d = np.array(p1) - np.array(p0)
    length = float(np.linalg.norm(d))
    u = d / length
    return u, np.array([-u[1], u[0]]), length


def line_points(kind, p0, p1):
    """Points of one propagator in the line style of its particle type, from p0 to p1 exactly."""
    u, n, length = frame(p0, p1)
    t = np.linspace(0, 1, 500)
    if kind == "photon":  # wavy: a sine whose whole periods end on the vertices
        waves = max(1, round(length / WAVE_LENGTH))
        pts = np.array(p0) + np.outer(t * length, u) + np.outer(WAVE_AMPLITUDE * np.sin(2 * np.pi * waves * t), n)
    elif kind == "gluon":  # curly: a coil, the along-line position runs back and forth
        loops = max(1, round(length / COIL_PITCH))
        phi = 2 * np.pi * loops * t
        along = t * length - 0.33 * COIL_PITCH * np.sin(phi)
        pts = np.array(p0) + np.outer(along, u) + np.outer(COIL_RADIUS * (1 - np.cos(phi)), n)
    else:
        return [tuple(p0), tuple(p1)]
    return [tuple(p) for p in pts]


def arrowhead(p0, p1):
    """Open V of the arrowhead on the line p0 -> p1, pointing along it, as one path that retraces the line."""
    u, n, length = frame(p0, p1)
    tip = np.array(p0) + ARROW_FRAC * length * u
    base = tip - ARROW_SIZE * u
    tip, wing_a, wing_b = tuple(tip), tuple(base + ARROW_HALF_WIDTH * n), tuple(base - ARROW_HALF_WIDTH * n)
    return [tip, wing_a, tip, wing_b, tip]


def symbol_point(kind, p0, p1, symbol, centre):
    """A point that prints the particle symbol beside its line: outside a quark loop, clear of a coil or wave."""
    u, n, length = frame(p0, p1)
    anchor = np.array(p0) + 0.5 * length * u
    if kind in ("photon", "gluon"):
        side, offset = -n, LABEL_OFFSET + 0.1
    else:
        side, offset = (n if np.dot(anchor - centre, n) >= 0 else -n), LABEL_OFFSET
    pos = anchor + offset * side + GLYPH_SHIFT  # pygal draws a printed value right of and below its point
    return {"value": tuple(pos), "formatter": lambda _, s=symbol: s, "node": {"r": 0}}


triangles = [[vertices[v] for v in "ABC"], [vertices[v] for v in "DEF"]]
series = {kind: [] for kind in KINDS}
for kind, symbol, p0, p1 in propagators:
    path = line_points(kind, p0, p1)
    if kind == "fermion":
        path = [path[0], *arrowhead(p0, p1), path[-1]]
    loop = next((tri for tri in triangles if p0 in tri and p1 in tri), triangles[0])
    series[kind] += [*path, (None, None), symbol_point(kind, p0, p1, symbol, np.mean(loop, axis=0)), (None, None)]

title = "gg → H → γγ · feynman-basic · python · pygal · anyplot.ai"
title_fs = round(66 * 67 / len(title)) if len(title) > 67 else 66
colors = IMPRINT_PALETTE[: len(KINDS)] + [INK]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(colors),
    value_colors=tuple(colors),
    opacity=1.0,
    opacity_hover=0.9,
    title_font_size=title_fs,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=52,
    value_font_size=84,
    stroke_width=9.0,
    legend_box_size=34,
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    x_title="Time →",
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    stroke=True,
    show_dots=True,
    dots_size=0,  # no dots on the lines; the points only carry the printed symbols
    print_values=True,
    allow_interruptions=True,  # a (None, None) point lifts the pen between propagators
    formatter=lambda _: "",
    margin_top=30,
    margin_bottom=170,
    margin_left=30,
    margin_right=30,
    range=(0.0, 10.0),
    xrange=(0.0, 10.0),
)

for kind, name in KINDS.items():
    chart.add(name, series[kind], stroke_style={"dasharray": DASH, "linecap": "round"} if kind == "boson" else None)
chart.add("Vertices", list(vertices.values()), stroke=False, show_dots=True, dots_size=26)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
