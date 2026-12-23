""" anyplot.ai
heatmap-missingness: Missing Data Matrix (Nullity Matrix)
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: a present cell takes the brand green, a missing cell stays empty (the page)
BRAND = "#009E73"
PRESENT_COLOR = BRAND
MISSING_COLOR = PAGE_BG

# Columns: set these to your table's column names
RECORD = "Record"  # role: record
VARIABLES = [
    "Order date",
    "Store",
    "Basket total (USD)",
    "Items",
    "Payment method",
    "Discount (USD)",
    "Returned",
    "Loyalty ID",
    "Customer age",
    "Postal code",
    "Satisfaction score",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("orders.csv")
np.random.seed(42)
n_orders = 200
orders = pd.DataFrame(
    {
        RECORD: np.arange(1, n_orders + 1),
        VARIABLES[0]: pd.date_range("2026-03-02", periods=n_orders, freq="2h").strftime("%Y-%m-%d"),
        VARIABLES[1]: np.random.choice(["Harbor St", "Mill Plaza", "Northgate", "Riverside"], n_orders),
        VARIABLES[2]: np.round(np.random.gamma(3.0, 18.0, n_orders), 2),
        VARIABLES[3]: np.random.poisson(4, n_orders) + 1,
        VARIABLES[4]: np.random.choice(["Card", "Cash", "Mobile wallet", "Gift card"], n_orders),
        VARIABLES[5]: np.where(np.random.rand(n_orders) < 0.7, 0.0, np.round(np.random.uniform(2, 15, n_orders), 2)),
        VARIABLES[6]: np.random.rand(n_orders) < 0.06,
        VARIABLES[7]: [f"LY-{code:05d}" for code in np.random.randint(10000, 99999, n_orders)],
        VARIABLES[8]: np.random.randint(18, 79, n_orders),
        VARIABLES[9]: [f"{code:05d}" for code in np.random.randint(10000, 99999, n_orders)],
        VARIABLES[10]: np.random.randint(1, 6, n_orders),
    }
).astype(dict.fromkeys(VARIABLES[1:], object))
# Scattered gaps: per-variable rates of cells the till or the customer left blank
gap_rates = [0.0, 0.01, 0.02, 0.04, 0.03, 0.02, 0.05, 0.10, 0.12, 0.08, 0.30]
for name, rate in zip(VARIABLES, gap_rates, strict=True):
    orders.loc[np.random.rand(n_orders) < rate, name] = np.nan
# A loyalty-system outage: 24 consecutive orders lost every customer field
orders.loc[117:140, VARIABLES[7:]] = np.nan
df = orders

# Plot: reads only df and the constants above
present = df[VARIABLES].notna().astype(int)
present_share = present.mean()
present_per_record = present.sum(axis=1)
n_variables = len(VARIABLES)

fig = make_subplots(rows=1, cols=2, shared_yaxes=True, column_widths=[0.86, 0.14], horizontal_spacing=0.025)

fig.add_trace(
    go.Heatmap(
        z=present.to_numpy(),
        x=VARIABLES,
        y=df[RECORD],
        zmin=0,
        zmax=1,
        colorscale=[[0.0, MISSING_COLOR], [0.5, MISSING_COLOR], [0.5, PRESENT_COLOR], [1.0, PRESENT_COLOR]],
        xgap=6,
        ygap=0,
        customdata=np.where(present.to_numpy() == 1, "Present", "Missing"),
        hovertemplate=f"{RECORD} %{{y}}<br>%{{x}}: %{{customdata}}<extra></extra>",
        colorbar={
            "title": {"text": "Cell", "font": {"size": 22, "color": INK}},
            "tickvals": [0.25, 0.75],
            "ticktext": ["Missing", "Present"],
            "tickfont": {"size": 20, "color": INK_SOFT},
            "ticks": "",
            "len": 0.22,
            "thickness": 28,
            "y": 1.0,
            "yanchor": "top",
            "x": 1.01,
            "outlinecolor": INK_SOFT,
            "outlinewidth": 2,
            "bgcolor": PAGE_BG,
        },
    ),
    row=1,
    col=1,
)

fig.add_trace(
    go.Scatter(
        x=present_per_record,
        y=df[RECORD],
        mode="lines",
        line={"color": BRAND, "width": 3.2, "shape": "vhv"},
        hovertemplate=f"{RECORD} %{{y}}<br>%{{x}} of {n_variables} variables present<extra></extra>",
        showlegend=False,
    ),
    row=1,
    col=2,
)

# Share of present values printed above each column
for name, share in present_share.items():
    fig.add_annotation(
        x=name,
        y=1.0,
        xref="x",
        yref="y domain",
        yanchor="bottom",
        yshift=8,
        text=f"{share:.0%}",
        showarrow=False,
        font={"size": 22, "color": INK},
    )

# Style
title = "Gaps in Store Orders · heatmap-missingness · python · plotly · anyplot.ai"
title_size = round(32 * min(1.0, 67 / len(title)))
fig.update_layout(
    autosize=False,
    width=1600,
    height=900,
    margin={"l": 140, "r": 180, "t": 124, "b": 176},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center", "y": 0.97},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
)
fig.update_xaxes(
    tickfont={"size": 20, "color": INK_SOFT}, tickangle=-30, showgrid=False, ticks="", showline=False, row=1, col=1
)
fig.update_xaxes(
    title={"text": "Variables<br>present", "font": {"size": 22, "color": INK}},
    range=[0, n_variables + 0.5],
    tickfont={"size": 20, "color": INK_SOFT},
    showgrid=True,
    gridcolor=GRID,
    showline=True,
    linecolor=INK_SOFT,
    zeroline=False,
    nticks=3,
    row=1,
    col=2,
)
fig.update_yaxes(
    title={"text": f"{RECORD} (table order)", "font": {"size": 24, "color": INK}},
    range=[df[RECORD].max() + 0.5, df[RECORD].min() - 0.5],
    tickfont={"size": 20, "color": INK_SOFT},
    showgrid=False,
    zeroline=False,
    ticks="",
    row=1,
    col=1,
)
fig.update_yaxes(showgrid=False, zeroline=False, row=1, col=2)

# Save
fig.write_image(f"plot-{THEME}.png", width=1600, height=900, scale=2)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
