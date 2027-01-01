""" anyplot.ai
histogram-epidemic: Epidemic Curve (Epi Curve)
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


THEME = os.getenv("ANYPLOT_THEME", "light")

# Imprint palette — theme-independent data colors
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Columns: set these to your table's column names
ONSET_DATE = "Week of Symptom Onset"  # role: onset_date
CASE_COUNT = "Weekly New Cases"  # role: case_count
CASE_TYPE = "Case classification"  # role: case_type
EVENT = "Intervention"  # role: events

# Data: replace this block with your own table, for example df = pd.read_csv("cases.csv")
# Two influenza-like illness seasons over 104 weekly bins: winter peaks, low endemic summer baseline
np.random.seed(17)
weeks = pd.date_range("2022-09-05", periods=104, freq="W-MON")
t = np.arange(104)
season1 = 320 * np.exp(-0.5 * ((t - 20) / 7) ** 2)
season2 = 275 * np.exp(-0.5 * ((t - 72) / 8) ** 2)
endemic = 35 + 12 * np.sin(2 * np.pi * t / 52 - np.pi / 2)
base_cases = np.maximum(0, season1 + season2 + endemic + np.random.poisson(8, 104))
events = {13: "Flu vaccine rollout", 60: "Flu vaccine rollout"}  # week index -> label
df = pd.DataFrame(
    {
        ONSET_DATE: np.tile(weeks, 3),
        CASE_TYPE: np.repeat(["Confirmed", "Probable", "Suspect"], 104),
        CASE_COUNT: np.concatenate([np.round(base_cases * share).astype(int) for share in (0.58, 0.30, 0.12)]),
        EVENT: np.tile([events.get(i) for i in range(104)], 3),
    }
)

# Plot: reads only df and the constants above
weekly = df.groupby(ONSET_DATE, sort=False)[CASE_COUNT].sum()
cumulative = weekly.cumsum()
event_rows = df.dropna(subset=[EVENT]).drop_duplicates(subset=[ONSET_DATE])
CUM_COLOR = IMPRINT_PALETTE[3]
EVENT_COLORS = [IMPRINT_PALETTE[4], IMPRINT_PALETTE[5]]

fig = go.Figure()
for i, (case_type, rows) in enumerate(df.groupby(CASE_TYPE, sort=False)):
    fig.add_trace(
        go.Bar(
            x=rows[ONSET_DATE],
            y=rows[CASE_COUNT],
            name=str(case_type),
            marker={"color": IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], "line": {"color": PAGE_BG, "width": 0.4}},
            hovertemplate="%{fullData.name}: %{y} cases<extra></extra>",
        )
    )

# Cumulative burden line on secondary y-axis
fig.add_trace(
    go.Scatter(
        x=cumulative.index,
        y=cumulative.to_numpy(),
        name="Cumulative",
        yaxis="y2",
        mode="lines",
        line={"color": CUM_COLOR, "width": 2.5},
        hovertemplate="%{fullData.name}: %{y:,} cases<extra></extra>",
    )
)

# Intervention lines at their dates, labelled above the bars
for j, (evt_date, evt_label) in enumerate(zip(event_rows[ONSET_DATE], event_rows[EVENT], strict=True)):
    evt_color = EVENT_COLORS[j % len(EVENT_COLORS)]
    fig.add_shape(
        type="line",
        x0=evt_date,
        x1=evt_date,
        y0=0,
        y1=0.9,
        yref="paper",
        line={"color": evt_color, "width": 2, "dash": "dashdot"},
    )
    fig.add_annotation(
        x=evt_date,
        y=0.97,
        yref="paper",
        text=f"<b>{evt_label}</b>",
        showarrow=False,
        font={"size": 10, "color": evt_color, "family": "Arial"},
        bgcolor=ELEVATED_BG,
        bordercolor=evt_color,
        borderwidth=1,
        borderpad=3,
    )

fig.update_layout(
    autosize=False,
    title={
        "text": "histogram-epidemic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK, "family": "Arial"},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
        "yanchor": "top",
    },
    hovermode="x unified",
    xaxis={
        "title": {"text": ONSET_DATE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickformat": "%b %Y",
        "hoverformat": ONSET_DATE.replace("%", "%%") + ": %b %-d, %Y",
        "dtick": "M3",
        "tickangle": 0,
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": INK_SOFT,
        "spikedash": "dot",
    },
    yaxis={
        "title": {"text": CASE_COUNT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": False,
        "range": [0, weekly.max() * 1.25],
    },
    yaxis2={
        "title": {"text": "Cumulative Cases", "font": {"size": 12, "color": CUM_COLOR}},
        "tickfont": {"size": 10, "color": CUM_COLOR},
        "overlaying": "y",
        "tickmode": "auto",
        "nticks": 4,
        "side": "right",
        "showgrid": False,
        "zeroline": False,
        "rangemode": "tozero",
    },
    barmode="stack",
    bargap=0,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial"},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "orientation": "h",
        "traceorder": "normal",
        "yanchor": "bottom",
        "y": 1.01,
        "xanchor": "center",
        "x": 0.5,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 80, "r": 80, "t": 80, "b": 65},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
