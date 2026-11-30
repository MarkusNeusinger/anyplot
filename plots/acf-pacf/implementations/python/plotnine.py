"""anyplot.ai
acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys

import numpy as np
import pandas as pd


# Work around naming conflict with plotnine.py script and plotnine package
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir in sys.path:
    sys.path.remove(script_dir)
if "" in sys.path:
    sys.path.remove("")
if "." in sys.path:
    sys.path.remove(".")

from plotnine import (  # noqa: E402
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_wrap,
    geom_hline,
    geom_point,
    geom_segment,
    geom_vline,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from statsmodels.tsa.stattools import acf, pacf


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette positions used
BRAND = "#009E73"  # position 1 — significant lags (brand green, first series)
ALARM = "#AE3030"  # position 5 — confidence bounds (semantic: alert/threshold)

# Constants
N_LAGS = 36  # lags shown, 30-40 by default
PANELS = ["ACF", "PACF"]  # top and bottom panel
LEVELS = ["Significant", "Non-significant"]  # lags outside / inside the bounds
SEASON = 12  # seasonal period (months) marked with guide lines in the ACF panel

# Columns: set these to your table's column names
VALUE = "Temperature (°C)"  # role: value
LAG = "Lag"  # role: extra
CORRELATION = "Correlation"  # role: extra
PANEL = "Panel"  # role: extra
SIGNIFICANT = "Significant"  # role: extra
XINTERCEPT = "Seasonal lag"  # role: extra

# Data: replace this block with your own series, for example df = pd.read_csv("series.csv")
np.random.seed(42)
n_obs = 240
time = np.arange(n_obs)
seasonal = 12 * np.sin(2 * np.pi * time / 12) + 4 * np.cos(2 * np.pi * time / 6)
ar_component = np.zeros(n_obs)
for t in range(1, n_obs):
    ar_component[t] = 0.4 * ar_component[t - 1] + np.random.normal(0, 2)
df = pd.DataFrame({VALUE: seasonal + ar_component})

# Plot: reads only df and the constants above
n_obs = len(df)
n_lags = min(N_LAGS, n_obs // 2 - 1)  # the PACF needs lags below half the sample
acf_values = acf(df[VALUE], nlags=n_lags, fft=True)
pacf_values = pacf(df[VALUE], nlags=n_lags, method="ywm")
confidence_bound = 1.96 / np.sqrt(n_obs)

# Long-format table for faceting: lag 0 in the ACF only, the PACF starts at lag 1
acf_df = pd.DataFrame({LAG: np.arange(len(acf_values)), CORRELATION: acf_values, PANEL: PANELS[0]})
pacf_df = pd.DataFrame({LAG: np.arange(1, len(pacf_values)), CORRELATION: pacf_values[1:], PANEL: PANELS[1]})
corr = pd.concat([acf_df, pacf_df], ignore_index=True)
corr[PANEL] = pd.Categorical(corr[PANEL], categories=PANELS, ordered=True)

# Mark significance: lags outside confidence bounds
corr[SIGNIFICANT] = np.where(np.abs(corr[CORRELATION]) > confidence_bound, LEVELS[0], LEVELS[1])
# Lag 0 in ACF is always 1.0 by definition, not a meaningful significant lag
corr.loc[(corr[PANEL] == PANELS[0]) & (corr[LAG] == 0), SIGNIFICANT] = LEVELS[1]

# Seasonal lag markers restricted to the ACF panel
seasonal_lags = list(range(SEASON, n_lags + 1, SEASON))
seasonal_ann_df = pd.DataFrame(
    {
        XINTERCEPT: seasonal_lags,
        PANEL: pd.Categorical([PANELS[0]] * len(seasonal_lags), categories=PANELS, ordered=True),
    }
)

title = "acf-pacf · python · plotnine · anyplot.ai"

# Strip labels "ACF" / "PACF" serve as per-panel y-axis identifiers per spec
plot = (
    ggplot(corr, aes(x=LAG, y=CORRELATION, color=SIGNIFICANT))
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.6, alpha=0.8)
    + geom_vline(
        data=seasonal_ann_df, mapping=aes(xintercept=XINTERCEPT), color=BRAND, alpha=0.6, size=0.8, linetype="dotted"
    )
    + geom_hline(yintercept=confidence_bound, linetype="dashed", color=ALARM, size=0.7, alpha=0.65)
    + geom_hline(yintercept=-confidence_bound, linetype="dashed", color=ALARM, size=0.7, alpha=0.65)
    + geom_segment(aes(x=LAG, xend=LAG, y=0, yend=CORRELATION), size=1.2)
    + geom_point(size=3.0)
    + scale_color_manual(values={LEVELS[0]: BRAND, LEVELS[1]: INK_MUTED})
    + facet_wrap("~Panel", ncol=1, scales="free_y")
    + scale_x_continuous(breaks=list(range(0, n_lags + 1, 6)))
    + scale_y_continuous(expand=(0.12, 0))
    + labs(x=LAG, y="", title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.2, alpha=0.12),
        panel_grid_minor_y=element_blank(),
        axis_title_x=element_text(color=INK, size=10),
        axis_title_y=element_blank(),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=12, face="bold"),
        strip_background=element_rect(fill=PAGE_BG, color="none"),
        strip_text=element_text(color=INK, size=10, face="bold"),
        legend_position="top",
        legend_title=element_blank(),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        panel_spacing_y=0.08,
    )
)

# Save — canvas: 8×4.5 in × 400 dpi = 3200×1800 px
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
