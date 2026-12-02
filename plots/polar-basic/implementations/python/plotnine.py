""" anyplot.ai
polar-basic: Basic Polar Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import math
import os
import sys


# Prevent this file (plotnine.py) from shadowing the installed plotnine package
_here = os.path.normpath(os.path.abspath(os.path.dirname(__file__)))
sys.path = [p for p in sys.path if os.path.normpath(os.path.abspath(p or ".")) != _here]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series

# Constants
HOURS_PER_DAY = 24  # one full turn of the circle is one day
LABEL_STEP_HOURS = 3  # an angular label and a spoke every three hours

# Columns: set these to your table's column names
THETA = "Time of day (degrees)"  # role: theta
RADIUS = "Activity level (index)"  # role: radius

# Helper columns the plot code derives from df
X, Y, LABEL, GROUP = "x", "y", "label", "group"
X0, Y0, X1, Y1 = "x0", "y0", "x1", "y1"

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
np.random.seed(42)
hours = np.arange(24)
daily_cycle = 55 + 35 * np.sin((hours - 9) * 2 * np.pi / 24)
df = pd.DataFrame({THETA: hours * 15.0, RADIUS: np.clip(daily_cycle + np.random.uniform(-8, 8, 24), 5, 100)})

# Plot: reads only df and the constants above
# Angle runs clockwise from the top (the convention for time-of-day data).
theta_rad = np.radians(df[THETA].to_numpy())
points = pd.DataFrame({X: df[RADIUS] * np.sin(theta_rad), Y: df[RADIUS] * np.cos(theta_rad)})
points_closed = pd.concat([points, points.iloc[[0]]], ignore_index=True)

# Radial scale sized to the data range (+15% headroom) so the shape fills the circle
grid_max = math.ceil(df[RADIUS].max() * 1.15 / 10) * 10
grid_radii = [grid_max / 4, grid_max / 2, 3 * grid_max / 4, grid_max]
spoke_radius = grid_max * 1.05
hour_label_radius = grid_max * 1.22
axis_limit = grid_max * 1.45

# Circular gridlines
ring_angles = np.linspace(0, 2 * math.pi, 101)
grid_df = pd.DataFrame(
    [{X: radius * math.cos(a), Y: radius * math.sin(a), GROUP: radius} for radius in grid_radii for a in ring_angles]
)

# Radial spokes and hour labels at regular intervals
spoke_hours = np.arange(0, HOURS_PER_DAY, LABEL_STEP_HOURS)
spoke_rad = np.radians(spoke_hours * 360 / HOURS_PER_DAY)
spoke_df = pd.DataFrame({X0: 0.0, Y0: 0.0, X1: spoke_radius * np.sin(spoke_rad), Y1: spoke_radius * np.cos(spoke_rad)})
label_df = pd.DataFrame(
    {
        LABEL: [f"{h:02d}:00" for h in spoke_hours],
        X: hour_label_radius * np.sin(spoke_rad),
        Y: hour_label_radius * np.cos(spoke_rad),
    }
)

# Radius value labels and the radial axis title sit between the first two spokes,
# clockwise from the top, where the data stays well inside the rings
radius_label_angle = math.radians(360 / HOURS_PER_DAY * LABEL_STEP_HOURS * 4.5)
radius_label_df = pd.DataFrame(
    {
        LABEL: [str(int(r)) for r in grid_radii],
        X: [r * math.sin(radius_label_angle) + 3 for r in grid_radii],
        Y: [r * math.cos(radius_label_angle) for r in grid_radii],
    }
)
axis_title_df = pd.DataFrame(
    {
        LABEL: [RADIUS],
        X: [(grid_max + 14) * math.sin(radius_label_angle) + 3],
        Y: [(grid_max + 14) * math.cos(radius_label_angle)],
    }
)

# plotnine has no coord_polar (unlike ggplot2), so the circle is built from Cartesian geoms
plot = (
    ggplot()
    + geom_path(aes(x=X, y=Y, group=GROUP), data=grid_df, color=INK_SOFT, size=0.4, alpha=0.4, linetype="dashed")
    + geom_segment(aes(x=X0, y=Y0, xend=X1, yend=Y1), data=spoke_df, color=INK_SOFT, size=0.4, alpha=0.4)
    + geom_path(aes(x=X, y=Y), data=points_closed, color=BRAND, size=1.5, alpha=0.9)
    + geom_point(aes(x=X, y=Y), data=points, color=PAGE_BG, fill=BRAND, size=4, stroke=1.5)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=label_df, size=11, color=INK_SOFT)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=radius_label_df, size=8, color=INK_MUTED, ha="left")
    + geom_text(aes(x=X, y=Y, label=LABEL), data=axis_title_df, size=8, color=INK_MUTED, ha="left", fontweight="bold")
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(-axis_limit, axis_limit))
    + scale_y_continuous(limits=(-axis_limit, axis_limit))
    + labs(title="Hourly Activity Levels · polar-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, ha="center", color=INK),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin_top=0.01,
        plot_margin_bottom=0.02,
        plot_margin_left=0.02,
        plot_margin_right=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
