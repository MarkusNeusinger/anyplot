""" anyplot.ai
surface-basic: Basic 3D Surface Plot
Library: plotly 7.1.0 | Python 3.14.11
Quality: 80/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp (fields: the surface fills the scene), stops per theme
imprint_seq = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
X = "x value"  # role: x
Y = "y value"  # role: y
Z = "z = f(x, y)"  # role: z

# Data: replace this block with your own long table, for example df = pd.read_csv("surface.csv")
grid_x, grid_y = np.meshgrid(np.linspace(-5, 5, 40), np.linspace(-5, 5, 40))
df = pd.DataFrame(
    {
        X: grid_x.ravel(),
        Y: grid_y.ravel(),
        Z: (
            np.sin(np.sqrt(grid_x**2 + grid_y**2)) * np.cos(grid_x / 2) + 0.5 * np.exp(-0.1 * (grid_x**2 + grid_y**2))
        ).ravel(),
    }
)

# Plot
grid = df.pivot_table(index=Y, columns=X, values=Z, sort=True)
fig = go.Figure(
    data=[
        go.Surface(
            x=grid.columns,
            y=grid.index,
            z=grid.to_numpy(),
            colorscale=imprint_seq,
            hovertemplate=f"{X}: %{{x:.2f}}<br>{Y}: %{{y:.2f}}<br>{Z}: %{{z:.2f}}<extra></extra>",
            colorbar={
                "title": {"text": Z, "font": {"size": 12, "color": INK}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "len": 0.7,
                "x": 0.86,
            },
        )
    ]
)


# Style
axis_style = {
    "tickfont": {"size": 10, "color": INK_SOFT},
    "gridcolor": GRID,
    "showbackground": True,
    "backgroundcolor": PAGE_BG,
    "zerolinecolor": INK_SOFT,
}
def_title = {"font": {"size": 12, "color": INK}}
fig.update_layout(
    autosize=False,
    title={
        "text": "surface-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    scene={
        "xaxis": {**axis_style, "title": {**def_title, "text": X}},
        "yaxis": {**axis_style, "title": {**def_title, "text": Y}},
        "zaxis": {**axis_style, "title": {**def_title, "text": Z}},
        "domain": {"x": [0.0, 0.85], "y": [0.0, 1.0]},
        "camera": {"eye": {"x": 1.5, "y": 1.5, "z": 1.1}},
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 20, "r": 20, "t": 60, "b": 20},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
