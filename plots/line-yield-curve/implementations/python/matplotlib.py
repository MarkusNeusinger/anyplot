"""anyplot.ai
line-yield-curve: Yield Curve (Interest Rate Term Structure)
Library: matplotlib 3.11.2 | Python 3.13.16
Quality: pending | Updated: 2026-10-09
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens — see default-style-guide.md "Theme-adaptive Chrome"
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic exception: the inverted (recession-signal) curve takes Imprint matte red
INVERTED_COLOR = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
MATURITY = "Maturity"  # role: maturity
YEARS = "Maturity (years)"  # role: maturity_years
YIELD = "Yield (%)"  # role: yield_pct
DATE = "Curve"  # role: date

# Data: replace this block with your own table, for example df = pd.read_csv("yields.csv")
# U.S. Treasury yield curves across three monetary-policy regimes: a normal curve (Jan 2022),
# an inverted curve (Oct 2023) and a re-steepening curve (Jan 2025)
maturity_labels = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
maturity_years = [1 / 12, 0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
curve_yields = {
    "Jan 2022 (Normal)": [0.08, 0.21, 0.47, 0.78, 1.18, 1.42, 1.72, 1.90, 1.93, 2.28, 2.25],
    "Oct 2023 (Inverted)": [5.54, 5.55, 5.52, 5.46, 5.05, 4.80, 4.62, 4.65, 4.73, 5.07, 4.95],
    "Jan 2025 (Normalizing)": [4.36, 4.34, 4.32, 4.22, 4.20, 4.23, 4.38, 4.47, 4.58, 4.85, 4.84],
}
df = pd.DataFrame(
    {
        DATE: np.repeat(list(curve_yields), len(maturity_labels)),
        MATURITY: maturity_labels * len(curve_yields),
        YEARS: maturity_years * len(curve_yields),
        YIELD: np.concatenate(list(curve_yields.values())),
    }
)

# Plot
curves = {name: rows.reset_index(drop=True) for name, rows in df.groupby(DATE, sort=False)}
ticks = next(iter(curves.values()))

# Inverted curve: the one whose shortest maturity yields most above its longest
spreads = {name: rows[YIELD].iloc[0] - rows[YIELD].iloc[-1] for name, rows in curves.items()}
inverted = max(spreads, key=spreads.get) if max(spreads.values()) > 0 else None
other_colors = [c for c in IMPRINT_PALETTE if c != INVERTED_COLOR]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

colors = {}
for name, rows in curves.items():
    colors[name] = (
        INVERTED_COLOR if name == inverted else other_colors[(len(colors) - (inverted in colors)) % len(other_colors)]
    )
    ax.plot(
        rows[YEARS],
        rows[YIELD],
        color=colors[name],
        linewidth=2.5,
        label=name,
        marker="o",
        markersize=7,
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.0,
    )

# Inversion region: from the curve's peak down to its trough, shaded under the peak level
if inverted is not None:
    inv = curves[inverted]
    peak_idx = int(inv[YIELD].idxmax())
    trough_idx = int(inv[YIELD].idxmin())
    if peak_idx < trough_idx:
        span = inv.iloc[peak_idx : trough_idx + 1]
        ax.fill_between(span[YEARS], span[YIELD], inv[YIELD].iloc[peak_idx], alpha=0.18, color=INVERTED_COLOR)
        target = inv.iloc[trough_idx - 1]
        ax.annotate(
            "Yield curve inversion",
            xy=(target[YEARS], target[YIELD]),
            xytext=(84, 31),
            textcoords="offset points",
            fontsize=9,
            color=INK,
            fontweight="medium",
            arrowprops={"arrowstyle": "->", "color": INVERTED_COLOR, "lw": 1.2},
        )

# Style
title = "line-yield-curve · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

ax.set_xlabel(MATURITY, fontsize=10, color=INK)
ax.set_ylabel(YIELD, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)

ax.set_xscale("log")
ax.set_xticks(ticks[YEARS])
ax.set_xticklabels(ticks[MATURITY])
ax.minorticks_off()
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT, length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, length=0)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

leg = ax.legend(fontsize=8, frameon=True, loc="lower right")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.97, top=0.93, bottom=0.12)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
