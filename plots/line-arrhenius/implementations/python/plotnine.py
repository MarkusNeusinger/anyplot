""" anyplot.ai
line-arrhenius: Arrhenius Plot for Reaction Kinetics
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_smooth,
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
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the points, position 3 for the fit line
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
R_GAS = 8.314  # J/(mol K)

# Columns: set these to your table's column names
TEMPERATURE = "temperature_K"  # role: temperature_K
RATE = "rate_constant_k"  # role: rate_constant_k

# Data: replace this block with your own table, for example df = pd.read_csv("rates.csv")
# First-order decomposition, 300-600 K with experimental scatter
temperature = np.array([300, 350, 400, 450, 500, 550, 600])
noise = np.array([0.22, -0.18, 0.25, -0.14, 0.19, -0.21, 0.15])
df = pd.DataFrame({TEMPERATURE: temperature, RATE: np.exp(-4878.0 / temperature + 9.5 + noise)})

# Plot: reads only df and the constants above
INV_T, LN_K = "1/T (K⁻¹)", "ln(k)"
df[INV_T] = 1.0 / df[TEMPERATURE]
df[LN_K] = np.log(df[RATE])

# Regression statistics for the annotation
slope, intercept = np.polyfit(df[INV_T], df[LN_K], 1)
r_squared = df[INV_T].corr(df[LN_K]) ** 2
Ea_kJ = -slope * R_GAS / 1000

# X-axis ticks with dual annotation (1/T + temperature in K), every other measured temperature
tick_temps = df[TEMPERATURE].to_numpy()[::2]
tick_positions = 1.0 / tick_temps
tick_labels = [f"{1.0 / t:.2e}\n({t} K)" for t in tick_temps]

# Annotation stack above the line, upper-right, clear of the falling line
inv_min, inv_max = df[INV_T].min(), df[INV_T].max()
anno_x = inv_min + 0.72 * (inv_max - inv_min)
y_span = df[LN_K].max() - df[LN_K].min()
anno_y_top = df[LN_K].max() - 0.03 * y_span
line_step = 0.11 * y_span

anno_r2 = f"R² = {r_squared:.4f}"
anno_ea = f"Eₐ = {Ea_kJ:.1f} kJ/mol"
anno_slope = f"slope = −Eₐ/R = {slope:.0f} K"
anno_band = "shaded band: 95% confidence interval"

title = "line-arrhenius · python · plotnine · anyplot.ai"

plot = (
    ggplot(df, aes(x=INV_T, y=LN_K))
    + geom_smooth(
        method="lm", se=True, level=0.95, color=IMPRINT_PALETTE[2], fill=IMPRINT_PALETTE[0], alpha=0.14, size=1.5
    )
    + geom_point(color=IMPRINT_PALETTE[0], size=4.5, stroke=0.8, shape="o")
    + scale_x_continuous(breaks=tick_positions, labels=tick_labels, minor_breaks=[], expand=(0.05, 0))
    + scale_y_continuous(minor_breaks=[], expand=(0.08, 0))
    + annotate(
        "label",
        x=anno_x,
        y=anno_y_top,
        label=anno_r2,
        size=10,
        color=INK,
        fontweight="bold",
        ha="center",
        fill=ELEVATED_BG,
        alpha=0.92,
        label_padding=0.4,
        label_size=0,
    )
    + annotate(
        "text", x=anno_x, y=anno_y_top - line_step, label=anno_ea, size=9, color=INK, fontweight="bold", ha="center"
    )
    + annotate(
        "text",
        x=anno_x,
        y=anno_y_top - 1.8 * line_step,
        label=anno_slope,
        size=9,
        color=INK_MUTED,
        fontstyle="italic",
        ha="center",
    )
    + annotate("text", x=anno_x, y=anno_y_top - 2.6 * line_step, label=anno_band, size=8, color=INK_MUTED, ha="center")
    + labs(x=INV_T, y=LN_K, title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 10}),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_ticks=element_line(color=INK_SOFT, size=0.3),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        axis_ticks_minor=element_blank(),
        plot_margin=0.08,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
