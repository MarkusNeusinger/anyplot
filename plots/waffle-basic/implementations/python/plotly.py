"""anyplot.ai
waffle-basic: Basic Waffle Chart
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-26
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
GRID_SIZE = 10  # standard 10x10 waffle: each square is 1% of the whole

# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
VALUE = "Share of budget (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Operations", "Marketing", "R&D", "HR", "Other"],
        VALUE: [35, 25, 22, 12, 6],  # any positive amounts; shares are computed below
    }
)

# Plot: reads only df and the constants above
table = df.dropna(subset=[VALUE]).reset_index(drop=True)
n_categories = len(table)
shares = table[VALUE].to_numpy(dtype=float) / table[VALUE].sum() * 100
labels = [f"{cat} — {share:.0f}%" for cat, share in zip(table[CATEGORY], shares, strict=True)]

# Round shares to whole squares (largest remainder), so the categories fill the grid exactly
total_squares = GRID_SIZE * GRID_SIZE
exact = shares / 100 * total_squares
counts = np.floor(exact).astype(int)
extra = np.argsort(-(exact - counts), kind="stable")[: total_squares - counts.sum()]
counts[extra] += 1

# Fill bottom-up, left-to-right: one block of squares per category
category_idx = np.repeat(np.arange(n_categories), counts)
waffle_matrix = category_idx.reshape(GRID_SIZE, GRID_SIZE)[::-1]

# Hover metadata mirrors the grid so each square reports its own category and share
category_names = table[CATEGORY].astype(str).to_numpy()[waffle_matrix]
category_values = np.round(shares, 1)[waffle_matrix]

# One discrete band of the colorscale per category, so cell colors stay flat
discrete_colorscale = []
for idx in range(n_categories):
    discrete_colorscale.append([idx / n_categories, IMPRINT_PALETTE[idx % len(IMPRINT_PALETTE)]])
    discrete_colorscale.append([(idx + 1) / n_categories, IMPRINT_PALETTE[idx % len(IMPRINT_PALETTE)]])

# Single Heatmap trace (not 100+ scatter traces); the vertical colorbar doubles
# as a labeled legend (unrotated tick text, one row per category).

fig = go.Figure(
    go.Heatmap(
        z=waffle_matrix,
        zmin=-0.5,
        zmax=n_categories - 0.5,
        colorscale=discrete_colorscale,
        xgap=6,
        ygap=6,
        text=category_names,
        customdata=category_values,
        hovertemplate="<b>%{text}</b><br>%{customdata}% of total<extra></extra>",
        showscale=True,
        colorbar={
            "thickness": 26,
            "len": 0.7,
            "x": 1.06,
            "xanchor": "left",
            "y": 0.5,
            "yanchor": "middle",
            "tickmode": "array",
            "tickvals": list(range(n_categories)),
            "ticktext": labels,
            "ticks": "",
            "outlinewidth": 1,
            "outlinecolor": INK_SOFT,
            "tickfont": {"size": 13, "color": INK_SOFT},
            "bgcolor": ELEVATED_BG,
        },
    )
)

# Layout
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
    margin={"l": 40, "r": 190, "t": 70, "b": 40},
)

# Save outputs
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
