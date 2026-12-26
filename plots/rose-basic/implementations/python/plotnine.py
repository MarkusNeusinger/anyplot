"""anyplot.ai
rose-basic: Basic Rose Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import math
import os
import sys


# Remove this file's own directory from sys.path so that "plotnine" resolves
# to the installed library rather than this file (Python 3.13 naming-collision fix).
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.realpath(p) != os.path.realpath(_script_dir)]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
# Imprint sequential ramp for marks, as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
MONTH = "Month"  # role: category
COUNT = "Swallows counted"  # role: value
# Derived tables below the Data block
X, Y = "x", "y"  # role: extra
GROUP = "group"  # role: extra
LABEL = "label"  # role: extra
ORDER = "order"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("rainfall.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        COUNT: [0, 0, 40, 320, 400, 470, 520, 970, 910, 370, 0, 0],
    }
)

# Plot: reads only df and the constants above
months = df[MONTH].tolist()
n = len(df)
sector = 2 * math.pi / n
# Radial scale: about five rings at a round step, the outer one at or above the largest value
vmax = max(float(df[COUNT].max()), 1.0)
step = next(m * 10**e for e in range(-3, 12) for m in (1, 2, 5) if m * 10**e >= vmax / 5)
ring_max = step * math.ceil(vmax / step)
rings = np.arange(step, ring_max + step / 2, step)

# Wedge polygons. Radius is proportional to the count (not area); the fill follows the count too.
n_arc_points = 30
gap = 0.004
wedge_rows = []
for i, (month, value) in enumerate(zip(df[MONTH], df[COUNT], strict=True)):
    start_angle = math.pi / 2 - i * sector - gap
    end_angle = math.pi / 2 - (i + 1) * sector + gap
    wedge_rows.append({X: 0, Y: 0, GROUP: month, COUNT: value, ORDER: 0})
    for j, angle in enumerate(np.linspace(start_angle, end_angle, n_arc_points)):
        wedge_rows.append(
            {X: value * math.cos(angle), Y: value * math.sin(angle), GROUP: month, COUNT: value, ORDER: j + 1}
        )
    wedge_rows.append({X: 0, Y: 0, GROUP: month, COUNT: value, ORDER: n_arc_points + 1})
wedge_df = pd.DataFrame(wedge_rows)

# Radial gridlines (circles)
grid_angles = np.linspace(0, 2 * math.pi, 101)
grid_df = pd.DataFrame(
    [
        {X: radius * math.cos(angle), Y: radius * math.sin(angle), GROUP: radius}
        for radius in rings
        for angle in grid_angles
    ]
)

# Spoke lines from center to edge
spoke_rows = []
for i in range(n):
    angle = math.pi / 2 - i * sector
    spoke_rows.append({X: 0, Y: 0, GROUP: i})
    spoke_rows.append({X: ring_max * math.cos(angle), Y: ring_max * math.sin(angle), GROUP: i})
spoke_df = pd.DataFrame(spoke_rows)

# Month labels positioned outside the chart
label_df = pd.DataFrame(
    [
        {
            LABEL: month,
            X: ring_max * 1.1 * math.cos(math.pi / 2 - (i + 0.5) * sector),
            Y: ring_max * 1.1 * math.sin(math.pi / 2 - (i + 0.5) * sector),
        }
        for i, month in enumerate(months)
    ]
)

# Ring numbers on the boundary between the last and the first sector
value_label_df = pd.DataFrame(
    {LABEL: [f"{r:,.0f}" if r >= 1 else f"{r:g}" for r in rings], X: 0.0, Y: rings.astype(float)}
)

# The outer ring spans 80 % of the canvas width; the panel is a little shorter to leave room for the title
x_limit = ring_max / 0.8
y_limit = x_limit * 0.93
plot = (
    ggplot()
    + geom_path(aes(x=X, y=Y, group=GROUP), data=grid_df, color=INK_SOFT, size=0.4, alpha=0.3)
    + geom_path(aes(x=X, y=Y, group=GROUP), data=spoke_df, color=INK_SOFT, size=0.3, alpha=0.12)
    + geom_polygon(aes(x=X, y=Y, fill=COUNT, group=GROUP), data=wedge_df, color=PAGE_BG, size=0.15)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=label_df, size=11, fontweight="bold", color=INK)
    + geom_label(
        aes(x=X, y=Y, label=LABEL), data=value_label_df, size=8, color=INK_SOFT, fill=PAGE_BG, label_size=0, alpha=0.9
    )
    + scale_fill_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS], guide=None)
    + scale_x_continuous(limits=(-x_limit, x_limit), expand=(0, 0))
    + scale_y_continuous(limits=(-y_limit, y_limit), expand=(0, 0))
    + coord_fixed(ratio=1)
    + labs(title="Barn Swallows Counted by Month · rose-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=10, ha="center", color=INK),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        plot_margin=0,
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
