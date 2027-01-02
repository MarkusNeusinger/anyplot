""" anyplot.ai
histogram-capability: Process Capability Plot with Specification Limits
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-02
"""

import os
import sys


# Prevent this file from shadowing the plotnine library (same filename as the lib)
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    after_stat,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_histogram,
    geom_vline,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    stat_function,
    theme,
    theme_minimal,
)
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (theme-independent data colors)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # #009E73 — first series: histogram bars
BLUE = IMPRINT_PALETTE[2]  # #4467A3 — target line
RED = IMPRINT_PALETTE[4]  # #AE3030 — LSL/USL limits (semantic error anchor)

# Columns: set these to your table's column names
MEASUREMENT = "Shaft Diameter (mm)"  # role: measurement
LSL = "LSL"  # role: lsl
USL = "USL"  # role: usl
TARGET = "Target"  # role: target

# Data: replace this block with your own table, for example df = pd.read_csv("shafts.csv")
np.random.seed(42)
# Mean slightly above target to illustrate Cp vs Cpk difference
df = pd.DataFrame({MEASUREMENT: np.random.normal(loc=10.008, scale=0.012, size=200)})
df[LSL] = 9.95
df[USL] = 10.05
df[TARGET] = 10.00

# Plot: reads only df and the constants above
lsl, usl, target = df[LSL].iloc[0], df[USL].iloc[0], df[TARGET].iloc[0]
span = usl - lsl

# Capability indices
mean_val = df[MEASUREMENT].mean()
sigma = df[MEASUREMENT].std(ddof=1)
cp = span / (6 * sigma)
cpk = min((usl - mean_val) / (3 * sigma), (mean_val - lsl) / (3 * sigma))

# Fitted normal PDF peak
peak_density = stats.norm.pdf(mean_val, mean_val, sigma)

# Tallest mark (bar or curve) sets the y range, leaving headroom for one row of line labels
values = df[MEASUREMENT].dropna()
bin_lo = min(values.min(), lsl)
bin_hi = max(values.max(), usl)
binwidth = (bin_hi - bin_lo) / 25
bin_edges = np.linspace(bin_lo, bin_hi, 26)
bar_density, _ = np.histogram(values, bins=bin_edges, density=True)
y_top = max(peak_density, bar_density.max()) * 1.3
row_y = y_top * 0.93
label_size = 9

# Stats box sits on the side of the target away from the process mean, clear of bars and curve
box_left = mean_val >= target
box_x = lsl + 0.04 * span if box_left else usl - 0.04 * span
box_ha = "left" if box_left else "right"

# Capability statistics box label
stats_label = f"Cp  = {cp:.2f}\nCpk = {cpk:.2f}\nμ    = {mean_val:.4f}\nσ    = {sigma:.4f}"

# Title fontsize — scale linearly off 67-char baseline
title = "histogram-capability · python · plotnine · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_size = max(8, round(12 * ratio))

plot = (
    ggplot(df, aes(x=MEASUREMENT))
    # Spec zone shading (ymax far above the visible range so the panel clips the top edge)
    + annotate("rect", xmin=lsl, xmax=usl, ymin=0.0, ymax=peak_density * 3.0, fill=BRAND, alpha=0.07)
    # Histogram bars (density scale)
    + geom_histogram(
        aes(y=after_stat("density")), binwidth=binwidth, boundary=bin_lo, fill=BRAND, color=PAGE_BG, alpha=0.8
    )
    # Fitted normal distribution curve
    + stat_function(fun=stats.norm.pdf, args=(mean_val, sigma), color=INK, size=1.0, n=300)
    # Specification limit lines
    + geom_vline(xintercept=lsl, linetype="dashed", color=RED, size=1.2)
    + geom_vline(xintercept=usl, linetype="dashed", color=RED, size=1.2)
    # Target line
    + geom_vline(xintercept=target, linetype="dashdot", color=BLUE, size=1.0)
    # Limit labels
    + annotate(
        "text", x=lsl - 0.012 * span, y=row_y, label=LSL, size=label_size, color=INK, ha="right", fontweight="bold"
    )
    + annotate(
        "text", x=usl + 0.012 * span, y=row_y, label=USL, size=label_size, color=INK, ha="left", fontweight="bold"
    )
    + annotate(
        "text", x=target + 0.012 * span, y=row_y, label=TARGET, size=label_size, color=INK, ha="left", fontweight="bold"
    )
    # Capability statistics box (theme-adaptive fill and text color)
    + annotate(
        "label",
        x=box_x,
        y=y_top * 0.62,
        label=stats_label,
        size=label_size,
        color=INK,
        ha=box_ha,
        fill=ELEVATED_BG,
        alpha=0.95,
        label_padding=0.7,
        label_size=0.4,
    )
    + labs(x=MEASUREMENT, y="Density", title=title)
    + scale_x_continuous(breaks=np.linspace(lsl - span / 10, usl + span / 10, 13).tolist())
    + scale_y_continuous(expand=(0, 0, 0, 0))
    # Clip to the data range; spec zone extends to ymax*3 so it fills the panel
    # without a visible upper boundary edge. The x range leaves the first tick label clear of the y axis.
    + coord_cartesian(xlim=(lsl - 0.14 * span, usl + 0.14 * span), ylim=(0, y_top), expand=False)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_text(size=8, color=INK_SOFT, margin={"t": 8}),
        axis_title_x=element_text(margin={"t": 10}),
        axis_title_y=element_text(margin={"r": 10}),
        plot_title=element_text(size=title_size, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        plot_margin=0.04,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
