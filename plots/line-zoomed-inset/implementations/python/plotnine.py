""" anyplot.ai
line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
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
    geom_line,
    geom_path,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per series in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the window and the inset, as shares of the main plot's ranges
WINDOW_SHARE = 0.15  # window width as a share of the x range, centred on the peak of the mean line
WINDOW_PAD = 0.25  # empty room above and below the lines inside the window, as a share of their spread
INSET_W = 0.42  # inset width as a share of the x range
INSET_H = 0.45  # inset height as a share of the y range
GAP = 0.07  # room between the lowest line above the inset and the inset's top
TICK_ROOM = 0.08  # room below the inset for its x tick labels
LABEL_ROOM = 0.06  # room right of the inset for its y tick labels

# Columns: set these to your table's column names
DAY = "Day of year"  # role: x
NDVI = "Canopy greenness (NDVI)"  # role: y
HABITAT = "Habitat"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("ndvi.csv")
np.random.seed(42)
days = np.arange(60, 331)
habitats = {
    # name: (winter base, summer peak, day of peak, green-up midpoint, senescence midpoint)
    "Wet meadow": (0.17, 0.808, 185, 112, 272),
    "Oak woodland": (0.21, 0.806, 215, 124, 286),
    "Conifer forest": (0.46, 0.803, 200, 118, 279),
}
frames = []
for name, (base, peak, peak_day, up, down) in habitats.items():
    season = 1 / (1 + np.exp(-(days - up) / 7)) * 1 / (1 + np.exp((days - down) / 9))
    summer = peak - 1e-5 * (days - peak_day) ** 2
    ndvi = base + (summer - base) * season + np.random.normal(0, 0.0008, days.size)
    frames.append(pd.DataFrame({DAY: days, NDVI: ndvi, HABITAT: name}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
groups = df[HABITAT].dropna().unique().tolist()
x_lo, x_hi = df[DAY].min(), df[DAY].max()
y_lo, y_hi = df[NDVI].min(), df[NDVI].max()
x_span, y_span = x_hi - x_lo, y_hi - y_lo

# Window: centred on the peak of the mean line, its y sides padded around the lines it holds
mean_line = df.pivot_table(index=DAY, columns=HABITAT, values=NDVI, sort=False).mean(axis=1)
w_x0 = np.clip(mean_line.idxmax() - WINDOW_SHARE * x_span / 2, x_lo, x_hi - WINDOW_SHARE * x_span)
w_x1 = w_x0 + WINDOW_SHARE * x_span

# Each line clipped to the window's x sides, with values interpolated at both edges
clipped = []
for group in groups:
    rows = df[df[HABITAT] == group].dropna(subset=[DAY, NDVI]).sort_values(DAY)
    inside = rows[(rows[DAY] > w_x0) & (rows[DAY] < w_x1)]
    edges = pd.DataFrame({DAY: [w_x0, w_x1], NDVI: np.interp([w_x0, w_x1], rows[DAY], rows[NDVI]), HABITAT: group})
    clipped.append(pd.concat([edges.iloc[:1], inside, edges.iloc[1:]], ignore_index=True))
clipped = pd.concat(clipped, ignore_index=True)
spread = clipped[NDVI].max() - clipped[NDVI].min()
w_y0 = clipped[NDVI].min() - WINDOW_PAD * spread
w_y1 = clipped[NDVI].max() + WINDOW_PAD * spread

# Inset: where the lines above it leave the most room, the y axis extended if that is not enough
half = INSET_W * x_span / 2
margin = LABEL_ROOM * x_span
candidates = np.linspace(x_lo + half + margin / 2, x_hi - half - margin, 41)
room = [df[(df[DAY] >= c - half - margin / 2) & (df[DAY] <= c + half + margin)][NDVI].min() for c in candidates]
centre = candidates[int(np.nanargmax(room))]
i_x0, i_x1 = centre - half, centre + half
i_y1 = np.nanmax(room) - GAP * y_span
i_y0 = i_y1 - INSET_H * y_span
main_y_lo = min(y_lo, i_y0 - TICK_ROOM * y_span)

sx = (i_x1 - i_x0) / (w_x1 - w_x0)
sy = (i_y1 - i_y0) / (w_y1 - w_y0)
inset_lines = clipped.copy()
inset_lines[DAY] = i_x0 + (clipped[DAY] - w_x0) * sx
inset_lines[NDVI] = i_y0 + (clipped[NDVI] - w_y0) * sy

# Inset ticks on its bottom and right sides, with enough decimals to tell neighbours apart
x_breaks = [b for b in breaks_extended(n=5)((w_x0, w_x1)) if w_x0 <= b <= w_x1]
y_breaks = [b for b in breaks_extended(n=5)((w_y0, w_y1)) if w_y0 <= b <= w_y1]
x_dec = max(0, -int(np.floor(np.log10(np.diff(x_breaks).min()))))
y_dec = max(0, -int(np.floor(np.log10(np.diff(y_breaks).min()))))
tick_len = 0.012 * y_span
x_ticks = pd.DataFrame({"x": [i_x0 + (b - w_x0) * sx for b in x_breaks], "label": [f"{b:.{x_dec}f}" for b in x_breaks]})
x_ticks["grid_lo"], x_ticks["grid_hi"] = i_y0, i_y1
x_ticks["tick_end"], x_ticks["label_at"] = i_y0 - tick_len, i_y0 - 1.6 * tick_len
y_ticks = pd.DataFrame({"y": [i_y0 + (b - w_y0) * sy for b in y_breaks], "label": [f"{b:.{y_dec}f}" for b in y_breaks]})
y_ticks["grid_lo"], y_ticks["grid_hi"] = i_x0, i_x1
y_ticks["tick_end"] = i_x1 + tick_len * x_span / y_span
y_ticks["label_at"] = i_x1 + 1.6 * tick_len * x_span / y_span

frame = pd.DataFrame({"xmin": [w_x0], "xmax": [w_x1], "ymin": [w_y0], "ymax": [w_y1]})
inset_box = pd.DataFrame({"xmin": [i_x0], "xmax": [i_x1], "ymin": [i_y0], "ymax": [i_y1]})
connectors = pd.DataFrame({"x": [w_x0, w_x1], "y": [w_y1, w_y1], "xend": [i_x0, i_x1], "yend": [i_y1, i_y1]})

title = "Canopy Greenness by Habitat · line-zoomed-inset · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot(df, aes(x=DAY, y=NDVI, color=HABITAT))
    + geom_line(size=1.0)
    # inset: opaque background, its own light grid, the clipped lines, then its border
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=inset_box,
        inherit_aes=False,
        fill=ELEVATED_BG,
        color="none",
    )
    + geom_segment(
        aes(x="x", xend="x", y="grid_lo", yend="grid_hi"),
        data=x_ticks,
        inherit_aes=False,
        color=INK,
        alpha=0.1,
        size=0.3,
    )
    + geom_segment(
        aes(x="grid_lo", xend="grid_hi", y="y", yend="y"),
        data=y_ticks,
        inherit_aes=False,
        color=INK,
        alpha=0.1,
        size=0.3,
    )
    + geom_path(aes(group=HABITAT), data=inset_lines, size=1.0)
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=inset_box,
        inherit_aes=False,
        fill=None,
        color=INK_MUTED,
        size=0.6,
    )
    # inset tick marks and labels
    + geom_segment(
        aes(x="x", xend="x", y="grid_lo", yend="tick_end"), data=x_ticks, inherit_aes=False, color=INK_MUTED, size=0.4
    )
    + geom_text(
        aes(x="x", y="label_at", label="label"), data=x_ticks, inherit_aes=False, va="top", size=8, color=INK_SOFT
    )
    + geom_segment(
        aes(x="grid_hi", xend="tick_end", y="y", yend="y"), data=y_ticks, inherit_aes=False, color=INK_MUTED, size=0.4
    )
    + geom_text(
        aes(x="label_at", y="y", label="label"), data=y_ticks, inherit_aes=False, ha="left", size=8, color=INK_SOFT
    )
    # frame around the window and the two connectors joining its top corners to the inset's top corners
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=frame,
        inherit_aes=False,
        fill=None,
        color=INK_MUTED,
        size=0.6,
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=connectors, inherit_aes=False, color=INK_MUTED, size=0.4
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_y_continuous(limits=(main_y_lo, None))
    + labs(title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK),
        legend_position="top" if len(groups) > 1 else "none",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
