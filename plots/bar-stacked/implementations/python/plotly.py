"""anyplot.ai
bar-stacked: Stacked Bar Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


def text_on(fill):
    """Return near-black or off-white, whichever has the higher contrast on the fill."""
    channels = [int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return "#1A1A17" if (lum + 0.05) / 0.05 >= 1.05 / (lum + 0.05) else "#FAF8F1"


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
    {
        QUARTER: quarters * len(revenue_by_line),
        PRODUCT_LINE: [line for line in revenue_by_line for _ in quarters],
        REVENUE: [v for values in revenue_by_line.values() for v in values],
    }
)

# Plot: reads only df and the constants above
totals = df.groupby(QUARTER, sort=False)[REVENUE].sum()
growth = totals.pct_change() * 100

fig = go.Figure()
for i, (line, rows) in enumerate(df.groupby(PRODUCT_LINE, sort=False)):
    fill = IMPRINT_PALETTE[i]
    fig.add_trace(
        go.Bar(
            name=str(line),
            x=rows[QUARTER],
            y=rows[REVENUE],
            marker={"color": fill, "line": {"color": PAGE_BG, "width": 1}},
            text=rows[REVENUE],
            textposition="inside",
            insidetextanchor="middle",
            textfont={"size": 11, "color": text_on(fill)},
            customdata=rows[REVENUE].to_numpy() / totals[rows[QUARTER]].to_numpy(),
            hovertemplate="<b>%{fullData.name}</b><br>%{x}<br>$%{y}K (%{customdata:.0%} of quarter)<extra></extra>",
        )
    )

# Total (and change on the previous quarter) above each complete stack
for quarter, total in totals.items():
    label = f"<b>${total:,.0f}K</b>"
    if pd.notna(growth[quarter]):
        label += f"<br><span style='font-size:10px'>{growth[quarter]:+.1f}% QoQ</span>"
    fig.add_annotation(
        x=quarter, y=total, yanchor="bottom", yshift=4, text=label, showarrow=False, font={"size": 11, "color": INK}
    )

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 80, "r": 110, "t": 60, "b": 60},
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
        "range": [0, totals.max() * 1.18],
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    barmode="stack",
    bargap=0.35,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "title": {"text": PRODUCT_LINE, "font": {"size": 11, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 1.02,
        "xanchor": "left",
        "y": 1,
        "yanchor": "top",
        # Plain key: hiding a component would leave the totals and growth annotations stale
        "itemclick": False,
        "itemdoubleclick": False,
    },
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
