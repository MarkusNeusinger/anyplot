""" anyplot.ai
funnel-basic: Basic Funnel Chart
Library: plotly 7.1.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-24
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
BAND = "rgba(26,26,23,0.05)" if THEME == "light" else "rgba(240,239,232,0.05)"

# Imprint palette: all eight positions, one per stage in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Segment text: dark on the light fills, light on the blue and red fills, same in both themes
SEGMENT_TEXT = ["#1A1A17", "#1A1A17", "#FAF8F1", "#1A1A17", "#FAF8F1"]

# Columns: set these to your table's column names
STAGE = "Life stage"  # role: stage
VALUE = "Eggs"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("funnel.csv")
df = pd.DataFrame(
    {
        STAGE: ["Laid", "Hatched", "Fledged", "Alive after one year", "Returned to breed"],
        VALUE: [1460, 1190, 870, 320, 190],
    }
)

# Plot: reads only df and the constants above
fig = go.Figure(
    go.Funnel(
        y=df[STAGE],
        x=df[VALUE],
        textposition="inside",
        textinfo="value+percent initial",
        textfont={"size": 12, "color": SEGMENT_TEXT[: len(df)]},
        marker={"color": IMPRINT_PALETTE[: len(df)], "line": {"width": 1, "color": PAGE_BG}},
        connector={"fillcolor": BAND, "line": {"color": INK_SOFT, "width": 1, "dash": "dot"}},
    )
)

# Style
fig.update_layout(
    title={
        "text": "Tern Eggs · funnel-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    yaxis={
        "title": {"text": STAGE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    xaxis={
        "title": {"text": VALUE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    autosize=False,
    margin={"l": 100, "r": 40, "t": 60, "b": 50},
    showlegend=False,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
