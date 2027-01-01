"""anyplot.ai
nyquist-basic: Nyquist Plot for Control Systems
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Constants
CRITICAL_POINT = (-1.0, 0.0)  # the Nyquist criterion's critical point
WINDOW = 2.5  # half-width of the plot window on the real axis
Y_WINDOW = 2.25  # half-height: the plot area is wider than tall, this keeps one unit equally long on both axes
KEY_FREQUENCIES = [0.5, 0.75, 1.0, 1.414]  # rad/s annotated on the curve
ARROW_FREQUENCIES = [0.42, 0.62, 0.86]  # rad/s where a direction arrow sits

# Series colors: critical point takes semantic red (danger-marker exception), unit circle the muted anchor
CHART_COLORS = (
    IMPRINT_PALETTE[0],  # positive frequency curve
    IMPRINT_PALETTE[1],  # negative frequency mirror
    "#AE3030",  # critical point
    INK_MUTED,  # unit circle
    IMPRINT_PALETTE[3],  # frequency markers
    INK,  # anchor of the phase-crossover label (no dot)
    *[INK] * len(ARROW_FREQUENCIES),  # direction arrows, one series each, in the ink color
)

# Columns: set these to your table's column names
REAL = "Real"  # role: real
IMAGINARY = "Imaginary"  # role: imaginary
FREQUENCY = "Frequency (rad/s)"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Open-loop transfer function G(s) = 2 / [s(s+1)(s+2)] evaluated on s = jω
omega = np.logspace(-2, 2, 800)
s = 1j * omega
G = 2.0 / (s * (s + 1) * (s + 2))
df = pd.DataFrame({REAL: G.real, IMAGINARY: G.imag, FREQUENCY: omega})

# Plot: reads only df and the constants above
real_part = df[REAL].to_numpy()
imag_part = df[IMAGINARY].to_numpy()
omega = df[FREQUENCY].to_numpy()

# Mirror for negative frequencies (Nyquist contour reflection)
real_mirror = real_part[::-1]
imag_mirror = -imag_part[::-1]

# Title
title = "nyquist-basic · python · pygal · anyplot.ai"
title_fontsize = 66

# Style — canonical pygal sizing for 2400×2400 square canvas
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=CHART_COLORS,
    title_font_size=title_fontsize,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=40,
    value_colors=(INK,) * (6 + len(ARROW_FREQUENCIES)),
    stroke_width=10,
    opacity=0.9,
    opacity_hover=0.95,
)

# Chart — square 2400×2400 (spec requires 1:1 aspect ratio for unit circle)
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    x_title=REAL,
    y_title=IMAGINARY,
    show_legend=True,
    print_labels=True,
    legend_at_bottom=True,
    legend_box_size=36,
    dots_size=3,
    stroke=True,
    show_x_guides=True,
    show_y_guides=True,
    explicit_size=True,
    range=(-Y_WINDOW, Y_WINDOW),
    xrange=(-WINDOW, WINDOW),
)

# Positive frequency curve (main), only the part inside the plot window: pygal does not clip lines
visible = (np.abs(real_part) <= WINDOW) & (np.abs(imag_part) <= Y_WINDOW)
step = 4
nyquist_positive = [(float(real_part[i]), float(imag_part[i])) for i in range(0, len(omega), step) if visible[i]]
chart.add("G(jω), ω ≥ 0", nyquist_positive, show_dots=False, stroke_style={"width": 10})

# Negative frequency curve (mirror, dashed)
nyquist_negative = [
    (float(real_mirror[i]), float(imag_mirror[i])) for i in range(0, len(omega), step) if visible[len(omega) - 1 - i]
]
chart.add("G(jω), ω < 0", nyquist_negative, show_dots=False, stroke_style={"width": 5, "dasharray": "12,6"})

# Critical point (-1, 0) — semantic red, large marker
chart.add(
    "Critical Point (−1, 0)",
    [{"value": CRITICAL_POINT, "formatter": lambda _: "Critical point (−1, 0)"}],
    stroke=False,
    dots_size=28,
)

# Unit circle (reference, dashed muted)
circle_points = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 361, 3)]
chart.add("Unit Circle", circle_points, stroke=True, show_dots=False, stroke_style={"width": 4, "dasharray": "8,6"})

# Frequency annotations at key points along the positive-freq curve, printed as text next to the dot
freq_annotations = []
for ft in KEY_FREQUENCIES:
    idx = int(np.argmin(np.abs(omega - ft)))
    freq_annotations.append(
        {
            "value": (float(real_part[idx]), float(imag_part[idx])),
            "label": "" if ft == KEY_FREQUENCIES[-1] else f"ω = {ft:g}",
            "formatter": lambda pt, ft=ft: f"ω = {ft:g} rad/s: {pt[0]:.2f} {pt[1]:+.2f}j",
        }
    )
chart.add("Frequency ω (rad/s)", freq_annotations, stroke=False, dots_size=10)
# The phase-crossover label sits at x = -1/3, so pygal's start-anchored text would cross the vertical zero axis:
# an invisible anchor right of the axis carries it
chart.add(None, [{"value": (0.03, -0.16), "label": f"ω = {KEY_FREQUENCIES[-1]:g}"}], stroke=False, dots_size=0)

# Direction arrows: one connected chevron series per arrow (wing, tip, wing); only the first names the legend entry
arrow_scale = 0.13  # back-leg length (data units)
arrow_wing = 0.075  # half-width of arrowhead (data units)
direction_markers = []

for ao in ARROW_FREQUENCIES:
    idx = int(np.argmin(np.abs(omega - ao)))
    i0 = max(0, idx - 10)
    i1 = min(len(omega) - 1, idx + 10)
    dx = float(real_part[i1] - real_part[i0])
    dy = float(imag_part[i1] - imag_part[i0])
    length = math.sqrt(dx**2 + dy**2)
    if length < 1e-10:
        continue
    ux, uy = dx / length, dy / length  # unit forward vector
    px, py = -uy, ux  # perpendicular (90° CCW)
    tx = float(real_part[idx])
    ty = float(imag_part[idx])
    chevron = [
        (tx - arrow_scale * ux + arrow_wing * px, ty - arrow_scale * uy + arrow_wing * py),
        (tx, ty),
        (tx - arrow_scale * ux - arrow_wing * px, ty - arrow_scale * uy - arrow_wing * py),
    ]
    chart.add(None if direction_markers else "→ ω direction", chevron, show_dots=False, stroke_style={"width": 10})
    direction_markers.append(chevron)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
