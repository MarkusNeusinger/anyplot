""" anyplot.ai
bar-pareto: Pareto Chart with Cumulative Line
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from matplotlib.patches import Patch


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — position 1 is always first series
BAR_VITAL = "#009E73"  # Imprint pos 1 (brand green) — vital few bars
LINE_COLOR = "#4467A3"  # Imprint pos 3 (blue) — cumulative % line

# Constants
THRESHOLD = 80  # Pareto 80/20 reference, in percent

# Columns: set these to your table's column names
DEFECT = "Defect Type"  # role: category
COUNT = "Frequency"  # role: count

# Data — manufacturing defect analysis
# Replace this block with your own table, for example df = pd.read_csv("defects.csv")
df = pd.DataFrame(
    {
        DEFECT: ["Scratches", "Dents", "Misalignment", "Cracks", "Discoloration", "Burrs", "Warping", "Contamination"],
        COUNT: [142, 98, 71, 45, 32, 18, 12, 7],
    }
)

# Plot
table = df.sort_values(COUNT, ascending=False, ignore_index=True)
counts = table[COUNT].to_numpy()
cumulative_pct = np.cumsum(counts) / counts.sum() * 100
n_bars = len(table)
x = np.arange(n_bars)

# Vital few: bars that collectively account for >= THRESHOLD % of the total
cross_idx = np.searchsorted(cumulative_pct, THRESHOLD)  # first bar index at or past the threshold
vital_count = cross_idx + 1
bar_colors = [BAR_VITAL if i < vital_count else INK_MUTED for i in range(n_bars)]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bars = ax.bar(x, counts, color=bar_colors, width=0.65, zorder=2, edgecolor=PAGE_BG, linewidth=0.5)
ax.bar_label(bars, fontsize=8, fontweight="bold", padding=4, color=INK)

ax2 = ax.twinx()
ax2.patch.set_visible(False)
ax2.plot(
    x,
    cumulative_pct,
    color=LINE_COLOR,
    marker="o",
    markersize=6,
    linewidth=2.5,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.5,
    zorder=3,
)
ax2.axhline(y=THRESHOLD, color=LINE_COLOR, linestyle="--", linewidth=1.2, alpha=0.6, zorder=1)

# Annotate the threshold crossing at its interpolated x position
lo = max(0, cross_idx - 1)
cross_x = np.interp(THRESHOLD, cumulative_pct[lo : cross_idx + 1], x[lo : cross_idx + 1])
ax2.annotate(
    f"{THRESHOLD}% reached\n({vital_count} of {n_bars} types)",
    xy=(cross_x, THRESHOLD),
    xytext=(70, -45),
    textcoords="offset points",
    fontsize=8,
    color=INK,
    fontweight="bold",
    arrowprops={"arrowstyle": "->", "color": LINE_COLOR, "lw": 1.5},
    bbox={"boxstyle": "round,pad=0.4", "fc": ELEVATED_BG, "ec": LINE_COLOR, "alpha": 0.9},
    zorder=4,
)

# Labels & title
ax.set_title("bar-pareto · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=8)
ax.set_xlabel(DEFECT, fontsize=10, color=INK)
ax.set_ylabel(COUNT, fontsize=10, color=INK)
ax2.set_ylabel("Cumulative %", fontsize=10, color=LINE_COLOR)

ax.set_xticks(x)
ax.set_xticklabels(table[DEFECT], fontsize=8, rotation=20, ha="right", color=INK_SOFT)
ax.tick_params(axis="y", labelsize=8, labelcolor=INK_SOFT, length=0)
ax.tick_params(axis="x", length=0)
ax2.tick_params(axis="y", labelsize=8, labelcolor=LINE_COLOR, length=0)
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))

ax2.set_ylim(0, 110)
ax.set_ylim(0, counts.max() * 1.18)
ax.set_xlim(-0.5, n_bars - 0.5)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_color(LINE_COLOR)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

# Grid
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Legend distinguishing vital few from trivial many
legend_elements = [
    Patch(facecolor=BAR_VITAL, edgecolor=PAGE_BG, label="Vital few"),
    Patch(facecolor=INK_MUTED, edgecolor=PAGE_BG, label="Trivial many"),
]
leg = ax.legend(handles=legend_elements, fontsize=8, loc="upper right", bbox_to_anchor=(0.99, 0.44), frameon=True)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.08, right=0.88, top=0.93, bottom=0.16)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
