"""anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PRODUCT = "Product Category"  # role: x_category
REGION = "Sales Region"  # role: y_category
SALES = "Sales ($K)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
_products = ["Electronics", "Clothing", "Food", "Sports"]
_regions = ["North", "South", "East", "West", "Central"]
_base = np.array([85, 60, 45, 55])
_sales = _base[:, None] + np.random.randint(-18, 22, size=(len(_products), len(_regions)))
df = pd.DataFrame(
    {
        PRODUCT: np.repeat(_products, len(_regions)),
        REGION: _regions * len(_products),
        SALES: _sales.ravel().astype(float),
    }
)

# Plot
MAX_LABELS = 30  # a larger table labels only its tallest bars
HALF = 0.27  # half bar width, leaves a gap between neighbouring bars
DARK_TEXT, LIGHT_TEXT = "#1A1A17", "#FAF8F1"

# Colour follows the table's product order; depth follows the mean, so the tallest group stands at the back
color_of = {prod: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, prod in enumerate(df[PRODUCT].unique())}
products = list(df.groupby(PRODUCT)[SALES].mean().sort_values().index)
regions = list(df[REGION].unique())
z_max = np.nanmax(df[SALES]) * 1.1
label_floor = df[SALES].nlargest(MAX_LABELS).min()

# A label sits on the line of sight through its lid's centre, a little nearer the camera: it lands on the lid
# in the picture and is never hidden by the bar's own front face
EYE = {"x": -1.5, "y": -0.95, "z": 1.65}
ASPECT = {"x": 0.9, "y": 1.3, "z": 0.7}
spans = {"x": len(products), "y": len(regions), "z": z_max}
toward_eye = {a: EYE[a] / (ASPECT[a] / spans[a]) * 0.02 for a in "xyz"}


def luminance(hex_color):
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def text_on(hex_color):
    dark = (luminance(hex_color) + 0.05) / (luminance(DARK_TEXT) + 0.05)
    light = (luminance(LIGHT_TEXT) + 0.05) / (luminance(hex_color) + 0.05)
    return DARK_TEXT if dark >= light else LIGHT_TEXT


# Cube faces as triangles over 8 corner vertices
FACE_I = [0, 0, 4, 4, 0, 0, 2, 2, 0, 0, 1, 1]
FACE_J = [1, 2, 5, 6, 1, 5, 3, 7, 3, 7, 2, 6]
FACE_K = [2, 3, 6, 7, 5, 4, 7, 6, 7, 4, 6, 5]

AXIS = {
    "tickfont": {"size": 13, "color": INK_SOFT},
    "gridcolor": GRID_COLOR,
    "backgroundcolor": PAGE_BG,
    "showbackground": True,
    "linecolor": INK_SOFT,
    "showgrid": True,
}

fig = go.Figure()

for p_idx, prod in enumerate(products):
    xs, ys, zs, hover = [], [], [], []
    ii, jj, kk = [], [], []
    lx, ly, lz, lt = [], [], [], []
    for _, row in df[df[PRODUCT] == prod].dropna(subset=[SALES]).iterrows():
        xi, yi, h = p_idx, regions.index(row[REGION]), row[SALES]
        n = len(xs)
        xs.extend([xi - HALF, xi + HALF, xi + HALF, xi - HALF] * 2)
        ys.extend([yi - HALF, yi - HALF, yi + HALF, yi + HALF] * 2)
        zs.extend([0] * 4 + [h] * 4)
        hover.extend([f"{prod}, {row[REGION]}<br>{SALES}: {h:g}"] * 8)
        ii.extend(v + n for v in FACE_I)
        jj.extend(v + n for v in FACE_J)
        kk.extend(v + n for v in FACE_K)
        if h >= label_floor:
            lx.append(xi + toward_eye["x"])
            ly.append(yi + toward_eye["y"])
            lz.append(h + toward_eye["z"])
            lt.append(f"{h:g}")

    color = color_of[prod]
    fig.add_trace(
        go.Mesh3d(
            x=xs,
            y=ys,
            z=zs,
            i=ii,
            j=jj,
            k=kk,
            color=color,
            opacity=1.0,
            name=prod,
            legendgroup=prod,
            showlegend=True,
            flatshading=True,
            hovertext=hover,
            hoverinfo="text",
            lighting={"ambient": 0.85, "diffuse": 0.35, "specular": 0.0, "roughness": 1.0, "fresnel": 0.0},
            lightposition={"x": 0, "y": 0, "z": 100},
        )
    )
    # Value labels stand on their own lids and share the product's legend group, so the legend hides both
    fig.add_trace(
        go.Scatter3d(
            x=lx,
            y=ly,
            z=lz,
            mode="text",
            textposition="middle center",
            text=lt,
            textfont={"size": 12, "color": text_on(color), "family": "Arial Black, Arial, sans-serif"},
            legendgroup=prod,
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "bar-3d-categorical · python · plotly · anyplot.ai",
        "font": {"size": 20, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.98,
        "yanchor": "top",
    },
    scene={
        "xaxis": {
            **AXIS,
            "title": {"text": PRODUCT, "font": {"size": 15, "color": INK}},
            "ticktext": products,
            "tickvals": list(range(len(products))),
            "range": [-0.6, len(products) - 0.4],
        },
        "yaxis": {
            **AXIS,
            "title": {"text": REGION, "font": {"size": 15, "color": INK}},
            "ticktext": regions,
            "tickvals": list(range(len(regions))),
            "range": [-0.6, len(regions) - 0.4],
        },
        "zaxis": {**AXIS, "title": {"text": SALES, "font": {"size": 15, "color": INK}}, "range": [0, z_max]},
        "aspectmode": "manual",
        "aspectratio": ASPECT,
        "camera": {"eye": EYE, "up": {"x": 0, "y": 0, "z": 1}},
        "domain": {"x": [0.12, 0.96], "y": [0.04, 0.92]},
    },
    paper_bgcolor=PAGE_BG,
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"color": INK_SOFT, "size": 12},
        "title": {"text": "Product", "font": {"color": INK, "size": 13}},
        "x": 0.02,
        "y": 0.92,
    },
    margin={"l": 0, "r": 0, "t": 50, "b": 0},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
