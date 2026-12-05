""" anyplot.ai
bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-05
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_bar,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_continuous,
    theme,
    theme_classic,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Zone colors — semantic exception: conventional fitness platform zone palette
# mapped to nearest Imprint palette members (Z1→muted grey, Z2→blue, Z3→green, Z4→ochre, Z5→red)
ZONE_COLORS = [INK_MUTED, "#4467A3", "#009E73", "#BD8233", "#AE3030"]

# Constants
LABEL_HEADROOM = 1.2273  # y-axis top as a multiple of the longest bar, room for its duration label

# Columns: set these to your table's column names
ZONE = "Zone"  # role: zone
MINUTES = "Time (minutes)"  # role: minutes
ZONE_NAME = "Zone name"  # role: extra
HR_RANGE = "Heart rate"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("run_zones.csv")
# 60-minute tempo run session, one row per zone in Z1 to Z5 order
zones = ["Z1", "Z2", "Z3", "Z4", "Z5"]
df = pd.DataFrame(
    {
        ZONE: pd.Categorical(zones, categories=zones, ordered=True),
        MINUTES: [8.0, 22.0, 15.0, 12.0, 3.0],
        ZONE_NAME: ["Recovery", "Endurance", "Aerobic", "Threshold", "Maximum"],
        HR_RANGE: ["< 114 bpm", "114–133 bpm", "134–151 bpm", "152–171 bpm", "> 171 bpm"],
    }
)

# Plot: reads only df and the constants above
total = df[MINUTES].sum()
share = df[MINUTES] / total * 100
DURATION_LABEL, SHARE_LABEL, BAR_LABEL = "Duration", "Share", "Bar label"
plot_df = df.copy()
plot_df[DURATION_LABEL] = [f"{m:g} min" for m in df[MINUTES]]
plot_df[SHARE_LABEL] = [f"{s:.0f}%" for s in share]
plot_df[BAR_LABEL] = [f"{m:g} min  ·  {s:.0f}%" for m, s in zip(df[MINUTES], share, strict=True)]

# X-axis labels: zone code, zone name, and HR boundary
zone_axis_labels = {
    str(zone): f"{zone}  {name}\n{hr_range}"
    for zone, name, hr_range in zip(df[ZONE], df[ZONE_NAME], df[HR_RANGE], strict=True)
}

title = "bar-heart-rate-zones · python · letsplot · anyplot.ai"
n_chars = len(title)
title_size = round(16 * 67 / n_chars) if n_chars > 67 else 16

# lets-plot distinctive feature: formatted interactive tooltip specification
tooltips = (
    layer_tooltips()
    .title(f"@{{{ZONE_NAME}}}")
    .line(f"{DURATION_LABEL}|@{{{DURATION_LABEL}}}")
    .line(f"{SHARE_LABEL}|@{{{SHARE_LABEL}}}")
    .line(f"{HR_RANGE}|@{{{HR_RANGE}}}")
)

plot = (
    ggplot(plot_df, aes(x=ZONE, y=MINUTES, fill=ZONE))
    + geom_bar(stat="identity", width=0.6, color=INK_SOFT, size=0.3, tooltips=tooltips)
    + geom_text(aes(label=BAR_LABEL), vjust=-0.5, size=4, color=INK)
    + scale_fill_manual(values=ZONE_COLORS, name="")
    + scale_x_discrete(labels=zone_axis_labels)
    + scale_y_continuous(limits=[0, df[MINUTES].max() * LABEL_HEADROOM])
    + labs(x="", y=MINUTES, title=title, subtitle=f"{total:g}-minute tempo run  ·  training intensity distribution")
    + ggsize(800, 450)
    + theme_classic()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG, size=0),
        panel_border=element_blank(),
        panel_grid_major_y=element_line(color=RULE, size=0.5),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title_y=element_text(color=INK, size=12),
        axis_title_x=element_blank(),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_line(color=INK_SOFT),
        plot_title=element_text(color=INK, size=title_size),
        plot_subtitle=element_text(color=INK_SOFT, size=10),
        legend_position="none",
    )
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
