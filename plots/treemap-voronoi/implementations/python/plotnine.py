""" anyplot.ai
treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os
import textwrap

import numpy as np
import pandas as pd
from matplotlib.colors import to_hex, to_rgb
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_identity,
    scale_fill_manual,
    scale_size_identity,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LABEL_INKS = ("#1A1A17", "#F0EFE8")  # the two inks a label on a fill chooses between

# Imprint palette: all eight positions, one hue per group in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYOUT_SEED = 7  # fixed seed for the initial site positions, so the layout is reproducible
ITERATIONS = 260  # relaxation steps per level of the hierarchy
CIRCLE = np.column_stack(
    [np.cos(np.linspace(0, 2 * np.pi, 240, endpoint=False)), np.sin(np.linspace(0, 2 * np.pi, 240, endpoint=False))]
)
LABEL_PT = 7.5  # font size of the cell labels
LABEL_PT_SMALL = 6.5  # fallback size for mid-size cells whose long names don't fit at LABEL_PT
PT_PER_UNIT = 2.2 * 72  # printed size of one data unit (circle radius) on the 6 in canvas


def clip_halfplane(poly, normal, offset):
    """Sutherland-Hodgman cut of a convex polygon to the half-plane poly @ normal <= offset."""
    d = poly @ normal - offset
    inside = d <= 0
    if inside.all() or not inside.any():
        return poly if inside.all() else poly[:0]
    d_next = np.roll(d, -1)
    crossing = inside != (d_next <= 0)
    t = np.divide(d, d - d_next, out=np.zeros_like(d), where=crossing)
    cut = poly + t[:, None] * (np.roll(poly, -1, axis=0) - poly)
    return np.stack([poly, cut], axis=1)[np.stack([inside, crossing], axis=1)]


def area_centroid(poly):
    """Shoelace area and centroid of a polygon."""
    x, y = poly[:, 0], poly[:, 1]
    cross = x * np.roll(y, -1) - np.roll(x, -1) * y
    area = cross.sum() / 2
    if abs(area) < 1e-12:
        return 0.0, poly.mean(axis=0) if len(poly) else np.zeros(2)
    cx = ((x + np.roll(x, -1)) * cross).sum() / (6 * area)
    cy = ((y + np.roll(y, -1)) * cross).sum() / (6 * area)
    return abs(area), np.array([cx, cy])


def power_cells(region, sites, weights):
    """Power-diagram cells of the sites inside a convex region, one half-plane cut per other site."""
    cells = []
    for i, (site, weight) in enumerate(zip(sites, weights, strict=True)):
        cell = region
        for j in np.flatnonzero(np.arange(len(sites)) != i):
            offset = sites[j] @ sites[j] - site @ site - weights[j] + weight
            cell = clip_halfplane(cell, 2 * (sites[j] - site), offset)
            if len(cell) == 0:
                break
        cells.append(cell)
    return cells


def voronoi_treemap(region, shares, rng):
    """Iterative weighted Voronoi layout: Lloyd moves of the sites plus weight updates until areas match."""
    region_area, _ = area_centroid(region)
    targets = np.asarray(shares) / np.sum(shares) * region_area
    low, high = region.min(axis=0), region.max(axis=0)
    edges = np.roll(region, -1, axis=0) - region
    sites = np.empty((0, 2))
    while len(sites) < len(targets):
        point = rng.uniform(low, high)
        offsets = point - region
        if np.all(edges[:, 0] * offsets[:, 1] - edges[:, 1] * offsets[:, 0] > 0):
            sites = np.vstack([sites, point])
    weights = np.zeros(len(targets))
    for step in range(ITERATIONS):
        measured = [area_centroid(cell) for cell in power_cells(region, sites, weights)]
        areas = np.array([a for a, _ in measured])
        if step < ITERATIONS * 0.6:
            centroids = np.array([c if a > 0 else s for (a, c), s in zip(measured, sites, strict=True)])
            sites = sites + 0.6 * (centroids - sites)
        weights = weights + 0.3 * (targets - areas)
        weights = weights - weights.mean()
    cells = power_cells(region, sites, weights)
    return cells


def mix(color, amount):
    """Blend a hex color toward white by amount (0 keeps the color)."""
    return to_hex(np.array(to_rgb(color)) * (1 - amount) + amount)


def luminance(color):
    """WCAG relative luminance of a hex color."""
    rgb = np.array(to_rgb(color))
    lin = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(lin @ [0.2126, 0.7152, 0.0722])


# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: group
CATEGORY = "Product category"  # role: item
SALES = "Monthly sales (thousand EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("store_sales.csv")
departments = {
    "Fresh Food": {
        "Fruit & Vegetables": 182,
        "Meat & Poultry": 156,
        "Dairy & Eggs": 128,
        "Bakery": 74,
        "Cheese & Deli": 66,
        "Fish & Seafood": 38,
    },
    "Grocery": {
        "Snacks & Sweets": 96,
        "Breakfast & Cereal": 48,
        "Pasta & Rice": 42,
        "Canned Goods": 35,
        "Oils & Condiments": 31,
    },
    "Beverages": {"Wine & Spirits": 71, "Soft Drinks": 64, "Beer": 58, "Coffee & Tea": 52, "Water": 29},
    "Household": {"Paper Goods": 41, "Pet Supplies": 37, "Cleaning": 33, "Kitchenware": 16},
    "Health & Beauty": {"Personal Care": 46, "Pharmacy": 28, "Baby Care": 22, "Cosmetics": 18},
    "Frozen": {"Frozen Meals": 44, "Ice Cream": 27, "Frozen Vegetables": 19},
}
df = pd.DataFrame(
    [(dept, cat, sales) for dept, cats in departments.items() for cat, sales in cats.items()],
    columns=[DEPARTMENT, CATEGORY, SALES],
)

# Plot: reads only df and the constants above
cells_df = df[df[SALES] > 0].reset_index(drop=True)
grand_total = cells_df[SALES].sum()
group_totals = cells_df.groupby(DEPARTMENT, sort=False)[SALES].sum()
group_colors = {dept: IMPRINT_PALETTE[i] for i, dept in enumerate(group_totals.index)}
layout_rng = np.random.default_rng(LAYOUT_SEED)

# Level 1: department regions inside the circle; level 2: categories inside each region
group_regions = dict(zip(group_totals.index, voronoi_treemap(CIRCLE, group_totals.to_numpy(), layout_rng), strict=True))
polygons, labels, outlines, fill_values, legend_breaks, legend_labels = [], [], [], {}, [], []
for g, (dept, members) in enumerate(cells_df.groupby(DEPARTMENT, sort=False)):
    members = members.sort_values(SALES, ascending=False)
    region = group_regions[dept]
    item_cells = voronoi_treemap(region, members[SALES].to_numpy(), layout_rng)
    outlines.append(pd.DataFrame({"x": region[:, 0], "y": region[:, 1], "poly": f"g{g}"}))
    for k, (cell, (_, row)) in enumerate(zip(item_cells, members.iterrows(), strict=True)):
        key = f"{dept} › {row[CATEGORY]}"
        fill_values[key] = mix(group_colors[dept], 0.6 * k / max(len(members) - 1, 1))
        if k == 0:
            legend_breaks.append(key)
            legend_labels.append(f"{dept}  {group_totals[dept] / grand_total:.0%}")
        polygons.append(pd.DataFrame({"x": cell[:, 0], "y": cell[:, 1], "poly": key, "fill": key}))
        _, centroid = area_centroid(cell)
        cell_edges = np.roll(cell, -1, axis=0) - cell
        # Label with the largest size and widest wrapping whose padded text box fits inside the convex cell,
        # at the centroid or, in skewed cells, nudged toward a corner; only small cells stay bare
        anchors = [centroid, *(centroid + step * (vertex - centroid) for step in (0.15, 0.3, 0.45) for vertex in cell)]
        fits = [
            (size, wrap_width, anchor)
            for size in (LABEL_PT, LABEL_PT_SMALL)
            for wrap_width in (40, 14, 10, 8, 6)
            for anchor in anchors
        ]
        for size, wrap_width, anchor in fits:
            name = textwrap.fill(str(row[CATEGORY]), wrap_width, break_long_words=False)
            text = f"{name}\n{row[SALES] / grand_total:.1%}"
            half_w = (max(len(line) for line in text.split("\n")) * 0.56 + 0.5) * size / 2 / PT_PER_UNIT
            half_h = ((text.count("\n") + 1) * 1.2 + 0.2) * size / 2 / PT_PER_UNIT
            corners = anchor + np.array([[-half_w, -half_h], [half_w, -half_h], [half_w, half_h], [-half_w, half_h]])
            offsets = corners[:, None, :] - cell[None, :, :]
            if np.all(cell_edges[:, 0] * offsets[..., 1] - cell_edges[:, 1] * offsets[..., 0] >= 0):
                fill_lum = luminance(fill_values[key])
                ink = max(
                    LABEL_INKS,
                    key=lambda c: (max(luminance(c), fill_lum) + 0.05) / (min(luminance(c), fill_lum) + 0.05),
                )
                labels.append({"x": anchor[0], "y": anchor[1], "label": text, "ink": ink, "size": size})
                break

polygon_df = pd.concat(polygons, ignore_index=True)
outline_df = pd.concat(outlines, ignore_index=True)
label_df = pd.DataFrame(labels, columns=["x", "y", "label", "ink", "size"])

plot = (
    ggplot()
    + geom_polygon(aes("x", "y", group="poly", fill="fill"), data=polygon_df, color=PAGE_BG, size=0.35)
    + geom_polygon(aes("x", "y", group="poly"), data=outline_df, fill="none", color=PAGE_BG, size=1.8)
    + geom_polygon(aes("x", "y"), data=pd.DataFrame(CIRCLE, columns=["x", "y"]), fill="none", color=INK_SOFT, size=0.5)
    + geom_text(aes("x", "y", label="label", color="ink", size="size"), data=label_df, lineheight=1.1)
    + scale_fill_manual(
        values=fill_values, breaks=legend_breaks, labels=legend_labels, name=f"{DEPARTMENT} (share of sales)"
    )
    + scale_color_identity()
    + scale_size_identity()
    + guides(fill=guide_legend(nrow=2))
    + coord_fixed(expand=False)
    + labs(
        title="treemap-voronoi · python · plotnine · anyplot.ai",
        subtitle=f"{SALES}, total {grand_total:,.0f} · cell area = share of the total",
    )
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, color=INK, ha="center", weight="bold"),
        plot_subtitle=element_text(size=8, color=INK_SOFT, ha="center"),
        legend_position="bottom",
        legend_title=element_text(size=8, color=INK, ha="center"),
        legend_title_position="top",
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        legend_key_spacing_x=10,
        plot_margin=0.03,
        axis_line=element_blank(),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
