"""anyplot.ai
ternary-density: Ternary Density Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import math
import os
import re
from itertools import pairwise

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.stats import gaussian_kde


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint field ramp (imprint_seq, fields): the density fills the triangle, so it takes the fields stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
CONTOUR_LIGHT, CONTOUR_DARK = (
    "#FAF8F1",
    "#1A1A17",
)  # each contour takes the one that contrasts with the ramp at its level

# Constants
TOTAL = 100  # components are shares of a constant total
CONTOUR_LEVELS = [0.2, 0.4, 0.6, 0.8]  # fractions of the peak density
GRID_STEPS = [25, 50, 75]  # ternary grid lines and tick labels, in percent
SIZE = 2400  # square canvas
MARGIN = 60  # pygal plot margin at left and right
TRI_WIDTH = 1800  # triangle width in pixels
TRI_LEFT = 190  # pixel x of the bottom-left corner
TRI_BASE = 1900  # pixel y of the triangle's base

# Columns: set these to your table's column names
SWEET = "Sweet (%)"  # role: component_a
SOUR = "Sour (%)"  # role: component_b
BITTER = "Bitter (%)"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("flavors.csv")
rng = np.random.default_rng(7)
# Fruit sodas and juices: sweet-led, with a sour edge
sodas = rng.dirichlet([14, 6, 1.6], 320) * TOTAL
# Coffee and dark tea: bitter-led, little sweetness
coffee = rng.dirichlet([2.6, 2.4, 14], 280) * TOTAL
# Chocolate and malt drinks: a ridge along the sweet-bitter edge, almost no sour
cocoa = rng.dirichlet([1, 0.12, 1], 260) * TOTAL
cocoa[:, 1] = cocoa[:, 1] * 0.25
cocoa = cocoa / cocoa.sum(axis=1, keepdims=True) * TOTAL
samples = np.vstack([sodas, coffee, cocoa])
df = pd.DataFrame({SWEET: samples[:, 0], SOUR: samples[:, 1], BITTER: samples[:, 2]})

# Plot: ternary -> Cartesian (bottom-left Sweet, bottom-right Sour, top Bitter)
H = math.sqrt(3) / 2
table = df[[SWEET, SOUR, BITTER]].dropna()
shares = table.to_numpy() / table.sum(axis=1).to_numpy()[:, None]
px = shares[:, 1] + shares[:, 2] / 2
py = H * shares[:, 2]
VERTEX = {"left": (0.0, 0.0), "right": (1.0, 0.0), "top": (0.5, H)}


def to_xy(a, b, c):
    """Ternary shares (sweet, sour, bitter) to Cartesian coordinates."""
    return b + c / 2, H * c


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def clip_to_triangle(p, q):
    """The part of segment p-q inside the triangle, or None when none of it is."""
    for a, b, c in ((0.0, 1.0, 0.0), (math.sqrt(3), -1.0, 0.0), (-math.sqrt(3), -1.0, math.sqrt(3))):
        d0, d1 = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if d0 < 0 and d1 < 0:
            return None
        if d0 < 0:
            w = d0 / (d0 - d1)
            p = (p[0] + w * (q[0] - p[0]), p[1] + w * (q[1] - p[1]))
        elif d1 < 0:
            w = d1 / (d1 - d0)
            q = (q[0] + w * (p[0] - q[0]), q[1] + w * (p[1] - q[1]))
    return p, q


# Density on a fine grid that reaches past the triangle, so the surface and its contours are
# computed without a cut-off edge and are clipped to the triangle afterwards
step = 1 / 179
gx = np.arange(-4, 184) * step
gy = np.arange(-4, int(H / step) + 5) * step
GX, GY = np.meshgrid(gx, gy)
kde = gaussian_kde(np.vstack([px, py]), bw_method=0.16)
Z = kde(np.vstack([GX.ravel(), GY.ravel()])).reshape(GX.shape)
dist = np.minimum.reduce([GY, (np.sqrt(3) * GX - GY) / 2, (np.sqrt(3) * (1 - GX) - GY) / 2])  # >= 0 inside
inside = dist >= -1e-9
Z_rel = Z / Z[inside].max()

# Density raster: imprint_seq fields ramp, cells reach just past the edge and are clipped to the triangle
drawn = dist >= -2.5 * step
lut = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]
cell_hex = np.array(lut)[np.clip(np.round(Z_rel * 255), 0, 255).astype(int)]

# Contours of the whole density surface: marching squares, clipped to the triangle, one pygal series per polyline
contours = []
for level in CONTOUR_LEVELS:
    segments = []
    for i in range(len(gy) - 1):
        for j in range(len(gx) - 1):
            corners = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            hits = []
            for k in range(4):
                (i0, j0), (i1, j1) = corners[k], corners[(k + 1) % 4]
                v0, v1 = Z_rel[i0, j0], Z_rel[i1, j1]
                if (v0 - level) * (v1 - level) < 0:
                    w = (level - v0) / (v1 - v0)
                    hits.append((gx[j0] + w * (gx[j1] - gx[j0]), gy[i0] + w * (gy[i1] - gy[i0])))
            for k in range(0, len(hits) - 1, 2):
                clipped = clip_to_triangle(hits[k], hits[k + 1])
                if clipped is not None:
                    segments.append(clipped)
    # Chain the segments that share an end point into polylines
    ends = {}
    for n, seg in enumerate(segments):
        for p in seg:
            ends.setdefault((round(p[0], 9), round(p[1], 9)), []).append(n)
    used = [False] * len(segments)
    for n in range(len(segments)):
        if used[n]:
            continue
        used[n] = True
        line = list(segments[n])
        for _ in range(2):  # grow at the tail, then reverse and grow at the other end
            while True:
                tail = (round(line[-1][0], 9), round(line[-1][1], 9))
                nxt = next((m for m in ends[tail] if not used[m]), None)
                if nxt is None:
                    break
                used[nxt] = True
                a, b = segments[nxt]
                line.append(b if (round(a[0], 9), round(a[1], 9)) == tail else a)
            line.reverse()
        rgb = [int(ramp_color(SEQ_FIELDS, level)[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        lum = sum(w * ((v + 0.055) / 1.055) ** 2.4 for w, v in zip((0.2126, 0.7152, 0.0722), rgb, strict=True))
        contours.append((line, CONTOUR_DARK if lum > 0.18 else CONTOUR_LIGHT, level))

# Ternary grid: lines of constant share, parallel to the triangle's sides
grid_lines = []
for s in GRID_STEPS:
    f = s / TOTAL
    grid_lines.append([to_xy(1 - f, 0, f), to_xy(0, 1 - f, f)])  # constant bitter
    grid_lines.append([to_xy(1 - f, f, 0), to_xy(0, f, 1 - f)])  # constant sour
    grid_lines.append([to_xy(f, 0, 1 - f), to_xy(f, 1 - f, 0)])  # constant sweet

# Edge tick labels, each edge naming the component whose grid lines end on it:
# sweet along the bottom, bitter up the left edge, sour down the right edge
tick_points = []
for s in GRID_STEPS:
    f = s / TOTAL
    bx, by = to_xy(f, 1 - f, 0)
    lx, ly = to_xy(1 - f, 0, f)
    rx, ry = to_xy(0, f, 1 - f)
    tick_points.append({"value": (bx, by - 0.045), "label": f"{s}%"})
    tick_points.append({"value": (lx - 0.055, ly - 0.012), "label": f"{s}%"})
    tick_points.append({"value": (rx + 0.055, ry - 0.012), "label": f"{s}%"})

# Chart: pygal XY draws the frame, grid, contours and labels
x_pad = (TRI_LEFT - MARGIN) / TRI_WIDTH
XR = (-x_pad, -x_pad + (SIZE - 2 * MARGIN) / TRI_WIDTH)
series = (
    [("triangle", [VERTEX["left"], VERTEX["right"], VERTEX["top"], VERTEX["left"]], INK, 4, None)]
    + [("grid", g, INK_SOFT, 3, "12,9") for g in grid_lines]
    + [
        (
            "contour",
            [
                {"value": p, "label": f"Density contour at {level:.0%} of the peak", "node": {"r": 14, "opacity": 0}}
                for p in line
            ],
            color,
            3,
            None,
        )
        for line, color, level in contours
    ]
)
style = Style(
    background=PAGE_BG,
    plot_background="transparent",
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(s[2] for s in series) + (INK_SOFT,),
    title_font_size=54,
    value_font_size=40,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=40,
    font_family="sans-serif",
    title_font_family="sans-serif",
    value_font_family="sans-serif",
)

# Equalise the pixel scale of both axes so the triangle is equilateral, and put its base at TRI_BASE;
# each pass renders the chart and reads the triangle's corners back from the SVG
YR = (-0.16, 1 - 0.16)
for _ in range(5):
    chart = pygal.XY(
        width=SIZE,
        height=SIZE,
        style=style,
        title="Beverage Flavor Profiles\nternary-density · python · pygal · anyplot.ai",
        show_legend=False,
        show_x_labels=False,
        show_y_labels=False,
        show_x_guides=False,
        show_y_guides=False,
        show_minor_x_labels=False,
        show_minor_y_labels=False,
        dots_size=0,
        xrange=XR,
        range=YR,
        margin_left=MARGIN,
        margin_right=MARGIN,
        margin_bottom=MARGIN,
        margin_top=40,
        stroke=True,
    )
    for name, pts, _, width, dash in series:
        stroke_style = {"width": width, "linecap": "round", "linejoin": "round"}
        if dash:
            stroke_style["dasharray"] = dash
        # only the contours carry invisible hover dots; the picture keeps its lines alone
        chart.add(name, pts, stroke_style=stroke_style, show_dots=name == "contour", formatter=lambda p: "")
    svg = chart.render(is_unicode=True)
    plot_group = re.search(r'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot">', svg)
    frame = re.search(r'<path d="M([\d. -]+) L([\d. -]+)" class="line reactive nofill"', svg)
    ox, oy = float(plot_group.group(1)), float(plot_group.group(2))
    nums = [float(v) for v in (frame.group(1) + " " + frame.group(2)).split()]
    corners = list(zip(nums[0::2], nums[1::2], strict=True))
    x0, y0 = corners[0]
    sx = corners[1][0] - corners[0][0]  # pixels per unit along x
    sy = (corners[0][1] - corners[2][1]) / H  # pixels per unit along y
    top = (TRI_BASE - oy) / sx
    YR = (top - (YR[1] - YR[0]) * sy / sx, top)
    x_pad = (TRI_LEFT - ox) / TRI_WIDTH
    XR = (-x_pad, -x_pad + sx * (XR[1] - XR[0]) / TRI_WIDTH)

# Raster under the series, clipped to the triangle; colorbar and vertex labels on top.
# Pixel positions are inside the translated plot group for the raster and on the canvas for the overlay.
tri = " ".join(f"{x0 + x * sx:.1f},{y0 - y * sx:.1f}" for x, y in (VERTEX["left"], VERTEX["right"], VERTEX["top"]))
cw = sx * step
rects = "".join(
    f'<rect x="{x0 + gx[j] * sx - cw / 2:.1f}" y="{y0 - gy[i] * sx - cw / 2:.1f}" '
    f'width="{cw + 0.6:.1f}" height="{cw + 0.6:.1f}" fill="{cell_hex[i, j]}" />'
    for i in range(len(gy))
    for j in range(len(gx))
    if drawn[i, j]
)
image = f'<clipPath id="tri-clip"><polygon points="{tri}" /></clipPath><g clip-path="url(#tri-clip)">{rects}</g>'
# the first rect of the plot group is the plot background; place the raster right after it
svg = re.sub(
    r'(<g transform="translate\([\d.]+, [\d.]+\)" class="plot">)(<rect[^>]*/>)',
    r"\1\2" + image.replace("\\", "\\\\"),
    svg,
    count=1,
)

cb_w, cb_h = 44, 0.55 * SIZE
cb_x = ox + x0 + sx + 120
cb_y = oy + y0 - H * sx + 130
steps = 60
bar = "".join(
    f'<rect x="{cb_x:.1f}" y="{cb_y + i / steps * cb_h:.1f}" width="{cb_w}" height="{cb_h / steps + 1:.1f}" '
    f'fill="{ramp_color(SEQ_FIELDS, 1 - i / (steps - 1))}" />'
    for i in range(steps)
)
ticks = "".join(
    f'<text x="{ox + x0 + p["value"][0] * sx:.1f}" y="{oy + y0 - p["value"][1] * sx + 14:.1f}" font-size="40" '
    f'fill="{INK_SOFT}" text-anchor="middle">{p["label"]}</text>'
    for p in tick_points
)
base_y, apex_y = oy + y0, oy + y0 - H * sx
overlay = (
    f'<g font-family="sans-serif" fill="{INK}">'
    f'<text x="{ox + x0 + 60:.1f}" y="{base_y + 110:.1f}" font-size="56" font-weight="bold" text-anchor="middle">{SWEET}</text>'
    f'<text x="{ox + x0 + sx - 60:.1f}" y="{base_y + 110:.1f}" font-size="56" font-weight="bold" text-anchor="middle">{SOUR}</text>'
    f'<text x="{ox + x0 + sx / 2:.1f}" y="{apex_y - 40:.1f}" font-size="56" font-weight="bold" text-anchor="middle">{BITTER}</text>'
    f"{ticks}"
    f'<text x="{cb_x + cb_w / 2:.1f}" y="{cb_y - 30:.1f}" font-size="44" font-weight="bold" text-anchor="middle">Density</text>'
    f"{bar}"
    f'<rect x="{cb_x:.1f}" y="{cb_y:.1f}" width="{cb_w}" height="{cb_h:.1f}" fill="none" stroke="{INK}" stroke-width="2" />'
    f'<text x="{cb_x + cb_w + 14:.1f}" y="{cb_y + 14:.1f}" font-size="36" fill="{INK_SOFT}">High</text>'
    f'<text x="{cb_x + cb_w + 14:.1f}" y="{cb_y + cb_h + 6:.1f}" font-size="36" fill="{INK_SOFT}">Low</text>'
    "</g>"
)
svg = svg.replace("</svg>", overlay + "</svg>")

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
