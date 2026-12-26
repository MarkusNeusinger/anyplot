""" anyplot.ai
polar-basic: Basic Polar Chart
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 83/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ANGLE_STEP = 2  # degrees between readings
LABEL_STEP = 30  # degrees between angular labels
FLOOR_DB = -40  # center of the chart
RING_STEP_DB = 10  # spacing of the rings, the outermost one is 0 dB

# Columns: set these to your table's column names
ANGLE = "Angle (degrees)"  # role: theta
GAIN = "Relative gain (dB)"  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("antenna_pattern.csv")
# Invented directional array: six elements, a cardioid element pattern and a small noise floor
angles = np.arange(0, 360, ANGLE_STEP)
phase = 2 * np.pi * 0.6 * np.sin(np.deg2rad(angles))
half = np.sin(phase / 2)
array_factor = np.where(np.abs(half) < 1e-9, 1.0, np.sin(3 * phase) / np.where(np.abs(half) < 1e-9, 1.0, 6 * half))
element = (0.5 + 0.5 * np.cos(np.deg2rad(angles))) ** 3
gain = 20 * np.log10(np.abs(array_factor) * element + 0.015)
df = pd.DataFrame({ANGLE: angles, GAIN: gain})

# Plot: reads only df and the constants above
theta = np.deg2rad(df[ANGLE].to_numpy())
radius = df[GAIN].to_numpy()
theta_closed = np.append(theta, theta[0])
radius_closed = np.append(radius, radius[0])

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"projection": "polar"}, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# One plain closed line over the full turn
ax.plot(theta_closed, radius_closed, color=IMPRINT_PALETTE[0], linewidth=2.5, zorder=3)

# Angular axis: 0 degrees at the top, clockwise, a label every 30 degrees
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_xticks(np.deg2rad(np.arange(0, 360, LABEL_STEP)))
ax.set_xticklabels([f"{a}°" for a in range(0, 360, LABEL_STEP)], fontsize=10)

# Radial axis: the center is the floor, the outermost ring is 0 dB
top = 0
ax.set_ylim(FLOOR_DB, top)
rings = np.arange(FLOOR_DB + RING_STEP_DB, top + 1, RING_STEP_DB)
ax.set_yticks(rings)
ax.set_yticklabels([f"{r:d}".replace("-", "−") for r in rings], fontsize=9)
ax.set_rlabel_position(180)

# Theme-adaptive styling
ax.set_title(
    "Relative Antenna Gain (dB) · polar-basic · python · matplotlib · anyplot.ai",
    fontsize=11,
    pad=24,
    fontweight="medium",
    color=INK,
)
ax.grid(True, alpha=0.2, linewidth=0.8, color=INK)
ax.spines["polar"].set_color(INK_SOFT)
ax.tick_params(colors=INK_SOFT, labelcolor=INK_SOFT)

fig.subplots_adjust(left=0.07, right=0.93, top=0.86, bottom=0.06)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
