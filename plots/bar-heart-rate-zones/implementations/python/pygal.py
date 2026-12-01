"""anyplot.ai
bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Conventional zone colors from the Imprint palette: grey, blue, green, ochre, red
ZONE_COLORS = {
    "Z1 Recovery": INK_MUTED,
    "Z2 Endurance": "#4467A3",
    "Z3 Aerobic": "#009E73",
    "Z4 Threshold": "#BD8233",
    "Z5 Maximum": "#AE3030",
}

# Columns: set these to your table's column names
ZONE = "Zone"  # role: zone
MINUTES = "Time (minutes)"  # role: minutes
HR_RANGE = "Heart rate range"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("zones.csv")
# A 90-minute polarized endurance cycling session
df = pd.DataFrame(
    {
        ZONE: ["Z1 Recovery", "Z2 Endurance", "Z3 Aerobic", "Z4 Threshold", "Z5 Maximum"],
        MINUTES: [12, 45, 20, 10, 3],
        HR_RANGE: ["< 120 bpm", "120–141 bpm", "141–157 bpm", "157–170 bpm", "> 170 bpm"],
    }
)

# Plot
total_min = df[MINUTES].sum()
x_labels = (df[ZONE] + "  " + df[HR_RANGE]).tolist()
bar_colors = [ZONE_COLORS.get(zone, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, zone in enumerate(df[ZONE])]

# Title with length-aware font size
title = "Heart Rate Zones · bar-heart-rate-zones · python · pygal · anyplot.ai"
n = len(title)
title_font_size = round(66 * (67 / n)) if n > 67 else 66

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    value_colors=(INK,),
    opacity="1",
    opacity_hover="1",
    stroke_width=2.5,
)

chart = pygal.Bar(
    width=3200,
    height=1800,
    title=title,
    y_title=f"{MINUTES} · {total_min:g} total",
    style=custom_style,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=True,
    truncate_label=-1,
    x_label_rotation=45,
    print_values=True,
    print_values_position="top",
    value_formatter=lambda x: f"{x:g} min",
    rounded_bars=10,
    margin_bottom=100,
)

chart.x_labels = x_labels

# Single series with per-bar colors, one zone color per bar
chart.add("Time (min)", [{"value": v, "color": c} for v, c in zip(df[MINUTES].tolist(), bar_colors, strict=True)])

# Save PNG and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
