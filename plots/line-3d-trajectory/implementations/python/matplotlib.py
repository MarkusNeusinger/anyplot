""" anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.ticker import MaxNLocator
from mpl_toolkits.mplot3d.art3d import Line3DCollection


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "#B8B6A8" if THEME == "light" else "#4A4A44"
GRID = "#E3E1D9" if THEME == "light" else "#34342F"  # INK at about 12 % over the page

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (a line on the page), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Columns: set these to your table's column names
EAST = "East (m)"  # role: x
NORTH = "North (m)"  # role: y
DEPTH = "Depth (m)"  # role: z
TIME = "Time (min)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("dive.csv")
# A sea turtle swims at a steady 0.7 m/s: down in 2.5 circles of 24 m radius, along the
# 90 m level, then up in a long bend. One point per second for 24 minutes.
SPEED, RADIUS = 0.7, 24.0
seconds = np.arange(1440) + 0.5
descent_pitch = np.radians(13.4)
spiral_end = 2.5 * 2 * np.pi * RADIUS / (SPEED * np.cos(descent_pitch))
level_end = spiral_end + 191.9


def smooth(u):
    u = np.clip(u, 0, 1)
    return u**2 * (3 - 2 * u)


pitch = descent_pitch * (1 - smooth((seconds - spiral_end) / 40))
pitch -= np.radians(12.1) * smooth((seconds - level_end) / 60) * (1 - smooth((seconds - 1380) / 60))
turn = np.where(seconds < spiral_end, SPEED * np.cos(pitch) / RADIUS, 0.0)
turn += np.where((seconds >= spiral_end) & (seconds < level_end), np.radians(-0.2275), 0.0)
turn += np.where(seconds >= level_end, np.radians(0.5485), 0.0)
heading = 0.069 + np.cumsum(turn)
steps = SPEED * np.stack([np.cos(pitch) * np.cos(heading), np.cos(pitch) * np.sin(heading), np.sin(pitch)], axis=1)
path = np.vstack([np.zeros(3), np.cumsum(steps, axis=0)])
df = pd.DataFrame(
    {
        EAST: path[:, 0] - path[:, 0].min() + 50,
        NORTH: path[:, 1] - path[:, 1].min() + 80,
        DEPTH: path[:, 2] - path[:, 2].min(),
        TIME: np.arange(len(path)) / 60,
    }
)

# Plot: reads only df and the constants above
title = "Sea Turtle Dive · line-3d-trajectory · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
spans = [max(df[c].max() - df[c].min(), 1) for c in (EAST, NORTH, DEPTH)]
depth_limit = max(np.ceil(df[DEPTH].max() / 5) * 5, 1)

plt.rcParams.update({"grid.color": GRID, "grid.linewidth": 0.5})
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
ax.set_facecolor(PAGE_BG)
ax.set_box_aspect((spans[0], spans[1], depth_limit), zoom=1.15)
ax.view_init(elev=24, azim=-62)

# Panes in the page color, faint grid, readable axis lines
ax.grid(True)
for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.set_pane_color(PAGE_BG)
    axis.pane.set_edgecolor(RULE)
    axis.line.set_color(INK_SOFT)
    axis.line.set_linewidth(1.2)
    axis.set_major_locator(MaxNLocator(nbins=5))

# The path, colored by time with the marks ramp
points = df[[EAST, NORTH, DEPTH]].to_numpy()
segments = np.stack([points[:-1], points[1:]], axis=1)
norm = Normalize(df[TIME].min(), df[TIME].max())
line = Line3DCollection(
    segments, cmap=imprint_seq, norm=norm, linewidth=2.2, zorder=5, capstyle="round", joinstyle="round"
)
line.set_array(df[TIME].to_numpy()[:-1])
if len(segments) > 0:
    ax.add_collection3d(line)
    line.set_clip_on(False)

# Start and end marks
for row, name, dz in ((df.iloc[0], "Start", -12), (df.iloc[-1], "End", -12)):
    ax.scatter(row[EAST], row[NORTH], row[DEPTH], s=60, color=INK, edgecolor=PAGE_BG, linewidth=1, zorder=10)
    ax.text(
        row[EAST], row[NORTH], row[DEPTH] + dz, name, fontsize=9, fontweight="medium", color=INK, ha="center", zorder=10
    )

ax.set_xlim(df[EAST].min(), df[EAST].max())
ax.set_ylim(df[NORTH].min(), df[NORTH].max())
ax.set_zlim(depth_limit, 0)

# Style
ax.set_xlabel(EAST, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(NORTH, fontsize=10, color=INK, labelpad=8)
ax.set_zlabel(DEPTH, fontsize=10, color=INK, labelpad=10)
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, y=0.975)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="z", labelsize=8, colors=INK_SOFT)

cbar_ax = fig.add_axes((0.925, 0.25, 0.014, 0.5))
cbar = fig.colorbar(line, cax=cbar_ax)
cbar.set_label(TIME, fontsize=10, color=INK)
cbar.ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 3, 6, 10]))
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

ax.set_position((-0.04, -0.06, 0.88, 1.02))
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
