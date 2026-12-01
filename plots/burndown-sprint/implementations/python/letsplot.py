"""anyplot.ai
burndown-sprint: Agile Sprint Burndown Chart
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import os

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

# Imprint palette - position 1 always first series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SCOPE_COLOR = IMPRINT_PALETTE[4]  # scope-change marker - matte red (semantic: risk/alert)
# Slightly lighter red for the annotation on dark backgrounds to improve contrast
SCOPE_ANNOTATION_COLOR = SCOPE_COLOR if THEME == "light" else "#D45555"

# Columns: set these to your table's column names
DAY = "Sprint day"  # role: day
REMAINING = "Actual"  # role: remaining
IDEAL = "Ideal"  # role: ideal
SCOPE_CHANGE = "Scope change"  # role: scope_change
POINTS_LABEL = "Remaining story points"  # role: extra
SCOPE_NOTE = "scope added"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sprint.csv")
# 10-working-day sprint, Oct 7-18 2024, 40 story points; +8 added on day 4 (Fri Oct 11)
days = pd.date_range("2024-10-07", "2024-10-18")
actual = [40, 36, 33, 30, 35, 35, 35, 28, 22, 16, 10, 4]
df = pd.DataFrame(
    {
        DAY: days,
        REMAINING: actual,
        IDEAL: [round(40 - 40 * i / (len(days) - 1), 2) for i in range(len(days))],
        SCOPE_CHANGE: [0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0],
    }
)

# Plot: reads only df and the constants above
n_days = len(df)
top = max(df[REMAINING].max(), df[IDEAL].max()) * 1.2
df["x"] = range(n_days)
long_df = df.melt(id_vars="x", value_vars=[REMAINING, IDEAL], var_name="series", value_name="value")
tick_labels = df[DAY].dt.strftime("%b %-d").tolist()
date_range = f"{tick_labels[0]} – {tick_labels[-1]}, {df[DAY].iloc[-1].year}"

# Weekend runs (non-working days) as shaded bands
is_weekend = df[DAY].dt.dayofweek >= 5
run_id = (is_weekend != is_weekend.shift()).cumsum()
weekend_runs = df[is_weekend].groupby(run_id[is_weekend])["x"].agg(["min", "max"]).reset_index(drop=True)
df_weekend = pd.DataFrame(
    {"xmin": weekend_runs["min"] - 0.5, "xmax": weekend_runs["max"] + 0.5, "ymin": 0.0, "ymax": top}
)
df_wknd_label = pd.DataFrame({"x": (df_weekend["xmin"] + df_weekend["xmax"]) / 2, "y": top * 0.94, "label": "Weekend"})

# Scope-change markers: one vertical line and note per day where total scope shifts
df_scope = df[df[SCOPE_CHANGE] != 0]
df_scope_label = pd.DataFrame(
    {
        "x": df_scope["x"] - 0.65,
        "y": top * 0.875,
        "label": df_scope[SCOPE_CHANGE].map(lambda v: f"{v:+g} pts {SCOPE_NOTE}"),
    }
)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_y=element_line(color=INK_SOFT, size=0.25),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_text_x=element_text(color=INK_SOFT, size=9, angle=45, vjust=1, hjust=1),
    axis_ticks=element_line(color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_blank(),
    legend_position=[0.88, 0.82],
)

plot = (
    ggplot()
    # Weekend background shading (border matches bg so only the fill shows)
    + geom_rect(
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=df_weekend,
        fill=INK_MUTED,
        alpha=0.15,
        color=PAGE_BG,
    )
    + geom_text(mapping=aes(x="x", y="y", label="label"), data=df_wknd_label, color=INK_MUTED, size=4.0)
    # Ideal burndown guideline (dashed)
    + geom_line(
        mapping=aes(x="x", y="value", color="series"),
        data=long_df[long_df["series"] == IDEAL],
        size=1.0,
        linetype="dashed",
    )
    # Actual burndown as a step series (brand green - first series)
    + geom_step(mapping=aes(x="x", y="value", color="series"), data=long_df[long_df["series"] == REMAINING], size=1.4)
    # Scope change vertical marker (matte red - semantic alert) and its annotation
    + geom_vline(mapping=aes(xintercept="x"), data=df_scope, color=SCOPE_COLOR, size=0.8, linetype="dotted")
    + geom_text(
        mapping=aes(x="x", y="y", label="label"), data=df_scope_label, color=SCOPE_ANNOTATION_COLOR, size=4.0, hjust=0
    )
    + scale_color_manual(values={REMAINING: IMPRINT_PALETTE[0], IDEAL: IMPRINT_PALETTE[1]}, name="")
    + scale_x_continuous(breaks=df["x"].tolist(), labels=tick_labels, expand=[0.02, 0])
    + scale_y_continuous(limits=[0, top])
    + labs(x=f"{DAY}  ({date_range})", y=POINTS_LABEL, title="burndown-sprint · python · letsplot · anyplot.ai")
    + ggsize(800, 450)
    + anyplot_theme
)

# Save PNG + HTML (both themes handled by ANYPLOT_THEME env var)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
