""" anyplot.ai
ecdf-basic: Basic ECDF Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import seaborn as sns


# Theme tokens — Imprint palette + theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.alpha": 0.12,
    },
)

# Columns: set these to your table's column names
FLIPPER = "Flipper length (mm)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("flippers.csv")
df = (
    sns.load_dataset("penguins")
    .dropna(subset=["flipper_length_mm"])
    .rename(columns={"flipper_length_mm": FLIPPER})[[FLIPPER]]
    .reset_index(drop=True)
)

# Plot: one step function over every observation
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.ecdfplot(data=df, x=FLIPPER, color=IMPRINT_PALETTE[0], linewidth=2.5, ax=ax)

title = "Penguin Flipper Lengths · ecdf-basic · python · seaborn · anyplot.ai"
n = len(title)
title_fontsize = round(12 * 67 / n) if n > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.set_xlabel(FLIPPER, fontsize=10, color=INK)
ax.set_ylabel("Cumulative proportion", fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_ylim(0, 1)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)
ax.set_axisbelow(True)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
