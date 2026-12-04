""" anyplot.ai
burndown-sprint: Agile Sprint Burndown Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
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
# element_line has no alpha argument; lets-plot reads the alpha from an rgba() color
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette — position 1 always first series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # actual burndown — brand green, always first series
IDEAL_COLOR = IMPRINT_PALETTE[1]  # ideal guideline — Imprint position 2
SCOPE_COLOR = IMPRINT_PALETTE[4]  # scope-change marker — matte red (semantic: risk/alert)

# Columns: set these to your table's column names
DAY = "Sprint day"  # role: day
REMAINING = "Actual"  # role: remaining
IDEAL = "Ideal"  # role: ideal
SCOPE_CHANGE = "Scope change (story points)"  # role: scope_change
Y_TITLE = "Remaining story points"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sprint.csv")
# 10-working-day sprint, Oct 7-18 2024, 40 story points; +8 scope added on Fri Oct 11
df = pd.DataFrame(
    {
        DAY: pd.date_range("2024-10-07", "2024-10-18"),
        REMAINING: [40, 36, 33, 30, 35, 35, 35, 28, 22, 16, 10, 4],
        SCOPE_CHANGE: [0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0],
    }
)
df[IDEAL] = (df[REMAINING].iloc[0] * (1 - df.index / (len(df) - 1))).round(2)

# Plot: reads only df and the constants above
day_idx = list(range(len(df)))
y_top = df[[REMAINING, IDEAL]].max().max() * 1.2
n_days = len(df)

# Long format: one row per series and day
long = df.melt(id_vars=[DAY], value_vars=[REMAINING, IDEAL], var_name="series", value_name="value")
long["idx"] = long[DAY].map(dict(zip(df[DAY], day_idx, strict=True)))
long = long.drop(columns=DAY)

# Weekend runs (consecutive Saturday/Sunday rows) become one shaded band each
is_weekend = df[DAY].dt.day_of_week >= 5
run_id = (is_weekend != is_weekend.shift()).cumsum()
weekend_idx = pd.Series(day_idx)[is_weekend]
bands = weekend_idx.groupby(run_id[is_weekend]).agg(["min", "max"])
df_weekend = pd.DataFrame({"xmin": bands["min"] - 0.5, "xmax": bands["max"] + 0.5, "ymin": 0.0, "ymax": y_top})
df_wknd_label = pd.DataFrame(
    {"x": (df_weekend["xmin"] + df_weekend["xmax"]) / 2, "y": y_top * 0.94, "label": "Weekend"}
)

# Scope changes: a vertical marker and a note just right of it
scope_days = df[df[SCOPE_CHANGE] != 0]
scope_idx = [day_idx[i] for i in scope_days.index]
df_scope_label = pd.DataFrame(
    {
        "xline": scope_idx,
        "x": [i + 0.15 for i in scope_idx],
        "y": y_top * 0.875,
        "label": [f"+{v:g} pts scope added" for v in scope_days[SCOPE_CHANGE]],
    }
)

# Ahead / behind reading: below the ideal line is ahead, above it is behind
df_status = pd.DataFrame(
    {
        "x": [n_days * 0.2, n_days * 0.75],
        "y": [y_top * 0.16, y_top * 0.66],
        "label": ["Ahead of schedule\n(below the ideal)", "Behind schedule\n(above the ideal)"],
    }
)

x_labels = df[DAY].dt.strftime("%b ") + df[DAY].dt.day.astype(str)
x_title = f"{DAY}  ({x_labels.iloc[0]} – {x_labels.iloc[-1]}, {df[DAY].dt.year.iloc[0]})"

# Theme
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_y=element_line(color=GRID, size=0.3),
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

title = "burndown-sprint · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    # Weekend background shading (no outline, only the fill shows)
    + geom_rect(
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=df_weekend,
        fill=INK_MUTED,
        alpha=0.15,
        size=0,
    )
    + geom_text(mapping=aes(x="x", y="y", label="label"), data=df_wknd_label, color=INK_MUTED, size=4)
    # Ahead / behind annotation
    + geom_text(mapping=aes(x="x", y="y", label="label"), data=df_status, color=INK_SOFT, size=4, fontface="italic")
    # Ideal burndown guideline (dashed)
    + geom_line(
        mapping=aes(x="idx", y="value", color="series"), data=long[long["series"] == IDEAL], size=1.0, linetype="dashed"
    )
    # Actual burndown as a step series (brand green — first series)
    + geom_step(mapping=aes(x="idx", y="value", color="series"), data=long[long["series"] == REMAINING], size=1.4)
    # Scope change vertical marker (matte red — semantic alert)
    + geom_vline(aes(xintercept="xline"), data=df_scope_label, color=SCOPE_COLOR, size=0.8, linetype="dotted")
    + geom_text(mapping=aes(x="x", y="y", label="label"), data=df_scope_label, color=INK, size=4, hjust=0)
    + scale_color_manual(values={REMAINING: BRAND, IDEAL: IDEAL_COLOR}, name="")
    + scale_x_continuous(breaks=day_idx, labels=list(x_labels), expand=[0.02, 0])
    + scale_y_continuous(limits=[0, y_top])
    + labs(x=x_title, y=Y_TITLE, title=title)
    + ggsize(800, 450)
    + anyplot_theme
)

# Save PNG + HTML (both themes handled by ANYPLOT_THEME env var)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
