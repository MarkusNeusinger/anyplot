""" anyplot.ai
heatmap-loss-triangle: Actuarial Loss Development Triangle
Library: plotly 7.1.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-11-30
"""

import os
import sys


# Prevent this file (plotly.py) from shadowing the installed plotly package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p and os.path.abspath(p) != _here]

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

# Imprint palette: first position is the brand green; amber is the semantic anchor for projected values
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"

# Imprint sequential ramp for colored cells (fields stops)
imprint_seq = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
# Share of the color range where a cell is dark enough to need light text (light theme: above, dark theme: below)
TEXT_FLIP = 0.55 if THEME == "light" else 0.22

# Columns: set these to your table's column names
ACCIDENT_YEAR = "Accident year"  # role: accident_year
DEV_PERIOD = "Development period (years)"  # role: development_period
CUMULATIVE = "Cumulative claims ($)"  # role: cumulative_amount
PROJECTED = "Projected"  # role: is_projected

# Data: replace this block with your own table, for example df = pd.read_csv("triangle.csv")
np.random.seed(42)
n_years = 10
first_year = 2015
growth = [2.50, 1.60, 1.30, 1.15, 1.08, 1.05, 1.03, 1.02, 1.01]

first_claims = np.array([4200, 4500, 4800, 5100, 5500, 5800, 6200, 6500, 6900, 7300], dtype=float)
first_claims += np.random.normal(0, 200, n_years)
first_claims = np.round(first_claims / 100) * 100

amounts = np.full((n_years, n_years), np.nan)
amounts[:, 0] = first_claims
for col in range(1, n_years):
    amounts[:, col] = amounts[:, col - 1] * (growth[col - 1] + np.random.normal(0, 0.02, n_years))
amounts = np.round(amounts, 0)

rows, cols = np.indices(amounts.shape)
df = pd.DataFrame(
    {
        ACCIDENT_YEAR: first_year + rows.ravel(),
        DEV_PERIOD: cols.ravel() + 1,
        CUMULATIVE: amounts.ravel(),
        PROJECTED: (cols >= n_years - rows).ravel(),
    }
)

# Plot: reads only df and the constants above
values = df.pivot_table(index=ACCIDENT_YEAR, columns=DEV_PERIOD, values=CUMULATIVE, sort=False)
projected = df.pivot_table(index=ACCIDENT_YEAR, columns=DEV_PERIOD, values=PROJECTED, sort=False).to_numpy() > 0
n_rows, n_cols = values.shape
z = values.to_numpy()
z_min, z_max = np.nanmin(z), np.nanmax(z)

# Age-to-age development factors from the observed cells (volume-weighted chain ladder)
observed = np.where(projected, np.nan, z)
later = observed[:, 1:]
earlier = np.where(np.isnan(later), np.nan, observed[:, :-1])
dev_factors = np.nansum(later, axis=0) / np.nansum(earlier, axis=0)

fig = go.Figure()
fig.add_trace(
    go.Heatmap(
        z=z,
        x=list(range(n_cols)),
        y=list(range(n_rows)),
        colorscale=imprint_seq,
        zmin=z_min,
        zmax=z_max,
        xgap=1,
        ygap=1,
        colorbar={
            "title": {"text": CUMULATIVE, "font": {"size": 12, "color": INK}},
            "tickfont": {"size": 11, "color": INK_SOFT},
            "thickness": 14,
            "len": 0.75,
            "tickformat": ",.0f",
            "outlinecolor": INK_SOFT,
            "outlinewidth": 1,
        },
        customdata=np.dstack(
            [np.repeat(values.index.to_numpy()[:, None], n_cols, axis=1), np.tile(values.columns, (n_rows, 1))]
        ),
        hovertemplate="Accident year: %{customdata[0]}<br>Development period: %{customdata[1]}<br>Claims: $%{z:,.0f}<extra></extra>",
    )
)

# Legend swatches for the two regions (dummy traces, nothing drawn in the plot area)
for label, color, line_color in [
    ("Actual (observed)", IMPRINT_PALETTE[0], INK_SOFT),
    ("Projected (est. IBNR)", ANYPLOT_AMBER, INK_SOFT),
]:
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            name=label,
            marker={"symbol": "square", "size": 12, "color": color, "line": {"color": line_color, "width": 1}},
        )
    )

# Cell value labels: dark ink on light cells, light ink on dark cells; actual values bold, projected regular
annotations = []
for i in range(n_rows):
    for j in range(n_cols):
        share = (z[i, j] - z_min) / (z_max - z_min)
        needs_light_text = share > TEXT_FLIP if THEME == "light" else share < TEXT_FLIP
        annotations.append(
            {
                "x": j,
                "y": i,
                "text": f"{z[i, j]:,.0f}" if projected[i, j] else f"<b>{z[i, j]:,.0f}</b>",
                "showarrow": False,
                "font": {"size": 10, "color": "#F0EFE8" if needs_light_text else "#1A1A17"},
            }
        )

# Development factors row below the x-axis, each one between the two periods it links
for k, factor in enumerate(dev_factors):
    annotations.append(
        {
            "x": (k + 1) / n_cols,
            "y": -0.20,
            "xref": "paper",
            "yref": "paper",
            "text": f"{factor:.3f}",
            "showarrow": False,
            "font": {"size": 11, "color": INK_SOFT},
            "xanchor": "center",
        }
    )
annotations.append(
    {
        "x": -0.01,
        "y": -0.20,
        "xref": "paper",
        "yref": "paper",
        "text": "<b>Age-to-age<br>factors</b>",
        "showarrow": False,
        "font": {"size": 11, "color": INK_SOFT},
        "xanchor": "right",
    }
)

# Projected cells get an amber tint
shapes = [
    {
        "type": "rect",
        "x0": j - 0.5,
        "x1": j + 0.5,
        "y0": i - 0.5,
        "y1": i + 0.5,
        "line": {"width": 0},
        "fillcolor": "rgba(221,204,119,0.22)",
        "layer": "above",
    }
    for i, j in zip(*np.nonzero(projected), strict=True)
]

# Staircase along the latest evaluation diagonal: right edge of the observed cells in every row
edge = [(np.nonzero(~projected[i])[0].max() + 0.5, i) for i in range(n_rows)]
path = f"M {edge[0][0]},-0.5"
for edge_x, i in edge:
    path += f" L {edge_x},{i - 0.5} L {edge_x},{i + 0.5}"
shapes.append({"type": "path", "path": path, "line": {"color": INK, "width": 2.5, "dash": "dash"}, "layer": "above"})

fig.update_layout(
    autosize=False,
    title={
        "text": "heatmap-loss-triangle · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": DEV_PERIOD, "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "tickvals": list(range(n_cols)),
        "ticktext": [str(p) for p in values.columns],
        "showgrid": False,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": ACCIDENT_YEAR, "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "tickvals": list(range(n_rows)),
        "ticktext": [str(y) for y in values.index],
        "autorange": "reversed",
        "showgrid": False,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    legend={
        "orientation": "h",
        "x": 0,
        "y": 1.02,
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 12, "color": INK},
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    shapes=shapes,
    annotations=annotations,
    margin={"l": 75, "r": 95, "t": 90, "b": 110},
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
