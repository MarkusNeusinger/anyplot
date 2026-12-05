""" anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_hex
from matplotlib.patches import Circle


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: circles take positions 1-3; overlap depth steps through the Imprint marks ramp
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": PAGE_BG,
        "axes.labelcolor": INK,
        "text.color": INK,
        "font.family": "serif",
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants — the standard symmetric three-circle layout and its zone vocabulary
RADIUS = 0.85
CIRCLE_CENTERS = [(0.00, 0.55), (-0.476, -0.275), (0.476, -0.275)]
CIRCLE_LETTERS = "ABC"  # a zone is named by the letters of the circles it lies in
OUTSIDE = "outside"
ZONE_CENTERS = {
    "A": (0.00, 0.93),
    "B": (-0.85, -0.55),
    "C": (0.85, -0.55),
    "AB": (-0.54, 0.24),
    "AC": (0.50, 0.32),
    "BC": (0.00, -0.58),
    "ABC": (0.00, 0.00),
    OUTSIDE: (-1.25, 1.20),
}
ITEM_SPACING = 0.22  # vertical gap between labels stacked in one zone
LABEL_OFFSET = 0.07  # label sits just above its dot
DEPTH_LABELS = ["no circle", "1 circle", "2 circles", "3 circles"]
DEPTH_SIZES = {"no circle": 55, "1 circle": 75, "2 circles": 110, "3 circles": 160}
# Ordered levels take evenly spaced steps of the Imprint marks ramp, low to high
DEPTH_PALETTE = {label: to_hex(imprint_seq(step / (len(DEPTH_LABELS) - 1))) for step, label in enumerate(DEPTH_LABELS)}

# Columns: set these to your table's column names; each circle column's name is its label
ITEM = "Item"  # role: item
OVERHYPED = "Overhyped"  # role: circle_a
USEFUL = "Actually Useful"  # role: circle_b
LOVED = "Secretly Loved"  # role: circle_c
ZONE = "Zone"  # role: extra
X = "x"  # role: extra
Y = "y"  # role: extra
DEPTH = "Overlap depth"  # role: extra

# Data: replace this block with your own table, one row per item and one True/False column
# per circle; an item in no circle sits outside them.
df = pd.DataFrame(
    [
        ("NFTs", True, False, False),
        ("Metaverse", True, False, False),
        ("Web3", True, False, False),
        ("Spreadsheets", False, True, False),
        ("Calculators", False, True, False),
        ("Sticky Notes", False, True, False),
        ("Karaoke", False, False, True),
        ("Instant Noodles", False, False, True),
        ("Crypto", True, True, False),
        ("ChatGPT", True, True, False),
        ("TikTok", True, False, True),
        ("Oat Milk", True, False, True),
        ("IKEA Meatballs", False, True, True),
        ("Google Maps", False, True, True),
        ("Sourdough", True, True, True),
        ("Jury Duty", False, False, False),
    ],
    columns=[ITEM, OVERHYPED, USEFUL, LOVED],
)

# Plot: reads only df and the constants above
circles = [OVERHYPED, USEFUL, LOVED]
items = df.copy()

# Zone of each item: the letters of the circles it belongs to, or outside for none
membership = items[circles].fillna(False).astype(bool)
items[ZONE] = [
    "".join(letter for letter, inside in zip(CIRCLE_LETTERS, row, strict=True) if inside) or OUTSIDE
    for row in membership.itertuples(index=False)
]

# Stack the labels of each zone around the zone's center; depth = number of circles in the zone
n_in_zone = items.groupby(ZONE)[ITEM].transform("size")
rank_in_zone = items.groupby(ZONE).cumcount()
items[X] = items[ZONE].map(lambda z: ZONE_CENTERS.get(z, ZONE_CENTERS[OUTSIDE])[0])
items[Y] = (
    items[ZONE].map(lambda z: ZONE_CENTERS.get(z, ZONE_CENTERS[OUTSIDE])[1])
    + (n_in_zone - 1) * ITEM_SPACING / 2
    - rank_in_zone * ITEM_SPACING
)
items[DEPTH] = items[ZONE].map(lambda z: DEPTH_LABELS[len(z) if z in ZONE_CENTERS and z != OUTSIDE else 0])

# Square canvas for the symmetric Venn layout (2400×2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, bottom=0.02, top=0.90)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")

for i, center in enumerate(CIRCLE_CENTERS[: len(circles)]):
    color = IMPRINT_PALETTE[i]
    ax.add_patch(Circle(center, radius=RADIUS, facecolor=color, alpha=0.18, edgecolor=color, linewidth=1.0))

# Subtle dashed highlight on the triple-overlap convergence zone
ax.add_patch(
    Circle(
        ZONE_CENTERS["ABC"],
        radius=0.13,
        facecolor=INK,
        alpha=0.05,
        edgecolor=INK_SOFT,
        linewidth=0.4,
        linestyle=(0, (2, 2)),
    )
)

# Seaborn hue+size scatter: overlap depth drives both marker color and size
sns.scatterplot(
    data=items,
    x=X,
    y=Y,
    hue=DEPTH,
    size=DEPTH,
    sizes=DEPTH_SIZES,
    palette=DEPTH_PALETTE,
    hue_order=DEPTH_LABELS,
    size_order=DEPTH_LABELS,
    alpha=0.80,
    edgecolor="none",
    legend="full",
    ax=ax,
)

# Style the seaborn legend: deduplicate hue+size entries, position in upper-right whitespace
handles, labels = ax.get_legend_handles_labels()
seen, h_dedup, l_dedup = set(), [], []
for h, lbl in zip(handles, labels, strict=False):
    if lbl not in seen:
        seen.add(lbl)
        h_dedup.append(h)
        l_dedup.append(lbl)
ax.legend(
    h_dedup,
    l_dedup,
    title=DEPTH,
    loc="upper right",
    fontsize=9,
    title_fontsize=9,
    framealpha=1.0,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    borderpad=0.6,
)
ax.get_legend().get_frame().set_linewidth(0.5)

# Category labels on each circle's outer side, away from the diagram's center
label_style = {"fontsize": 12, "fontweight": "bold", "clip_on": False}
for i, name in enumerate(circles[: len(CIRCLE_CENTERS)]):
    cx, cy = CIRCLE_CENTERS[i]
    color = IMPRINT_PALETTE[i]
    if i == 0:
        ax.text(cx, cy + RADIUS + 0.10, name, ha="center", va="bottom", color=color, **label_style)
    else:
        side = 1 if cx > 0 else -1
        ax.text(side * 1.30, cy - 0.80, name, ha="center", va="top", color=color, **label_style)

# Item labels placed slightly above their dot markers
for _, row in items.iterrows():
    is_triple = row[DEPTH] == DEPTH_LABELS[3]
    is_outside = row[DEPTH] == DEPTH_LABELS[0]
    ax.text(
        row[X],
        row[Y] + LABEL_OFFSET,
        row[ITEM],
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight="bold" if is_triple else "normal",
        color=INK_MUTED if is_outside else INK,
        style="italic" if is_outside else "normal",
        clip_on=False,
    )

# Parenthetical hint above the outside cluster
out_x, out_y = ZONE_CENTERS[OUTSIDE]
ax.text(
    out_x, out_y + 0.25, "(none of the above)", ha="center", va="bottom", fontsize=9, color=INK_MUTED, style="italic"
)

# Mandated title and editorial subtitle
title = "venn-labeled-items · python · seaborn · anyplot.ai"
fig.suptitle(title, fontsize=13, fontweight="medium", color=INK, y=0.965)
fig.text(
    0.5,
    0.918,
    "Tech & Trends — a Chartgeist taxonomy of what we love, use, and overrate",
    ha="center",
    va="top",
    fontsize=9,
    color=INK_SOFT,
    style="italic",
)

ax.set_xlim(-1.72, 1.72)
ax.set_ylim(-1.32, 1.72)
ax.axis("off")

# Save — bbox_inches omitted (defaults to None) to preserve the exact 2400×2400 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
