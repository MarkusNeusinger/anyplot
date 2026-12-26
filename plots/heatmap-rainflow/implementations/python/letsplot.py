"""anyplot.ai
heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_segment,
    geom_tile,
    ggplot,
    ggsize,
    guide_colorbar,
    labs,
    layer_tooltips,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens - Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for colored cells (fields), as (position, hex) stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
COUNT_TICKS = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000]  # candidate colorbar ticks on the count scale

# Columns
AMPLITUDE = "Stress Amplitude (MPa)"  # role: amplitude
MEAN = "Mean Stress (MPa)"  # role: mean
COUNT = "Cycle Count"  # role: count

# Data: simulated rainflow counting of a variable-amplitude fatigue load signal.
# Replace this block with your own table, for example df = pd.read_csv("rainflow.csv")
np.random.seed(42)
n_bins = 20
amplitude_centers = np.linspace(10, 200, n_bins)
mean_centers = np.linspace(-50, 100, n_bins)

# Exponential decay in amplitude, Gaussian in mean, plus a resonance-induced secondary cluster
amp_grid, mean_grid = np.meshgrid(amplitude_centers, mean_centers, indexing="ij")
base_counts = 1000 * np.exp(-0.022 * amp_grid) * np.exp(-0.0004 * (mean_grid - 15) ** 2)
noise = np.random.exponential(scale=0.2, size=base_counts.shape)
raw_counts = np.round(base_counts * (1 + noise)).astype(int)
secondary = 250 * np.exp(-0.008 * (amp_grid - 80.0) ** 2) * np.exp(-0.005 * (mean_grid - 55.0) ** 2)
raw_counts = raw_counts + np.round(secondary * (1 + noise * 0.3)).astype(int)
raw_counts[raw_counts < 3] = 0

# Only non-empty bins become rows; empty bins show the page color
occupied = raw_counts > 0
df = pd.DataFrame({AMPLITUDE: amp_grid[occupied], MEAN: mean_grid[occupied], COUNT: raw_counts[occupied]})

# Plot
LOG_COUNT = "log10 count"
df[LOG_COUNT] = np.log10(df[COUNT].astype(float))
amp_step = float(np.diff(np.sort(df[AMPLITUDE].dropna().unique())).min())
mean_step = float(np.diff(np.sort(df[MEAN].dropna().unique())).min())
ticks = [v for v in COUNT_TICKS if df[COUNT].min() <= v <= df[COUNT].max()]

# Callouts: the peak bin, and the bin that exceeds most what its amplitude row and mean column predict
peak = df.loc[df[COUNT].idxmax()]
expected = df.groupby(AMPLITUDE)[COUNT].transform("median") * df.groupby(MEAN)[COUNT].transform("median")
cluster = df.loc[(df[COUNT] / expected).idxmax()]
# The peak label stands in a blank strip below the lowest row of bins, joined to the peak bin's lower edge
bin_bottom = df[AMPLITUDE].min() - amp_step * 0.92 / 2
peak_label = pd.DataFrame(
    {MEAN: [peak[MEAN]], AMPLITUDE: [bin_bottom - amp_step * 1.0], "label": [f"Peak: {int(peak[COUNT]):,} cycles"]}
)
peak_line = pd.DataFrame(
    {MEAN: [peak[MEAN]], AMPLITUDE: [peak[AMPLITUDE] - amp_step * 0.92 / 2], "end": [bin_bottom - amp_step * 0.55]}
)
amp_breaks = [float(v) for v in np.arange(0, df[AMPLITUDE].max() + amp_step, 50)]
cluster_label = pd.DataFrame(
    {MEAN: [cluster[MEAN]], AMPLITUDE: [cluster[AMPLITUDE] + amp_step * 2.2], "label": ["Resonance cluster"]}
)

title = "heatmap-rainflow · python · letsplot · anyplot.ai"

plot = (
    ggplot(df, aes(x=MEAN, y=AMPLITUDE, fill=LOG_COUNT))
    + geom_tile(
        width=0.92,
        height=0.92,
        tooltips=layer_tooltips()
        .line(f"Amplitude: @{{{AMPLITUDE}}} MPa")
        .line(f"Mean Stress: @{{{MEAN}}} MPa")
        .line(f"Cycles: @{{{COUNT}}}"),
    )
    + geom_segment(
        aes(x=MEAN, y=AMPLITUDE, xend=MEAN, yend="end"),
        data=peak_line,
        inherit_aes=False,
        color=INK,
        size=0.8,
        tooltips="none",
    )
    + geom_label(
        aes(x=MEAN, y=AMPLITUDE, label="label"),
        data=peak_label,
        inherit_aes=False,
        size=4,
        color=INK,
        fill=ELEVATED_BG,
        fontface="bold",
    )
    + geom_label(
        aes(x=MEAN, y=AMPLITUDE, label="label"),
        data=cluster_label,
        inherit_aes=False,
        size=3.5,
        color=INK,
        fill=ELEVATED_BG,
    )
    + scale_fill_gradientn(
        colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)],
        name=COUNT,
        breaks=[math.log10(v) for v in ticks],
        labels=[f"{v:,}" for v in ticks],
        guide=guide_colorbar(barwidth=18, barheight=280, nbin=256),
    )
    + scale_x_continuous(name=MEAN, format="d", expand=[0.02, 0])
    + scale_y_continuous(name=AMPLITUDE, format="d", breaks=amp_breaks, expand=[0.02, 0])
    + coord_cartesian(
        xlim=[df[MEAN].min() - mean_step, df[MEAN].max() + mean_step],
        ylim=[bin_bottom - amp_step * 1.9, df[AMPLITUDE].max() + amp_step],
    )
    + labs(
        title=title,
        subtitle="Variable-amplitude fatigue load spectrum · resonance-induced secondary cluster",
        caption="Simulated rainflow matrix · cycle counts on log₁₀ scale",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, face="bold", color=INK),
        plot_subtitle=element_text(size=11, color=INK_SOFT),
        plot_caption=element_text(size=9, color=INK_MUTED),
        axis_title=element_text(size=12, color=INK, face="bold"),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_blank(),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK, face="bold"),
        panel_grid=element_blank(),
        plot_margin=[40, 20, 20, 20],
    )
    + ggsize(600, 600)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
