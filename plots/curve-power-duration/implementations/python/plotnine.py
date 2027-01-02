""" anyplot.ai
curve-power-duration: Mean-Maximal Power Duration Curve
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os
import sys


sys.path = [p for p in sys.path if os.path.abspath(p) != os.getcwd()]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_line,
    geom_vline,
    ggplot,
    labs,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_log10,
    theme,
)
from scipy.interpolate import PchipInterpolator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — position 1 always first series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
REFERENCE_S = [5, 60, 300, 1200]  # sprint, 1 min, 5 min, 20 min (FTP proxy) markers
REFERENCE_LABELS = ["5 s", "1 min", "5 min", "20 min\n(FTP proxy)"]
TICK_NAMES = {1: "1 s", 5: "5 s", 30: "30 s", 60: "1 min", 300: "5 min", 1200: "20 min", 3600: "1 h", 18000: "5 h"}
MODEL_FROM_S = 50  # the hyperbolic CP model is drawn from just before 1 min

# Columns: set these to your table's column names
DURATION = "Duration"  # role: duration_s
POWER = "Mean-maximal power"  # role: power_w
MODEL = "CP model (P = CP + W′/t)"  # role: model_power_w

# Data: replace this block with your own table, for example df = pd.read_csv("mmp.csv")
# Well-trained cyclist: CP 280 W (aerobic asymptote), W′ 20 kJ (anaerobic work capacity)
np.random.seed(42)
cp_watts = 280
w_prime = 20000
anchor_dur = np.array([1, 5, 15, 30, 60, 120, 180, 300, 600, 1200, 3600, 7200, 18000])
anchor_pwr = np.array([1060, 890, 770, 680, 550, 434, 387, 345, 316, 298, 287, 283, 278])
durations = np.logspace(0, np.log10(18000), 50)
empirical_power = PchipInterpolator(np.log10(anchor_dur), anchor_pwr)(np.log10(durations))
noise_scale = np.where(durations < 120, 0.025, 0.012)
empirical_power = empirical_power + np.random.normal(0, empirical_power * noise_scale)
# Mean-maximal power is the best effort at each duration, so it never rises
empirical_power = np.minimum.accumulate(empirical_power)
df = pd.DataFrame(
    {
        DURATION: durations,
        POWER: empirical_power,
        MODEL: np.where(durations >= MODEL_FROM_S, cp_watts + w_prime / durations, np.nan),
    }
)

# Plot: reads only df and the constants above
# Critical power is the intercept of the model against 1/t
fitted = df.dropna(subset=[DURATION, MODEL])
cp = np.polyfit(1 / fitted[DURATION], fitted[MODEL], 1)[1] if len(fitted) > 1 else df[POWER].min()
top = df[POWER].max()
bottom = df[[POWER, MODEL]].min().min()
long_df = df.melt(id_vars=DURATION, value_vars=[POWER, MODEL], var_name="series", value_name="power_w").dropna()
series = [POWER, MODEL]

title = "curve-power-duration · python · plotnine · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))

anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    plot_title=element_text(color=INK, size=title_fontsize, weight="medium"),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_blank(),
    legend_key=element_rect(fill=ELEVATED_BG),
    legend_position="top",
    legend_direction="horizontal",
)

plot = (
    ggplot(long_df, aes(DURATION, "power_w", color="series", linetype="series"))
    + geom_line(data=long_df[long_df["series"] == POWER], size=1.6)
    + geom_line(data=long_df[long_df["series"] == MODEL], size=0.9)
    + geom_vline(xintercept=REFERENCE_S, color=INK_MUTED, linetype="dotted", size=0.5)
    + geom_hline(yintercept=cp, color=INK_MUTED, linetype="dotted", size=0.4)
    + annotate(
        "text",
        x=[d * 1.06 for d in REFERENCE_S],
        y=top * 0.95,
        label=REFERENCE_LABELS,
        color=INK_SOFT,
        size=8,
        ha="left",
    )
    + annotate(
        "text",
        x=df[DURATION].min() * 1.5,
        y=cp + top * 0.02,
        label=f"CP = {cp:.0f} W",
        color=INK_SOFT,
        size=8,
        ha="left",
    )
    + scale_x_log10(breaks=list(TICK_NAMES), labels=lambda ticks: [TICK_NAMES.get(round(t), f"{t:g}") for t in ticks])
    + scale_color_manual(values=IMPRINT_PALETTE, limits=series, name="")
    + scale_linetype_manual(values=["solid", "dashed"], limits=series, name="")
    + labs(x=DURATION, y="Power (W)", title=title)
    + coord_cartesian(ylim=(bottom * 0.8, top * 1.07))
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
