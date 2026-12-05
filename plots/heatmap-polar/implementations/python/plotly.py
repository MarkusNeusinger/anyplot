"""anyplot.ai
heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Created: 2026-05-13
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint sequential ramp for fields (colored cells fill the plot)
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
DAY = "Day of week"  # role: radial
HOUR = "Hour of day"  # role: angular
PAGE_VIEWS = "Page Views"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("traffic.csv")
np.random.seed(42)
day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
rows = []
for d, day in enumerate(day_names):
    for h in range(24):
        morning_peak = np.exp(-0.5 * ((h - 9) / 1.5) ** 2)
        evening_peak = np.exp(-0.5 * ((h - 20) / 2.0) ** 2)
        lunch_peak = 0.4 * np.exp(-0.5 * ((h - 13) / 1.0) ** 2)
        if d >= 5:  # weekend: single midday peak
            views = 3500 * np.exp(-0.5 * ((h - 13) / 3.5) ** 2) + np.random.normal(0, 80)
        else:  # weekday: morning + lunch + evening peaks
            views = 5500 * (morning_peak + 0.8 * evening_peak + lunch_peak) + np.random.normal(0, 150)
        rows.append((day, h, max(views, 0)))
df = pd.DataFrame(rows, columns=[DAY, HOUR, PAGE_VIEWS])

# Plot: reads only df and the constants above
table = df.pivot_table(index=DAY, columns=HOUR, values=PAGE_VIEWS, sort=False)
days = list(table.index)
n_hours = table.shape[1]
bar_width = 360.0 / n_hours
hour_angles = table.columns.to_numpy() * bar_width

fig = go.Figure()
for d, day in enumerate(days):
    hourly = table.loc[day].to_numpy()
    fig.add_trace(
        go.Barpolar(
            r=[1.0] * n_hours,
            base=[d] * n_hours,
            theta=hour_angles,
            width=[bar_width] * n_hours,
            marker={"color": hourly, "coloraxis": "coloraxis", "line": {"color": PAGE_BG, "width": 0.5}},
            name=day,
            showlegend=False,
            customdata=np.column_stack([table.columns.to_numpy(), hourly]),
            hovertemplate=(
                f"<b>{day}</b><br>Hour: %{{customdata[0]:.0f}}:00<br>{PAGE_VIEWS}: %{{customdata[1]:,.0f}}<extra></extra>"
            ),
        )
    )

# Style
tick_hours = table.columns[::3]
fig.update_layout(
    autosize=False,
    title={
        "text": "Website Traffic · heatmap-polar · python · plotly · anyplot.ai",
        "font": {"size": 15, "color": INK},
        "x": 0.45,
        "y": 0.98,
        "xanchor": "center",
        "yanchor": "top",
    },
    polar={
        "bgcolor": PAGE_BG,
        "domain": {"x": [0.03, 0.85], "y": [0.0, 0.88]},
        "angularaxis": {
            "direction": "clockwise",
            "rotation": 90,
            "tickvals": tick_hours.to_numpy() * bar_width,
            "ticktext": [f"{(h + 11) % 12 + 1}{'am' if h < 12 else 'pm'}" for h in tick_hours],
            "tickfont": {"size": 11, "color": INK_SOFT},
            "linecolor": INK_SOFT,
            "gridcolor": GRID,
            "gridwidth": 1,
        },
        "radialaxis": {
            "range": [0, len(days)],
            "tickvals": [d + 0.5 for d in range(len(days))],
            "ticktext": days,
            "tickfont": {"size": 10, "color": INK_SOFT},
            "gridcolor": GRID,
            "showgrid": True,
            "showline": False,
            "angle": 45,
            "tickangle": 0,
        },
    },
    coloraxis={
        "colorscale": SEQ_FIELDS,
        "cmin": df[PAGE_VIEWS].min(),
        "cmax": df[PAGE_VIEWS].max(),
        "colorbar": {
            "title": {"text": PAGE_VIEWS, "font": {"size": 12, "color": INK}},
            "tickfont": {"size": 11, "color": INK_SOFT},
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderwidth": 1,
            "thickness": 18,
            "len": 0.55,
            "x": 0.93,
            "y": 0.5,
            "yanchor": "middle",
        },
    },
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 40, "r": 30, "t": 50, "b": 30},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
