"""anyplot.ai
polar-basic: Basic Polar Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
LABEL_STEP_DEG = 30  # an angular label and a spoke every 30 degrees
RING_STEP_DB = 10  # one ring every 10 dB

# Columns: set these to your table's column names
THETA = "Angle (degrees)"  # role: theta
RADIUS = "Sensitivity (dB)"  # role: radius

# Helper columns the plot code derives from df
X, Y, LABEL, GROUP = "x", "y", "label", "group"
X0, Y0, X1, Y1 = "x0", "y0", "x1", "y1"

# Data: replace this block with your own table, for example df = pd.read_csv("pattern.csv")
# Invented home recording microphone: 72 readings every 5 degrees, front (0 dB) at 0 degrees,
# about -6 dB at the sides and about -25 dB at the back
angle_deg = np.arange(0, 360, 5)
rear_share = (1 - np.cos(np.radians(angle_deg))) / 2  # 0 at the front, 1 at the back
df = pd.DataFrame({THETA: angle_deg.astype(float), RADIUS: -25 * rear_share**2})

# Plot: reads only df and the constants above
# Angle runs clockwise from the top (the front of the microphone points up).
# The center of the plot is the decibel floor, so a radius in the drawing is dB minus the floor.
floor_db = math.floor(df[RADIUS].min() / RING_STEP_DB) * RING_STEP_DB
top_db = math.ceil(df[RADIUS].max() / RING_STEP_DB) * RING_STEP_DB
ring_db = np.arange(floor_db + RING_STEP_DB, top_db + 1, RING_STEP_DB)
outer = top_db - floor_db

theta_rad = np.radians(df[THETA].to_numpy())
radius = df[RADIUS] - floor_db
points = pd.DataFrame({X: radius * np.sin(theta_rad), Y: radius * np.cos(theta_rad)})
points_closed = pd.concat([points, points.iloc[[0]]], ignore_index=True)

spoke_radius = outer * 1.05
angle_label_radius = outer * 1.13
axis_limit = outer * 1.22

# Circular gridlines
ring_angles = np.linspace(0, 2 * math.pi, 181)
grid_df = pd.DataFrame(
    [
        {X: (db - floor_db) * math.cos(a), Y: (db - floor_db) * math.sin(a), GROUP: db}
        for db in ring_db
        for a in ring_angles
    ]
)

# Radial spokes and angle labels at regular intervals
spoke_deg = np.arange(0, 360, LABEL_STEP_DEG)
spoke_rad = np.radians(spoke_deg)
spoke_df = pd.DataFrame({X0: 0.0, Y0: 0.0, X1: spoke_radius * np.sin(spoke_rad), Y1: spoke_radius * np.cos(spoke_rad)})
label_df = pd.DataFrame(
    {
        LABEL: [f"{d}\u00b0" for d in spoke_deg],
        X: angle_label_radius * np.sin(spoke_rad),
        Y: angle_label_radius * np.cos(spoke_rad),
    }
)

# Ring numbers sit just outside their ring, midway between two spokes (165 degrees),
# where the line stays far inside the rings
ring_label_angle = math.radians(180 - LABEL_STEP_DEG / 2)
ring_gap = outer * 0.045
radius_label_df = pd.DataFrame(
    {
        LABEL: [f"\u2212{abs(int(db))}" if db < 0 else str(int(db)) for db in ring_db],
        X: [(db - floor_db + ring_gap) * math.sin(ring_label_angle) for db in ring_db],
        Y: [(db - floor_db + ring_gap) * math.cos(ring_label_angle) for db in ring_db],
    }
)

# plotnine has no coord_polar (unlike ggplot2), so the circle is built from Cartesian geoms
plot = (
    ggplot()
    + geom_path(aes(x=X, y=Y, group=GROUP), data=grid_df, color=INK_SOFT, size=0.4, alpha=0.4)
    + geom_segment(aes(x=X0, y=Y0, xend=X1, yend=Y1), data=spoke_df, color=INK_SOFT, size=0.4, alpha=0.4)
    + geom_path(aes(x=X, y=Y), data=points_closed, color=BRAND, size=1.5, lineend="round", linejoin="round")
    + geom_text(aes(x=X, y=Y, label=LABEL), data=label_df, size=9, color=INK_SOFT)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=radius_label_df, size=8, color=INK_MUTED)
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(-axis_limit, axis_limit))
    + scale_y_continuous(limits=(-axis_limit, axis_limit))
    + labs(title="Microphone Sensitivity (dB) · polar-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=11, ha="center", color=INK),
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
