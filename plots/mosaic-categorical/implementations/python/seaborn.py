""" anyplot.ai
mosaic-categorical: Mosaic Plot for Categorical Association Analysis
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 79/100 | Updated: 2026-12-03
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
TILE_INK = "#1A1A17"  # dark text on the tiles: the fills are identical in both themes and need 4.5:1 contrast

# Imprint palette: all eight positions in canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
PASSENGER_CLASS = "Passenger Class"  # role: category_1
SURVIVAL = "Survival Status"  # role: category_2

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
titanic = sns.load_dataset("titanic")
df = titanic[["class", "survived"]].rename(columns={"class": PASSENGER_CLASS, "survived": SURVIVAL})
df[SURVIVAL] = pd.Categorical(df[SURVIVAL].map({1: "Survived", 0: "Did Not Survive"}), ["Survived", "Did Not Survive"])

# Plot: reads only df and the constants above
table = df.groupby([PASSENGER_CLASS, SURVIVAL], observed=True).size().unstack(fill_value=0)
levels_1 = list(table.index)
levels_2 = list(table.columns)
level_colors = sns.color_palette(IMPRINT_PALETTE, n_colors=len(levels_2))
col_widths = table.sum(axis=1) / table.to_numpy().sum()
col_heights = table.div(table.sum(axis=1), axis=0)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

gap = 0.015
plot_left, plot_bottom = 0.17, 0.14
plot_width, plot_height = 0.68, 0.78

x_start = plot_left
for level_1 in levels_1:
    width = col_widths[level_1] * plot_width - gap
    y_start = plot_bottom

    for j, level_2 in enumerate(levels_2):
        height = col_heights.loc[level_1, level_2] * plot_height - gap / 2
        rect = mpatches.FancyBboxPatch(
            (x_start + gap / 2, y_start + gap / 4),
            width,
            height,
            boxstyle="round,pad=0,rounding_size=0.008",
            facecolor=level_colors[j],
            edgecolor=PAGE_BG,
            linewidth=1.5,
        )
        ax.add_patch(rect)

        if height > 0.05:
            ax.text(
                x_start + gap / 2 + width / 2,
                y_start + gap / 4 + height / 2,
                f"{table.loc[level_1, level_2]}",
                ha="center",
                va="center",
                fontsize=11,
                fontweight="bold",
                color=TILE_INK,
            )
        y_start += height + gap / 2

    ax.text(
        x_start + gap / 2 + width / 2,
        plot_bottom - 0.02,
        level_1,
        ha="center",
        va="top",
        fontsize=10,
        fontweight="bold",
        color=INK,
    )
    x_start += col_widths[level_1] * plot_width

# Row labels on the left, at the mean tile height of each level
mean_heights = col_heights.mean(axis=0) * plot_height
row_y = plot_bottom + mean_heights.cumsum() - mean_heights / 2
for level_2, y in row_y.items():
    ax.text(
        plot_left - 0.015,
        y,
        level_2.replace("Did Not ", "Did Not\n"),
        ha="right",
        va="center",
        fontsize=10,
        fontweight="bold",
        color=INK,
    )

ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

# Style
ax.set_title(
    "Titanic Survival by Class · mosaic-categorical · python · seaborn · anyplot.ai",
    fontsize=11,
    fontweight="bold",
    pad=8,
    color=INK,
)

legend_elements = [
    mpatches.Patch(facecolor=level_colors[j], edgecolor=PAGE_BG, linewidth=1, label=level_2)
    for j, level_2 in enumerate(levels_2)
]
ax.legend(
    handles=legend_elements,
    title=SURVIVAL,
    loc="center left",
    fontsize=8,
    title_fontsize=9,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    bbox_to_anchor=(0.88, 0.50),
    labelcolor=INK,
)

ax.text(
    plot_left + plot_width / 2,
    plot_bottom - 0.08,
    PASSENGER_CLASS,
    ha="center",
    va="top",
    fontsize=10,
    fontweight="bold",
    color=INK,
)
ax.text(
    0.015,
    plot_bottom + plot_height / 2,
    SURVIVAL,
    ha="left",
    va="center",
    fontsize=10,
    fontweight="bold",
    rotation=90,
    color=INK,
)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
