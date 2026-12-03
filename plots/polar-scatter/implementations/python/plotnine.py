""" anyplot.ai
polar-scatter: Polar Scatter Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 81/100 | Updated: 2026-12-03
"""

import os
import sys

import numpy as np
import pandas as pd


# Work around naming conflict with plotnine.py script and plotnine package
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir in sys.path:
    sys.path.remove(script_dir)
if "" in sys.path:
    sys.path.remove("")
if "." in sys.path:
    sys.path.remove(".")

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
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TIME_ORDER = ["Morning", "Afternoon", "Evening"]  # natural order of the day
COMPASS = {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW"}
RING_COUNT = 5  # about this many speed rings

# Columns: set these to your table's column names
ANGLE = "Wind direction (°)"  # role: theta
SPEED = "Wind speed (m/s)"  # role: radius
TIME_OF_DAY = "Time of day"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
np.random.seed(42)
n_points = 120

# Prevailing wind from SW (~225°) and secondary from NE (~45°)
angles_sw = np.random.normal(225, 30, n_points // 2)
angles_ne = np.random.normal(45, 25, n_points // 2)
angles = np.concatenate([angles_sw, angles_ne]) % 360

# Higher speeds go with the prevailing direction
speeds_sw = np.abs(np.random.normal(12, 4, n_points // 2))
speeds_ne = np.abs(np.random.normal(8, 3, n_points // 2))
speeds = np.clip(np.concatenate([speeds_sw, speeds_ne]), 1, 25)

time_categories = np.random.choice(TIME_ORDER, n_points, p=[0.35, 0.40, 0.25])

df = pd.DataFrame({ANGLE: angles, SPEED: speeds, TIME_OF_DAY: time_categories})

# Plot: reads only df and the constants above
# Polar to Cartesian: 0° at top (north), clockwise
theta = np.radians(90 - df[ANGLE])
df = df.assign(x=df[SPEED] * np.cos(theta), y=df[SPEED] * np.sin(theta))

raw_step = df[SPEED].max() / RING_COUNT
magnitude = 10 ** np.floor(np.log10(raw_step))
ring_step = next(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw_step)
max_radius = np.ceil(df[SPEED].max() / ring_step) * ring_step
ring_radii = np.arange(ring_step, max_radius + ring_step / 2, ring_step)
extent = max_radius * 1.4

# Speed rings
circle = np.linspace(0, 2 * np.pi, 101)
grid_df = pd.DataFrame(
    {
        "x": np.concatenate([r * np.cos(circle) for r in ring_radii]),
        "y": np.concatenate([r * np.sin(circle) for r in ring_radii]),
        "radius": np.repeat(ring_radii, len(circle)),
    }
)

# Compass spokes and labels
compass_theta = np.radians(90 - np.array(list(COMPASS)))
spoke_df = pd.DataFrame(
    {
        "x1": 0.0,
        "y1": 0.0,
        "x2": (max_radius * 1.08) * np.cos(compass_theta),
        "y2": (max_radius * 1.08) * np.sin(compass_theta),
    }
)
label_df = pd.DataFrame(
    {
        "label": list(COMPASS.values()),
        "x": (max_radius * 1.2) * np.cos(compass_theta),
        "y": (max_radius * 1.2) * np.sin(compass_theta),
    }
)

# Speed labels along a half-spoke in the empty sector between the two clusters
label_theta = np.radians(90 - 112.5)
radius_label_df = pd.DataFrame(
    {
        "label": [f"{r:g}" for r in ring_radii[:-1]] + [f"{ring_radii[-1]:g} m/s"],
        "x": ring_radii * np.cos(label_theta),
        "y": ring_radii * np.sin(label_theta),
    }
)

title = "polar-scatter · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    + geom_path(aes(x="x", y="y", group="radius"), data=grid_df, color=INK_SOFT, size=0.3, alpha=0.3, linetype="dashed")
    + geom_segment(aes(x="x1", y="y1", xend="x2", yend="y2"), data=spoke_df, color=INK_SOFT, size=0.3, alpha=0.3)
    + geom_point(aes(x="x", y="y", color=TIME_OF_DAY), data=df, size=2.2, alpha=0.75)
    + geom_text(aes(x="x", y="y", label="label"), data=label_df, size=7, color=INK, fontweight="bold")
    + geom_text(aes(x="x", y="y", label="label"), data=radius_label_df, size=5.5, color=INK_SOFT)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=TIME_ORDER)
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(-extent, extent))
    + scale_y_continuous(limits=(-extent, extent))
    + labs(title=title)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(size=12, ha="center", color=INK),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_position="right",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
