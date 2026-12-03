"""anyplot.ai
heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.transforms import Affine2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored cells that fill the plot (fields stops)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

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
        "grid.color": INK,
        "grid.alpha": 0.15,
    },
)

# Constants
CARDINAL_HOURS = {0: "12am", 6: "6am", 12: "12pm", 18: "6pm"}  # labelled angular positions of a 24-hour clock

HOLE = 1.5  # empty radius at the centre, in ring widths, so the inner rings keep readable cell widths

# Columns: set these to your table's column names
HOUR = "Hour of day"  # role: angular
DAY = "Day of week"  # role: radial
VISITS = "Hourly visits"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("traffic.csv")
np.random.seed(42)
day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
visits = np.zeros((len(day_names), 24))
for d in range(len(day_names)):
    for h in range(24):
        if d >= 5:  # Weekend: afternoon peak
            visits[d, h] = 200 + 400 * np.exp(-0.5 * ((h - 14) / 4) ** 2)
        else:  # Weekday: morning and afternoon peaks
            morning = 300 * np.exp(-0.5 * ((h - 9) / 2) ** 2)
            afternoon = 500 * np.exp(-0.5 * ((h - 15) / 2.5) ** 2)
            visits[d, h] = 150 + morning + afternoon
visits += np.random.normal(0, 20, visits.shape)
visits = np.clip(visits, 0, None)
df = pd.DataFrame({DAY: np.repeat(day_names, 24), HOUR: np.tile(np.arange(24), len(day_names)), VISITS: visits.ravel()})

# Plot: reads only df and the constants above
table = df.pivot_table(index=DAY, columns=HOUR, values=VISITS, sort=False)
n_rings, n_sectors = table.shape
theta_edges = np.linspace(0, 2 * np.pi, n_sectors + 1)

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(111, projection="polar")
ax.set_facecolor(PAGE_BG)
# sns.heatmap cannot draw on a polar axes (it despines top/right), so it lays the cells out on a scratch
# rectangular axes (x = hour index, y = ring index); the mesh then moves to the polar axes, with x rescaled
# from hour units to radians
scratch = fig.add_axes((0, 0, 0.1, 0.1))
sns.heatmap(table, ax=scratch, cmap=imprint_seq, linewidths=0.3, linecolor=PAGE_BG, cbar=False)
mesh = scratch.collections[0]
mesh.remove()
scratch.remove()
mesh.set_transform(Affine2D().scale(2 * np.pi / n_sectors, 1) + ax.transData)
ax.add_collection(mesh)
mesh.set_clip_on(False)  # the cells stay inside ylim; the scratch axes clip would hide them

# Clock orientation: midnight at the top, clockwise
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)

# Hour labels at the cardinal positions only, padded off the rim
hours = table.columns.to_numpy()
cardinal = [h for h in hours if h in CARDINAL_HOURS]
ax.set_xticks(theta_edges[:-1][np.isin(hours, cardinal)])
ax.set_xticklabels([CARDINAL_HOURS[h] for h in cardinal], fontsize=11, color=INK, fontweight="medium")
ax.tick_params(axis="x", pad=8)

# Ring labels: unboxed, centred in each ring on the seam between 11pm and midnight, outlined for contrast
ax.set_yticks(np.arange(n_rings) + 0.5)
ax.set_yticklabels(table.index, fontsize=8, color=INK, fontweight="bold")
ax.set_rlabel_position(0)
ax.tick_params(axis="y", length=0)
for label in ax.get_yticklabels():
    label.set_path_effects([pe.withStroke(linewidth=1.6, foreground=PAGE_BG)])
ax.set_ylim(-HOLE, n_rings)
ax.grid(False)
ax.set_axisbelow(False)
for label in ax.get_yticklabels():
    label.set_zorder(10)
ax.spines["polar"].set_visible(False)

# Colorbar
cbar = fig.colorbar(mesh, ax=ax, pad=0.1, fraction=0.035, shrink=0.7)
cbar.set_label(VISITS, fontsize=11, color=INK)
cbar.ax.tick_params(labelsize=9, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

ax.set_title("Website Traffic · heatmap-polar · python · seaborn · anyplot.ai", fontsize=11, fontweight="medium", pad=6)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
