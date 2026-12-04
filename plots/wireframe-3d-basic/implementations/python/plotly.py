""" anyplot.ai
wireframe-3d-basic: Basic 3D Wireframe Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: 81/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint diverging ramp for marks: height is a signed deviation around z=0, grey midpoint keeps lines visible
imprint_div = [[0.0, "#AE3030"], [0.5, "#6B6A63" if THEME == "light" else "#686762"], [1.0, "#4467A3"]]

# Columns: set these to your table's column names
X = "X position"  # role: x
Y = "Y position"  # role: y
Z = "Height (z)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("surface.csv")
# One row per grid vertex; the ripple function z = sin(sqrt(x^2 + y^2)) on a 24x24 grid
grid_x, grid_y = np.meshgrid(np.linspace(-5, 5, 24), np.linspace(-5, 5, 24))
df = pd.DataFrame({X: grid_x.ravel(), Y: grid_y.ravel(), Z: np.sin(np.hypot(grid_x, grid_y)).ravel()})

# Plot
heights = df.pivot_table(index=Y, columns=X, values=Z)
xs, ys = heights.columns.to_numpy(), heights.index.to_numpy()
zmax = np.nanmax(np.abs(heights.to_numpy()))
hover = "<b>Point</b><br>X: %{x:.2f}<br>Y: %{y:.2f}<br>Z: %{z:.3f}<extra></extra>"

fig = go.Figure()

# Lines along the x-direction (rows), height-mapped via the diverging scale
for i, y_value in enumerate(ys):
    z_values = heights.iloc[i, :].to_numpy()
    fig.add_trace(
        go.Scatter3d(
            x=xs,
            y=np.full(len(xs), y_value),
            z=z_values,
            mode="lines",
            line={
                "color": z_values,
                "colorscale": imprint_div,
                "showscale": False,
                "width": 3.5,
                "cmin": -zmax,
                "cmax": zmax,
            },
            showlegend=False,
            hovertemplate=hover,
        )
    )

# Lines along the y-direction (columns) - the last one carries the shared colorbar
for j, x_value in enumerate(xs):
    z_values = heights.iloc[:, j].to_numpy()
    is_last = j == len(xs) - 1
    fig.add_trace(
        go.Scatter3d(
            x=np.full(len(ys), x_value),
            y=ys,
            z=z_values,
            mode="lines",
            line={
                "color": z_values,
                "colorscale": imprint_div,
                "showscale": is_last,
                "width": 3.5,
                "cmin": -zmax,
                "cmax": zmax,
                "colorbar": {
                    "title": {"text": "Height", "font": {"size": 14, "color": INK}},
                    "tickfont": {"size": 11, "color": INK_SOFT},
                    "outlinecolor": INK_SOFT,
                    "outlinewidth": 1,
                    "bgcolor": ELEVATED_BG,
                    "len": 0.6,
                    "thickness": 18,
                    "x": 0.9,
                }
                if is_last
                else None,
            },
            showlegend=False,
            hovertemplate=hover,
        )
    )

axis_style = {
    "tickfont": {"size": 11, "color": INK_SOFT},
    "gridcolor": GRID,
    "zerolinecolor": INK_SOFT,
    "linecolor": INK_SOFT,
    "backgroundcolor": PAGE_BG,
}
fig.update_layout(
    autosize=False,
    title={
        "text": "wireframe-3d-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    scene={
        "xaxis": {"title": {"text": X, "font": {"size": 14, "color": INK}}, **axis_style},
        "yaxis": {"title": {"text": Y, "font": {"size": 14, "color": INK}}, **axis_style},
        "zaxis": {"title": {"text": Z, "font": {"size": 14, "color": INK}}, **axis_style},
        "camera": {"eye": {"x": 1.55, "y": 1.55, "z": 0.95}},  # ~30° elevation, ~45° azimuth
        "aspectmode": "cube",
        "domain": {"x": [0.05, 0.85], "y": [0.1, 0.92]},
    },
    annotations=[
        {
            "text": "z = sin(√(x² + y²))",
            "font": {"size": 12, "color": INK_SOFT},
            "x": 0.5,
            "y": 0.93,
            "xref": "paper",
            "yref": "paper",
            "showarrow": False,
        }
    ],
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 20, "r": 60, "t": 60, "b": 20},
)

# Save PNG (3200x1800) and interactive HTML
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
