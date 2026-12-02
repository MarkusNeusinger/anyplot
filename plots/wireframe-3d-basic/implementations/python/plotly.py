"""anyplot.ai
wireframe-3d-basic: Basic 3D Wireframe Plot
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-04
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
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: the first categorical colour, kept for reference by the style guide
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging marks ramp: height is a signed deviation around z=0, drawn as lines
imprint_div = [[0.0, "#AE3030"], [0.5, "#6B6A63" if THEME == "light" else "#686762"], [1.0, "#4467A3"]]

# Column constants
X = "Radius (x)"  # role: x
Y = "Radius (y)"  # role: y
Z = "Height (z)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("surface.csv")
# One row per grid point of the ripple function z = sin(sqrt(x^2 + y^2)) on a 24x24 grid
grid = np.linspace(-5, 5, 24)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), Z: np.sin(np.hypot(gx, gy)).ravel()})

# Plot
surface = df.pivot(index=Y, columns=X, values=Z)
xs, ys, zs = surface.columns.to_numpy(), surface.index.to_numpy(), surface.to_numpy()
zlim = np.nanmax(np.abs(zs))

fig = go.Figure()

# Lines along the x-direction (rows) and the y-direction (columns), coloured by height
for i in range(len(ys)):
    fig.add_trace(
        go.Scatter3d(
            x=xs,
            y=np.full(len(xs), ys[i]),
            z=zs[i, :],
            mode="lines",
            line={
                "color": zs[i, :],
                "colorscale": imprint_div,
                "showscale": False,
                "width": 3.5,
                "cmin": -zlim,
                "cmax": zlim,
            },
            showlegend=False,
            hovertemplate="<b>Point</b><br>X: %{x:.2f}<br>Y: %{y:.2f}<br>Z: %{z:.3f}<extra></extra>",
        )
    )

# The last column line carries the shared colorbar
for j in range(len(xs)):
    is_last = j == len(xs) - 1
    fig.add_trace(
        go.Scatter3d(
            x=np.full(len(ys), xs[j]),
            y=ys,
            z=zs[:, j],
            mode="lines",
            line={
                "color": zs[:, j],
                "colorscale": imprint_div,
                "showscale": is_last,
                "width": 3.5,
                "cmin": -zlim,
                "cmax": zlim,
                "colorbar": {
                    "title": {"text": "Height", "font": {"size": 14, "color": INK}},
                    "tickfont": {"size": 11, "color": INK_SOFT},
                    "outlinecolor": INK_SOFT,
                    "outlinewidth": 1,
                    "bgcolor": ELEVATED_BG,
                    "len": 0.6,
                    "thickness": 18,
                    "x": 0.87,
                }
                if is_last
                else None,
            },
            showlegend=False,
            hovertemplate="<b>Point</b><br>X: %{x:.2f}<br>Y: %{y:.2f}<br>Z: %{z:.3f}<extra></extra>",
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
        "camera": {"eye": {"x": 1.65, "y": 1.65, "z": 1.0}},  # ~30° elevation, ~45° azimuth
        "aspectmode": "cube",
        "domain": {"x": [0.02, 0.84], "y": [0.0, 0.94]},
    },
    annotations=[
        {
            "text": "z = sin(√(x² + y²))",
            "font": {"size": 12, "color": INK_SOFT},
            "x": 0.5,
            "y": 0.97,
            "yanchor": "top",
            "xref": "paper",
            "yref": "paper",
            "showarrow": False,
        }
    ],
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 10, "r": 60, "t": 50, "b": 10},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
