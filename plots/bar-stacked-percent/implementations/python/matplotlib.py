"""anyplot.ai
bar-stacked-percent: 100% Stacked Bar Chart
Library: matplotlib 3.11.1 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_MIN_SHARE = 8  # shares below this percentage stay unlabeled so slivers stay clean
LABEL_DARK, LABEL_LIGHT = "#1A1A17", "#F0EFE8"  # the two label inks, picked per fill

# Columns: set these to your table's column names
COUNTRY = "Country"  # role: category
SOURCE = "Energy source"  # role: component
GENERATION = "Generation (TWh)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("energy.csv")
df = pd.DataFrame(
    {
        COUNTRY: np.repeat(["Germany", "France", "UK", "Spain", "Italy", "Poland"], 5),
        SOURCE: ["Renewables", "Nuclear", "Natural Gas", "Coal", "Other"] * 6,
        GENERATION: [250, 70, 85, 110, 30]  # Germany
        + [120, 380, 45, 5, 25]  # France
        + [180, 55, 140, 15, 35]  # UK
        + [220, 60, 90, 10, 25]  # Spain
        + [130, 0, 180, 25, 40]  # Italy
        + [50, 0, 25, 200, 20],  # Poland
    }
)


# Plot: reads only df and the constants above
def luminance(color):
    """Relative luminance of a hex color."""
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def label_ink(fill):
    """Dark or light label ink, whichever has the higher contrast ratio on the fill."""
    on_fill = luminance(fill)
    vs_dark = (on_fill + 0.05) / (luminance(LABEL_DARK) + 0.05)
    vs_light = (luminance(LABEL_LIGHT) + 0.05) / (on_fill + 0.05)
    return LABEL_DARK if vs_dark >= vs_light else LABEL_LIGHT


table = df.pivot_table(index=COUNTRY, columns=SOURCE, values=GENERATION, sort=False)
percentages = table.div(table.sum(axis=1), axis=0) * 100

# Standout segment (largest single share) gets a subtle size emphasis
standout_row, standout_col = np.unravel_index(np.nanargmax(percentages.to_numpy(dtype=float)), percentages.shape)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

x = np.arange(len(table.index))
bar_width = 0.6
bottom = np.zeros(len(table.index))

for i, component in enumerate(percentages.columns):
    shares = percentages[component].to_numpy()
    bars = ax.bar(
        x, shares, bar_width, bottom=bottom, label=component, color=IMPRINT_PALETTE[i], edgecolor=PAGE_BG, linewidth=1.0
    )

    # In-segment percentage labels, ink chosen per fill for contrast
    labels = [f"{pct:.0f}%" if pct >= LABEL_MIN_SHARE else "" for pct in shares]
    label_artists = ax.bar_label(
        bars, labels=labels, label_type="center", fontsize=9, fontweight="bold", color=label_ink(IMPRINT_PALETTE[i])
    )

    # Emphasize the single largest segment in the whole chart (data storytelling focal point)
    if i == standout_col:
        label_artists[standout_row].set_fontsize(11)

    bottom += np.nan_to_num(shares)

# Style
ax.set_xlabel(COUNTRY, fontsize=10, color=INK)
ax.set_ylabel("Percentage (%)", fontsize=10, color=INK)
ax.set_title("bar-stacked-percent · python · matplotlib · anyplot.ai", fontsize=12, color=INK, fontweight="medium")

ax.set_xticks(x, table.index, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

ax.set_ylim(0, 100)
ax.set_yticks([0, 25, 50, 75, 100])

# Legend
leg = ax.legend(title=SOURCE, fontsize=8, title_fontsize=8, loc="upper left", bbox_to_anchor=(1.02, 1))
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.8)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

# Grid
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
