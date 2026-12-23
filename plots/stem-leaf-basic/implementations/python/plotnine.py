""" anyplot.ai
stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_rect,
    element_text,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_y_reverse,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_STEMS = 15  # the stem unit is the smallest power of ten that keeps the stem count at or below this
DIGIT_FONT = "DejaVu Sans Mono"  # equal-width digits, so row length reads as frequency
BACK_TO_BACK_GROUPS = 2  # the back-to-back form splits exactly two groups around the stems

# Columns: set these to your table's column names
UNITS = "Units sold per day"  # role: value
STORE = "Store"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("daily_sales.csv")
elm_street = [52, 47, 61, 38, 55, 70, 64, 43, 59, 47, 81, 56, 34, 62, 67, 49, 53, 76, 45, 58, 64, 41, 73, 56, 85]
harbor_mall = [66, 72, 58, 104, 63, 80, 69, 51, 75, 112, 62, 77, 66, 54, 86, 71, 60, 107, 68, 83, 74, 65, 102, 78, 72]
df = pd.DataFrame(
    {
        STORE: ["Elm Street shop"] * len(elm_street) + ["Harbor Mall shop"] * len(harbor_mall),
        UNITS: elm_street + harbor_mall,
    }
)

# Plot: reads only df and the constants above
data = df.dropna(subset=[UNITS, STORE]).copy()
data[STORE] = data[STORE].astype(str)
groups = data[STORE].unique().tolist()

# Leaf unit from the data's spread; values finer than it are rounded to it first
span = float(data[UNITS].max() - data[UNITS].min())
stem_unit = 10.0 ** np.ceil(np.log10(max(span, 1e-9) / MAX_STEMS))
leaf_unit = stem_unit / 10
decimals = int(max(0, -np.floor(np.log10(leaf_unit))))
scaled = np.round(data[UNITS].astype(float).to_numpy() / leaf_unit).astype(int)
data["stem"] = scaled // 10
data["leaf"] = (scaled % 10).astype(str)
data["rounded"] = scaled * leaf_unit

# Back to back for two groups (first group on the left), otherwise every group to the right
left = groups[:1] if len(groups) == BACK_TO_BACK_GROUPS else []
right = [g for g in groups if g not in left]
data = data.sort_values([STORE, "stem", "leaf"], kind="stable")
data["rank"] = data.groupby([STORE, "stem"], sort=False).cumcount()
row_len = data.groupby(STORE, sort=False)["rank"].max() + 1

stems = np.arange(data["stem"].min(), data["stem"].max() + 1)
stem_chars = max(len(str(s)) for s in stems)
divider = 0.45 * stem_chars + 0.5
first_leaf = divider + 0.9
data["x"] = 0.0
right_starts = {}
start = first_leaf
for g in right:
    right_starts[g] = start
    start += row_len[g] + 1.5
for g in groups:
    rows = data[STORE] == g
    if g in left:
        data.loc[rows, "x"] = -(first_leaf + data.loc[rows, "rank"])
    else:
        data.loc[rows, "x"] = right_starts[g] + data.loc[rows, "rank"]

x_min = -(first_leaf + row_len[left[0]]) if left else -divider - 1
x_max = start - 0.5
top, bottom = stems.min(), stems.max()
stem_df = pd.DataFrame({"x": 0.0, "stem": stems, "label": [str(s) for s in stems]})
divider_df = pd.DataFrame({"x": [-divider, divider] if left else [divider], "y": top - 0.55, "yend": bottom + 0.55})

# Group names above each side, centered over its widest row
label_df = pd.DataFrame(
    {
        STORE: groups,
        "x": [
            -(first_leaf + (row_len[g] - 1) / 2) if g in left else right_starts[g] + (row_len[g] - 1) / 2
            for g in groups
        ],
        "y": top - 1.15,
    }
)

# Reading key built from the first value of the data
key_row = data.loc[data.index.min()]
key_value = f"{key_row['rounded']:.{decimals}f}"
key = f"Key: {key_row['stem']} | {key_row['leaf']} = {key_value} {UNITS.lower()}"
if left:
    key += f"   (left side reads {key_row['leaf']} | {key_row['stem']})"
key += f"   ·   leaf unit = {leaf_unit:g}"

title = "Daily Units Sold by Store · stem-leaf-basic · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * min(1.0, 67 / len(title))))

plot = (
    ggplot()
    + geom_segment(aes(x="x", xend="x", y="y", yend="yend"), data=divider_df, color=INK_SOFT, size=0.8)
    + geom_text(
        aes(x="x", y="stem", label="label"), data=stem_df, family=DIGIT_FONT, size=15, color=INK, fontweight="bold"
    )
    + geom_text(aes(x="x", y="stem", label="leaf", color=STORE), data=data, family=DIGIT_FONT, size=15)
    + geom_text(
        aes(x="x", y="y", label=STORE, color=STORE), data=label_df, size=11, fontweight="bold", show_legend=False
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups, guide=None)
    + scale_y_reverse()
    + coord_cartesian(xlim=(x_min, x_max), ylim=(bottom + 0.6, top - 1.6), expand=False)
    + labs(title=title, caption=key)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=title_size, ha="center", margin={"b": 10}),
        plot_caption=element_text(color=INK_SOFT, size=9, ha="center", margin={"t": 10}),
        plot_margin=0.04,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
