"""anyplot.ai
polar-basic: Basic Polar Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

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

# Imprint palette: first series is always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
BEARING = "Bearing (°)"  # role: theta
REACH = "Reach (m)"  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("sprinkler.csv")
bearing = np.arange(0, 360, 15)
reach = 8 + 6 * ((1 + np.cos(np.radians(bearing - 135))) / 2) ** 4  # 14 m to the southeast, 8 m to the northwest
df = pd.DataFrame({BEARING: bearing, REACH: reach.round(1)})

# Plot
# Pygal's Radar runs counterclockwise and draws its rings as polygons with one corner per category. A fine
# one-degree grid (360 categories, clockwise from north) makes the rings round, and the readings sit on it.
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
GRID_STEP = 1
n_grid = 360 // GRID_STEP
slot = ((-df[BEARING]) % 360 // GRID_STEP).astype(int)  # grid position of each reading, clockwise
spoke_every = int(round(360 / len(df)))
compass_every = 45

labels = [""] * n_grid  # minor positions: no spoke, no text
major = []
for i in range(n_grid):
    deg = (-i * GRID_STEP) % 360
    if deg % compass_every == 0:
        labels[i] = COMPASS[deg // compass_every]
        major.append(labels[i])
    elif deg % spoke_every == 0:
        labels[i] = " "  # a spoke without text
        major.append(labels[i])

series = [0.0] * n_grid
for s, b, r in zip(slot, df[BEARING], df[REACH], strict=True):
    series[s] = {"value": float(r), "label": f"{int(b)}°", "formatter": lambda v: f"{v:.1f} m"}
# Between the readings the line runs straight along the angle
known = sorted(int(s) for s in slot)
vals = {int(s): float(r) for s, r in zip(slot, df[REACH], strict=True)}
for a, b in zip(known, known[1:] + [known[0] + n_grid], strict=True):
    for k in range(a + 1, b):
        series[k % n_grid] = vals[a] + (vals[b % n_grid] - vals[a]) * (k - a) / (b - a)

RING_SIZE = 56
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=44,
    label_font_size=RING_SIZE,
    major_label_font_size=RING_SIZE,
    tooltip_font_size=RING_SIZE,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=5,
    stroke_opacity="1",
    opacity="0.25",
    opacity_hover="0.4",
)

chart = pygal.Radar(
    style=custom_style,
    width=2400,
    height=2400,
    title="Sprinkler Reach in Wind (m) · polar-basic · python · pygal · anyplot.ai",
    show_legend=False,
    fill=False,
    dots_size=9,
    show_only_major_dots=True,
    show_minor_x_labels=False,
    show_y_guides=True,
    x_label_rotation=0.001,  # upright letters
    inner_radius=0.0,
    margin_top=100,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.axis.x.web .guides path {{ stroke: {INK_MUTED}; stroke-opacity: 0.45; stroke-width: 2; }}",
        f"inline:.axis.y.web .guides path {{ stroke: {INK_MUTED}; stroke-opacity: 0.8; stroke-width: 2.5; }}",
    ],
)

chart.x_labels = labels
chart.x_labels_major = major
chart.y_labels = [5, 10, 15]
chart.add(REACH, series)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
