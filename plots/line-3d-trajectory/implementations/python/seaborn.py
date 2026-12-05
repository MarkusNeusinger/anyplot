"""anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Created: 2026-05-16
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.ticker import MaxNLocator
from mpl_toolkits.mplot3d.art3d import Line3DCollection


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp, marks stops: a colored line sits on the page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
X = "X (convection)"  # role: x
Y = "Y (temp. difference)"  # role: y
Z = "Z (temp. deviation)"  # role: z
TIME = "Time (s)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("trajectory.csv")
# Lorenz attractor, forward Euler with the classic parameters
dt = 0.01
num_steps = 2000
sigma, rho, beta = 10, 28, 8 / 3
state = np.zeros((num_steps, 3))
state[0] = (1, 1, 1)
for i in range(num_steps - 1):
    px, py, pz = state[i]
    state[i + 1] = state[i] + dt * np.array([sigma * (py - px), px * (rho - pz) - py, px * py - beta * pz])
df = pd.DataFrame({X: state[:, 0], Y: state[:, 1], Z: state[:, 2], TIME: np.arange(num_steps) * dt})

# Plot: reads only df and the constants above
points = df[[X, Y, Z]].to_numpy()
times = df[TIME].to_numpy()
# Repeat the last row so a one-row table still yields one (zero-length) segment
padded, padded_times = np.vstack([points, points[-1:]]), np.append(times, times[-1])
segments = np.stack([padded[:-1], padded[1:]], axis=1)
seg_time = (padded_times[:-1] + padded_times[1:]) / 2

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(111, projection="3d")
ax.set_facecolor(PAGE_BG)

path = Line3DCollection(segments, cmap=imprint_seq, linewidths=1.6, alpha=0.9)
path.set_array(seg_time)
path.set_clim(df[TIME].min(), df[TIME].max())
ax.add_collection3d(path)

ax.scatter(
    *points[0],
    s=70,
    color=IMPRINT_PALETTE[1],
    edgecolor=INK,
    linewidth=1.0,
    marker="o",
    label="Start",
    depthshade=False,
)
ax.scatter(
    *points[-1], s=90, color=IMPRINT_PALETTE[4], edgecolor=INK, linewidth=1.0, marker="X", label="End", depthshade=False
)

ax.set_xlim(df[X].min(), df[X].max())
ax.set_ylim(df[Y].min(), df[Y].max())
ax.set_zlim(df[Z].min(), df[Z].max())
ax.view_init(elev=24, azim=-58)
ax.set_box_aspect((1, 1, 0.9))

# Style
ax.set_title("line-3d-trajectory · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.99)
ax.set_xlabel(X, fontsize=9, labelpad=6)
ax.set_ylabel(Y, fontsize=9, labelpad=6)
ax.set_zlabel(Z, fontsize=9, labelpad=4)
ax.tick_params(axis="both", labelsize=8)
ax.tick_params(axis="z", labelsize=8)
for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.set_major_locator(MaxNLocator(4))
for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.set_pane_color(PAGE_BG)
    axis.pane.set_edgecolor(to_rgba(INK_SOFT, 0.4))
ax.grid(True, color=to_rgba(INK_SOFT, 0.2), linewidth=0.6)
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.9), fontsize=9, frameon=True, labelcolor=INK)

cbar = fig.colorbar(path, ax=ax, orientation="horizontal", shrink=0.5, pad=0.06, aspect=30)
cbar.set_label(TIME, fontsize=9, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

fig.subplots_adjust(left=0.0, right=1.0, bottom=0.04, top=0.97)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
