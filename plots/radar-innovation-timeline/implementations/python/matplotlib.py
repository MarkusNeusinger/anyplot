"""anyplot.ai
radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-29
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.transforms import Bbox


# Theme tokens (Imprint palette — prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, canonical order, first series always position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SECTOR_MARKERS = ["o", "s", "D", "^", "v", "P", "X", "h"]  # one marker shape per sector, in sector order
ARC_DEGREES = 270  # three-quarter circle; the open quarter at the bottom holds ring names and legend

# Columns: set these to your table's column names
NAME = "Technology"  # role: name
RING = "Time horizon"  # role: ring
SECTOR = "Sector"  # role: sector

# Data: replace this block with your own table, for example df = pd.read_csv("radar.csv")
df = pd.DataFrame(
    [
        ("LLM Agents", "Adopt", "AI & ML"),
        ("RAG Pipelines", "Trial", "AI & ML"),
        ("AI Code Assistants", "Trial", "AI & ML"),
        ("Vision Transformers", "Assess", "AI & ML"),
        ("Federated Learning", "Assess", "AI & ML"),
        ("Neuromorphic Chips", "Hold", "AI & ML"),
        ("Kubernetes", "Adopt", "Cloud & Infra"),
        ("FinOps Tooling", "Trial", "Cloud & Infra"),
        ("Edge Computing", "Assess", "Cloud & Infra"),
        ("Platform Engineering", "Assess", "Cloud & Infra"),
        ("Quantum Cloud APIs", "Hold", "Cloud & Infra"),
        ("Serverless Containers", "Hold", "Cloud & Infra"),
        ("Apache Iceberg", "Adopt", "Data Engineering"),
        ("Real-time Lakehouse", "Trial", "Data Engineering"),
        ("Data Contracts", "Trial", "Data Engineering"),
        ("Streaming SQL", "Assess", "Data Engineering"),
        ("Data Mesh", "Hold", "Data Engineering"),
        ("Zero Trust Arch", "Adopt", "Security"),
        ("SBOM Tooling", "Trial", "Security"),
        ("AI Threat Detection", "Assess", "Security"),
        ("Post-Quantum Crypto", "Assess", "Security"),
        ("Confidential Computing", "Hold", "Security"),
        ("Homomorphic Encryption", "Hold", "Security"),
    ],
    columns=[NAME, RING, SECTOR],
)

# Plot: reads only df and the constants above
rings = list(df[RING].unique())
sectors = list(df[SECTOR].unique())
n_rings, n_sectors = len(rings), len(sectors)

# Layout: the arc opens at the bottom; sectors are equal slices of it
arc_span = np.deg2rad(ARC_DEGREES)
arc_start = -np.pi / 2 + (2 * np.pi - arc_span) / 2  # the open quarter is centred on the bottom
sector_width = arc_span / n_sectors
# Inner rings are wider: their cells have the least arc length for labels
band = np.linspace(2.8, 1.8, n_rings)
ring_boundaries = 0.8 + np.concatenate([[0], np.cumsum(band)])
marker_sizes = np.linspace(120, 60, n_rings)  # near-term items are the most prominent

# Cell position of every item: its place among the items sharing its ring and sector
cell = df.groupby([RING, SECTOR], sort=False)
cell_rank = cell.cumcount().to_numpy()
cell_size = cell[NAME].transform("size").to_numpy()
ring_idx = df[RING].map({name: i for i, name in enumerate(rings)}).to_numpy()
sector_idx = df[SECTOR].map({name: i for i, name in enumerate(sectors)}).to_numpy()

margin = 0.10 * sector_width
theta = arc_start + sector_idx * sector_width + margin + (sector_width - 2 * margin) * (cell_rank + 0.5) / cell_size
# Items of a crowded cell alternate between the inner and the outer part of the ring band
band_frac = np.where(cell_size == 1, 0.5, np.where(cell_rank % 2 == 0, 0.28, 0.72))
radius = ring_boundaries[ring_idx] + band[ring_idx] * band_frac

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0.03, 0.02, 0.94, 0.90], polar=True)
ax.set_facecolor(PAGE_BG)

# Ring bands: subtle neutral tints that deepen outward, with a boundary arc per ring
theta_arc = np.linspace(arc_start, arc_start + arc_span, 300)
for i in range(n_rings):
    ax.fill_between(
        theta_arc, ring_boundaries[i], ring_boundaries[i + 1], color=INK, alpha=0.04 + 0.12 * i / n_rings, linewidth=0
    )
for boundary in ring_boundaries:
    ax.plot(theta_arc, np.full_like(theta_arc, boundary), color=INK_MUTED, linewidth=0.8, alpha=0.7)

# Sector dividers
for i in range(n_sectors + 1):
    angle = arc_start + i * sector_width
    ax.plot([angle, angle], [ring_boundaries[0], ring_boundaries[-1]], color=INK_MUTED, linewidth=0.8, alpha=0.7)

# Ring names, stacked in the open quarter
fixed_texts = []
gap_angle = -np.pi / 2
for i, ring_name in enumerate(rings):
    r_mid = (ring_boundaries[i] + ring_boundaries[i + 1]) / 2
    fixed_texts.append(
        ax.text(
            gap_angle,
            r_mid,
            ring_name,
            ha="center",
            va="center",
            fontsize=9,
            fontweight="bold",
            fontstyle="italic",
            color=INK_SOFT,
            clip_on=False,
            zorder=10,
        )
    )

# Sector headers along the outer edge, set tangent to the arc
for i, sector_name in enumerate(sectors):
    angle = arc_start + (i + 0.5) * sector_width
    rotation = np.rad2deg(angle) - 90
    rotation = rotation + 180 if rotation < -90 else rotation
    fixed_texts.append(
        ax.text(
            angle,
            ring_boundaries[-1] + 0.65,
            sector_name,
            ha="center",
            va="center",
            rotation=rotation,
            rotation_mode="anchor",
            fontsize=10,
            fontweight="bold",
            color=INK,
            clip_on=False,
            zorder=10,
        )
    )

# Markers: one scatter per sector so the legend comes from the plotted marks
for i, sector_name in enumerate(sectors):
    mask = sector_idx == i
    ax.scatter(
        theta[mask],
        radius[mask],
        s=marker_sizes[ring_idx[mask]],
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        marker=SECTOR_MARKERS[i % len(SECTOR_MARKERS)],
        edgecolors=PAGE_BG,
        linewidth=0.8,
        zorder=5,
        label=sector_name,
    )

ax.set_ylim(0, ring_boundaries[-1] + 1.3)
ax.set_xticks([])
ax.set_yticks([])
ax.grid(False)
ax.spines["polar"].set_visible(False)

title = "radar-innovation-timeline · python · matplotlib · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, y=0.975)

# Legend in the lower-right corner, clear of the arc
leg = fig.legend(
    *ax.get_legend_handles_labels(),
    loc="lower right",
    bbox_to_anchor=(0.985, 0.015),
    ncol=1,
    fontsize=8,
    title=SECTOR,
    title_fontsize=9,
    handletextpad=0.6,
    borderpad=0.7,
    markerscale=0.8,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK_SOFT,
)
leg.get_title().set_color(INK_SOFT)

# Item labels: each takes the first free spot around its marker (labels move, marks never do)
renderer = fig.canvas.get_renderer()
dpi_px = fig.dpi / 72
pad = 3
screen = fig.transFigure.transform([(0, 0), (1, 1)])
canvas_box = Bbox(screen).padded(-4)
points = ax.transData.transform(np.column_stack([theta, radius]))
marker_radius = np.sqrt(marker_sizes[ring_idx]) / 2 * dpi_px
obstacles = [
    Bbox.from_bounds(x - r, y - r, 2 * r, 2 * r).padded(pad) for (x, y), r in zip(points, marker_radius, strict=True)
]
obstacles += [t.get_window_extent(renderer).padded(pad) for t in fixed_texts]
obstacles += [leg.get_window_extent(renderer).padded(pad), fig._suptitle.get_window_extent(renderer).padded(pad)]
spots = [(6, 0, "left", "center"), (-6, 0, "right", "center"), (0, 6, "center", "bottom"), (0, -6, "center", "top")]
spots += [(6, 6, "left", "bottom"), (-6, 6, "right", "bottom"), (6, -6, "left", "top"), (-6, -6, "right", "top")]
spots += [
    (16, 0, "left", "center"),
    (-16, 0, "right", "center"),
    (0, 14, "center", "bottom"),
    (0, -14, "center", "top"),
]
spots += [
    (14, 12, "left", "bottom"),
    (-14, 12, "right", "bottom"),
    (14, -12, "left", "top"),
    (-14, -12, "right", "top"),
]
for k, name in enumerate(df[NAME]):
    label = ax.annotate(
        name,
        xy=(theta[k], radius[k]),
        xytext=(6, 0),
        textcoords="offset points",
        fontsize=7.5,
        color=INK,
        fontweight="medium",
        bbox={"boxstyle": "round,pad=0.12", "facecolor": ELEVATED_BG, "alpha": 0.92, "edgecolor": "none"},
        zorder=6,
        annotation_clip=False,
    )
    best, best_hits = None, None
    for dx, dy, ha, va in spots:
        label.xyann = (dx, dy)
        label.set_ha(ha)
        label.set_va(va)
        box = label.get_window_extent(renderer).padded(pad)
        hits = sum(box.overlaps(o) for j, o in enumerate(obstacles) if j != k)
        hits += 0 if canvas_box.contains(box.x0, box.y0) and canvas_box.contains(box.x1, box.y1) else 5
        if best_hits is None or hits < best_hits:
            best, best_hits = (dx, dy, ha, va), hits
        if hits == 0:
            break
    label.xyann = best[:2]
    label.set_ha(best[2])
    label.set_va(best[3])
    obstacles.append(label.get_window_extent(renderer).padded(pad))

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
