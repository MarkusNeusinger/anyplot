"""anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Boys convention: blue tones (Imprint blue, cyan); patient in matte red, the semantic anchor for clinical concern
BLUE = IMPRINT_PALETTE[2]
CYAN = IMPRINT_PALETTE[5]
PATIENT_COLOR = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
AGE_MONTHS = "Age (months)"  # role: age_months
MEASUREMENT = "Weight (kg)"  # role: measurement
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_VALUE = "Patient weight (kg)"  # role: patient_value

# Data: WHO-approximated weight-for-age for boys 0-36 months, one row per age;
# replace this block with your own table, for example df = pd.read_csv("growth.csv")
age = np.arange(0, 37, 1)
median = 3.3 + 3.8 * np.log1p(age * 0.6)  # smooth log-growth approximating the WHO median for boys
spread = 0.25 + 0.03 * age  # SD widens with age (heteroscedastic)
visit_ages = [0, 1, 2, 4, 6, 9, 12, 15, 18, 24, 30, 36]
visit_weights = [
    3.5,
    4.6,
    5.8,
    7.2,
    8.1,
    9.0,
    9.6,
    10.1,
    10.8,
    12.4,
    14.0,
    15.2,
]  # faltering at 9-18 months, then catch-up
patient_weight = dict(zip(visit_ages, visit_weights, strict=True))
df = pd.DataFrame(
    {
        AGE_MONTHS: age,
        **{
            name: median + z * spread
            for name, z in zip(PERCENTILES, [-1.88, -1.28, -0.67, 0.0, 0.67, 1.28, 1.88], strict=True)
        },
        PATIENT_AGE: [a if a in patient_weight else np.nan for a in age],
        PATIENT_VALUE: [patient_weight.get(a, np.nan) for a in age],
    }
)

# Plot: reads only df and the constants above
P3, P10, P25, P50, P75, P90, P97 = PERCENTILES
patient = df.dropna(subset=[PATIENT_VALUE]).round({P25: 1, P50: 1, P75: 1})
last_age = df[AGE_MONTHS].max()
labels = pd.DataFrame(
    {AGE_MONTHS: last_age + 0.5, MEASUREMENT: df[PERCENTILES].iloc[-1].to_numpy(), "label": PERCENTILES}
)

low, high = df[P3].min(), max(df[P97].max(), df[PATIENT_VALUE].max())
pad = high - low

title = "Boys Weight-for-Age · line-growth-percentile · python · letsplot · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16

patient_tooltips = (
    layer_tooltips()
    .title("Patient Visit")
    .line(f"Age|@{{{AGE_MONTHS}}} months")
    .line(f"Weight|@{{{PATIENT_VALUE}}} kg")
    .line(f"P50 ref|@{{{P50}}} kg")
    .line(f"P25–P75|@{{{P25}}} – @{{{P75}}} kg")
)

# Percentile bands: darker at the extremes, lighter near the median
bands = [
    (P3, P10, BLUE, 0.35),
    (P90, P97, BLUE, 0.35),
    (P10, P25, CYAN, 0.30),
    (P75, P90, CYAN, 0.30),
    (P25, P75, CYAN, 0.28),
]
# Boundary lines per percentile: (color, size, alpha), the median emphasized
lines = {
    P3: (BLUE, 0.9, 0.75),
    P10: (CYAN, 0.8, 0.70),
    P25: (CYAN, 0.7, 0.70),
    P50: (BLUE, 1.8, 1.0),
    P75: (CYAN, 0.7, 0.70),
    P90: (CYAN, 0.8, 0.70),
    P97: (BLUE, 0.9, 0.75),
}

plot = ggplot(df)
for lower, upper, color, alpha in bands:
    plot += geom_ribbon(aes(x=AGE_MONTHS, ymin=lower, ymax=upper), fill=color, alpha=alpha, tooltips="none")
for column, (color, size, alpha) in lines.items():
    plot += geom_line(aes(x=AGE_MONTHS, y=column), color=color, size=size, alpha=alpha, tooltips="none")

plot = (
    plot
    # Patient trajectory
    + geom_line(aes(x=AGE_MONTHS, y=PATIENT_VALUE), data=patient, color=PATIENT_COLOR, size=1.4, tooltips="none")
    + geom_point(
        aes(x=AGE_MONTHS, y=PATIENT_VALUE),
        data=patient,
        color=PATIENT_COLOR,
        fill="white",
        shape=21,
        size=3.0,
        stroke=1.5,
        tooltips=patient_tooltips,
    )
    # Right-margin percentile labels
    + geom_text(
        aes(x=AGE_MONTHS, y=MEASUREMENT, label="label"), data=labels, size=5, color=INK_MUTED, hjust=0, tooltips="none"
    )
    + scale_x_continuous(
        breaks=list(np.arange(df[AGE_MONTHS].min(), last_age + 1, 6)),
        limits=[df[AGE_MONTHS].min(), last_age + 4],
        format="{d}",
    )
    + scale_y_continuous(format=".1f")
    + coord_cartesian(ylim=[low - 0.1 * pad, high + 0.03 * pad])
    + labs(title=title, x=AGE_MONTHS, y=MEASUREMENT)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=title_size, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.4),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.4),
        legend_position="none",
        plot_margin=[20, 70, 15, 15],
    )
    + ggsize(800, 450)
)

# Save both PNG and HTML (interactive), theme-suffixed
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
