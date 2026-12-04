""" anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
"""

import os
import sys
from pathlib import Path


# Remove current directory from sys.path to avoid self-import (file is named seaborn.py)
_orig_path = sys.path.copy()
sys.path = [p for p in sys.path if p not in ("", ".", str(Path(__file__).parent))]

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402


sys.path = _orig_path

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order, one per ring
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Full theme-adaptive rc
sns.set_theme(
    style="white",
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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
TRACK_ALPHA = 0.14  # opacity of the faint full-circle track behind each arc

# Columns: set these to your table's column names
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal
UNIT = "Unit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
df = pd.DataFrame(
    {METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 25, 9], GOAL: [600, 30, 12], UNIT: ["kcal", "min", "hr"]}
)

# Plot: reads only df and the constants above
n_rings = len(df)
ratio = df[VALUE] / df[GOAL]  # true completion, may exceed 1
fractions = ratio.clip(upper=1.0)  # the sweep is held at one full turn

# Geometry: first metric outermost, equal stroke width, equal gaps
step = min(0.24, 0.6 / max(n_rings - 1, 1))
radii = 0.84 - step * np.arange(n_rings)
LW = 26 * step / 0.24  # stroke width in points
ring_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n_rings)]  # one color per ring

end_angles = np.pi / 2 - fractions.to_numpy() * 2 * np.pi
tips = pd.DataFrame({"x": radii * np.cos(end_angles), "y": radii * np.sin(end_angles), METRIC: df[METRIC]})

# Square canvas: 2400 x 2400 px (symmetric plot)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")
label_rows = 0.17 * n_rings
ax.set_xlim(-1.3, 1.3)
ax.set_ylim(-1.0 - label_rows - 0.1, 1.0)
ax.axis("off")


def ring_points(sweeps):
    """Tidy x/y points of one arc per metric, clockwise from 12 o'clock, ring after ring."""
    parts = []
    for metric, radius, sweep in zip(df[METRIC], radii, sweeps, strict=True):
        theta = np.pi / 2 - np.linspace(0, sweep, max(3, int(sweep * 300)))
        parts.append(pd.DataFrame({"x": radius * np.cos(theta), "y": radius * np.sin(theta), METRIC: metric}))
    return pd.concat(parts, ignore_index=True)


tracks = ring_points(np.full(n_rings, 2 * np.pi))
arcs = ring_points(fractions.to_numpy() * 2 * np.pi)

# seaborn draws each ring as a line per metric, in point order (sort=False), with round caps
line_style = {
    "x": "x",
    "y": "y",
    "hue": METRIC,
    "palette": ring_colors,
    "estimator": None,
    "sort": False,
    "linewidth": LW,
    "solid_capstyle": "round",
    "legend": False,
    "ax": ax,
}
sns.lineplot(data=tracks, alpha=TRACK_ALPHA, **line_style)  # faint full-circle track
sns.lineplot(data=arcs, **line_style)  # progress arc

# seaborn marks the end of each arc: hue + palette keep the metric-to-color mapping in one place
sns.scatterplot(
    data=tips,
    x="x",
    y="y",
    hue=METRIC,
    palette=ring_colors,
    s=LW**2,
    edgecolor=PAGE_BG,
    linewidths=2.0,
    ax=ax,
    legend=False,
    zorder=11,
)

# Center label: completion of the primary (outermost) metric, sized to fit the innermost hole
ax.text(0, 0.05, f"{ratio.iloc[0]:.0%}", ha="center", va="center", fontsize=18, fontweight="bold", color=INK, zorder=10)
ax.text(0, -0.09, df[METRIC].iloc[0], ha="center", va="center", fontsize=9, color=INK_SOFT, zorder=10)

# Per-ring labels below the rings: name in ring color, value / goal / unit beside it
y_top = -1.0 - 0.02
for i, row in df.iterrows():
    y = y_top - 0.17 * i - 0.08
    ax.text(-0.04, y, row[METRIC], ha="right", va="center", fontsize=11, fontweight="bold", color=ring_colors[i])
    ax.text(
        0.04,
        y,
        f"{row[VALUE]:g} / {row[GOAL]:g} {row[UNIT]}  ({ratio.iloc[i]:.0%})",
        ha="left",
        va="center",
        fontsize=11,
        color=INK_MUTED,
    )

# Title: 51 chars, under the 67-char baseline, so the fontsize stays at 12
title = "gauge-activity-rings · python · seaborn · anyplot.ai"
title_fs = max(8, round(12 * min(1.0, 67 / len(title))))
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK, pad=8)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
