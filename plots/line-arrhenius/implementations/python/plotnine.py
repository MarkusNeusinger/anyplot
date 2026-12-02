"""anyplot.ai
line-arrhenius: Arrhenius Plot for Reaction Kinetics
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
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
    geom_line,
    geom_point,
    geom_ribbon,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.stats import t as t_dist


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series always #009E73, position 3 for fit line
BRAND = "#009E73"
BLUE = "#4467A3"

# Columns: set these to your table's column names
TEMP = "Temperature (K)"  # role: temperature_K
RATE = "Rate constant k (1/s)"  # role: rate_constant_k
INV_T = "1/T (K⁻¹)"  # role: extra
LN_K = "ln(k)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("rates.csv")
# First-order decomposition, 300–600 K with realistic experimental scatter
temperature_K = np.array([300, 350, 400, 450, 500, 550, 600])
noise = np.array([0.22, -0.18, 0.25, -0.14, 0.19, -0.21, 0.15])
df = pd.DataFrame({TEMP: temperature_K, RATE: np.exp(-4878.0 / temperature_K + 9.5 + noise)})

# Plot: reads only df and the constants above
R_GAS = 8.314
df[INV_T] = 1.0 / df[TEMP]
df[LN_K] = np.log(df[RATE])

# Regression statistics
slope, intercept = np.polyfit(df[INV_T], df[LN_K], 1)
ss_res = np.sum((df[LN_K] - (slope * df[INV_T] + intercept)) ** 2)
ss_tot = np.sum((df[LN_K] - df[LN_K].mean()) ** 2)
r_squared = 1 - ss_res / ss_tot
Ea_kJ = -slope * R_GAS / 1000

# Regression line with 95% confidence band
n = len(df)
inv_T_fine = np.linspace(df[INV_T].min(), df[INV_T].max(), 200)
ln_k_fit = slope * inv_T_fine + intercept
se_residual = np.sqrt(ss_res / (n - 2))
inv_T_ss = np.sum((df[INV_T] - df[INV_T].mean()) ** 2)
se_fit = se_residual * np.sqrt(1.0 / n + (inv_T_fine - df[INV_T].mean()) ** 2 / inv_T_ss)
t_val = t_dist.ppf(0.975, n - 2)
FIT, LOWER, UPPER = "ln(k) fit", "lower 95%", "upper 95%"
df_fit = pd.DataFrame(
    {INV_T: inv_T_fine, FIT: ln_k_fit, LOWER: ln_k_fit - t_val * se_fit, UPPER: ln_k_fit + t_val * se_fit}
)

# X-axis ticks with dual annotation (1/T + temperature in K), every other measured temperature
tick_temps = df[TEMP].iloc[::2]
tick_positions = (1.0 / tick_temps).tolist()
tick_labels = [f"{1.0 / t:.2e}\n({t:.0f} K)" for t in tick_temps]

# Annotation placement — upper-left quadrant
anno_x = df[INV_T].min() + 0.35 * (df[INV_T].max() - df[INV_T].min())
anno_y_top = df[LN_K].max() - 0.2

anno_r2 = f"R² = {r_squared:.4f}"
anno_ea = f"Eₐ = {Ea_kJ:.1f} kJ/mol"
anno_slope = f"slope = −Eₐ/R = {slope:.0f} K"

title = "line-arrhenius · python · plotnine · anyplot.ai"
BAND_ALPHA = 0.12 if THEME == "light" else 0.2

plot = (
    ggplot(df, aes(x=INV_T, y=LN_K))
    + geom_ribbon(aes(x=INV_T, ymin=LOWER, ymax=UPPER), data=df_fit, fill=BRAND, alpha=BAND_ALPHA, inherit_aes=False)
    + geom_line(aes(x=INV_T, y=FIT), data=df_fit, color=BLUE, size=1.5, inherit_aes=False)
    + geom_point(color=BRAND, size=4.5, stroke=0.8, shape="o")
    + scale_x_continuous(breaks=tick_positions, labels=tick_labels, minor_breaks=[], expand=(0.05, 0))
    + scale_y_continuous(expand=(0.08, 0))
    + annotate(
        "label",
        x=anno_x,
        y=anno_y_top,
        label=anno_r2,
        size=4.5,
        color=INK,
        fontweight="bold",
        ha="center",
        fill=ELEVATED_BG,
        alpha=0.92,
        label_padding=0.4,
        label_size=0,
    )
    + annotate("text", x=anno_x, y=anno_y_top - 0.9, label=anno_ea, size=4.0, color=INK, fontweight="bold", ha="center")
    + annotate(
        "text",
        x=anno_x,
        y=anno_y_top - 1.65,
        label=anno_slope,
        size=4.0,
        color=INK_MUTED,
        fontstyle="italic",
        ha="center",
    )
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
