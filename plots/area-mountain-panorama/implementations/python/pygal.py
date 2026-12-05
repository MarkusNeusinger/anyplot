""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
SKY_TOP = "#BDD8EC" if THEME == "light" else "#1B2A3D"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 is the ridgeline, position 2 marks the summits
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Semantic rock tones: a dark solid silhouette in front of a lighter, hazier range that fades toward the sky
SILHOUETTE = "#2E3B37" if THEME == "light" else "#3F514B"
DEPTH_RANGE = "#A9B5B0" if THEME == "light" else "#2A3430"

# Constants
COMPASS = ["W", "SW", "S", "SE", "E"]  # bearing labels, spread evenly over the viewing range
LABEL_OFFSETS = [76, 236, 396, 556]  # label tiers in meters above the tallest summit
FOCAL_TIER = 3  # the anchor summit takes the topmost tier

# Columns: set these to your table's column names
ANGLE = "Bearing (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: peak
SUMMIT = "Summit elevation (m)"  # role: extra
DEPTH = "Background range (m)"  # role: extra
FOCAL = "Anchor summit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# One row per skyline sample; summit rows carry the peak name, the anchor summit is flagged.
rng = np.random.default_rng(42)
peaks = [  # Bernese Oberland (Switzerland), thirteen peaks viewed W → E from the north
    ("Gspaltenhorn", 15, 3437),
    ("Blümlisalp", 32, 3660),
    ("Doldenhorn", 50, 3638),
    ("Balmhorn", 67, 3698),
    ("Altels", 82, 3629),
    ("Wildstrubel", 105, 3244),
    ("Schreckhorn", 135, 4078),
    ("Finsteraarhorn", 158, 4274),
    ("Eiger", 192, 3967),
    ("Mönch", 210, 4107),
    ("Jungfrau", 230, 4158),
    ("Silberhorn", 248, 3695),
    ("Grosshorn", 265, 3754),
]
# Asymmetric tent functions: a distinct right/left slope ratio per summit
asym = [0.60, 0.80, 0.55, 0.75, 0.65, 0.85, 0.50, 0.70, 0.60, 0.90, 0.65, 0.75, 0.80]
view = (0.0, 280.0)
base = np.linspace(*view, 1025)
angle = np.union1d(base, [pos for _, pos, _ in peaks])


def midpoint_displacement(start, end, amp):
    """Fractal ridge on the 1025-point base grid, interpolated onto the sample angles."""
    line = np.zeros(len(base))
    line[0], line[-1] = start, end
    step = len(base) - 1
    while step > 1:
        half = step // 2
        for i in range(0, len(base) - step, step):
            line[i + half] = (line[i] + line[i + step]) / 2.0 + rng.normal() * amp
        amp *= 0.62
        step = half
    return np.interp(angle, base, line)


ridge = np.clip(midpoint_displacement(3100.0, 3000.0, 310.0), 2750.0, 3450.0)
for (_, pos, elev), ratio in zip(peaks, asym, strict=False):
    left_w = 7.0 + (elev - 3000) / 200.0
    width = np.where(angle <= pos, left_w, left_w * ratio)
    ridge = np.maximum(ridge, 2600.0 + (elev - 2600.0) * np.maximum(0.0, 1.0 - np.abs(angle - pos) / width))
ridge += rng.normal(size=len(angle)) * 18.0
for _, pos, elev in peaks:  # keep each summit the local apex despite the noise
    near = np.abs(angle - pos) < 1.5
    ridge[near] = np.minimum(ridge[near], elev - 2.0)
depth = np.clip(midpoint_displacement(3300.0, 3200.0, 240.0), 3050.0, 3650.0) + rng.normal(size=len(angle)) * 10.0

df = pd.DataFrame({ANGLE: angle, ELEVATION: ridge, DEPTH: depth, PEAK: None, SUMMIT: np.nan, FOCAL: False})
for name, pos, elev in peaks:
    df.loc[df[ANGLE] == pos, [ELEVATION, PEAK, SUMMIT]] = [float(elev), name, float(elev)]
df.loc[df[PEAK] == "Jungfrau", FOCAL] = True

# Plot: reads only df and the constants above
summits = df.dropna(subset=[SUMMIT])
x_min, x_max = df[ANGLE].min(), df[ANGLE].max()
tallest = summits[ELEVATION].max()
y_floor = np.floor((min(df[ELEVATION].min(), df[DEPTH].min()) - 300) / 100) * 100
y_ceil = tallest + LABEL_OFFSETS[-1] + 260
subtitle = f"{len(summits)} peaks of the Swiss Bernese Oberland, viewed W → E from the north"
focal = summits[summits[FOCAL]]
if len(focal):
    subtitle += f" · {focal[PEAK].iloc[0]} ({focal[ELEVATION].iloc[0]:,.0f} m) is the anchor summit"

CANVAS_W, CANVAS_H = 3200, 1800
font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background="transparent",
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(DEPTH_RANGE, SILHOUETTE, IMPRINT_PALETTE[0], IMPRINT_PALETTE[1]),
    font_family=font,
    title_font_family=font,
    label_font_family=font,
    major_label_font_family=font,
    tooltip_font_family=font,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    tooltip_font_size=30,
    stroke_width=2,
    opacity="1",
    opacity_hover=".85",
    transition="200ms ease-in",
)

chart = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    style=custom_style,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    margin_left=220,
    margin_right=80,
    margin_top=190,
    margin_bottom=140,
    xrange=(x_min, x_max),
    range=(y_floor, y_ceil),
    fill=True,
    show_dots=False,
    stroke_style={"width": 2},
    truncate_label=-1,
)

samples = df[[ANGLE, ELEVATION, DEPTH]].to_numpy(dtype=float)
chart.add("Background range", [{"value": (a, d)} for a, _, d in samples])
chart.add("Silhouette", [{"value": (a, e)} for a, e, _ in samples])
chart.add("Ridgeline", [{"value": (a, e)} for a, e, _ in samples], fill=False, stroke_style={"width": 3})
chart.add(
    "Peaks",
    [
        {"value": (row[ANGLE], row[ELEVATION]), "label": f"{row[PEAK]} · {row[ELEVATION]:,.0f} m"}
        for _, row in summits.iterrows()
    ],
    show_dots=True,
    dots_size=9,
    stroke=False,
    fill=False,
)

# Render the pygal SVG; back-compute the plot box from the two outer summit dots
base_svg = chart.render(is_unicode=True)
dots = [
    (float(cx), float(cy)) for cx, cy in re.findall(r'<circle cx="([-\d.]+)" cy="([-\d.]+)"[^>]*class="dot', base_svg)
]
(p1x, p1y), (p2x, p2y) = dots[0], dots[-1]
first, last = summits.iloc[0], summits.iloc[-1]
x_scale = (p2x - p1x) / (last[ANGLE] - first[ANGLE])
y_scale = (p2y - p1y) / (last[ELEVATION] - first[ELEVATION])
# The dots live inside pygal's translated plot group; the chrome is drawn in canvas coordinates
shift_x, shift_y = (float(v) for v in re.search(r'translate\(([-\d.]+), ([-\d.]+)\)" class="plot"', base_svg).groups())
x_off = p1x + shift_x - first[ANGLE] * x_scale
y_off = p1y + shift_y - first[ELEVATION] * y_scale
plot_left, plot_right = x_min * x_scale + x_off, x_max * x_scale + x_off
plot_top, plot_bottom = y_ceil * y_scale + y_off, y_floor * y_scale + y_off
plot_w, plot_h = plot_right - plot_left, plot_bottom - plot_top

# Chrome injected before pygal's plot group: sky, axes, title, labels
svg_parts = [
    f'<rect x="0" y="0" width="{CANVAS_W}" height="{CANVAS_H}" fill="{PAGE_BG}" stroke="none"/>',
    f"""<defs>
        <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="{SKY_TOP}"/>
            <stop offset="100%" stop-color="{PAGE_BG}"/>
        </linearGradient>
        <clipPath id="plotClip">
            <rect x="{plot_left - shift_x:.2f}" y="{plot_top - shift_y:.2f}" width="{plot_w:.2f}" height="{plot_h:.2f}"/>
        </clipPath>
    </defs>""",
    f'<rect x="{plot_left:.2f}" y="{plot_top:.2f}" width="{plot_w:.2f}" height="{plot_h:.2f}" '
    f'fill="url(#skyGrad)" stroke="none"/>',
]

# Title: font size shrinks with the length of the mandated string
title_str = "Bernese Oberland · area-mountain-panorama · python · pygal · anyplot.ai"
title_fs = max(44, round(66 * 67 / len(title_str)))
svg_parts.append(
    f'<text x="{CANVAS_W / 2:.2f}" y="100" text-anchor="middle" fill="{INK}" '
    f'style="font-size:{title_fs}px;font-weight:500;font-family:{font}">{title_str}</text>'
)
svg_parts.append(
    f'<text x="{CANVAS_W / 2:.2f}" y="152" text-anchor="middle" fill="{INK_SOFT}" '
    f'style="font-size:36px;font-family:{font}">{subtitle}</text>'
)

# Y axis: gridlines, tick labels and title
for v in range(int(np.ceil(y_floor / 500) * 500), int(y_ceil), 500):
    ty = v * y_scale + y_off
    svg_parts.append(
        f'<text x="{plot_left - 16:.2f}" y="{ty + 14:.2f}" text-anchor="end" fill="{INK_SOFT}" '
        f'style="font-size:44px;font-family:{font}">{v:,}</text>'
    )
    svg_parts.append(
        f'<line x1="{plot_left:.2f}" y1="{ty:.2f}" x2="{plot_right:.2f}" y2="{ty:.2f}" '
        f'stroke="{INK}" stroke-opacity="0.10" stroke-width="1.2"/>'
    )
y_title_x, y_title_y = plot_left - 150, plot_top + plot_h / 2
svg_parts.append(
    f'<text x="{y_title_x:.2f}" y="{y_title_y:.2f}" text-anchor="middle" fill="{INK}" '
    f'style="font-size:44px;font-family:{font}" '
    f'transform="rotate(-90,{y_title_x:.2f},{y_title_y:.2f})">{ELEVATION}</text>'
)

# Compass bearings along the x axis
for k, label in enumerate(COMPASS):
    tx = (x_min + (x_max - x_min) * (k + 0.5) / len(COMPASS)) * x_scale + x_off
    svg_parts.append(
        f'<text x="{tx:.2f}" y="{plot_bottom + 56:.2f}" text-anchor="middle" fill="{INK_SOFT}" '
        f'style="font-size:40px;font-family:{font}">{label}</text>'
    )

# L-shaped axis frame
svg_parts.append(
    f'<line x1="{plot_left:.2f}" y1="{plot_top:.2f}" x2="{plot_left:.2f}" y2="{plot_bottom:.2f}" '
    f'stroke="{INK_SOFT}" stroke-width="2"/>'
)
svg_parts.append(
    f'<line x1="{plot_left:.2f}" y1="{plot_bottom:.2f}" x2="{plot_right:.2f}" y2="{plot_bottom:.2f}" '
    f'stroke="{INK_SOFT}" stroke-width="2"/>'
)

# Peak labels: staggered tiers, the anchor summit on the topmost tier
for i, (_, row) in enumerate(summits.iterrows()):
    is_focal = bool(row[FOCAL])
    tier = FOCAL_TIER if is_focal else i % (len(LABEL_OFFSETS) - 1)
    sx = row[ANGLE] * x_scale + x_off
    sy_summit = row[ELEVATION] * y_scale + y_off
    sy_label = (tallest + LABEL_OFFSETS[tier]) * y_scale + y_off
    svg_parts.append(
        f'<line x1="{sx:.2f}" y1="{sy_summit - 10:.2f}" x2="{sx:.2f}" y2="{sy_label + (46 if is_focal else 34) + 14:.2f}" '
        f'stroke="{INK if is_focal else INK_SOFT}" stroke-opacity="{0.85 if is_focal else 0.45}" '
        f'stroke-width="{2.4 if is_focal else 1.4}"/>'
    )
    name_fs, elev_fs = (46, 38) if is_focal else (34, 30)
    svg_parts.append(
        f'<text x="{sx:.2f}" y="{sy_label:.2f}" text-anchor="middle" fill="{INK if is_focal else INK_SOFT}" '
        f'style="font-size:{name_fs}px;font-weight:{700 if is_focal else 600};font-family:{font}">{row[PEAK]}</text>'
    )
    svg_parts.append(
        f'<text x="{sx:.2f}" y="{sy_label + name_fs + 2:.2f}" text-anchor="middle" '
        f'fill="{INK_SOFT if is_focal else INK_MUTED}" style="font-size:{elev_fs}px;font-family:{font}">'
        f"{row[ELEVATION]:,.0f} m</text>"
    )

# Inject the chrome before pygal's plot group so silhouette and interactive dots stay on top
plot_idx = base_svg.find('class="plot"')
insert_idx = base_svg.rfind("<g", 0, plot_idx)
output_svg = base_svg[:insert_idx] + "\n".join(svg_parts) + "\n" + base_svg[insert_idx:]
output_svg = output_svg.replace('class="plot"', 'class="plot" clip-path="url(#plotClip)"', 1)

cairosvg.svg2png(bytestring=output_svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=CANVAS_W)

html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>area-mountain-panorama · python · pygal · anyplot.ai</title>
    <style>
        body {{ margin: 0; background: {PAGE_BG}; display: flex;
                justify-content: center; align-items: center; min-height: 100vh; }}
        .chart {{ max-width: 100%; height: auto; }}
    </style>
</head>
<body>
    <figure class="chart">
        {output_svg}
    </figure>
</body>
</html>
"""
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html_content)
