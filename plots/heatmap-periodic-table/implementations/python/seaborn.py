""" anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 90/100 | Updated: 2026-12-01
"""

import os
import sys


# Prevent local seaborn.py from shadowing the installed package
_script_dir = os.path.dirname(os.path.abspath(__file__))
for _p in (_script_dir, "", "."):
    if _p in sys.path:
        sys.path.remove(_p)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, Normalize


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GREY_TILE = "#C8C7C0" if THEME == "light" else "#3A3A37"  # elements without a value, outside the colormap

# Imprint sequential ramp for fields (colored cells that fill the plot), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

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
    },
)

# Constants
F_BLOCK_PERIOD = 8  # periods from this one on are the detached f-block rows, set apart by one gap row
F_BLOCK_LABELS = ["Lanthanides", "Actinides"]


def luminance(rgb):
    """WCAG relative luminance of an sRGB colour with channels in 0..1."""
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# Columns: set these to your table's column names
SYMBOL = "Symbol"  # role: symbol
ATOMIC_NUMBER = "Atomic number"  # role: atomic_number
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
EN = "Electronegativity (Pauling scale)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv")
# Pauling electronegativity; np.nan where none is defined (noble gases, synthetic elements).
# Lanthanides and actinides use periods 8 and 9: the two detached rows below the table.
rows = [
    ("H", 1, 1, 1, 2.20),
    ("He", 2, 1, 18, np.nan),
    ("Li", 3, 2, 1, 0.98),
    ("Be", 4, 2, 2, 1.57),
    ("B", 5, 2, 13, 2.04),
    ("C", 6, 2, 14, 2.55),
    ("N", 7, 2, 15, 3.04),
    ("O", 8, 2, 16, 3.44),
    ("F", 9, 2, 17, 3.98),
    ("Ne", 10, 2, 18, np.nan),
    ("Na", 11, 3, 1, 0.93),
    ("Mg", 12, 3, 2, 1.31),
    ("Al", 13, 3, 13, 1.61),
    ("Si", 14, 3, 14, 1.90),
    ("P", 15, 3, 15, 2.19),
    ("S", 16, 3, 16, 2.58),
    ("Cl", 17, 3, 17, 3.16),
    ("Ar", 18, 3, 18, np.nan),
    ("K", 19, 4, 1, 0.82),
    ("Ca", 20, 4, 2, 1.00),
    ("Sc", 21, 4, 3, 1.36),
    ("Ti", 22, 4, 4, 1.54),
    ("V", 23, 4, 5, 1.63),
    ("Cr", 24, 4, 6, 1.66),
    ("Mn", 25, 4, 7, 1.55),
    ("Fe", 26, 4, 8, 1.83),
    ("Co", 27, 4, 9, 1.88),
    ("Ni", 28, 4, 10, 1.91),
    ("Cu", 29, 4, 11, 1.90),
    ("Zn", 30, 4, 12, 1.65),
    ("Ga", 31, 4, 13, 1.81),
    ("Ge", 32, 4, 14, 2.01),
    ("As", 33, 4, 15, 2.18),
    ("Se", 34, 4, 16, 2.55),
    ("Br", 35, 4, 17, 2.96),
    ("Kr", 36, 4, 18, 3.00),
    ("Rb", 37, 5, 1, 0.82),
    ("Sr", 38, 5, 2, 0.95),
    ("Y", 39, 5, 3, 1.22),
    ("Zr", 40, 5, 4, 1.33),
    ("Nb", 41, 5, 5, 1.60),
    ("Mo", 42, 5, 6, 2.16),
    ("Tc", 43, 5, 7, 1.90),
    ("Ru", 44, 5, 8, 2.20),
    ("Rh", 45, 5, 9, 2.28),
    ("Pd", 46, 5, 10, 2.20),
    ("Ag", 47, 5, 11, 1.93),
    ("Cd", 48, 5, 12, 1.69),
    ("In", 49, 5, 13, 1.78),
    ("Sn", 50, 5, 14, 1.96),
    ("Sb", 51, 5, 15, 2.05),
    ("Te", 52, 5, 16, 2.10),
    ("I", 53, 5, 17, 2.66),
    ("Xe", 54, 5, 18, 2.60),
    ("Cs", 55, 6, 1, 0.79),
    ("Ba", 56, 6, 2, 0.89),
    ("La", 57, 8, 3, 1.10),
    ("Ce", 58, 8, 4, 1.12),
    ("Pr", 59, 8, 5, 1.13),
    ("Nd", 60, 8, 6, 1.14),
    ("Pm", 61, 8, 7, 1.13),
    ("Sm", 62, 8, 8, 1.17),
    ("Eu", 63, 8, 9, 1.20),
    ("Gd", 64, 8, 10, 1.20),
    ("Tb", 65, 8, 11, 1.10),
    ("Dy", 66, 8, 12, 1.22),
    ("Ho", 67, 8, 13, 1.23),
    ("Er", 68, 8, 14, 1.24),
    ("Tm", 69, 8, 15, 1.25),
    ("Yb", 70, 8, 16, 1.10),
    ("Lu", 71, 8, 17, 1.27),
    ("Hf", 72, 6, 4, 1.30),
    ("Ta", 73, 6, 5, 1.50),
    ("W", 74, 6, 6, 2.36),
    ("Re", 75, 6, 7, 1.90),
    ("Os", 76, 6, 8, 2.20),
    ("Ir", 77, 6, 9, 2.20),
    ("Pt", 78, 6, 10, 2.28),
    ("Au", 79, 6, 11, 2.54),
    ("Hg", 80, 6, 12, 2.00),
    ("Tl", 81, 6, 13, 1.62),
    ("Pb", 82, 6, 14, 2.33),
    ("Bi", 83, 6, 15, 2.02),
    ("Po", 84, 6, 16, 2.00),
    ("At", 85, 6, 17, 2.20),
    ("Rn", 86, 6, 18, np.nan),
    ("Fr", 87, 7, 1, 0.70),
    ("Ra", 88, 7, 2, 0.90),
    ("Ac", 89, 9, 3, 1.10),
    ("Th", 90, 9, 4, 1.30),
    ("Pa", 91, 9, 5, 1.50),
    ("U", 92, 9, 6, 1.38),
    ("Np", 93, 9, 7, 1.36),
    ("Pu", 94, 9, 8, 1.28),
    ("Am", 95, 9, 9, 1.30),
    ("Cm", 96, 9, 10, 1.30),
    ("Bk", 97, 9, 11, 1.30),
    ("Cf", 98, 9, 12, 1.30),
    ("Es", 99, 9, 13, 1.30),
    ("Fm", 100, 9, 14, 1.30),
    ("Md", 101, 9, 15, 1.30),
    ("No", 102, 9, 16, 1.30),
    ("Lr", 103, 9, 17, np.nan),
    ("Rf", 104, 7, 4, np.nan),
    ("Db", 105, 7, 5, np.nan),
    ("Sg", 106, 7, 6, np.nan),
    ("Bh", 107, 7, 7, np.nan),
    ("Hs", 108, 7, 8, np.nan),
    ("Mt", 109, 7, 9, np.nan),
    ("Ds", 110, 7, 10, np.nan),
    ("Rg", 111, 7, 11, np.nan),
    ("Cn", 112, 7, 12, np.nan),
    ("Nh", 113, 7, 13, np.nan),
    ("Fl", 114, 7, 14, np.nan),
    ("Mc", 115, 7, 15, np.nan),
    ("Lv", 116, 7, 16, np.nan),
    ("Ts", 117, 7, 17, np.nan),
    ("Og", 118, 7, 18, np.nan),
]
df = pd.DataFrame(rows, columns=[SYMBOL, ATOMIC_NUMBER, PERIOD, GROUP, EN])

# Plot: reads only df and the constants above
values = pd.to_numeric(df[EN], errors="coerce").to_numpy(dtype=float, na_value=np.nan)
vmin, vmax = np.nanmin(values), np.nanmax(values)
norm = Normalize(vmin=vmin, vmax=vmax)

# Rows follow the rank of the period and columns the rank of the group; the detached f-block periods
# are set apart from the main body by one gap row
period_rank = {p: i for i, p in enumerate(sorted(df[PERIOD].unique()))}
group_rank = {g: i for i, g in enumerate(sorted(df[GROUP].unique()))}
main_periods = [p for p in period_rank if p < F_BLOCK_PERIOD]
detached = [p for p in period_rank if p >= F_BLOCK_PERIOD]
n_rows = len(period_rank) + (1 if detached else 0)
n_cols = len(group_rank)

cells = []  # (row, col, symbol, atomic number, value)
for sym, num, grp, per, val in zip(df[SYMBOL], df[ATOMIC_NUMBER], df[GROUP], df[PERIOD], values, strict=True):
    cells.append((period_rank[per] + (1 if per >= F_BLOCK_PERIOD else 0), group_rank[grp], sym, num, val))

grid_values = np.full((n_rows, n_cols), np.nan)
symbol_grid = np.full((n_rows, n_cols), "", dtype=object)
text_color = {}
for row, col, sym, _num, val in cells:
    if np.isnan(val):
        text_color[(row, col)] = INK
        continue
    grid_values[row, col] = val
    symbol_grid[row, col] = sym
    # Dark or light text, whichever contrasts more with the tile colour
    lum = luminance(imprint_seq(norm(val)))
    on_dark = (lum + 0.05) / (luminance((0.102, 0.102, 0.09)) + 0.05)
    on_light = (luminance((0.941, 0.937, 0.91)) + 0.05) / (lum + 0.05)
    text_color[(row, col)] = "#1A1A17" if on_dark > on_light else "#F0EFE8"

# Star placeholders at group 3 of the periods that hand a series to the f-block
stars = []
series_col = {}  # first column of each detached row
for i, p in enumerate(detached):
    series_col[i] = group_rank[df.loc[df[PERIOD] == p, GROUP].min()]
    source_row = len(main_periods) - len(detached) + i
    if source_row >= 0:
        stars.append((source_row, series_col[i], "*" * (i + 1)))

title = "Electronegativity Trends · heatmap-periodic-table · python · seaborn · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title)))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.heatmap(
    grid_values,
    ax=ax,
    cmap=imprint_seq,
    mask=np.isnan(grid_values),
    linewidths=0.6,
    linecolor=PAGE_BG,
    vmin=vmin,
    vmax=vmax,
    cbar=True,
    cbar_kws={"shrink": 0.6, "pad": 0.02, "aspect": 18},
    annot=symbol_grid,
    fmt="",
    annot_kws={"fontsize": 8.5, "fontweight": "bold"},
    xticklabels=False,
    yticklabels=False,
)
ax.set_aspect("equal")

# Symbols drawn by seaborn take the tile's text colour and sit slightly below the centre
for txt in ax.texts:
    x, y = txt.get_position()
    txt.set_color(text_color[(int(y), int(x))])
    txt.set_position((x, y + 0.06))

# Grey tiles and their symbols for elements without a value, stars for the f-block placeholders
for row, col, sym, _num, val in cells:
    if np.isnan(val):
        ax.add_patch(plt.Rectangle((col, row), 1, 1, facecolor=GREY_TILE, edgecolor=PAGE_BG, linewidth=0.6, zorder=2))
        ax.text(
            col + 0.5, row + 0.56, sym, ha="center", va="center", fontsize=8.5, color=INK, fontweight="bold", zorder=3
        )
for row, col, star in stars:
    ax.text(col + 0.5, row + 0.56, star, ha="center", va="center", fontsize=7, color=INK_SOFT, zorder=3)

# Atomic number in the top-left corner of every tile
for row, col, _sym, num, _val in cells:
    ax.text(col + 0.08, row + 0.12, str(num), ha="left", va="top", fontsize=4.6, color=text_color[(row, col)], zorder=3)

# Value below the symbol on the two extremes of the table
for extreme in (np.nanargmax(values), np.nanargmin(values)):
    row, col = cells[extreme][:2]
    ax.text(
        col + 0.5,
        row + 0.86,
        f"{grid_values[row, col]:.2f}",
        ha="center",
        va="center",
        fontsize=4.6,
        color=text_color[(row, col)],
        zorder=4,
    )

# Series labels in the empty left columns of the detached rows
for i, label in enumerate(F_BLOCK_LABELS[: len(detached)]):
    ax.text(
        series_col[i] / 2,
        len(main_periods) + 1 + i + 0.5,
        label,
        ha="center",
        va="center",
        fontsize=5.5,
        color=INK_SOFT,
        style="italic",
        zorder=3,
    )

# Colorbar styling
cbar = ax.collections[0].colorbar
cbar.set_label(EN, color=INK, fontsize=8, labelpad=5)
cbar.ax.tick_params(colors=INK_SOFT, labelsize=7)
cbar.outline.set_edgecolor(INK_SOFT)

for spine in ax.spines.values():
    spine.set_visible(False)
ax.set_xlabel("")
ax.set_ylabel("")
ax.set_title(title, fontsize=title_fs, color=INK, fontweight="medium", pad=8)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
