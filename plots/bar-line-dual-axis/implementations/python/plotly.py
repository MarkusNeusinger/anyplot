""" anyplot.ai
bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: position 1 for the columns, position 2 for the line
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: period
REQUESTS = "Service requests received (thousands)"  # role: bar_value
RESOLVED = "Closed within 3 days (%)"  # role: line_value

# Data: replace this block with your own table, for example df = pd.read_csv("service_requests.csv")
df = pd.DataFrame(
    {
        MONTH: pd.date_range("2025-01-01", periods=12, freq="MS"),
        REQUESTS: [38.2, 35.6, 44.9, 52.3, 58.7, 63.1, 66.4, 61.8, 54.2, 49.5, 42.7, 40.3],
        RESOLVED: [81.4, 83.0, 78.6, 74.2, 71.5, 69.8, 68.3, 72.9, 76.4, 79.1, 82.6, 84.0],
    }
)

# Plot: reads only df and the constants above
bar_color = IMPRINT_PALETTE[0]
line_color = IMPRINT_PALETTE[1]
bar_top = df[REQUESTS].max()
line_low, line_high = df[RESOLVED].min(), df[RESOLVED].max()
line_pad = (line_high - line_low) * 0.15 or 1
# One evenly spaced slot per period, in the table's order, whether the periods are dates or text
periods = df[MONTH].dt.strftime("%b %Y") if pd.api.types.is_datetime64_any_dtype(df[MONTH]) else df[MONTH].astype(str)

fig = go.Figure()
fig.add_trace(
    go.Bar(
        x=periods,
        y=df[REQUESTS],
        name=REQUESTS,
        marker=dict(color=bar_color, line=dict(color=PAGE_BG, width=1)),
        hovertemplate="%{x}<br>%{y:.1f} thousand requests<extra></extra>",
    )
)
fig.add_trace(
    go.Scatter(
        x=periods,
        y=df[RESOLVED],
        name=RESOLVED,
        yaxis="y2",
        mode="lines+markers",
        line=dict(color=line_color, width=3.5),
        marker=dict(size=12, color=line_color, line=dict(color=PAGE_BG, width=2)),
        hovertemplate="%{x}<br>%{y:.1f}% closed within 3 days<extra></extra>",
    )
)

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=80, r=80, t=60, b=60),
    title=dict(text="bar-line-dual-axis · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    bargap=0.3,
    hovermode="x unified",
    xaxis=dict(
        title=dict(text=MONTH, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        type="category",
        categoryorder="trace",
        showgrid=False,
        showline=True,
        linecolor=INK_SOFT,
        ticks="",
    ),
    yaxis=dict(
        title=dict(text=REQUESTS, font=dict(size=12, color=bar_color)),
        tickfont=dict(size=10, color=bar_color),
        range=[0, bar_top * 1.12],
        showgrid=True,
        gridcolor=GRID,
        zeroline=False,
        showline=False,
    ),
    yaxis2=dict(
        title=dict(text=RESOLVED, font=dict(size=12, color=line_color)),
        tickfont=dict(size=10, color=line_color),
        ticksuffix="%",
        tickmode="auto",
        nticks=8,
        overlaying="y",
        side="right",
        range=[line_low - line_pad, line_high + line_pad],
        showgrid=False,
        zeroline=False,
        showline=False,
    ),
    legend=dict(
        orientation="h",
        x=0.5,
        xanchor="center",
        y=1.0,
        yanchor="bottom",
        bgcolor="rgba(0,0,0,0)",
        font=dict(size=10, color=INK_SOFT),
    ),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
