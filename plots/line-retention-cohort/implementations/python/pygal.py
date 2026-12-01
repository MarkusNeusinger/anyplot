"""anyplot.ai
line-retention-cohort: User Retention Curve by Cohort
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Script filename shadows the installed `pygal` package when run as `python pygal.py`;
# dropping the script directory from sys.path lets the real package resolve.
sys.path.pop(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — canonical order, position 1 = brand green
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
# 5 cohort series use positions 1-5; threshold reference line gets muted neutral
SERIES_COLORS = IMPRINT_PALETTE[:5] + (INK_MUTED,)

# Style — theme-adaptive Imprint palette tokens
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=SERIES_COLORS,
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    opacity=".95",
    opacity_hover="1",
    stroke_width=3,
    font_family="'Segoe UI', 'Helvetica Neue', Arial, sans-serif",
    title_font_family="'Segoe UI', 'Helvetica Neue', Arial, sans-serif",
    legend_font_family="'Segoe UI', 'Helvetica Neue', Arial, sans-serif",
    label_font_family="'Segoe UI', 'Helvetica Neue', Arial, sans-serif",
    major_label_font_family="'Segoe UI', 'Helvetica Neue', Arial, sans-serif",
    value_font_family="'Segoe UI', 'Helvetica Neue', Arial, sans-serif",
)

# Constants
RETENTION_TARGET = 20.0  # benchmark retention (%) for the dashed reference line

# Column constants
WEEK = "Weeks Since Signup"  # role: time_period
RETENTION = "Retained Users (%)"  # role: retention_rate
COHORT = "Cohort"  # role: cohort
COHORT_SIZE = "Cohort size"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)
decay_rates = {"Jan 2025": 0.18, "Feb 2025": 0.16, "Mar 2025": 0.14, "Apr 2025": 0.12, "May 2025": 0.11}
sizes = {"Jan 2025": 1245, "Feb 2025": 1102, "Mar 2025": 1380, "Apr 2025": 1467, "May 2025": 1590}
rows = []
for name, decay in decay_rates.items():
    level = 100.0
    rows.append((name, sizes[name], 0, level))
    for week in range(1, 13):
        noise = np.random.normal(0, 1.5)
        drop = level * decay * (1 / (1 + 0.1 * week)) + noise
        level = max(round(level - max(drop, 0.5), 1), 5.0)
        rows.append((name, sizes[name], week, level))
df = pd.DataFrame(rows, columns=[COHORT, COHORT_SIZE, WEEK, RETENTION])

# Plot
# Title — 51 chars, within 67-char baseline so no font scaling needed
title = "line-retention-cohort · python · pygal · anyplot.ai"

chart = pygal.Line(
    width=3200,
    height=1800,
    title=title,
    x_title=WEEK,
    y_title=RETENTION,
    style=custom_style,
    show_dots=True,
    dots_size=6,
    stroke_style={"width": 4},
    show_y_guides=True,
    show_x_guides=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=28,
    truncate_legend=-1,
    range=(0, 102),
    x_label_rotation=0,
    value_formatter=lambda x: f"{x:.0f}%" if x is not None else "",
    tooltip_fancy_mode=True,
    tooltip_border_radius=8,
    interpolate="cubic",
    show_minor_x_labels=False,
    y_labels=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100],
    margin_top=50,
    margin_bottom=50,
    margin_left=30,
    margin_right=30,
    spacing=25,
    print_values=False,
    dynamic_print_values=True,
    no_data_text="No data available",
)

table = df.pivot_table(index=WEEK, columns=COHORT, values=RETENTION, sort=False)
cohort_sizes = df.groupby(COHORT, sort=False)[COHORT_SIZE].first()
weeks = table.index.tolist()
chart.x_labels = [str(w) for w in weeks]
chart.x_labels_major = ["0", "3", "6", "9", "12"]

# Add cohorts: oldest=thinnest/smaller dots, newest=thickest/larger for visual emphasis
n_cohorts = len(table.columns)
stroke_widths = np.linspace(4, 8.5, n_cohorts).round(1)
dot_sizes = np.linspace(5, 10, n_cohorts).round(1)

for i, cohort in enumerate(table.columns):
    size = cohort_sizes[cohort]
    chart.add(
        f"{cohort} (n={size:,.0f})",
        [
            {"value": v, "label": f"Week {w}: {v:.1f}% retained ({size * v / 100:,.0f} users)"} if v == v else None
            for w, v in zip(weeks, table[cohort].tolist(), strict=True)
        ],
        stroke_style={"width": float(stroke_widths[i]), "linecap": "round", "linejoin": "round"},
        dots_size=float(dot_sizes[i]),
        allow_interruptions=False,
    )

# Reference threshold at 20% retention (gets muted neutral — 6th color in SERIES_COLORS)
# Dash-dot pattern "28, 8, 4, 8" is visually distinct from pygal's Y-guide dashes in light mode
chart.add(
    f"─ {RETENTION_TARGET:.0f}% Retention Threshold",
    [{"value": RETENTION_TARGET, "label": f"Target: {RETENTION_TARGET:.0f}% retention benchmark"}] * len(weeks),
    stroke_style={"width": 5.5, "dasharray": "28, 8, 4, 8", "linecap": "round"},
    show_dots=False,
    dots_size=0,
    allow_interruptions=False,
)

# Save PNG and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
