"""anyplot.ai
treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import Patch, Polygon
from matplotlib.path import Path


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"

# Imprint palette: all eight positions, one hue family per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYOUT_SEED = 7  # fixed seed for the initial site positions, so the layout is reproducible
ITERATIONS = 600  # upper bound on weighted Lloyd steps per level
AREA_TOLERANCE = 0.01  # stop once every cell is within 1 % of its target area
CIRCLE_SIDES = 180  # the bounding circle drawn as a many-sided polygon


def polygon_area_centroid(poly):
    """Shoelace area and centroid of a polygon given as an (n, 2) array."""
    x, y = poly[:, 0], poly[:, 1]
    cross = x * np.roll(y, -1) - np.roll(x, -1) * y
    area = cross.sum() / 2
    cx = ((x + np.roll(x, -1)) * cross).sum() / (6 * area)
    cy = ((y + np.roll(y, -1)) * cross).sum() / (6 * area)
    return abs(area), np.array([cx, cy])


def clip_halfplane(poly, normal, offset):
    """Keep the part of a convex polygon where normal · p <= offset."""
    dist = poly @ normal - offset
    inside = dist <= 0
    if inside.all():
        return poly
    nxt, dnext = np.roll(poly, -1, axis=0), np.roll(dist, -1)
    crossing = inside != np.roll(inside, -1)
    with np.errstate(divide="ignore", invalid="ignore"):
        cuts = poly + (nxt - poly) * (dist / (dist - dnext))[:, None]
    # each vertex contributes itself when inside, then the edge's crossing point when the edge crosses the line
    points = np.stack([poly, cuts], axis=1).reshape(-1, 2)
    keep = np.stack([inside, crossing], axis=1).ravel()
    return points[keep]


def power_cells(sites, weights, region):
    """Power-diagram cells of weighted sites, each cut from the region by one half-plane per other site."""
    cells = []
    for i in range(len(sites)):
        cell = region
        gaps = np.linalg.norm(sites - sites[i], axis=1)
        # distance from site i to each bisector; a half-plane farther than the cell's farthest vertex cuts nothing
        reach = (gaps**2 - weights + weights[i]) / (2 * np.maximum(gaps, 1e-12))
        for j in np.argsort(reach):
            if j == i:
                continue
            if len(cell) < 3 or reach[j] > np.linalg.norm(cell - sites[i], axis=1).max():
                break
            normal = 2 * (sites[j] - sites[i])
            offset = sites[j] @ sites[j] - sites[i] @ sites[i] - weights[j] + weights[i]
            cell = clip_halfplane(cell, normal, offset)
        cells.append(cell)
    return cells


def voronoi_treemap(region, values, rng):
    """Iterative weighted Voronoi layout: cells inside the convex region with areas proportional to values."""
    region_area, _ = polygon_area_centroid(region)
    targets = region_area * np.asarray(values, dtype=float) / np.sum(values)
    if len(targets) == 1:
        return [region]
    lo, hi = region.min(axis=0), region.max(axis=0)
    region_path = Path(region)
    candidates = rng.uniform(lo, hi, size=(50 * len(targets), 2))
    sites = candidates[region_path.contains_points(candidates)][: len(targets)]
    weights = np.full(len(targets), 1e-3 * region_area)
    for _ in range(ITERATIONS):
        cells = power_cells(sites, weights, region)
        errors = np.ones(len(targets))
        for i, cell in enumerate(cells):
            if len(cell) >= 3:
                area, centroid = polygon_area_centroid(cell)
                errors[i] = abs(area - targets[i]) / targets[i]
                sites[i] = centroid
                weights[i] *= np.clip(targets[i] / max(area, 1e-12), 0.5, 2.0) ** 0.8
            else:
                weights[i] *= 2.0
        if errors.max() < AREA_TOLERANCE:
            break
        gaps = np.linalg.norm(sites[:, None] - sites[None, :], axis=2) + np.diag(np.full(len(sites), np.inf))
        weights = np.clip(weights, 1e-9 * region_area, gaps.min(axis=1) ** 2)
    return power_cells(sites, weights, region)


def shade(hex_color, t):
    """A shade of one hue: t < 0 mixes toward black, t > 0 toward white."""
    rgb = np.array(to_rgb(hex_color))
    return to_hex(rgb + (1 - rgb) * t if t > 0 else rgb * (1 + t))


def label_ink(hex_color):
    """The theme ink that contrasts more with a fill (relative luminance switch near 0.2)."""
    rgb = np.array(to_rgb(hex_color))
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return LIGHT_INK if linear @ [0.2126, 0.7152, 0.0722] < 0.2 else DARK_INK


# Columns: set these to your table's column names
COST_AREA = "Cost area"  # role: group
COMPONENT = "Component"  # role: item
UNIT_COST = "Unit cost (EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("robot_unit_cost.csv")
rows = [
    ("Drive train", "Servo motors", 4200),
    ("Drive train", "Strain-wave gears", 3600),
    ("Drive train", "Cycloidal gears", 1800),
    ("Drive train", "Encoders", 950),
    ("Drive train", "Brakes", 620),
    ("Structure", "Arm castings", 2100),
    ("Structure", "Cross-roller bearings", 1350),
    ("Structure", "Base plate", 680),
    ("Structure", "Covers & seals", 420),
    ("Controller", "Servo drives", 2400),
    ("Controller", "Motion CPU board", 1100),
    ("Controller", "Safety PLC", 900),
    ("Controller", "Teach pendant", 820),
    ("Controller", "Cabinet & cooling", 750),
    ("Sensors & tooling", "Force-torque sensor", 1900),
    ("Sensors & tooling", "Vision camera", 1250),
    ("Sensors & tooling", "Tool changer", 700),
    ("Sensors & tooling", "Vacuum gripper", 380),
    ("Cabling", "Dress pack", 640),
    ("Cabling", "Power harness", 520),
    ("Cabling", "Signal harness", 450),
    ("Assembly & test", "Final assembly", 1650),
    ("Assembly & test", "Calibration", 980),
    ("Assembly & test", "Run-in test", 720),
    ("Assembly & test", "Packaging", 260),
]
df = pd.DataFrame(rows, columns=[COST_AREA, COMPONENT, UNIT_COST])

# Plot: reads only df and the constants above
budget = df[df[UNIT_COST] > 0]
total = budget[UNIT_COST].sum()
group_totals = budget.groupby(COST_AREA, sort=False)[UNIT_COST].sum()
angles = np.linspace(0, 2 * np.pi, CIRCLE_SIDES, endpoint=False)
circle = np.column_stack([np.cos(angles), np.sin(angles)])
rng = np.random.default_rng(LAYOUT_SEED)
group_cells = voronoi_treemap(circle, group_totals.to_numpy(), rng)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")
ax.set_xlim(-1.04, 1.04)
ax.set_ylim(-1.04, 1.04)
ax.axis("off")
fig.subplots_adjust(left=0.03, right=0.97, top=0.91, bottom=0.15)
ax.apply_aspect()
renderer = fig.canvas.get_renderer()

legend_handles = []
for g, (group, items) in enumerate(budget.groupby(COST_AREA, sort=False)):
    base = IMPRINT_PALETTE[g]
    item_cells = voronoi_treemap(group_cells[g], items[UNIT_COST].to_numpy(), rng)
    tones = np.linspace(-0.3, 0.42, len(items)) if len(items) > 1 else [0.0]
    for cell, (_, item), tone in zip(item_cells, items.iterrows(), tones, strict=True):
        fill = shade(base, tone)
        ax.add_patch(Polygon(cell, closed=True, facecolor=fill, edgecolor=PAGE_BG, linewidth=0.9, joinstyle="round"))
        _, centroid = polygon_area_centroid(cell)
        share = f"{item[UNIT_COST] / total:.1%}"
        cell_path = Path(cell)
        # anchors: the centroid first, then points inside the cell ordered by their distance from it
        lo, hi = cell.min(axis=0), cell.max(axis=0)
        grid = np.stack(np.meshgrid(np.linspace(lo[0], hi[0], 41), np.linspace(lo[1], hi[1], 41)), axis=-1).reshape(
            -1, 2
        )
        grid = grid[cell_path.contains_points(grid)]
        anchors = np.vstack([centroid, grid[np.argsort(np.linalg.norm(grid - centroid, axis=1))]])
        names = [textwrap.fill(str(item[COMPONENT]), width, break_long_words=False) for width in (99, 12, 9, 7)]
        # whole words first at 8 pt, then at 7 pt; breaking inside a word, with a hyphen, is the last resort
        tries = [(name, size) for size in (8, 7) for name in dict.fromkeys(names)]
        tries.append((textwrap.fill(str(item[COMPONENT]), 7, break_long_words=True).replace("\n", "-\n", 1), 7))
        text = ax.text(*centroid, "", ha="center", va="center", fontsize=8, color=label_ink(fill), linespacing=1.15)
        placed = False
        for name, size in tries:
            text.set_fontsize(size)
            text.set_text(f"{name}\n{share}")
            for anchor in anchors:
                text.set_position(anchor)
                corners = ax.transData.inverted().transform(text.get_window_extent(renderer).expanded(1.1, 1.15))
                box = np.array([corners[0], [corners[1, 0], corners[0, 1]], corners[1], [corners[0, 0], corners[1, 1]]])
                placed = cell_path.contains_points(box).all()
                if placed:
                    break
            if placed:
                break
        if not placed:
            text.remove()
    ax.add_patch(Polygon(group_cells[g], closed=True, fill=False, edgecolor=PAGE_BG, linewidth=3.6, joinstyle="round"))
    legend_handles.append(
        Patch(facecolor=base, edgecolor=PAGE_BG, label=f"{group} · {group_totals[group] / total:.0%}")
    )

# Style
title = "Robot Arm Unit Cost · treemap-voronoi · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12, color=INK, pad=10)
legend = fig.legend(
    handles=legend_handles,
    title=f"{COST_AREA} · share of {total:,.0f} EUR per robot",
    loc="lower center",
    ncol=3,
    fontsize=8,
    title_fontsize=8.5,
    frameon=True,
    bbox_to_anchor=(0.5, 0.025),
    handlelength=1.4,
    handleheight=1.1,
    columnspacing=1.6,
)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_frame().set_linewidth(0.6)
plt.setp(legend.get_texts(), color=INK_SOFT)
legend.get_title().set_color(INK)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
