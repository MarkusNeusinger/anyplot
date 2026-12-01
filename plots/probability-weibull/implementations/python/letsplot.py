"""anyplot.ai
probability-weibull: Weibull Probability Plot for Reliability Analysis
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

# ruff: noqa: F403, F405
import os

import numpy as np
import pandas as pd
from lets_plot import *
from lets_plot.export import ggsave
from scipy import stats


LetsPlot.setup_html()

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (all eight positions, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # failures
COLOR_CENSORED = IMPRINT_PALETTE[1]  # censored observations
COLOR_ETA = IMPRINT_PALETTE[2]  # characteristic life marker

TITLE = "probability-weibull · python · letsplot · anyplot.ai"

# Constants
ETA_PROB = 1 - np.exp(-1)  # a Weibull CDF equals 63.2 % at the characteristic life eta
PROB_LEVELS = [0.01, 0.05, 0.10, 0.20, 0.50, ETA_PROB, 0.90, 0.99]  # Weibull probability paper ticks
PROB_LABELS = ["1%", "5%", "10%", "20%", "50%", "63.2%", "90%", "99%"]

# Columns: set these to your table's column names
TIME = "Time to Failure (hours)"  # role: time_to_failure
PROB = "Cumulative Failure Probability"  # role: cumulative_probability
CENSORED = "Censored observation"  # role: is_censored

# Data: replace this block with your own table, for example df = pd.read_csv("bearings.csv")
# Bearing wear-out fatigue: shape 3.2 (steep wear-out mode), scale 8000 h, plus suspended units
np.random.seed(42)
failure_times = stats.weibull_min.rvs(3.2, scale=8000, size=25)
suspension_times = np.random.uniform(3000, 10000, 8)
times = np.concatenate([failure_times, suspension_times])
is_censored = np.concatenate([np.zeros(25, dtype=bool), np.ones(8, dtype=bool)])
order = np.argsort(times)
times, is_censored = times[order], is_censored[order]
# Median rank plotting positions (Bernard) on Johnson's adjusted ranks, which account for the suspended units
n_units = len(times)
adjusted_rank = np.zeros(n_units)
previous_rank = 0.0
for pos in range(n_units):
    adjusted_rank[pos] = previous_rank + (n_units + 1 - previous_rank) / (1 + n_units - pos)
    if not is_censored[pos]:  # a suspension is plotted at its hypothetical rank but does not advance the count
        previous_rank = adjusted_rank[pos]
df = pd.DataFrame({TIME: times, PROB: (adjusted_rank - 0.3) / (n_units + 0.4), CENSORED: is_censored})

# Plot: reads only df and the constants above
STATUS = "Observation"
LOG_TIME, WEIBULL_Y = "log_time", "weibull_y"
X, Y, XEND, YEND, LABEL = "x", "y", "xend", "yend", "label"

obs = df.copy()
censored = obs[CENSORED].fillna(False).astype(bool)
obs[LOG_TIME] = np.log(obs[TIME])
obs[WEIBULL_Y] = np.log(-np.log(1 - obs[PROB].clip(1e-6, 1 - 1e-6)))
obs[STATUS] = np.where(censored, "Censored", "Failure")
failures = obs[~censored]

# Weibull fit on the failures: beta = slope, eta = exp(-intercept / slope)
slope, intercept, r_value, _, _ = stats.linregress(failures[LOG_TIME], failures[WEIBULL_Y])
eta_fit = np.exp(-intercept / slope)
log_eta = np.log(eta_fit)
ref_y = np.log(-np.log(1 - ETA_PROB))  # 0.0 by construction

# Fitted line, extended beyond the data range
fit_x = np.linspace(obs[LOG_TIME].min() - 0.5, obs[LOG_TIME].max() + 0.35, 100)
df_fit = pd.DataFrame({LOG_TIME: fit_x, WEIBULL_Y: slope * fit_x + intercept})

# Axis ticks: 1-2-4-6-8 steps of each decade that the data and the fit touch
x_vals = [m * 10**k for k in range(2, 6) for m in (1, 2, 4, 6, 8)]
x_vals = [v for v in x_vals if fit_x[0] <= np.log(v) <= fit_x[-1]]
x_ticks = [np.log(v) for v in x_vals]
x_labels = [f"{v:,}" for v in x_vals]
y_ticks = [np.log(-np.log(1 - p)) for p in PROB_LEVELS]

# Crosshair at the characteristic life, marker, label and parameter annotation
df_h_seg = pd.DataFrame({X: [log_eta - 0.4], XEND: [log_eta + 0.4], Y: [ref_y], YEND: [ref_y]})
df_v_seg = pd.DataFrame({X: [log_eta], XEND: [log_eta], Y: [ref_y - 0.28], YEND: [ref_y + 0.28]})
df_eta_pt = pd.DataFrame({X: [log_eta], Y: [ref_y]})
df_eta_label = pd.DataFrame({X: [log_eta + 0.06], Y: [ref_y - 0.55], LABEL: [f"η = {eta_fit:.0f} hrs\n(63.2%)"]})
df_annot = pd.DataFrame(
    {
        X: [fit_x[0] + 0.1],
        Y: [y_ticks[-2] - 0.1],
        LABEL: [f"β = {slope:.2f}\nη = {eta_fit:.0f} hrs\nR² = {r_value**2:.4f}"],
    }
)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_border=element_blank(),
    panel_grid_major=element_line(color=INK_MUTED, size=0.25),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=10),
    legend_position=[0.8, 0.17],
)

plot = (
    ggplot(obs, aes(x=LOG_TIME, y=WEIBULL_Y, color=STATUS, shape=STATUS))
    # Fitted regression line
    + geom_line(data=df_fit, mapping=aes(x=LOG_TIME, y=WEIBULL_Y), color=INK, size=1.6, alpha=0.90, inherit_aes=False)
    # 63.2% horizontal reference and vertical reference at eta
    + geom_hline(yintercept=ref_y, linetype="dashed", color=INK_MUTED, size=0.6)
    + geom_vline(xintercept=log_eta, linetype="dotted", color=INK_MUTED, size=0.6)
    # Crosshair emphasis at the characteristic life intersection
    + geom_segment(
        data=df_h_seg,
        mapping=aes(x=X, y=Y, xend=XEND, yend=YEND),
        color=COLOR_ETA,
        size=1.8,
        alpha=0.8,
        inherit_aes=False,
    )
    + geom_segment(
        data=df_v_seg,
        mapping=aes(x=X, y=Y, xend=XEND, yend=YEND),
        color=COLOR_ETA,
        size=1.8,
        alpha=0.8,
        inherit_aes=False,
    )
    # Failure / censored points (color + shape redundancy for accessibility)
    + geom_point(size=5, alpha=0.9, stroke=1.0)
    + geom_point(
        data=df_eta_pt,
        mapping=aes(x=X, y=Y),
        color=COLOR_ETA,
        fill=COLOR_ETA,
        size=8,
        shape=18,
        alpha=0.95,
        inherit_aes=False,
    )
    + geom_text(
        data=df_eta_label,
        mapping=aes(x=X, y=Y, label=LABEL),
        size=5,
        color=COLOR_ETA,
        hjust=0,
        fontface="bold",
        inherit_aes=False,
    )
    + geom_text(
        data=df_annot,
        mapping=aes(x=X, y=Y, label=LABEL),
        size=5,
        color=INK_SOFT,
        hjust=0,
        fontface="bold",
        inherit_aes=False,
    )
    + scale_color_manual(name=STATUS, values={"Failure": BRAND, "Censored": COLOR_CENSORED})
    + scale_shape_manual(name=STATUS, values={"Failure": 16, "Censored": 1})
    + scale_x_continuous(breaks=x_ticks, labels=x_labels)
    + scale_y_continuous(breaks=y_ticks, labels=PROB_LABELS)
    + labs(x=TIME, y=PROB, title=TITLE)
    + ggsize(800, 450)
    + anyplot_theme
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
