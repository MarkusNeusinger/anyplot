"""anyplot.ai
bar-stacked: Stacked Bar Chart
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-09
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
GRID = "rgba(26,26,23,0.08)" if THEME == "light" else "rgba(240,239,232,0.08)"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: category
PRODUCT_LINE = "Product line"  # role: component
REVENUE = "Revenue (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
quarters = ["Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024"]
revenue_by_line = {
    "Software": [120, 145, 160, 180],
    "Hardware": [80, 75, 90, 95],
    "Services": [45, 55, 65, 75],
    "Support": [25, 30, 35, 40],
}
df = pd.DataFrame(
    [
        {QUARTER: quarter, PRODUCT_LINE: line, REVENUE: values[i]}
        for line, values in revenue_by_line.items()
        for i, quarter in enumerate(quarters)
    ]
)

# Plot
totals = df.groupby(QUARTER, sort=False)[REVENUE].sum()
growth = totals.pct_change() * 100
share_of_quarter = df[REVENUE] / df.groupby(QUARTER, sort=False)[REVENUE].transform("sum") * 100

fig = go.Figure()
for i, (line, rows) in enumerate(df.groupby(PRODUCT_LINE, sort=False)):
    share = share_of_quarter.loc[rows.index]
    fig.add_trace(
        go.Bar(
            name=str(line),
            x=rows[QUARTER],
            y=rows[REVENUE],
            marker={"color": IMPRINT_PALETTE[i], "line": {"color": ELEVATED_BG, "width": 0.5}},
            text=rows[REVENUE],
            textposition="inside",
            textfont={"size": 10, "color": "white"},
            customdata=share,
            hovertemplate=(
                f"<b>{line}</b><br>{QUARTER}: %{{x}}<br>{REVENUE}: %{{y}}<br>Share of quarter: %{{customdata:.0f}}%"
                "<extra></extra>"
            ),
        )
    )

# Stack totals above each complete stack, with the quarter-on-quarter change beneath the total
for quarter, total in totals.items():
    change = growth.loc[quarter]
    change_text = "" if pd.isna(change) else f"<br><span style='font-size:9px;'>{change:+.1f}% QoQ</span>"
    fig.add_annotation(
        x=quarter,
        y=total,
        yanchor="bottom",
        yshift=6,
        text=f"<b>{total:g}</b>{change_text}",
        showarrow=False,
        font={"size": 11, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        borderpad=3,
    )

fig.update_layout(
    title={
        "text": "bar-stacked · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": QUARTER, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": REVENUE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "range": [0, totals.max() * 1.22],
    },
    barmode="stack",
    bargap=0.35,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "system-ui, -apple-system, sans-serif"},
    legend={
        "title": {"text": PRODUCT_LINE, "font": {"size": 11, "color": INK}},
        "orientation": "v",
        "yanchor": "top",
        "y": 1,
        "xanchor": "left",
        "x": 1.02,
        "font": {"size": 10, "color": INK},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    autosize=False,
    margin={"l": 70, "r": 110, "t": 50, "b": 55},
    width=800,
    height=450,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
