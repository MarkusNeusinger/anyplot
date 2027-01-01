"""anyplot.ai
heatmap-cohort-retention: Cohort Retention Heatmap
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb
from matplotlib.patches import FancyBboxPatch
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_discrete,
    theme,
    theme_minimal,
)


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = (26 / 255, 26 / 255, 23 / 255, 0.15) if THEME == "light" else (240 / 255, 239 / 255, 232 / 255, 0.15)

# Imprint sequential ramp for fields (cells that fill the plot), low -> high, per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
COHORT = "Cohort"  # role: cohort
PERIOD = "Months since signup"  # role: period
RETENTION = "Retention (%)"  # role: retention_rate
COHORT_SIZE = "Cohort size"  # role: cohort_size
PERIOD_WORD = "Month"  # unit word shared by the x ticks and the callout

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)
cohorts = [
    "Jan 2024",
    "Feb 2024",
    "Mar 2024",
    "Apr 2024",
    "May 2024",
    "Jun 2024",
    "Jul 2024",
    "Aug 2024",
    "Sep 2024",
    "Oct 2024",
]
cohort_sizes = [1200, 1350, 980, 1100, 1450, 1280, 1050, 1380, 1150, 1020]
rows = []
for i, cohort in enumerate(cohorts):
    for period in range(len(cohorts) - i):
        if period == 0:
            retention = 100.0
        else:
            # exponential decay + noise; onboarding improves for later cohorts; Mar 2024 has a churn spike
            retention = 100 * np.exp(-0.22 * period) + np.random.uniform(-3, 3) + i * 2.2 - (14 if i == 2 else 0)
        rows.append(
            {
                COHORT: cohort,
                PERIOD: period,
                RETENTION: round(float(np.clip(retention, 5, 100)), 1),
                COHORT_SIZE: cohort_sizes[i],
            }
        )
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
n_cohorts = df[COHORT].nunique()
periods = np.sort(df[PERIOD].unique())

# Y-axis labels carry the cohort size; reversed order puts the first cohort at the top
sizes = df.groupby(COHORT, sort=False)[COHORT_SIZE].first()
label_order = [f"{c} (n={s:,})" for c, s in sizes.items()]
df["cohort_label"] = pd.Categorical(
    [f"{c} (n={s:,})" for c, s in zip(df[COHORT], df[COHORT_SIZE], strict=True)],
    categories=label_order[::-1],
    ordered=True,
)
df["label"] = df[RETENTION].map(lambda v: f"{v:.0f}%")

# Cell text takes whichever of dark or light ink contrasts more with the cell's fill
ramp = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)


def luminance(hex_color):
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def text_ink(value):
    lum = luminance(to_hex(ramp(value / 100)))
    return "#1A1A17" if (lum + 0.05) / 0.05 > 1.05 / (lum + 0.05) else "#FFFFFF"


df["ink"] = df[RETENTION].map(text_ink)

# Storytelling: the middle period, first cohort vs the latest cohort that reached it
compare_period = periods[len(periods) // 2]
at_period = df[df[PERIOD] == compare_period].reset_index(drop=True)
early_val = at_period[RETENTION].iloc[0]
later_val = at_period[RETENTION].iloc[-1]
improvement = later_val - early_val
per_cohort_pp = improvement / (len(at_period) - 1)
early_name, later_name = at_period[COHORT].iloc[0], at_period[COHORT].iloc[-1]

plot = (
    ggplot(df, aes(x=PERIOD, y="cohort_label", fill=RETENTION))
    + geom_tile(color=PAGE_BG, size=0.8)
    + geom_text(aes(label="label", color="ink"), size=6.5, fontweight="bold")
    + scale_color_identity()
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_FIELDS], values=[p for p, _ in SEQ_FIELDS], limits=(0, 100), name="Retention %"
    )
    + scale_x_continuous(breaks=periods, labels=[f"{PERIOD_WORD} {p:g}" for p in periods])
    + scale_y_discrete(expand=(0.06, 0))
    + labs(
        x="Months Since Signup",
        y="",
        title="heatmap-cohort-retention · python · plotnine · anyplot.ai",
        subtitle="Monthly cohort retention — newer cohorts retain better; Mar 2024 shows a pricing-change churn spike",
    )
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK),
        plot_subtitle=element_text(size=8, ha="center", color=INK_SOFT, style="italic"),
        axis_title_x=element_text(size=10, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT, angle=45, ha="right"),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_rect(color=RULE, fill=None, size=0.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
)

# Render, then drop into the underlying matplotlib Figure/Axes to draw a
# rounded-corner callout in the empty triangle beneath the data. Its box spans
# the free lower-right area, scaled with the number of cohorts.
fig = plot.draw()
ax = fig.axes[0]
box_x0, box_x1 = 0.36 * n_cohorts, n_cohorts - 0.4
box_y0, box_y1 = 0.6, 0.44 * n_cohorts

# The box needs free space beside the cells: the rows it spans must end left of it.
# Row r counted from the bottom (the last cohort is r = 1) ends at x = its last period + 0.5.
last_period = df.groupby(COHORT, sort=False)[PERIOD].max().to_numpy()[::-1]
rows_under_box = [r for r in range(1, n_cohorts + 1) if r + 0.5 > box_y0 and r - 0.5 < box_y1]
has_room = all(last_period[r - 1] + 0.5 < box_x0 for r in rows_under_box)

if has_room and len(at_period) > 1:
    ax.add_patch(
        FancyBboxPatch(
            (box_x0, box_y0),
            box_x1 - box_x0,
            box_y1 - box_y0,
            transform=ax.transData,
            boxstyle="round,pad=0,rounding_size=0.25",
            facecolor=ELEVATED_BG,
            edgecolor=RULE,
            linewidth=1.0,
            zorder=5,
        )
    )
    box_cx = (box_x0 + box_x1) / 2
    ax.text(
        box_cx,
        0.315 * n_cohorts,
        f"{PERIOD_WORD} {compare_period:g} retention\nchanged {improvement:+.0f}pp from\n{early_name} to {later_name}",
        ha="center",
        va="center",
        fontsize=9,
        color=INK,
        fontweight="bold",
        linespacing=1.3,
        zorder=6,
    )
    ax.text(
        box_cx,
        0.145 * n_cohorts,
        f"On average each newer cohort\nholds {per_cohort_pp:+.1f}pp more users at\n{PERIOD_WORD.lower()} {compare_period:g} than the prior one",
        ha="center",
        va="center",
        fontsize=7.5,
        color=INK_SOFT,
        linespacing=1.3,
        zorder=6,
    )

# Save
fig.savefig(f"plot-{THEME}.png", dpi=400)
