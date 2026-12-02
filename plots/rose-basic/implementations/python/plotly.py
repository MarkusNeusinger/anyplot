""" anyplot.ai
rose-basic: Basic Rose Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks): coloured bars on the page, single-polarity continuous data
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
MONTH = "Month"  # role: category
RAINFALL = "Rainfall (mm)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("rainfall.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        RAINFALL: [92, 74, 60, 45, 32, 18, 12, 22, 48, 75, 98, 105],
    }
)

# Plot: reads only df and the constants above
top = df[RAINFALL].max()
tick_step = max(5 * round(top / 20), 1)
tick_values = list(range(tick_step, int(top) + 1, tick_step))

fig = go.Figure()
fig.add_trace(
    go.Barpolar(
        r=df[RAINFALL],
        theta=df[MONTH],
        width=0.9,
        marker={
            "color": df[RAINFALL],
            "colorscale": SEQ_MARKS,
            "cmin": 0,
            "cmax": top,
            "line": {"color": PAGE_BG, "width": 2},
        },
        hovertemplate="<b>%{theta}</b><br>" + RAINFALL + ": %{r}<extra></extra>",
    )
)

# Style
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={
        "text": "rose-basic · python · plotly · anyplot.ai",
        "font": {"size": 26, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    polar={
        "bgcolor": PAGE_BG,
        "hole": 0.08,
        "angularaxis": {
            "tickfont": {"size": 20, "color": INK_SOFT},
            "direction": "clockwise",
            "rotation": 90,
            "gridcolor": GRID,
            "linecolor": INK_SOFT,
        },
        "radialaxis": {
            "tickfont": {"size": 15, "color": INK_SOFT},
            "gridcolor": GRID,
            "linecolor": INK_SOFT,
            "angle": 285,
            "tickmode": "array",
            "tickvals": tick_values,
            "ticktext": [f"{v} mm" for v in tick_values],
            "range": [0, top * 1.05],
        },
    },
    showlegend=False,
    margin={"l": 60, "r": 60, "t": 90, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
