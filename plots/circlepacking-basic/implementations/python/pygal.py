""" anyplot.ai
circlepacking-basic: Circle Packing Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import math
import os

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per sector, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SECTOR_DEPTH, LEAF_DEPTH = 1, 2  # nesting levels below the root
PAD = 0.14  # gap between sibling circles and inside a parent, as a share of the mean leaf radius
LABEL_MIN_SIZE = 28  # a leaf name or value that would be set smaller than this many px is left out
LEAF_LABEL_MAX = 54  # largest leaf label size, in px
SECTOR_LABEL_SIZE = 46  # sector names, in px
FOOTER_SIZE = 44  # key line at the bottom, in px
DARK_INK, LIGHT_INK = "#1A1A17", "#FAF8F1"  # leaf text: dark on light fills, light on dark fills
PLOT_TOP, PLOT_SIZE = 88, 2244  # the square plot area pygal leaves below its title, in px
CHAR_WIDTH = {"bold": 0.66, "normal": 0.53}  # average DejaVu Sans glyph width per font size, by weight

# Columns: set these to your table's column names
NODE = "id"  # role: id
PARENT = "parent"  # role: parent
BUDGET = "Budget (million USD)"  # role: value
LABEL = "label"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("tree.csv")
df = pd.DataFrame(
    [
        ("city", None, None, "Alderwick"),
        ("transport", "city", None, "Transport"),
        ("health", "city", None, "Health"),
        ("education", "city", None, "Education"),
        ("safety", "city", None, "Public safety"),
        ("parks", "city", None, "Parks"),
        ("roads", "transport", 180, "Roads"),
        ("transit", "transport", 150, "Transit"),
        ("cycling", "transport", 30, "Cycling"),
        ("hospitals", "health", 210, "Hospitals"),
        ("clinics", "health", 90, "Clinics"),
        ("publichealth", "health", 45, "Prevention"),
        ("schools", "education", 240, "Schools"),
        ("libraries", "education", 40, "Libraries"),
        ("adult", "education", 25, "Adult ed."),
        ("police", "safety", 130, "Police"),
        ("fire", "safety", 100, "Fire"),
        ("emergency", "safety", 35, "Dispatch"),
        ("maintenance", "parks", 60, "Upkeep"),
        ("recreation", "parks", 35, "Recreation"),
        ("trees", "parks", 18, "Trees"),
    ],
    columns=[NODE, PARENT, BUDGET, LABEL],
)

# Plot: reads only df and the constants above
# Rows are addressed by position, so repeated ids or missing values cannot break the lookups
ids = df[NODE].tolist()
values = pd.to_numeric(df[BUDGET], errors="coerce").tolist()
names = [str(n) if pd.notna(n) else "" for n in df[LABEL].tolist()]

kids_of = {}
for row, parent_id in enumerate(df[PARENT].tolist()):
    if pd.notna(parent_id):
        kids_of.setdefault(parent_id, []).append(row)
root_row = int(df[PARENT].isna().to_numpy().argmax())
leaf_values = [v for row, v in enumerate(values) if ids[row] not in kids_of and pd.notna(v)]
mean_leaf_r = math.sqrt(sum(leaf_values) / len(leaf_values)) if leaf_values else 1.0


def overlaps(x, y, r, placed):
    return any(math.hypot(x - px, y - py) < r + pr - 1e-6 for px, py, pr in placed)


def tangent_points(a, b, r):
    """Centres of a circle of radius r that touches circles a and b."""
    (ax, ay, ar), (bx, by, br) = a, b
    d = math.hypot(bx - ax, by - ay)
    da, db = ar + r, br + r
    if d == 0 or d > da + db or d < abs(da - db):
        return []
    t = (da**2 - db**2 + d**2) / (2 * d)
    h = math.sqrt(max(da**2 - t**2, 0))
    mx, my = ax + t * (bx - ax) / d, ay + t * (by - ay) / d
    ox, oy = h * (by - ay) / d, h * (bx - ax) / d
    return [(mx + ox, my - oy), (mx - ox, my + oy)]


def enclose(circles):
    """Centre and radius of a circle enclosing all circles (iterative minimax)."""
    cx = sum(x for x, _, _ in circles) / len(circles)
    cy = sum(y for _, y, _ in circles) / len(circles)
    step = max(r for _, _, r in circles)
    for _ in range(3000):
        fx, fy, _ = max(circles, key=lambda c: math.hypot(c[0] - cx, c[1] - cy) + c[2])
        dist = math.hypot(fx - cx, fy - cy)
        if dist > 0:
            cx += (fx - cx) / dist * step
            cy += (fy - cy) / dist * step
        step *= 0.997
    return cx, cy, max(math.hypot(x - cx, y - cy) + r for x, y, r in circles)


def pack(radii):
    """Greedy front packing: each circle goes to the free tangent spot closest to the cluster centre."""
    order = sorted(range(len(radii)), key=lambda i: -radii[i])
    placed = {order[0]: (0.0, 0.0, radii[order[0]])}
    if len(order) > 1:
        placed[order[1]] = (radii[order[0]] + radii[order[1]], 0.0, radii[order[1]])
    for i in order[2:]:
        r = radii[i]
        circles = list(placed.values())
        cx = sum(c[0] for c in circles) / len(circles)
        cy = sum(c[1] for c in circles) / len(circles)
        best = None
        for a in range(len(circles)):
            for b in range(a + 1, len(circles)):
                for x, y in tangent_points(circles[a], circles[b], r):
                    if not overlaps(x, y, r, circles):
                        score = math.hypot(x - cx, y - cy) + r
                        if best is None or score < best[0]:
                            best = (score, x, y)
        placed[i] = (best[1], best[2], r) if best else (cx + 4 * r * len(circles), cy, r)
    return [placed[i] for i in range(len(radii))]


def layout(row):
    """Radius and child offsets of a subtree, centred on its own origin; leaf area is proportional to value."""
    kids = kids_of.get(ids[row], [])
    if not kids:
        return {"row": row, "r": math.sqrt(values[row]) if pd.notna(values[row]) else 0.0, "kids": []}
    subs = [layout(k) for k in kids]
    gap = PAD * mean_leaf_r
    spots = pack([s["r"] + gap / 2 for s in subs])
    cx, cy, radius = enclose(spots)
    for s, (x, y, _) in zip(subs, spots, strict=True):
        s["dx"], s["dy"] = x - cx, y - cy
    return {"row": row, "r": radius + gap, "kids": subs}


tree = layout(root_row)

# Canvas: square; pygal's plot area is a square of PLOT_SIZE px and one data unit is one px
SIZE = 2400
MARGIN_X = (SIZE - PLOT_SIZE) // 2
BOX = PLOT_SIZE / 1.04  # pygal pads the data box by 2 % on every side, so the box is shrunk to make one unit one px
BOX_PAD = 0.02 * BOX
scale = (PLOT_SIZE / 2 - 20) / max(tree["r"], 1e-9)

circles = []  # (depth, x, y, r, row, sector index), x and y in px of the canvas
pending = [(tree, SIZE / 2, PLOT_TOP + PLOT_SIZE / 2, 0, -1)]
while pending:
    sub, x, y, depth, sector = pending.pop()
    circles.append((depth, x, y, sub["r"] * scale, sub["row"], sector))
    for index, k in enumerate(sub["kids"]):
        pending.append((k, x + k["dx"] * scale, y + k["dy"] * scale, depth + 1, index if depth == 0 else sector))

# Plot: pygal draws every circle as a dot of an XY chart; the dot's radius is the packed radius
title = "Alderwick city budget · circlepacking-basic · python · pygal · anyplot.ai"
title_size = round(52 * min(1.0, 67 / len(title)))
sector_count = max(c[5] for c in circles) + 1
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(INK_MUTED, *IMPRINT_PALETTE[:sector_count], *IMPRINT_PALETTE[:sector_count]),
    font_family="DejaVu Sans, sans-serif",
    title_font_family="DejaVu Sans, sans-serif",
    title_font_size=title_size,
    label_font_size=FOOTER_SIZE,
    major_label_font_size=FOOTER_SIZE,
    opacity="1",
    opacity_hover="1",
    transition="0s",
)
chart = pygal.XY(
    width=SIZE,
    height=SIZE,
    title=title,
    x_title=f"Circle area = {BUDGET}; color = sector",
    style=style,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    margin=0,
    margin_top=40,
    margin_bottom=20,
    margin_left=MARGIN_X,
    margin_right=MARGIN_X,
    spacing=0,
    xrange=(0, BOX),
    range=(0, BOX),
    stroke=False,
    explicit_size=True,
)


def dot(x, y, r, row, fill, opacity, stroke, stroke_w):
    """One circle: a pygal XY point whose node radius and style carry the packing."""
    tip = names[row] + (f": {values[row]:.0f}" if pd.notna(values[row]) else "")
    return {
        "value": (x - MARGIN_X - BOX_PAD, PLOT_SIZE - (y - PLOT_TOP) - BOX_PAD),
        "formatter": lambda _, t=tip: t,
        "node": {
            "r": round(r, 1),
            "style": f"fill:{fill};fill-opacity:{opacity};stroke:{stroke};stroke-width:{stroke_w}px",
        },
    }


def by_depth(depth, sector=None):
    """Circles of one level, left to right: pygal's XY sorts its points by x, and the node styles follow that order."""
    picked = [c for c in circles if c[0] == depth and (sector is None or c[5] == sector) and c[3] > 0]
    return sorted(picked, key=lambda c: c[1])


root = by_depth(0)[0]
chart.add(names[root[4]], [dot(root[1], root[2], root[3], root[4], INK_MUTED, 0.08, INK_SOFT, 4)])
sectors = [s for s in range(sector_count) if by_depth(SECTOR_DEPTH, s)]
for sector in sectors:
    group = by_depth(SECTOR_DEPTH, sector)
    chart.add(
        names[group[0][4]],
        [
            dot(x, y, r, row, IMPRINT_PALETTE[sector % len(IMPRINT_PALETTE)], 0.22, INK_SOFT, 4)
            for _, x, y, r, row, _ in group
        ],
    )
for sector in sectors:
    group = by_depth(LEAF_DEPTH, sector)
    if group:
        chart.add(
            f"{names[by_depth(SECTOR_DEPTH, sector)[0][4]]} programs",
            [
                dot(x, y, r, row, IMPRINT_PALETTE[sector % len(IMPRINT_PALETTE)], 0.9, PAGE_BG, 2)
                for _, x, y, r, row, _ in group
            ],
        )


# Labels: text on the circles, added to pygal's SVG (pygal prints one value style per chart, not one per circle)
def text(x, y, content, size, fill, weight="bold"):
    content = content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-family="DejaVu Sans, sans-serif" '
        f'font-size="{size:.0f}px" font-weight="{weight}" fill="{fill}" pointer-events="none">{content}</text>'
    )


def luminance(hex_color):
    """Relative luminance of an #RRGGBB colour."""
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


parts = []
for depth, x, y, r, row, sector in circles:
    if r <= 0:
        continue
    if depth == SECTOR_DEPTH:
        # The sector name goes into the free band of its own circle, above or below the packed leaves
        leaves = [(lx, ly, lr) for d, lx, ly, lr, _, s in circles if d == LEAF_DEPTH and s == sector]
        for size in range(SECTOR_LABEL_SIZE, 30, -2):
            half_w = CHAR_WIDTH["bold"] * len(names[row]) * size / 2
            above, below = 0.78 * size, 0.22 * size
            best = (-1e9, x, y)
            for base in range(int(y - r), int(y + r), 4):
                for cx in range(int(x - r / 2), int(x + r / 2) + 1, 10):
                    corners = [(cx + sx * half_w, base + dy) for sx in (-1, 1) for dy in (-above, below)]
                    slack = r - max(math.hypot(px - x, py - y) for px, py in corners) - 24
                    for lx, ly, lr in leaves:
                        gap_x = max(abs(lx - cx) - half_w, 0)
                        gap_y = max(base - above - ly, ly - (base + below), 0)
                        slack = min(slack, math.hypot(gap_x, gap_y) - lr - 16)
                    best = max(best, (slack - 0.02 * abs(cx - x), cx, base))
            if best[0] >= 0:
                break
        parts.append(text(best[1], best[2], names[row], size, INK))
    elif depth == LEAF_DEPTH:
        # Label size follows the circle; a name that cannot fit at the minimum size is left to the tooltip
        name, value_text = names[row], f"{values[row]:.0f}"
        fill_ink = LIGHT_INK if luminance(IMPRINT_PALETTE[sector]) < 0.18 else DARK_INK
        for with_value in (True, False):
            size = int(min(LEAF_LABEL_MAX, max(r * 0.42, LABEL_MIN_SIZE)))
            while size >= LABEL_MIN_SIZE:
                weight = "bold" if size >= 40 else "normal"
                half_w = CHAR_WIDTH[weight] * len(name) * size / 2
                half_h = size * (0.95 if with_value else 0.5)
                if math.hypot(half_w, half_h) <= r * 0.98:
                    break
                size -= 1
            if size >= LABEL_MIN_SIZE:
                break
        if size >= LABEL_MIN_SIZE:
            value_size = size * 0.78
            shown = with_value and value_size >= LABEL_MIN_SIZE
            parts.append(text(x, y + (size * 0.05 if not shown else -size * 0.05), name, size, fill_ink, weight))
            if shown:
                parts.append(text(x, y + size * 0.95, value_text, value_size, fill_ink, "normal"))

svg_text = chart.render().decode("utf-8").replace("</svg>", "".join(parts) + "</svg>")
with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg_text)
cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), write_to=f"plot-{THEME}.png")
