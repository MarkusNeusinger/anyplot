""" anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-05
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per ring in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal
UNIT = "Unit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
df = pd.DataFrame(
    {METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 25, 9], GOAL: [600, 30, 12], UNIT: ["kcal", "min", "hr"]}
)

# Plot: reads only df and the constants above
n = len(df)
metrics = df[METRIC].astype(str).tolist()
fractions = (df[VALUE] / df[GOAL]).clip(upper=1.0).to_numpy(dtype=float, na_value=np.nan)
# One palette position per ring in order; past eight rings the positions repeat
ring_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n)]


def blank(_):
    """The ring series print no values."""
    return ""


def tint(color, share):
    """The ring color laid over the page at the given share: the track's faint tone."""
    mix = [round(int(color[i : i + 2], 16) * share + int(PAGE_BG[i : i + 2], 16) * (1 - share)) for i in (1, 3, 5)]
    return "#" + "".join(f"{c:02X}" for c in mix)


W, H = 2400, 2400
PLOT_SIDE = 2100  # px of the square plot area, set by the margins below
STROKE = 140  # px, equal for every ring
GAP = 24  # px between neighbouring rings
PX = 2 / PLOT_SIDE  # data units per px: the axes run from -1 to 1
outer_r = 1 - (STROKE / 2 + 8) * PX
radii = [outer_r - i * (STROKE + GAP) * PX for i in range(n)]

# Every ring is a polar curve starting at 12 o'clock and running clockwise
full_turn = np.linspace(0, 2 * math.pi, 361)

# Center headline, one row per ring: the percentage in the ring's color over its name, value and goal
best = int(np.nanargmax(fractions))
VALUE_FS, NAME_FS = 66, 44
ROW_PX, NAME_DROP_PX = 185, 76
first_baseline = -(n - 1) * ROW_PX / 2 - 12  # px from the center, centers the stack
pct_texts = ["–" if np.isnan(f) else f"{f * 100:.0f}%" for f in fractions]
name_texts = [f"{m} · {v:g}/{g:g} {u}" for m, v, g, u in zip(metrics, df[VALUE], df[GOAL], df[UNIT], strict=True)]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    # Series order: n tracks, n arcs, n percentages, one series of names
    colors=[tint(c, 0.2) for c in ring_colors] + ring_colors + ring_colors + [INK_MUTED],
    value_colors=[None] * (2 * n) + ring_colors + [INK_MUTED],
    font_family="DejaVu Sans, Arial, sans-serif",
    title_font_size=50,
    value_font_size=VALUE_FS,
    tooltip_font_size=40,
    stroke_width=STROKE,
    stroke_width_hover=STROKE,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
)

# Center every printed value on its anchor, set the names smaller, and bold the ring furthest along
center_css = (
    "inline:.text-overlay text { text-anchor: middle; }"
    f" .text-overlay .serie-{3 * n} text {{ font-size: {NAME_FS}px; }}"
    f" .text-overlay .serie-{2 * n + best} text {{ font-weight: bold; }}"
)


def label_anchor(baseline_px):
    """pygal prints a value one font size right of and 4/3 font size below its point: undo that offset."""
    return (-VALUE_FS * PX, -(baseline_px - VALUE_FS * 4 / 3) * PX)


chart = pygal.XY(
    width=W,
    height=H,
    style=custom_style,
    css=["file://style.css", "file://graph.css", center_css],
    title="Daily Fitness Goals · gauge-activity-rings · python · pygal · anyplot.ai",
    range=(-1, 1),
    xrange=(-1, 1),
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_dots=False,
    print_values=True,
    show_legend=False,  # the center rows name every ring in its own color
    margin_left=150,
    margin_right=150,
    margin_top=110,
    margin_bottom=110,
    spacing=30,
)

# Tracks: the full circle of every ring in its faint tone, drawn first so the arcs sit on top
for name, r in zip(name_texts, radii, strict=True):
    chart.add(f"{name} (goal)", [(r * math.sin(a), r * math.cos(a)) for a in full_turn], formatter=blank)

# Progress arcs: the share value / goal of a full turn, with rounded caps
for name, frac, r in zip(name_texts, fractions, radii, strict=True):
    turn = frac * 2 * math.pi
    sweep = np.append(full_turn[full_turn < turn], turn) if frac > 0 else []
    chart.add(
        name, [(r * math.sin(a), r * math.cos(a)) for a in sweep], formatter=blank, stroke_style={"linecap": "round"}
    )

# Center rows: one percentage series per ring for its color, then one series of names
for i, pct in enumerate(pct_texts):
    chart.add(
        None,
        [label_anchor(first_baseline + i * ROW_PX)],
        formatter=lambda _, p=pct: p,
        stroke=False,
        show_dots=True,
        dots_size=0,
    )
chart.add(
    None,
    [label_anchor(first_baseline + i * ROW_PX + NAME_DROP_PX) for i in range(n)],
    formatter=lambda _, index: name_texts[index],
    stroke=False,
    show_dots=True,
    dots_size=0,
)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
