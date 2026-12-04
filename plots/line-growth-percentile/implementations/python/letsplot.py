""" anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-04
"""
# ruff: noqa: F405

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403, F405


LetsPlot.setup_html()

# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BLUE = IMPRINT_PALETTE[2]  # boys convention: extreme bands and the median
CYAN = IMPRINT_PALETTE[5]  # boys convention: inner bands
PATIENT_COLOR = IMPRINT_PALETTE[4]  # matte red: growth faltering

# Constants
LABEL_PAD = 0.1  # share of the age span reserved right of the curves for the P3-P97 labels

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
WEIGHT = "Weight (kg)"  # role: measurement
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
P3, P10, P25, P50, P75, P90, P97 = PERCENTILES
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_WEIGHT = "Patient weight (kg)"  # role: patient_value
PERCENTILE_LABEL = "Percentile"  # role: extra

# Data: replace this block with your own table, one row per age, the patient's columns empty between visits
# WHO-approximated boys weight-for-age, 0-36 months, sampled every half month
knot_age = np.array([0, 1, 2, 3, 4, 5, 6, 9, 12, 18, 24, 30, 36])
knot_median = np.array([3.3, 4.5, 5.6, 6.4, 7.0, 7.5, 7.9, 8.9, 9.6, 10.9, 12.2, 13.3, 14.3])
growth_fit = np.polyfit(np.log1p(knot_age), knot_median, 4)
age_grid = np.arange(0, 36.5, 0.5)
median = np.polyval(growth_fit, np.log1p(age_grid))
spread = 0.4 + 0.18 * np.sqrt(age_grid)  # standard deviation widens with age
z_scores = [-1.88, -1.28, -0.67, 0.0, 0.67, 1.28, 1.88]
df = pd.DataFrame({AGE: age_grid})
for name, z in zip(PERCENTILES, z_scores, strict=True):
    df[name] = median + z * spread
# Patient: growth faltering below P3 at 9-18 months, then catch-up toward P50
visit_age = [0, 1, 2, 4, 6, 9, 12, 15, 18, 24, 30, 36]
visit_weight = [3.5, 4.5, 5.4, 6.4, 7.0, 7.4, 7.6, 7.9, 8.4, 10.8, 13.0, 14.3]
visit_rows = df[AGE].isin(visit_age)
df[PATIENT_AGE] = df[AGE].where(visit_rows)
df[PATIENT_WEIGHT] = pd.Series(visit_weight, index=df.index[df[AGE].isin(visit_age)])

# Plot: reads only df and the constants above
visits = df.dropna(subset=[PATIENT_WEIGHT]).round(1)  # one decimal in the tooltip
last = df.iloc[-1]
age_span = df[AGE].max() - df[AGE].min()
labels = pd.DataFrame(
    {
        AGE: [df[AGE].max() + 0.015 * age_span] * len(PERCENTILES),
        WEIGHT: [last[name] for name in PERCENTILES],
        PERCENTILE_LABEL: PERCENTILES,
    }
)
# Patient label sits under the visit that lies closest to (or furthest below) the P3 curve
gap = visits[PATIENT_WEIGHT] - visits[P3]
low = visits.loc[gap.idxmin()]
patient_label = pd.DataFrame({AGE: [low[AGE]], WEIGHT: [low[PATIENT_WEIGHT] - 0.04 * df[P97].max()]})

# Native tooltip for each visit: the patient's value beside the reference quartiles
patient_tooltips = (
    layer_tooltips()
    .title("Patient visit")
    .line(f"Age|@{{{PATIENT_AGE}}} months")
    .line(f"Weight|@{{{PATIENT_WEIGHT}}} kg")
    .line(f"P50 ref|@{P50} kg")
    .line(f"P25–P75|@{P25} – @{P75} kg")
)

# Bands from the extremes to the median: (lower, upper, colour, opacity) darker outside, lighter inside
bands = [
    (P3, P10, BLUE, 0.42),
    (P90, P97, BLUE, 0.42),
    (P10, P25, CYAN, 0.30),
    (P75, P90, CYAN, 0.30),
    (P25, P75, CYAN, 0.12),
]
lines = [(P3, BLUE, 0.9), (P10, CYAN, 0.8), (P25, CYAN, 0.7), (P75, CYAN, 0.7), (P90, CYAN, 0.8), (P97, BLUE, 0.9)]

plot = ggplot(df)
for lower, upper, color, alpha in bands:
    plot += geom_ribbon(aes(x=AGE, ymin=lower, ymax=upper), fill=color, alpha=alpha, tooltips="none")
for name, color, size in lines:
    plot += geom_line(aes(x=AGE, y=name), color=color, size=size, alpha=0.75, tooltips="none")
plot = (
    plot
    + geom_line(aes(x=AGE, y=P50), color=BLUE, size=1.8, tooltips="none")
    # Patient trajectory in matte red with ring markers
    + geom_line(aes(x=PATIENT_AGE, y=PATIENT_WEIGHT), data=visits, color=PATIENT_COLOR, size=1.4, tooltips="none")
    + geom_point(
        aes(x=PATIENT_AGE, y=PATIENT_WEIGHT),
        data=visits,
        color=PATIENT_COLOR,
        fill=PAGE_BG,
        shape=21,
        size=3.0,
        stroke=1.5,
        tooltips=patient_tooltips,
    )
    + geom_text(
        aes(x=AGE, y=WEIGHT),
        data=patient_label,
        label="Patient",
        size=5,
        color=PATIENT_COLOR,
        fontface="bold",
        tooltips="none",
    )
    # Right-margin percentile labels
    + geom_text(
        aes(x=AGE, y=WEIGHT, label=PERCENTILE_LABEL), data=labels, size=5, color=INK_MUTED, hjust=0, tooltips="none"
    )
    + scale_x_continuous(
        breaks=list(np.arange(df[AGE].min(), df[AGE].max() + 1, 6)),
        limits=[df[AGE].min(), df[AGE].max() * (1 + LABEL_PAD)],
        format="{d}",
    )
    + scale_y_continuous(format=".1f")
    + coord_cartesian(ylim=[df[P3].min() * 0.6, df[P97].max() * 1.1])
    + labs(title="Boys Weight-for-Age · line-growth-percentile · python · letsplot · anyplot.ai", x=AGE, y=WEIGHT)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.4),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.4),
        legend_position="none",
        plot_margin=[20, 20, 15, 15],
    )
    + ggsize(800, 450)
)

# Save both PNG and HTML (interactive)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
