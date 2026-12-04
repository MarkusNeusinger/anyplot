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
DOT_DIM = "#C8C7BF" if THEME == "light" else "#3D3D38"

# Imprint palette: position 1 is the single series colour
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_INTERSECTIONS = 14  # the largest intersections shown; combinations too small are left out

# Columns: set these to your table's column names
ELEMENT = "Gene"  # role: element
SET_COLUMNS = ["RNA-seq A", "RNA-seq B", "ChIP-seq", "ATAC-seq", "Proteomics"]  # role: set_

# Data: replace this block with your own table, for example df = pd.read_csv("membership.csv")
np.random.seed(42)
n_genes = 600
probs = [0.45, 0.40, 0.30, 0.25, 0.20]
membership = np.column_stack([np.random.binomial(1, p, n_genes) for p in probs])
for idx in np.where(membership.sum(axis=1) == 0)[0]:
    membership[idx, np.random.randint(0, len(probs))] = 1
df = pd.DataFrame(membership.astype(bool), columns=SET_COLUMNS)
df.insert(0, ELEMENT, [f"gene_{i + 1:04d}" for i in range(n_genes)])

# Plot: reads only df and the constants above
n_sets = len(SET_COLUMNS)
member = df[SET_COLUMNS].fillna(False).astype(bool)
set_sizes = member.sum().to_numpy()

counts = member[member.any(axis=1)].groupby(SET_COLUMNS).size().sort_values(ascending=False, kind="stable")
top = counts.head(MAX_INTERSECTIONS)
keys = [tuple(bool(v) for v in k) for k in top.index]
values = top.to_numpy()
n_cols = len(values)

# Layout: set 0 on the top row, intersections left to right in descending order
set_row_y = {i: float(n_sets - i) for i in range(n_sets)}
BAR_BASE = n_sets + 1.2
BAR_MAX_H = n_sets * 2.4
bar_scale = BAR_MAX_H / values.max()

# Left panel: set-size bars, then the set names, then the matrix
name_width = 0.21 * max(len(s) for s in SET_COLUMNS)
SET_NAME_X = 0.5
SET_BAR_RIGHT = SET_NAME_X - name_width - 0.4
SET_BAR_MAXW = 3.0
set_bar_scale = SET_BAR_MAXW / set_sizes.max()

# Intersection bars, split by degree: single-set intersections take a lighter shade
bars = pd.DataFrame(
    {
        "xmin": np.arange(1, n_cols + 1) - 0.36,
        "xmax": np.arange(1, n_cols + 1) + 0.36,
        "ymin": BAR_BASE,
        "ymax": BAR_BASE + values * bar_scale,
        "degree": [sum(k) for k in keys],
    }
)
count_labels = pd.DataFrame(
    {"x": np.arange(1, n_cols + 1), "y": BAR_BASE + values * bar_scale + 0.3, "label": [str(v) for v in values]}
)

segs = pd.DataFrame(
    [
        {"x": c + 1, "xend": c + 1, "y": min(ys), "yend": max(ys)}
        for c, k in enumerate(keys)
        for ys in [[set_row_y[s] for s, v in enumerate(k) if v]]
        if len(ys) > 1
    ],
    columns=["x", "xend", "y", "yend"],
)

dots = pd.DataFrame([{"x": c + 1, "y": set_row_y[s], "active": v} for c, k in enumerate(keys) for s, v in enumerate(k)])

set_bars = pd.DataFrame(
    {
        "xmin": SET_BAR_RIGHT - set_sizes * set_bar_scale,
        "xmax": SET_BAR_RIGHT,
        "ymin": [set_row_y[i] - 0.28 for i in range(n_sets)],
        "ymax": [set_row_y[i] + 0.28 for i in range(n_sets)],
    }
)
set_size_labels = pd.DataFrame(
    {
        "x": SET_BAR_RIGHT - set_sizes * set_bar_scale - 0.2,
        "y": [set_row_y[i] for i in range(n_sets)],
        "label": [str(int(s)) for s in set_sizes],
    }
)
set_names = pd.DataFrame({"x": SET_NAME_X, "y": [set_row_y[i] for i in range(n_sets)], "label": SET_COLUMNS})
header = pd.DataFrame({"x": [(n_cols + 1) / 2.0], "y": [BAR_BASE + BAR_MAX_H + 1.0], "label": ["Intersection Size"]})

x_lo = SET_BAR_RIGHT - SET_BAR_MAXW - 1.1
x_hi = n_cols + 0.8
y_lo = 0.3
y_hi = BAR_BASE + BAR_MAX_H + 1.9

plot = (
    ggplot()
    + geom_rect(
        data=bars[bars["degree"] > 1],
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=IMPRINT_PALETTE[0],
        color=IMPRINT_PALETTE[0],
    )
    + geom_rect(
        data=bars[bars["degree"] <= 1],
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=IMPRINT_PALETTE[0],
        color=IMPRINT_PALETTE[0],
        alpha=0.5,
    )
    + geom_text(data=count_labels, mapping=aes(x="x", y="y", label="label"), color=INK_SOFT, size=6, va="bottom")
    + geom_segment(data=segs, mapping=aes(x="x", xend="xend", y="y", yend="yend"), color=IMPRINT_PALETTE[0], size=1.4)
    + geom_point(data=dots[~dots["active"]], mapping=aes(x="x", y="y"), color=DOT_DIM, fill=DOT_DIM, size=3.2)
    + geom_point(
        data=dots[dots["active"]],
        mapping=aes(x="x", y="y"),
        color=IMPRINT_PALETTE[0],
        fill=IMPRINT_PALETTE[0],
        size=4.2,
    )
    + geom_rect(
        data=set_bars,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=INK_SOFT,
        color=INK_SOFT,
        alpha=0.65,
    )
    + geom_text(data=set_size_labels, mapping=aes(x="x", y="y", label="label"), color=INK_MUTED, size=6, ha="right")
    + geom_text(data=set_names, mapping=aes(x="x", y="y", label="label"), color=INK, size=6.5, ha="right")
    + geom_text(data=header, mapping=aes(x="x", y="y", label="label"), color=INK_SOFT, size=7, va="bottom")
    + labs(title="upset-basic · python · plotnine · anyplot.ai")
    + scale_x_continuous(limits=(x_lo, x_hi), expand=(0, 0))
    + scale_y_continuous(limits=(y_lo, y_hi), expand=(0, 0))
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=14, ha="center", margin={"t": 12, "b": 4}),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
