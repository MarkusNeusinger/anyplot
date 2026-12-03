"""anyplot.ai
bar-error: Bar Chart with Error Bars
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1

# Columns: set these to your table's column names
GROUP = "Test Group"  # role: category
RATE = "Conversion Rate (%)"  # role: value
CI = "95% CI half-width (%)"  # role: error

# Data: replace this block with your own table, for example df = pd.read_csv("ab_test.csv")
df = pd.DataFrame(
    {
        GROUP: ["Control", "Variant A", "Variant B", "Variant C", "Variant D"],
        RATE: [12.3, 15.8, 14.2, 18.5, 11.7],
        CI: [1.2, 2.1, 1.5, 2.8, 1.0],
    }
)

# Plot: reads only df and the constants above
categories = df[GROUP].tolist()
values = df[RATE].to_numpy()
errors = df[CI].to_numpy()
upper = values + errors
control_value = values[0]
winner = int(np.nanargmax(values))
lift_pct = (values[winner] - control_value) / control_value * 100

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

x = np.arange(len(categories))
bar_width = 0.6

bars = ax.bar(x, values, bar_width, color=BRAND, edgecolor=INK_SOFT, linewidth=1.2, zorder=2)
# Focal point: the winning variant gets a bolder outline, everything else stays even-weighted
bars[winner].set_edgecolor(INK)
bars[winner].set_linewidth(2.2)

ax.errorbar(x, values, yerr=errors, fmt="none", ecolor=INK_SOFT, elinewidth=2.2, capsize=7, capthick=1.8, zorder=3)

# Control baseline reference — lets every variant be read as a lift over Control
ax.axhline(control_value, color=INK_MUTED, linestyle="--", linewidth=1, alpha=0.6, zorder=1)
ax.set_xlim(-0.5, len(categories) - 0.5 + 0.8)
ax.text(
    len(categories) - 0.5 + 0.05,
    control_value,
    f"{categories[0]} baseline",
    ha="left",
    va="bottom",
    fontsize=8,
    color=INK_MUTED,
)

# Value labels above each error cap
label_gap = np.nanmax(upper) * 0.025
for xi, value, top in zip(x, values, upper, strict=True):
    ax.text(xi, top + label_gap, f"{value:.1f}%", ha="center", va="bottom", fontsize=9, color=INK_SOFT)

# Labels and styling
ax.set_xlabel(GROUP, fontsize=10, color=INK)
ax.set_ylabel(RATE, fontsize=10, color=INK)
ax.set_title("bar-error · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xticks(x)
ax.set_xticklabels(categories, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Grid
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK, zorder=0)

# Annotation: ties the focal point to the story the error bars tell
ax.annotate(
    f"{categories[winner]}: {lift_pct:+.0f}% vs {categories[0]} baseline\n(error bars: 95% CI)",
    xy=(winner, upper[winner] + 4.5 * label_gap),
    xytext=(winner - 1.4, upper[winner] + 3.5),
    fontsize=9,
    ha="left",
    va="bottom",
    color=INK_SOFT,
    arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 1},
    bbox={"boxstyle": "round,pad=0.5", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "linewidth": 1},
)

ax.set_ylim(0, np.nanmax(upper) * 1.5)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
