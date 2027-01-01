""" anyplot.ai
bump-basic: Basic Bump Chart
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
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

# Imprint palette: all eight positions, one per entity in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PORT = "Seaport"  # role: entity
YEAR = "Year"  # role: period
RANK = "Rank by cargo (invented seaports)"  # role: rank

# Data: replace this block with your own table, for example df = pd.read_csv("rankings.csv")
years = ["2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024"]
ranks_by_port = {
    "Tessmouth": [3, 3, 2, 1, 1, 1, 1, 1],
    "Dravenholm": [1, 1, 1, 2, 2, 2, 3, 2],
    "Brennastad": [2, 2, 3, 3, 3, 3, 2, 3],
    "Marrenport": [4, 4, 4, 4, 5, 5, 6, 6],
    "Corrimouth": [5, 5, 5, 5, 4, 4, 5, 5],
    "Zellhaven": [6, 6, 6, 6, 6, 6, 4, 4],
}
df = pd.DataFrame(
    {
        PORT: [port for port, ranks in ranks_by_port.items() for _ in ranks],
        YEAR: years * len(ranks_by_port),
        RANK: [rank for ranks in ranks_by_port.values() for rank in ranks],
    }
)

# Plot: reads only df and the constants above
n_periods = df[YEAR].nunique()
x_end = n_periods - 1 + 0.25  # the grid stops just past the last markers; names sit beyond it
fig = go.Figure()
for i, (port, rows) in enumerate(df.groupby(PORT, sort=False)):
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    fig.add_trace(
        go.Scatter(
            x=rows[YEAR],
            y=rows[RANK],
            mode="lines+markers",
            name=str(port),
            line={"width": 4, "color": color},
            marker={"size": 13, "color": color, "line": {"width": 2, "color": PAGE_BG}},
            showlegend=False,
            hovertemplate=f"<b>{port}</b><br>%{{x}}: #%{{y}}<extra></extra>",
        )
    )
    # Direct label at the end of the line
    last = rows.iloc[-1]
    fig.add_annotation(
        x=x_end,  # category index: annotations read strings as numbers
        xshift=8,
        y=last[RANK],
        text=f"<b>{port}</b>",
        showarrow=False,
        xanchor="left",
        font={"size": 12, "color": INK},
    )

title = "bump-basic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.02, "xanchor": "left"},
    xaxis={
        "type": "category",
        "range": [-0.25, x_end],
        "title": {"text": YEAR, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "linecolor": INK_SOFT,
        "tickcolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": RANK, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "autorange": "reversed",
        "tickmode": "linear",
        "tick0": 1,
        "dtick": 1,
        "gridcolor": GRID,
        "gridwidth": 1,
        "showgrid": True,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    margin={"r": 40 + 8 * df[PORT].str.len().max(), "t": 60, "l": 80, "b": 60},
    hoverlabel={"font_size": 12, "bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT},
    font={"color": INK},
)

# PNG: static export at 3200 x 1800
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)

# HTML: add a range slider for exploring periods (interactive only)
fig.update_xaxes(rangeslider={"visible": True, "bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT, "thickness": 0.06})
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn", config={"scrollZoom": True, "displayModeBar": True})
