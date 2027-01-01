"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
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

# Constants: the fixed frame of the periodic table
N_GROUPS = 18
N_PERIODS = 7
FBLOCK_START = 2  # the detached rows start under group 3 (x index 2)
# period -> (row name, first atomic number, last atomic number)
FBLOCK = {6: ("Lanthanides", 57, 71), 7: ("Actinides", 89, 103)}
GAP = 0.06
TILE_SIZE = 1 - GAP
TILE_IN = 0.405  # tile edge in inches: 18 tiles fill 91 % of the 8 in canvas width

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
top = N_PERIODS + 0.5 + len(FBLOCK)  # upper edge of period 1: the detached rows and half an empty row sit below
vmin, vmax = df[VALUE].min(), df[VALUE].max()
norm = Normalize(vmin=vmin, vmax=vmax)

# Every element sits at its true group and period; the detached rows are placed by atomic number
tiles = df.copy()
tiles["tile_x"] = tiles[GROUP].astype(float) - 1
tiles["tile_y"] = top - tiles[PERIOD].astype(float)
for i, (period, (_, first_z, _)) in enumerate(FBLOCK.items()):
    row = tiles[GROUP].isna() & (tiles[PERIOD] == period)
    tiles.loc[row, "tile_x"] = FBLOCK_START + tiles.loc[row, ATOMIC_NUMBER].astype(float) - first_z
    tiles.loc[row, "tile_y"] = len(FBLOCK) - 1 - i
tiles = tiles.dropna(subset=["tile_x", "tile_y"])
# Only positions inside the table frame are drawn
tiles = tiles[tiles["tile_x"].between(0, N_GROUPS - 1) & tiles["tile_y"].between(0, top - 1)]
symbol_of = dict(zip(df[ATOMIC_NUMBER], df[SYMBOL], strict=False))

# Landscape 3200×1800 (figsize=(8, 4.5) × dpi=400); equal tiles of TILE_IN inches
FIG_W, FIG_H = 8.0, 4.5
xlim = (-0.3, N_GROUPS + 0.05)
ylim = (-0.05, top + 0.7)
ax_w, ax_h = (xlim[1] - xlim[0]) * TILE_IN, (ylim[1] - ylim[0]) * TILE_IN
fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([(FIG_W - ax_w) / 2 / FIG_W, 0.05 / FIG_H, ax_w / FIG_W, ax_h / FIG_H])
ax.set_facecolor(PAGE_BG)
ax.set_xlim(*xlim)
ax.set_ylim(*ylim)
ax.set_aspect("equal")
ax.axis("off")

# Group numbers (top) and period numbers (left)
for g in range(1, N_GROUPS + 1):
    ax.text(g - 0.5, top + 0.05, str(g), fontsize=6.5, color=INK_MUTED, ha="center", va="bottom")
for p in range(1, N_PERIODS + 1):
    ax.text(-0.1, top - p + 0.5, str(p), fontsize=6.5, color=INK_MUTED, ha="right", va="center")

# Rectangles that text must stay clear of: the colorbar block above groups 3 to 12, then every tile
blocked = [(FBLOCK_START, top - 3, N_GROUPS - 6, top)]

# Tiles: colored by value, grey outlined tiles for elements without one
for z, sym, en, x, y in zip(
    tiles[ATOMIC_NUMBER], tiles[SYMBOL], tiles[VALUE], tiles["tile_x"], tiles["tile_y"], strict=False
):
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
    blocked.append((x, y, x + 1, y + 1))
    ax.text(x + 0.08, y + 0.93, f"{z:g}", fontsize=5.5, color=tiny_tc, ha="left", va="top", zorder=3)
    ax.text(x + 0.5, y + 0.5, sym, fontsize=8.5, color=tc, ha="center", va="center", fontweight="bold", zorder=3)
    if pd.notna(en):
        ax.text(x + 0.5, y + 0.07, f"{en:.2f}", fontsize=5.5, color=tiny_tc, ha="center", va="bottom", zorder=3)

# Placeholder tiles in the group-3 column of periods 6 and 7, and the labels of the detached rows
for i, (period, (name, first_z, last_z)) in enumerate(FBLOCK.items()):
    first_sym, last_sym = symbol_of.get(first_z, first_z), symbol_of.get(last_z, last_z)
    fy = len(FBLOCK) - 1 - i
    xp, yp = FBLOCK_START, top - period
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
    blocked.append((xp, yp, xp + 1, yp + 1))
    ax.text(xp + 0.5, yp + 0.62, f"{first_sym}–{last_sym}", fontsize=6.5, color=INK_SOFT, ha="center", va="center")
    ax.text(xp + 0.5, yp + 0.28, f"{first_z}–{last_z}", fontsize=5.5, color=INK_SOFT, ha="center", va="center")
    ax.text(FBLOCK_START - 0.1, fy + 0.5, name, fontsize=6.5, color=INK_MUTED, ha="right", va="center")

# Annotations: the extremes of the value scale, found from the data, in the first free spot next to their tile
CALLOUT_FS = 6
CHAR_W = 0.105  # width of one 6 pt character in tile units
CALLOUT_H = 0.3
valued = tiles.dropna(subset=[VALUE])
ABOVE, BELOW = 1.05, -0.05 - CALLOUT_H  # bottom edge of the callout relative to its tile's bottom edge
for label, extreme, offsets in (
    ("highest", valued.nlargest(1, VALUE), (ABOVE, BELOW)),
    ("lowest", valued.nsmallest(1, VALUE), (BELOW, ABOVE)),
):
    if extreme.empty:
        continue
    t = extreme.iloc[0]
    text = f"{label} ({t[VALUE]:.2f})"
    w = CHAR_W * len(text)
    options = []
    for dy in offsets:
        for ha, x0 in (("left", t.tile_x), ("right", t.tile_x + 1 - w), ("center", t.tile_x + 0.5 - w / 2)):
            options.append((ha, x0, t.tile_y + dy))
    free = [
        o
        for o in options
        if xlim[0] <= o[1]
        and o[1] + w <= xlim[1]
        and ylim[0] <= o[2]
        and o[2] + CALLOUT_H <= top
        and not any(
            o[1] < bx1 and o[1] + w > bx0 and o[2] < by1 and o[2] + CALLOUT_H > by0 for bx0, by0, bx1, by1 in blocked
        )
    ]
    ha, x0, y0 = (free or options)[0]
    anchor = {"left": x0, "right": x0 + w, "center": x0 + w / 2}[ha]
    ax.text(anchor, y0 + CALLOUT_H / 2, text, fontsize=CALLOUT_FS, color=INK_SOFT, ha=ha, va="center", zorder=5)

# Style: title fontsize scales with its length
title = "Electronegativity · heatmap-periodic-table · python · matplotlib · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK, pad=3)

# Colorbar: in the empty space above groups 3 to 12, ticks at round values plus the data extremes
bar_x0, bar_x1 = FBLOCK_START + 0.3, N_GROUPS - 6 - 0.3
bar_y0, bar_y1 = top - 1.65, top - 1.35
data_to_fig = ax.transData + fig.transFigure.inverted()
(fx0, fy0), (fx1, fy1) = data_to_fig.transform([(bar_x0, bar_y0), (bar_x1, bar_y1)])
cbar_ax = fig.add_axes([fx0, fy0, fx1 - fx0, fy1 - fy0])
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, cax=cbar_ax, orientation="horizontal")
cbar_ax.set_title(VALUE, fontsize=8, color=INK, pad=3)
round_ticks = MaxNLocator(6).tick_values(vmin, vmax)
round_ticks = round_ticks[(round_ticks > vmin) & (round_ticks < vmax)]
ticks = np.unique(np.round(np.concatenate([[vmin], round_ticks, [vmax]]), 2))
cbar.set_ticks(ticks)
cbar.set_ticklabels([f"{t:.2f}" for t in ticks])
cbar.ax.tick_params(labelsize=6.5, colors=INK_SOFT, length=2, width=0.5)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.4)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
