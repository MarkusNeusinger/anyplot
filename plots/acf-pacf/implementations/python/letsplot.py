""" anyplot.ai
acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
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
    geom_hline,
    geom_point,
    geom_ribbon,
    geom_segment,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    ggtitle,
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
BRAND = "#009E73"  # Imprint position 1 — always first series

# Constants
N_LAGS = 36  # the spec asks for 30-40 lags
CONFIDENCE_Z = 1.96  # 95 % bounds at +/- 1.96 / sqrt(N)
SIGNIFICANT = "Significant"
NON_SIGNIFICANT = "Non-significant"

# Columns: set these to your table's column names
VALUE = "Passengers (thousands)"  # role: value
LAG = "Lag"  # role: extra
CORRELATION = "Correlation"  # role: extra
BASELINE = "Baseline"  # role: extra
BOUND_LOW = "Lower bound"  # role: extra
BOUND_HIGH = "Upper bound"  # role: extra
VERDICT = "Verdict"  # role: extra

# Data: replace this block with your own series, for example df = pd.read_csv("series.csv")
np.random.seed(42)
n_obs = 200
t = np.arange(n_obs)
df = pd.DataFrame({VALUE: 100 + 0.05 * t + 10 * np.sin(2 * np.pi * t / 12) + np.random.normal(0, 2, n_obs)})

# Plot — one panel per function, stacked with gggrid so each panel carries its own y axis title
observed = df[VALUE].dropna()
n = len(observed)
ci = CONFIDENCE_Z / np.sqrt(n)
n_lags = min(N_LAGS, n // 2 - 1)  # pacf needs lags below half the sample size
panel_specs = [
    ("ACF", acf(observed, nlags=n_lags), 0),  # ACF includes lag 0 (always 1.0)
    ("PACF", pacf(observed, nlags=n_lags), 1),  # PACF starts at lag 1
]

panels = []
for name, values, first_lag in panel_specs:
    panel_df = pd.DataFrame({LAG: np.arange(first_lag, n_lags + 1), CORRELATION: values[first_lag:]})
    panel_df[BASELINE] = 0.0
    panel_df[BOUND_LOW] = -ci
    panel_df[BOUND_HIGH] = ci
    is_sig = (panel_df[LAG] > 0) & (panel_df[CORRELATION].abs() > ci)
    panel_df[VERDICT] = np.where(is_sig, SIGNIFICANT, NON_SIGNIFICANT)
    sig_df = panel_df[is_sig]
    nonsig_df = panel_df[~is_sig]
    is_last = name == panel_specs[-1][0]

    panel = (
        ggplot(panel_df, aes(x=LAG, y=CORRELATION))
        + geom_ribbon(aes(x=LAG, ymin=BOUND_LOW, ymax=BOUND_HIGH), fill=INK_SOFT, alpha=0.1)
        + geom_hline(yintercept=0, color=INK_SOFT, size=0.5)
        + geom_hline(yintercept=ci, color=INK_MUTED, size=0.7, linetype="dashed")
        + geom_hline(yintercept=-ci, color=INK_MUTED, size=0.7, linetype="dashed")
        + geom_segment(aes(x=LAG, y=BASELINE, xend=LAG, yend=CORRELATION, color=VERDICT), data=nonsig_df, size=0.8)
        + geom_segment(aes(x=LAG, y=BASELINE, xend=LAG, yend=CORRELATION, color=VERDICT), data=sig_df, size=2.0)
        + geom_point(aes(x=LAG, y=CORRELATION, color=VERDICT), data=nonsig_df, size=1.5)
        + geom_point(aes(x=LAG, y=CORRELATION, color=VERDICT), data=sig_df, size=3.5)
        + scale_color_manual(values=[BRAND, INK_MUTED], limits=[SIGNIFICANT, NON_SIGNIFICANT], name="")
        + scale_x_continuous(breaks=list(range(0, n_lags + 1, 6)), limits=[-1, n_lags + 1])
        + labs(x=LAG if is_last else "", y=name)
        + theme_minimal()
        + theme(
            plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
            panel_background=element_rect(fill=PAGE_BG, size=0),
            panel_border=element_blank(),
            panel_grid_major_x=element_blank(),
            panel_grid_minor=element_blank(),
            panel_grid_major_y=element_line(color=GRID, size=0.5),
            axis_title=element_text(color=INK, size=12),
            axis_text=element_text(color=INK_SOFT, size=10),
            axis_line=element_line(color=INK_SOFT, size=0.5),
            legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
            legend_text=element_text(color=INK_SOFT, size=10),
            legend_title=element_blank(),
            legend_position="bottom" if is_last else "none",
        )
    )
    panels.append(panel)

plot = (
    gggrid(panels, ncol=1)
    + ggtitle("acf-pacf · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=16, hjust=0.5),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
