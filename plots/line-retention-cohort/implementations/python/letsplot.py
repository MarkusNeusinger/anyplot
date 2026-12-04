""" anyplot.ai
line-retention-cohort: User Retention Curve by Cohort
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Constants
TARGET = 20  # dashed retention benchmark the spec allows
MIN_GAP = 5.0  # smallest vertical gap between endpoint labels, in retention points

# Columns: set these to your table's column names
WEEK = "Weeks Since Signup"  # role: time_period
RETENTION = "Retained Users (%)"  # role: retention_rate
COHORT = "Cohort"  # role: cohort
COHORT_SIZE = "Cohort size"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
# (monthly signup cohorts tracked weekly for 12 weeks)
np.random.seed(42)
weeks = np.arange(0, 13)
sample = {
    "Jan 2025": (1245, 0.18),
    "Feb 2025": (1102, 0.16),
    "Mar 2025": (1380, 0.14),
    "Apr 2025": (1510, 0.12),
    "May 2025": (1425, 0.10),
}
rows = []
for name, (size, decay) in sample.items():
    retention = 100 * np.exp(-decay * weeks)
    noise = np.random.normal(0, 1.5, len(weeks))
    noise[0] = 0
    retention = np.clip(retention + noise, 0, 100)
    retention[0] = 100.0
    for w, r in zip(weeks, retention, strict=False):
        rows.append({WEEK: w, RETENTION: r, COHORT: f"{name} (n={size:,})", COHORT_SIZE: size})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
cohorts = df[COHORT].unique()
line_widths = np.linspace(1.0, 3.0, len(cohorts))  # older cohorts thinner, newer bolder
week_max = df[WEEK].max()

# Endpoint labels at the last week, pushed apart so they do not crowd
endpoints = df[df[WEEK] == week_max].sort_values(RETENTION).reset_index(drop=True)
endpoints["label"] = endpoints[RETENTION].map(lambda x: f"{x:.0f}%")
for i in range(1, len(endpoints)):
    if endpoints.loc[i, RETENTION] - endpoints.loc[i - 1, RETENTION] < MIN_GAP:
        endpoints.loc[i, RETENTION] = endpoints.loc[i - 1, RETENTION] + MIN_GAP

target_label = pd.DataFrame({WEEK: [df[WEEK].min() + 0.2], RETENTION: [TARGET], "label": [f"{TARGET}% target"]})

# The reference line goes first so the curves draw over it
plot = ggplot() + geom_hline(yintercept=TARGET, linetype="dashed", color=INK_MUTED, size=0.7)

for cohort_label, width in zip(cohorts, line_widths, strict=True):
    plot = plot + geom_line(
        aes(x=WEEK, y=RETENTION, color=COHORT),
        data=df[df[COHORT] == cohort_label],
        size=width,
        alpha=0.9,
        tooltips=layer_tooltips()
        .line(f"@{{{COHORT}}}")
        .line(f"Week @{{{WEEK}}}")
        .line(f"Retention @{{{RETENTION}}}{{.1f}}%"),
    )

plot = (
    plot
    + geom_point(aes(x=WEEK, y=RETENTION, color=COHORT), data=df, size=2.5, alpha=0.85)
    + geom_text(aes(x=WEEK, y=RETENTION, label="label", color=COHORT), data=endpoints, size=4, nudge_x=0.55, hjust=0)
    + geom_text(
        aes(x=WEEK, y=RETENTION, label="label"), data=target_label, size=4.5, color=INK_MUTED, hjust=0, vjust=-1.2
    )
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(breaks=list(range(0, int(week_max) + 1, 2)), limits=[0, week_max * 1.14])
    + scale_y_continuous(breaks=list(range(0, 101, 20)), limits=[0, df[RETENTION].max() * 1.05])
    + labs(title="line-retention-cohort · python · letsplot · anyplot.ai", x=WEEK, y=RETENTION)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, hjust=0.5, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_blank(),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
        panel_grid_major=element_line(color=GRID_COLOR, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT),
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
