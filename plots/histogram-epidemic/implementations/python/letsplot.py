"""anyplot.ai
histogram-epidemic: Epidemic Curve (Epi Curve)
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_bar,
    geom_line,
    geom_text,
    geom_vline,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint categorical palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
EVENT_COLORS = [IMPRINT_PALETTE[4], IMPRINT_PALETTE[5], IMPRINT_PALETTE[3], IMPRINT_PALETTE[6]]  # one per event

# Constants
TITLE = "histogram-epidemic · python · letsplot · anyplot.ai"
MS_PER_DAY = 86_400_000

# Columns: set these to your table's column names
ONSET_DATE = "Date of Symptom Onset"  # role: onset_date
CASE_COUNT = "Daily New Cases"  # role: case_count
CASE_TYPE = "Case Classification"  # role: case_type
EVENT_DATE = "Event date"  # role: events
EVENT_LABEL = "Event"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("cases.csv")
# (one row per date and case type; the event columns are filled on the first rows only)
np.random.seed(42)
n_days = 45
dates = pd.date_range("2024-03-01", periods=n_days, freq="D")
days = np.arange(n_days)
rates = {
    "Confirmed": 120 * np.exp(-0.5 * ((np.log(days + 1) - np.log(12)) / 0.45) ** 2),
    "Probable": 35 * np.exp(-0.5 * ((np.log(days + 1) - np.log(14)) / 0.5) ** 2),
    "Suspect": 15 * np.exp(-0.5 * ((np.log(days + 1) - np.log(10)) / 0.55) ** 2),
}
counts = {kind: np.random.poisson(np.maximum(rate, 0.1)).astype(int) for kind, rate in rates.items()}
event_dates = [pd.Timestamp("2024-03-15"), pd.Timestamp("2024-04-05")]
event_labels = ["Lockdown", "Vaccination"]
n_rows = n_days * len(counts)
df = pd.DataFrame(
    {
        ONSET_DATE: np.tile(dates, len(counts)),
        CASE_COUNT: np.concatenate(list(counts.values())),
        CASE_TYPE: np.repeat(list(counts), n_days),
        EVENT_DATE: pd.Series(event_dates + [pd.NaT] * (n_rows - len(event_dates)), dtype="datetime64[ns]"),
        EVENT_LABEL: event_labels + [None] * (n_rows - len(event_labels)),
    }
)

# Plot: reads only df and the constants above
case_types = list(dict.fromkeys(df[CASE_TYPE]))
daily = df.groupby(ONSET_DATE, sort=True)[CASE_COUNT].sum()
cumulative = daily.cumsum()
max_daily = daily.max()
total_cases = int(daily.sum())
scale_factor = max_daily * 0.90 / cumulative.iloc[-1]
cumulative_line = pd.DataFrame({ONSET_DATE: daily.index, "cumulative": cumulative.to_numpy() * scale_factor})

events = df[[EVENT_DATE, EVENT_LABEL]].dropna().reset_index(drop=True)
events["ms"] = events[EVENT_DATE].map(lambda d: d.timestamp() * 1000)
events["y"] = max_daily * (0.94 - 0.10 * events.index)
events["side"] = np.where(events.index % 2 == 0, 1, -1)

# Weekly x-axis ticks from the first onset date
weekly_ms = [d.timestamp() * 1000 for d in pd.date_range(daily.index.min(), daily.index.max(), freq="7D")]

# Title fontsize scaled for length (floor 11px per lets-plot family)
ratio = 67 / len(TITLE) if len(TITLE) > 67 else 1.0
title_size = max(11, round(16 * ratio))

plot = (
    ggplot(df, aes(x=ONSET_DATE, y=CASE_COUNT, fill=CASE_TYPE))
    + geom_bar(
        stat="identity",
        position="stack",
        width=1.0,
        color=PAGE_BG,
        size=0.2,
        tooltips=layer_tooltips().line(f"@{{{CASE_TYPE}}}|@{{{CASE_COUNT}}} cases"),
    )
    + geom_line(
        data=cumulative_line,
        mapping=aes(x=ONSET_DATE, y="cumulative"),
        color=INK_SOFT,
        size=1.2,
        alpha=0.75,
        inherit_aes=False,
    )
)
for i, event in events.iterrows():
    color = EVENT_COLORS[i % len(EVENT_COLORS)]
    plot = plot + geom_vline(xintercept=event["ms"], color=color, size=1.0, linetype="dashed")
    plot = plot + geom_text(
        x=event["ms"] + event["side"] * MS_PER_DAY * 0.9,
        y=event["y"],
        label=event[EVENT_LABEL],
        color=color,
        size=4,
        fontface="bold",
        hjust=0 if event["side"] > 0 else 1,
    )
plot = (
    plot
    + scale_fill_manual(
        values={kind: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, kind in enumerate(case_types)}, name=CASE_TYPE
    )
    + scale_x_datetime(name=ONSET_DATE, format="%b %d", breaks=weekly_ms)
    + scale_y_continuous(name=CASE_COUNT, format="d")
    + labs(
        title=TITLE,
        subtitle="Foodborne outbreak epi curve — daily cases by classification with cumulative trend",
        caption=f"Grey line = cumulative cases (scaled to axis)  ·  {total_cases:,} total cases",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=title_size, color=INK, face="bold"),
        plot_subtitle=element_text(size=12, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=10, color=INK, face="bold"),
        legend_text=element_text(size=10, color=INK_SOFT),
        plot_caption=element_text(size=10, color=INK_MUTED, hjust=0.5),
        legend_position=[0.82, 0.28],
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID_COLOR, size=0.5),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
