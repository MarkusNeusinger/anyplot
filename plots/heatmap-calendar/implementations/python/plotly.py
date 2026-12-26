""" anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os
import sys


# Prevent this file from shadowing the installed plotly package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]
del _here

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous fields ramp for filled cells
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
DEMAND = "Electricity demand (MWh per day)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("demand.csv", parse_dates=["Date"])
rng = np.random.default_rng(42)
dates = pd.date_range(start="2024-01-01", end="2025-12-31", freq="D")
day_of_year = dates.day_of_year.to_numpy()
season = 890 + 150 * np.cos(2 * np.pi * (day_of_year - 20) / 365.25)  # high in winter, low in summer
holidays = pd.to_datetime(
    ["2024-01-01", "2024-04-01", "2024-05-01", "2024-10-03", "2024-12-25", "2024-12-26"]
    + ["2025-01-01", "2025-04-21", "2025-05-01", "2025-10-03", "2025-12-25", "2025-12-26"]
)
weekday_shift = np.array([0, 0, 0, 0, -10, -60, -105])[dates.day_of_week]  # Saturday lower, Sunday lowest
weekday_shift = np.where(dates.isin(holidays), -105, weekday_shift)  # a holiday is as low as a Sunday
cold_snap = np.where((dates >= "2025-02-10") & (dates <= "2025-02-16"), 70, 0)  # a run of unusually high days
demand = season + weekday_shift + cold_snap + rng.normal(0, 15, len(dates))
df = pd.DataFrame({DATE: dates, DEMAND: np.round(np.clip(demand, 625, 1145)).astype(int)})

# Plot
WIDTH, HEIGHT = 800, 450
MARGIN_L, MARGIN_R = 44, 16
n_cols = 0
for _, rows in df.groupby(df[DATE].dt.year):
    first = rows[DATE].min()
    n_cols = max(n_cols, int((rows[DATE] - first.normalize()).dt.days.max() + first.day_of_week) // 7 + 1)

n_years = df[DATE].dt.year.nunique()
plot_w = WIDTH - MARGIN_L - MARGIN_R
YEAR_LABEL_OFFSET = 34  # year name sits this far above its calendar
pitch = min(156, 300 / n_years)  # vertical distance between calendars, in pixels
tile = min(plot_w / n_cols, max(pitch - 58, 14) / 7)  # square tile, in pixels
cal_h = 7 * tile
domain_x = [0, n_cols * tile / plot_w]

low, high = df[DEMAND].min(), df[DEMAND].max()
tick_step = 10 ** np.floor(np.log10(high - low))  # 100 for a range of a few hundred
tick_values = np.arange(np.ceil(low / tick_step) * tick_step, high + 1, tick_step)

hover_text = df[DATE].dt.strftime("%a, %b ") + df[DATE].dt.day.astype(str) + ", " + df[DATE].dt.year.astype(str)

fig = go.Figure()
layout_axes = {}
annotations = []
for i, (year, rows) in enumerate(df.groupby(df[DATE].dt.year)):
    first = rows[DATE].min()
    offset = first.day_of_week  # empty cells before the first day, so each column runs Monday to Sunday
    week = (rows[DATE] - first.normalize()).dt.days.to_numpy() + offset
    row = rows[DATE].dt.day_of_week.to_numpy()
    week = week // 7

    values = np.full((7, n_cols), np.nan)
    values[row, week] = rows[DEMAND].to_numpy()
    labels = np.full((7, n_cols), "", dtype=object)
    labels[row, week] = hover_text.loc[rows.index].to_numpy()

    suffix = "" if i == 0 else str(i + 1)
    fig.add_trace(
        go.Heatmap(
            z=values,
            x=np.arange(n_cols),
            y=np.arange(7),
            customdata=labels,
            coloraxis="coloraxis",
            hoverongaps=False,
            hovertemplate="%{customdata}<br>%{z:.0f} MWh<extra></extra>",
            xgap=2,
            ygap=2,
            xaxis=f"x{suffix}",
            yaxis=f"y{suffix}",
        )
    )

    month = rows[DATE].dt.month.to_numpy()
    month_centre = [(week[month == m].min() + week[month == m].max()) / 2 for m in np.unique(month)]
    top = 92 + i * pitch
    domain_y = [1 - (top + cal_h) / HEIGHT, 1 - top / HEIGHT]
    layout_axes[f"xaxis{suffix}"] = {
        "domain": domain_x,
        "range": [-0.5, n_cols - 0.5],
        "tickmode": "array",
        "tickvals": month_centre,
        "ticktext": [MONTHS[m - 1] for m in np.unique(month)],
        "tickfont": {"size": 11, "color": INK_SOFT},
        "side": "top",
        "showgrid": False,
        "zeroline": False,
        "ticks": "",
        "showline": False,
        "anchor": f"y{suffix}",
    }
    layout_axes[f"yaxis{suffix}"] = {
        "domain": domain_y,
        "range": [6.5, -0.5],
        "tickmode": "array",
        "tickvals": list(range(7)),
        "ticktext": WEEKDAYS,
        "tickfont": {"size": 11, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "ticks": "",
        "showline": False,
        "anchor": f"x{suffix}",
    }
    annotations.append(
        {
            "x": 0,
            "xref": "paper",
            "xanchor": "left",
            "y": 1 - (top - YEAR_LABEL_OFFSET) / HEIGHT,
            "yref": "paper",
            "yanchor": "middle",
            "text": f"<b>{year}</b>",
            "showarrow": False,
            "font": {"size": 15, "color": INK},
        }
    )

fig.update_layout(
    autosize=False,
    title={
        "text": "heatmap-calendar · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 1 - 24 / HEIGHT,
        "yanchor": "middle",
    },
    coloraxis={
        "colorscale": SEQ_FIELDS,
        "cmin": low,
        "cmax": high,
        "colorbar": {
            "orientation": "h",
            "title": {"text": DEMAND, "side": "top", "font": {"size": 12, "color": INK}},
            "tickmode": "array",
            "tickvals": tick_values,
            "tickfont": {"size": 11, "color": INK_SOFT},
            "ticks": "",
            "thickness": 12,
            "lenmode": "pixels",
            "len": 360,
            "x": 0.5,
            "xanchor": "center",
            "y": 1 - 392 / HEIGHT,
            "yanchor": "top",
            "ypad": 0,
            "outlinecolor": INK_SOFT,
            "outlinewidth": 1,
        },
    },
    annotations=annotations,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": MARGIN_L, "r": MARGIN_R, "t": 0, "b": 0},
    **layout_axes,
)

# Save: 3200 x 1800 (landscape)
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
