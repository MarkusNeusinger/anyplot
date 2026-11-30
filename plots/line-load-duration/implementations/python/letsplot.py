"""anyplot.ai
line-load-duration: Load Duration Curve for Energy Systems
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os
import shutil

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_line,
    geom_ribbon,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic exception applies for load regions:
# base load (reliable/always-on) → green, intermediate → ochre, peak (costly/intensive) → matte red
COLOR_BASE = "#009E73"  # Imprint position 1 — reliable, continuous generation
COLOR_INTER = "#BD8233"  # Imprint position 4 — variable middle-tier generation
COLOR_PEAK = "#AE3030"  # Imprint position 5 — semantic red for high-cost peak demand

# Constants
PEAK_THRESHOLD = 900  # MW, capacity tier above which demand is served by peaking plant
INTERMEDIATE_THRESHOLD = 550  # MW, capacity tier above which demand is served by mid-merit plant

# Columns: set these to your table's column names
HOUR = "Hours of Year (Ranked by Demand)"  # role: hour
LOAD = "Power Demand (MW)"  # role: load_mw

# Data: replace this block with your own table, for example df = pd.read_csv("load.csv")
np.random.seed(42)
hours = np.arange(8760)
hour_of_day = hours % 24
day_of_year = hours // 24
seasonal_component = 450 * np.sin(2 * np.pi * (day_of_year - 30) / 365) ** 2
daily_pattern = 250 * np.sin(np.pi * (hour_of_day - 6) / 16) ** 2
daily_pattern[hour_of_day < 6] = 0
hourly_load = 400 + seasonal_component + daily_pattern + np.random.normal(0, 40, 8760)
hourly_load = np.clip(hourly_load, 350, 1250)
df = pd.DataFrame({HOUR: hours, LOAD: np.sort(hourly_load)[::-1]})

# Plot: reads only df and the constants above
n_hours = len(df)
load_sorted = df[LOAD].to_numpy()
peak_load = np.nanmax(load_sorted)
total_energy_gwh = np.nansum(load_sorted) / 1000
load_factor = np.nanmean(load_sorted) / peak_load * 100
peak_hours_count = int((load_sorted > PEAK_THRESHOLD).sum())
intermediate_hours_count = int((load_sorted > INTERMEDIATE_THRESHOLD).sum())

# Non-overlapping ribbon regions, one table per region
region_bounds = {
    "Peak Load": (np.full(n_hours, PEAK_THRESHOLD, dtype=float), np.maximum(load_sorted, PEAK_THRESHOLD)),
    "Intermediate Load": (
        np.full(n_hours, INTERMEDIATE_THRESHOLD, dtype=float),
        np.clip(load_sorted, INTERMEDIATE_THRESHOLD, PEAK_THRESHOLD),
    ),
    "Base Load": (np.zeros(n_hours), np.minimum(load_sorted, INTERMEDIATE_THRESHOLD)),
}
region_frames = {
    region: pd.DataFrame({HOUR: df[HOUR], "ymin": ymin, "ymax": ymax, "tip": np.round(ymax), "region": region})
    for region, (ymin, ymax) in region_bounds.items()
}

# Region labels at the center of each shaded band
df_labels = pd.DataFrame(
    {
        HOUR: [
            peak_hours_count / 2,
            (peak_hours_count + intermediate_hours_count) / 2,
            (intermediate_hours_count + n_hours) / 2,
        ],
        LOAD: [
            (peak_load + PEAK_THRESHOLD) / 2,
            (PEAK_THRESHOLD + 2 * INTERMEDIATE_THRESHOLD) / 3,
            INTERMEDIATE_THRESHOLD / 2 + 20,
        ],
        "label": ["Peak\nLoad", "Intermediate\nLoad", "Base\nLoad"],
    }
)

# Energy summary annotation in the upper-right empty space
df_energy = pd.DataFrame(
    {
        HOUR: [0.66 * n_hours],
        LOAD: [0.94 * peak_load],
        "label": [f"Total energy: {total_energy_gwh:,.0f} GWh/yr\nLoad factor: {load_factor:.0f}%"],
    }
)

# Capacity threshold labels, clear of their dashed lines
df_peak_cap = pd.DataFrame(
    {HOUR: [0.87 * n_hours], LOAD: [PEAK_THRESHOLD + 60], "label": [f"Peak capacity: {PEAK_THRESHOLD} MW"]}
)
df_inter_cap = pd.DataFrame(
    {
        HOUR: [0.87 * n_hours],
        LOAD: [INTERMEDIATE_THRESHOLD + 60],
        "label": [f"Intermediate capacity: {INTERMEDIATE_THRESHOLD} MW"],
    }
)

REGION_COLORS = {"Peak Load": COLOR_PEAK, "Intermediate Load": COLOR_INTER, "Base Load": COLOR_BASE}

title = "line-load-duration · python · letsplot · anyplot.ai"
n = len(title)
title_fontsize = round(16 * 67 / n) if n > 67 else 16


plot = ggplot() + geom_ribbon(
    data=region_frames["Base Load"],
    mapping=aes(x=HOUR, ymin="ymin", ymax="ymax", fill="region"),
    alpha=0.72,
    tooltips=layer_tooltips().line("Region|@region").line("Up to|@tip MW"),
)
for region in ("Intermediate Load", "Peak Load"):
    plot += geom_ribbon(
        data=region_frames[region],
        mapping=aes(x=HOUR, ymin="ymin", ymax="ymax", fill="region"),
        alpha=0.72,
        tooltips=layer_tooltips().line("Region|@region").line("Up to|@tip MW"),
    )
plot = (
    plot
    + geom_line(
        data=df.assign(hour_tip=df[HOUR].astype(int), load_tip=df[LOAD].round(0)),
        mapping=aes(x=HOUR, y=LOAD),
        color=INK,
        size=1.0,
        tooltips=layer_tooltips().line("Hour|@hour_tip").line("Demand|@load_tip MW"),
    )
    + geom_hline(yintercept=PEAK_THRESHOLD, linetype="dashed", color=COLOR_PEAK, size=0.8)
    + geom_hline(yintercept=INTERMEDIATE_THRESHOLD, linetype="dashed", color=COLOR_INTER, size=0.8)
    + geom_text(data=df_labels, mapping=aes(x=HOUR, y=LOAD, label="label"), size=4, color=INK, fontface="bold")
    + geom_text(
        data=df_energy, mapping=aes(x=HOUR, y=LOAD, label="label"), size=3.5, color=INK_MUTED, fontface="italic"
    )
    + geom_text(
        data=df_peak_cap, mapping=aes(x=HOUR, y=LOAD, label="label"), size=3.5, color=COLOR_PEAK, fontface="bold"
    )
    + geom_text(
        data=df_inter_cap, mapping=aes(x=HOUR, y=LOAD, label="label"), size=3.5, color=COLOR_INTER, fontface="bold"
    )
    + scale_fill_manual(values=REGION_COLORS)
    + scale_x_continuous(
        name=HOUR, breaks=list(range(0, n_hours, 2000)), labels=[f"{b:,}" for b in range(0, n_hours, 2000)]
    )
    + scale_y_continuous(name=LOAD, breaks=list(range(0, int(peak_load) + 1, 200)))
    + labs(
        title=title,
        subtitle=f"Mid-sized utility · Peak {peak_load:.0f} MW · {peak_hours_count:,} hours above peak threshold",
    )
    + theme_minimal()
    + theme(
        plot_title=element_text(size=title_fontsize, face="bold", color=INK),
        plot_subtitle=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK_SOFT, size=0.15),
        legend_position="none",
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save PNG and HTML for both themes
# ggsave writes into lets-plot-images/ by default; move to the working directory
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")
for _ext in ("png", "html"):
    _src = os.path.join("lets-plot-images", f"plot-{THEME}.{_ext}")
    if os.path.exists(_src):
        shutil.move(_src, f"plot-{THEME}.{_ext}")
