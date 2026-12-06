""" anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-06
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator
from mpl_toolkits.mplot3d.art3d import Line3DCollection
from scipy.integrate import solve_ivp


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# mplot3d takes its grid colour from rc when the axes is created and ignores grid.alpha,
# so the 15 % opacity of the grid token travels inside the colour (0x26 / 255)
GRID = INK + "26"

# Imprint sequential ramp with the marks stops: the colored line is a mark on the page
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
        "grid.color": GRID,
        "grid.linewidth": 0.6,
    },
)

# Columns: set these to your table's column names
TIME = "Time t (dimensionless)"  # role: color
CONVECTION = "Convection rate x"  # role: x
HORIZONTAL_TEMP = "Horizontal temperature variation y"  # role: y
VERTICAL_TEMP = "Vertical temperature variation z"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("trajectory.csv")
# The Lorenz system with its classic parameters, integrated over 12 time units from a point
# on the attractor, so the path switches between both wings from the start; 2000 samples over
# that span keep the steps short enough for the fast outer loops to read as smooth curves
sigma, rho, beta = 10.0, 28.0, 8.0 / 3.0
times = np.linspace(0.0, 12.0, 2000)
solution = solve_ivp(
    lambda _, s: [sigma * (s[1] - s[0]), s[0] * (rho - s[2]) - s[1], s[0] * s[1] - beta * s[2]],
    (times[0], times[-1]),
    [-8.0, 8.0, 27.0],
    t_eval=times,
    rtol=1e-9,
    atol=1e-9,
)
df = pd.DataFrame(
    {TIME: times, CONVECTION: solution.y[0], HORIZONTAL_TEMP: solution.y[1], VERTICAL_TEMP: solution.y[2]}
)

# Plot: reads only df and the constants above
points = df[[CONVECTION, HORIZONTAL_TEMP, VERTICAL_TEMP]].to_numpy(dtype=float, na_value=np.nan)
time = df[TIME].to_numpy(dtype=float, na_value=np.nan)
segments = np.stack([points[:-1], points[1:]], axis=1)

fig = plt.figure(figsize=(6, 6), dpi=400)
ax = fig.add_axes((-0.05, 0.07, 1.0, 0.86), projection="3d")
ax.computed_zorder = False  # the start and end markers stay above the path wherever it passes in front

# One opaque collection in row order; each segment takes the color of the time where it starts,
# and round caps close the joins between neighbouring segments
path = Line3DCollection(segments, cmap=imprint_seq, linewidth=1.3, capstyle="round")
path.set_array(time[:-1])
path.set_clim(np.nanmin(time), np.nanmax(time))
ax.add_collection3d(path, autolim=False)

# The first and the last row mark where the path starts and ends, in the color of their time
for row, marker, size, name in ((0, "o", 70, "Start"), (-1, "s", 60, "End")):
    ax.scatter(
        *points[[row]].T,
        s=size,
        marker=marker,
        color=imprint_seq(path.norm(time[row])),
        edgecolor=INK,
        linewidth=0.8,
        depthshade=False,
        label=name,
        zorder=3,
    )

# The limits follow the data with a little room on every side
low, high = np.nanmin(points, axis=0), np.nanmax(points, axis=0)
low, high = low - (high - low) * 0.04, high + (high - low) * 0.04
ax.set(xlim=(low[0], high[0]), ylim=(low[1], high[1]), zlim=(low[2], high[2]))

# Style
ax.view_init(elev=25, azim=-55)
ax.set_box_aspect((4, 4, 3.6), zoom=1.0)
for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.set_pane_color((0.0, 0.0, 0.0, 0.0))
    axis.set_major_locator(MaxNLocator(5))
ax.tick_params(labelsize=8, colors=INK_SOFT, pad=1)
ax.set_xlabel(CONVECTION, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel(HORIZONTAL_TEMP, fontsize=10, color=INK, labelpad=6)
ax.set_zlabel(VERTICAL_TEMP, fontsize=10, color=INK, labelpad=4)

cax = fig.add_axes((0.56, 0.86, 0.36, 0.02))
colorbar = fig.colorbar(path, cax=cax, orientation="horizontal")
colorbar.set_label(TIME, fontsize=10, color=INK, labelpad=4)
colorbar.ax.xaxis.set_label_position("top")
colorbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
colorbar.outline.set_visible(False)
fig.legend(loc="upper left", bbox_to_anchor=(0.04, 0.9), fontsize=9, frameon=False, handletextpad=0.4)

fig.suptitle("line-3d-trajectory · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.975)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
