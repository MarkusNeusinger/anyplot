""" anyplot.ai
waffle-basic: Basic Waffle Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette - first series ALWAYS #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GRID_SIZE = 10  # standard waffle: 10x10 squares, each one 1% of the whole

# Columns
CATEGORY = "Department"  # role: category
VALUE = "Budget share (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# Budget allocation across spending categories; shares sum to 100 (one square = 1%)
df = pd.DataFrame({CATEGORY: ["Operations", "Marketing", "R&D", "HR", "Other"], VALUE: [35, 25, 22, 12, 6]})

# Plot
n_categories = len(df)
values = df[VALUE].fillna(0).to_numpy(dtype=float)

# Round shares to whole squares (largest remainder) so the grid is always filled exactly
shares = np.round(values / values.sum() * 100).astype(int)  # percent shown in legend and hover
exact = values / values.sum() * GRID_SIZE**2
squares = np.floor(exact).astype(int)
extra = np.argsort(-(exact - squares), kind="stable")[: GRID_SIZE**2 - squares.sum()]
squares[extra] += 1

# Fill the square grid block by block, starting at the top-left
category_idx = np.repeat(np.arange(n_categories), squares)
waffle_matrix = category_idx.reshape(GRID_SIZE, GRID_SIZE)[::-1]

# Hover metadata mirrors the grid so each square reports its own category and share
category_names = df[CATEGORY].astype(str).to_numpy()[waffle_matrix]
category_values = shares[waffle_matrix]

# Single Heatmap trace with a discrete colorscale: each category occupies an equal
# band so cell colors stay flat, and the colorbar doubles as a labeled legend.
discrete_colorscale = []
for idx in range(n_categories):
    discrete_colorscale.append([idx / n_categories, IMPRINT_PALETTE[idx % len(IMPRINT_PALETTE)]])
    discrete_colorscale.append([(idx + 1) / n_categories, IMPRINT_PALETTE[idx % len(IMPRINT_PALETTE)]])

fig = go.Figure(
    go.Heatmap(
        z=waffle_matrix,
        zmin=-0.5,
        zmax=n_categories - 0.5,
        colorscale=discrete_colorscale,
        xgap=5,
        ygap=5,
        text=category_names,
        customdata=category_values,
        hovertemplate="<b>%{text}</b><br>%{customdata}% of total<extra></extra>",
        showscale=True,
        colorbar={
            "thickness": 22,
            "len": 0.75,
            "x": 1.03,
            "xanchor": "left",
            "y": 0.5,
            "yanchor": "middle",
            "tickmode": "array",
            "tickvals": list(range(n_categories)),
            "ticktext": [f"{cat} — {val}%" for cat, val in zip(df[CATEGORY], shares, strict=True)],
            "ticks": "",
            "outlinewidth": 1,
            "outlinecolor": INK_SOFT,
            "tickfont": {"size": 13, "color": INK_SOFT},
            "bgcolor": ELEVATED_BG,
        },
    )
)

fig.update_layout(
    autosize=False,
    title={
        "text": "waffle-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={"visible": False, "range": [-0.5, GRID_SIZE - 0.5], "scaleanchor": "y", "scaleratio": 1},
    yaxis={"visible": False, "range": [-0.5, GRID_SIZE - 0.5]},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 40, "r": 230, "t": 55, "b": 25},
)

# Save outputs
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
