""" anyplot.ai
scatter-color-mapped: Color-Mapped Scatter Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
"""

import os
import sys
from itertools import pairwise


# Prevent importing local pygal.py file
sys.path = [p for p in sys.path if not p.endswith("/implementations/python")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (categorical; this plot uses the continuous ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks: (position, hex) stops, low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
N_BINS = 6  # pygal has no color bar: the ramp is cut into bins, one legend entry each

# Columns: set these to your table's column names
GRID_X = "Grid X position (m)"  # role: x
GRID_Y = "Grid Y position (m)"  # role: y
TEMPERATURE = "Temperature (°C)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("sensors.csv")
np.random.seed(42)
n_points = 100
grid_x = np.random.uniform(0, 100, n_points)
grid_y = np.random.uniform(0, 100, n_points)
# Temperature rises toward the center of the grid, with noise
center_dist = np.sqrt((grid_x - 50) ** 2 + (grid_y - 50) ** 2)
df = pd.DataFrame(
    {GRID_X: grid_x, GRID_Y: grid_y, TEMPERATURE: 35 - 0.3 * center_dist + np.random.normal(0, 3, n_points)}
)

# Plot: reads only df and the constants above
temp_min, temp_max = df[TEMPERATURE].min(), df[TEMPERATURE].max()
bin_edges = np.linspace(temp_min, temp_max, N_BINS + 1)
bin_indices = np.clip(np.digitize(df[TEMPERATURE], bin_edges[:-1]) - 1, 0, N_BINS - 1)
bin_colors = [ramp_color(SEQ_MARKS, (i + 0.5) / N_BINS) for i in range(N_BINS)]

title = "scatter-color-mapped · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(bin_colors),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity=1,
    opacity_hover=1,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=GRID_X,
    y_title=GRID_Y,
    show_dots=True,
    dots_size=16,
    stroke=False,
    show_x_guides=True,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=36,
    truncate_legend=-1,
    # a thin page-colored ring keeps the dots at both ends of the ramp visible on either page
    css=["file://style.css", "file://graph.css", f"inline:.dot {{ stroke: {PAGE_BG}; stroke-width: 2px; }}"],
)

# One series per bin, so each ramp step gets a legend entry that names the variable
unit_name = TEMPERATURE.split(" (")[0]
for i in range(N_BINS):
    mask = bin_indices == i
    if mask.any():
        points = list(zip(df[GRID_X][mask].tolist(), df[GRID_Y][mask].tolist(), strict=True))
        chart.add(
            f"{unit_name} {bin_edges[i]:.0f}–{bin_edges[i + 1]:.0f} °C",
            points,
            formatter=lambda v: f"x {v[0]:.1f} m, y {v[1]:.1f} m",
        )

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
