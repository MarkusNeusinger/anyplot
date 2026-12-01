"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Created: 2026-06-15
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.ticker import MaxNLocator


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRAY_TILE = "#C8C7C0" if THEME == "light" else "#3A3A37"

# Imprint sequential ramp (fields: tiles fill the plot), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
FBLOCK_START = 2  # f-block rows start under group 3 (x index 2)
FBLOCK_NAMES = ["Lanthanides", "Actinides"]  # the detached series, in period order
GAP = 0.06
TILE_SIZE = 1 - GAP

# Columns: set these to your table's column names
SYMBOL = "Symbol"  # role: symbol
ATOMIC_NUMBER = "Atomic number"  # role: atomic_number
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
VALUE = "Electronegativity (Pauling scale)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv")
# One row per element; lanthanides and actinides have no group (NaN) and sit in the detached rows.
df = pd.DataFrame(
    [
        (1, "H", 1, 1, 2.2),
        (2, "He", 18, 1, None),
        (3, "Li", 1, 2, 0.98),
        (4, "Be", 2, 2, 1.57),
        (5, "B", 13, 2, 2.04),
        (6, "C", 14, 2, 2.55),
        (7, "N", 15, 2, 3.04),
        (8, "O", 16, 2, 3.44),
        (9, "F", 17, 2, 3.98),
        (10, "Ne", 18, 2, None),
        (11, "Na", 1, 3, 0.93),
        (12, "Mg", 2, 3, 1.31),
        (13, "Al", 13, 3, 1.61),
        (14, "Si", 14, 3, 1.9),
        (15, "P", 15, 3, 2.19),
        (16, "S", 16, 3, 2.58),
        (17, "Cl", 17, 3, 3.16),
        (18, "Ar", 18, 3, None),
        (19, "K", 1, 4, 0.82),
        (20, "Ca", 2, 4, 1.0),
        (21, "Sc", 3, 4, 1.36),
        (22, "Ti", 4, 4, 1.54),
        (23, "V", 5, 4, 1.63),
        (24, "Cr", 6, 4, 1.66),
        (25, "Mn", 7, 4, 1.55),
        (26, "Fe", 8, 4, 1.83),
        (27, "Co", 9, 4, 1.88),
        (28, "Ni", 10, 4, 1.91),
        (29, "Cu", 11, 4, 1.9),
        (30, "Zn", 12, 4, 1.65),
        (31, "Ga", 13, 4, 1.81),
        (32, "Ge", 14, 4, 2.01),
        (33, "As", 15, 4, 2.18),
        (34, "Se", 16, 4, 2.55),
        (35, "Br", 17, 4, 2.96),
        (36, "Kr", 18, 4, 3.0),
        (37, "Rb", 1, 5, 0.82),
        (38, "Sr", 2, 5, 0.95),
        (39, "Y", 3, 5, 1.22),
        (40, "Zr", 4, 5, 1.33),
        (41, "Nb", 5, 5, 1.6),
        (42, "Mo", 6, 5, 2.16),
        (43, "Tc", 7, 5, 1.9),
        (44, "Ru", 8, 5, 2.2),
        (45, "Rh", 9, 5, 2.28),
        (46, "Pd", 10, 5, 2.2),
        (47, "Ag", 11, 5, 1.93),
        (48, "Cd", 12, 5, 1.69),
        (49, "In", 13, 5, 1.78),
        (50, "Sn", 14, 5, 1.96),
        (51, "Sb", 15, 5, 2.05),
        (52, "Te", 16, 5, 2.1),
        (53, "I", 17, 5, 2.66),
        (54, "Xe", 18, 5, 2.6),
        (55, "Cs", 1, 6, 0.79),
        (56, "Ba", 2, 6, 0.89),
        (57, "La", None, 6, 1.1),
        (58, "Ce", None, 6, 1.12),
        (59, "Pr", None, 6, 1.13),
        (60, "Nd", None, 6, 1.14),
        (61, "Pm", None, 6, None),
        (62, "Sm", None, 6, 1.17),
        (63, "Eu", None, 6, None),
        (64, "Gd", None, 6, 1.2),
        (65, "Tb", None, 6, None),
        (66, "Dy", None, 6, 1.22),
        (67, "Ho", None, 6, 1.23),
        (68, "Er", None, 6, 1.24),
        (69, "Tm", None, 6, 1.25),
        (70, "Yb", None, 6, None),
        (71, "Lu", None, 6, 1.27),
        (72, "Hf", 4, 6, 1.3),
        (73, "Ta", 5, 6, 1.5),
        (74, "W", 6, 6, 2.36),
        (75, "Re", 7, 6, 1.9),
        (76, "Os", 8, 6, 2.2),
        (77, "Ir", 9, 6, 2.2),
        (78, "Pt", 10, 6, 2.28),
        (79, "Au", 11, 6, 2.54),
        (80, "Hg", 12, 6, 2.0),
        (81, "Tl", 13, 6, 2.04),
        (82, "Pb", 14, 6, 2.33),
        (83, "Bi", 15, 6, 2.02),
        (84, "Po", 16, 6, 2.0),
        (85, "At", 17, 6, 2.2),
        (86, "Rn", 18, 6, None),
        (87, "Fr", 1, 7, 0.7),
        (88, "Ra", 2, 7, 0.9),
        (89, "Ac", None, 7, 1.1),
        (90, "Th", None, 7, 1.3),
        (91, "Pa", None, 7, 1.5),
        (92, "U", None, 7, 1.38),
        (93, "Np", None, 7, 1.36),
        (94, "Pu", None, 7, 1.28),
        (95, "Am", None, 7, 1.3),
        (96, "Cm", None, 7, 1.3),
        (97, "Bk", None, 7, 1.3),
        (98, "Cf", None, 7, 1.3),
        (99, "Es", None, 7, 1.3),
        (100, "Fm", None, 7, 1.3),
        (101, "Md", None, 7, 1.3),
        (102, "No", None, 7, 1.3),
        (103, "Lr", None, 7, None),
        (104, "Rf", 4, 7, None),
        (105, "Db", 5, 7, None),
        (106, "Sg", 6, 7, None),
        (107, "Bh", 7, 7, None),
        (108, "Hs", 8, 7, None),
        (109, "Mt", 9, 7, None),
        (110, "Ds", 10, 7, None),
        (111, "Rg", 11, 7, None),
        (112, "Cn", 12, 7, None),
        (113, "Nh", 13, 7, None),
        (114, "Fl", 14, 7, None),
        (115, "Mc", 15, 7, None),
        (116, "Lv", 16, 7, None),
        (117, "Ts", 17, 7, None),
        (118, "Og", 18, 7, None),
    ],
    columns=[ATOMIC_NUMBER, SYMBOL, GROUP, PERIOD, VALUE],
)

# Plot: reads only df and the constants above
group_values = np.sort(df[GROUP].dropna().unique())
period_values = np.sort(df[PERIOD].unique())
n_groups = len(group_values)
n_periods = len(period_values)
top = n_periods + 3  # y of the upper edge of period 1; two empty rows separate the f-block
vmin, vmax = df[VALUE].min(), df[VALUE].max()
norm = Normalize(vmin=vmin, vmax=vmax)

# Tile positions come from the fixed table layout (the rank of its group and period), never from the values
tiles = df.copy()
is_f = tiles[GROUP].isna()
period_rank = tiles[PERIOD].rank(method="dense") - 1  # 0 for the first period
tiles["x"] = tiles[GROUP].rank(method="dense") - 1
tiles.loc[is_f, "x"] = FBLOCK_START + tiles[is_f].groupby(PERIOD).cumcount()
tiles["y"] = np.where(is_f, n_periods - 1 - period_rank, top - 1 - period_rank)

# Landscape 3200×1800 (figsize=(8, 4.5) × dpi=400)
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0.01, 0.15, 0.98, 0.80])
ax.set_facecolor(PAGE_BG)
ax.set_xlim(-0.25, n_groups + 0.1)
ax.set_ylim(-0.6, top + 0.2)
ax.set_aspect("equal")
ax.axis("off")

# Period labels (left margin) and group labels (top)
for i, p in enumerate(period_values):
    ax.text(-0.12, top - i - 0.5, f"{p:g}", fontsize=3.6, color=INK_MUTED, ha="right", va="center")
for i, g in enumerate(group_values):
    ax.text(i + 0.5, top, f"{g:g}", fontsize=3.6, color=INK_MUTED, ha="center", va="bottom")

# Tiles: colored by value, grey outlined tiles for elements without one
for row in tiles.itertuples(index=False):
    z, sym, en, x, y = row[0], row[1], row[4], row.x, row.y
    if pd.notna(en):
        rgba = imprint_seq(norm(en))
        lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
        tile_color, edge = rgba, "none"
        tc = "#1A1A17" if lum > 0.45 else "#F0EFE8"
        tiny_tc = "#2A2A27" if lum > 0.45 else "#E0DFD8"
    else:
        tile_color, edge = GRAY_TILE, INK_MUTED
        tc, tiny_tc = INK_SOFT, INK_SOFT
    ax.add_patch(
        mpatches.Rectangle(
            (x + GAP / 2, y + GAP / 2),
            TILE_SIZE,
            TILE_SIZE,
            facecolor=tile_color,
            edgecolor=edge,
            linewidth=0.25,
            zorder=2,
        )
    )
    ax.text(
        x + GAP / 2 + 0.07,
        y + TILE_SIZE + GAP / 2 - 0.07,
        str(z),
        fontsize=3.6,
        color=tiny_tc,
        ha="left",
        va="top",
        zorder=3,
    )
    ax.text(x + 0.5, y + 0.52, sym, fontsize=5.8, color=tc, ha="center", va="center", fontweight="bold", zorder=3)
    if pd.notna(en):
        ax.text(
            x + 0.5, y + GAP / 2 + 0.09, f"{en:.2f}", fontsize=3.4, color=tiny_tc, ha="center", va="bottom", zorder=3
        )

# Placeholder tiles in the group-3 column of periods 6 and 7, and the labels of the detached rows
for (_, series), name in zip(tiles[is_f].groupby(PERIOD), FBLOCK_NAMES, strict=False):
    first, last = series.iloc[0], series.iloc[-1]
    fy = first.y  # row of the detached series; its placeholder sits three rows up, in its own period
    xp, yp = FBLOCK_START, fy + 3
    ax.add_patch(
        mpatches.Rectangle(
            (xp + GAP / 2, yp + GAP / 2),
            TILE_SIZE,
            TILE_SIZE,
            facecolor=GRAY_TILE,
            edgecolor=INK_MUTED,
            linewidth=0.5,
            linestyle="--",
            zorder=2,
        )
    )
    ax.text(
        xp + 0.5,
        yp + 0.62,
        f"{first[SYMBOL]}–{last[SYMBOL]}",
        fontsize=3.8,
        color=INK_SOFT,
        ha="center",
        va="center",
        zorder=3,
    )
    ax.text(
        xp + 0.5,
        yp + 0.30,
        f"{first[ATOMIC_NUMBER]}–{last[ATOMIC_NUMBER]}",
        fontsize=3.4,
        color=INK_SOFT,
        ha="center",
        va="center",
        zorder=3,
    )
    ax.text(FBLOCK_START - 0.5, fy + 0.5, name, fontsize=3.6, color=INK_MUTED, ha="center", va="center", rotation=90)

# Annotations: the extremes of the colour scale, found from the data
arrow = {"arrowstyle": "-", "color": INK_MUTED, "lw": 0.5, "shrinkA": 0, "shrinkB": 1}
hi = tiles.loc[tiles[VALUE].idxmax()]
lo = tiles.loc[tiles[VALUE].idxmin()]
ax.annotate(
    f"highest ({hi[VALUE]:.2f})",
    xy=(hi.x + 0.5, hi.y + 1),
    xytext=(0, 9),
    textcoords="offset points",
    fontsize=3.2,
    color=INK_SOFT,
    ha="center",
    va="bottom",
    arrowprops=arrow,
    zorder=5,
)
ax.annotate(
    f"lowest ({lo[VALUE]:.2f})",
    xy=(lo.x + 0.5, lo.y),
    xytext=(0, -9),
    textcoords="offset points",
    fontsize=3.2,
    color=INK_SOFT,
    ha="center",
    va="top",
    arrowprops=arrow,
    zorder=5,
)

# Style: title fontsize scales with its length
title = "Electronegativity · heatmap-periodic-table · python · matplotlib · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK, pad=6)

# Colorbar: ticks at round values plus the data extremes
cbar_ax = fig.add_axes([0.22, 0.095, 0.56, 0.03])
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, cax=cbar_ax, orientation="horizontal")
cbar.set_label(VALUE, fontsize=5.5, color=INK, labelpad=3)
round_ticks = MaxNLocator(6).tick_values(vmin, vmax)
round_ticks = round_ticks[(round_ticks > vmin) & (round_ticks < vmax)]
ticks = np.unique(np.round(np.concatenate([[vmin], round_ticks, [vmax]]), 2))
cbar.set_ticks(ticks)
cbar.set_ticklabels([f"{t:.2f}" for t in ticks])
cbar.ax.tick_params(labelsize=4.5, colors=INK_SOFT, length=2, width=0.5)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.4)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
