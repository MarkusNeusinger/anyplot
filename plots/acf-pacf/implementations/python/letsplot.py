"""anyplot.ai
acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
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
    facet_wrap,
    geom_hline,
    geom_point,
    geom_ribbon,
    geom_segment,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)
from statsmodels.tsa.stattools import acf, pacf


LetsPlot.setup_html()

# Theme tokens — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_LAGS = 36  # the spec asks for 30-40 lags
Z_95 = 1.96  # two-sided 95% confidence bound is Z_95 / sqrt(N)

# Columns: set VALUE to your series' column name; the others name the derived correlation table
VALUE = "Passengers (thousand)"  # role: value
LAG = "Lag"  # role: extra
CORRELATION = "Correlation"  # role: extra
PANEL = "Panel"  # role: extra
STATUS = "Status"  # role: extra
BASELINE = "Baseline"  # role: extra
CI_LOW = "CI lower"  # role: extra
CI_HIGH = "CI upper"  # role: extra

# Data: replace this block with your own series, for example df = pd.read_csv("series.csv")
# Monthly airline-style passenger series with trend and seasonality
np.random.seed(42)
n = 200
t = np.arange(n)
df = pd.DataFrame({VALUE: 100 + 0.05 * t + 10 * np.sin(2 * np.pi * t / 12) + np.random.normal(0, 2, n)})

# Plot: ACF and PACF are derived from df
values = df[VALUE].dropna().to_numpy()
ci = Z_95 / np.sqrt(len(values))
n_lags = min(N_LAGS, len(values) // 2 - 1)  # pacf needs lags below half the sample
acf_vals = acf(values, nlags=n_lags)
pacf_vals = pacf(values, nlags=n_lags)

# ACF includes lag 0; PACF starts at lag 1
corr = pd.concat(
    [
        pd.DataFrame({LAG: np.arange(n_lags + 1), CORRELATION: acf_vals, PANEL: "ACF"}),
        pd.DataFrame({LAG: np.arange(1, n_lags + 1), CORRELATION: pacf_vals[1:], PANEL: "PACF"}),
    ],
    ignore_index=True,
)
corr[BASELINE] = 0.0
corr[CI_LOW] = -ci
corr[CI_HIGH] = ci
significant = (corr[CORRELATION].abs() > ci) & (corr[LAG] > 0)  # lag 0 is 1.0 by definition, never a finding
corr[STATUS] = np.where(significant, "Significant", "Non-significant")

# Separate datasets for visual hierarchy: significant stems are drawn thicker
sig_df = corr[significant]
nonsig_df = corr[~significant]
color_order = ["Significant", "Non-significant"]
color_values = [IMPRINT_PALETTE[0], INK_MUTED]
ribbon_alpha = 0.1 if THEME == "light" else 0.2

# Faceted ACF / PACF panels; theme_minimal() as lets-plot built-in base preset
plot = (
    ggplot(corr, aes(x=LAG, y=CORRELATION))
    + geom_ribbon(aes(x=LAG, ymin=CI_LOW, ymax=CI_HIGH), fill=INK_SOFT, alpha=ribbon_alpha)
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.5)
    + geom_hline(yintercept=ci, color=INK_MUTED, size=0.7, linetype="dashed")
    + geom_hline(yintercept=-ci, color=INK_MUTED, size=0.7, linetype="dashed")
    + geom_segment(aes(x=LAG, y=BASELINE, xend=LAG, yend=CORRELATION, color=STATUS), data=nonsig_df, size=0.8)
    + geom_segment(aes(x=LAG, y=BASELINE, xend=LAG, yend=CORRELATION, color=STATUS), data=sig_df, size=2.0)
    + geom_point(aes(x=LAG, y=CORRELATION, color=STATUS), data=nonsig_df, size=1.5)
    + geom_point(aes(x=LAG, y=CORRELATION, color=STATUS), data=sig_df, size=3.5)
    + scale_color_manual(values=color_values, limits=color_order, name="")
    + scale_x_continuous(breaks=list(range(0, n_lags + 1, 6)))
    + facet_wrap(PANEL, ncol=1, scales="free_y")
    + labs(x=LAG, y=CORRELATION, title="acf-pacf · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        strip_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        strip_text=element_text(color=INK, size=14, face="bold"),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.5),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_title=element_text(color=INK, size=16, hjust=0.5),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_blank(),
        legend_position="bottom",
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
