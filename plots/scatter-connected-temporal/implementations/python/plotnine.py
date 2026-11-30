""" anyplot.ai
scatter-connected-temporal: Connected Scatter Plot with Temporal Path
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-30
"""

import os
import sys


# This file is named after the library it imports — remove its directory from
# sys.path so Python finds the installed plotnine package, not this script.
_here = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0]) == _here:
    sys.path.pop(0)

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    arrow,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_gradientn,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme-adaptive chrome tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (full list, canonical order) and the semantic crisis red
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
RECESSION_COLOR = IMPRINT_PALETTE[4]

# Imprint sequential ramp for colored marks (stops per theme, low → high = early → late)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
LABEL_STEP = 10  # label every tenth year, plus the first and the last observation
ARROW_COUNT = 4  # direction arrows go on this many of the longest segments
FONT_PT_LABELS = 9  # annotation text size in points

# Columns: set these to your table's column names
UNEMPLOYMENT = "Unemployment Rate (%)"  # role: x
INFLATION = "Inflation Rate (%)"  # role: y
YEAR = "Year"  # role: time

# Data: replace this block with your own table, for example df = pd.read_csv("phillips.csv")
# US unemployment vs. inflation (Phillips curve), 1990-2020, in time order
df = pd.DataFrame(
    {
        YEAR: np.arange(1990, 2021),
        UNEMPLOYMENT: [5.6, 6.8, 7.5, 6.9, 6.1, 5.6, 5.4, 4.9, 4.5, 4.2, 4.0]
        + [4.7, 5.8, 6.0, 5.5, 5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9]
        + [8.1, 7.4, 6.2, 5.3, 4.9, 4.4, 3.9, 3.7, 8.1],
        INFLATION: [5.4, 4.2, 3.0, 3.0, 2.6, 2.8, 3.0, 2.3, 1.6, 2.2, 3.4]
        + [2.8, 1.6, 2.3, 2.7, 3.4, 3.2, 2.8, 3.8, -0.4, 1.6, 3.2]
        + [2.1, 1.5, 1.6, 0.1, 1.3, 2.1, 2.4, 1.8, 1.2],
    }
)

# Plot: reads only df and the constants above
x_span = df[UNEMPLOYMENT].max() - df[UNEMPLOYMENT].min()
y_span = df[INFLATION].max() - df[INFLATION].min()

# Key-year labels: pushed away from the neighbouring path so they sit clear of it
is_key = (df[YEAR] % LABEL_STEP == 0) | (df[YEAR] == df[YEAR].min()) | (df[YEAR] == df[YEAR].max())
key_labels = df[is_key].copy()
xy = df[[UNEMPLOYMENT, INFLATION]].to_numpy()
offsets = []
for i in key_labels.index:
    near = xy[[j for j in (i - 1, i + 1) if 0 <= j < len(df)]]
    away = xy[i] - near.mean(axis=0)
    away = away / np.hypot(away[0] / x_span, away[1] / y_span)
    offsets.append((0.05 * away[0], 0.08 * away[1]))
key_labels["x_label"] = key_labels[UNEMPLOYMENT] + np.array(offsets)[:, 0]
key_labels["y_label"] = key_labels[INFLATION] + np.array(offsets)[:, 1]

# Recession marker: the year of lowest inflation (deflationary dip)
dip = df.loc[[df[INFLATION].idxmin()]]
dip_label = dip.assign(
    x_label=dip[UNEMPLOYMENT] - 0.02 * x_span,
    y_label=dip[INFLATION] - 0.06 * y_span,
    text=f"{dip[YEAR].iloc[0]} Recession",
)

# Direction arrows: short open arrowheads in the middle of the longest segments
seg = pd.DataFrame(
    {
        "x0": xy[:-1, 0],
        "y0": xy[:-1, 1],
        "dx": np.diff(xy[:, 0]),
        "dy": np.diff(xy[:, 1]),
        YEAR: df[YEAR].to_numpy()[:-1],
    }
)
seg["length"] = np.hypot(seg["dx"] / x_span, seg["dy"] / y_span)
seg = seg.nlargest(ARROW_COUNT, "length")
arrows = pd.DataFrame(
    {
        "x": seg["x0"] + 0.42 * seg["dx"],
        "y": seg["y0"] + 0.42 * seg["dy"],
        "xend": seg["x0"] + 0.62 * seg["dx"],
        "yend": seg["y0"] + 0.62 * seg["dy"],
        YEAR: seg[YEAR],
    }
)

decades = list(range(int(np.ceil(df[YEAR].min() / 10) * 10), int(df[YEAR].max()) + 1, 10))
colors = [c for _, c in SEQ_MARKS]
stops = [p for p, _ in SEQ_MARKS]

plot = (
    ggplot(df, aes(x=UNEMPLOYMENT, y=INFLATION))
    + geom_path(aes(color=YEAR), size=1.2)
    + geom_segment(
        data=arrows,
        mapping=aes(x="x", y="y", xend="xend", yend="yend", color=YEAR),
        arrow=arrow(length=0.11, type="open"),
        show_legend=False,
        size=1.2,
    )
    + geom_point(aes(fill=YEAR), size=4.0, color=PAGE_BG, stroke=0.6, show_legend=False)
    + geom_point(data=dip, size=7.5, color=RECESSION_COLOR, fill="none", stroke=1.8)
    + geom_text(
        aes(x="x_label", y="y_label", label="text"),
        data=dip_label,
        size=FONT_PT_LABELS,
        fontweight="bold",
        color=RECESSION_COLOR,
        ha="right",
        va="top",
        inherit_aes=False,
    )
    + geom_text(
        aes(x="x_label", y="y_label", label=YEAR),
        data=key_labels,
        size=FONT_PT_LABELS,
        fontweight="bold",
        color=INK,
        inherit_aes=False,
    )
    + scale_color_gradientn(colors=colors, values=stops, breaks=decades)
    + scale_fill_gradientn(colors=colors, values=stops)
    + scale_x_continuous(expand=(0.06, 0))
    + scale_y_continuous(expand=(0.08, 0))
    + labs(title="scatter-connected-temporal · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, fontweight="bold", color=INK),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_line=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
