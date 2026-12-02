""" anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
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

# Imprint palette (all eight positions) and the continuous fields ramp for filled cells
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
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
COMMITS = "Daily commits"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("commits.csv", parse_dates=["Date"])
np.random.seed(42)
dates = pd.date_range(start="2024-01-01", end="2024-12-31", freq="D")
activity = np.random.poisson(lam=3, size=len(dates))
weekend_mask = dates.day_of_week >= 5
activity[weekend_mask] = np.random.poisson(lam=1, size=weekend_mask.sum())
burst_days = np.random.choice(len(dates), size=20, replace=False)
activity[burst_days] = np.random.randint(10, 20, size=20)
zero_days = np.random.choice(len(dates), size=50, replace=False)
activity[zero_days] = 0
df = pd.DataFrame({DATE: dates, COMMITS: activity})

# Plot
first_day = df[DATE].min()
week = (df[DATE] - first_day).dt.days // 7
weekday = df[DATE].dt.day_of_week
n_weeks = int(week.max()) + 1

raw = np.full((7, n_weeks), np.nan)
raw[weekday, week] = df[COMMITS]
hover = np.full((7, n_weeks), "", dtype=object)
hover[weekday, week] = df[DATE].dt.strftime("%b %d, %Y")

# Sqrt-transform for color only: spreads out the common low counts while the
# hover text and colorbar ticks keep the raw counts.
color_values = np.sqrt(raw)
peak_value = np.nanmax(raw)
magnitude = 10 ** np.floor(np.log10(peak_value / 4))
tick_step = np.ceil(peak_value / 4 / magnitude) * magnitude  # about four colorbar intervals
tick_raw = list(np.arange(0, np.ceil(peak_value / tick_step) * tick_step + tick_step / 2, tick_step))

month_first_week = week.groupby(df[DATE].dt.month).min()
peak_row = df.loc[df[COMMITS].idxmax()]
peak_w, peak_d = int(week[peak_row.name]), int(weekday[peak_row.name])

WIDTH, HEIGHT = 800, 450
MARGIN = {"l": 40, "r": 70, "t": 60, "b": 70}
plot_h = HEIGHT - MARGIN["t"] - MARGIN["b"]

fig = go.Figure()
fig.add_trace(
    go.Heatmap(
        z=color_values,
        x=list(range(n_weeks)),
        y=WEEKDAYS,
        customdata=np.dstack([hover, raw]),
        colorscale=SEQ_FIELDS,
        zmin=0,
        zmax=np.sqrt(tick_raw[-1]),
        colorbar={
            "title": {"text": COMMITS, "font": {"size": 12, "color": INK}},
            "tickmode": "array",
            "tickvals": np.sqrt(tick_raw),
            "ticktext": [f"{v:g}" for v in tick_raw],
            "tickfont": {"size": 10, "color": INK_SOFT},
            "thickness": 13,
            "len": 0.6,
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderwidth": 1,
        },
        hoverongaps=False,
        hovertemplate="%{customdata[0]}<br>" + COMMITS + ": %{customdata[1]:.0f}<extra></extra>",
        xgap=2,
        ygap=2,
    )
)

# Callout on the busiest day, with its box in the bottom margin so no cell is covered
fig.add_annotation(
    x=peak_w,
    y=WEEKDAYS[peak_d],
    text=f"Peak: {int(peak_row[COMMITS])} commits<br>{peak_row[DATE].strftime('%b %d')}",
    showarrow=True,
    arrowhead=2,
    arrowwidth=1,
    arrowcolor=INK_SOFT,
    ax=0,
    ay=(7 - peak_d - 0.5) / 7 * plot_h + 30,
    font={"size": 11, "color": INK},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=4,
)

fig.update_layout(
    autosize=False,
    title={
        "text": "heatmap-calendar · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "tickmode": "array",
        "tickvals": month_first_week.to_numpy(),
        "ticktext": MONTHS[: len(month_first_week)],
        "tickfont": {"size": 11, "color": INK_SOFT},
        "side": "top",
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "ticks": "",
    },
    yaxis={
        "tickfont": {"size": 11, "color": INK_SOFT},
        "autorange": "reversed",
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "ticks": "",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin=MARGIN,
)

# Save: 3200 x 1800 (landscape)
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
