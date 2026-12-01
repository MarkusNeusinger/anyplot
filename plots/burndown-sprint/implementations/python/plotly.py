""" anyplot.ai
burndown-sprint: Agile Sprint Burndown Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import os
import sys


# Remove this script's directory from sys.path so 'plotly' resolves to the
# installed package and not this file (which shares the package name).
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p != _script_dir]

import numpy as np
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
WEEKEND_FILL = "rgba(26,26,23,0.05)" if THEME == "light" else "rgba(240,239,232,0.05)"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # actual remaining-work line
SCOPE_COLOR = IMPRINT_PALETTE[4]  # scope change event (semantic red — risk/addition)

# Constants
AHEAD_FILL = (
    "rgba(0,158,115,0.15)" if THEME == "light" else "rgba(0,158,115,0.32)"
)  # brand green tint — ahead of schedule
BEHIND_FILL = "rgba(221,204,119,0.28)"  # amber tint — behind schedule

# Columns
DAY = "Sprint Day"  # role: day
REMAINING = "Remaining Story Points"  # role: remaining
IDEAL = "Ideal burndown"  # role: ideal
SCOPE_CHANGE = "Scope change (story points)"  # role: scope_change

# Data: replace this block with your own table, for example df = pd.read_csv("sprint.csv", parse_dates=[DAY])
# 10-working-day sprint (Jan 6-17 2025), initial scope 40 SP, +8 SP added on Jan 9
days = pd.date_range("2025-01-06", "2025-01-17", freq="D")
remaining = [40, 36, 30, 38, 30, 30, 30, 22, 14, 8, 3, 0]
df = pd.DataFrame(
    {
        DAY: days,
        REMAINING: remaining,
        # ideal: straight line from the total scope at the first day to zero on the last day
        IDEAL: [remaining[0] * (1 - i / (len(days) - 1)) for i in range(len(days))],
        SCOPE_CHANGE: [0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0],
    }
)

# Plot
dates = df[DAY].dt.strftime("%Y-%m-%d").tolist()

# Walk the step path of the actual series (hold the value, then jump on the next day) in day-index
# units, and cut it wherever it crosses the straight ideal line, so each zone ends exactly there.
day_idx = list(range(len(df)))
step = [(0.0, float(df[REMAINING].iloc[0]))]
for i in day_idx[1:]:
    step += [(float(i), float(df[REMAINING].iloc[i - 1])), (float(i), float(df[REMAINING].iloc[i]))]
path = [step[0]]
for (x0, y0), (x1, y1) in zip(step, step[1:], strict=False):
    d0 = y0 - np.interp(x0, day_idx, df[IDEAL])
    d1 = y1 - np.interp(x1, day_idx, df[IDEAL])
    if d0 * d1 < 0:
        t = d0 / (d0 - d1)
        path.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0)))
    path.append((x1, y1))
path_x = [df[DAY].iloc[0] + pd.Timedelta(days=x) for x, _ in path]
path_ideal = [float(np.interp(x, day_idx, df[IDEAL])) for x, _ in path]
path_actual = [y for _, y in path]

# Zone polygons: actual clipped to one side of the ideal, closed back along the ideal line
ahead_y = np.minimum(path_actual, path_ideal).tolist()  # green zone, actual <= ideal
behind_y = np.maximum(path_actual, path_ideal).tolist()  # amber zone, actual >= ideal
fill_x = path_x + path_x[::-1]
ahead_fill_y = ahead_y + path_ideal[::-1]
behind_fill_y = behind_y + path_ideal[::-1]
ideal_y = df[IDEAL].tolist()

# Title (46 chars — under 67-char baseline, no fontsize scaling needed)
title = "burndown-sprint · python · plotly · anyplot.ai"

# Figure
fig = go.Figure()

# Weekend shading: the band spans from the first weekend day to the end of the last one
weekend = df.loc[df[DAY].dt.day_of_week >= 5, DAY]
if not weekend.empty:
    fig.add_vrect(
        x0=weekend.min().strftime("%Y-%m-%d"),
        x1=(weekend.max() + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
        fillcolor=WEEKEND_FILL,
        layer="below",
        line_width=0,
        annotation_text="Weekend",
        annotation_position="top left",
        annotation_font={"size": 12, "color": INK_MUTED},
    )

# Ahead-of-schedule fill: closed green polygon between actual and ideal (actual < ideal)
fig.add_trace(
    go.Scatter(
        x=fill_x,
        y=ahead_fill_y,
        fill="toself",
        fillcolor=AHEAD_FILL,
        mode="none",
        name="Ahead of schedule",
        legendrank=3,
        hoverinfo="none",
        line={"color": "rgba(0,0,0,0)"},
    )
)

# Behind-schedule fill: closed amber polygon between ideal and actual (actual > ideal)
fig.add_trace(
    go.Scatter(
        x=fill_x,
        y=behind_fill_y,
        fill="toself",
        fillcolor=BEHIND_FILL,
        mode="none",
        name="Behind schedule",
        legendrank=4,
        hoverinfo="none",
        line={"color": "rgba(0,0,0,0)"},
    )
)

# Ideal burndown reference line (dashed, theme-adaptive muted)
fig.add_trace(
    go.Scatter(
        x=dates, y=ideal_y, mode="lines", name=IDEAL, legendrank=1, line={"color": INK_SOFT, "width": 2, "dash": "dash"}
    )
)

# Actual remaining work (step series — horizontal-then-vertical)
fig.add_trace(
    go.Scatter(
        x=dates,
        y=df[REMAINING],
        mode="lines+markers",
        name=REMAINING,
        legendrank=2,
        line={"color": BRAND, "width": 3.5, "shape": "hv"},
        marker={"color": BRAND, "size": 12, "symbol": "circle"},
    )
)

# Scope changes: one vertical marker on each day the total scope shifts
for _, row in df[df[SCOPE_CHANGE] != 0].iterrows():
    fig.add_vline(
        x=row[DAY].strftime("%Y-%m-%d"),
        line_width=1.5,
        line_dash="dot",
        line_color=SCOPE_COLOR,
        annotation_text=f"Scope {row[SCOPE_CHANGE]:+.0f} SP",
        annotation_position="top right",
        annotation_font={"size": 12, "color": INK},
        annotation_bgcolor=ELEVATED_BG,
        annotation_bordercolor=SCOPE_COLOR,
        annotation_borderwidth=1,
    )

# Layout
fig.update_layout(
    autosize=False,
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0, "xanchor": "left", "xref": "paper"},
    xaxis={
        "title": {"text": DAY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "tickformat": "%b %d",
        "showgrid": False,
        "showline": True,
        "mirror": False,
    },
    yaxis={
        "title": {"text": REMAINING, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": GRID,
        "rangemode": "tozero",
        "showgrid": True,
        "showline": True,
        "mirror": False,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "borderwidth": 0,
        "font": {"color": INK_SOFT, "size": 10},
        "x": 0.97,
        "y": 0.97,
        "xanchor": "right",
        "yanchor": "top",
    },
    font={"color": INK},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
