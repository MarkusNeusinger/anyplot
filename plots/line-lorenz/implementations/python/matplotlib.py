""" anyplot.ai
line-lorenz: Lorenz Curve with Gini Coefficient
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MultipleLocator, PercentFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
REGION = "Tourist region"  # role: group
MUNICIPALITY_SHARE = "Cumulative share of municipalities, lowest revenue first"  # role: population_share
REVENUE_SHARE = "Cumulative share of tourism revenue"  # role: income_share

# Data: replace this block with your own table, for example df = pd.read_csv("lorenz.csv")
# Annual tourism revenue of 40 municipalities in each of three invented regions,
# sorted from lowest to highest and accumulated into shares
rng = np.random.default_rng(42)
regions = {"Lake Ostrin": 0.55, "Varsel Alps": 0.95, "Marenna Coast": 1.45}
frames = []
for name, spread in regions.items():
    revenue = np.sort(rng.lognormal(mean=2.0, sigma=spread, size=40))
    frames.append(
        pd.DataFrame(
            {
                REGION: name,
                MUNICIPALITY_SHARE: np.linspace(0, 1, revenue.size + 1),
                REVENUE_SHARE: np.concatenate([[0.0], np.cumsum(revenue) / revenue.sum()]),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.plot([0, 1], [0, 1], color=INK, linewidth=1.6, linestyle=(0, (5, 3)), label="Line of equality", zorder=3)

curves = []
for i, (region, rows) in enumerate(df.groupby(REGION, sort=False)):
    rows = rows.dropna(subset=[MUNICIPALITY_SHARE, REVENUE_SHARE]).sort_values(MUNICIPALITY_SHARE)
    x = rows[MUNICIPALITY_SHARE].to_numpy(dtype=float)
    y = rows[REVENUE_SHARE].to_numpy(dtype=float)
    curves.append((region, x, y, 1 - 2 * np.trapezoid(y, x), IMPRINT_PALETTE[i]))

# Widest gap shaded first; each narrower gap first knocks out the tints below it
# with the page color, so every band reads in its own curve's color where gaps stack
for _, x, y, _, color in sorted(curves, key=lambda c: -c[3]):
    ax.fill_between(x, y, x, color=PAGE_BG, linewidth=0, zorder=1)
    ax.fill_between(x, y, x, color=color, alpha=0.22, linewidth=0, zorder=1)
for region, x, y, gini, color in curves:
    ax.plot(x, y, color=color, linewidth=2.5, label=f"{region}  ·  Gini {gini:.2f}", zorder=4)

# Style
title = "Tourism Revenue Concentration · line-lorenz · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, y=0.97)
ax.set_xlabel(MUNICIPALITY_SHARE, fontsize=10, color=INK)
ax.set_ylabel(REVENUE_SHARE, fontsize=10, color=INK)
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.set_aspect("equal")
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_locator(MultipleLocator(0.2))
    axis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.grid(True, alpha=0.15, color=INK, linewidth=0.8)
ax.set_axisbelow("line")  # grid above the opaque gap fills, below the curves

leg = ax.legend(loc="upper left", fontsize=8, title=REGION, title_fontsize=8, frameon=True, borderpad=0.8)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

fig.subplots_adjust(left=0.12, right=0.96, bottom=0.1, top=0.92)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
