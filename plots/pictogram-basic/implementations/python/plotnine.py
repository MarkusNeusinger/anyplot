"""anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
UNIT = 5  # one icon stands for this many units of the value column

# Columns: set these to your table's column names
CATEGORY = "category"  # role: category
VALUE = "Production (thousand tonnes)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("fruit.csv")
df = pd.DataFrame({CATEGORY: ["Apples", "Grapes", "Oranges", "Bananas", "Strawberries"], VALUE: [35, 28, 22, 18, 12]})

# Plot
GREEN = IMPRINT_PALETTE[0]
LEGEND_LABEL = f"Each square = {UNIT}k tonnes"
categories = df[CATEGORY].tolist()
row_y = {cat: len(categories) - i for i, cat in enumerate(categories)}  # first row of the table at the top

tile = 0.8  # square icons: equal width and height, with coord_fixed

tile_rows = []
for cat, val in zip(df[CATEGORY], df[VALUE], strict=True):
    full_icons = int(val // UNIT)
    frac = (val % UNIT) / UNIT
    for i in range(full_icons):
        tile_rows.append({"y": row_y[cat], "col": i + 1, "width": tile, "layer": "full"})
    if frac > 0:
        px = full_icons + 1
        filled_w = tile * frac
        tile_rows.append({"y": row_y[cat], "col": px, "width": tile, "layer": "outline"})
        tile_rows.append({"y": row_y[cat], "col": px - (tile - filled_w) / 2, "width": filled_w, "layer": "partial"})

tiles = pd.DataFrame(tile_rows)
tiles["unit"] = LEGEND_LABEL
df_full = tiles[tiles["layer"] == "full"]
df_outline = tiles[tiles["layer"] == "outline"]
df_partial = tiles[tiles["layer"] == "partial"]

# Value labels just after the last (possibly partial) icon of each row
n_icons = np.ceil(df[VALUE] / UNIT)
label_df = pd.DataFrame(
    {"y": [row_y[c] for c in categories], "col": n_icons + 0.7, "label": [f"{v:g}k" for v in df[VALUE]]}
)
x_max = n_icons.max() + 1.8

TITLE = "pictogram-basic · python · plotnine · anyplot.ai"

plot = (
    ggplot(df_full, aes(x="col", y="y"))
    # Layer 1: full icon tiles
    + geom_tile(aes(fill="unit"), width=tile, height=tile)
    # Layer 2: partial icon outline (dashed border, faint fill so the unfilled region is visible)
    + geom_tile(
        aes(fill="unit"),
        data=df_outline,
        height=tile,
        width=tile,
        alpha=0.35,
        color=GREEN,
        linetype="dashed",
        size=0.6,
        show_legend=False,
    )
    # Layer 3: partial icon fill (left-aligned proportion)
    + geom_tile(aes(fill="unit", width="width"), data=df_partial, height=tile, show_legend=False)
    # Layer 4: value labels
    + geom_text(aes(label="label"), data=label_df, size=9, color=INK, ha="left", fontweight="bold")
    + scale_fill_manual(values={LEGEND_LABEL: GREEN}, name="")
    + scale_x_continuous(limits=(0.3, x_max), expand=(0, 0))
    + scale_y_continuous(breaks=list(row_y.values()), labels=categories, expand=(0.08, 0.1))
    + coord_fixed(ratio=1)
    + labs(x="", y="", title=TITLE, caption="Partial squares show fractional units")
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 15}),
        plot_caption=element_text(size=7, color=INK_MUTED, ha="left", margin={"t": 12}),
        axis_text_y=element_text(size=9, color=INK_SOFT, ha="right", margin={"r": 10}),
        axis_text_x=element_blank(),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_blank(),
        legend_text=element_text(size=9, color=INK_SOFT),
        plot_margin=0.03,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
