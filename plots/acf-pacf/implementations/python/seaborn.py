""" anyplot.ai
acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
"""

import os
import sys


# Prevent local files (matplotlib.py, etc.) from shadowing installed packages
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)
if "" in sys.path:
    sys.path.remove("")
if "." in sys.path:
    sys.path.remove(".")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from statsmodels.tsa.stattools import acf, pacf


# Theme tokens (Imprint chrome — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 is the brand color and the first series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
ANYPLOT_AMBER = "#DDCC77"  # caution/threshold marker for CI bounds

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
Z_95 = 1.96  # two-sided 95% normal quantile for the confidence bounds
MAX_LAGS = 35  # 30-40 lags by default, capped at a quarter of the series length
DECAY_LEVEL = 0.3  # the ACF annotation points at the first lag that falls below this

# Columns: set these to your table's column names
TIMESTAMP = "Month"  # role: timestamp
VALUE = "Passenger residual"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("series.csv")
# ARMA(1,1) process with a seasonal component (airline passenger residuals)
np.random.seed(42)
n_obs = 200
ar1_coeff = 0.7
ma1_coeff = 0.4
seasonal_period = 12
seasonal_strength = 0.3
noise = np.random.randn(n_obs)
series = np.zeros(n_obs)
series[0] = noise[0]
for t in range(1, n_obs):
    seasonal = seasonal_strength * np.sin(2 * np.pi * t / seasonal_period)
    series[t] = ar1_coeff * series[t - 1] + noise[t] + ma1_coeff * noise[t - 1] + seasonal
df = pd.DataFrame({TIMESTAMP: pd.date_range("2008-01-01", periods=n_obs, freq="MS"), VALUE: series})

# Plot: reads only df and the constants above
values = df[VALUE].dropna().to_numpy()
n_obs = len(values)
n_lags = min(MAX_LAGS, n_obs // 4)
conf_bound = Z_95 / np.sqrt(n_obs)

# ACF (biased/full-sample denominator) and PACF (Durbin-Levinson, no bias correction)
acf_values = acf(values, nlags=n_lags, fft=False)
pacf_values = pacf(values, nlags=n_lags, method="ldb")

# Tidy frames with the significance class that carries the hue
LAG, CORRELATION, SIGNIFICANCE = "Lag", "Correlation", "Significance"
acf_df = pd.DataFrame({LAG: np.arange(0, n_lags + 1), CORRELATION: acf_values})
pacf_df = pd.DataFrame({LAG: np.arange(1, n_lags + 1), CORRELATION: pacf_values[1:]})
acf_df[SIGNIFICANCE] = np.where(
    (acf_df[CORRELATION].abs() > conf_bound) | (acf_df[LAG] == 0), "Significant", "Within CI"
)
pacf_df[SIGNIFICANCE] = np.where(pacf_df[CORRELATION].abs() > conf_bound, "Significant", "Within CI")

# Stems: each lag becomes a baseline row and a value row, so sns.lineplot(units=LAG)
# draws one vertical segment per lag without interpolating between lags
stem_y = "y"  # column name written by .assign(y=...) below
acf_stem_df = pd.concat([acf_df.assign(y=0.0), acf_df.assign(y=acf_df[CORRELATION])], ignore_index=True)
pacf_stem_df = pd.concat([pacf_df.assign(y=0.0), pacf_df.assign(y=pacf_df[CORRELATION])], ignore_index=True)

sig_palette = {"Significant": BRAND, "Within CI": INK_MUTED}

# Canvas: figsize=(8, 4.5) @ dpi=400 → exactly 3200×1800 px (landscape 16:9)
fig, (ax_acf, ax_pacf) = plt.subplots(2, 1, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, sharex=True)
ax_acf.set_facecolor(PAGE_BG)
ax_pacf.set_facecolor(PAGE_BG)

# ACF: sns.lineplot with units=LAG draws each significance-colored stem as a
# discrete vertical segment — idiomatic seaborn statistical unit rendering
sns.lineplot(
    data=acf_stem_df,
    x=LAG,
    y=stem_y,
    hue=SIGNIFICANCE,
    palette=sig_palette,
    units=LAG,
    estimator=None,
    linewidth=1.8,
    ax=ax_acf,
    legend=False,
)
sns.scatterplot(
    data=acf_df,
    x=LAG,
    y=CORRELATION,
    hue=SIGNIFICANCE,
    hue_order=["Significant", "Within CI"],
    palette=sig_palette,
    s=55,
    zorder=5,
    edgecolor=PAGE_BG,
    linewidth=0.5,
    ax=ax_acf,
    legend=True,
)

# PACF: same seaborn approach from lag 1
sns.lineplot(
    data=pacf_stem_df,
    x=LAG,
    y=stem_y,
    hue=SIGNIFICANCE,
    palette=sig_palette,
    units=LAG,
    estimator=None,
    linewidth=1.8,
    ax=ax_pacf,
    legend=False,
)
sns.scatterplot(
    data=pacf_df,
    x=LAG,
    y=CORRELATION,
    hue=SIGNIFICANCE,
    palette=sig_palette,
    s=55,
    zorder=5,
    edgecolor=PAGE_BG,
    linewidth=0.5,
    ax=ax_pacf,
    legend=False,
)

# CI bounds, baseline, and grid for both panels
for ax in (ax_acf, ax_pacf):
    ax.axhline(y=0, color=INK_SOFT, linewidth=0.8)
    ax.axhline(y=conf_bound, color=ANYPLOT_AMBER, linestyle="--", linewidth=1.5, alpha=0.9)
    ax.axhline(y=-conf_bound, color=ANYPLOT_AMBER, linestyle="--", linewidth=1.5, alpha=0.9)
    ax.fill_between([-0.5, n_lags + 0.5], -conf_bound, conf_bound, color=ANYPLOT_AMBER, alpha=0.07)
    ax.set_xlim(-0.5, n_lags + 0.5)
    ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
    ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Spine styling
sns.despine(fig=fig)
for ax in (ax_acf, ax_pacf):
    ax.spines["left"].set_color(INK_SOFT)
    ax.spines["bottom"].set_color(INK_SOFT)

# Axis labels
ax_acf.set_ylabel("ACF", fontsize=10, color=INK)
ax_pacf.set_ylabel("PACF", fontsize=10, color=INK)
ax_pacf.set_xlabel(LAG, fontsize=10, color=INK)

# X-ticks every 5 lags (shared axis — set once on either panel)
ax_pacf.set_xticks(np.arange(0, n_lags + 1, 5))

# Legend in ACF panel: seaborn auto-generates Significant/Within CI handles from
# scatterplot hue; extend with the amber CI dashed-line handle
handles, labels = ax_acf.get_legend_handles_labels()
ci_handle = plt.Line2D([0], [0], linestyle="--", color=ANYPLOT_AMBER, linewidth=1.5)
handles.append(ci_handle)
labels.append("95% CI")
ax_acf.legend(handles=handles, labels=labels, loc="upper right", fontsize=8, facecolor=ELEVATED_BG, edgecolor=INK_SOFT)

# Annotations: targets chosen by a rule over the computed values, text offset in axes fractions
below = np.flatnonzero(acf_values < DECAY_LEVEL)
if below.size:
    decay_lag = int(below[0])
    ax_acf.annotate(
        "Gradual decay → AR process",
        xy=(decay_lag, acf_values[decay_lag]),
        xytext=(0.37, 0.55),
        textcoords="axes fraction",
        fontsize=8,
        color=INK_MUTED,
        arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 0.7},
    )
peak = int(np.argmax(np.abs(pacf_df[CORRELATION].to_numpy())))
peak_lag = int(pacf_df[LAG].iloc[peak])
ax_pacf.annotate(
    f"Dominant spike at lag {peak_lag}",
    xy=(peak_lag, pacf_df[CORRELATION].iloc[peak]),
    xytext=(0.2, 0.8),
    textcoords="axes fraction",
    fontsize=8,
    color=INK_MUTED,
    arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 0.7},
)

# Title — "acf-pacf · python · seaborn · anyplot.ai" is 40 chars (< 67 baseline → fontsize=12)
title = "acf-pacf · python · seaborn · anyplot.ai"
fig.suptitle(title, fontsize=12, fontweight="medium", color=INK, y=0.99)
fig.subplots_adjust(top=0.92, bottom=0.13, hspace=0.3)

# Save — no bbox_inches to preserve exact 3200×1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
