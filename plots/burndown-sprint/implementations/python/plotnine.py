""" anyplot.ai
burndown-sprint: Agile Sprint Burndown Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import sys


sys.path.pop(0)  # prevent this file (plotnine.py) from shadowing the plotnine library

import os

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
    geom_line,
    geom_rect,
    geom_ribbon,
    geom_step,
    geom_vline,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"

# Constants
TICK_WEEKDAYS = (0, 2, 4)  # label Monday, Wednesday and Friday on the x axis

# Columns: set these to your table's column names
DAY = "Sprint day"  # role: day
REMAINING = "Remaining story points"  # role: remaining
IDEAL = "Ideal burndown"  # role: ideal
SCOPE_CHANGE = "Scope change (story points)"  # role: scope_change
DAY_NO = "Day number"  # role: extra
SERIES = "Series"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sprint.csv", parse_dates=[DAY])
# 10 working days (Jan 8-19 2024) with weekends in between; +8 points added on day 4 (Fri Jan 12)
remaining = [40, 36, 33, 29, 33, 33, 33, 27, 21, 15, 8, 0]
df = pd.DataFrame(
    {
        DAY: pd.date_range("2024-01-08", periods=len(remaining)),
        REMAINING: remaining,
        IDEAL: [round(remaining[0] * (1 - d / (len(remaining) - 1)), 2) for d in range(len(remaining))],
        SCOPE_CHANGE: [0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0],
    }
)

# Plot: reads only df and the constants above
df[DAY_NO] = np.arange(len(df))
top = max(df[REMAINING].max(), df[IDEAL].max())
y_max = top * 1.075

actual_df = df.copy()
actual_df[SERIES] = "Actual Remaining"
ideal_df = df.copy()
ideal_df[SERIES] = "Ideal Burndown"
ideal_df[REMAINING] = df[IDEAL]

# Weekend band: the run of Saturday/Sunday rows, padded half a day each side
weekend = df[df[DAY].dt.day_of_week >= 5][DAY_NO]
weekend_df = pd.DataFrame(
    {"xmin": [weekend.min() - 0.5], "xmax": [weekend.max() + 0.5], "ymin": [-y_max], "ymax": [2 * y_max]}
)

# Scope-change days: where the total scope shifts
scope_df = df[df[SCOPE_CHANGE] != 0]

# Behind/ahead-of-schedule ribbon: follows the step path on a fine grid, one fill per state
BEHIND, AHEAD = "Behind schedule", "Ahead of schedule"
grid = np.linspace(0, len(df) - 1, 600)
actual_grid = df[REMAINING].to_numpy()[np.floor(grid + 1e-9).astype(int).clip(max=len(df) - 1)]
ideal_grid = np.interp(grid, df[DAY_NO], df[IDEAL])
ribbon_df = pd.concat(
    [
        pd.DataFrame(
            {
                DAY_NO: grid,
                "ymin": np.where(state, np.minimum(actual_grid, ideal_grid), ideal_grid),
                "ymax": np.where(state, np.maximum(actual_grid, ideal_grid), ideal_grid),
                SERIES: label,
            }
        )
        for label, state in ((BEHIND, actual_grid > ideal_grid), (AHEAD, actual_grid < ideal_grid))
        if state.any()
    ]
)

ticks = df[df[DAY].dt.day_of_week.isin(TICK_WEEKDAYS)]
x_breaks = ticks[DAY_NO].tolist()
x_labels = ticks[DAY].dt.strftime("%b %-d\n(%a)").tolist()

ACTUAL_COLOR = IMPRINT_PALETTE[0]  # #009E73 — Imprint position 1, always first series
IDEAL_COLOR = INK_SOFT  # theme-adaptive muted reference line

title = "burndown-sprint · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    # Weekend shading band — drawn first, behind all data layers
    + geom_rect(
        data=weekend_df, mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"), fill=INK_MUTED, alpha=0.15
    )
    # Behind/ahead-of-schedule ribbon: translucent fill between the step path and the ideal line
    + geom_ribbon(data=ribbon_df, mapping=aes(x=DAY_NO, ymin="ymin", ymax="ymax", fill=SERIES), alpha=0.3)
    # Ideal burndown: straight dashed reference from total scope to 0
    + geom_line(data=ideal_df, mapping=aes(x=DAY_NO, y=REMAINING, color=SERIES), linetype="dashed", size=0.9)
    # Actual burndown: step series (work completed in discrete chunks)
    + geom_step(data=actual_df, mapping=aes(x=DAY_NO, y=REMAINING, color=SERIES), size=1.4)
    # Scope change marker: amber dotted vline on each day the total scope shifts
    + geom_vline(xintercept=scope_df[DAY_NO].tolist(), linetype="dotted", color=ANYPLOT_AMBER, size=0.8)
    # Weekend label inside the shaded band
    + annotate(
        "text",
        x=(weekend.min() + weekend.max()) / 2,
        y=top * 0.9,
        label="Weekend",
        color=INK_MUTED,
        size=8,
        ha="center",
        va="center",
    )
    # Color scale for legend
    + scale_color_manual(
        values={"Actual Remaining": ACTUAL_COLOR, "Ideal Burndown": IDEAL_COLOR},
        breaks=["Actual Remaining", "Ideal Burndown"],
        name="",
    )
    + scale_fill_manual(
        values={BEHIND: ANYPLOT_AMBER, AHEAD: IMPRINT_PALETTE[2]}, breaks=ribbon_df[SERIES].unique().tolist(), name=""
    )
    + scale_x_continuous(breaks=x_breaks, labels=x_labels)
    # Clip view so the weekend rect stays within the axes
    + coord_cartesian(xlim=(-0.5, len(df) - 0.5), ylim=(0, y_max))
    + labs(x=DAY, y=REMAINING, title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.4),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=12),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_blank(),
        legend_position="bottom",
    )
)

# Scope change label (placed left of each marker, above the data)
for _, row in scope_df.iterrows():
    plot = plot + annotate(
        "text",
        x=row[DAY_NO] - 0.2,
        y=top + 0.5,
        label=f"Scope\n+{row[SCOPE_CHANGE]:g} pts",
        color=INK_SOFT,
        size=9,
        ha="right",
        va="top",
    )

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
