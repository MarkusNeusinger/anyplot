"""anyplot.ai
contour-filled: Filled Contour Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import math
import os
from itertools import pairwise

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (a single series here, so only the brand green is used)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging ramp for fields: the midpoint is the page color
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")]

# Columns: set these to your table's column names
X_POS = "X Position (a.u.)"  # role: x
Y_POS = "Y Position (a.u.)"  # role: y
INTENSITY = "Intensity"  # role: z

# Data: Gaussian peaks and a basin on a regular 80 x 80 grid
n_points = 80
grid_x, grid_y = np.meshgrid(np.linspace(-3, 3, n_points), np.linspace(-3, 3, n_points))
field = (
    1.5 * np.exp(-((grid_x - 1) ** 2 + (grid_y - 1) ** 2))
    - 1.0 * np.exp(-((grid_x + 1) ** 2 + (grid_y + 1) ** 2))
    + 0.8 * np.exp(-((grid_x - 1) ** 2 + (grid_y + 1.5) ** 2) / 0.5)
    + 0.5 * np.exp(-((grid_x + 1.5) ** 2 + (grid_y - 0.5) ** 2) / 0.8)
)
df = pd.DataFrame({X_POS: grid_x.ravel(), Y_POS: grid_y.ravel(), INTENSITY: field.ravel()})


# Plot
def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


table = df.dropna(subset=[X_POS, Y_POS]).pivot(index=Y_POS, columns=X_POS, values=INTENSITY)
xs, ys = table.columns.to_numpy(float), table.index.to_numpy(float)
z = np.ma.masked_invalid(table.to_numpy(float))

# Evenly stepped levels, symmetric about zero so the page-colored midpoint is the field's zero
peak = max(float(np.nanmax(np.abs(z))), 1e-12)
magnitude = 10 ** math.floor(math.log10(peak / 6))
step = min((m * magnitude for m in (1, 2, 2.5, 5, 10)), key=lambda s: abs(s - peak / 6))
limit = math.ceil(peak / step) * step
levels = np.arange(-limit, limit + step / 2, step)
band_colors = [ramp_color(DIV_FIELDS, 0.5 + (lo + hi) / (4 * limit)) for lo, hi in pairwise(levels)]

# Canvas and plot area (source pixels)
width, height = 3200, 1800
plot_x, plot_y, plot_w, plot_h = 330, 190, 2330, 1330


def to_px(px, py):
    return (
        plot_x + (px - xs[0]) / (xs[-1] - xs[0]) * plot_w,
        plot_y + plot_h - (py - ys[0]) / (ys[-1] - ys[0]) * plot_h,
    )


def clip(poly, bound, keep_above):
    """Sutherland-Hodgman clip of a triangle (x, y, z) against one z bound; z is linear on it."""
    sign = 1 if keep_above else -1
    out = []
    for a, b in pairwise([*poly, poly[0]]):
        a_in, b_in = sign * (a[2] - bound) >= 0, sign * (b[2] - bound) >= 0
        if a_in:
            out.append(a)
        if a_in != b_in:
            t = (bound - a[2]) / (b[2] - a[2])
            out.append(tuple(a[k] + t * (b[k] - a[k]) for k in range(3)))
    return out


def path_of(points):
    return "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b, _ in points) + " Z"


# Marching triangles: every grid cell is two triangles on which the field is linear, so each
# band is an exact polygon and each level crosses a triangle in one straight segment
band_paths = [[] for _ in band_colors]
line_paths = [[] for _ in levels]
for i in range(len(ys) - 1):
    for j in range(len(xs) - 1):
        corners = {(di, dj): (*to_px(xs[j + dj], ys[i + di]), z[i + di, j + dj]) for di in (0, 1) for dj in (0, 1)}
        for tri in ([corners[0, 0], corners[0, 1], corners[1, 1]], [corners[0, 0], corners[1, 1], corners[1, 0]]):
            values = [p[2] for p in tri]
            if not np.all(np.isfinite(values)):
                continue
            for k, (lo, hi) in enumerate(pairwise(levels)):
                if max(values) < lo or min(values) > hi:
                    continue
                piece = clip(clip(tri, lo, True), hi, False)
                if len(piece) >= 3:
                    band_paths[k].append(path_of(piece))
            for k, level in enumerate(levels):
                crossings = [
                    tuple(a[m] + (level - a[2]) / (b[2] - a[2]) * (b[m] - a[m]) for m in range(2))
                    for a, b in pairwise([*tri, tri[0]])
                    if (a[2] - level) * (b[2] - level) < 0
                ]
                if crossings:  # a strict sign change crosses a triangle's edges in pairs
                    (x1, y1), (x2, y2) = crossings
                    line_paths[k].append(f"M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}")

svg_parts = []

# Filled bands between neighboring levels; the same-colored hairline hides anti-aliasing seams
for paths, color in zip(band_paths, band_colors, strict=True):
    svg_parts.append(f'<path d="{" ".join(paths)}" fill="{color}" stroke="{color}" stroke-width="1.5"/>')

# Contour lines along every band boundary, one path per level so the opacity never doubles at joints
for paths in line_paths[1:-1]:
    svg_parts.append(
        f'<path d="{" ".join(paths)}" fill="none" stroke="{INK}" stroke-width="2.5" '
        f'stroke-opacity="0.5" stroke-linejoin="round" stroke-linecap="round"/>'
    )

# Axis frame, ticks and titles
svg_parts.append(
    f'<rect x="{plot_x}" y="{plot_y}" width="{plot_w}" height="{plot_h}" fill="none" stroke="{INK_SOFT}" stroke-width="2.5"/>'
)
for tick in np.linspace(xs[0], xs[-1], 7):
    tx, ty = to_px(tick, ys[0])
    svg_parts.append(
        f'<line x1="{tx:.1f}" y1="{ty}" x2="{tx:.1f}" y2="{ty + 16}" stroke="{INK_SOFT}" stroke-width="2.5"/>'
    )
    svg_parts.append(
        f'<text x="{tx:.1f}" y="{ty + 62}" text-anchor="middle" fill="{INK_SOFT}" '
        f'style="font-size:44px;font-family:sans-serif">{tick:g}</text>'
    )
svg_parts.append(
    f'<text x="{plot_x + plot_w / 2}" y="{plot_y + plot_h + 145}" text-anchor="middle" fill="{INK}" '
    f'style="font-size:56px;font-family:sans-serif">{X_POS}</text>'
)
for tick in np.linspace(ys[0], ys[-1], 7):
    tx, ty = to_px(xs[0], tick)
    svg_parts.append(
        f'<line x1="{tx - 16}" y1="{ty:.1f}" x2="{tx}" y2="{ty:.1f}" stroke="{INK_SOFT}" stroke-width="2.5"/>'
    )
    svg_parts.append(
        f'<text x="{tx - 28}" y="{ty + 15:.1f}" text-anchor="end" fill="{INK_SOFT}" '
        f'style="font-size:44px;font-family:sans-serif">{tick:g}</text>'
    )
y_title_x, y_title_y = plot_x - 175, plot_y + plot_h / 2
svg_parts.append(
    f'<text x="{y_title_x}" y="{y_title_y}" text-anchor="middle" fill="{INK}" '
    f'style="font-size:56px;font-family:sans-serif" transform="rotate(-90, {y_title_x}, {y_title_y})">{Y_POS}</text>'
)

# Discrete color bar: one swatch per band, labeled at the levels
cb_x, cb_w = plot_x + plot_w + 90, 70
cb_h = plot_h * 0.9
cb_y = plot_y + plot_h - cb_h
seg_h = cb_h / len(band_colors)
for i, color in enumerate(band_colors):
    top = cb_y + cb_h - (i + 1) * seg_h
    svg_parts.append(
        f'<rect x="{cb_x}" y="{top:.1f}" width="{cb_w}" height="{seg_h:.1f}" fill="{color}" '
        f'stroke="{color}" stroke-width="1.5"/>'
    )
svg_parts.append(
    f'<rect x="{cb_x}" y="{cb_y:.1f}" width="{cb_w}" height="{cb_h:.1f}" fill="none" stroke="{INK_SOFT}" stroke-width="2.5"/>'
)
for i, level in enumerate(levels):
    ly = cb_y + cb_h - i * seg_h
    svg_parts.append(
        f'<line x1="{cb_x + cb_w}" y1="{ly:.1f}" x2="{cb_x + cb_w + 12}" y2="{ly:.1f}" stroke="{INK_SOFT}" stroke-width="2.5"/>'
    )
    svg_parts.append(
        f'<text x="{cb_x + cb_w + 24}" y="{ly + 14:.1f}" fill="{INK_SOFT}" '
        f'style="font-size:40px;font-family:sans-serif">{level:.2f}</text>'
    )
svg_parts.append(
    f'<text x="{cb_x}" y="{cb_y - 40:.1f}" fill="{INK}" style="font-size:52px;font-family:sans-serif">{INTENSITY}</text>'
)

# pygal supplies the canvas, background and title; the contour drawing is injected into its SVG
title = "contour-filled · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    font_family="sans-serif",
)
chart = pygal.XY(
    width=width,
    height=height,
    style=custom_style,
    title=title,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_dots=False,
    stroke=False,
    margin_left=plot_x,
    margin_right=width - plot_x - plot_w,
    margin_top=plot_y - 76,  # pygal adds the title's height on top
    margin_bottom=height - plot_y - plot_h,
    xrange=(xs.mean() - (xs[-1] - xs[0]) / 2.08, xs.mean() + (xs[-1] - xs[0]) / 2.08),  # pygal pads each end by 2 %
    range=(ys.mean() - (ys[-1] - ys[0]) / 2.08, ys.mean() + (ys[-1] - ys[0]) / 2.08),
)
# Invisible dots on every third grid point carry the hover text of the page; the picture stays the same
hover_dots = [
    {
        "value": (float(xs[j]), float(ys[i])),
        "label": f"{z[i, j]:.2f}",
        "formatter": lambda p: f"({p[0]:.2f}, {p[1]:.2f})",
        "node": {"r": 22, "opacity": 0},
    }
    for i in range(0, len(ys), 3)
    for j in range(0, len(xs), 3)
    if np.isfinite(z[i, j])
]
chart.add(INTENSITY, hover_dots, show_dots=True, stroke=False)

output_svg = chart.render(is_unicode=True).replace(
    "</svg>", '<g pointer-events="none">' + "\n".join(svg_parts) + "\n</g></svg>"
)

# Save
cairosvg.svg2png(bytestring=output_svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{title}</title>
    <style>
        body {{ margin: 0; display: flex; justify-content: center; align-items: center; min-height: 100vh; background: {PAGE_BG}; }}
    </style>
</head>
<body>
    <figure class="chart" style="width: 100%; margin: 0;">
        {output_svg}
    </figure>
</body>
</html>
"""
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html_content)
