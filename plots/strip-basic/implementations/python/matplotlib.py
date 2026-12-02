"""anyplot.ai
strip-basic: Basic Strip Plot
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
JITTER_WIDTH = 0.18  # half-width of the sideways jitter, in category units (spec: 0.1-0.3)

# Columns: set these to your table's column names
LINE = "Production Line"  # role: category
DIAMETER = "Shaft Diameter (mm)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("shafts.csv")
# Shaft outer-diameter inspection across four production lines (target 25.000 mm)
np.random.seed(42)
distributions = {
    "Line A": (25.002, 0.015, 60),
    "Line B": (24.995, 0.018, 55),
    "Line C": (25.038, 0.035, 48),
    "Line D": (24.998, 0.020, 52),
}
df = pd.DataFrame(
    {
        LINE: np.repeat(list(distributions), [n for _, _, n in distributions.values()]),
        DIAMETER: np.concatenate([np.random.normal(mean, std, n) for mean, std, n in distributions.values()]),
    }
)

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

groups = df.groupby(LINE, sort=False)
for i, (_, rows) in enumerate(groups):
    jitter = np.random.uniform(-JITTER_WIDTH, JITTER_WIDTH, len(rows))
    ax.scatter(
        i + jitter,
        rows[DIAMETER],
        s=110,
        alpha=0.65,
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        edgecolors=PAGE_BG,
        linewidth=0.5,
        zorder=3,
    )
    ax.hlines(rows[DIAMETER].mean(), i - 0.32, i + 0.32, colors=INK, linewidth=2.5, zorder=4)

# Style
ax.set_xticks(range(len(groups)), [name for name, _ in groups])
ax.set_xlabel(LINE, fontsize=10, color=INK)
ax.set_ylabel(DIAMETER, fontsize=10, color=INK)
ax.set_title("strip-basic · python · matplotlib · anyplot.ai", fontsize=13, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_xlim(-0.6, len(groups) - 0.4)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

fig.subplots_adjust(left=0.1, right=0.97, top=0.9, bottom=0.13)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
