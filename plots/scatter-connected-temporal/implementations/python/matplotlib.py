""" anyplot.ai
scatter-connected-temporal: Connected Scatter Plot with Temporal Path
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-03
"""

import os

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for marks (brand green → deep blue-violet; light end stays visible on the page)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = mcolors.LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Columns: set these to your table's column names
UNEMPLOYMENT = "Unemployment Rate (%)"  # role: x
INFLATION = "Inflation Rate (%)"  # role: y
YEAR = "Year"  # role: time

# Data: replace this block with your own table, for example df = pd.read_csv("phillips.csv")
# Phillips curve: unemployment vs inflation over 30 years
np.random.seed(42)
years = np.arange(1994, 2024)
unemployment = np.zeros(len(years))
inflation = np.zeros(len(years))
unemployment[0] = 6.5
inflation[0] = 2.8
for i in range(1, len(years)):
    cycle = np.sin(2 * np.pi * i / 10)
    unemployment[i] = unemployment[i - 1] + cycle * 0.4 + np.random.normal(0, 0.3)
    inflation[i] = inflation[i - 1] - 0.3 * (unemployment[i] - unemployment[i - 1]) + np.random.normal(0, 0.2)

df = pd.DataFrame(
    {UNEMPLOYMENT: np.clip(unemployment, 3.0, 10.0), INFLATION: np.clip(inflation, 0.5, 6.0), YEAR: years}
)

# Plot: reads only df and the constants above
x = df[UNEMPLOYMENT].to_numpy()
y = df[INFLATION].to_numpy()
t = df[YEAR].to_numpy()
n = len(df)
norm = mcolors.Normalize(vmin=0, vmax=n - 1)

# Canvas: 3200×1800 px (landscape 16:9) — figsize=(8,4.5) × dpi=400
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Draw path segments with the Imprint sequential gradient
for i in range(n - 1):
    ax.plot(x[i : i + 2], y[i : i + 2], color=imprint_seq(norm(i)), linewidth=2.0, solid_capstyle="round", zorder=2)

# Directional arrows on the longest segment of each quarter of the path, so the head fits between markers;
# the ends are shrunk past the marker radius so the head shows
seg_len = np.nan_to_num(np.hypot(np.diff(x) / np.ptp(x[~np.isnan(x)]), np.diff(y) / np.ptp(y[~np.isnan(y)])), nan=-1.0)
arrow_indices = [int(q[np.argmax(seg_len[q])]) for q in np.array_split(np.arange(n - 1), 4) if len(q)]
for idx in (i for i in arrow_indices if seg_len[i] >= 0):
    ax.add_patch(
        FancyArrowPatch(
            (x[idx], y[idx]),
            (x[idx + 1], y[idx + 1]),
            arrowstyle="-|>",
            mutation_scale=10,
            shrinkA=6,
            shrinkB=6,
            color=imprint_seq(norm(idx)),
            linewidth=1.2,
            zorder=3,
        )
    )

# Scatter points — edge uses PAGE_BG so markers separate cleanly on both themes
ax.scatter(x, y, c=np.arange(n), cmap=imprint_seq, norm=norm, s=130, edgecolors=PAGE_BG, linewidth=0.8, zorder=5)

# Annotate start, end and two evenly spaced key years
label_indices = np.linspace(0, n - 1, 4).astype(int)
offsets = [(-22, -24), (16, 2), (10, 12), (-14, -14)]
for idx, (dx, dy) in zip(label_indices, offsets, strict=False):
    ax.annotate(
        str(t[idx]),
        (x[idx], y[idx]),
        textcoords="offset points",
        xytext=(dx, dy),
        fontsize=9,
        fontweight="bold",
        color=INK,
        arrowprops={"arrowstyle": "-", "color": imprint_seq(norm(idx)), "alpha": 0.5, "linewidth": 0.6},
    )

# Highlight the unemployment peak — the most significant inflection point
peak_idx = int(np.argmax(x))
ax.annotate(
    f"Unemployment\npeak · {t[peak_idx]}",
    (x[peak_idx], y[peak_idx]),
    xytext=(0.68, 0.28),
    textcoords="axes fraction",
    fontsize=8,
    color=INK,
    bbox={
        "facecolor": ELEVATED_BG,
        "edgecolor": INK_SOFT,
        "alpha": 0.88,
        "boxstyle": "round,pad=0.35",
        "linewidth": 0.6,
    },
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "linewidth": 0.7},
)

# Colorbar for temporal progression
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=mcolors.Normalize(vmin=t.min(), vmax=t.max()))
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, pad=0.02, aspect=28, shrink=0.75)
cbar.set_label(YEAR, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_visible(False)

# Style (title is 61 characters, within the 67 that fit at fontsize 12)
ax.set_title(
    "scatter-connected-temporal · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", pad=8, color=INK
)
ax.set_xlabel(UNEMPLOYMENT, fontsize=10, color=INK)
ax.set_ylabel(INFLATION, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_linewidth(0.6)
    ax.spines[side].set_color(INK_SOFT)
ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.set_axisbelow(True)

fig.subplots_adjust(left=0.10, right=0.86, top=0.91, bottom=0.13)
# bbox_inches MUST stay default (None) — "tight" silently trims canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
