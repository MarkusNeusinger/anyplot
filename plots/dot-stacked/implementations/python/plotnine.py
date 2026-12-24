""" anyplot.ai
dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TARGET_BINS = 24  # bins across the number line when values rarely repeat
PANEL_WIDTH_IN = 7.6  # drawing width of the panel on the 8 x 4.5 in canvas
PANEL_HEIGHT_IN = 3.15  # drawing height of the panel below title and subtitle
LABEL_BAND_IN = 0.3  # room below each baseline for the group label
GAP_IN = 0.12  # room above each group's tallest stack
CIRCLE_POINTS = np.linspace(0, 2 * np.pi, 41)

# Columns: set these to your table's column names
COUNTS = "Counts per 10 s interval"  # role: value
MEASUREMENT = "Measurement"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("geiger_counts.csv")
np.random.seed(42)
background = np.random.poisson(3.2, size=40)
source = np.random.poisson(11.5, size=34)
df = pd.DataFrame(
    {
        COUNTS: np.concatenate([background, source]),
        MEASUREMENT: ["Background, no source"] * len(background) + ["Check source at 30 cm"] * len(source),
    }
)

# Plot: reads only df and the constants above
data = df.dropna(subset=[COUNTS, MEASUREMENT]).copy()
data[COUNTS] = data[COUNTS].astype(float)
groups = data[MEASUREMENT].unique().tolist()

# Bins: one stack per value when values repeat often, else equal bins of a round width
values = np.sort(data[COUNTS].to_numpy())
distinct = np.unique(values)
repeats_often = len(distinct) <= len(values) / 2
if repeats_often:
    binwidth = np.diff(distinct).min() if len(distinct) > 1 else 1.0
    origin = distinct[0] - binwidth / 2
else:
    raw_width = (values[-1] - values[0]) / TARGET_BINS
    magnitude = 10 ** np.floor(np.log10(raw_width))
    binwidth = min(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw_width)
    origin = np.floor(values[0] / binwidth) * binwidth
data["bin"] = np.floor((data[COUNTS] - origin) / binwidth + 1e-9)  # a border value goes to the right bin
data["center"] = origin + (data["bin"] + 0.5) * binwidth
data["level"] = data.groupby([MEASUREMENT, "bin"], sort=False).cumcount()
tallest = data.groupby(MEASUREMENT, sort=False)["level"].max() + 1

# Dot diameter: as wide as a bin, or narrower so every group's tallest stack fits
x_limits = (data["center"].min() - binwidth, data["center"].max() + binwidth)
units_per_inch = (x_limits[1] - x_limits[0]) / PANEL_WIDTH_IN
label_band = LABEL_BAND_IN * units_per_inch
gap_band = GAP_IN * units_per_inch
stack_room = PANEL_HEIGHT_IN * units_per_inch - len(groups) * (label_band + gap_band)
diameter = min(binwidth, stack_room / tallest.sum())

# Baselines from the bottom group upward, each with room for its tallest stack
baselines = {}
cursor = 0.0
for group in reversed(groups):
    baselines[group] = cursor + label_band
    cursor = baselines[group] + tallest[group] * diameter + gap_band

data["cy"] = data[MEASUREMENT].map(baselines) + diameter / 2 + data["level"] * diameter
data["dot"] = np.arange(len(data))
circles = data.loc[data.index.repeat(len(CIRCLE_POINTS))].copy()
angles = np.tile(CIRCLE_POINTS, len(data))
circles["px"] = circles["center"] + diameter / 2 * np.cos(angles)
circles["py"] = circles["cy"] + diameter / 2 * np.sin(angles)

guides_df = pd.DataFrame(
    {
        MEASUREMENT: groups,
        "base": [baselines[g] for g in groups],
        "x0": x_limits[0],
        "x1": x_limits[1],
        "label": [f"{g} (n = {(data[MEASUREMENT] == g).sum()})" for g in groups],
    }
)

unit_text = "One dot is one 10-second reading of the Geiger counter"
if not repeats_often:
    unit_text += f"  ·  Bin width: {binwidth:g} counts"
title = "Geiger Counter Readings · dot-stacked · python · plotnine · anyplot.ai"
title_size = round(12 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    + geom_segment(guides_df, aes(x="x0", xend="x1", y="base", yend="base"), color=INK_SOFT, size=0.6)
    + geom_polygon(circles, aes(x="px", y="py", group="dot", fill=MEASUREMENT), color=PAGE_BG, size=0.35)
    + geom_text(
        guides_df,
        aes(x="x0", y="base", label="label", color=MEASUREMENT),
        ha="left",
        va="top",
        nudge_y=-0.25 * label_band,
        size=9,
        fontweight="bold",
    )
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_x_continuous(breaks=breaks_extended(n=12))
    + coord_fixed(ratio=1, xlim=x_limits, ylim=(0, cursor), expand=False)
    + guides(fill="none", color="none")
    + labs(title=title, subtitle=unit_text, x=COUNTS, y="")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        axis_text_y=element_blank(),
        axis_ticks=element_blank(),
        axis_title_y=element_blank(),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 6}),
        plot_title=element_text(size=title_size, color=INK),
        plot_subtitle=element_text(size=9, color=INK_SOFT, margin={"b": 4}),
        text=element_text(color=INK),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
