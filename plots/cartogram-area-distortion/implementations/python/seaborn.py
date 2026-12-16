""" anyplot.ai
cartogram-area-distortion: Cartogram with Area Distortion by Data Value
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-16
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_rgb


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the first position is the brand green; tiles are colored by a continuous variable,
# so the sequential "fields" ramp of the Imprint palette (colored cells fill the plot) is used.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FIELD_STOPS = (
    [(0, "#66E2B2"), (0.369, IMPRINT_PALETTE[0]), (0.803, "#024582"), (1, "#351E45")]
    if THEME == "light"
    else [(0, "#404C02"), (0.487, IMPRINT_PALETTE[0]), (1, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", FIELD_STOPS)

# Columns: set these to your table's column names
STATE = "State"  # role: label
GRID_ROW = "Grid row"  # role: y
GRID_COL = "Grid column"  # role: x
POPULATION = "Population (millions)"  # role: value
GDP = "GDP per capita (thousand EUR)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("regions.csv")
# German federal states on an approximate tile grid; population 2023, GDP per capita 2023 (rounded)
df = pd.DataFrame(
    [
        # state, grid row, grid column, population (millions), GDP per capita (thousand EUR)
        ("SH", 0, 2, 2.95, 40),
        ("MV", 0, 4, 1.62, 33),
        ("HB", 1, 0, 0.68, 54),
        ("NI", 1, 1, 8.00, 43),
        ("HH", 1, 2, 1.89, 76),
        ("BE", 1, 3, 3.78, 49),
        ("BB", 1, 4, 2.57, 36),
        ("NW", 2, 0, 18.14, 46),
        ("HE", 2, 1, 6.39, 58),
        ("TH", 2, 2, 2.13, 36),
        ("ST", 2, 3, 2.18, 35),
        ("SN", 2, 4, 4.09, 37),
        ("RP", 3, 0, 4.15, 44),
        ("BW", 3, 1, 11.28, 53),
        ("BY", 3, 2, 13.37, 58),
        ("SL", 4, 0, 0.99, 42),
    ],
    columns=[STATE, GRID_ROW, GRID_COL, POPULATION, GDP],
)

# Plot: reads only df and the constants above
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
        "font.family": "sans-serif",
    },
)

# 8 x 4.5 in @ dpi 400 -> 3200 x 1800 px (hard canvas contract)
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
gs = fig.add_gridspec(2, 2, width_ratios=[1.45, 1], height_ratios=[1.35, 1], wspace=0.04, hspace=0.12)
gs.update(left=0.03, right=0.97, bottom=0.04, top=0.90)
ax_main = fig.add_subplot(gs[:, 0])
ax_ref = fig.add_subplot(gs[0, 1])
ax_key = fig.add_subplot(gs[1, 1])

x_lim = (df[GRID_COL].min() - 0.7, df[GRID_COL].max() + 0.7)
y_lim = (df[GRID_ROW].max() + 0.7, df[GRID_ROW].min() - 0.7)
for ax in (ax_main, ax_ref):
    ax.set_aspect("equal")
    ax.set_xlim(*x_lim)
    ax.set_ylim(*y_lim)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    sns.despine(ax=ax, left=True, bottom=True)
ax_key.axis("off")

# Marker size: the largest tile fills 92 % of a grid cell; area (points^2) is linear in population from zero
fig.canvas.draw()
pt_per_cell = ax_main.get_window_extent().height / abs(y_lim[1] - y_lim[0]) * 72 / fig.dpi
pop_max = df[POPULATION].max()
size_max = (0.92 * pt_per_cell) ** 2
gdp_norm = Normalize(df[GDP].min(), df[GDP].max())

# Main cartogram: square tiles with area proportional to population, colored by GDP per capita
sns.scatterplot(
    data=df,
    x=GRID_COL,
    y=GRID_ROW,
    size=POPULATION,
    sizes=(0, size_max),
    size_norm=(0, pop_max),
    hue=GDP,
    hue_norm=gdp_norm,
    palette=imprint_seq,
    marker="s",
    edgecolor=PAGE_BG,
    linewidth=0.8,
    legend=False,
    ax=ax_main,
)

# State abbreviations: tile-contrast ink on large tiles, page-contrast ink below the small ones
for _, row in df.iterrows():
    side_cells = np.sqrt(row[POPULATION] / pop_max) * 0.92
    fill_lum = np.dot(to_rgb(imprint_seq(gdp_norm(row[GDP]))), [0.2126, 0.7152, 0.0722])
    on_tile = "#1A1A17" if fill_lum > 0.42 else "#FAF8F1"
    if side_cells >= 0.42:
        has_callout = row[POPULATION] >= 8
        ax_main.text(
            row[GRID_COL],
            row[GRID_ROW] - (0.07 if has_callout else 0),
            row[STATE],
            ha="center",
            va="center",
            fontsize=6 + 4 * side_cells,
            fontweight="bold",
            color=on_tile,
        )
        if has_callout:
            ax_main.text(
                row[GRID_COL],
                row[GRID_ROW] + 0.17,
                f"{row[POPULATION]:.0f}M",
                ha="center",
                va="center",
                fontsize=5.5,
                color=on_tile,
            )
    else:
        ax_main.text(
            row[GRID_COL],
            row[GRID_ROW] + side_cells / 2 + 0.07,
            row[STATE],
            ha="center",
            va="top",
            fontsize=6,
            fontweight="bold",
            color=INK_SOFT,
        )

ax_main.set_title(
    "cartogram-area-distortion · python · seaborn · anyplot.ai",
    fontsize=12,
    fontweight="medium",
    color=INK,
    loc="left",
    pad=14,
)
ax_main.text(
    0.0,
    1.015,
    "German states: tile area ∝ population, color = GDP per capita",
    ha="left",
    va="bottom",
    fontsize=7.5,
    color=INK_MUTED,
    fontstyle="italic",
    transform=ax_main.transAxes,
)

# Reference panel: the same grid with every state at equal area
sns.scatterplot(
    data=df,
    x=GRID_COL,
    y=GRID_ROW,
    hue=GDP,
    hue_norm=gdp_norm,
    palette=imprint_seq,
    marker="s",
    s=(0.5 * pt_per_cell) ** 2,
    edgecolor=PAGE_BG,
    linewidth=0.6,
    legend=False,
    ax=ax_ref,
)
ax_ref.set_title("Equal-area reference", fontsize=9, fontweight="medium", color=INK, pad=6)

# Legend panel: colorbar for the secondary variable and size keys for what area represents
cax = ax_key.inset_axes([0.08, 0.84, 0.84, 0.08])
cbar = fig.colorbar(ScalarMappable(norm=gdp_norm, cmap=imprint_seq), cax=cax, orientation="horizontal")
cbar.set_label(GDP, fontsize=8, color=INK)
cbar.ax.tick_params(labelsize=7, colors=INK_SOFT, length=2)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.6)

ax_key.text(0.08, 0.46, "Tile area = population", fontsize=8, color=INK, transform=ax_key.transAxes, va="center")
key_values = [1, 4, 10]
key_x = [0.12, 0.36, 0.64]
for value, kx in zip(key_values, key_x, strict=True):
    ax_key.scatter(
        [kx],
        [0.2],
        s=size_max * value / pop_max,
        marker="s",
        color=INK_MUTED,
        edgecolor=PAGE_BG,
        linewidth=0.6,
        transform=ax_key.transAxes,
        clip_on=False,
    )
    ax_key.text(
        kx + 0.09, 0.2, f"{value}M", fontsize=7, color=INK_SOFT, ha="left", va="center", transform=ax_key.transAxes
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
