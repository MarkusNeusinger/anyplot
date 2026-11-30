""" anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 80/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    guide_legend,
    labs,
    scale_color_identity,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_discrete,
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
categories = df[CATEGORY].tolist()
fruit_colors = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}
cat_order = categories[::-1]  # first row of the table at the top

tile_w, tile_h = 0.82, 0.70

tile_rows = []
for cat, val in zip(df[CATEGORY], df[VALUE], strict=True):
    full_icons = int(val // UNIT)
    frac = (val % UNIT) / UNIT
    for i in range(full_icons):
        tile_rows.append({CATEGORY: cat, "col": i + 1, "border": "none", "width": tile_w, "layer": "full"})
    if frac > 0:
        px = full_icons + 1
        filled_w = tile_w * frac
        tile_rows.append({CATEGORY: cat, "col": px, "border": fruit_colors[cat], "width": tile_w, "layer": "outline"})
        tile_rows.append(
            {
                CATEGORY: cat,
                "col": px - (tile_w - filled_w) / 2,
                "border": "none",
                "width": filled_w,
                "layer": "partial",
            }
        )

tiles = pd.DataFrame(tile_rows)
tiles[CATEGORY] = pd.Categorical(tiles[CATEGORY], categories=cat_order, ordered=True)
df_full = tiles[tiles["layer"] == "full"]
df_outline = tiles[tiles["layer"] == "outline"]
df_partial = tiles[tiles["layer"] == "partial"]

# Value labels just after the last (possibly partial) icon of each row
n_icons = np.ceil(df[VALUE] / UNIT)
label_df = pd.DataFrame(
    {
        CATEGORY: pd.Categorical(df[CATEGORY], categories=cat_order, ordered=True),
        "col": n_icons + 0.7,
        "label": [f"{v:g}k" for v in df[VALUE]],
    }
)
x_max = n_icons.max() + 2.0

TITLE = "pictogram-basic · python · plotnine · anyplot.ai"

plot = (
    ggplot(df_full, aes(x="col", y=CATEGORY))
    # Layer 1: Full icon tiles — fill mapped to category via Imprint palette
    + geom_tile(aes(fill=CATEGORY), width=tile_w, height=tile_h)
    # Layer 2: Partial icon outline (dashed border, faint fill so unfilled region is visible)
    + geom_tile(
        aes(fill=CATEGORY, color="border"),
        data=df_outline,
        height=tile_h,
        width=tile_w,
        alpha=0.5,
        linetype="dashed",
        size=0.6,
        show_legend=False,
    )
    # Layer 3: Partial icon fill (left-aligned proportion)
    + geom_tile(aes(fill=CATEGORY, width="width"), data=df_partial, height=tile_h, show_legend=False)
    # Layer 4: Value labels
    + geom_text(
        aes(x="col", y=CATEGORY, label="label"), data=label_df, size=5.5, color=INK, ha="left", fontweight="bold"
    )
    + scale_fill_manual(
        name=f"Each square = {UNIT}k tonnes",
        values=fruit_colors,
        breaks=categories[:1],
        labels=[""],
        guide=guide_legend(nrow=1),
    )
    + scale_color_identity()
    + scale_x_continuous(limits=(0.3, x_max), expand=(0, 0))
    + scale_y_discrete(expand=(0.08, 0.1))
    + labs(x="", y="", title=TITLE, caption="Partial squares show fractional units  ·  Source: FAO estimates")
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 15}),
        plot_caption=element_text(size=7, color=INK_MUTED, ha="left", margin={"t": 12}),
        axis_text_y=element_text(size=8, color=INK_SOFT, ha="right", margin={"r": 10}),
        axis_text_x=element_blank(),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=8, weight="bold", color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        plot_margin=0.03,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
