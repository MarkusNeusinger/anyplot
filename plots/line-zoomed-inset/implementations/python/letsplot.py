""" anyplot.ai
line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_path,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # Imprint muted anchor: frame, connectors, inset border
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per formulation in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WINDOW_X = (0.8, 2.6)  # magnified window on the time axis (h)
WINDOW_Y = (370.0, 410.0)  # magnified window on the concentration axis (ng/mL)
INSET_X = (0.30, 0.97)  # inset position as shares of the main x range
INSET_Y = (0.48, 0.98)  # inset position as shares of the main y range
INSET_SAMPLES = 400  # resampling steps that clip each line at the inset border


def nice_ticks(lo, hi, count=4):
    """Round 1-2-5 ticks inside [lo, hi] and the decimals that tell them apart."""
    raw = (hi - lo) / count
    power = 10 ** np.floor(np.log10(raw))
    step = power * min((m for m in (1, 2, 5, 10) if m * power >= raw), default=10)
    ticks = np.arange(np.ceil(lo / step) * step, hi + step * 1e-9, step)
    return ticks, max(0, int(-np.floor(np.log10(step))))


# Columns: set these to your table's column names
TIME = "Time after dose (h)"  # role: x
CONCENTRATION = "Plasma concentration (ng/mL)"  # role: y
FORMULATION = "Formulation"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("pk_profiles.csv")
# Mean plasma profiles of one oral dose (one-compartment model) for a reference
# tablet and two test tablets in a crossover bioequivalence study
hours = np.round(np.arange(0, 24.0001, 0.05), 2)
elimination = 0.17  # 1/h
tablets = {"Reference tablet": (1.60, 522.2), "Test tablet A": (1.45, 523.8), "Test tablet B": (1.85, 515.7)}
df = pd.concat(
    [
        pd.DataFrame(
            {
                TIME: hours,
                CONCENTRATION: dose_term
                * absorption
                / (absorption - elimination)
                * (np.exp(-elimination * hours) - np.exp(-absorption * hours)),
                FORMULATION: name,
            }
        )
        for name, (absorption, dose_term) in tablets.items()
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
groups = list(df[FORMULATION].dropna().unique())
x_min, x_max = df[TIME].min(), df[TIME].max()
y_peak = np.nanmax([df[CONCENTRATION].max(), WINDOW_Y[1]])
y_top = y_peak * 1.06
x_span = x_max - x_min

# Inset rectangle in data coordinates of the main panel, in the empty upper right
ix0, ix1 = (x_min + share * x_span for share in INSET_X)
iy0, iy1 = (share * y_top for share in INSET_Y)
wx0, wx1 = WINDOW_X
wy0, wy1 = WINDOW_Y


def to_inset(x, y):
    """Map window coordinates onto the inset rectangle."""
    return ix0 + (x - wx0) / (wx1 - wx0) * (ix1 - ix0), iy0 + (y - wy0) / (wy1 - wy0) * (iy1 - iy0)


# Each line is resampled across the window from the rows on both sides of it, so it
# runs edge to edge, and is broken where it leaves the window's y range
inset_parts = []
grid_x = np.linspace(wx0, wx1, INSET_SAMPLES)
for name in groups:
    rows = df[df[FORMULATION] == name].dropna(subset=[TIME]).sort_values(TIME)
    grid_y = np.interp(grid_x, rows[TIME], rows[CONCENTRATION], left=np.nan, right=np.nan)
    inside = (grid_y >= wy0) & (grid_y <= wy1)
    mx, my = to_inset(grid_x, grid_y)
    inset_parts.append(
        pd.DataFrame(
            {
                TIME: mx,
                CONCENTRATION: my,
                FORMULATION: name,
                "piece": f"{name}-" + pd.Series(np.cumsum(~inside)).astype(str),
            }
        )[inside]
    )
inset_lines = pd.concat(inset_parts, ignore_index=True)

# Frame around the window, inset box, and connectors joining matching corners: the
# frame's upper left to the inset's upper left and lower left to lower left, which
# touch both rectangles and cross neither them nor each other
frame = pd.DataFrame({"x": [wx0, wx1, wx1, wx0, wx0], "y": [wy0, wy0, wy1, wy1, wy0]})
inset_box = pd.DataFrame({"xmin": [ix0], "xmax": [ix1], "ymin": [iy0], "ymax": [iy1]})
connectors = pd.DataFrame({"x": [wx0, wx0], "y": [wy1, wy0], "xend": [ix0, ix0], "yend": [iy1, iy0]})

# Inset tick labels below and on the right of the inset, clear of both connectors
x_ticks, x_dec = nice_ticks(wx0, wx1)
y_ticks, y_dec = nice_ticks(wy0, wy1)
tick_len = 0.012 * y_top
bottom_ticks = pd.DataFrame({"x": to_inset(x_ticks, wy0)[0], "label": [f"{v:.{x_dec}f}" for v in x_ticks]})
right_ticks = pd.DataFrame({"y": to_inset(wx1, y_ticks)[1], "label": [f"{v:.{y_dec}f}" for v in y_ticks]})

title = "Bioequivalence Study · line-zoomed-inset · python · letsplot · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

plot = (
    ggplot(df, aes(x=TIME, y=CONCENTRATION, color=FORMULATION))
    + geom_line(size=1.1)
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=inset_box,
        fill=ELEVATED_BG,
        color=MUTED,
        size=0.6,
        inherit_aes=False,
        tooltips="none",
    )
    + geom_line(aes(group="piece"), data=inset_lines, size=1.1, tooltips="none")
    + geom_path(aes(x="x", y="y"), data=frame, color=MUTED, size=0.6, inherit_aes=False, tooltips="none")
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=connectors, color=MUTED, size=0.45, inherit_aes=False
    )
    + geom_segment(
        aes(x="x", xend="x"), data=bottom_ticks, y=iy0, yend=iy0 - tick_len, color=MUTED, size=0.45, inherit_aes=False
    )
    + geom_text(
        aes(x="x", label="label"),
        data=bottom_ticks,
        y=iy0 - 2.2 * tick_len,
        vjust=1,
        size=5,
        color=INK_SOFT,
        inherit_aes=False,
    )
    + geom_segment(
        aes(y="y", yend="y"),
        data=right_ticks,
        x=ix1,
        xend=ix1 + 0.006 * x_span,
        color=MUTED,
        size=0.45,
        inherit_aes=False,
    )
    + geom_text(
        aes(y="y", label="label"),
        data=right_ticks,
        x=ix1 + 0.009 * x_span,
        hjust=0,
        size=5,
        color=INK_SOFT,
        inherit_aes=False,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, breaks=groups)
    + scale_x_continuous(limits=[x_min, x_max + 0.045 * x_span], expand=[0, 0])
    + scale_y_continuous(limits=[0, y_top], expand=[0, 0])
    + labs(title=title)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11),
        legend_position=[0.985, 0.1],
        legend_justification=[1, 0],
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
