"""anyplot.ai
curve-power-duration: Mean-Maximal Power Duration Curve
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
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
    geom_line,
    geom_point,
    geom_text,
    geom_vline,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_log10,
    theme,
)
from scipy.interpolate import PchipInterpolator
from scipy.optimize import curve_fit


LetsPlot.setup_html()

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette (hybrid-v3 canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint theme
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_y=element_line(color=GRID, size=0.3),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    axis_ticks=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_blank(),
    legend_position="bottom",
)

# Constants
MODEL_START = 45  # the dashed model line is drawn from about 45 s
FIT_SHARE = (0.486, 0.72)  # log-duration window of the fit: about 2 to 20 min, where the model holds
REF_DURATIONS = [5, 60, 300, 1200]  # sprint, 1 min, 5 min, 20 min (FTP proxy)
REF_LABELS = ["5 s", "1 min", "5 min", "20 min"]
X_BREAKS = [1, 5, 30, 60, 300, 1200, 3600]  # log-axis ticks with human-readable durations
X_LABELS = ["1s", "5s", "30s", "1min", "5min", "20min", "1h"]
SERIES_MMP = "Measured MMP"
SERIES_MODEL = "CP Model  (P = CP + W′/t)"

# Columns: set these to your table's column names
DURATION = "Duration"  # role: duration_s
POWER = "Mean-Maximal Power (W)"  # role: power_w
MODEL_POWER = "CP model power (W)"  # role: model_power_w
SERIES = "Series"  # role: extra
LABEL = "Label"  # role: extra
LABEL_X = "Label x"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("mmp.csv")
# Synthetic well-trained cyclist: CP about 280 W
np.random.seed(42)

# Realistic MMP anchor points spanning 1 s -> 5 h
anchor_dur = np.array([1, 5, 15, 30, 60, 120, 180, 300, 600, 1200, 3600, 7200, 18000])
anchor_pwr = np.array([1100, 920, 750, 640, 545, 434, 383, 342, 311, 295, 280, 275, 270])

# PCHIP interpolation -> smooth, monotone empirical curve
interp = PchipInterpolator(np.log10(anchor_dur), anchor_pwr)
durations_s = np.logspace(0, np.log10(anchor_dur.max()), 50)
empirical_power = interp(np.log10(durations_s))

# Measurement noise on the sprint efforts only (up to 1 min); the aerobic range stays smooth
noise = np.random.normal(0, 6 * np.exp(-durations_s / 500) + 1.5) * (durations_s <= 60)
empirical_power = empirical_power + noise

# Enforce monotonically non-increasing (core MMP invariant)
empirical_power = np.minimum.accumulate(empirical_power)

df = pd.DataFrame({DURATION: durations_s, POWER: empirical_power})

# Plot
# The model line is the model column where it is valid; the asymptote is its long-duration level
# CP model fitted to the measured points where it is valid: P = CP + W'/t
model_start = min(MODEL_START, df[DURATION].median())
span = df[DURATION].max() / df[DURATION].min()
fit_lo, fit_hi = (df[DURATION].min() * span**share for share in FIT_SHARE)
valid = df[df[DURATION].between(fit_lo, fit_hi)].dropna()
if len(valid) < 3:  # too few rows in the window: fit the upper half instead
    valid = df[df[DURATION] >= df[DURATION].median()].dropna()
(cp, w_prime), _ = curve_fit(lambda t, c, w: c + w / t, valid[DURATION], valid[POWER], p0=[valid[POWER].min(), 1e4])
df[MODEL_POWER] = np.where(df[DURATION] >= model_start, cp + w_prime / df[DURATION], np.nan)

df_empirical = df[[DURATION, POWER]].copy()
df_empirical[SERIES] = SERIES_MMP
df_model_line = df[[DURATION, MODEL_POWER]].dropna().rename(columns={MODEL_POWER: POWER})
df_model_line[SERIES] = SERIES_MODEL
df_lines = pd.concat([df_empirical, df_model_line], ignore_index=True)

# Reference duration labels sit above the data; the CP label beside the asymptote
df_ref = pd.DataFrame({DURATION: REF_DURATIONS, POWER: df[POWER].max() * 1.06, LABEL: REF_LABELS})
df_ref[LABEL_X] = df_ref[DURATION] * 1.06  # labels stand just right of their markers
df_cp_lbl = pd.DataFrame({DURATION: [df[DURATION].max() / 2], POWER: [cp * 1.09], LABEL: [f"CP ≈ {cp:.0f} W"]})

title = "curve-power-duration · python · letsplot · anyplot.ai"

plot = (
    ggplot(df_lines, aes(x=DURATION, y=POWER, color=SERIES, linetype=SERIES))
    # CP horizontal asymptote
    + geom_hline(yintercept=cp, color=INK_MUTED, linetype="dotted", size=0.7, alpha=0.9)
    # Reference duration markers: 5 s, 1 min, 5 min, 20 min
    + geom_vline(
        aes(xintercept=DURATION),
        data=df_ref,
        color=INK_MUTED,
        linetype="dashed",
        size=0.5,
        alpha=0.55,
        inherit_aes=False,
    )
    # Series lines (empirical solid, model dashed — driven by scale_linetype_manual)
    + geom_line(size=1.5)
    # Scatter markers on empirical curve only
    + geom_point(data=df_empirical, size=2.5, alpha=0.85, show_legend=False)
    # Reference duration labels near top
    + geom_text(
        mapping=aes(x=LABEL_X, y=POWER, label=LABEL),
        data=df_ref,
        color=INK_SOFT,
        size=5.5,
        vjust=0,
        hjust="left",
        inherit_aes=False,
    )
    # CP value label beside the asymptote
    + geom_text(
        mapping=aes(x=DURATION, y=POWER, label=LABEL),
        data=df_cp_lbl,
        color=INK_MUTED,
        size=5.5,
        vjust=0,
        hjust=0.5,
        inherit_aes=False,
    )
    # Imprint color mapping: green = empirical, violet (position 2) = fitted model
    + scale_color_manual(name="", values=[IMPRINT_PALETTE[0], IMPRINT_PALETTE[1]], breaks=[SERIES_MMP, SERIES_MODEL])
    + scale_linetype_manual(name="", values=["solid", "dashed"], breaks=[SERIES_MMP, SERIES_MODEL])
    # Log x-axis with human-readable duration labels
    + scale_x_log10(breaks=X_BREAKS, labels=X_LABELS)
    + labs(x=DURATION, y=POWER, title=title)
    + ggsize(800, 450)
    + anyplot_theme
)

# Save PNG (scale=4 → 3200 × 1800 px) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
