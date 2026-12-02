""" anyplot.ai
rose-basic: Basic Rose Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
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
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_alpha_continuous,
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
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Columns: set these to your table's column names
MONTH = "Month"  # role: category
RAINFALL = "Rainfall (mm)"  # role: value
# Derived tables below the Data block
X, Y = "x", "y"  # role: extra
GROUP = "group"  # role: extra
LABEL = "label"  # role: extra
ORDER = "order"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("rainfall.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        RAINFALL: [78, 62, 55, 48, 52, 68, 82, 85, 72, 88, 95, 82],
    }
)

# Plot: reads only df and the constants above
months = df[MONTH].tolist()
n = len(df)
sector = 2 * math.pi / n
# Outer ring of the radial scale: the next multiple of 20 above the largest value
ring_max = 20 * math.ceil(df[RAINFALL].max() / 20)
rings = np.arange(20, ring_max + 1, 20)

# Wedge polygons. Radius is proportional to rainfall (not area), and fill alpha
# also scales with rainfall so a single Imprint hue carries the value redundantly.
n_arc_points = 30
gap = 0.02
wedge_rows = []
for i, (month, value) in enumerate(zip(df[MONTH], df[RAINFALL], strict=True)):
    start_angle = math.pi / 2 - i * sector - gap
    end_angle = math.pi / 2 - (i + 1) * sector + gap
    wedge_rows.append({X: 0, Y: 0, GROUP: month, RAINFALL: value, ORDER: 0})
    for j, angle in enumerate(np.linspace(start_angle, end_angle, n_arc_points)):
        wedge_rows.append(
            {X: value * math.cos(angle), Y: value * math.sin(angle), GROUP: month, RAINFALL: value, ORDER: j + 1}
        )
    wedge_rows.append({X: 0, Y: 0, GROUP: month, RAINFALL: value, ORDER: n_arc_points + 1})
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
    spoke_rows.append({X: ring_max * 1.05 * math.cos(angle), Y: ring_max * 1.05 * math.sin(angle), GROUP: i})
spoke_df = pd.DataFrame(spoke_rows)

# Month labels positioned outside the chart
label_df = pd.DataFrame(
    [
        {
            LABEL: month,
            X: ring_max * 1.22 * math.cos(math.pi / 2 - (i + 0.5) * sector),
            Y: ring_max * 1.22 * math.sin(math.pi / 2 - (i + 0.5) * sector),
        }
        for i, month in enumerate(months)
    ]
)

# Value labels along the Dec/Jan spoke
value_label_df = pd.DataFrame({LABEL: [str(r) for r in rings], X: 0.0, Y: rings.astype(float)})

limit = ring_max * 1.44
plot = (
    ggplot()
    + geom_path(aes(x=X, y=Y, group=GROUP), data=grid_df, color=INK_SOFT, size=0.4, alpha=0.15, linetype="dashed")
    + geom_path(aes(x=X, y=Y, group=GROUP), data=spoke_df, color=INK_SOFT, size=0.3, alpha=0.12)
    + geom_polygon(aes(x=X, y=Y, alpha=RAINFALL, group=GROUP), data=wedge_df, fill=BRAND, color=PAGE_BG, size=0.3)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=label_df, size=11, fontweight="bold", color=INK)
    + geom_label(
        aes(x=X, y=Y, label=LABEL), data=value_label_df, size=8, color=INK_SOFT, fill=PAGE_BG, label_size=0, alpha=0.9
    )
    + scale_alpha_continuous(range=(0.35, 1.0), guide=None)
    + scale_x_continuous(limits=(-limit, limit))
    + scale_y_continuous(limits=(-limit, limit))
    + labs(title="Monthly Rainfall (mm) · rose-basic · python · plotnine · anyplot.ai")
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
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
