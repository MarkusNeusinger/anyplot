"""anyplot.ai
map-tile-background: Map with Tile Background
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import os
import sys


# Work around filename shadowing the altair library
sys.path.pop(0)

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Data: European landmarks with visitor counts (millions annually)
np.random.seed(42)

landmarks = {
    "name": [
        "Eiffel Tower",
        "Colosseum",
        "Sagrada Familia",
        "Big Ben",
        "Rijksmuseum",
        "Brandenburg Gate",
        "Prague Castle",
        "Schonbrunn Palace",
        "Louvre Museum",
        "Vatican Museums",
        "Alhambra",
        "Buckingham Palace",
        "Anne Frank House",
        "Acropolis",
        "Charles Bridge",
        "Manneken Pis",
        "Tower of Pisa",
        "Notre-Dame",
        "Trevi Fountain",
        "La Rambla",
    ],
    "lat": [
        48.8584,
        41.8902,
        41.4036,
        51.5007,
        52.3600,
        52.5163,
        50.0911,
        48.1845,
        48.8606,
        41.9065,
        37.1760,
        51.5014,
        52.3752,
        37.9715,
        50.0865,
        50.8450,
        43.7230,
        48.8530,
        41.9009,
        41.3809,
    ],
    "lon": [
        2.2945,
        12.4922,
        2.1744,
        -0.1246,
        4.8852,
        13.3777,
        14.4006,
        16.3122,
        2.3376,
        12.4536,
        -3.5881,
        -0.1419,
        4.8840,
        23.7257,
        14.4114,
        4.3499,
        10.3966,
        2.3499,
        12.4833,
        2.1734,
    ],
    "visitors": [7.0, 7.6, 4.5, 2.0, 2.7, 3.0, 1.9, 4.0, 9.6, 6.9, 2.7, 0.8, 1.3, 3.0, 1.5, 0.5, 5.5, 12.0, 3.5, 37.0],
    "category": [
        "Monument",
        "Historical",
        "Religious",
        "Monument",
        "Museum",
        "Monument",
        "Historical",
        "Historical",
        "Museum",
        "Museum",
        "Historical",
        "Historical",
        "Museum",
        "Historical",
        "Monument",
        "Monument",
        "Monument",
        "Religious",
        "Monument",
        "Street",
    ],
}

df = pd.DataFrame(landmarks)

zoom = 6

# Web Mercator projection: lon/lat → tile coordinates (one unit = one tile)
df["tile_x"] = (df["lon"] + 180) / 360 * (2**zoom)
df["lat_rad"] = np.radians(df["lat"])
df["tile_y"] = (1 - np.log(np.tan(df["lat_rad"]) + 1 / np.cos(df["lat_rad"])) / np.pi) / 2 * (2**zoom)

# View fitted to the data bounds: centred on the landmarks, padded, at the plot's ~2:1 aspect
view_aspect = 2.0
x_mid, y_mid = (df["tile_x"].min() + df["tile_x"].max()) / 2, (df["tile_y"].min() + df["tile_y"].max()) / 2
view_h = max(
    (df["tile_x"].max() - df["tile_x"].min()) * 1.35 / view_aspect, (df["tile_y"].max() - df["tile_y"].min()) * 1.3
)
view_w = view_h * view_aspect
x_lo, x_hi = x_mid - view_w / 2, x_mid + view_w / 2
y_lo, y_hi = y_mid - view_h / 2, y_mid + view_h / 2

# Whole tiles that cover the view
tx_min, tx_max = int(np.floor(x_lo)), int(np.ceil(x_hi)) - 1
ty_min, ty_max = int(np.floor(y_lo)), int(np.ceil(y_hi)) - 1

# Tile provider: USGS The National Map topographic tiles (public, keyless; worldwide to zoom 8).
# The tiles have no dark variant, so they are drawn translucent over the page color in both themes.
tile_base_url = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile"

tiles_df = pd.DataFrame(
    [
        {
            "url": f"{tile_base_url}/{zoom}/{ty}/{tx}",
            "x": tx - 0.003,
            "x2": tx + 1.003,
            "y": ty - 0.003,
            "y2": ty + 1.003,
        }
        for tx in range(tx_min, tx_max + 1)
        for ty in range(ty_min, ty_max + 1)
    ]
)

# Shared scales in tile units; tile y grows southward, so the y scale is reversed
x_scale = alt.Scale(domain=[x_lo, x_hi], nice=False)
y_scale = alt.Scale(domain=[y_lo, y_hi], nice=False, reverse=True)

# Layer 1: USGS tile background, each tile spanning its own cell. The tiles are opaque, so their
# small overlap leaves no seams; layer 2 washes them toward the page color.
tile_layer = (
    alt.Chart(tiles_df)
    .mark_image(aspect=False)
    .encode(
        url="url:N",
        x=alt.X("x:Q", scale=x_scale, axis=None),
        x2="x2:Q",
        y=alt.Y("y:Q", scale=y_scale, axis=None),
        y2="y2:Q",
    )
)

# Layer 2: one page-colored wash over the opaque tiles, so the map reads translucent in both themes
wash_df = pd.DataFrame({"x0": [x_lo], "x1": [x_hi], "y0": [y_lo], "y1": [y_hi]})
wash_layer = (
    alt.Chart(wash_df)
    .mark_rect(color=PAGE_BG, opacity=0.45)
    .encode(x=alt.X("x0:Q", scale=x_scale, axis=None), x2="x1:Q", y=alt.Y("y0:Q", scale=y_scale, axis=None), y2="y1:Q")
)

# Category → Imprint palette (canonical positions 1-5)
category_colors = {
    "Monument": IMPRINT_PALETTE[0],
    "Historical": IMPRINT_PALETTE[1],
    "Museum": IMPRINT_PALETTE[2],
    "Religious": IMPRINT_PALETTE[3],
    "Street": IMPRINT_PALETTE[4],
}

# Layer 2: landmark circles sized by visitors
points_layer = (
    alt.Chart(df)
    .mark_circle(opacity=0.85, stroke="#FFFFFF", strokeWidth=2)
    .encode(
        x=alt.X("tile_x:Q", scale=x_scale, axis=None),
        y=alt.Y("tile_y:Q", scale=y_scale, axis=None),
        size=alt.Size(
            "visitors:Q",
            scale=alt.Scale(domain=[0.5, 40], range=[80, 1200]),
            legend=alt.Legend(
                title="Visitors (M/year)",
                titleFontSize=14,
                labelFontSize=12,
                orient="bottom-left",
                tickCount=4,
                symbolFillColor=INK_SOFT,
            ),
        ),
        color=alt.Color(
            "category:N",
            scale=alt.Scale(domain=list(category_colors.keys()), range=list(category_colors.values())),
            legend=alt.Legend(title="Category", titleFontSize=14, labelFontSize=12, orient="top-right"),
        ),
        tooltip=[
            alt.Tooltip("name:N", title="Landmark"),
            alt.Tooltip("visitors:Q", title="Visitors (M)", format=".1f"),
            alt.Tooltip("category:N", title="Category"),
        ],
    )
)

# Layer 3: labels for top landmarks (≥10M threshold avoids cluster overlap)
labels_df = df[df["visitors"] >= 10].copy()
labels_layer = (
    alt.Chart(labels_df)
    .mark_text(align="left", dx=28, dy=-10, fontSize=13, fontWeight="bold", color=INK)
    .encode(x=alt.X("tile_x:Q", scale=x_scale, axis=None), y=alt.Y("tile_y:Q", scale=y_scale, axis=None), text="name:N")
)

# Layer 4: tile provider credit, bottom-right corner
attribution_df = pd.DataFrame(
    {
        "text": ["Basemap: USGS The National Map"],
        "x": [x_hi - 0.05],
        "y": [y_hi - 0.05],
        "x0": [x_hi - 2.3],
        "x1": [x_hi],
        "y0": [y_hi - 0.25],
        "y1": [y_hi],
    }
)
# The credit sits on a plate in the theme's elevated color, with theme ink
attribution_plate = (
    alt.Chart(attribution_df)
    .mark_rect(color=ELEVATED_BG, opacity=0.9)
    .encode(x=alt.X("x0:Q", scale=x_scale, axis=None), x2="x1:Q", y=alt.Y("y0:Q", scale=y_scale, axis=None), y2="y1:Q")
)
attribution_layer = (
    alt.Chart(attribution_df)
    .mark_text(align="right", baseline="bottom", fontSize=11, color=INK)
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), text="text:N")
)

title = "map-tile-background · python · altair · anyplot.ai"

chart = (
    alt.layer(tile_layer, wash_layer, points_layer, labels_layer, attribution_plate, attribution_layer)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            text=title,
            subtitle=[
                "European Landmarks by Annual Visitors",
                "Illustrative visitor numbers, not published statistics.",
            ],
            fontSize=16,
            subtitleFontSize=12,
            anchor="middle",
            color=INK,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=10, cornerRadius=4
    )
    .interactive()
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# A single layered chart with type="fit" saves at the target size; pad only as a safety net (never crop)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# HTML: interactive zoom/pan via .interactive()
chart.save(f"plot-{THEME}.html")
