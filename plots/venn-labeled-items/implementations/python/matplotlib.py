"""anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Circle


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per circle in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the standard symmetric three-circle layout (circles A, B, C) and where each zone's labels are stacked
RADIUS = 1.5
CENTERS = {"A": (-0.85, 0.50), "B": (0.85, 0.50), "C": (0.00, -1.00)}
LABEL_GAP = 0.5  # vertical distance between labels stacked in one zone
ZONE_ANCHOR = {
    "A": (-1.7, 1.0),
    "B": (1.7, 1.0),
    "C": (0.00, -2.00),
    "AB": (0.00, 1.05),
    "AC": (-0.85, -0.5),
    "BC": (0.85, -0.5),
    "ABC": (0.00, 0.00),
    "outside": (2.9, -2.2),  # also where a zone this layout does not know is drawn
}
CATEGORY_OFFSET = 1.45  # how far outside the circle edge the category name sits along its outward direction

# Columns: set these to your table's column names
CIRCLES = "Circles"  # role: circles
NAME = "Circle name"  # role: name
ITEMS = "Items in zone"  # role: items
LABEL = "Item"  # role: label
ZONE = "Zone"  # role: zone

# Data: replace this block with your own table, for example df = pd.read_csv("items.csv")
# Each row is one item; the single-letter zones A, B, C name the three circles
zone_items = {
    "A": ("Overhyped", ["NFTs", "Metaverse", "Smart Fridges"]),
    "B": ("Actually Useful", ["Google Maps", "Spreadsheets", "Calendar Apps"]),
    "C": ("Secretly Loved", ["Roller Skating", "Soap Operas"]),
    "AB": ("", ["ChatGPT", "Smartwatches"]),
    "AC": ("", ["Crocs", "Vinyl Records"]),
    "BC": ("", ["Spotify", "Dolly Parton"]),
    "ABC": ("", ["Sourdough", "TikTok"]),
}
df = pd.DataFrame(
    [
        {CIRCLES: zone, NAME: name, ITEMS: len(labels), LABEL: label, ZONE: zone}
        for zone, (name, labels) in zone_items.items()
        for label in labels
    ]
)

# Plot: reads only df and the constants above
circle_names = dict(zip(df[ZONE], df[NAME], strict=True))

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Three overlapping circles with semi-transparent Imprint palette fills
for i, (cx, cy) in enumerate(CENTERS.values()):
    ax.add_patch(
        Circle(
            (cx, cy),
            RADIUS,
            facecolor=IMPRINT_PALETTE[i],
            alpha=0.22,
            edgecolor=IMPRINT_PALETTE[i],
            linewidth=2.5,
            zorder=1,
        )
    )

# Item labels stacked around each zone's anchor, with a knockout stroke so text stays readable on colored overlaps
for zone, rows in df.groupby(ZONE, sort=False):
    ax0, ay0 = ZONE_ANCHOR.get(zone, ZONE_ANCHOR["outside"])
    for k, label in enumerate(rows[LABEL]):
        y = ay0 + ((rows[ITEMS].iloc[0] - 1) / 2 - k) * LABEL_GAP
        txt = ax.text(ax0, y, label, fontsize=10, color=INK, ha="center", va="center", family="serif", zorder=3)
        txt.set_path_effects([pe.withStroke(linewidth=2.5, foreground=PAGE_BG)])

# Category names outside each circle, on its outer side: pushed away from the diagram's center
cx_mean = sum(cx for cx, _ in CENTERS.values()) / len(CENTERS)
cy_mean = sum(cy for _, cy in CENTERS.values()) / len(CENTERS)
for i, (key, (cx, cy)) in enumerate(CENTERS.items()):
    dx, dy = cx - cx_mean, cy - cy_mean
    norm = (dx**2 + dy**2) ** 0.5
    x = cx + dx / norm * (RADIUS + CATEGORY_OFFSET * 0.35)
    y = cy + dy / norm * (RADIUS + CATEGORY_OFFSET * 0.35)
    ha = "center" if abs(dx) < 0.1 else ("right" if dx < 0 else "left")
    ax.text(
        x,
        y,
        circle_names.get(key, key),
        fontsize=12,
        color=IMPRINT_PALETTE[i],
        ha=ha,
        va="center",
        family="serif",
        fontweight="bold",
        zorder=4,
    )

# Editorial title + canonical anyplot.ai attribution line, in axes fractions
ax.text(
    0.5,
    0.93,
    "Chartgeist 2026",
    transform=ax.transAxes,
    fontsize=16,
    color=INK,
    ha="center",
    va="center",
    family="serif",
    fontweight="bold",
    style="italic",
)
ax.text(
    0.5,
    0.885,
    "venn-labeled-items · python · matplotlib · anyplot.ai",
    transform=ax.transAxes,
    fontsize=9,
    color=INK_MUTED,
    ha="center",
    va="center",
    family="serif",
)

# Frame: clean gridless composition around the circles
ax.set_xlim(cx_mean - 3.9, cx_mean + 3.9)
ax.set_ylim(cy_mean - 3.3, cy_mean + 4.5)
ax.set_aspect("equal")
ax.set_xticks([])
ax.set_yticks([])
for spine in ax.spines.values():
    spine.set_visible(False)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
