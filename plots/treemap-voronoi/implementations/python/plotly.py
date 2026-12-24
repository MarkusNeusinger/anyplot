""" anyplot.ai
treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_DARK = "#1A1A17"  # label ink on light fills, both themes
INK_LIGHT = "#F0EFE8"  # label ink on dark fills, both themes

# Imprint palette: one hue family per group, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_MIN_SHARE = 0.022  # cells below this share of the total stay unlabeled
CIRCLE_SIDES = 720  # the bounding circle, a polygon with so many sides that its outline reads as smooth
CANVAS = 600  # square canvas in plotly pixels (saved at scale 4)
MARGIN_SIDE, MARGIN_TOP, MARGIN_BOTTOM = 20, 70, 70
PLOT_PX = min(CANVAS - 2 * MARGIN_SIDE, CANVAS - MARGIN_TOP - MARGIN_BOTTOM)  # side of the square plot area
VIEW_HALF = 1.02  # half-width of the visible data range
LABEL_CLEARANCE_PX = 4  # gap kept between a label's text box and the borders of its cell
CHAR_WIDTH_EM = 0.62  # average glyph width of the label font, in em
LAYOUT_SEED = 7  # fixed seed so the layout is reproducible
MAX_AREA_ERROR = 0.005  # stop once the absolute area errors sum to 0.5 % of the region


def clip_half_plane(poly, normal, offset):
    """Keep the part of a convex polygon where normal · p <= offset (Sutherland-Hodgman)."""
    if len(poly) == 0:
        return poly
    side = poly @ normal - offset
    kept = []
    for k in range(len(poly)):
        p, q, sp, sq = poly[k], poly[(k + 1) % len(poly)], side[k], side[(k + 1) % len(poly)]
        if sp <= 0:
            kept.append(p)
        if sp * sq < 0:
            kept.append(p + (q - p) * sp / (sp - sq))
    return np.array(kept).reshape(-1, 2)


def polygon_area_centroid(poly):
    """Shoelace area and centroid of a simple polygon."""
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
    """Power-diagram cells inside a convex region: one half-plane cut per other site."""
    cells = []
    for i in range(len(sites)):
        cell = region
        for j in range(len(sites)):
            if i != j and len(cell):
                normal = 2 * (sites[j] - sites[i])
                offset = sites[j] @ sites[j] - sites[i] @ sites[i] - weights[j] + weights[i]
                cell = clip_half_plane(cell, normal, offset)
        cells.append(cell)
    return cells


def voronoi_treemap_level(region, values, seed, lloyd_steps=80, iterations=600):
    """Weighted Voronoi layout: Lloyd moves plus weight updates until every area matches its share."""
    rng = np.random.default_rng(seed)
    region_area, _ = polygon_area_centroid(region)
    targets = np.asarray(values, dtype=float) / np.sum(values) * region_area
    if len(targets) == 1:
        return [region]
    lo, hi = region.min(axis=0), region.max(axis=0)
    sites = []
    while len(sites) < len(targets):
        p = rng.uniform(lo, hi)
        edges = np.roll(region, -1, axis=0) - region
        offsets = p - region
        if np.all(edges[:, 0] * offsets[:, 1] - edges[:, 1] * offsets[:, 0] >= 0):
            sites.append(p)
    sites = np.array(sites)
    weights = np.zeros(len(targets))
    for step in range(iterations):
        cells = power_cells(region, sites, weights)
        stats = [polygon_area_centroid(c) for c in cells]
        areas = np.array([a for a, _ in stats])
        if step >= lloyd_steps and np.abs(areas - targets).sum() <= MAX_AREA_ERROR * region_area:
            break
        if step < lloyd_steps:
            sites = np.array([c if a > 0 else s for (a, c), s in zip(stats, sites, strict=True)])
        weights += 0.6 * (targets - areas)
        weights -= weights.mean()
        # keep every site inside its own cell: w_i - w_j <= |s_i - s_j|^2
        dist2 = ((sites[:, None] - sites[None]) ** 2).sum(axis=-1)
        np.fill_diagonal(dist2, np.inf)
        weights = np.minimum(weights, (weights[None, :] + dist2).min(axis=1))
    return power_cells(region, sites, weights)


def label_position(cell, centroid, half_w, half_h, clearance):
    """Point in a convex cell nearest its centroid where a half_w x half_h box clears every edge by `clearance`."""
    a, b = cell, np.roll(cell, -1, axis=0)
    edge = b - a
    normals = np.column_stack([-edge[:, 1], edge[:, 0]]) / np.linalg.norm(edge, axis=1)[:, None]
    if ((a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]).sum()) < 0:
        normals = -normals  # make the normals point into the cell
    corners = np.array([[sx * half_w, sy * half_h] for sx in (-1, 1) for sy in (-1, 1)])
    lo, hi = cell.min(axis=0), cell.max(axis=0)
    grid = np.array([[x, y] for x in np.linspace(lo[0], hi[0], 41) for y in np.linspace(lo[1], hi[1], 41)])
    # clearance of the box around each candidate: the smallest distance of its corners to any edge
    dist = ((grid[:, None, None, :] + corners[None, :, None, :] - a[None, None]) * normals[None, None]).sum(axis=-1)
    slack = dist.min(axis=(1, 2))
    fits = slack >= clearance
    if fits.any():
        return grid[fits][np.argmin(((grid[fits] - centroid) ** 2).sum(axis=1))]
    return grid[np.argmax(slack)]


def mix_hex(hex_color, target, t):
    """Blend a hex colour toward a target RGB tuple by fraction t."""
    rgb = np.array([int(hex_color[k : k + 2], 16) for k in (1, 3, 5)], dtype=float)
    mixed = rgb + (np.array(target, dtype=float) - rgb) * t
    return "#" + "".join(f"{int(round(v)):02X}" for v in mixed)


def relative_luminance(hex_color):
    """WCAG relative luminance of a hex colour."""
    channels = np.array([int(hex_color[k : k + 2], 16) / 255 for k in (1, 3, 5)])
    linear = np.where(channels <= 0.04045, channels / 12.92, ((channels + 0.055) / 1.055) ** 2.4)
    return float(linear @ np.array([0.2126, 0.7152, 0.0722]))


# Columns: set these to your table's column names
CATEGORY = "Spending category"  # role: group
SERVICE = "Visitor service"  # role: item
SPENDING = "Visitor spending (million EUR per year)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("visitor_spending.csv")
budget = {
    "Accommodation": {"Hotels": 412, "Holiday rentals": 236, "Campsites": 88, "B&Bs": 71, "Hostels": 54},
    "Food & Drink": {"Restaurants": 298, "Cafés & bars": 142, "Groceries": 96, "Street food": 38},
    "Transport": {"Flights": 265, "Car hire": 112, "Rail & coach": 84, "Ferries": 61, "Local transit": 29},
    "Shopping": {"Fashion": 93, "Souvenirs": 69, "Duty free": 52, "Local crafts": 37},
    "Activities": {"Wellness & spa": 87, "Guided tours": 72, "Water sports": 64, "Golf": 42, "Hiking & cycling": 31},
    "Attractions": {"Theme parks": 104, "Museums": 58, "Heritage sites": 46, "Nature parks": 33},
}
df = pd.DataFrame(
    [(category, service, amount) for category, items in budget.items() for service, amount in items.items()],
    columns=[CATEGORY, SERVICE, SPENDING],
)

# Plot: reads only df and the constants above
cells_df = df.dropna(subset=[CATEGORY, SERVICE, SPENDING])
cells_df = cells_df[cells_df[SPENDING] > 0]
total = cells_df[SPENDING].sum()
group_totals = cells_df.groupby(CATEGORY, sort=False)[SPENDING].sum()

angles = np.linspace(0, 2 * np.pi, CIRCLE_SIDES, endpoint=False)
circle = np.column_stack([np.cos(angles), np.sin(angles)])
group_regions = voronoi_treemap_level(circle, group_totals.to_numpy(), LAYOUT_SEED)

fig = go.Figure()
UNIT_PER_PX = 2 * VIEW_HALF / PLOT_PX
for g, (category, region) in enumerate(zip(group_totals.index, group_regions, strict=True)):
    base = IMPRINT_PALETTE[g]
    items = cells_df[cells_df[CATEGORY] == category].sort_values(SPENDING, ascending=False)
    item_cells = voronoi_treemap_level(region, items[SPENDING].to_numpy(), LAYOUT_SEED + g + 1)
    half = max(1, int(np.ceil((len(items) - 1) / 2)))
    for k, (row, cell) in enumerate(zip(items.itertuples(index=False), item_cells, strict=True)):
        level = (k + 1) // 2 / half
        fill = (
            base
            if k == 0
            else mix_hex(base, (255, 255, 255), 0.5 * level)
            if k % 2
            else mix_hex(base, (26, 26, 23), 0.35 * level)
        )
        share = row[2] / total
        closed = np.vstack([cell, cell[:1]])
        fig.add_trace(
            go.Scatter(
                x=closed[:, 0],
                y=closed[:, 1],
                mode="lines",
                fill="toself",
                fillcolor=fill,
                line={"color": PAGE_BG, "width": 1, "simplify": False},
                name=f"{category} · {group_totals[category] / total:.0%}",
                legendgroup=str(category),
                showlegend=k == 0,
                hoveron="fills",
                text=f"<b>{row[1]}</b><br>{category}<br>{SPENDING}: {row[2]:,.0f} · {share:.1%}",
                hoverinfo="text",
            )
        )
        area, centroid = polygon_area_centroid(cell)
        if share >= LABEL_MIN_SHARE:
            size = float(np.clip(np.sqrt(area) * 26, 8, 15))
            ink = INK_DARK if relative_luminance(fill) > 0.2 else INK_LIGHT
            name_text, share_text = str(row[1]), f"{share:.1%}"
            half_w = max(len(name_text), len(share_text)) * CHAR_WIDTH_EM * size / 2 * UNIT_PER_PX
            half_h = 2 * 1.2 * size / 2 * UNIT_PER_PX
            x, y = label_position(cell, centroid, half_w, half_h, LABEL_CLEARANCE_PX * UNIT_PER_PX)
            # a text trace in the cell's legend group, so a legend click hides label and cell together
            fig.add_trace(
                go.Scatter(
                    x=[x],
                    y=[y],
                    mode="text",
                    text=f"{name_text}<br><b>{share_text}</b>",
                    textposition="middle center",
                    textfont={"size": size, "color": ink},
                    legendgroup=str(category),
                    showlegend=False,
                    hoverinfo="skip",
                )
            )
    closed_region = np.vstack([region, region[:1]])
    fig.add_trace(
        go.Scatter(
            x=closed_region[:, 0],
            y=closed_region[:, 1],
            mode="lines",
            line={"color": PAGE_BG, "width": 4, "simplify": False},
            legendgroup=str(category),
            hoverinfo="skip",
            showlegend=False,
        )
    )

closed_circle = np.vstack([circle, circle[:1]])
fig.add_trace(
    go.Scatter(
        x=closed_circle[:, 0],
        y=closed_circle[:, 1],
        mode="lines",
        line={"color": INK_SOFT, "width": 1.5, "simplify": False},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Style
title = "Visitor Spending · treemap-voronoi · python · plotly · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))
fig.update_layout(
    autosize=False,
    width=CANVAS,
    height=CANVAS,
    margin={"l": MARGIN_SIDE, "r": MARGIN_SIDE, "t": MARGIN_TOP, "b": MARGIN_BOTTOM},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": title,
        "font": {"size": title_size, "color": INK},
        "subtitle": {
            "text": f"{SPENDING}: {total:,.0f} in total · cell area = share of total",
            "font": {"size": 11, "color": INK_SOFT},
        },
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={"visible": False, "range": [-VIEW_HALF, VIEW_HALF]},
    yaxis={"visible": False, "range": [-VIEW_HALF, VIEW_HALF], "scaleanchor": "x", "scaleratio": 1},
    legend={
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "y": -0.01,
        "yanchor": "top",
        "entrywidth": 0.3,
        "entrywidthmode": "fraction",
        "font": {"size": 10, "color": INK_SOFT},
        "title": {"text": CATEGORY, "side": "top center", "font": {"size": 10, "color": INK}},
        "bgcolor": "rgba(0,0,0,0)",
    },
    template="plotly_white",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=CANVAS, height=CANVAS, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
