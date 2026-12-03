"""anyplot.ai
upset-basic: UpSet Plot for Multi-Set Intersection Analysis
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Created: 2026-05-13
"""

import os
import sys


# Prevent this file from shadowing the installed plotnine package
sys.path = [p for p in sys.path if p not in ("", os.path.dirname(os.path.abspath(__file__)))]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_rect,
    element_text,
    geom_point,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"
DOT_DIM = "#C8C7BF" if THEME == "light" else "#3D3D38"

# Constants
N_INTERSECTIONS = 14  # the largest intersections shown; smaller combinations are left out

# Columns: set these to your table's column names
ELEMENT = "Gene"  # role: element
SETS = "Experiments"  # role: sets

# Data: replace this block with your own table, for example df = pd.read_json("genes.json")
np.random.seed(42)
experiments = ["RNA-seq A", "RNA-seq B", "ChIP-seq", "ATAC-seq", "Proteomics"]
n_genes = 600
probs = [0.45, 0.40, 0.30, 0.25, 0.20]
membership = np.column_stack([np.random.binomial(1, p, n_genes) for p in probs])
for idx in np.where(membership.sum(axis=1) == 0)[0]:
    membership[idx, np.random.randint(0, len(experiments))] = 1
df = pd.DataFrame(
    {
        ELEMENT: [f"GENE{i + 1:04d}" for i in range(n_genes)],
        SETS: [", ".join(experiments[j] for j in np.flatnonzero(row)) for row in membership],
    }
)

# Plot: reads only df and the constants above
member_lists = df[SETS].dropna().str.split(", ")
member_sets = member_lists.apply(frozenset)
set_sizes = member_lists.explode().value_counts()
set_names = list(set_sizes.index)
n_sets = len(set_names)
top_ints = member_sets.value_counts().head(N_INTERSECTIONS)
n_cols = len(top_ints)

# Set rows: the largest set at the top
set_row_y = {name: float(n_sets - i) for i, name in enumerate(set_names)}

BAR_BASE = n_sets + 2.0
BAR_MAX_H = n_sets * 2.2
bar_scale = BAR_MAX_H / top_ints.max()

# Set-size bars extend left from SET_BAR_RIGHT, the set names sit between them and the matrix
SET_BAR_MAXW = 4.2
SET_NAME_X = 0.6
SET_NAME_W = 2.3
SET_BAR_RIGHT = SET_NAME_X - SET_NAME_W - 0.3
set_bar_scale = SET_BAR_MAXW / set_sizes.max()

# Intersection bars and their count labels
int_bars_df = pd.DataFrame(
    {
        "xmin": np.arange(n_cols) + 0.65,
        "xmax": np.arange(n_cols) + 1.35,
        "ymin": BAR_BASE,
        "ymax": BAR_BASE + top_ints.to_numpy() * bar_scale,
    }
)
count_labels_df = pd.DataFrame(
    {"x": np.arange(n_cols) + 1.0, "y": int_bars_df["ymax"] + 0.4, "label": top_ints.astype(str).to_numpy()}
)

# Dot matrix: every set x column, filled where the set takes part
dots_df = pd.DataFrame(
    [
        {"x": col_i + 1.0, "y": set_row_y[name], "active": name in members}
        for col_i, members in enumerate(top_ints.index)
        for name in set_names
    ]
)
active_dots = dots_df[dots_df["active"]]
dim_dots = dots_df[~dots_df["active"]]

# Connecting segments for multi-set intersections
segs_df = active_dots.groupby("x")["y"].agg(y="min", yend="max").reset_index()
segs_df["xend"] = segs_df["x"]
segs_df = segs_df[segs_df["y"] < segs_df["yend"]]

# Set-size bars with their number labels, and the set names
set_bars_df = pd.DataFrame(
    {
        "xmin": SET_BAR_RIGHT - set_sizes.to_numpy() * set_bar_scale,
        "xmax": SET_BAR_RIGHT,
        "ymin": [set_row_y[name] - 0.28 for name in set_names],
        "ymax": [set_row_y[name] + 0.28 for name in set_names],
    }
)
set_size_df = pd.DataFrame(
    {
        "x": set_bars_df["xmin"] - 0.15,
        "y": [set_row_y[name] for name in set_names],
        "label": set_sizes.astype(str).to_numpy(),
    }
)
set_name_df = pd.DataFrame({"x": SET_NAME_X, "y": [set_row_y[name] for name in set_names], "label": set_names})

# Section header above the intersection bars
section_header_df = pd.DataFrame(
    {"x": [(n_cols + 1) / 2.0], "y": [BAR_BASE + BAR_MAX_H + 1.1], "label": ["Intersection Size"]}
)

# Axis limits
x_lo = set_bars_df["xmin"].min() - 1.0
x_hi = n_cols + 0.8
y_lo = 0.2
y_hi = BAR_BASE + BAR_MAX_H + 2.4

plot = (
    ggplot()
    # Intersection bars
    + geom_rect(
        data=int_bars_df,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=BRAND,
        color=BRAND,
        alpha=0.92,
    )
    # Count labels above bars
    + geom_text(data=count_labels_df, mapping=aes(x="x", y="y", label="label"), color=INK_SOFT, size=5, va="bottom")
    # Connecting lines in the dot matrix
    + geom_segment(data=segs_df, mapping=aes(x="x", xend="xend", y="y", yend="yend"), color=BRAND, size=1.1)
    # Dots of sets that do not take part
    + geom_point(data=dim_dots, mapping=aes(x="x", y="y"), color=DOT_DIM, fill=DOT_DIM, size=2.2)
    # Dots of sets that take part
    + geom_point(data=active_dots, mapping=aes(x="x", y="y"), color=BRAND, fill=BRAND, size=3.0)
    # Set-size bars
    + geom_rect(
        data=set_bars_df,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=INK_SOFT,
        color=INK_SOFT,
        alpha=0.65,
    )
    # Set-size number labels
    + geom_text(data=set_size_df, mapping=aes(x="x", y="y", label="label"), color=INK_MUTED, size=4.8, ha="right")
    # Set names
    + geom_text(data=set_name_df, mapping=aes(x="x", y="y", label="label"), color=INK, size=5.6, ha="right")
    # Section header
    + geom_text(data=section_header_df, mapping=aes(x="x", y="y", label="label"), color=INK_SOFT, size=5.6, va="bottom")
    + labs(title="upset-basic · python · plotnine · anyplot.ai")
    + scale_x_continuous(limits=(x_lo, x_hi), expand=(0, 0))
    + scale_y_continuous(limits=(y_lo, y_hi), expand=(0, 0))
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_margin_top=0.04,
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=12, ha="center"),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
