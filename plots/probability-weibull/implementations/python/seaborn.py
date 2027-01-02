"""anyplot.ai
probability-weibull: Weibull Probability Plot for Reliability Analysis
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys


# Prevent local .py files from shadowing real packages (matplotlib.py, seaborn.py, etc.)
sys.path = [
    p
    for p in sys.path
    if p not in ("", ".") and not p.endswith("/implementations/python") and not p.endswith("/implementations")
]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_FAILURE = IMPRINT_PALETTE[0]  # brand green — failures
COLOR_CENSORED = IMPRINT_PALETTE[1]  # lavender — suspended observations
COLOR_FIT = IMPRINT_PALETTE[2]  # blue — Weibull fit line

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
CHARACTERISTIC_P = 0.632  # cumulative probability at the characteristic life eta
B_LIFE_P = 0.10  # B10 life: time at which 10% of the units have failed
PROB_TICKS = [0.01, 0.05, 0.10, 0.20, 0.40, CHARACTERISTIC_P, 0.80, 0.90, 0.95, 0.99]  # fixed probability paper grid

# Columns: set these to your table's column names
TIME = "Time to Failure (hours)"  # role: time_to_failure
PROB = "Cumulative Failure Probability"  # role: cumulative_probability
CENSORED = "Is suspended"  # role: is_censored

# Data: replace this block with your own table, for example df = pd.read_csv("failures.csv")
# Turbine blade fatigue-life: 25 failures plus 7 suspensions, plotted at Benard median ranks
np.random.seed(42)
n_failures, n_censored = 25, 7
failure_times = np.sort(stats.weibull_min.rvs(2.5, scale=8000, size=n_failures))
censor_times = np.sort(np.random.uniform(2000, 10000, size=n_censored))
times = np.concatenate([failure_times, censor_times])
censored = np.concatenate([np.zeros(n_failures, dtype=bool), np.ones(n_censored, dtype=bool)])
order = np.argsort(times)
times, censored = times[order], censored[order]

# Johnson's adjusted ranks: each failure's rank advances by (n + 1 - previous rank) / (1 + units from it to the end)
n_units = len(times)
adjusted_rank = np.zeros(n_units)
previous_rank = 0.0
for i in range(n_units):
    if not censored[i]:
        previous_rank += (n_units + 1 - previous_rank) / (1 + n_units - i)
    adjusted_rank[i] = previous_rank  # a suspension stands at the rank of the last failure before it
median_rank = (adjusted_rank - 0.3) / (n_units + 0.4)  # Benard median rank position
df = pd.DataFrame({TIME: times, PROB: median_rank, CENSORED: censored})

# Plot: reads only df and the constants above
log_t = np.log(df[TIME])
weibull_y = np.log(-np.log(1 - df[PROB]))  # linearized Weibull scale: ln(-ln(1-F))
failed = ~df[CENSORED]

# Fit on failures only: ln(-ln(1-F)) = beta * ln(t) - beta * ln(eta)
slope, intercept, r_value, _, _ = stats.linregress(log_t[failed], weibull_y[failed])
beta = slope
eta = np.exp(-intercept / slope)

# Fit line, extended beyond the data on both sides
x_lo, x_hi = log_t.min() - np.log(2.5), log_t.max() + np.log(1.8)
x_fit = np.linspace(x_lo + np.log(1.25), x_hi - np.log(1.1), 200)
y_fit = slope * x_fit + intercept

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.scatterplot(
    x=log_t[failed],
    y=weibull_y[failed],
    color=COLOR_FAILURE,
    s=110,
    marker="o",
    edgecolor=PAGE_BG,
    linewidth=0.5,
    label="Failure",
    zorder=5,
    ax=ax,
)

sns.scatterplot(
    x=log_t[~failed],
    y=weibull_y[~failed],
    color="none",
    s=110,
    marker="D",
    edgecolor=COLOR_CENSORED,
    linewidth=1.5,
    label="Suspended",
    zorder=5,
    ax=ax,
)

sns.lineplot(x=x_fit, y=y_fit, color=COLOR_FIT, linewidth=2.0, linestyle="--", label="Weibull fit", zorder=4, ax=ax)

# Confidence band on the fit line (±1 standard error of the regression mean)
n_fit = failed.sum()
x_mean = log_t[failed].mean()
ss_xx = np.sum((log_t[failed] - x_mean) ** 2)
se_fit = np.sqrt(np.sum((weibull_y[failed] - (slope * log_t[failed] + intercept)) ** 2) / (n_fit - 2))
ci_half = se_fit * np.sqrt(1 / n_fit + (x_fit - x_mean) ** 2 / ss_xx)
ax.fill_between(x_fit, y_fit - ci_half, y_fit + ci_half, color=COLOR_FIT, alpha=0.12, zorder=3)

# Reference line at 63.2% characteristic life
y_632 = np.log(-np.log(1 - CHARACTERISTIC_P))
ax.axhline(y=y_632, color=INK_SOFT, linewidth=0.8, linestyle=":", alpha=0.6, zorder=3)
ax.annotate(
    "63.2% (characteristic life)",
    xy=(x_fit[-1], y_632),
    xytext=(-4, -9),
    textcoords="offset points",
    fontsize=8,
    color=INK_MUTED,
    ha="right",
)

# B10 life — time at 10% cumulative failure probability, read off the fit
b10_y = np.log(-np.log(1 - B_LIFE_P))
b10_x = (b10_y - intercept) / slope
b10_time = np.exp(b10_x)
ax.plot(b10_x, b10_y, "s", color=COLOR_FIT, markersize=5, zorder=6)
ax.annotate(
    f"B10 ≈ {b10_time:,.0f} h",
    xy=(b10_x, b10_y),
    xytext=(40, -26),
    textcoords="offset points",
    fontsize=8,
    color=INK,
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "linewidth": 0.8},
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
)

# Weibull parameters box
ax.text(
    0.97,
    0.06,
    f"β = {beta:.2f}  (shape)\nη = {eta:.0f} h  (scale)\nR² = {r_value**2:.4f}",
    transform=ax.transAxes,
    fontsize=8,
    fontfamily="monospace",
    ha="right",
    va="bottom",
    color=INK,
    bbox={"boxstyle": "round,pad=0.4", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
)

# Rugplot for failure time density (distinctive seaborn feature)
sns.rugplot(x=log_t[failed], color=COLOR_FAILURE, height=0.02, alpha=0.4, ax=ax)

# X ticks: 1-2-3-5-8 steps per decade that fall inside the axis, labelled in real hours
lo_time, hi_time = np.exp(x_lo), np.exp(x_hi)
decades = 10.0 ** np.arange(np.floor(np.log10(lo_time)), np.ceil(np.log10(hi_time)) + 1)
time_ticks = [m * d for d in decades for m in (1, 2, 3, 5, 8) if lo_time <= m * d <= hi_time]
ax.set_xticks(np.log(time_ticks))
ax.set_xticklabels([f"{t:,.0f}" for t in time_ticks])

# Y ticks: cumulative probability on the linearized Weibull scale
ax.set_yticks([np.log(-np.log(1 - p)) for p in PROB_TICKS])
ax.set_yticklabels([f"{p * 100:.1f}%" if p != CHARACTERISTIC_P else "63.2%" for p in PROB_TICKS])

ax.set_xlim(x_lo, x_hi)
ax.set_ylim(np.log(-np.log(1 - 0.005)), np.log(-np.log(1 - 0.995)))

# Title fontsize scaled for length (style guide formula)
title = "probability-weibull · python · seaborn · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))

ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.set_xlabel(TIME, fontsize=10, color=INK)
ax.set_ylabel(PROB, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

sns.despine(ax=ax)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

ax.legend(fontsize=8, frameon=True, loc="upper left", facecolor=ELEVATED_BG, edgecolor=INK_SOFT)

fig.subplots_adjust(left=0.1, right=0.97, bottom=0.12, top=0.93)

# Save — bbox_inches must NOT be 'tight' (seaborn canvas rule: figsize × dpi = exact target)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
