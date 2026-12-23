""" anyplot.ai
heatmap-missingness: Missing Data Matrix (Nullity Matrix)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    ggsave,
    ggsize,
    guide_legend,
    guides,
    labs,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_reverse,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the one data color: a present cell

# Constants
PRESENT = "Present"
MISSING = "Missing"
CELL_STATE = "Cell state"
VARIABLE = "Variable"

# Columns: set these to your table's column names
SESSION = "Session"  # role: record
VARIABLES = [
    "Distance (km)",
    "Duration (min)",
    "Avg heart rate (bpm)",
    "Max heart rate (bpm)",
    "Calories (kcal)",
    "Cadence (spm)",
    "Elevation gain (m)",
    "Temperature (°C)",
    "Effort (RPE 1-10)",
    "Shoe",
    "Sleep before (h)",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("training_log.csv")
# An invented running-club training log: 200 sessions, a heart-rate strap that died for 18 of them
np.random.seed(42)
n_sessions = 200
distance = np.round(np.random.gamma(6, 1.6, n_sessions) + 2, 1)
pace = np.random.normal(5.6, 0.5, n_sessions)
avg_hr = np.round(np.random.normal(148, 9, n_sessions))
log = pd.DataFrame(
    {
        SESSION: np.arange(1, n_sessions + 1),
        VARIABLES[0]: distance,
        VARIABLES[1]: np.round(distance * pace, 1),
        VARIABLES[2]: avg_hr,
        VARIABLES[3]: avg_hr + np.round(np.random.uniform(12, 28, n_sessions)),
        VARIABLES[4]: np.round(distance * np.random.normal(68, 5, n_sessions)),
        VARIABLES[5]: np.round(np.random.normal(172, 6, n_sessions)),
        VARIABLES[6]: np.where(np.random.rand(n_sessions) < 0.15, 0, np.round(np.random.gamma(2, 40, n_sessions))),
        VARIABLES[7]: np.round(np.random.normal(12, 7, n_sessions), 1),
        VARIABLES[8]: np.random.randint(2, 10, n_sessions),
        VARIABLES[9]: np.random.choice(["Road trainer", "Racing flat", "Trail shoe"], n_sessions),
        VARIABLES[10]: np.round(np.random.normal(7.2, 0.8, n_sessions), 1),
    }
)
log[VARIABLES[8]] = log[VARIABLES[8]].astype("Int64")
gap_share = {
    VARIABLES[1]: 0.02,
    VARIABLES[2]: 0.03,
    VARIABLES[3]: 0.03,
    VARIABLES[4]: 0.04,
    VARIABLES[5]: 0.06,
    VARIABLES[6]: 0.05,
    VARIABLES[7]: 0.10,
    VARIABLES[8]: 0.22,
    VARIABLES[9]: 0.08,
    VARIABLES[10]: 0.15,
}
for column, share in gap_share.items():
    log.loc[np.random.rand(n_sessions) < share, column] = None
log.loc[118:135, VARIABLES[2:6]] = None  # strap battery dead: heart rate, calories and cadence lost together
df = log

# Plot: reads only df and the constants above
present = df[VARIABLES].notna()
cells = pd.concat([df[[SESSION]], present], axis=1).melt(id_vars=SESSION, var_name=VARIABLE, value_name=CELL_STATE)
cells[CELL_STATE] = np.where(cells[CELL_STATE], PRESENT, MISSING)

records = np.sort(df[SESSION].dropna().unique())
row_height = float(np.min(np.diff(records))) if len(records) > 1 else 1.0
span = records[-1] - records[0] + row_height
top_edge = records[0] - row_height / 2

share_present = present.mean() * 100
shares = pd.DataFrame(
    {
        VARIABLE: VARIABLES,
        "label": [f"{np.floor(value):.0f}%" for value in share_present],  # floor: only a complete column reads 100%
        "y": top_edge - span * 0.03,
    }
)
frames = pd.DataFrame({VARIABLE: VARIABLES, "y": top_edge + span / 2})

title = "Club Training Log · heatmap-missingness · python · letsplot · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    + geom_tile(
        aes(x=VARIABLE, y=SESSION, fill=CELL_STATE), data=cells, width=0.82, height=row_height, size=0, tooltips="none"
    )
    + geom_tile(
        aes(x=VARIABLE, y="y"),
        data=frames,
        width=0.82,
        height=span,
        fill="rgba(0,0,0,0)",
        color=INK_SOFT,
        size=0.4,
        tooltips="none",
    )
    + geom_text(aes(x=VARIABLE, y="y", label="label"), data=shares, size=5.5, color=INK, fontface="bold")
    + scale_fill_manual(values={PRESENT: BRAND, MISSING: PAGE_BG}, breaks=[PRESENT, MISSING])
    + scale_x_discrete(limits=VARIABLES)
    + scale_y_reverse(expand=[0.03, 0])
    + guides(fill=guide_legend(override_aes={"color": INK_SOFT, "size": 0.4}))
    + labs(title=title, x="", y=f"{SESSION} (table order)", fill=CELL_STATE)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_ticks_x=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_text_x=element_text(color=INK, size=10, angle=25),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(color=INK, size=11),
        legend_text=element_text(color=INK_SOFT, size=10),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
