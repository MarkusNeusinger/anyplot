"""anyplot.ai
treemap-basic: Basic Treemap
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import colorsys
import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import Rectangle


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per main category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Constants
def squarify(areas, x, y, w, h):
    """Squarified layout: (x, y, w, h) rectangles for areas that sum to w * h, in input order."""
    out = []
    pending = list(enumerate(areas))
    while pending:
        vertical = w >= h
        fixed = h if vertical else w  # side the current strip runs along
        strip, total = [], 0.0
        for item in pending:
            trial = total + item[1]
            if strip:
                worst_now = max(max((trial / fixed) ** 2 / a, a / (trial / fixed) ** 2) for _, a in [*strip, item])
                worst_before = max(max((total / fixed) ** 2 / a, a / (total / fixed) ** 2) for _, a in strip)
                if worst_now > worst_before:
                    break
            strip.append(item)
            total = trial
        thick = total / fixed
        pos = y if vertical else x
        for i, a in strip:
            length = a / thick
            out.append((i, (x, pos, thick, length) if vertical else (pos, y, length, thick)))
            pos += length
        if vertical:
            x, w = x + thick, w - thick
        else:
            y, h = y + thick, h - thick
        pending = pending[len(strip) :]
    return [r for _, r in sorted(out)]


# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
PROJECT = "Project"  # role: subcategory
BUDGET = "Budget (million USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# Operations has no subcategory (renders as one unsubdivided rectangle): the hierarchy is optional.
df = pd.DataFrame(
    {
        DEPARTMENT: ["Engineering", "Sales", "Marketing", "Engineering", "Sales", "Marketing"]
        + ["Operations", "Engineering", "Sales", "HR", "HR"],
        PROJECT: ["Product Dev", "Enterprise", "Digital", "Infrastructure", "SMB", "Events"]
        + [None, "QA", "Partners", "Recruiting", "Training"],
        BUDGET: [45, 35, 30, 25, 25, 20, 35, 15, 15, 12, 8],
    }
)

# Plot: reads only df and the constants above
categories = df[DEPARTMENT].tolist()
subcategories = df[PROJECT].tolist()
values = df[BUDGET].tolist()

# Category to color mapping, in order of first appearance
unique_categories = list(dict.fromkeys(categories))
category_colors = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(unique_categories)}
category_max = df.groupby(DEPARTMENT)[BUDGET].max().to_dict()

# Create plot (3200x1800 px); the layout box takes the aspect of the axes area so the tiling fills it
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
LEFT, RIGHT, TOP, BOTTOM = 0.02, 0.98, 0.90, 0.13
fig.subplots_adjust(left=LEFT, right=RIGHT, top=TOP, bottom=BOTTOM)
width = 160
height = width * (TOP - BOTTOM) * 4.5 / ((RIGHT - LEFT) * 8)

# Two-level squarify: departments first, then the projects inside each department's rectangle
dept_totals = df.groupby(DEPARTMENT, sort=False)[BUDGET].sum()
dept_areas = (dept_totals / dept_totals.sum() * width * height).tolist()
rects = []
for (_, rows), (dx, dy, dw, dh) in zip(
    df.groupby(DEPARTMENT, sort=False), squarify(dept_areas, 0, 0, width, height), strict=True
):
    sub_areas = (rows[BUDGET] / rows[BUDGET].sum() * dw * dh).tolist()
    for idx, (rx, ry, rw, rh) in zip(rows.index, squarify(sub_areas, dx, dy, dw, dh), strict=True):
        rects.append((rx, ry, rw, rh, idx))

# Draw rectangles with labels. Fill lightness is value-driven within each
# category (largest item keeps the full-strength hue, smaller ones lighten
# toward a soft tint) so area and shade reinforce the same magnitude signal.
for rx, ry, rw, rh, idx in rects:
    cat = categories[idx]
    base_r, base_g, base_b = to_rgb(category_colors[cat])
    hue, lightness, sat = colorsys.rgb_to_hls(base_r, base_g, base_b)
    weight = values[idx] / category_max[cat]
    tint = to_hex(colorsys.hls_to_rgb(hue, min(0.92, lightness + (1 - weight) * 0.18), sat))

    # Label ink is chosen by the fill's luminance so it reads in both themes
    lum = 0.2126 * to_rgb(tint)[0] + 0.7152 * to_rgb(tint)[1] + 0.0722 * to_rgb(tint)[2]
    label_color = "#1A1A17" if lum > 0.3 else "#FAF8F1"
    rect = Rectangle((rx, ry), rw, rh, facecolor=tint, edgecolor=PAGE_BG, linewidth=1.5)
    ax.add_patch(rect)

    # Add labels for all visible rectangles
    area = rw * rh
    if area > 150:
        label = f"{cat if pd.isna(subcategories[idx]) else subcategories[idx]}\n${values[idx]}M"
        # One layout unit is about 3.4 pt; bold glyphs are ~0.72 em wide, two lines ~2.4 em tall
        longest = max(len(line) for line in label.split("\n"))
        fit = min(rw * 3.4 * 0.88 / (0.72 * longest), rh * 3.4 * 0.8 / 2.4)
        fontsize = min(14, max(8, round(fit)))
        ax.text(
            rx + rw / 2,
            ry + rh / 2,
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight="bold",
            color=label_color,
        )

# Set axis limits and remove axes
ax.set_xlim(0, width)
ax.set_ylim(0, height)
ax.axis("off")

# Title
ax.set_title("treemap-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)

# Legend for categories (canonical Imprint hue, unshaded, for brand fidelity)
legend_handles = [mpatches.Patch(color=category_colors[cat], label=cat) for cat in unique_categories]
leg = ax.legend(
    handles=legend_handles,
    title=DEPARTMENT,
    title_fontsize=8,
    loc="upper center",
    fontsize=8,
    framealpha=0.95,
    edgecolor=INK_SOFT,
    ncol=5,
    bbox_to_anchor=(0.5, -0.03),
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_title().set_color(INK_SOFT)
for text in leg.get_texts():
    text.set_color(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
