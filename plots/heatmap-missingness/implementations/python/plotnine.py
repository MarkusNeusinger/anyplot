""" anyplot.ai
heatmap-missingness: Missing Data Matrix (Nullity Matrix)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_reverse,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: brand green marks a present cell, the amber anchor (warning) a missing one
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"

# Constants
PRESENT = "Present"
MISSING = "Missing"
STATE_COLORS = {PRESENT: IMPRINT_PALETTE[0], MISSING: ANYPLOT_AMBER}

# Columns: set these to your table's column names
RECORD = "Record (day of the log)"  # role: record
VARIABLES = [
    "311 calls",
    "Bus boardings",
    "Metro delay (min)",
    "Library visits",
    "Pool open",
    "Air quality (AQI)",
    "Noise level (dB)",
    "River level (m)",
    "Waste collected (t)",
    "Bike-share trips",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("city_services_log.csv")
np.random.seed(42)
n_days = 200
days = np.arange(1, n_days + 1)
weekday = (days - 1) % 7
weekend = weekday >= 5
calls = np.random.poisson(np.where(weekend, 420, 610))
boardings = np.random.normal(np.where(weekend, 52000, 81000), 4000).round()
delay = np.clip(np.random.exponential(1.4, n_days) - 0.6, 0, None).round(1)
visits = np.random.normal(np.where(weekend, 1900, 1400), 180).round()
pool_open = weekday != 0
aqi = np.clip(np.random.normal(42, 12, n_days), 8, None).round()
noise = np.random.normal(np.where(weekend, 61, 66), 2.5).round(1)
river = (1.8 + 0.4 * np.sin(days / 23) + np.random.normal(0, 0.05, n_days)).round(2)
waste = np.random.normal(np.where(weekend, 310, 455), 25).round(1)
bikes = np.random.poisson(np.where(weekend, 9800, 7200))

df = pd.DataFrame(
    {
        RECORD: days,
        "311 calls": pd.array(calls, dtype="Int64"),
        "Bus boardings": pd.array(boardings.astype(int), dtype="Int64"),
        "Metro delay (min)": delay,
        "Library visits": pd.array(visits.astype(int), dtype="Int64"),
        "Pool open": pd.array(pool_open, dtype="boolean"),
        "Air quality (AQI)": pd.array(aqi.astype(int), dtype="Int64"),
        "Noise level (dB)": noise,
        "River level (m)": river,
        "Waste collected (t)": waste,
        "Bike-share trips": pd.array(bikes, dtype="Int64"),
    }
)

# Scattered gaps: single days a source failed to report (the 311 call centre logs every day)
gap_rates = {
    "Bus boardings": 0.04,
    "Metro delay (min)": 0.07,
    "Library visits": 0.10,
    "Pool open": 0.03,
    "Air quality (AQI)": 0.05,
    "Noise level (dB)": 0.08,
    "River level (m)": 0.03,
    "Waste collected (t)": 0.06,
    "Bike-share trips": 0.12,
}
for column, rate in gap_rates.items():
    df.loc[np.random.rand(n_days) < rate, column] = pd.NA

# Block gap: the environmental sensor network was offline for three weeks
outage = df[RECORD].between(118, 138)
df.loc[outage, ["Air quality (AQI)", "Noise level (dB)", "River level (m)"]] = pd.NA

# Plot: reads only df and the constants above
present = df[VARIABLES].notna()
cells = pd.concat([df[[RECORD]], present], axis=1).melt(id_vars=RECORD, var_name="Variable", value_name="is_present")
cells["State"] = np.where(cells["is_present"], PRESENT, MISSING)

share = present.mean()
first_record = df[RECORD].min()
label_offset = max(len(df) * 0.045, 1.5)
shares = pd.DataFrame(
    {"Variable": VARIABLES, "label": [f"{share[v]:.0%}" for v in VARIABLES], RECORD: first_record - label_offset}
)

title = "heatmap-missingness · python · plotnine · anyplot.ai"
title_size = round(12 * 67 / len(title)) if len(title) > 67 else 12

plot = (
    ggplot(cells, aes(x="Variable", y=RECORD, fill="State"))
    + geom_tile(width=0.8, height=1.0)
    + geom_text(
        aes(x="Variable", y=RECORD, label="label"),
        data=shares,
        inherit_aes=False,
        size=8,
        color=INK,
        fontweight="bold",
        va="center",
    )
    + scale_x_discrete(limits=VARIABLES)
    + scale_y_reverse(expand=(0, 0.5, 0.05, 0))
    + scale_fill_manual(values=STATE_COLORS, limits=[PRESENT, MISSING], name="Cell")
    + guides(fill=guide_legend(override_aes={"color": INK_SOFT, "size": 0.3}))
    + labs(x="", y=RECORD, title=title, subtitle="Daily city services log · share of present values above each column")
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_text(size=8, color=INK_SOFT, rotation=40, ha="right"),
        axis_line_y=element_line(color=INK_SOFT, size=0.4),
        axis_ticks_major_y=element_line(color=INK_SOFT, size=0.4),
        plot_title=element_text(size=title_size, color=INK, weight="bold"),
        plot_subtitle=element_text(size=8, color=INK_SOFT),
        legend_position="top",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
