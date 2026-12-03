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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored cells that fill the plot (fields stops)
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
HOUR = "Hour of day"  # role: angular
DAY = "Day of week"  # role: radial
PAGE_VIEWS = "Page Views"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("traffic.csv")
np.random.seed(42)
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
rows = []
for d, day in enumerate(days):
    for h in range(24):
        morning_peak = np.exp(-0.5 * ((h - 9) / 1.5) ** 2)
        evening_peak = np.exp(-0.5 * ((h - 20) / 2.0) ** 2)
        lunch_peak = 0.4 * np.exp(-0.5 * ((h - 13) / 1.0) ** 2)
        if d >= 5:  # weekend: single midday peak
            views = 3500 * np.exp(-0.5 * ((h - 13) / 3.5) ** 2) + np.random.normal(0, 80)
        else:  # weekday: morning + lunch + evening peaks
            views = 5500 * (morning_peak + 0.8 * evening_peak + lunch_peak) + np.random.normal(0, 150)
        rows.append({HOUR: h, DAY: day, PAGE_VIEWS: max(views, 0.0)})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
n_hours = df[HOUR].nunique()
bar_width = 360.0 / n_hours  # each hour occupies an equal angular slice, tiling the ring
tick_hours = [h for h in sorted(df[HOUR].unique()) if h % 3 == 0]
angular_tickvals = [h * bar_width for h in tick_hours]
angular_ticktext = [f"{(h % 12) or 12}{'am' if h < 12 else 'pm'}" for h in tick_hours]
day_order = list(df[DAY].unique())

fig = go.Figure()
for d, (day, rows_d) in enumerate(df.groupby(DAY, sort=False)):
    hourly = rows_d[PAGE_VIEWS].tolist()
    fig.add_trace(
        go.Barpolar(
            r=[1.0] * len(rows_d),
            base=[d] * len(rows_d),
            theta=(rows_d[HOUR] * bar_width).tolist(),
            width=[bar_width] * len(rows_d),
            marker={"color": hourly, "coloraxis": "coloraxis", "line": {"color": PAGE_BG, "width": 0.5}},
            name=str(day),
            showlegend=False,
            customdata=np.column_stack([rows_d[HOUR].to_numpy(), hourly]),
            hovertemplate=(
                f"<b>{day}</b><br>Hour: %{{customdata[0]:.0f}}:00<br>{PAGE_VIEWS}: %{{customdata[1]:,.0f}}<extra></extra>"
            ),
        )
    )

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "Website Traffic · heatmap-polar · python · plotly · anyplot.ai",
        "font": {"size": 14, "color": INK},
        "x": 0.44,
        "y": 0.98,
        "xanchor": "center",
        "yanchor": "top",
    },
    polar={
        "bgcolor": PAGE_BG,
        "domain": {"x": [0.02, 0.82], "y": [0.02, 0.92]},
        "angularaxis": {
            "direction": "clockwise",
            "rotation": 90,
            "tickvals": angular_tickvals,
            "ticktext": angular_ticktext,
            "tickfont": {"size": 12, "color": INK_SOFT},
            "linecolor": INK_SOFT,
            "gridcolor": GRID,
            "gridwidth": 1,
        },
        "radialaxis": {
            "range": [0, len(day_order)],
            "tickvals": [d + 0.5 for d in range(len(day_order))],
            "ticktext": day_order,
            "tickfont": {"size": 11, "color": INK_SOFT},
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
            "thickness": 16,
            "len": 0.55,
            "x": 0.9,
            "y": 0.5,
            "yanchor": "middle",
        },
    },
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 20, "r": 20, "t": 40, "b": 20},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
