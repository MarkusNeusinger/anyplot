"""anyplot.ai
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
LABEL_OFFSETS = [76, 236, 396, 556]  # label tiers in meters above the tallest summit
FOCAL_TIER = 3  # the anchor summit takes the topmost tier

# Columns: set these to your table's column names
ANGLE = "Bearing from Bern (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: name
SUMMIT = "Summit elevation (m)"  # role: peaks
DEPTH = "Background range (m)"  # role: extra
FOCAL = "Anchor summit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# One row per skyline sample; summit rows carry the peak name, the anchor summit is flagged.
rng = np.random.default_rng(42)
peaks = [  # Bernese Oberland (Switzerland), thirteen peaks at their compass bearings from Bern, looking south
    ("Schreckhorn", 128.0, 4078),
    ("Finsteraarhorn", 131.5, 4274),
    ("Eiger", 134.2, 3967),
    ("Mönch", 135.0, 4107),
    ("Silberhorn", 138.8, 3695),
    ("Jungfrau", 139.4, 4158),
    ("Grosshorn", 147.5, 3754),
    ("Gspaltenhorn", 151.0, 3437),
    ("Blümlisalp", 153.8, 3660),
    ("Doldenhorn", 158.0, 3638),
    ("Altels", 159.4, 3629),
    ("Balmhorn", 162.1, 3698),
    ("Wildstrubel", 174.7, 3244),
]
# Asymmetric tent functions: a distinct right/left slope ratio per summit
asym = [0.50, 0.70, 0.60, 0.90, 0.75, 0.65, 0.80, 0.60, 0.80, 0.55, 0.65, 0.75, 0.85]
view = (124.0, 178.0)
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
    left_w = 1.6 + (elev - 3000) / 1000.0
    width = np.where(angle <= pos, left_w, left_w * ratio)
    ridge = np.maximum(ridge, 2600.0 + (elev - 2600.0) * np.maximum(0.0, 1.0 - np.abs(angle - pos) / width))
ridge += rng.normal(size=len(angle)) * 18.0
for _, pos, elev in peaks:  # keep each summit the local apex despite the noise
    near = np.abs(angle - pos) < 0.3
    ridge[near] = np.minimum(ridge[near], elev - 2.0)
depth = np.clip(midpoint_displacement(3300.0, 3200.0, 240.0), 3050.0, 3650.0) + rng.normal(size=len(angle)) * 10.0

df = pd.DataFrame({ANGLE: angle, ELEVATION: ridge, DEPTH: depth, PEAK: None, SUMMIT: np.nan, FOCAL: False})
for name, pos, elev in peaks:
    df.loc[df[ANGLE] == pos, [ELEVATION, PEAK, SUMMIT]] = [float(elev), name, float(elev)]
df.loc[df[PEAK] == "Jungfrau", FOCAL] = True

# Plot: reads only df and the constants above
summits = df.dropna(subset=[SUMMIT])
x_min, x_max = df[ANGLE].min(), df[ANGLE].max()
x_mid, x_span = (x_min + x_max) / 2, x_max - x_min
PYGAL_X_PAD = 1.0407  # pygal widens an XY xrange by about 4 %, so the data span is shrunk to land on the plot box
tallest = summits[ELEVATION].max()
y_floor = np.floor((min(df[ELEVATION].min(), df[DEPTH].min()) - 300) / 100) * 100
y_ceil = tallest + LABEL_OFFSETS[-1] + 260
subtitle = f"{len(summits)} peaks of the Swiss Bernese Oberland, seen from Bern, looking south"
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
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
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
    show_x_labels=True,
    show_y_labels=True,
    show_x_guides=False,
    show_y_guides=True,
    x_labels=list(range(int(np.ceil(x_min / 10) * 10), int(x_max) + 1, 10)),
    x_value_formatter=lambda v: f"{v:.0f}°",
    y_labels=list(range(int(np.ceil(y_floor / 500) * 500), int(y_ceil), 500)),
    value_formatter=lambda v: f"{v:,.0f}",
    x_title=ANGLE,
    y_title=ELEVATION,
    margin_left=120,
    margin_right=80,
    margin_top=190,
    margin_bottom=40,
    xrange=(x_mid - x_span / 2 / PYGAL_X_PAD, x_mid + x_span / 2 / PYGAL_X_PAD),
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
box_w, box_h = (
    float(v)
    for v in re.search(r'class="plot".*?<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)"', base_svg, re.S).groups()
)
plot_left, plot_right = shift_x, shift_x + box_w
plot_top, plot_bottom = shift_y, shift_y + box_h
plot_w, plot_h = plot_right - plot_left, plot_bottom - plot_top

# Chrome injected before pygal's plot group: sky, axes, title, labels
svg_parts = [
    f"""<defs>
        <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="{SKY_TOP}"/>
            <stop offset="100%" stop-color="{PAGE_BG}"/>
        </linearGradient>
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
