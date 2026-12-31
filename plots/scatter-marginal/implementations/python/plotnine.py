"""anyplot.ai
scatter-marginal: Scatter Plot with Marginal Distributions
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_grid,
    geom_blank,
    geom_point,
    geom_rect,
    geom_segment,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
POINT_COLOR = IMPRINT_PALETTE[0]

# Columns
STUDY_HOURS = "Study Hours per Week"  # role: x
EXAM_SCORE = "Exam Score (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
rng = np.random.default_rng(42)
n = 200
hours = np.clip(rng.normal(25, 8, n), 5, 45)
score = np.clip(35 + 1.5 * hours + rng.normal(0, 8, n), 30, 100)
df = pd.DataFrame({STUDY_HOURS: hours, EXAM_SCORE: score})

# Plot
title = "scatter-marginal · python · plotnine · anyplot.ai"
BINS = 15
MARGINAL_SHARE = 0.25  # a marginal panel is a quarter of the scatter panel: 4/5 vs 1/5 of the shared extent

# Axis extents of the scatter panel, padded so no marker is cut at an edge
x_lo, x_hi = df[STUDY_HOURS].min(), df[STUDY_HOURS].max()
y_lo, y_hi = df[EXAM_SCORE].min(), df[EXAM_SCORE].max()
x_pad, y_pad = 0.04 * (x_hi - x_lo), 0.04 * (y_hi - y_lo)
x_span, y_span = x_hi - x_lo + 2 * x_pad, y_hi - y_lo + 2 * y_pad


def marginal_bars(values):
    """Histogram bars from the first to the last value; every row falls in exactly one bar."""
    counts, edges = np.histogram(values.dropna(), bins=BINS)
    return counts, edges[:-1], edges[1:]


top_counts, top_lo, top_hi = marginal_bars(df[STUDY_HOURS])
right_counts, right_lo, right_hi = marginal_bars(df[EXAM_SCORE])

# Marginal bar lengths share one count scale (longest bar fills 92 % of its panel); panels are sized by extent
top_len = MARGINAL_SHARE * y_span
right_len = MARGINAL_SHARE * x_span
top_bars = pd.DataFrame(
    {"lo": top_lo, "hi": top_hi, "len": top_counts / top_counts.max() * 0.92 * top_len, "row": "top", "col": "main"}
)
right_bars = pd.DataFrame(
    {
        "lo": right_lo,
        "hi": right_hi,
        "len": right_counts / right_counts.max() * 0.92 * right_len,
        "row": "main",
        "col": "right",
    }
)

points = df.assign(row="main", col="main")

# One blank layer per panel fixes its extent; free panel space then sizes the panels 4 : 1 by those extents
extents = pd.DataFrame(
    {
        "x": [x_lo - x_pad, x_hi + x_pad, 0.0, right_len, x_lo - x_pad, x_hi + x_pad],
        "y": [0.0, top_len, y_lo - y_pad, y_hi + y_pad, y_lo - y_pad, y_hi + y_pad],
        "row": ["top", "top", "main", "main", "main", "main"],
        "col": ["main", "main", "right", "right", "main", "main"],
    }
)
for frame in (top_bars, right_bars, points, extents):
    frame["row"] = pd.Categorical(frame["row"], categories=["top", "main"])
    frame["col"] = pd.Categorical(frame["col"], categories=["main", "right"])


def axis_breaks(limits):
    """Ticks only on the scatter's axes; the marginal count axes stay bare."""
    lo, hi = limits
    if hi - lo < 0.5 * max(x_span, y_span) and not (abs(hi - lo - x_span) < 1e-6 or abs(hi - lo - y_span) < 1e-6):
        return []
    return breaks_extended(n=6)(limits)


# L-shaped frame of the scatter panel, drawn in the scatter's own panel only
frame = pd.DataFrame(
    {
        "x": [x_lo - x_pad, x_lo - x_pad],
        "xend": [x_hi + x_pad, x_lo - x_pad],
        "y": [y_lo - y_pad, y_lo - y_pad],
        "yend": [y_lo - y_pad, y_hi + y_pad],
        "row": pd.Categorical(["main"] * 2, categories=["top", "main"]),
        "col": pd.Categorical(["main"] * 2, categories=["main", "right"]),
    }
)

# Axis titles centered on the scatter, not on the whole panel set
GAP = 0.01
scatter_center = 0.5 / (1 + MARGINAL_SHARE + GAP)

bar_style = {"fill": POINT_COLOR, "color": POINT_COLOR, "alpha": 0.4, "size": 0.3}

plot = (
    ggplot()
    + geom_blank(extents, aes(x="x", y="y"))
    + geom_rect(top_bars, aes(xmin="lo", xmax="hi", ymin=0, ymax="len"), **bar_style)
    + geom_rect(right_bars, aes(ymin="lo", ymax="hi", xmin=0, xmax="len"), **bar_style)
    + geom_point(points, aes(x=STUDY_HOURS, y=EXAM_SCORE), size=3.5, alpha=0.6, color=POINT_COLOR)
    + geom_segment(frame, aes(x="x", xend="xend", y="y", yend="yend"), color=INK_SOFT, size=0.5)
    + facet_grid("row ~ col", scales="free", space="free")
    + scale_x_continuous(expand=(0, 0), breaks=axis_breaks)
    + scale_y_continuous(expand=(0, 0), breaks=axis_breaks)
    + labs(x=STUDY_HOURS, y=EXAM_SCORE, title=title)
    + theme_minimal()
    + theme(
        figure_size=(16, 9),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        panel_spacing_x=GAP,
        panel_spacing_y=GAP,
        strip_text=element_blank(),
        strip_background=element_blank(),
        axis_title=element_text(color=INK, size=20, weight="bold"),
        axis_title_x=element_text(ha=scatter_center, margin={"t": 12}),
        axis_title_y=element_text(va=scatter_center, margin={"r": 12}),
        axis_text=element_text(color=INK_SOFT, size=16),
        axis_line=element_blank(),
        axis_ticks=element_line(color=INK_SOFT, size=0.4),
        plot_title=element_text(color=INK, size=24, weight="bold", margin={"t": 10, "b": 10}),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=200, width=16, height=9, units="in", verbose=False)
