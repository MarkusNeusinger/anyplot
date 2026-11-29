""" anyplot.ai
bar-basic: Basic Bar Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 84/100 | Created: 2026-11-29
"""

import os
import sys


# Prevent self-import: remove this script's own directory from sys.path so that
# "import plotly" resolves to the installed package, not this file.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import pandas as pd
import plotly.graph_objects as go


THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: a single series takes the brand green
BRAND = "#009E73"

# Column constants
DEPARTMENT = "Product Category"  # role: category
SALES = "Sales ($)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Electronics", "Clothing", "Home & Garden", "Sports", "Books", "Toys", "Automotive", "Health"],
        SALES: [45200, 38700, 31500, 27800, 24300, 21600, 18900, 15400],
    }
)

# Plot
fig = go.Figure()
fig.add_trace(
    go.Bar(
        x=df[DEPARTMENT],
        y=df[SALES],
        marker={"color": BRAND, "line": {"color": PAGE_BG, "width": 1}},
        text=df[SALES],
        textposition="outside",
        texttemplate="$%{text:,.0f}",
        textfont={"size": 12, "color": INK},
        cliponaxis=False,
        hovertemplate="<b>%{x}</b><br>Sales: $%{y:,.0f}<extra></extra>",
    )
)

fig.update_layout(
    autosize=False,
    title={
        "text": "bar-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": DEPARTMENT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "linecolor": INK_SOFT,
        "showgrid": False,
    },
    yaxis={
        "title": {"text": SALES, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "tickprefix": "$",
        "tickformat": ",.0f",
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "range": [0, df[SALES].max() * 1.12],
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    template="plotly_white",
    bargap=0.3,
    margin={"t": 60, "b": 60, "l": 100, "r": 40},
    showlegend=False,
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
