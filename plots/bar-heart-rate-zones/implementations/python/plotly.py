"""anyplot.ai
bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
Library: plotly 6.8.0 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Zone colors, semantically mapped to fitness zone conventions (Imprint palette):
# Z1 grey -> theme-adaptive muted; Z2 blue; Z3 green (brand); Z4 orange -> ochre; Z5 red
ZONE_COLORS = [INK_MUTED, "#4467A3", "#009E73", "#BD8233", "#AE3030"]

# Columns: set these to your table's column names
ZONE = "Zone"  # role: zone
ZONE_NAME = "Zone name"  # role: extra
MINUTES = "Time (min)"  # role: minutes
HR_RANGE = "Heart rate range"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("zones.csv")
df = pd.DataFrame(
    {
        ZONE: ["Z1", "Z2", "Z3", "Z4", "Z5"],
        ZONE_NAME: ["Recovery", "Endurance", "Aerobic", "Threshold", "Maximum"],
        MINUTES: [8, 22, 15, 12, 3],
        HR_RANGE: ["< 115 bpm", "115–133 bpm", "133–152 bpm", "152–171 bpm", "> 171 bpm"],
    }
)

# Plot
title = "60-min Tempo Run · bar-heart-rate-zones · python · plotly · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title)))

tick_labels = [f"<b>{z}</b> {name}<br>{hr}" for z, name, hr in zip(df[ZONE], df[ZONE_NAME], df[HR_RANGE], strict=True)]
bar_colors = [
    ZONE_COLORS[i] if i < len(ZONE_COLORS) else IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(df))
]
avg_minutes = df[MINUTES].mean()

fig = go.Figure(
    go.Bar(
        x=df[ZONE],
        y=df[MINUTES],
        marker_color=bar_colors,
        marker_line={"width": 1, "color": INK_SOFT},
        text=[f"{m:g} min" for m in df[MINUTES]],
        textposition="outside",
        textfont={"size": 14, "color": INK},
        constraintext="none",
        hovertemplate="<b>%{x}</b><br>Time in zone: %{y} min<extra></extra>",
    )
)

fig.add_hline(
    y=avg_minutes,
    line_color=INK_MUTED,
    line_dash="dot",
    line_width=2,
    annotation_text=f"{avg_minutes:g} min / zone avg",
    annotation_font={"size": 10, "color": INK_MUTED},
    annotation_position="top right",
)

fig.update_layout(
    autosize=False,
    bargap=0.4,
    margin={"l": 80, "r": 40, "t": 80, "b": 65},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "tickmode": "array",
        "tickvals": list(df[ZONE]),
        "ticktext": tick_labels,
        "tickfont": {"size": 11, "color": INK_SOFT},
        "showline": False,
        "showgrid": False,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": MINUTES, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "showline": False,
        "zeroline": False,
        "range": [0, df[MINUTES].max() * 1.4],
    },
    showlegend=False,
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
