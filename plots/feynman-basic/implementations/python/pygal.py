""" anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: pygal 3.1.3 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-30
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
ARROW_FRAC, ARROW_SIZE, ARROW_HALF_WIDTH = 0.60, 0.34, 0.22  # arrowhead position, length, half-width
WAVES, WAVE_AMPLITUDE = 8, 0.45  # periods and height of the wavy photon line


def arrowhead(p_from, p_to):
    """Open V of the arrowhead on the line p_from -> p_to, pointing along it."""
    d = np.array(p_to) - np.array(p_from)
    u = d / np.linalg.norm(d)
    q = np.array([-u[1], u[0]])
    tip = np.array(p_from) + ARROW_FRAC * d
    base = tip - ARROW_SIZE * u
    tip, wing_a, wing_b = tuple(tip), tuple(base + ARROW_HALF_WIDTH * q), tuple(base - ARROW_HALF_WIDTH * q)
    return [tip, wing_a, tip, wing_b, tip]  # retraces the line, so the V hangs off it in one path


# Data: e⁻e⁺ → γ → μ⁻μ⁺, schematic layout (only which lines meet at which vertex carries meaning)
v1 = (3.0, 5.0)  # annihilation vertex
v2 = (7.0, 5.0)  # pair-creation vertex
ends = {"e⁻": (0.6, 9.0), "e⁺": (0.6, 1.0), "μ⁻": (9.4, 9.0), "μ⁺": (9.4, 1.0)}

# Plot
# Particle flows forward in time (left to right), antiparticle backward: arrows follow that.
# A None point lifts the pen, so each line and its open arrowhead are one series.
lines = {
    "e⁻": [ends["e⁻"], *arrowhead(ends["e⁻"], v1), v1],
    "e⁺": [ends["e⁺"], *arrowhead(v1, ends["e⁺"]), v1],
    "μ⁻": [v2, *arrowhead(v2, ends["μ⁻"]), ends["μ⁻"]],
    "μ⁺": [v2, *arrowhead(ends["μ⁺"], v2), ends["μ⁺"]],
}
t = np.linspace(0, 1, 400)
photon_x = v1[0] + t * (v2[0] - v1[0])
photon_y = v1[1] + WAVE_AMPLITUDE * np.sin(2 * np.pi * WAVES * t)

title = "e⁻e⁺ → γ → μ⁻μ⁺ · feynman-basic · python · pygal · anyplot.ai"
title_fs = round(66 * 67 / len(title)) if len(title) > 67 else 66
colors = IMPRINT_PALETTE[:4] + [IMPRINT_PALETTE[4], INK]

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
    stroke_width=10.0,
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
    formatter=lambda _: "",
    margin_top=30,
    margin_bottom=60,
    margin_left=30,
    margin_right=30,
    range=(0.0, 10.0),
    xrange=(0.0, 10.0),
)


def tag(point, text):
    """A point that prints a particle symbol beside it."""
    return {"value": point, "formatter": lambda _, s=text: s}


for particle, points in lines.items():
    # the symbol sits at the outer end of the line, the other points print nothing
    outer = ends[particle]
    labelled = [tag(p, particle) if p == outer else p for p in points]
    chart.add(f"{particle} fermion" if particle.endswith("⁻") else f"{particle} antifermion", labelled)
chart.add("γ photon", list(zip(photon_x.tolist(), photon_y.tolist(), strict=True)))
# The vertex dots; a third, dot-less point carries the photon symbol above the wave
photon_tag = {**tag(((v1[0] + v2[0]) / 2 - 0.15, v1[1] + 1.3), "γ"), "node": {"r": 0}}
chart.add("Vertices", [v1, v2, photon_tag], stroke=False, show_dots=True, dots_size=26)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
