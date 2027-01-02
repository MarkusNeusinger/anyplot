"""anyplot.ai
polar-scatter: Polar Scatter Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SPOKE_STEP = 45  # degrees between angular ticks
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]  # names of the spokes, clockwise from the top
PLOT_ASPECT = 1730 / 1625  # plot area width over height in pixels; x range widened by it keeps the rings circular
PLOT_HEIGHT_PX = 1891  # plot area height in pixels, for converting label widths to data units
LABEL_OFFSET_PX = 44  # where pygal puts a label's text relative to its point (measured in the render)
CHAR_WIDTH_PX = 26.5  # width of one monospace character at the 44 px label size
FILL_ALPHA = "0.72"  # legend squares and dots share it, so overlapping dots read darker

# Columns: set these to your table's column names
THETA = "Wind direction (°)"  # role: theta
RADIUS = "Wind speed (m/s)"  # role: radius
PERIOD = "Time of day"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
np.random.seed(42)
n_morning, n_afternoon, n_evening = 35, 40, 35

# Morning: winds around 315°, afternoon around 45°, evening around 180°
morning_angles = np.random.normal(315, 30, n_morning) % 360
morning_speeds = np.random.uniform(6, 15, n_morning)
afternoon_angles = np.random.normal(45, 35, n_afternoon) % 360
afternoon_speeds = np.random.uniform(8, 18, n_afternoon)
evening_angles = np.random.normal(180, 25, n_evening) % 360
evening_speeds = np.random.uniform(5, 12, n_evening)

df = pd.DataFrame(
    {
        THETA: np.concatenate([morning_angles, afternoon_angles, evening_angles]),
        RADIUS: np.concatenate([morning_speeds, afternoon_speeds, evening_speeds]),
        PERIOD: ["Morning"] * n_morning + ["Afternoon"] * n_afternoon + ["Evening"] * n_evening,
    }
)

# Plot: polar frame (rings and spokes) and markers are all XY series
raw_step = df[RADIUS].max() / 4
magnitude = 10 ** math.floor(math.log10(raw_step))
ring_step = magnitude * min(m for m in (1, 2, 5, 10) if m * magnitude >= raw_step)  # about four rings
rim = (math.floor(df[RADIUS].max() / ring_step) + 1) * ring_step
reach = rim * 1.13  # room outside the rim for the compass names (rings about 1,670 px across)
rings = [ring_step * k for k in range(1, round(rim / ring_step) + 1)]
spokes = list(range(0, 360, SPOKE_STEP))
groups = list(dict.fromkeys(df[PERIOD]))


def to_xy(theta_deg, radius):
    """Polar to Cartesian as a compass: 0° at the top, angles run clockwise."""
    t = math.radians(theta_deg)
    return (radius * math.sin(t), radius * math.cos(t))


def centered(point, text):
    """Label dict with its text centered on the point.

    pygal starts a label's text LABEL_OFFSET_PX right of and below its point: move back by that and half the width.
    """
    px_per_unit = PLOT_HEIGHT_PX / (2 * reach)
    dx = (LABEL_OFFSET_PX + len(text) * CHAR_WIDTH_PX / 2) / px_per_unit
    dy = LABEL_OFFSET_PX / px_per_unit
    return {"value": (point[0] - dx, point[1] + dy), "label": text}


def hover_text(point):
    """Tooltip text from a plotted point: whole degrees, speed with one decimal."""
    if not all(math.isfinite(v) for v in point):
        return "no value"
    bearing = round(math.degrees(math.atan2(point[0], point[1])) % 360) % 360
    return f"{bearing}°, {math.hypot(*point):.1f} m/s"


circle = np.arange(0, 361, 2)
frame_colors = [INK_MUTED] * (len(rings) + len(spokes))

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(["transparent"] + IMPRINT_PALETTE[: len(groups)] + frame_colors + [INK_MUTED]),
    title_font_size=64,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=48,
    value_font_size=44,
    value_label_font_size=44,
    value_colors=tuple([INK_MUTED] * (len(groups) + 1 + len(frame_colors) + 1)),
    opacity=FILL_ALPHA,
    dot_opacity=FILL_ALPHA,
    opacity_hover="1",
    stroke_width=3,
)

chart = pygal.XY(
    style=style,
    width=2400,
    height=2400,
    title="polar-scatter · python · pygal · anyplot.ai",
    x_title=f"{RADIUS} · {THETA}",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4.5,
    legend_box_size=34,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_minor_x_labels=False,
    show_minor_y_labels=False,
    print_labels=True,
    xrange=(-reach * PLOT_ASPECT, reach * PLOT_ASPECT),
    range=(-reach, reach),
    stroke=False,
    dots_size=15,
    margin=40,
    margin_left=150,
    margin_right=150,
)

# Empty first entry: pygal left-aligns its legend columns, so one blank column centers the three names
chart.add(" ", [])
for group in groups:
    sub = df[df[PERIOD] == group]
    chart.add(group, [to_xy(t, r) for t, r in zip(sub[THETA], sub[RADIUS], strict=True)], formatter=hover_text)

# Frame: rings, spokes (no legend entry: title None) and their labels
for ring in rings:
    chart.add(None, [to_xy(t, ring) for t in circle], stroke=True, show_dots=False, stroke_style={"width": 2})
for spoke in spokes:
    chart.add(None, [to_xy(spoke, 0), to_xy(spoke, rim)], stroke=True, show_dots=False, stroke_style={"width": 2})

chart.add(
    None,
    [centered(to_xy(s, rim * 1.11), COMPASS[i]) for i, s in enumerate(spokes)]
    + [centered(to_xy(112.5, ring - ring_step * 0.22), f"{ring:g}") for ring in rings],
    stroke=False,
    dots_size=0.01,
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
