""" anyplot.ai
treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Legend, LegendItem, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LABEL_DARK = "#1A1A17"  # label ink on light fills, both themes
LABEL_LIGHT = "#F0EFE8"  # label ink on dark fills, both themes

# Imprint palette: all eight positions, one hue family per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYOUT_SEED = 42  # fixed seed for the initial seed positions, so the layout is reproducible
CIRCLE_SIDES = 240  # the bounding circle as a many-sided polygon
AREA_TOLERANCE = 0.005  # summed absolute area error per level, as a share of the divided area
LABEL_MIN_PT = 26  # smallest cell label; cells that cannot hold it stay unlabeled
LABEL_FALLBACK_SHARE = 0.02  # cells with at least this share of the total are labeled even when off-center
W, H = 3200, 1800
BORDER_LEFT, BORDER_RIGHT, BORDER_TOP, BORDER_BOTTOM = 40, 40, 150, 50


def clip_half_plane(poly, normal, offset):
    """Keep the part of a convex polygon where point · normal <= offset."""
    side = poly @ normal - offset
    if (side <= 0).all() or len(poly) == 0:
        return poly
    kept = []
    for k in range(len(poly)):
        p, q, sp, sq = poly[k], poly[(k + 1) % len(poly)], side[k], side[(k + 1) % len(poly)]
        if sp <= 0:
            kept.append(p)
        if (sp <= 0) != (sq <= 0):
            kept.append(p + (q - p) * sp / (sp - sq))
    return np.array(kept).reshape(-1, 2)


def area_centroid(poly):
    """Signed shoelace area and centroid of a polygon."""
    if len(poly) < 3:
        return 0.0, None
    x, y = poly[:, 0], poly[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cross = x * y1 - x1 * y
    area = cross.sum() / 2
    if abs(area) < 1e-12:
        return 0.0, None
    return area, np.array([((x + x1) * cross).sum(), ((y + y1) * cross).sum()]) / (6 * area)


def power_cells(region, seeds, weights):
    """Power-diagram cells inside a convex region: one half-plane cut per other seed."""
    cells = []
    for i in range(len(seeds)):
        cell = region
        for j in range(len(seeds)):
            if j != i:
                offset = (seeds[j] @ seeds[j] - seeds[i] @ seeds[i] - weights[j] + weights[i]) / 2
                cell = clip_half_plane(cell, seeds[j] - seeds[i], offset)
        cells.append(cell)
    return cells


def voronoi_treemap_level(region, values, rng, max_iter=3000):
    """Lloyd-style weighted Voronoi iteration until every cell area matches its share of the region."""
    total, _ = area_centroid(region)
    targets = values / values.sum() * total
    lo, hi = region.min(axis=0), region.max(axis=0)
    edges = np.roll(region, -1, axis=0) - region
    candidates = lo + rng.random((40 * len(values) + 200, 2)) * (hi - lo)
    rel = candidates[:, None, :] - region[None, :, :]
    inside = (edges[None, :, 0] * rel[:, :, 1] - edges[None, :, 1] * rel[:, :, 0] >= 0).all(axis=1)
    seeds = candidates[inside][: len(values)]
    weights = np.zeros(len(values))
    for _ in range(max_iter):
        cells = power_cells(region, seeds, weights)
        stats = [area_centroid(c) for c in cells]
        areas = np.array([a for a, _ in stats])
        if np.abs(areas - targets).sum() <= AREA_TOLERANCE * total:
            break
        seeds = np.array([c if c is not None else s for (_, c), s in zip(stats, seeds, strict=True)])
        weights = weights + 0.6 * (targets - areas) / np.pi
        gaps = ((seeds[:, None] - seeds[None]) ** 2).sum(axis=-1)
        np.fill_diagonal(gaps, np.inf)
        weights = weights - weights.min()
        weights = np.minimum(weights, 0.98 * (weights[None, :] + gaps).min(axis=1))
    return cells, areas / total


def shade(hex_color, t):
    """Tint (t > 0, toward white) or shade (t < 0, toward black) one Imprint hue."""
    rgb = np.array([int(hex_color[k : k + 2], 16) for k in (1, 3, 5)], dtype=float)
    mixed = rgb + (255 - rgb) * t if t > 0 else rgb * (1 + t)
    return "#" + "".join(f"{round(v):02X}" for v in mixed)


def luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    c = np.array([int(hex_color[k : k + 2], 16) / 255 for k in (1, 3, 5)])
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(c @ [0.2126, 0.7152, 0.0722])


def wrap_name(name, width=11):
    """Break a long name at the space nearest its middle."""
    if len(name) <= width or " " not in name:
        return name
    spaces = [k for k, ch in enumerate(name) if ch == " "]
    cut = min(spaces, key=lambda k: abs(k - len(name) / 2))
    return name[:cut] + "\n" + name[cut + 1 :]


def chord_width(poly, y):
    """Horizontal width of a convex polygon along the line at height y."""
    xs = [
        p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
        for p, q in zip(poly, np.roll(poly, -1, axis=0), strict=True)
        if (p[1] - y) * (q[1] - y) < 0
    ]
    return max(xs) - min(xs) if len(xs) >= 2 else 0.0


def box_fits(poly, cx, cy, half_w, half_h):
    """True when the box around (cx, cy) lies inside a counter-clockwise convex polygon."""
    corners = np.array([(cx + sx * half_w, cy + sy * half_h) for sx in (-1, 1) for sy in (-1, 1)])
    edges = np.roll(poly, -1, axis=0) - poly
    rel = corners[:, None, :] - poly[None, :, :]
    return bool((edges[None, :, 0] * rel[:, :, 1] - edges[None, :, 1] * rel[:, :, 0] >= 0).all())


# Columns: set these to your table's column names
GROUP = "Service area"  # role: group
ITEM = "Cost centre"  # role: item
BUDGET = "Annual budget (million EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("hospital_budget.csv")
budget = {
    "Inpatient Care": {
        "Internal Medicine": 142,
        "Surgical Wards": 118,
        "Intensive Care": 96,
        "Cardiology": 74,
        "Oncology": 68,
        "Neurology": 41,
    },
    "Operating Theatres": {"Theatre Staff": 70, "Anaesthesia": 45, "Theatre Equipment": 23},
    "Pharmacy & Supplies": {"Medicines": 88, "Medical Devices": 52, "Blood Products": 14, "Sterile Supplies": 12},
    "Outpatient & Emergency": {"Emergency Department": 62, "Outpatient Clinics": 48, "Day Surgery": 27, "Dialysis": 19},
    "Diagnostics": {"Radiology": 44, "Laboratory Medicine": 38, "Pathology": 17, "Nuclear Medicine": 11},
    "Facilities": {"Building Maintenance": 30, "Energy": 26, "Cleaning": 21, "Catering": 18},
    "Administration & IT": {"IT Systems": 34, "Finance & HR": 22, "Patient Records": 13, "Quality & Safety": 8},
}
df = pd.DataFrame(
    [(group, item, value) for group, items in budget.items() for item, value in items.items()],
    columns=[GROUP, ITEM, BUDGET],
)

# Plot: reads only df and the constants above
rng = np.random.default_rng(LAYOUT_SEED)
rows = df.dropna(subset=[BUDGET])
rows = rows[rows[BUDGET] > 0]
group_totals = rows.groupby(GROUP, sort=False)[BUDGET].sum()
groups = list(group_totals.index)
grand_total = group_totals.sum()

angles = np.linspace(0, 2 * np.pi, CIRCLE_SIDES, endpoint=False)
circle = np.column_stack([np.cos(angles), np.sin(angles)])
group_cells, _ = voronoi_treemap_level(circle, group_totals.to_numpy(dtype=float), rng)

cell_rows = []
for g, (group, region) in enumerate(zip(groups, group_cells, strict=True)):
    members = rows[rows[GROUP] == group].sort_values(BUDGET, ascending=False)
    item_cells, _ = voronoi_treemap_level(region, members[BUDGET].to_numpy(dtype=float), rng)
    tints = np.linspace(-0.3, 0.45, len(members)) if len(members) > 1 else [0.0]
    for (_, row), cell, t in zip(members.iterrows(), item_cells, tints, strict=True):
        cell_rows.append(
            {
                "xs": cell[:, 0].tolist(),
                "ys": cell[:, 1].tolist(),
                "cell": cell,
                "group": group,
                "item": row[ITEM],
                "value": row[BUDGET],
                "share": f"{row[BUDGET] / grand_total:.1%}",
                "fill": shade(IMPRINT_PALETTE[g], t),
            }
        )
cells_df = pd.DataFrame(cell_rows)

# Figure: equal data units per pixel on both axes, so the circle stays round
frame_w = W - BORDER_LEFT - BORDER_RIGHT
frame_h = H - BORDER_TOP - BORDER_BOTTOM
y_half = 1.02
px_per_unit = frame_h / (2 * y_half)
x_start = -1.4
title = "Hospital Operating Budget · treemap-voronoi · python · bokeh · anyplot.ai"
p = figure(
    width=W,
    height=H,
    title=title,
    x_range=Range1d(x_start, x_start + frame_w / px_per_unit),
    y_range=Range1d(-y_half, y_half),
    toolbar_location=None,
    tools="",
    min_border_left=BORDER_LEFT,
    min_border_right=BORDER_RIGHT,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    outline_line_color=None,
)
p.axis.visible = False
p.grid.visible = False

# Group regions underneath carry the legend; item cells fill them; group borders on top
legend_items = []
for g, (group, region) in enumerate(zip(groups, group_cells, strict=True)):
    base = p.patch(region[:, 0], region[:, 1], fill_color=IMPRINT_PALETTE[g], line_color=PAGE_BG, line_width=2)
    legend_items.append(LegendItem(label=f"{group}  {group_totals[group] / grand_total:.0%}", renderers=[base]))

items_renderer = p.patches(
    xs="xs",
    ys="ys",
    source=ColumnDataSource(cells_df.drop(columns="cell")),
    fill_color="fill",
    line_color=PAGE_BG,
    line_width=3,
    hover_line_color=INK,
    hover_line_width=5,
    hover_fill_color="fill",
)
p.patches(
    xs=[r[:, 0].tolist() for r in group_cells],
    ys=[r[:, 1].tolist() for r in group_cells],
    fill_color=None,
    line_color=PAGE_BG,
    line_width=12,
    line_join="round",
)
p.add_tools(
    HoverTool(
        renderers=[items_renderer],
        tooltips=[(GROUP, "@group"), (ITEM, "@item"), (BUDGET, "@value{0,0}"), ("Share of total", "@share")],
    )
)

# Labels: name and share inside every cell wide enough to hold them
labels = []
for _, cell_row in cells_df.iterrows():
    area, (cx, cy) = area_centroid(cell_row["cell"])
    text = f"{wrap_name(str(cell_row['item']))}\n{cell_row['share']}"
    lines = text.split("\n")
    for size_pt in range(int(np.clip(np.sqrt(area) * px_per_unit / 9.5, LABEL_MIN_PT, 34)), LABEL_MIN_PT - 1, -2):
        text_w = 0.6 * size_pt * 1.333 * max(len(s) for s in lines) / px_per_unit
        half_h = 0.62 * size_pt * 1.333 * len(lines) / px_per_unit
        if min(chord_width(cell_row["cell"], cy - half_h), chord_width(cell_row["cell"], cy + half_h)) > text_w * 1.1:
            break
    else:
        # Fallback for cells that carry a share worth naming: wrap harder and move off the centroid
        if cell_row["value"] / grand_total < LABEL_FALLBACK_SHARE:
            continue
        lo, hi = cell_row["cell"].min(axis=0), cell_row["cell"].max(axis=0)
        spots = [(x, y) for x in np.linspace(lo[0], hi[0], 81) for y in np.linspace(lo[1], hi[1], 81)]
        spots.sort(key=lambda s: (s[0] - cx) ** 2 + (s[1] - cy) ** 2)
        placed = None
        for size_pt in (LABEL_MIN_PT, LABEL_MIN_PT - 2, LABEL_MIN_PT - 4):
            for wrapped in (wrap_name(str(cell_row["item"])), str(cell_row["item"]).replace(" ", "\n")):
                lines = f"{wrapped}\n{cell_row['share']}".split("\n")
                half_w = 0.5 * 0.55 * size_pt * 1.333 * max(len(s) for s in lines) / px_per_unit
                half_h = 0.5 * 1.15 * size_pt * 1.333 * len(lines) / px_per_unit
                placed = next((s for s in spots if box_fits(cell_row["cell"], s[0], s[1], half_w, half_h)), None)
                if placed is not None:
                    text, (cx, cy) = "\n".join(lines), placed
                    break
            if placed is not None:
                break
        if placed is None:
            continue
    ink = LABEL_LIGHT if luminance(cell_row["fill"]) < 0.2 else LABEL_DARK
    labels.append({"x": cx, "y": cy, "text": text, "size": f"{size_pt}pt", "ink": ink})
p.text(
    x="x",
    y="y",
    text="text",
    source=ColumnDataSource(pd.DataFrame(labels)),
    text_font_size="size",
    text_color="ink",
    text_align="center",
    text_baseline="middle",
    text_line_height=1.15,
)

# Style
p.title.text_font_size = f"{round(50 * 67 / len(title))}pt" if len(title) > 67 else "50pt"
p.title.text_color = INK
p.title.align = "center"
legend = Legend(items=legend_items, title=GROUP, location="center_right", margin=120)
legend.label_text_font_size = "34pt"
legend.title_text_font_size = "36pt"
legend.title_text_color = INK
legend.label_text_color = INK_SOFT
legend.glyph_height = 52
legend.glyph_width = 52
legend.label_standoff = 20
legend.spacing = 22
legend.padding = 36
legend.background_fill_color = ELEVATED_BG
legend.border_line_color = INK_SOFT
legend.border_line_alpha = 0.4
p.add_layout(legend, "center")

# Save
output_file(f"plot-{THEME}.html", title=title)
save(p)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
