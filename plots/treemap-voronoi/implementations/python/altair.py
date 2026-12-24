""" anyplot.ai
treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LIGHT_INK, DARK_INK = "#F0EFE8", "#1A1A17"

# Imprint palette: one hue per group, items take shades of it
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_SHARE = 3.0  # cells with at least this share (%) carry name and share
ITERATIONS = 400
CIRCLE_SIDES = 160


def clip(poly, a, b):
    """Keep the part of a polygon where a·x <= b (Sutherland-Hodgman, one half-plane)."""
    out = []
    for p, q in zip(poly, np.roll(poly, -1, axis=0), strict=True):
        fp, fq = a @ p - b, a @ q - b
        if fp <= 0:
            out.append(p)
        if fp * fq < 0:
            out.append(p + (q - p) * fp / (fp - fq))
    return np.array(out).reshape(-1, 2)


def area_centroid(poly):
    """Signed-area formula: area and centroid of a simple polygon."""
    if len(poly) < 3:
        return 0.0, poly.mean(axis=0) if len(poly) else np.zeros(2)
    x, y = poly[:, 0], poly[:, 1]
    cross = x * np.roll(y, -1) - np.roll(x, -1) * y
    area = cross.sum() / 2
    if abs(area) < 1e-12:
        return 0.0, poly.mean(axis=0)
    cx = ((x + np.roll(x, -1)) * cross).sum() / (6 * area)
    cy = ((y + np.roll(y, -1)) * cross).sum() / (6 * area)
    return abs(area), np.array([cx, cy])


def power_cells(region, sites, weights):
    """Power diagram of weighted sites, each cell clipped by one half-plane per other site."""
    cells = []
    for i, (s, w) in enumerate(zip(sites, weights, strict=True)):
        cell = region
        for j, (t, v) in enumerate(zip(sites, weights, strict=True)):
            if i != j and len(cell):
                cell = clip(cell, 2 * (t - s), t @ t - s @ s - v + w)
        cells.append(cell)
    return cells


def voronoi_treemap(region, values, rng):
    """Iterative weighted Voronoi layout: Lloyd moves plus weight adaptation to target areas."""
    region_area, _ = area_centroid(region)
    targets = np.asarray(values, dtype=float) / np.sum(values) * region_area
    lo, hi = region.min(axis=0), region.max(axis=0)
    edges = np.roll(region, -1, axis=0) - region
    sites = []
    while len(sites) < len(targets):
        p = rng.uniform(lo, hi)
        if np.all(edges[:, 0] * (p - region)[:, 1] - edges[:, 1] * (p - region)[:, 0] > 0):
            sites.append(p)
    sites = np.array(sites)
    weights = np.full(len(targets), 1e-6)
    for _ in range(ITERATIONS):
        cells = power_cells(region, sites, weights)
        stats = [area_centroid(c) for c in cells]
        areas = np.array([a for a, _ in stats])
        sites = np.array([c if a > 0 else s for (a, c), s in zip(stats, sites, strict=True)])
        weights = np.maximum(weights + (targets - areas) * 0.6, 1e-9)
        dist = np.sqrt(((sites[:, None] - sites[None]) ** 2).sum(-1)) + np.eye(len(sites)) * 1e9
        weights = np.minimum(weights, (dist.min(axis=1) ** 2) * 0.95 + weights.min())
    return power_cells(region, sites, weights)


def shade(hex_color, t):
    """Mix a hex colour toward black (t < 0) or white (t > 0)."""
    rgb = np.array([int(hex_color[k : k + 2], 16) for k in (1, 3, 5)], dtype=float)
    mixed = rgb + (255 - rgb) * t if t > 0 else rgb * (1 + t)
    return "#" + "".join(f"{round(c):02X}" for c in mixed)


def luminance(hex_color):
    """WCAG relative luminance of a hex colour."""
    c = np.array([int(hex_color[k : k + 2], 16) for k in (1, 3, 5)]) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(c @ [0.2126, 0.7152, 0.0722])


# Columns: set these to your table's column names
ENTERPRISE = "Farm enterprise"  # role: group
PRODUCT = "Product"  # role: item
SALES = "Annual sales (thousand EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("farm_sales.csv")
products = {
    "Vegetables": {"Potatoes": 142, "Carrots": 64, "Onions": 48, "Cabbage": 31, "Leeks": 22, "Beetroot": 15},
    "Fruit": {"Apples": 118, "Strawberries": 76, "Pears": 34, "Cherries": 27, "Plums": 14},
    "Dairy": {"Raw milk": 196, "Cheese": 88, "Butter": 25, "Yogurt": 19},
    "Arable crops": {"Wheat": 104, "Barley": 52, "Rapeseed": 41, "Oats": 23},
    "Livestock": {"Beef": 92, "Pork": 57, "Poultry": 33, "Lamb": 18},
    "Farm shop": {"Eggs": 46, "Bread": 29, "Honey": 12, "Preserves": 9},
}
df = pd.DataFrame(
    [(group, item, value) for group, items in products.items() for item, value in items.items()],
    columns=[ENTERPRISE, PRODUCT, SALES],
)

# Plot: reads only df and the constants above
rng = np.random.default_rng(106)
angles = np.linspace(0, 2 * np.pi, CIRCLE_SIDES, endpoint=False)
circle = np.column_stack([np.cos(angles), np.sin(angles)])

data = df.dropna(subset=[ENTERPRISE, PRODUCT, SALES])
data = data[data[SALES] > 0]
groups = list(dict.fromkeys(data[ENTERPRISE]))
group_totals = data.groupby(ENTERPRISE, sort=False)[SALES].sum()
group_cells = voronoi_treemap(circle, group_totals[groups].to_numpy(), rng)
total_sales = data[SALES].sum()

features, group_features, labels = [], [], []
for g, (group, region) in enumerate(zip(groups, group_cells, strict=True)):
    rows = data[data[ENTERPRISE] == group].sort_values(SALES, ascending=False)
    cells = voronoi_treemap(region, rows[SALES].to_numpy(), rng)
    steps = np.linspace(-0.28, 0.42, len(rows)) if len(rows) > 1 else np.zeros(1)
    group_features.append(
        {
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [np.vstack([region, region[:1]]).tolist()]},
            "properties": {"group": group},
        }
    )
    for (_, row), cell, t in zip(rows.iterrows(), cells, steps, strict=True):
        fill = shade(IMPRINT_PALETTE[g], t)
        share = row[SALES] / total_sales * 100
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [np.vstack([cell, cell[:1]]).tolist()]},
                "properties": {
                    "group": group,
                    "item": row[PRODUCT],
                    "fill": fill,
                    "share": f"{share:.1f}%",
                    "sales": float(row[SALES]),
                },
            }
        )
        if share >= LABEL_SHARE:
            cx, cy = area_centroid(cell)[1]
            ink = DARK_INK if luminance(fill) > 0.2 else LIGHT_INK
            labels.append({"x": cx, "y": cy, "text": f"{row[PRODUCT]}\n{share:.1f}%", "ink": ink})

label_df = pd.DataFrame(labels, columns=["x", "y", "text", "ink"])
projection = {"type": "identity", "reflectY": True}

group_fill = (
    alt.Chart(alt.Data(values=group_features))
    .mark_geoshape(strokeWidth=0)
    .encode(
        color=alt.Color(
            "properties.group:N",
            title=ENTERPRISE,
            scale=alt.Scale(domain=groups, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                orient="bottom",
                direction="horizontal",
                columns=3,
                symbolType="square",
                symbolSize=300,
                columnPadding=24,
                offset=14,
            ),
        )
    )
    .project(**projection)
)

item_cells = (
    alt.Chart(alt.Data(values=features))
    .mark_geoshape(stroke=PAGE_BG, strokeWidth=1.2)
    .encode(fill=alt.Fill("properties.fill:N", scale=None))
    .project(**projection)
)

# Invisible top layer: it carries the tooltip, so the borders and labels below cannot block the pointer
hover_cells = (
    alt.Chart(alt.Data(values=features))
    .mark_geoshape(fill=INK, fillOpacity=0, strokeWidth=0)
    .encode(
        tooltip=[
            alt.Tooltip("properties.group:N", title=ENTERPRISE),
            alt.Tooltip("properties.item:N", title=PRODUCT),
            alt.Tooltip("properties.sales:Q", title=SALES),
            alt.Tooltip("properties.share:N", title="Share of total"),
        ]
    )
    .project(**projection)
)

group_borders = (
    alt.Chart(alt.Data(values=group_features))
    .mark_geoshape(filled=False, stroke=PAGE_BG, strokeWidth=5.5)
    .project(**projection)
)

cell_labels = (
    alt.Chart(label_df)
    .mark_text(fontSize=11, fontWeight="bold", lineBreak="\n", lineHeight=13)
    .encode(
        longitude=alt.Longitude("x", type="quantitative"),
        latitude=alt.Latitude("y", type="quantitative"),
        text=alt.Text("text", type="nominal"),
        color=alt.Color("ink", type="nominal", scale=None),
    )
    .project(**projection)
)

title = "Mixed Farm Sales · treemap-voronoi · python · altair · anyplot.ai"
chart = (
    alt.layer(group_fill, item_cells, group_borders, cell_labels, hover_cells)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=round(16 * min(1.0, 67 / len(title))), anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK, fontWeight="bold")
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=12,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
