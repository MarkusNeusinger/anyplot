""" anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Circle


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the symmetric three-circle layout of the plot type
RADIUS = 1.75
SPACING = 1.95  # distance between circle centers (equilateral triangle)
LABEL_STEP = 0.4  # vertical distance between item labels stacked in one zone

# Columns: each circle column is named after its category
ITEM = "Item"  # role: item
CIRCLE_A = "Overhyped"  # role: circle_a
CIRCLE_B = "Actually Useful"  # role: circle_b
CIRCLE_C = "Secretly Loved"  # role: circle_c

# Data: pop-culture items and the circles each one belongs to
# (replace with your own table, for example df = pd.read_csv("items.csv"))
rows = [
    ("NFTs", True, False, False),
    ("Metaverse", True, False, False),
    ("Smart Fridges", True, False, False),
    ("Google Maps", False, True, False),
    ("Spreadsheets", False, True, False),
    ("Calendar Apps", False, True, False),
    ("Roller Skating", False, False, True),
    ("Soap Operas", False, False, True),
    ("ChatGPT", True, True, False),
    ("Smartwatches", True, True, False),
    ("Crocs", True, False, True),
    ("Vinyl Records", True, False, True),
    ("Podcasts", False, True, True),
    ("Spotify", False, True, True),
    ("Sourdough", True, True, True),
    ("TikTok", True, True, True),
]
df = pd.DataFrame(rows, columns=[ITEM, CIRCLE_A, CIRCLE_B, CIRCLE_C])

# Plot
circle_cols = [CIRCLE_A, CIRCLE_B, CIRCLE_C]
membership = df[circle_cols].fillna(False).to_numpy(dtype=bool)

# Circle centers: two on top, one below, all SPACING apart
centers = np.array([(-SPACING / 2, 0.55), (SPACING / 2, 0.55), (0.0, 0.55 - SPACING * np.sqrt(3) / 2)])
centroid = centers.mean(axis=0)

# Zone anchors: in each zone, the grid point farthest from every circle edge
gx, gy = np.meshgrid(np.linspace(-3, 3, 601), np.linspace(-3, 3, 601))
dist = np.stack([np.hypot(gx - cx, gy - cy) for cx, cy in centers])
inside = dist < RADIUS
margin = np.min(np.abs(dist - RADIUS), axis=0)
anchors = {}
for zone in {tuple(row) for row in membership}:
    in_zone = np.all(inside == np.array(zone)[:, None, None], axis=0)
    best = np.argmax(np.where(in_zone, margin, -1.0))
    anchors[zone] = (gx.flat[best], gy.flat[best])

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
ax.set_facecolor(PAGE_BG)

# Semi-transparent Imprint fills so the overlaps stay visible
for (cx, cy), color in zip(centers, IMPRINT_PALETTE, strict=False):
    ax.add_patch(Circle((cx, cy), RADIUS, facecolor=color, alpha=0.22, edgecolor=color, linewidth=2.5, zorder=1))

# Item labels stacked around their zone's anchor; knockout stroke keeps them readable on the overlaps
for zone, (zx, zy) in anchors.items():
    zone_items = df.loc[np.all(membership == np.array(zone), axis=1), ITEM]
    for k, label in enumerate(zone_items):
        y = zy + (len(zone_items) - 1) / 2 * LABEL_STEP - k * LABEL_STEP
        txt = ax.text(zx, y, label, fontsize=10, color=INK, ha="center", va="center", family="serif", zorder=3)
        txt.set_path_effects([pe.withStroke(linewidth=2.5, foreground=PAGE_BG)])

# Category names outside each circle, on the side facing away from the diagram's center
for (cx, cy), name, color in zip(centers, circle_cols, IMPRINT_PALETTE, strict=False):
    angle = np.arctan2(cy - centroid[1], cx - centroid[0])
    if abs(np.cos(angle)) > 0.2:  # side circles: tilt the name upward so it stays inside the canvas
        angle = np.radians(65) if np.cos(angle) > 0 else np.radians(115)
    ux, uy = np.cos(angle), np.sin(angle)
    ha = "center" if abs(ux) < 0.2 else ("left" if ux > 0 else "right")
    va = "top" if uy < 0 else "bottom"
    ax.text(
        cx + (RADIUS + 0.1) * ux,
        cy + (RADIUS + 0.1) * uy,
        name,
        fontsize=12,
        color=color,
        ha=ha,
        va=va,
        family="serif",
        fontweight="bold",
        zorder=4,
    )

# Editorial headline + canonical anyplot.ai attribution line, centered above the circles
top = (centers[:, 1] + RADIUS).max()
bottom = (centers[:, 1] - RADIUS).min()
ax.text(
    0,
    top + 1.0,
    "Chartgeist 2026",
    fontsize=16,
    color=INK,
    ha="center",
    va="center",
    family="serif",
    fontweight="bold",
    style="italic",
)
ax.text(
    0,
    top + 0.55,
    "venn-labeled-items · python · matplotlib · anyplot.ai",
    fontsize=9,
    color=INK_MUTED,
    ha="center",
    va="center",
    family="serif",
)

# Frame: gridless, square, no axes
ax.set_xlim(-3.5, 3.5)
ax.set_ylim(top + 1.35 - 7, top + 1.35)
ax.set_aspect("equal")
ax.axis("off")

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
