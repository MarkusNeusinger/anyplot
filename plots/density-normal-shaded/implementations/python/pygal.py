""" anyplot.ai
density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy import stats


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the distribution and the cut-off that the shaded upper tail starts at
MEAN = 36.0  # mean line-haul transit time (hours)
SD = 4.0  # standard deviation of the transit time (hours)
CUTOFF = 44.0  # promised delivery time; later arrivals are late

# Columns: set these to your table's column names
TRANSIT_TIME = "Line-haul transit time (hours)"  # role: x
DENSITY = "Probability density"  # role: density

# Data: replace this block with your own table, for example df = pd.read_csv("normal_curve.csv")
grid = np.union1d(np.linspace(MEAN - 4 * SD, MEAN + 4 * SD, 400), [CUTOFF])
df = pd.DataFrame({TRANSIT_TIME: grid, DENSITY: stats.norm.pdf(grid, MEAN, SD)})

# Plot: reads only df and the constants above
curve = df.dropna(subset=[TRANSIT_TIME, DENSITY]).sort_values(TRANSIT_TIME)
tail = curve[curve[TRANSIT_TIME] >= CUTOFF]
p_late = stats.norm.sf(CUTOFF, MEAN, SD)
peak = curve[DENSITY].max()
cutoff_density = stats.norm.pdf(CUTOFF, MEAN, SD)
x_min, x_max = curve[TRANSIT_TIME].min(), curve[TRANSIT_TIME].max()
sd_steps = [MEAN + k * SD for k in range(-4, 5) if x_min <= MEAN + k * SD <= x_max]
tail_label_x = CUTOFF + (x_max - CUTOFF) * 0.08

title = "density-normal-shaded · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=[IMPRINT_PALETTE[0], IMPRINT_PALETTE[0], INK_MUTED, INK],
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    value_label_font_size=48,
    stroke_width=5,
    value_colors=(INK, INK, INK, INK),
    opacity=".7",
    opacity_hover=".85",
    stroke_opacity="1",
    stroke_opacity_hover="1",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=TRANSIT_TIME,
    y_title=DENSITY,
    show_dots=False,
    show_x_guides=False,
    show_y_guides=True,
    range=(0, peak * 1.12),
    xrange=(x_min, x_max),
    x_labels=sd_steps,
    x_value_formatter=lambda v: f"{v:g} h",
    value_formatter=lambda v: f"{v:.3f}",
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=40,
    margin_bottom=40,
    margin_left=60,
    margin_right=100,
    truncate_label=-1,
    print_labels=True,
)

chart.add(
    f"Normal curve (mean {MEAN:g} h, SD {SD:g} h)",
    list(zip(curve[TRANSIT_TIME], curve[DENSITY], strict=True)),
    stroke_style={"width": 6},
)
chart.add(
    f"Late, beyond {CUTOFF:g} h: P = {p_late:.4f}",
    list(zip(tail[TRANSIT_TIME], tail[DENSITY], strict=True)),
    fill=True,
    stroke_style={"width": 4},
)
chart.add(
    None,
    [{"value": (tail_label_x, cutoff_density + peak * 0.12), "label": f"P(late) = {p_late:.2%}"}],
    stroke=False,
    show_dots=True,
    dots_size=0,
)
chart.add(
    f"Promised delivery: {CUTOFF:g} h",
    [(CUTOFF, 0), (CUTOFF, peak * 1.12)],
    stroke_style={"width": 4, "dasharray": "18, 12"},
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
