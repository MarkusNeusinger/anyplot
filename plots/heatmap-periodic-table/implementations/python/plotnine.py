""" anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-01
"""

import os
import sys


sys.path = [p for p in sys.path if os.path.abspath(p) != os.getcwd()]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_reverse,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
NA_TILE = "#E0DFD8" if THEME == "light" else "#2C2C28"

# Imprint palette (categorical positions); this plot is continuous and uses the sequential ramp below
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (filled tiles), as (position, hex) stops, low to high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
F_BLOCK = ((57, 71), (89, 103))  # atomic-number ranges of the lanthanides and actinides, drawn as detached rows
F_BLOCK_OFFSET = 2.5  # the detached rows sit this far below their period's main row, beyond a one-row gap
PLACEHOLDER = "*"  # marks the group-3 slot that the detached rows continue

# Columns: set these to your table's column names
SYMBOL = "Symbol"  # role: symbol
NUMBER = "Atomic number"  # role: atomic_number
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
VALUE = "Pauling electronegativity"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv")
# (symbol, atomic number, group column, period, Pauling electronegativity; None = no value)
# fmt: off
elements = [
    ("H", 1, 1, 1, 2.20), ("He", 2, 18, 1, None), ("Li", 3, 1, 2, 0.98),
    ("Be", 4, 2, 2, 1.57), ("B", 5, 13, 2, 2.04), ("C", 6, 14, 2, 2.55),
    ("N", 7, 15, 2, 3.04), ("O", 8, 16, 2, 3.44), ("F", 9, 17, 2, 3.98),
    ("Ne", 10, 18, 2, None), ("Na", 11, 1, 3, 0.93), ("Mg", 12, 2, 3, 1.31),
    ("Al", 13, 13, 3, 1.61), ("Si", 14, 14, 3, 1.90), ("P", 15, 15, 3, 2.19),
    ("S", 16, 16, 3, 2.58), ("Cl", 17, 17, 3, 3.16), ("Ar", 18, 18, 3, None),
    ("K", 19, 1, 4, 0.82), ("Ca", 20, 2, 4, 1.00), ("Sc", 21, 3, 4, 1.36),
    ("Ti", 22, 4, 4, 1.54), ("V", 23, 5, 4, 1.63), ("Cr", 24, 6, 4, 1.66),
    ("Mn", 25, 7, 4, 1.55), ("Fe", 26, 8, 4, 1.83), ("Co", 27, 9, 4, 1.88),
    ("Ni", 28, 10, 4, 1.91), ("Cu", 29, 11, 4, 1.90), ("Zn", 30, 12, 4, 1.65),
    ("Ga", 31, 13, 4, 1.81), ("Ge", 32, 14, 4, 2.01), ("As", 33, 15, 4, 2.18),
    ("Se", 34, 16, 4, 2.55), ("Br", 35, 17, 4, 2.96), ("Kr", 36, 18, 4, 3.00),
    ("Rb", 37, 1, 5, 0.82), ("Sr", 38, 2, 5, 0.95), ("Y", 39, 3, 5, 1.22),
    ("Zr", 40, 4, 5, 1.33), ("Nb", 41, 5, 5, 1.60), ("Mo", 42, 6, 5, 2.16),
    ("Tc", 43, 7, 5, 1.90), ("Ru", 44, 8, 5, 2.20), ("Rh", 45, 9, 5, 2.28),
    ("Pd", 46, 10, 5, 2.20), ("Ag", 47, 11, 5, 1.93), ("Cd", 48, 12, 5, 1.69),
    ("In", 49, 13, 5, 1.78), ("Sn", 50, 14, 5, 1.96), ("Sb", 51, 15, 5, 2.05),
    ("Te", 52, 16, 5, 2.10), ("I", 53, 17, 5, 2.66), ("Xe", 54, 18, 5, 2.60),
    ("Cs", 55, 1, 6, 0.79), ("Ba", 56, 2, 6, 0.89), ("La", 57, 3, 6, 1.10),
    ("Ce", 58, 4, 6, 1.12), ("Pr", 59, 5, 6, 1.13), ("Nd", 60, 6, 6, 1.14),
    ("Pm", 61, 7, 6, 1.13), ("Sm", 62, 8, 6, 1.17), ("Eu", 63, 9, 6, 1.20),
    ("Gd", 64, 10, 6, 1.20), ("Tb", 65, 11, 6, 1.10), ("Dy", 66, 12, 6, 1.22),
    ("Ho", 67, 13, 6, 1.23), ("Er", 68, 14, 6, 1.24), ("Tm", 69, 15, 6, 1.25),
    ("Yb", 70, 16, 6, 1.10), ("Lu", 71, 17, 6, 1.27), ("Hf", 72, 4, 6, 1.30),
    ("Ta", 73, 5, 6, 1.50), ("W", 74, 6, 6, 2.36), ("Re", 75, 7, 6, 1.90),
    ("Os", 76, 8, 6, 2.20), ("Ir", 77, 9, 6, 2.20), ("Pt", 78, 10, 6, 2.28),
    ("Au", 79, 11, 6, 2.54), ("Hg", 80, 12, 6, 2.00), ("Tl", 81, 13, 6, 1.62),
    ("Pb", 82, 14, 6, 2.33), ("Bi", 83, 15, 6, 2.02), ("Po", 84, 16, 6, 2.00),
    ("At", 85, 17, 6, 2.20), ("Rn", 86, 18, 6, None), ("Fr", 87, 1, 7, 0.70),
    ("Ra", 88, 2, 7, 0.90), ("Ac", 89, 3, 7, 1.10), ("Th", 90, 4, 7, 1.30),
    ("Pa", 91, 5, 7, 1.50), ("U", 92, 6, 7, 1.38), ("Np", 93, 7, 7, 1.36),
    ("Pu", 94, 8, 7, 1.28), ("Am", 95, 9, 7, 1.30), ("Cm", 96, 10, 7, 1.30),
    ("Bk", 97, 11, 7, 1.30), ("Cf", 98, 12, 7, 1.30), ("Es", 99, 13, 7, 1.30),
    ("Fm", 100, 14, 7, 1.30), ("Md", 101, 15, 7, 1.30), ("No", 102, 16, 7, 1.30),
    ("Lr", 103, 17, 7, None), ("Rf", 104, 4, 7, None), ("Db", 105, 5, 7, None),
    ("Sg", 106, 6, 7, None), ("Bh", 107, 7, 7, None), ("Hs", 108, 8, 7, None),
    ("Mt", 109, 9, 7, None), ("Ds", 110, 10, 7, None), ("Rg", 111, 11, 7, None),
    ("Cn", 112, 12, 7, None), ("Nh", 113, 13, 7, None), ("Fl", 114, 14, 7, None),
    ("Mc", 115, 15, 7, None), ("Lv", 116, 16, 7, None), ("Ts", 117, 17, 7, None),
    ("Og", 118, 18, 7, None),
]
# fmt: on
df = pd.DataFrame(elements, columns=[SYMBOL, NUMBER, GROUP, PERIOD, VALUE])

# Plot: reads only df and the constants above
is_f = pd.concat([df[NUMBER].between(lo, hi) for lo, hi in F_BLOCK], axis=1).any(axis=1)
tiles = df.assign(row=np.where(is_f, df[PERIOD] + F_BLOCK_OFFSET, df[PERIOD]).astype(float))

# Empty slot in the group-3 column of the periods whose f-block is detached
slot = tiles[is_f].groupby(PERIOD, as_index=False)[GROUP].min()
slot[SYMBOL] = PLACEHOLDER
slot[NUMBER] = 0
slot[VALUE] = np.nan
slot["row"] = slot[PERIOD].astype(float)
tiles = pd.concat([tiles, slot], ignore_index=True)

# Tile text: whichever of the two ink colors contrasts more with the tile's fill
positions, hexes = zip(*SEQ_FIELDS, strict=True)
stops = np.array([[int(h[i : i + 2], 16) for i in (1, 3, 5)] for h in hexes]) / 255
lo, hi = tiles[VALUE].min(), tiles[VALUE].max()
t = ((tiles[VALUE] - lo) / (hi - lo)).fillna(0).to_numpy()
fill_rgb = np.stack([np.interp(t, positions, stops[:, c]) for c in range(3)], axis=1)


def luminance(rgb):
    lin = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([0.2126, 0.7152, 0.0722])


dark_ink, light_ink = "#1A1A17", "#F0EFE8"
lum_fill = luminance(fill_rgb)
lum_dark = luminance(np.array([[int(dark_ink[i : i + 2], 16) for i in (1, 3, 5)]]) / 255)[0]
lum_light = luminance(np.array([[int(light_ink[i : i + 2], 16) for i in (1, 3, 5)]]) / 255)[0]
contrast_dark = (lum_fill + 0.05) / (lum_dark + 0.05)
contrast_light = (lum_light + 0.05) / (lum_fill + 0.05)
tiles["text_color"] = np.where(
    tiles[VALUE].isna(), INK_SOFT, np.where(contrast_dark >= contrast_light, dark_ink, light_ink)
)
tiles["number_label"] = ["" if pd.isna(v) or v <= 0 else str(int(v)) for v in tiles[NUMBER]]
tiles["value_label"] = ["" if pd.isna(v) else f"{v:.2f}" for v in tiles[VALUE]]

# Reference labels: group numbers above the table, period numbers to its left
main = tiles[tiles["row"] == tiles[PERIOD]]
df_groups = pd.DataFrame({"x": sorted(main[GROUP].unique()), "y": main["row"].min() - 0.7})
df_groups["label"] = df_groups["x"].astype(str)
df_periods = pd.DataFrame({"x": main[GROUP].min() - 0.8, "y": sorted(main["row"].unique())})
df_periods["label"] = df_periods["y"].astype(int).astype(str)

title = "heatmap-periodic-table · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title)))

plot = (
    ggplot(tiles, aes(x=GROUP, y="row"))
    + geom_tile(aes(fill=VALUE), width=0.92, height=0.92)
    # Element symbol: centre of each tile
    + geom_text(aes(label=SYMBOL, color="text_color"), size=8, fontweight="bold", va="center", ha="center")
    # Atomic number: top-left corner
    + geom_text(
        aes(label="number_label", color="text_color"), size=5, nudge_x=-0.4, nudge_y=0.3, va="center", ha="left"
    )
    # Property value: bottom centre
    + geom_text(aes(label="value_label", color="text_color"), size=5, nudge_y=-0.3, va="center", ha="center")
    + geom_text(
        data=df_groups,
        mapping=aes(x="x", y="y", label="label"),
        color=INK_SOFT,
        size=7,
        ha="center",
        va="center",
        inherit_aes=False,
    )
    + geom_text(
        data=df_periods,
        mapping=aes(x="x", y="y", label="label"),
        color=INK_SOFT,
        size=7,
        ha="center",
        va="center",
        inherit_aes=False,
    )
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_FIELDS],
        values=[p for p, _ in SEQ_FIELDS],
        na_value=NA_TILE,
        name=VALUE.replace(" ", "\n", 1),
    )
    + scale_color_identity(guide=None)
    + scale_x_continuous(expand=(0, 0.5))
    + scale_y_reverse(expand=(0, 0.5))
    + coord_fixed(ratio=1)
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(color=INK, size=title_size, ha="center"),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_text=element_text(color=INK_SOFT, size=6),
        legend_title=element_text(color=INK, size=8),
        legend_position="right",
        plot_margin=0.02,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
