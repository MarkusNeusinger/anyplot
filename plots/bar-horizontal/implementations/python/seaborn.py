"""anyplot.ai
bar-horizontal: Horizontal Bar Chart
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series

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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
TOP_N = 3  # the countries that get the graduated brand-green emphasis

# Columns: set these to your table's column names
COUNTRY = "Country"  # role: category
POPULATION = "Population (millions)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("population.csv")
# Most populous countries (UN 2024 estimates)
df = pd.DataFrame(
    {
        COUNTRY: [
            "India",
            "China",
            "United States",
            "Indonesia",
            "Pakistan",
            "Brazil",
            "Nigeria",
            "Bangladesh",
            "Russia",
            "Mexico",
        ],
        POPULATION: [1417, 1412, 338, 275, 235, 215, 223, 170, 144, 128],
    }
)

# Plot
# Rank descending so the largest bar lands at the top of the horizontal axis
ranked = df.sort_values(POPULATION, ascending=False)[COUNTRY].tolist()
top_country = ranked[0]

# Focal-point emphasis, graduated by rank: sns.light_palette generates a brand-anchored
# tint ramp (reverse=True keeps index 0 pixel-identical to BRAND), so the top countries
# step from full brand green down to a soft tint instead of a flat two-tone split; the
# rest stay muted ink. hue=country + palette=dict is the seaborn-idiomatic per-bar recolor.
rank_shades = sns.light_palette(BRAND, n_colors=TOP_N + 1, reverse=True)[:TOP_N]
color_map = {
    country: (rank_shades[ranked.index(country)] if country in ranked[:TOP_N] else INK_MUTED) for country in df[COUNTRY]
}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

sns.barplot(
    data=df,
    y=COUNTRY,
    x=POPULATION,
    order=ranked,
    hue=COUNTRY,
    palette=color_map,
    legend=False,
    dodge=False,
    edgecolor=PAGE_BG,
    linewidth=1,
    ax=ax,
)

# Value labels at the end of each bar
for container in ax.containers:
    ax.bar_label(container, fmt=lambda v: f"{v:.0f}M", padding=6, fontsize=9, color=INK)

# Mandated title (scales fontsize when longer than the 67-char baseline)
title = "Most Populous Countries (2024) · bar-horizontal · python · seaborn · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = round(12 * ratio)
ax.set_title(title, fontsize=title_fontsize, fontweight="bold", color=INK, pad=16)

ax.set_xlabel(POPULATION, fontsize=10, color=INK)
ax.set_ylabel(COUNTRY, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Bold the highlighted tick label to reinforce the visual emphasis
for tick_label in ax.get_yticklabels():
    if tick_label.get_text() == top_country:
        tick_label.set_fontweight("bold")
        tick_label.set_color(INK)

ax.xaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.set_axisbelow(True)
ax.set_xlim(0, df[POPULATION].max() * 1.12)

sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
