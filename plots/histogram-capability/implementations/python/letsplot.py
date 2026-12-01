"""anyplot.ai
histogram-capability: Process Capability Plot with Specification Limits
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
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
    geom_area,
    geom_histogram,
    geom_rect,
    geom_text,
    geom_vline,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave
from scipy import stats


LetsPlot.setup_html()

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# element_line has no alpha argument; lets-plot reads it from an rgba() color (INK at 15 %)
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # #009E73 — always first series (histogram bars + curve)
LIMIT_COLOR = IMPRINT_PALETTE[4]  # #AE3030 — matte red, semantic: out-of-spec danger

# Columns: set these to your table's column names
MEASUREMENT = "Shaft Diameter (mm)"  # role: measurement
LSL = "LSL (mm)"  # role: lsl
USL = "USL (mm)"  # role: usl
TARGET = "Target (mm)"  # role: target

# Data: replace this block with your own table, for example df = pd.read_csv("shafts.csv")
# (the three limits are one constant per row)
np.random.seed(42)
df = pd.DataFrame(
    {MEASUREMENT: np.random.normal(loc=10.002, scale=0.012, size=200), LSL: 9.95, USL: 10.05, TARGET: 10.00}
)

# Plot
lsl = float(df[LSL].iloc[0])
usl = float(df[USL].iloc[0])
target = float(df[TARGET].iloc[0])
spec_width = usl - lsl
measurements = df[MEASUREMENT].to_numpy()
sample_mean = float(np.mean(measurements))
sample_std = float(np.std(measurements, ddof=1))

# Capability indices per Six Sigma formulas
cp = spec_width / (6 * sample_std)
cpk = min((usl - sample_mean) / (3 * sample_std), (sample_mean - lsl) / (3 * sample_std))

# Visible x range: a margin of 15 % of the tolerance band beyond each limit,
# widened if the data reaches further
x_lo = min(lsl - 0.15 * spec_width, measurements.min())
x_hi = max(usl + 0.15 * spec_width, measurements.max())

# Compute bins matching lets-plot's geom_histogram(bins=30) behavior:
# lets-plot bins the data over the visible x range (limits from scale_x_continuous)
lp_bins = np.linspace(x_lo, x_hi, 31)
hist_counts, _ = np.histogram(measurements, bins=lp_bins)
y_max = float(hist_counts.max())
lp_bin_width = float(lp_bins[1] - lp_bins[0])

# Normal distribution curve fitted to sample mean and std, scaled to the bar heights
CURVE_X, CURVE_Y, TEXT_LABEL = "curve_x", "curve_y", "label"
x_curve = np.linspace(sample_mean - 4 * sample_std, sample_mean + 4 * sample_std, 300)
df_curve = pd.DataFrame(
    {CURVE_X: x_curve, CURVE_Y: stats.norm.pdf(x_curve, sample_mean, sample_std) * lp_bin_width * len(measurements)}
)

cap_text = f"Cp = {cp:.2f}  |  Cpk = {cpk:.2f}"
stats_text = f"Mean = {sample_mean:.4f} mm\nStd = {sample_std:.4f} mm"

# Capability callout in the upper-left tail region (above low-count bars), clear of the LSL line
ann_x = lsl + 0.06 * spec_width
box_pad = 0.03 * spec_width
box_width = 0.30 * spec_width
label_gap = 0.04 * spec_width


def text_df(x, y, label):
    return pd.DataFrame({CURVE_X: [x], CURVE_Y: [y], TEXT_LABEL: [label]})


title = "histogram-capability · python · letsplot · anyplot.ai"

plot = (
    ggplot(df, aes(x=MEASUREMENT))
    + geom_histogram(
        bins=30,
        fill=BRAND,
        color=PAGE_BG,
        alpha=0.75,
        size=0.3,
        tooltips=layer_tooltips().format("..count..", "d").line("Count|@..count.."),
    )
    + geom_area(
        data=df_curve,
        mapping=aes(x=CURVE_X, y=CURVE_Y),
        fill=BRAND,
        alpha=0.15,
        color=BRAND,
        size=1.5,
        inherit_aes=False,
    )
    # Specification limits: matte red = out-of-spec semantic anchor
    + geom_vline(xintercept=lsl, color=LIMIT_COLOR, size=1.5, linetype="dashed")
    + geom_vline(xintercept=usl, color=LIMIT_COLOR, size=1.5, linetype="dashed")
    # Target: INK neutral = reference/baseline semantic anchor (theme-adaptive)
    + geom_vline(xintercept=target, color=INK, size=1.5, linetype="dashed")
    + geom_text(
        data=text_df(lsl - label_gap, y_max * 0.70, f"LSL\n{lsl:.3f}"),
        mapping=aes(x=CURVE_X, y=CURVE_Y, label=TEXT_LABEL),
        size=4,
        color=LIMIT_COLOR,
        fontface="bold",
        hjust=1,
        inherit_aes=False,
    )
    + geom_text(
        data=text_df(usl + label_gap, y_max * 0.70, f"USL\n{usl:.3f}"),
        mapping=aes(x=CURVE_X, y=CURVE_Y, label=TEXT_LABEL),
        size=4,
        color=LIMIT_COLOR,
        fontface="bold",
        hjust=0,
        inherit_aes=False,
    )
    + geom_text(
        data=text_df(target - 0.03 * spec_width, y_max * 0.92, f"Target\n{target:.3f}"),
        mapping=aes(x=CURVE_X, y=CURVE_Y, label=TEXT_LABEL),
        size=4,
        color=INK_SOFT,
        fontface="bold",
        hjust=1,
        inherit_aes=False,
    )
    # Subtle callout box behind capability indices for visual anchoring
    + geom_rect(
        xmin=ann_x - box_pad,
        xmax=ann_x - box_pad + box_width,
        ymin=y_max * 0.76,
        ymax=y_max * 0.98,
        fill=ELEVATED_BG,
        color=INK_SOFT,
        alpha=0.90,
        size=0.3,
        inherit_aes=False,
    )
    # Capability indices — most prominent annotation
    + geom_text(
        data=text_df(ann_x, y_max * 0.92, cap_text),
        mapping=aes(x=CURVE_X, y=CURVE_Y, label=TEXT_LABEL),
        size=5,
        color=INK,
        fontface="bold",
        hjust=0,
        inherit_aes=False,
    )
    + geom_text(
        data=text_df(ann_x, y_max * 0.84, stats_text),
        mapping=aes(x=CURVE_X, y=CURVE_Y, label=TEXT_LABEL),
        size=4.5,
        color=INK_SOFT,
        hjust=0,
        inherit_aes=False,
    )
    + scale_x_continuous(name=MEASUREMENT, format=".3f", limits=[x_lo, x_hi])
    + scale_y_continuous(name="Frequency", format="d", limits=[0, y_max * 1.12], expand=[0, 0])
    + labs(title=title)
    + theme_minimal()
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        legend_position="none",
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID_COLOR, size=0.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        axis_line=element_line(color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
