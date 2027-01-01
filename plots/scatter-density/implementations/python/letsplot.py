"""anyplot.ai
scatter-density: Scatter Plot Colored by Point Density
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_abline,
    geom_point,
    geom_text,
    gggrid,
    ggplot,
    ggsize,
    guide_colorbar,
    labs,
    layer_tooltips,
    scale_color_gradientn,
    theme,
)
from lets_plot.export import ggsave
from scipy.stats import gaussian_kde


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp for marks: the points carry the density colour
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
MEASURED = "Annotated tempo (BPM)"  # role: x
ESTIMATED = "Estimated tempo (BPM)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("tempo.csv")
np.random.seed(42)
n_tracks = 3200
genre_mix = np.random.choice(3, size=n_tracks, p=[0.45, 0.35, 0.20])
annotated = np.where(
    genre_mix == 0,
    np.random.normal(124, 4, n_tracks),  # dance and pop cluster near 120-128 BPM
    np.where(genre_mix == 1, np.random.normal(96, 14, n_tracks), np.random.normal(150, 18, n_tracks)),
)
annotated = np.clip(annotated, 58, 200)
estimated = annotated * (1 + np.random.normal(0, 0.025, n_tracks))
octave_error = np.random.rand(n_tracks) < 0.05  # beat tracker locks onto half or double time
estimated = np.where(octave_error & (annotated < 105), estimated * 2, estimated)
estimated = np.where(octave_error & (annotated > 135), estimated / 2, estimated)
wild = np.random.rand(n_tracks) < 0.04  # syncopated or rubato tracks the tracker misreads
estimated = np.where(wild, annotated * np.random.uniform(0.65, 1.45, n_tracks), estimated)
df = pd.DataFrame({MEASURED: annotated.round(1), ESTIMATED: estimated.round(1)})

# Plot: reads only df and the constants above
DENSITY = "Relative point density (KDE)"
points = df[[MEASURED, ESTIMATED]].dropna()
xy = points.to_numpy().T
scale = xy.std(axis=1, keepdims=True)
scale[scale == 0] = 1.0
kde = gaussian_kde(xy / scale)
density = kde(xy / scale)
points[DENSITY] = density / density.max()
points = points.sort_values(DENSITY)  # densest points last, so they sit on top
# Hover shows the density to three significant digits; the colour keeps the exact value
DENSITY_HOVER = "density_hover"
points[DENSITY_HOVER] = [float(f"{value:.3g}") for value in points[DENSITY]]

lo = float(np.nanmin(xy))
hi = float(np.nanmax(xy))
pad = 0.04 * (hi - lo)
lo, hi = lo - pad, hi + pad
label_at = lo + 0.9 * (hi - lo)
label_df = pd.DataFrame({MEASURED: [label_at], ESTIMATED: [label_at + 0.035 * (hi - lo)], "label": ["1:1 line"]})

title = "scatter-density · python · letsplot · anyplot.ai"
plot = (
    ggplot(points, aes(x=MEASURED, y=ESTIMATED))
    + geom_abline(intercept=0, slope=1, color=INK_SOFT, size=0.6, linetype="dashed")
    + geom_point(
        aes(color=DENSITY),
        size=1.3,
        shape=16,
        tooltips=layer_tooltips()
        .line(f"{MEASURED}|@{{{MEASURED}}}")
        .line(f"{ESTIMATED}|@{{{ESTIMATED}}}")
        .line(f"{DENSITY}|@{{{DENSITY_HOVER}}}"),
    )
    + geom_text(aes(label="label"), data=label_df, angle=45, color=INK_SOFT, size=5.5, hjust=0.5, fontface="italic")
    + scale_color_gradientn(
        colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)],
        limits=[0, 1],
        breaks=[0, 0.25, 0.5, 0.75, 1],
        guide=guide_colorbar(barwidth=260, barheight=10, nbin=256),
    )
    + coord_fixed(ratio=1, xlim=[lo, hi], ylim=[lo, hi])
    + labs(title=title, color=DENSITY)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        plot_title=element_text(size=16, color=INK),
        legend_background=element_rect(fill=PAGE_BG, size=0),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="bottom",
    )
)

# The one-panel grid paints the full square canvas around the equal-aspect panel
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
