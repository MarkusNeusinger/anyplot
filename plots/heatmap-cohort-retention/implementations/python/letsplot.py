""" anyplot.ai
heatmap-cohort-retention: Cohort Retention Heatmap
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ANYPLOT_AMBER = "#DDCC77"  # caution accent (outside the categorical pool)

# Imprint sequential ramp for fields (cells that fill the plot), low -> high, per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
COHORT = "Signup cohort"  # role: cohort
PERIOD = "Months since signup"  # role: period
RETENTION = "Retention (%)"  # role: retention_rate
COHORT_SIZE = "Cohort size (users)"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)
cohort_names = [f"{m} 2024" for m in ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"]]
n_periods = 10
cohort_sizes = np.random.randint(800, 2500, len(cohort_names))

# Distinct per-cohort profiles for visible variation across rows
cohort_profiles = [
    np.array([100.0, 68, 55, 48, 43, 39, 36, 34, 32, 31]),  # Jan - strong
    np.array([100.0, 58, 42, 34, 29, 25, 22, 20, 19, 18]),  # Feb - weak
    np.array([100.0, 72, 60, 52, 46, 42, 39, 37, 35, 34]),  # Mar - best
    np.array([100.0, 55, 38, 30, 25, 22, 20, 18, 17, 16]),  # Apr - poor
    np.array([100.0, 65, 50, 42, 37, 33, 30, 28, 26, 25]),  # May - average
    np.array([100.0, 60, 45, 36, 31, 27, 24, 22, 21, 20]),  # Jun - below avg
    np.array([100.0, 70, 56, 47, 41, 37, 34, 32, 30, 29]),  # Jul - improving
    np.array([100.0, 50, 35, 27, 23, 20, 18, 16, 15, 14]),  # Aug - worst
    np.array([100.0, 66, 52, 44, 38, 34, 31, 29, 27, 26]),  # Sep - recovery
    np.array([100.0, 63, 48, 40, 35, 31, 28, 26, 24, 23]),  # Oct - steady
]

# Triangular retention table: earlier cohorts have more observed periods
rows = []
for i, name in enumerate(cohort_names):
    prev_retention = 100.0
    for j in range(n_periods - i):
        if j == 0:
            retention = 100.0
        else:
            noise = np.random.uniform(-1.5, 1.5)
            retention = min(np.clip(cohort_profiles[i][j] + noise, 5, 100), prev_retention - 0.5)
        prev_retention = retention
        rows.append({COHORT: name, COHORT_SIZE: int(cohort_sizes[i]), PERIOD: j, RETENTION: round(float(retention), 1)})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
# Cohort labels carry the size; newest cohort at the top, month labels in numeric order
cohorts = list(dict.fromkeys(df[COHORT]))
sizes = df.groupby(COHORT, sort=False)[COHORT_SIZE].first()
cohort_order = [f"{c} (n={sizes[c]:,})" for c in cohorts]
periods = sorted(df[PERIOD].unique())
period_order = [f"Month {p}" for p in periods]

plot_df = df.copy()
plot_df["cohort_label"] = pd.Categorical(
    [f"{c} (n={sizes[c]:,})" for c in plot_df[COHORT]], categories=cohort_order[::-1], ordered=True
)
plot_df["period_label"] = pd.Categorical([f"Month {p}" for p in plot_df[PERIOD]], categories=period_order, ordered=True)
plot_df["label"] = plot_df[RETENTION].map(lambda v: f"{v:.0f}%")

# Cell text takes the ink that reads on the cell's own ramp color
RETENTION_MAX = 100.0  # retention is a percentage


def rel_luminance(hexcolor):
    """WCAG relative luminance of a #RRGGBB color."""
    r, g, b = (int(hexcolor[i : i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def text_on(value):
    """Dark or light ink, whichever has the higher WCAG contrast on the cell's ramp color."""
    fill = ramp_color(SEQ_FIELDS, value / RETENTION_MAX)
    if fill == "none":
        return INK
    lum = rel_luminance(fill)
    contrast_dark = (lum + 0.05) / (rel_luminance("#1A1A17") + 0.05)
    contrast_light = (rel_luminance("#F0EFE8") + 0.05) / (lum + 0.05)
    return "#1A1A17" if contrast_dark >= contrast_light else "#F0EFE8"


plot_df["text_color"] = plot_df[RETENTION].map(text_on)

# Highlight the period right after the largest average drop in retention (month 1 churn)
mean_by_period = df.groupby(PERIOD)[RETENTION].mean().sort_index()
drop_period = mean_by_period.diff().idxmin() if len(mean_by_period) > 1 else None
plot_drop = plot_df[plot_df[PERIOD] == drop_period]

tile_tooltips = layer_tooltips().line("@cohort_label").line("@period_label | Retention: @label").min_width(220)

# Title: square canvas (600px base) is narrower than landscape (800px), so scale the 16px baseline
title = "heatmap-cohort-retention · python · letsplot · anyplot.ai"
ratio = 67 / len(title) if len(title) > 67 else 1.0
title_fontsize = max(round(16 * ratio * (600 / 800)), 11)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid=element_blank(),
    axis_ticks=element_blank(),
    axis_line=element_blank(),
    plot_title=element_text(size=title_fontsize, color=INK, face="bold"),
    plot_subtitle=element_text(size=10, color=INK_MUTED, face="italic"),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_title=element_text(size=12, color=INK, face="bold"),
)

plot = (
    ggplot(plot_df, aes(x="period_label", y="cohort_label", fill=RETENTION))
    + geom_tile(tooltips=tile_tooltips, color=PAGE_BG, size=0.3, width=0.98, height=0.98)
    # Amber borders mark the period of the largest churn across all cohorts
    + geom_tile(
        aes(x="period_label", y="cohort_label"),
        data=plot_drop,
        fill="rgba(0,0,0,0)",
        color=ANYPLOT_AMBER,
        size=2.8,
        width=0.98,
        height=0.98,
        tooltips="none",
    )
    + geom_text(aes(x="period_label", y="cohort_label", label="label", color="text_color"), size=5, fontface="bold")
    + scale_color_identity()
    + scale_fill_gradientn(
        colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)],
        limits=[0, max(RETENTION_MAX, df[RETENTION].max())],
        name=RETENTION,
        breaks=[0, 25, 50, 75, 100],
        labels=["0%", "25%", "50%", "75%", "100%"],
    )
    + labs(
        x=PERIOD,
        y=COHORT,
        title=title,
        subtitle=f"Largest average retention drop highlighted: Month {drop_period}, across all cohorts",
    )
    + theme_minimal()
    + anyplot_theme
    + ggsize(600, 600)
)

# Save: square canvas, ggsize(600, 600) x scale 4 = 2400 x 2400 px
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
