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
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from mpl_toolkits.mplot3d.art3d import Line3DCollection


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# imprint_seq, marks stops (a line sits on the page itself)
if THEME == "light":
    SEQ_MARKS = [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
else:
    SEQ_MARKS = [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

sns.set_theme(
    style="whitegrid",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK_SOFT,
        "grid.alpha": 0.25,
    },
)

# Columns: set these to your table's column names
X = "X (convection)"  # role: x
Y = "Y (horizontal ΔT)"  # role: y
Z = "Z (vertical ΔT)"  # role: z
TIME = "Time (model units)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("trajectory.csv")
# Lorenz attractor, forward-Euler integration of the standard system
dt = 0.01
num_steps = 2000
sigma, rho, beta = 10, 28, 8 / 3
x, y, z = np.zeros(num_steps), np.zeros(num_steps), np.zeros(num_steps)
x[0], y[0], z[0] = 1, 1, 1
for i in range(num_steps - 1):
    x[i + 1] = x[i] + dt * sigma * (y[i] - x[i])
    y[i + 1] = y[i] + dt * (x[i] * (rho - z[i]) - y[i])
    z[i + 1] = z[i] + dt * (x[i] * y[i] - beta * z[i])
df = pd.DataFrame({X: x, Y: y, Z: z, TIME: np.arange(num_steps) * dt})

# Plot
fig = plt.figure(figsize=(6, 6), dpi=400)
ax = fig.add_subplot(111, projection="3d")
ax.view_init(elev=22, azim=-58)

# One collection of consecutive segments, colored by time along the path
points = df[[X, Y, Z]].to_numpy()
segments = np.stack([points, np.vstack([points[1:], points[-1:]])], axis=1)
norm = Normalize(df[TIME].min(), df[TIME].max())
line = Line3DCollection(segments, cmap=imprint_seq, norm=norm, linewidth=1.4)
line.set_array(df[TIME].to_numpy())
ax.add_collection3d(line)

# Start and end of the path
ax.scatter(*points[0], s=60, color=IMPRINT_PALETTE[0], edgecolor=INK, linewidth=1.0, depthshade=False, label="Start")
ax.scatter(
    *points[-1], s=80, color=IMPRINT_PALETTE[1], edgecolor=INK, linewidth=1.0, marker="X", depthshade=False, label="End"
)

# Axes follow the data extent
lims = [
    (df[c].min() - 0.03 * (df[c].max() - df[c].min()), df[c].max() + 0.03 * (df[c].max() - df[c].min()))
    for c in (X, Y, Z)
]
ax.set(xlim=lims[0], ylim=lims[1], zlim=lims[2])
ax.set_box_aspect(None, zoom=1.0)

ax.set_xlabel(X, fontsize=8, labelpad=4)
ax.set_ylabel(Y, fontsize=8, labelpad=4)
ax.set_zlabel(Z, fontsize=8, labelpad=2)
ax.tick_params(axis="both", labelsize=8, pad=0)
ax.tick_params(axis="z", labelsize=8, pad=1)
for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.set_pane_color(PAGE_BG)
    axis.pane.set_edgecolor(INK_SOFT)
    axis.pane.set_alpha(0.0)

fig.suptitle("line-3d-trajectory · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", y=0.97)

legend = ax.legend(loc="upper left", fontsize=8, frameon=True, facecolor=ELEVATED_BG, edgecolor=INK_SOFT)
for text in legend.get_texts():
    text.set_color(INK)

cbar = fig.colorbar(ScalarMappable(norm=norm, cmap=imprint_seq), cax=fig.add_axes([0.875, 0.25, 0.022, 0.5]))
cbar.set_label(TIME, fontsize=9, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Save
fig.subplots_adjust(left=0.0, right=0.80, bottom=0.04, top=0.97)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
